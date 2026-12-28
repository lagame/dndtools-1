"""Use canonical approval; snapshots and leases do not approve translations."""
from datetime import timedelta
import hashlib
import json
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from dnd.models import EditorialProposal, PublishedTranslation, Spell
from .models import TranslationWorkItem
from .policy import PROTECTED_IDS


LANE = 'magias'
AMENDMENT_LANE = 'magias-emenda'
CHECKS = {'identity', 'source', 'terminology', 'mechanics', 'language', 'links', 'format'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), default=str).encode()).hexdigest()


def enabled():
    return getattr(settings, 'SPELL_TRANSLATION_WORKFLOW_ENABLED', False)


def require_operator(actor):
    from dnd.editorial import owner
    if not owner(actor):
        raise PermissionError('Editorial owner required.')
    if not enabled() or set(getattr(settings, 'SPELL_TRANSLATION_COORDINATION_ACK', ())) != {'magias', 'catalogo'}:
        raise ValidationError('Workflow activation and both coordination acknowledgements required.')


def translation_snapshot(spell):
    row = PublishedTranslation.objects.filter(resource='Spell', target_pk=spell.pk, locale='pt-br').first()
    if not row:
        return None
    return {'id': row.pk, 'payload': row.payload, 'source_digest': row.source_digest,
            'approved_at': row.approved_at.isoformat(), 'author_id': row.author_id,
            'reviewer_id': row.reviewer_id}


def source_snapshot(spell):
    from dnd.editorial import source_digest, translatable_fields
    from dnd.translation_glossary import relevant_terms
    skip = {'added', 'description_html', 'verified', 'verified_author', 'verified_time'}
    scalar = {f.attname: getattr(spell, f.attname) for f in spell._meta.concrete_fields if f.name not in skip}
    classes = list(spell.spellclasslevel_set.order_by('pk').values(
        'id', 'character_class_id', 'character_class__name', 'level', 'extra'))
    domains = list(spell.spelldomainlevel_set.order_by('pk').values(
        'id', 'domain_id', 'domain__name', 'level', 'extra'))
    descriptors = list(spell.descriptors.order_by('pk').values('id', 'name'))
    related = [('SpellSchool', spell.school_id)]
    if spell.sub_school_id:
        related.append(('SpellSubSchool', spell.sub_school_id))
    related += [('SpellDescriptor', x['id']) for x in descriptors]
    related += [('CharacterClass', x['character_class_id']) for x in classes]
    related += [('Domain', x['domain_id']) for x in domains]
    related += [('SpellClassLevel', x['id']) for x in classes]
    related += [('SpellDomainLevel', x['id']) for x in domains]
    from django.apps import apps
    dependencies = []
    for resource, pk in sorted(set(related)):
        obj = apps.get_model('dnd', resource).objects.get(pk=pk)
        pt = PublishedTranslation.objects.filter(resource=resource, target_pk=pk, locale='pt-br').first()
        dependencies.append({'resource': resource, 'id': pk, 'source': translatable_fields(obj),
                             'pt_id': pt.pk if pt else None,
                             'pt': pt.payload if pt else None,
                             'pt_source_digest': pt.source_digest if pt else None})
    book = spell.rulebook
    identity = {'book': book.pk, 'name': book.name, 'edition': book.dnd_edition_id,
                'edition_name': book.dnd_edition.name, 'system': book.dnd_edition.system}
    term_text = json.dumps([translatable_fields(spell), classes, domains, descriptors, dependencies], ensure_ascii=False)
    return {'scalar': scalar, 'identity': identity, 'classes': classes, 'domains': domains,
            'descriptors': descriptors, 'dependencies': dependencies,
            'terms': relevant_terms(term_text), 'source_digest': source_digest(spell, translation=True)}


def eligible(spell):
    disciplines = {'Desert Wind', 'Devoted Spirit', 'Diamond Mind', 'Iron Heart',
                   'Setting Sun', 'Shadow Hand', 'Stone Dragon', 'Tiger Claw', 'White Raven'}
    classes = set(spell.class_levels.values_list('name', flat=True))
    return spell.school.name not in disciplines and classes != {'Artificer'}


def locked_spell(pk):
    return Spell.objects.select_for_update().get(pk=pk)


def lock_dependencies(spell):
    """Serialize existing dependency writers through their real database rows."""
    from django.apps import apps
    classes = list(spell.spellclasslevel_set.select_for_update().order_by('pk'))
    domains = list(spell.spelldomainlevel_set.select_for_update().order_by('pk'))
    through = spell.descriptors.through
    links = list(through.objects.select_for_update().filter(spell_id=spell.pk).order_by('pk'))
    related = {('SpellSchool', spell.school_id), ('Rulebook', spell.rulebook_id)}
    if spell.sub_school_id:
        related.add(('SpellSubSchool', spell.sub_school_id))
    related.update(('CharacterClass', row.character_class_id) for row in classes)
    related.update(('Domain', row.domain_id) for row in domains)
    related.update(('SpellClassLevel', row.pk) for row in classes)
    related.update(('SpellDomainLevel', row.pk) for row in domains)
    related.update(('SpellDescriptor', row.spelldescriptor_id) for row in links)
    for resource, pk in sorted(related):
        obj = apps.get_model('dnd', resource).objects.select_for_update().get(pk=pk)
        if resource == 'Rulebook':
            type(obj.dnd_edition).objects.select_for_update().get(pk=obj.dnd_edition_id)
        list(PublishedTranslation.objects.select_for_update().filter(
            resource=resource, target_pk=pk, locale='pt-br'))
    list(PublishedTranslation.objects.select_for_update().filter(
        resource='Spell', target_pk=spell.pk, locale='pt-br'))


def handle(item):
    # Fencing identity, not an authentication credential. Owner permission is checked separately.
    return {'id': item.pk, 'generation': item.generation, 'lane': item.lane}


def require_missing(spell):
    from dnd.translation_progress import translation_state
    prior = PublishedTranslation.objects.filter(resource='Spell', target_pk=spell.pk, locale='pt-br').first()
    if (spell.pk in PROTECTED_IDS or prior is not None
            or translation_state(spell, prior) != 'missing'):
        raise ValidationError('Only missing, unprotected records without a translation are accepted.')


def checked_item(spell, claim):
    if not isinstance(claim, dict) or set(claim) != {'id', 'generation', 'lane'}:
        raise ValidationError('A current work claim is required.')
    item = TranslationWorkItem.objects.select_for_update().filter(
        resource='Spell', target_pk=spell.pk, locale='pt-br').first()
    if not item or handle(item) != claim or item.expires_at <= timezone.now() or item.state == 'released':
        raise ValidationError('Claim expired, released or superseded.')
    return item


def require_claim_scope(spell, item):
    """The original lane stays missing-only; amendments have an exact before-state."""
    if item.lane == LANE:
        require_missing(spell)
        return
    if item.lane != AMENDMENT_LANE or spell.pk in PROTECTED_IDS:
        raise ValidationError('Unknown or protected translation lane.')
    before = item.snapshot.get('translation')
    context = item.evidence.get('amendment', {})
    if (not before or translation_snapshot(spell) != before
            or context.get('before_translation_sha256') != digest(before)
            or context.get('source_snapshot_sha256') != digest(item.snapshot['source'])):
        raise ValidationError('Amendment before-state changed or is missing.')


@transaction.atomic
def reserve_amendment(pk, actor, *, expected_source_snapshot_sha256,
                      expected_translation_snapshot_sha256, amendment_sha256,
                      candidate_digest, reason):
    """Reserve a reviewed correction to an existing PT, never make it missing."""
    require_operator(actor)
    for value in (expected_source_snapshot_sha256, expected_translation_snapshot_sha256,
                  amendment_sha256, candidate_digest):
        if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
            raise ValidationError('Explicit amendment fingerprints required.')
    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError('An amendment reason is required.')
    spell = locked_spell(pk)
    if not eligible(spell) or pk in PROTECTED_IDS:
        raise ValidationError('Record is not eligible for an amendment.')
    lock_dependencies(spell)
    snapshot = {'source': source_snapshot(spell), 'translation': translation_snapshot(spell)}
    if (snapshot['translation'] is None
            or digest(snapshot['source']) != expected_source_snapshot_sha256
            or digest(snapshot['translation']) != expected_translation_snapshot_sha256):
        raise ValidationError('Amendment snapshot does not match the existing record.')
    from dnd.editorial import translatable_fields
    prior_candidate = {key: snapshot['translation']['payload'].get(key) for key in translatable_fields(spell)}
    if (digest(prior_candidate) == candidate_digest
            and snapshot['translation']['source_digest'] == snapshot['source']['source_digest']):
        raise ValidationError('An amendment must change the candidate or repair a stale source binding.')
    if EditorialProposal.objects.filter(resource='Spell', target_pk=pk, status='pending').exists():
        raise ValidationError('Pending editorial proposal requires reconciliation.')
    item = TranslationWorkItem.objects.select_for_update().filter(
        resource='Spell', target_pk=pk, locale='pt-br').first()
    if item and item.expires_at > timezone.now() and item.state in ('reserved', 'reviewed'):
        raise ValidationError('Another translation claim is active.')
    if item and item.state == 'published' and item.result.get('translation') != snapshot['translation']:
        raise ValidationError('Previous publication receipt no longer matches the translation.')
    previous = ({'claim': handle(item), 'state': item.state, 'snapshot': item.snapshot,
                 'candidate_digest': item.candidate_digest, 'evidence': item.evidence,
                 'result': item.result} if item else None)
    if item:
        item.generation += 1
    else:
        item = TranslationWorkItem(resource='Spell', target_pk=pk, locale='pt-br')
    item.lane = AMENDMENT_LANE
    item.expires_at = timezone.now() + timedelta(hours=24)
    item.snapshot = snapshot
    item.state, item.candidate_digest, item.result = 'reserved', '', {}
    item.evidence = {'amendment': {
        'manifest_sha256': amendment_sha256, 'candidate_digest': candidate_digest,
        'source_snapshot_sha256': expected_source_snapshot_sha256,
        'before_translation_sha256': expected_translation_snapshot_sha256,
        'reason': reason.strip(), 'previous_work_item': previous}}
    item.save()
    return {'claim': handle(item), 'snapshot': snapshot, 'amendment': item.evidence['amendment']}


@transaction.atomic
def reviewed_form_payload(spell, claim, serialized):
    """Separate exact translated fields from unchanged, form-retained metadata."""
    item = checked_item(spell, claim)
    if item.lane != AMENDMENT_LANE:
        return serialized
    from dnd.editorial import translatable_fields
    keys = set(translatable_fields(spell))
    retained = item.snapshot['translation']['payload']
    if not keys.issubset(serialized) or any(
            key not in retained or retained[key] != value
            for key, value in serialized.items() if key not in keys):
        raise ValidationError('Canonical form changed retained amendment metadata.')
    return {key: serialized[key] for key in keys}


def retain_amendment_metadata(spell, claim, payload):
    """Keep old optional metadata inside canonical approval, not a second DB write."""
    item = checked_item(spell, claim)
    if item.lane != AMENDMENT_LANE:
        return payload
    from dnd.editorial import translatable_fields
    keys = set(translatable_fields(spell))
    retained = item.snapshot['translation']['payload']
    return {**payload, **{key: value for key, value in retained.items() if key not in keys}}


@transaction.atomic
def guard_amendment_replay(pk, claim, payload):
    """Identical content is not proof that this particular amendment committed."""
    spell = locked_spell(pk)
    item = checked_item(spell, claim)
    lock_dependencies(spell)
    if (item.lane != AMENDMENT_LANE or item.state != 'published'
            or item.candidate_digest != digest(payload)
            or item.result.get('translation') != translation_snapshot(spell)
            or item.snapshot['source'] != source_snapshot(spell)
            or not EditorialProposal.objects.filter(pk=item.result.get('proposal_id'),
                resource='Spell', target_pk=pk, action='translate', status='approved',
                payload=payload).exists()):
        raise ValidationError('Amendment replay has no matching committed operation.')


@transaction.atomic
def reserve(pk, actor, lane=LANE):
    require_operator(actor)
    if lane != LANE:
        raise ValidationError('This lane only accepts magias.')
    spell = locked_spell(pk)
    if not eligible(spell):
        raise ValidationError('Record is not in the spell lane.')
    require_missing(spell)
    if EditorialProposal.objects.filter(resource='Spell', target_pk=pk, status='pending').exists():
        raise ValidationError('Pending editorial proposal requires reconciliation.')
    item = TranslationWorkItem.objects.select_for_update().filter(
        resource='Spell', target_pk=pk, locale='pt-br').first()
    if item and item.expires_at > timezone.now() and item.state != 'released':
        raise ValidationError('Record already reserved; renew the original claim.')
    if not item:
        item = TranslationWorkItem(resource='Spell', target_pk=pk, locale='pt-br', lane=lane)
    else:
        item.generation += 1
    item.lane = lane
    item.expires_at = timezone.now() + timedelta(hours=24)
    item.snapshot = {'source': source_snapshot(spell), 'translation': translation_snapshot(spell)}
    item.state, item.candidate_digest, item.evidence, item.result = 'reserved', '', {}, {}
    item.save()
    return {'claim': handle(item), 'snapshot': item.snapshot}


@transaction.atomic
def renew(pk, actor, claim, release=False):
    require_operator(actor)
    item = checked_item(locked_spell(pk), claim)
    if release:
        item.state = 'released'
    else:
        item.expires_at = timezone.now() + timedelta(hours=24)
    item.save(update_fields=('state', 'expires_at', 'updated_at'))
    return handle(item)


@transaction.atomic
def recover_claim(pk, actor, claim):
    """Renew an expired publication receipt only if its exact result still exists."""
    require_operator(actor)
    spell = locked_spell(pk)
    item = TranslationWorkItem.objects.select_for_update().filter(
        resource='Spell', target_pk=pk, locale='pt-br').first()
    if (not item or handle(item) != claim or item.state != 'published'
            or item.result.get('translation') != translation_snapshot(spell)):
        raise ValidationError('Recovery receipt no longer owns the published result.')
    item.generation += 1
    item.expires_at = timezone.now() + timedelta(hours=24)
    item.save(update_fields=('generation', 'expires_at', 'updated_at'))
    return handle(item)


def validate_evidence(evidence, payload, snapshot):
    if not isinstance(evidence, dict) or evidence.get('unresolved') != []:
        raise ValidationError('Unresolved evidence or missing review status.')
    review = evidence.get('review', {})
    if (review.get('verdict') != 'pass' or set(review.get('checks', [])) != CHECKS
            or not review.get('translator_run') or not review.get('reviewer_run')
            or review['translator_run'] == review['reviewer_run']
            or review.get('candidate_digest') != digest(payload)
            or review.get('source_digest') != digest(snapshot['source'])):
        raise ValidationError('Independent review is missing or bound to another candidate.')
    for key in ('source_digest', 'candidate_digest'):
        if not re.fullmatch('[0-9a-f]{64}', review[key]):
            raise ValidationError('Invalid review fingerprint.')
    anchors = evidence.get('fields', {})
    if set(anchors) != set(payload):
        raise ValidationError('Every translated field needs bibliographic evidence.')
    for anchor in anchors.values():
        # Unnumbered web supplements still require an explicit label and a
        # verifiable PDF location. Never substitute the PDF index for print.
        printed = anchor.get('printed_page') if isinstance(anchor, dict) else None
        printed_valid = (type(printed) is int and printed >= 1) or (
            isinstance(anchor, dict) and 'printed_page' in anchor and printed is None
            and anchor.get('printed_page_label') == 'sem numeração')
        if (not isinstance(anchor, dict) or anchor.get('comparison') != 'match'
                or type(anchor.get('pdf_page')) is not int or anchor['pdf_page'] < 1
                or not printed_valid
                or not re.fullmatch('[0-9a-f]{64}', anchor.get('source_file_digest', ''))):
            raise ValidationError('Unverified bibliographic anchor.')


def guard_approval(proposal, spell, actor, claim=None):
    if proposal.resource != 'Spell' or not enabled():
        if claim is not None and proposal.resource == 'Spell':
            raise ValidationError('Spell workflow is not active.')
        return
    if proposal.action not in ('translate', 'correct', 'delete'):
        return
    if proposal.action == 'translate' and spell.pk in PROTECTED_IDS:
        raise ValidationError('Protected record is excluded from this translation lane.')
    if not eligible(spell):
        if claim is not None:
            raise ValidationError('Non-spell record cannot use this lane.')
        return
    require_operator(actor)
    if proposal.action != 'translate':
        active = TranslationWorkItem.objects.filter(resource='Spell', target_pk=spell.pk,
            expires_at__gt=timezone.now()).exclude(state='released').exists()
        if active:
            raise ValidationError('Release the translation claim before a source correction.')
        return
    item = checked_item(spell, claim)
    lock_dependencies(spell)
    require_claim_scope(spell, item)
    if (item.snapshot['source'] != source_snapshot(spell)
            or item.snapshot['translation'] != translation_snapshot(spell)):
        raise ValidationError('Source, dependencies, terminology or translation changed.')
    from dnd.editorial import translatable_fields
    keys = set(translatable_fields(spell))
    prior = item.snapshot.get('translation') or {}
    retained = prior.get('payload', {})
    if (not keys.issubset(proposal.payload) or any(
            key not in retained or retained[key] != proposal.payload[key]
            for key in set(proposal.payload) - keys)):
        raise ValidationError('Unexpected translated fields or changed retained metadata.')
    candidate = {key: proposal.payload[key] for key in keys}
    if item.state != 'reviewed' or item.candidate_digest != digest(candidate):
        raise ValidationError('Candidate has not passed the review gate.')
    validate_evidence(item.evidence, candidate, item.snapshot)
    if item.lane == AMENDMENT_LANE:
        context = item.evidence['amendment']
        if (context['candidate_digest'] != digest(candidate)
                or item.evidence['review'].get('amendment_sha256') != context['manifest_sha256']
                or item.evidence['review'].get('before_translation_sha256') != context['before_translation_sha256']):
            raise ValidationError('Independent review does not cover this amendment.')


@transaction.atomic
def review(pk, actor, claim, payload, evidence):
    require_operator(actor)
    from dnd.editorial import serialize_form, translation_form, translatable_fields
    from .checks import validate_candidate
    spell = locked_spell(pk)
    item = checked_item(spell, claim)
    lock_dependencies(spell)
    require_claim_scope(spell, item)
    if item.snapshot != {'source': source_snapshot(spell), 'translation': translation_snapshot(spell)}:
        raise ValidationError('Review snapshot changed.')
    if item.lane == AMENDMENT_LANE and set(payload) != set(translatable_fields(spell)):
        raise ValidationError('Amendment payload must contain exactly the translated source fields.')
    form = translation_form(spell, preserve_whitespace=True)(payload)
    if not form.is_valid() or any(serialize_form(form).get(k) != v for k, v in payload.items()):
        raise ValidationError('Canonical translation form rejected candidate.')
    validate_candidate(translatable_fields(spell), payload)
    validate_evidence(evidence, payload, item.snapshot)
    if item.lane == AMENDMENT_LANE:
        context = item.evidence['amendment']
        if (context['candidate_digest'] != digest(payload)
                or evidence['review'].get('amendment_sha256') != context['manifest_sha256']
                or evidence['review'].get('before_translation_sha256') != context['before_translation_sha256']):
            raise ValidationError('Independent review does not cover this amendment.')
        evidence = {**evidence, 'amendment': context}
    item.evidence, item.candidate_digest, item.state = evidence, digest(payload), 'reviewed'
    item.save(update_fields=('evidence', 'candidate_digest', 'state', 'updated_at'))
    return handle(item)


def record_publication(proposal, claim):
    if proposal.resource != 'Spell' or not enabled() or proposal.action != 'translate':
        return
    spell = Spell.objects.get(pk=proposal.target_pk)
    if not eligible(spell):
        return
    item = checked_item(spell, claim)
    item.state = 'published'
    item.result = {'proposal_id': proposal.pk, 'translation': translation_snapshot(spell)}
    if item.lane == AMENDMENT_LANE:
        audit = {'kind': 'spell_translation_amendment', 'claim': handle(item),
                 'amendment': item.evidence['amendment'], 'review': item.evidence['review'],
                 'before_translation': item.snapshot['translation'],
                 'after_translation': item.result['translation']}
        item.result['amendment_audit'] = audit
        marker = '\n[Spell amendment audit] '
        if marker not in proposal.review_note:
            proposal.review_note += marker + json.dumps(audit, sort_keys=True, ensure_ascii=False)
            proposal.save(update_fields=('review_note',))
    item.save(update_fields=('state', 'result', 'updated_at'))


def guard_restore(pk, actor, claim, expected_previous=None):
    require_operator(actor)
    spell = locked_spell(pk)
    if not eligible(spell):
        return True
    item = checked_item(spell, claim)
    if item.lane == AMENDMENT_LANE:
        lock_dependencies(spell)
        if (expected_previous != item.snapshot['translation']
                or source_snapshot(spell) != item.snapshot['source']):
            raise ValidationError('Amendment restoration before-state or source changed.')
    if item.state == 'restored':
        if item.result.get('restored_translation') != translation_snapshot(spell):
            raise ValidationError('Restored record changed; replay refused.')
        return False
    if item.state != 'published' or item.result.get('translation') != translation_snapshot(spell):
        raise ValidationError('Published record changed; restoration refused.')
    return True


def record_restoration(pk, claim):
    spell = locked_spell(pk)
    if not eligible(spell):
        return
    item = checked_item(spell, claim)
    item.state = 'restored'
    item.result['restored_translation'] = translation_snapshot(spell)
    item.save(update_fields=('state', 'result', 'updated_at'))
