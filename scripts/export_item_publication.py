"""Read-only catalog export. Execute through manage.py shell with IDS defined."""
import json
from copy import copy
from types import SimpleNamespace
from django.utils import timezone
from django.utils.translation import override
from django.template.loader import render_to_string
from dnd.editorial import source_digest
from dnd.item_requirements import active_row, presentation
from dnd.localization import localize_record
from dnd.models import Item, PublishedTranslation
from dnd.templatetags.catalog_html import safe_catalog_html
from dnd.utilities import update_html_cache_attributes
from expert_notes.models import ExpertNote


def note_text(content):
    fields = {key: content.get(key, '') for key in ('title', 'summary', 'body', 'byline')}
    fields.update({'change_' + key: value for key, value in (content.get('change') or {}).items()})
    fields.update({'source_' + str(i): source['label'] for i, source in enumerate(content.get('sources', []))})
    return fields


def export(ids):
    rows = []
    for item in Item.objects.filter(pk__in=ids).order_by('pk'):
        pt = PublishedTranslation.objects.get(resource='Item', target_pk=item.pk, locale='pt-br')
        notes = list(ExpertNote.objects.filter(resource='Item', target_pk=item.pk).values())
        requirements = active_row(item)
        locales = {}
        for locale in ('en', 'pt-br'):
            payload = pt.payload if locale == 'pt-br' else {}
            source = payload.get('description', item.description)
            rendered = SimpleNamespace(description=source)
            update_html_cache_attributes(rendered, 'description', normalize_source=locale == 'pt-br')
            locales[locale] = {
                'name': payload.get('name', item.name),
                'source_page': payload.get('page', item.page),
                'description_html': str(safe_catalog_html(rendered.description_html)),
                'text_fields': {
                    'visual_description': payload.get('visual_description', item.visual_description),
                    **({'cost_to_create': payload.get('cost_to_create', item.cost_to_create).removesuffix('.')}
                       if item.cost_to_create not in ('', '-', 'Varies') else {}),
                    **({} if requirements else {'required_extra': payload.get('required_extra', item.required_extra)}),
                },
                'notes': [note_text(n['content'])
                          for n in notes if n['locale'] == locale and n['status'] == 'published'],
            }
            with override('pt-br' if locale == 'pt-br' else 'en-us'):
                request = SimpleNamespace(LANGUAGE_CODE='pt-br' if locale == 'pt-br' else 'en-us')
                localized_item = copy(item)
                localize_record(request, localized_item)
                locales[locale]['statistics_html'] = render_to_string('dnd/items/item_statistics.html', {
                    'request': request, 'item': localized_item, 'ItemType': Item.ItemType,
                    'aura_schools': localized_item.aura_schools.all(),
                })
            if requirements:
                # The site's unprefixed English locale is en-us, not en.
                with override('pt-br' if locale == 'pt-br' else 'en-us'):
                    locales[locale]['prerequisites_html'] = render_to_string(
                        'dnd/items/item_requirement_groups.html',
                        {'structured_requirements': presentation(requirements, include_portuguese=locale == 'pt-br')})
        rows.append({
            'id': item.pk, 'url': item.get_absolute_url(), 'locales': locales,
            'state': {
                'source_digest': source_digest(item),
                'item': {f.attname: getattr(item, f.attname) for f in item._meta.concrete_fields},
                'relations': {name: sorted(getattr(item, name).values_list('pk', flat=True))
                              for name in ('aura_schools', 'required_feats', 'required_spells')},
                'translation': {'id': pt.pk, 'payload': pt.payload, 'source_digest': pt.source_digest,
                                'approved_at': pt.approved_at.isoformat()},
                'digest_fresh': pt.source_digest == source_digest(item, translation=True),
            },
            'notes': notes,
            'structured_requirements': ({f.attname: getattr(item.creation_requirements, f.attname)
                                         for f in item.creation_requirements._meta.concrete_fields}
                                        if getattr(item, 'creation_requirements', None) else None),
            'structured_requirements_active': bool(requirements),
        })
    if {row['id'] for row in rows} != set(ids):
        raise ValueError('Incomplete item export.')
    return {'exported_at': timezone.now().isoformat(), 'items': rows}


if 'IDS' in globals():
    print('JSON_START')
    print(json.dumps(export(IDS), ensure_ascii=False, default=str))
