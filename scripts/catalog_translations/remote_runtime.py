"""Runs only inside Django. Does not use Client, render test requests or send mail."""
import collections
from datetime import date
import json
import re
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth.models import User
from django.db import transaction
from django.urls import NoReverseMatch

from dnd.editorial import RESOURCES, approve, owner, source_digest, translatable_fields, translation_form, serialize_form
from dnd.models import EditorialProposal, PublishedTranslation
from dnd.localization import localize_record

# validation.py is prepended by the fixed operator program.


def translation_state(row):
    if row is None:
        return None
    return {'id': row.pk, 'payload': row.payload, 'source_digest': row.source_digest,
            'author_id': row.author_id, 'reviewer_id': row.reviewer_id,
            'approved_at': row.approved_at.isoformat()}


def record(obj, prior):
    fields = translatable_fields(obj)
    resource = obj._meta.object_name
    try:
        path = obj.get_absolute_url()
    except (AttributeError, TypeError, NoReverseMatch):
        path = None
    book = getattr(obj, 'rulebook', None)
    return {'resource': resource, 'id': obj.pk, 'source': fields,
            'source_digest': source_digest(obj, translation=True),
            'target_fingerprint': fingerprint(translation_state(prior)),
            'existing_translation': prior.payload if prior else None,
            'limits': {k: getattr(obj._meta.get_field(k), 'max_length', None)
                       for k in fields if not k.startswith('detail_')},
            'path': path, 'book': str(book) if book else '',
            'title': str(getattr(obj, 'name', '') or '%s #%s' % (resource, obj.pk))}


def inventory(data):
    from dnd.translation_progress import translation_state as classify_translation
    prior = {(r.resource, r.target_pk): r for r in PublishedTranslation.objects.filter(locale='pt-br')}
    counts = collections.Counter()
    pending, glossary = [], []
    exclude = set(data.get('exclude', []))
    # Only editorial catalog resources: no users, news, forum, or operational models.
    for resource in sorted(RESOURCES):
        model = apps.get_model('dnd', resource)
        qs = model.objects.all().order_by('pk')
        names = {f.name for f in model._meta.fields}
        if 'rulebook' in names:
            qs = qs.select_related('rulebook__dnd_edition')
        if resource == 'Rulebook':
            qs = qs.select_related('dnd_edition')
        if resource == 'SupplementalEntry':
            from dnd.supplemental.catalog import DETAILS
            qs = qs.select_related(*(relation for relation, _ in DETAILS.values()))
        for obj in qs:
            fields = translatable_fields(obj)
            if not fields:
                continue
            row = prior.get((resource, obj.pk))
            digest = source_digest(obj, translation=True)
            status = classify_translation(obj, row, fields)
            counts[status] += 1
            if status == 'current':
                if fields.get('name') and row.payload.get('name'):
                    glossary.append([fields['name'], row.payload['name']])
                continue
            if '%s:%s:%s' % (resource, obj.pk, digest) in exclude:
                continue
            book = obj if resource == 'Rulebook' else getattr(obj, 'rulebook', None)
            edition = getattr(book, 'dnd_edition', None)
            system = getattr(edition, 'system', '')
            edition_name = str(edition or '').lower()
            priority = 0 if book and book.pk == 6 else (1 if 'core' in edition_name and '3.5' in system else (2 if 'forgotten' in edition_name else (3 if '3.5' in system else 4)))
            pending.append(((0 if resource == 'Rulebook' else 1, priority, resource, obj.pk), obj, row, fields))
    pending.sort(key=lambda pair: pair[0])
    batch, chars = [], 0
    for _, obj, prior_row, fields in pending:
        if batch and (obj._meta.object_name != batch[0]['resource'] or set(fields) != set(batch[0]['source'])):
            continue
        size = sum(len(v) for v in fields.values())
        if batch and (chars + size > data.get('max_chars', 24000) or len(batch) >= data.get('limit', 10)):
            break
        batch.append(record(obj, prior_row))
        chars += size
    text = '\n'.join(v for entry in batch for v in entry['source'].values()).casefold()
    from dnd.translation_glossary import relevant_terms
    terms = [[term['en'], term['pt']] for term in relevant_terms(text, glossary)]
    return {'counts': dict(counts), 'pending': len(pending), 'batch': batch, 'glossary': terms}


def prepare(entries, locking=False):
    results = []
    seen = set()
    for entry in sorted(entries, key=lambda x: (x['resource'], x['id'])):
        resource, pk = entry['resource'], entry['id']
        if resource not in RESOURCES or (resource, pk) in seen:
            raise ValueError('Recurso inválido ou repetido.')
        seen.add((resource, pk))
        model = apps.get_model('dnd', resource)
        qs = model.objects.select_for_update() if locking else model.objects
        obj = qs.get(pk=pk)
        fields = translatable_fields(obj)
        if source_digest(obj, translation=True) != entry['source_digest']:
            raise ValueError('Fonte alterada: %s:%s' % (resource, pk))
        validate(fields, entry['payload'])
        from dnd.utilities import remove_special_chars
        cleaned_input = dict(entry['payload'])
        # Reviewed workflow candidates are immutable. Legacy typography cleanup
        # belongs to the response-local HTML projection, not their stored payload.
        preserve_reviewed_payload = resource == 'Spell' and bool(entry.get('work_claim'))
        if not preserve_reviewed_payload:
            for key in cleaned_input:
                if hasattr(obj, key + '_html') and not (resource == 'SupplementalEntry' and obj.kind == 'psionics'):
                    cleaned_input[key] = remove_special_chars(cleaned_input[key], strict=True)
        form = translation_form(obj, preserve_whitespace=preserve_reviewed_payload)(cleaned_input)
        if not form.is_valid():
            raise ValueError('Tradução inválida: %s:%s %s' % (resource, pk, form.errors.as_json()))
        cleaned = serialize_form(form)
        if preserve_reviewed_payload:
            from spell_workflow.service import reviewed_form_payload
            cleaned = reviewed_form_payload(obj, entry['work_claim'], cleaned)
        if preserve_reviewed_payload and cleaned != entry['payload']:
            raise ValueError('Formulário alterou o candidato revisado: %s:%s' % (resource, pk))
        prior_qs = PublishedTranslation.objects.select_for_update() if locking else PublishedTranslation.objects
        prior = prior_qs.filter(resource=resource, target_pk=pk, locale='pt-br').first()
        state = translation_state(prior)
        expected = dict(cleaned)
        if prior and 'page' in prior.payload:
            expected['page'] = prior.payload['page']
        amendment = resource == 'Spell' and (entry.get('work_claim') or {}).get('lane') == 'magias-emenda'
        if prior and amendment:
            expected.update({key: value for key, value in prior.payload.items() if key not in fields})
        unchanged = bool(prior and prior.source_digest == entry['source_digest'] and prior.payload == expected)
        if unchanged and amendment:
            from spell_workflow.service import guard_amendment_replay
            guard_amendment_replay(pk, entry['work_claim'], cleaned)
        if not unchanged and fingerprint(state) != entry['target_fingerprint']:
            raise ValueError('Tradução alterada por outra instância: %s:%s' % (resource, pk))
        results.append({'entry': entry, 'object': obj, 'payload': cleaned,
                        'expected': expected, 'before': state, 'unchanged': unchanged,
                        'preserve_reviewed_payload': preserve_reviewed_payload})
    return results


def preview(entries):
    return {'before': [{'resource': r['entry']['resource'], 'id': r['entry']['id'],
                        'source': translatable_fields(r['object']),
                        'translation': r['before']} for r in prepare(entries)]}


@transaction.atomic
def publish(data):
    prepared = prepare(data['entries'], locking=True)
    actor = next(u for u in User.objects.filter(is_active=True, is_superuser=True) if owner(u))
    result = []
    for item in prepared:
        entry = item['entry']
        if not item['unchanged']:
            review_prefix = ('[Codex] Frente de Magias. Lote ' if entry.get('work_claim')
                             else 'Rotina autorizada pelo proprietário em 14/12/2026. Lote ')
            proposal = EditorialProposal.objects.create(resource=entry['resource'], action='translate',
                target_pk=entry['id'], locale='pt-br', payload=item['payload'],
                source_digest=entry['source_digest'], author=actor,
                source_reference=entry.get('source_reference') or entry['resource'] + ' #' + str(entry['id']) + ' original cadastrado',
                review_note=review_prefix + data['batch_id'] + '. Revisão: ' + entry['review_note'][:1500])
            if entry.get('work_claim'):
                approve(proposal, actor, work_claim=entry['work_claim'])
            else:
                approve(proposal, actor)
            if 'page' in item['expected'] and (entry.get('work_claim') or {}).get('lane') != 'magias-emenda':
                row = PublishedTranslation.objects.get(resource=entry['resource'], target_pk=entry['id'], locale='pt-br')
                row.payload = item['expected']
                row.save(update_fields=['payload'])
                if entry['resource'] == 'Spell' and entry.get('work_claim'):
                    from spell_workflow.service import record_publication
                    record_publication(proposal, entry.get('work_claim'))
        fresh = apps.get_model('dnd', entry['resource']).objects.get(pk=entry['id'])
        if source_digest(fresh, translation=True) != entry['source_digest']:
            raise ValueError('Fonte alterada durante publicação.')
        if localize_record(SimpleNamespace(LANGUAGE_CODE='pt-br'), fresh):
            raise ValueError('Tradução publicada não é aplicável.')
        expected_text = {key: value for key, value in item['payload'].items() if key != 'page'}
        if item['preserve_reviewed_payload']:
            # localize_record normalizes only its in-memory HTML-backed fields.
            # Verify both contracts: exact persisted candidate and usable projection.
            row = PublishedTranslation.objects.get(resource=entry['resource'], target_pk=entry['id'], locale='pt-br')
            if row.payload != item['expected']:
                raise ValueError('Payload publicado difere do candidato revisado.')
            from dnd.utilities import remove_special_chars
            expected_text = {key: remove_special_chars(value, strict=True)
                             if hasattr(fresh, key + '_html') else value
                             for key, value in expected_text.items()}
        if translatable_fields(fresh) != expected_text:
            raise ValueError('Projeção PT não corresponde ao lote.')
        row = PublishedTranslation.objects.get(resource=entry['resource'], target_pk=entry['id'], locale='pt-br')
        result.append({'resource': entry['resource'], 'id': entry['id'], 'path': entry.get('path'),
                       'after_fingerprint': fingerprint(translation_state(row)),
                       'unchanged': item['unchanged']})
    return {'records': result}


@transaction.atomic
def restore(data):
    for receipt, previous in zip(data['receipt']['records'], data['before']['before'], strict=True):
        if (receipt['resource'], receipt['id']) != (previous['resource'], previous['id']):
            raise ValueError('Identidades de recuperação divergentes.')
        spell_workflow_active = False
        if receipt['resource'] == 'Spell' and apps.is_installed('spell_workflow'):
            from spell_workflow.service import enabled, guard_restore
            spell_workflow_active = enabled()
            if spell_workflow_active:
                actor = next(u for u in User.objects.filter(is_active=True, is_superuser=True) if owner(u))
                if not guard_restore(receipt['id'], actor, data.get('work_claims', {}).get(str(receipt['id'])),
                                     expected_previous=previous['translation']):
                    continue
        row = PublishedTranslation.objects.select_for_update().get(resource=receipt['resource'], target_pk=receipt['id'], locale='pt-br')
        if fingerprint(translation_state(row)) != receipt['after_fingerprint']:
            raise ValueError('Tradução editada após a publicação; recuperação recusada.')
        old = previous['translation']
        if old is None:
            row.delete()
        else:
            from django.utils.dateparse import parse_datetime
            PublishedTranslation.objects.filter(pk=row.pk).update(payload=old['payload'],
                source_digest=old['source_digest'], author_id=old['author_id'], reviewer_id=old['reviewer_id'],
                approved_at=parse_datetime(old['approved_at']))
        if spell_workflow_active:
            from spell_workflow.service import record_restoration
            record_restoration(receipt['id'], data.get('work_claims', {}).get(str(receipt['id'])))
    return {'restored': len(data['receipt']['records'])}


def main(data):
    operation = data['operation']
    monitor_warning = False
    if data.get('progress'):
        from dnd.translation_progress import report_snapshot
        from django.db import OperationalError, ProgrammingError
        try:
            report = report_snapshot(data['progress'])
        except (ValueError, OperationalError, ProgrammingError):
            if operation == 'report':
                raise
            monitor_warning = True
        if operation == 'report':
            return report
    if operation == 'inventory':
        result = inventory(data)
        if monitor_warning:
            result['monitor_warning'] = True
        return result
    if operation == 'preview':
        return preview(data['entries'])
    if operation == 'publish':
        return publish(data)
    if operation == 'restore':
        return restore(data)
    raise ValueError('Operação não permitida.')
