from django import template
from django.conf import settings
from django.core.exceptions import ValidationError

from dnd.templatetags.discussion_tags import DETAILS
from dnd.editorial import source_digest
from expert_notes.models import ExpertNote
from expert_notes.service import validate_content

register = template.Library()


def _note_records(context, route):
    """Class pages show general notes plus notes for the displayed edition."""
    mapping = DETAILS.get(route)
    record = context.get(mapping[1]) if mapping else None
    if route not in ('character_class_detail', 'character_class_variant_detail'):
        return [record] if record is not None else []
    character_class = context.get('character_class')
    selected_variant = context.get('selected_variant')
    if (character_class is not None and selected_variant is not None
            and selected_variant.character_class_id != character_class.pk):
        selected_variant = None
    records, seen = [], set()
    for item in (character_class, selected_variant):
        if item is None:
            continue
        identity = (item._meta.object_name, item.pk)
        if identity not in seen:
            records.append(item)
            seen.add(identity)
    return records


@register.simple_tag(takes_context=True)
def catalog_expert_notes(context):
    if not getattr(settings, 'EXPERT_NOTES_ENABLED', False):
        return []
    request = context.get('request')
    route = getattr(getattr(request, 'resolver_match', None), 'url_name', '') or ''
    records = _note_records(context, route.removesuffix('_mobile'))
    locale = 'pt-br' if getattr(request, 'LANGUAGE_CODE', '') == 'pt-br' else 'en'
    result = []
    for record in records:
        notes = list(ExpertNote.objects.filter(resource=record._meta.object_name, target_pk=record.pk,
                                              locale=locale, status='published').order_by('pk'))
        if not notes:
            continue
        current_digest = source_digest(type(record).objects.get(pk=record.pk))
        for note in notes:
            try:
                validate_content(note.content)
            except (ValidationError, TypeError, ValueError):
                continue
            result.append(dict(note.content, revision=note.revision,
                               source_changed=note.source_digest != current_digest))
    return result
