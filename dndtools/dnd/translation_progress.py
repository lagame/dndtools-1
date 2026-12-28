"""Private coverage and worker-report helpers. Published data stays authoritative."""
import collections
import json
import re
import unicodedata
from datetime import datetime, timezone as datetime_timezone
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _

from dnd.editorial import RESOURCES, RESOURCE_LABELS, model_for, source_digest, translatable_fields
from dnd.models import PublishedTranslation, Rulebook, TranslationWorkerReport


STATES = {'current': _('Current translation'), 'missing': _('Not translated'),
          'partial': _('Partial translation'), 'stale': _('Source changed'),
          'empty': _('No source text')}


def display_time(value):
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_default_timezone())
    return value.astimezone(ZoneInfo('America/Sao_Paulo'))


def translation_state(obj, row, fields=None):
    fields = translatable_fields(obj) if fields is None else fields
    if not fields:
        return 'empty'
    if row is None:
        return 'missing'
    if row.source_digest != source_digest(obj, translation=True):
        return 'stale'
    if any(not row.payload.get(key) for key in fields):
        return 'partial'
    if any(key not in ('name', 'source_url') and len(value) >= 100 and row.payload.get(key, '').strip() == value.strip()
           and len(re.findall(r'\b(the|and|your|you|with|this|that|from)\b', value, re.I)) >= 3
           for key, value in fields.items()):
        return 'partial'
    return 'current'


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(text).casefold()) if not unicodedata.combining(c))


def coverage(refresh=False):
    key = 'translation-central-coverage-v1'
    result = None if refresh else cache.get(key)
    if result is not None:
        return result
    translations = {(r.resource, r.target_pk): r for r in PublishedTranslation.objects.filter(locale='pt-br')}
    rows = []
    inherited_books = collections.defaultdict(set)
    for resource, field in (('CharacterClassVariant', 'character_class_id'), ('SkillVariant', 'skill_id'), ('DomainVariant', 'domain_id')):
        for parent_id, book_id in model_for(resource).objects.values_list(field, 'rulebook_id'):
            inherited_books[(resource.replace('Variant', ''), parent_id)].add(book_id)
    for resource in sorted(RESOURCES):
        model = model_for(resource)
        # Relationship-only rows have no translatable content and are not work units.
        from django.db import models
        from dnd.editorial import UNTRANSLATED_FIELDS
        if not any(isinstance(f, (models.CharField, models.TextField)) and f.name not in UNTRANSLATED_FIELDS
                   and not f.name.endswith('_html') for f in model._meta.concrete_fields):
            continue
        related = [f.name for f in model._meta.fields if f.many_to_one]
        queryset = model.objects.all().select_related(*related)
        if resource == 'SupplementalEntry':
            from dnd.supplemental.catalog import DETAILS
            queryset = queryset.select_related(*(relation for relation, _ in DETAILS.values()))
        for obj in queryset.iterator(chunk_size=250):
            fields = translatable_fields(obj)
            if not fields and resource not in ('CharacterClassVariant', 'DomainVariant', 'SkillVariant'):
                continue
            row = translations.get((resource, obj.pk))
            name = fields.get('name')
            if not name:
                parent_field = {'CharacterClassVariant': 'character_class', 'DomainVariant': 'domain', 'SkillVariant': 'skill'}.get(resource)
                parent = getattr(obj, parent_field, None) if parent_field else None
                name = getattr(parent, 'name', None) or '%s #%s' % (RESOURCE_LABELS[resource], obj.pk)
            book_ids = [obj.pk] if resource == 'Rulebook' else []
            if getattr(obj, 'rulebook_id', None):
                book_ids.append(obj.rulebook_id)
            if resource == 'Deity':
                from dnd.deities.filters import source_book_ids
                book_ids.extend(source_book_ids(obj.source_references))
            book_ids.extend(inherited_books.get((resource, obj.pk), ()))
            translated_name = row.payload.get('name', '') if row else ''
            rows.append({'resource': resource, 'id': obj.pk, 'name': name,
                         'translated_name': translated_name,
                         'search': normalized(name + ' ' + translated_name),
                         'books': list(set(book_ids)), 'state': translation_state(obj, row, fields),
                         'published_at': display_time(row.approved_at) if row else None})
    result = {'rows': rows, 'calculated_at': display_time(datetime.now(datetime_timezone.utc))}
    cache.set(key, result, 60)
    return result


def report_snapshot(data):
    """Allowlist operational metadata/candidates; no local paths, credentials or logs."""
    run_id = data.get('run_id', '')
    if not re.fullmatch(r'\d{8}T\d{6}-[a-f0-9]{12}', run_id):
        raise ValueError('Invalid run identifier')
    clean = {'run_id': run_id}
    if data.get('status') not in ('running', 'completed', 'interrupted', 'failed'):
        raise ValueError('Invalid worker state')
    clean['status'] = data['status']
    for name in ('started_at', 'finished_at'):
        if data.get(name):
            stamp = parse_datetime(data[name])
            if not stamp or timezone.is_naive(stamp):
                raise ValueError('Invalid worker timestamp')
            clean[name] = data[name]
    for name in ('published', 'blocked', 'batches'):
        value = data.get(name, 0)
        if type(value) is not int or not 0 <= value <= 1000000:
            raise ValueError('Invalid worker count')
        clean[name] = value
    clean['active_batch'] = str(data.get('active_batch', ''))[:80]
    clean['retained_total'] = int(data.get('retained_total', len(data.get('retained', []))))
    clean['retained'] = []
    for item in data.get('retained', []):
        if item.get('resource') not in RESOURCES or type(item.get('id')) is not int or item['id'] <= 0:
            raise ValueError('Invalid retained record')
        retry = parse_datetime(item.get('retry_after', ''))
        if not retry or timezone.is_naive(retry):
            raise ValueError('Invalid retry timestamp')
        candidate = item.get('candidate', {})
        if not isinstance(candidate, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in candidate.items()):
            raise ValueError('Invalid retained candidate')
        clean['retained'].append({
            'resource': item['resource'], 'id': item['id'],
            'reason': str(item.get('reason', ''))[:2000], 'retry_after': item['retry_after'],
            'source_digest': str(item.get('source_digest', ''))[:64], 'candidate': candidate,
        })
    if len(clean['retained']) > 1000 or len(json.dumps(clean)) > 2000000:
        raise ValueError('Worker report too large')
    TranslationWorkerReport.objects.update_or_create(run_id=run_id, defaults={'snapshot': clean})
    cache.delete('translation-central-coverage-v1')
    return {'reported': run_id}
