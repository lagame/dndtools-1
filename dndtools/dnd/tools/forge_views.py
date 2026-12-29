"""Stateless presentation adapter for the rules-driven equipment forge.

The pure forge engine owns every price and mechanical calculation. This module
only validates the transport, localizes labels and prepares cards/exports.
"""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from django.core import signing
from django.http import JsonResponse, QueryDict
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods


COMPARE_SALT = 'dndtools.forge.comparison.v1'
MAX_QUERY_LENGTH = 24000
# The validated 24 KiB query can expand when encoded as a value in a form body.
MAX_HANDOFF_BODY = MAX_QUERY_LENGTH * 3 + 1024
SLOTS = ('abilities', 'secondary_abilities', 'shield_abilities',
         'existing_abilities', 'existing_secondary_abilities', 'existing_shield_abilities')
SLOT_LABELS = {'abilities': 'Main item / first end', 'secondary_abilities': 'Second end',
               'shield_abilities': 'Attached weapon', 'existing_abilities': 'Existing main item',
               'existing_secondary_abilities': 'Existing second end', 'existing_shield_abilities': 'Existing attached weapon'}
FIELD_LABELS = {'enhancement': 'Enhancement bonus', 'quantity': 'Number of pieces',
                'composite_strength': 'Composite bow Strength rating', 'strength_mod': 'Strength modifier',
                'dex_mod': 'Dexterity modifier', 'base_attack_bonus': 'Base attack bonus',
                'secondary_enhancement': 'Second end enhancement', 'shield_enhancement': 'Weapon enhancement',
                'existing_enhancement': 'Current main enhancement',
                'existing_secondary_enhancement': 'Current second end enhancement',
                'existing_shield_enhancement': 'Current shield weapon enhancement'}


def _label(value, locale):
    if isinstance(value, dict):
        return str(value.get(locale) or value.get('en') or '')
    return str(value or '')


def _number(params, key, default, errors, low=-100, high=100000):
    raw = params.get(key, '')
    if raw == '':
        return default
    try:
        value = int(raw)
        if not low <= value <= high:
            raise ValueError
        return value
    except (TypeError, ValueError):
        errors.append(_('Enter a whole number within the allowed range: %(field)s.') % {'field': _(FIELD_LABELS.get(key, key))})
        return default


def parse_forge_params(params):
    """Bounded query/form envelope; malformed values never become a valid quote."""
    errors = []
    if len(params.urlencode()) > MAX_QUERY_LENGTH:
        errors.append(_('This configuration is too long. Remove some options and try again.'))
    picks = {}
    for slot in SLOTS:
        values = params.getlist(slot)
        if len(values) > 30 or any(len(v) > 100 for v in values):
            errors.append(_('Too many special abilities were selected.'))
        picks[slot] = values[:30]
    config = {
        'equipment_id': params.get('equipment', '')[:100],
        'size': params.get('size', 'M')[:10],
        'material': params.get('material', 'standard')[:100],
        'masterwork': params.get('masterwork') == 'yes',
        'enhancement': _number(params, 'enhancement', 0, errors, 0, 5),
        'abilities': picks['abilities'],
        'quantity': _number(params, 'quantity', 1, errors, 1, 10000),
        'composite_strength': _number(params, 'composite_strength', 0, errors, 0, 100),
        'craft_template': params.get('craft_template', '')[:100],
    }
    for key in ('strength_mod', 'dex_mod', 'base_attack_bonus'):
        if params.get(key, '') != '':
            config[key] = _number(params, key, 0, errors, 0 if key == 'base_attack_bonus' else -20, 100)
    if params.get('attack_mode'):
        if params['attack_mode'] not in ('melee', 'ranged'):
            errors.append(_('Choose melee or ranged attack mode.'))
        else:
            config['attack_mode'] = params['attack_mode']
    if params.get('double') == 'yes':
        config['secondary'] = {
            'enhancement': _number(params, 'secondary_enhancement', 0, errors, 0, 5),
            'abilities': picks['secondary_abilities'],
            'material': params.get('secondary_material', config['material'])[:100],
            'masterwork': params.get('secondary_masterwork') == 'yes',
        }
    if params.get('shield_attack') == 'yes':
        config['shield_weapon'] = {
            'equipment_id': params.get('shield_equipment', '')[:100],
            'masterwork': params.get('shield_masterwork') == 'yes',
            'material': params.get('shield_material', config['material'] if not params.get('shield_equipment', '').startswith('spiked_') else 'standard')[:100],
            'enhancement': _number(params, 'shield_enhancement', 0, errors, 0, 5),
            'abilities': picks['shield_abilities'],
        }
    if params.get('operation') == 'upgrade':
        existing = {
            'enhancement': _number(params, 'existing_enhancement', 0, errors, 0, 5),
            'abilities': picks['existing_abilities'],
            'masterwork': config['masterwork'],
        }
        if 'secondary' in config:
            existing['secondary'] = {
                'enhancement': _number(params, 'existing_secondary_enhancement', 0, errors, 0, 5),
                'abilities': picks['existing_secondary_abilities'],
                'material': config['secondary']['material'],
                'masterwork': config['secondary']['masterwork'],
            }
        if 'shield_weapon' in config:
            existing['shield_weapon'] = {
                **{k: v for k, v in config['shield_weapon'].items() if k not in ('enhancement', 'abilities')},
                'enhancement': _number(params, 'existing_shield_enhancement', 0, errors, 0, 5),
                'abilities': picks['existing_shield_abilities'],
            }
        config['existing'] = existing
    custom = {'name': params.get('name', '')[:120], 'description': params.get('description', '')[:2000]}
    budget = None
    if params.get('budget', ''):
        try:
            budget = Decimal(params['budget'])
            if not budget.is_finite() or budget < 0 or budget > 1000000000 or budget.as_tuple().exponent < -2:
                raise ValueError
        except (InvalidOperation, ValueError):
            errors.append(_('Enter a nonnegative budget with at most two decimal places.'))
            budget = None
    books = params.getlist('books')[:100]
    return config, custom, budget, books, picks, errors


def _catalog(locale):
    from dnd.models import Item
    from dnd.tools.forge_equipment import EQUIPMENT, MATERIALS
    from dnd.tools.forge_data import ABILITIES
    # Public data adapter is deliberately separate from the calculation engine.
    abilities = deepcopy([a for a in ABILITIES.values() if a.get('selectable', True)])
    equipment = []
    missing = [row for row in EQUIPMENT.values() if not row.get('catalog_ids')]
    identities = {}
    for item in Item.objects.filter(
        type=Item.ItemType.MUNDANE,
        rulebook_id__in={source['book_id'] for row in missing for source in row.get('sources', []) if source.get('book_id')},
        name__in={row['name'] for row in missing},
    ).select_related('rulebook'):
        identities.setdefault((item.rulebook_id, item.name), []).append(item)
    for key, row in EQUIPMENT.items():
        entry = deepcopy(dict(row, key=str(key), label=str(row.get('name_pt') or row.get('name', key)) if locale == 'pt-br' else str(row.get('name', key))))
        if not entry.get('catalog_ids'):
            candidates = {item.pk: item for source in row.get('sources', [])
                          for item in identities.get((source.get('book_id'), row['name']), [])}
            if len(candidates) == 1:
                item = next(iter(candidates.values()))
                entry['catalog_ids'] = [item.pk]
                entry['catalog_url'] = item.get_absolute_url()
                if row.get('pack_quantity', 1) > 1:
                    entry['catalog_quantity'] = row['pack_quantity']
        equipment.append(entry)
    materials = [dict(row, key=str(key), label=str(row.get('name_pt') or row.get('name', key)) if locale == 'pt-br' else str(row.get('name', key))) for key, row in MATERIALS.items()]
    for row in abilities:
        row['key'] = str(row['id'])
        row['label'] = str(row.get('name_pt') or row.get('name')) if locale == 'pt-br' else str(row.get('name'))
        row['description'] = str(row.get('description_pt_plain') or row.get('description_pt') or row.get('description_plain') or row.get('description', '')) if locale == 'pt-br' else str(row.get('description_plain') or row.get('description', ''))
        row['url'] = _localized_link(row.get('url'), locale)
    return sorted(equipment, key=lambda x: x['label'].casefold()), materials, abilities


def _safe_link(value):
    # Catalog links are internal and curated; reject schemes/protocol-relative links.
    if not isinstance(value, str) or any(c in value for c in ('\n', '\r', '\\')):
        return ''
    if value.startswith('/') and not value.startswith('//'):
        return value
    try:
        parsed = urlsplit(value)
    except ValueError:
        return ''
    return value if parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password else ''


def _localized_link(value, locale):
    value = _safe_link(value)
    if locale == 'pt-br' and value.startswith('/') and not value.startswith('/pt-br/'):
        return '/pt-br' + value
    return value


def _display_value(value, locale):
    if isinstance(value, list):
        return ', '.join(_display_value(v, locale) for v in value)
    if isinstance(value, dict):
        if 'name' in value:
            return str(value['name_pt']) if locale == 'pt-br' and value.get('name_pt') else _label(value['name'], locale)
        if 'en' in value:
            return _label(value, locale)
        labels = {'dice': 'Dice', 'type': 'Type', 'amount': 'Amount', 'activation': 'Activation',
                  'critical_multiplied': 'Multiplied on a critical hit', 'condition': 'Condition'}
        values = []
        for key, content in value.items():
            if key == 'activation' and content == 'command':
                content = _('Command word')
            elif key == 'type' and isinstance(content, str):
                content = _(content.capitalize())
            values.append('%s: %s' % (_(labels.get(key, str(key).replace('_', ' ').capitalize())), _display_value(content, locale)))
        return '; '.join(values)
    if value is None:
        return _('Not specified')
    if isinstance(value, bool):
        return _('Yes') if value else _('No')
    return _(str(value))


STAT_LABELS = {
    'damage': 'Damage', 'damage_small': 'Small damage', 'damage_medium': 'Medium damage',
    'critical': 'Critical', 'weight_lb': 'Weight (lb)', 'weight_kg': 'Weight (kg)',
    'armor_bonus': 'Armor bonus', 'shield_bonus': 'Shield bonus', 'max_dex_bonus': 'Maximum Dexterity bonus',
    'armor_check_penalty': 'Armor check penalty', 'arcane_spell_failure': 'Arcane spell failure',
    'speed_30': 'Speed (base 30 ft.)', 'speed_20': 'Speed (base 20 ft.)', 'range_increment': 'Range increment',
    'enhancement': 'Enhancement bonus', 'effective_bonus': 'Effective bonus',
    'attack_bonus': 'Item attack modifier', 'damage_bonus': 'Item damage modifier',
    'hardness': 'Hardness', 'hit_points': 'Hit points', 'damage_type': 'Damage type',
    'strength_attack': 'Strength contribution to attack', 'strength_damage': 'Strength contribution to damage',
    'dexterity_attack': 'Dexterity contribution to attack', 'quantity': 'Quantity', 'size': 'Size',
    'kind': 'Equipment type', 'category': 'Category', 'handedness': 'Wielding',
    'damage_types': 'Damage types', 'damage_relation': 'Damage type combination',
    'range_ft': 'Range increment (ft.)', 'max_dex': 'Maximum Dexterity bonus',
    'arcane_failure': 'Arcane spell failure (%)', 'nonlethal': 'Nonlethal damage', 'reach': 'Reach',
    'enhancement_ac': 'Enhancement to AC', 'total_armor_bonus': 'Total armor or shield bonus',
    'enhancement_attack': 'Item bonus to attack', 'enhancement_damage': 'Item bonus to damage',
    'actual_bonus': 'Enhancement bonus', 'equivalent_bonus': 'Equivalent bonus for pricing',
    'ability_attack': 'Attribute contribution to attack', 'base_attack_bonus': 'Base attack bonus',
    'damage_modifier': 'Damage modifier', 'composite_strength_penalty': 'Insufficient Strength penalty',
    'material': 'Material', 'masterwork': 'Masterwork', 'total_weight_lb': 'Total weight (lb)',
    'material_hp_per_inch': 'Material hit points per inch', 'damage_reduction': 'Damage reduction',
    'effective_category': 'Effective armor category', 'proficiency_category': 'Proficiency required',
    'ignores_hardness_below': 'Ignores hardness below', 'druid_compatible': 'Suitable for druids',
    'material_damage_modifier': 'Material damage modifier', 'ability_effects': 'Special ability effects',
    'armor_dex_contribution': 'Dexterity contribution allowed by this armor',
    'usage_conditions': 'Conditions of use', 'power_resistance': 'Power resistance',
    'spell_resistance': 'Spell resistance', 'craft_template': 'Craft tradition',
    'attack_mode': 'Attack mode', 'ability_damage_modifier': 'Attribute contribution to damage',
    'conditional_bonus_damage': 'Conditional extra damage', 'energy_resistance': 'Energy resistance',
    'land_speed_enhancement_ft': 'Land speed enhancement (ft.)',
}

REQUIREMENT_LABELS = {'caster_level': 'Minimum crafter level', 'listed_caster_level': 'Listed item caster or manifester level',
                      'manifester_level': 'Minimum manifester level',
                      'feats': 'Feats', 'spells': 'Spells', 'other': 'Other requirements'}


def _stat_rows(statistics, locale):
    rows = []
    for key, value in statistics.items():
        if key in ('equipment_id', 'heads', 'shield_weapon', 'armor_spikes', 'ability_effects') or value == []:
            continue
        if key == 'damage_relation' and len(statistics.get('damage_types', [])) < 2:
            continue
        if key == 'range_ft' and not value:
            continue
        if key == 'attack_bonus':
            label = _('Attack bonus including base attack bonus')
        else:
            label = _(STAT_LABELS.get(key, key.replace('_', ' ').capitalize()))
        if value is None:
            value = _('No maximum') if key == 'max_dex' else _('Not supplied') if key == 'base_attack_bonus' else _('Not specified')
        elif key in ('speed_30', 'speed_20') and not value:
            continue
        elif key in ('kind', 'category', 'handedness', 'material', 'effective_category', 'proficiency_category', 'attack_mode'):
            value = _(str(value).replace('_', ' ').capitalize())
        elif key == 'damage_types':
            value = ', '.join(_(str(v).capitalize()) for v in value)
        elif key == 'damage_relation':
            value = _(str(value))
        elif key == 'size':
            value = _({'F': 'Fine', 'D': 'Diminutive', 'T': 'Tiny', 'S': 'Small', 'M': 'Medium',
                        'L': 'Large', 'H': 'Huge', 'G': 'Gargantuan', 'C': 'Colossal'}.get(value, str(value)))
        rows.append({'label': label, 'value': _display_value(value, locale)})
    return rows


def _quote(config, custom, budget, books, locale, abilities, errors):
    from dnd.tools.forge import calculate_forge
    result = calculate_forge(config, abilities={a['key']: a for a in abilities}) if config['equipment_id'] else None
    if result:
        result = dict(result)
        if errors:
            result.update(valid=False, prices=None)
        ability_names = {a['key']: a['label'] for a in abilities}
        messages = [(_(e.get('message', '')) + (' — ' + ability_names.get(str(e['ability_id']), str(e['ability_id'])) if e.get('ability_id') else '')) if isinstance(e, dict) else _(str(e)) for e in result.get('errors', [])]
        warnings = [_(e.get('message', '')) if isinstance(e, dict) else _(str(e)) for e in result.get('warnings', [])]
        result['display_errors'] = errors + messages
        result['display_warnings'] = warnings
        stats = result.get('statistics', {})
        result['stat_rows'] = _stat_rows(stats, locale)
        summary_keys = ('damage', 'critical', 'total_armor_bonus', 'enhancement_attack', 'enhancement_damage', 'total_weight_lb')
        result['stat_summary'] = _stat_rows({k: stats[k] for k in summary_keys if k in stats}, locale)
        result['stat_groups'] = [{'label': _('Head %(number)s') % {'number': n + 1}, 'rows': _stat_rows(s, locale)}
                                 for n, s in enumerate(stats.get('heads', []))]
        if stats.get('shield_weapon'):
            result['stat_groups'].append({'label': _('Shield weapon'), 'rows': _stat_rows(stats['shield_weapon'], locale)})
        if stats.get('armor_spikes'):
            result['stat_groups'].append({'label': _('Armor spikes'), 'rows': _stat_rows(stats['armor_spikes'], locale)})
        requirements = result.get('requirements', {})
        source_requirements = requirements.get('source_requirements', [])
        result['requirement_sources'] = []
        for source in source_requirements:
            ability = next((a for a in abilities if a['key'] == str(source.get('ability_id'))), {})
            req = ability.get('creation_requirements') or {}
            text = req.get('text_pt') if locale == 'pt-br' else None
            result['requirement_sources'].append({'label': ability.get('label', _('Special ability')),
                                                  'text': text or source.get('text', ''),
                                                  'original_english': locale == 'pt-br' and not text})
        rows = []
        for key, value in requirements.items():
            if key not in REQUIREMENT_LABELS or (key.endswith('level') and not value):
                continue
            if key == 'other':
                source_texts = {s.get('text', '') for s in source_requirements}
                value = [v for v in value if not isinstance(v, str) or v not in source_texts]
            rows.append({'label': _(REQUIREMENT_LABELS[key]), 'value': _display_value(value, locale) or _('None listed')})
        result['requirement_rows'] = rows
        result['formula_rows'] = [{'label': _(str(k).replace('_', ' ').capitalize()), 'value': _(v)}
                                  for k, v in result.get('formulas', {}).items()]
        for component in result.get('components', []):
            component['label'] = _({'primary': 'Primary component', 'secondary': 'Second head', 'shield_weapon': 'Shield weapon', 'armor_spikes': 'Armor spikes'}.get(component.get('code'), 'Component'))
        seen_sources, sources = set(), []
        for source in result.get('sources', []):
            source['url'] = _localized_link(source.get('url'), locale)
            source['display_label'] = source.get('book') or source.get('label') or _('Source')
            key = (str(source['display_label']), str(source.get('page')), source['url'])
            if key not in seen_sources:
                sources.append(source)
                seen_sources.add(key)
        result['sources'] = sources
        result['budget'] = None
        prices = result.get('prices')
        if result.get('valid') and prices and budget is not None:
            cost = prices.get('upgrade_market_gp') if config.get('existing') else prices.get('market_gp')
            if cost is not None:
                remainder = budget - Decimal(str(cost))
                result['budget'] = {'limit': str(budget), 'remaining': str(abs(remainder)), 'within': remainder >= 0}
    return result


def _source_book_key(source):
    return str(source.get('book_id') or source.get('id') or source.get('book') or '')


def _book_policy_errors(config, books, equipment, materials, abilities, templates):
    """Apply one policy to current and signed prior configurations, including bases."""
    if not books:
        return []
    allowed = set(books)
    equipment = {e['key']: e for e in equipment}
    materials = {m['key']: m for m in materials}
    abilities = {a['key']: a for a in abilities}
    errors = []

    def check(row):
        if not row:
            return  # Unknown identities are rejected by the rules engine.
        if not {_source_book_key(s) for s in row.get('sources', [])}.intersection(allowed):
            errors.append(_('A selected option is outside the allowed sourcebooks: %(name)s.') % {
                'name': row.get('label') or row.get('name') or row.get('id')})

    def walk(part):
        if not isinstance(part, dict):
            return
        if part.get('equipment_id'):
            check(equipment.get(part['equipment_id']))
        if part.get('material') and part['material'] != 'standard':
            check(materials.get(part['material']))
        if part.get('craft_template'):
            check(templates.get(part['craft_template']))
        for key in part.get('abilities', []):
            check(abilities.get(key))
        for child in ('secondary', 'shield_weapon', 'armor_spikes', 'existing'):
            walk(part.get(child))

    walk(config)
    return list(dict.fromkeys(errors))


@csrf_exempt  # Calculations/exports are read-only; account writes remain in phpBB with CSRF.
@require_http_methods(['GET', 'POST'])
def forge_view(request):
    if request.method == 'POST':
        try:
            content_length = int(request.META.get('CONTENT_LENGTH') or 0)
        except (TypeError, ValueError):
            return JsonResponse({'error': _('Invalid Forge handoff.')}, status=400)
        if content_length > MAX_HANDOFF_BODY:
            return JsonResponse({'error': _('This configuration is too long. Remove some options and try again.')}, status=413)
        allowed = {'forge_query', 'saved_id', 'saved_revision', 'visual_model', 'visual_intensity',
                   'visual_duration', 'visual_art_tier', 'visual_effects', 'visual_effect', 'visual_follow_equipment', 'visual_effect_intensities'}
        if 'forge_query' in request.POST:
            if (set(request.POST) - allowed or not request.POST['forge_query'] or
                    any(len(request.POST.getlist(key)) != 1 for key in request.POST
                        if key != 'visual_effects')):
                return JsonResponse({'error': _('Invalid Forge handoff.')}, status=400)
            params = QueryDict(request.POST['forge_query'], mutable=True)
            if any(key in params for key in allowed - {'forge_query'}):
                return JsonResponse({'error': _('Invalid Forge handoff.')}, status=400)
            for key in allowed - {'forge_query'}:
                params.setlist(key, request.POST.getlist(key))
            identity_required = True
        else:
            # Native forms and live recalculation keep private text in the body.
            params = request.POST
            identity_required = any(params.get(key) for key in ('saved_id', 'saved_revision'))
        if identity_required:
            for key in ('saved_id', 'saved_revision'):
                value = params.get(key, '')
                if (len(params.getlist(key)) != 1 or not 1 <= len(value) <= 10 or
                        not value.isascii() or not value.isdigit() or not 0 < int(value) <= 2147483647):
                    return JsonResponse({'error': _('Invalid Forge handoff.')}, status=400)
    else:
        params = request.GET
    locale = 'pt-br' if getattr(request, 'LANGUAGE_CODE', '') == 'pt-br' else 'en'
    config, custom, budget, books, picks, errors = parse_forge_params(params)
    try:
        equipment, materials, abilities = _catalog(locale)
    except ImportError:
        return JsonResponse({'error': _('The forge catalog is being prepared. Please try again shortly.')}, status=503)
    catalog_item = params.get('catalog_item', '')
    catalog_notice, initial_search = '', ''
    if catalog_item and not config['equipment_id']:
        from dnd.tools.forge_equipment import CATALOG_CONFIGS, CATALOG_UNSUPPORTED
        preset = CATALOG_CONFIGS.get(catalog_item)
        matches = [e for e in equipment if catalog_item in [str(pk) for pk in e.get('catalog_ids', [])]]
        if preset:
            config.update(deepcopy(preset))
            if not config['equipment_id']:
                catalog_notice = _('The catalog option is selected. Choose the equipment it will be applied to.')
        elif len(matches) == 1:
            config['equipment_id'] = matches[0]['key']
        elif any(str(a.get('id')) == catalog_item for a in abilities):
            config['abilities'] = list(dict.fromkeys(config['abilities'] + [catalog_item]))
            picks['abilities'] = config['abilities']
            catalog_notice = _('The catalog option is selected. Choose the equipment it will be applied to.')
        elif any(str(a.get('catalog_id')) == catalog_item for a in abilities):
            variants = [a for a in abilities if str(a.get('catalog_id')) == catalog_item]
            initial_search = variants[0]['label'].split('(')[0].strip()
            catalog_notice = _('This entry has several variants. Choose equipment, then select the specific variant below.')
        elif any(catalog_item in [str(i) for i in m.get('catalog_ids', [])] for m in materials):
            config['material'] = next(m['key'] for m in materials if catalog_item in [str(i) for i in m.get('catalog_ids', [])])
            catalog_notice = _('The catalog option is selected. Choose the equipment it will be applied to.')
        elif catalog_item in CATALOG_UNSUPPORTED:
            reason = CATALOG_UNSUPPORTED[catalog_item]['reason']
            if reason == 'ambiguous_light_or_heavy_mace':
                errors.append(_('This catalog entry does not distinguish a light or heavy mace. Choose the matching equipment explicitly.'))
            else:
                errors.append(_('This catalog entry needs an edition conversion before it can be priced here.') if reason == 'edition_30_requires_conversion' else _('This catalog entry is not a supported forge equipment base.'))
        else:
            errors.append(_('This catalog item has no verified forge configuration. Choose its exact equipment explicitly.'))
    chosen = next((e for e in equipment if e['key'] == config['equipment_id']), None)
    if chosen and chosen.get('kind') == 'armor' and 'shield_weapon' in config:
        if config['shield_weapon'].get('equipment_id') != 'spiked_armor':
            errors.append(_('Choose armor spikes for this armor’s weapon component.'))
        config['armor_spikes'] = config.pop('shield_weapon')
        if config.get('existing', {}).get('shield_weapon'):
            config['existing']['armor_spikes'] = config['existing'].pop('shield_weapon')
    if chosen and chosen.get('ammunition') and 'quantity' not in params:
        from_catalog = catalog_item in [str(pk) for pk in chosen.get('catalog_ids', [])]
        config['quantity'] = chosen.get('catalog_quantity', 50) if from_catalog else 50
    ability_map = {a['key']: a for a in abilities}
    from dnd.tools.forge_equipment import CRAFT_TEMPLATES
    selected = []
    for slot in SLOTS:
        for key in picks[slot]:
            a = ability_map.get(key)
            if a:
                selected.append(dict(a, slot=slot, slot_label=_(SLOT_LABELS[slot])))
    errors += _book_policy_errors(config, books, equipment, materials, abilities, CRAFT_TEMPLATES)
    result = _quote(config, custom, budget, books, locale, abilities, errors)
    from dnd.tools.forge import compatible_abilities, compatible_materials
    compatibility = {}
    material_compatibility = {}
    for slot, slot_config in (
        ('abilities', config), ('secondary_abilities', dict(config, **config.get('secondary', {}), component='secondary')),
        ('shield_abilities', dict(config, **(config.get('shield_weapon') or config.get('armor_spikes') or {}))),
    ):
        options = compatible_abilities(slot_config, abilities={a['key']: a for a in abilities})
        compatibility[slot] = [str(key) for key, row in options.items() if row.get('compatible') or row.get('status') == 'manual_review']
        compatibility['existing_' + slot] = compatibility[slot]
        material_compatibility[slot] = [str(key) for key, row in compatible_materials(slot_config).items() if row.get('compatible')]
    comparison, comparison_error = None, ''
    token = params.get('compare', '')
    if token:
        try:
            if len(token) > 16000:
                raise signing.BadSignature
            prior = signing.loads(token, salt=COMPARE_SALT)
            prior_errors = _book_policy_errors(prior['config'], books, equipment, materials, abilities, CRAFT_TEMPLATES)
            comparison = _quote(prior['config'], prior['custom'], budget, books, locale, abilities, prior_errors)
            if comparison:
                comparison['custom_name'] = prior['custom'].get('name', '')
                comparison['is_upgrade'] = bool(prior['config'].get('existing'))
                if comparison.get('valid') and result and result.get('valid') and bool(config.get('existing')) == comparison['is_upgrade']:
                    price_key = 'upgrade_market_gp' if comparison['is_upgrade'] else 'market_gp'
                    difference = Decimal(result['prices'][price_key]) - Decimal(comparison['prices'][price_key])
                    result['comparison_difference'] = {'amount': str(abs(difference)), 'increased': difference > 0, 'equal': difference == 0}
        except (signing.BadSignature, KeyError, TypeError, ValueError):
            comparison_error = _('The comparison could not be restored. Pin the current configuration again.')
    state = {'config': config, 'custom': custom}
    quote_token = signing.dumps(state, salt=COMPARE_SALT, compress=True) if result and result.get('valid') else ''
    context = {
        'post_fields': [(key, value) for key, values in params.lists()
                        if key not in ('export', 'format', 'partial') for value in values],
        'config': config, 'custom': custom, 'budget_value': params.get('budget', ''),
        'item_name': custom['name'] or (chosen['label'] if chosen else config['equipment_id']),
        'equipment': equipment, 'materials': materials, 'chosen': chosen, 'catalog_abilities': abilities,
        'selected': selected, 'picks': picks, 'result': result, 'errors': errors,
        'comparison': comparison, 'comparison_error': comparison_error, 'compare_token': token,
        'quote_token': quote_token, 'operation': params.get('operation', 'new'),
        'catalog_notice': catalog_notice, 'initial_search': initial_search,
        'weapon_component': config.get('shield_weapon') or config.get('armor_spikes') or {},
        'existing_weapon_component': config.get('existing', {}).get('shield_weapon') or config.get('existing', {}).get('armor_spikes') or {},
        'enhancement_values': range(6), 'book_selection': books,
        'sizes': [('F', _('Fine')), ('D', _('Diminutive')), ('T', _('Tiny')), ('S', _('Small')), ('M', _('Medium')),
                  ('L', _('Large')), ('H', _('Huge')), ('G', _('Gargantuan')), ('C', _('Colossal'))],
        'endpoint': reverse('tools_forge'), 'LANGUAGE_CODE': locale,
        'shield_equipment': [e for e in equipment if e['key'] in ('shield_light', 'shield_heavy', 'spiked_shield_light', 'spiked_shield_heavy', 'spiked_armor')],
        'bootstrap': {'equipment': [{k: e.get(k) for k in ('key', 'id', 'label', 'kind', 'category', 'double', 'ammunition', 'composite', 'shield_weapon')} for e in equipment],
                      'sourcebooks': list({_source_book_key(s): {'id': _source_book_key(s), 'label': s.get('book') or s.get('label') or _source_book_key(s)}
                                          for row in equipment + materials + abilities + list(CRAFT_TEMPLATES.values())
                                          for s in row.get('sources', []) if _source_book_key(s)}.values()),
                      'abilities': [{**{k: a.get(k) for k in ('key', 'name', 'label', 'description', 'url', 'bonus_equivalent', 'fixed_gp', 'manual_conditions', 'price_label', 'requires_abilities', 'requires_any_abilities')},
                                     'sources': [{k: s.get(k) for k in ('book_id', 'book', 'page')} for s in a.get('sources', [])]} for a in abilities],
                      'locale': locale, 'books': books, 'private_transport': request.method == 'POST',
                      'compatibility': compatibility, 'material_compatibility': material_compatibility},
    }
    from dnd.tools.forge_visual_ui import visual_context
    from dnd.tools.forge_visual_catalog import visual_catalog
    context['visual'] = visual_context(params, chosen)
    catalog_visual = visual_catalog(config, locale)
    catalog_visual['families'] = [{key: family.get(key) for key in ('id', 'label', 'treatment', 'catalog_count')}
                                  for family in catalog_visual['families']]
    context['bootstrap']['visual'] = context['visual']
    context['bootstrap']['visual_catalog'] = catalog_visual
    context['bootstrap']['current'] = {'configuration': config, 'custom': custom,
                                     'valid': bool(result and result.get('valid'))}
    export = params.get('export')
    if export:
        if not result or not result.get('valid'):
            return JsonResponse({'error': _('Resolve the invalid choices before exporting.')}, status=400)
        payload = {'schema': 'dndtools.forge.v1', 'configuration': config, 'custom': custom, 'result': result,
                   'visual': context['visual']['state']}
        if export == 'json':
            response = JsonResponse(payload, json_dumps_params={'ensure_ascii': False, 'indent': 2})
            response['Content-Disposition'] = 'attachment; filename="forge-item.json"'
        elif export == 'html':
            response = render(request, 'dnd/tools/forge_export.html', context)
            response['Content-Disposition'] = 'inline; filename="forge-item.html"'
        else:
            return JsonResponse({'error': _('Unknown export format.')}, status=400)
        response['Cache-Control'] = 'private, no-store'
        response['Referrer-Policy'] = 'no-referrer'
        response['X-Content-Type-Options'] = 'nosniff'
        return response
    if params.get('format') == 'json':
        response = JsonResponse({'html': render_to_string('dnd/tools/forge_result.html', context, request=request),
                                 'valid': bool(result and result.get('valid')), 'quote_token': quote_token,
                                 'configuration': config, 'result': result, 'compatibility': compatibility,
                                 'material_compatibility': material_compatibility, 'visual_catalog': catalog_visual})
    elif params.get('partial') == '1':
        response = render(request, 'dnd/tools/forge_body.html', context)
    else:
        response = render(request, 'dnd/tools/forge.html', context)
    response['Cache-Control'] = 'private, no-store'
    response['Referrer-Policy'] = 'no-referrer'
    return response
