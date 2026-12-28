"""Curated artistic associations, never inputs to the Forge rules engine.

IDs refer to the audited publication, not a substring search or an inferred damage
type. A picture can illustrate a property without representing all its mechanics.
In particular, Holy is not positive energy, XPH Psychokinetic is not MIC Force,
and a protective effect does not add damage to attacks.
"""
from django.utils.translation import gettext as _
from .forge_data import ABILITIES


# Grouping counts overlap and are not counts of unique translated records.
# Order follows the product review on 2026-12-28: energy, defensive effects,
# force/light, draining, positive/healing, poison.
FAMILIES = (
    ('fire', 'Fire', 'Flames and rising embers', 'damage', ('145', '146')),
    ('ice', 'Cold', 'Frost crystals and drifting ice', 'damage', ('147', '150')),
    ('lightning', 'Electricity', 'Branching electric arcs', 'damage', ('158', '159')),
    ('acid', 'Acid', 'Corrosive droplets and surface trails', 'damage', ('579', '600')),
    ('sonic', 'Sonic', 'Pressure waves and air distortion', 'damage', ('162', '667', '668')),
    ('protection', 'Protection', 'Layered protective boundaries', 'protection', ('13', '27', '40', '56', '59', '143', '247', '264', '603', '671')),
    ('abjuration', 'Abjuration and dispelling', 'Seals and interrupting patterns', 'dispel', ('311', '609', '610', '360')),
    ('concealment', 'Concealment and illusion', 'Offset images and veiling mist', 'concealment', ('21', '22', '29', '327', '591')),
    ('force', 'Force', 'Translucent fields and outlines', 'force', ('623', '660', '661')),
    ('light', 'Light and illumination', 'Localized illumination and highlights', 'light', ('26', '141', '259', '336', '620', '631')),
    ('negative', 'Negative energy and draining', 'Darkened surfaces and inward spectral particles', 'drain', ('599', '618', '649', '656', '657', '676', '677', '681')),
    ('positive', 'Positive energy', 'Radiating light and ascending motes', 'positive', ('665', '666')),
    ('healing', 'Healing', 'Restorative pulses and ascending particles', 'healing', ('248', '272', '686')),
    ('poison', 'Poison', 'Viscous coating and contact droplets', 'poison', ('688',)),
)
ROLE_LABELS = {
    'damage': 'Energy damage; activation and conditions remain in the property',
    'protection': 'Protection, not additional attack damage',
    'dispel': 'Dispelling or spell protection; the animation is an artistic interpretation',
    'concealment': 'Illusion or concealment; consult the exact property',
    'force': 'Force effect of this publication; not a generic damage bonus',
    'light': 'Light or luminous appearance; not a new damage type',
    'drain': 'Negative energy or draining; no separate necrotic damage type is added',
    'positive': 'Positive energy; not every holy property uses this energy',
    'healing': 'Restores hit points under the conditions of this property',
    'poison': 'Poison with its own activation, saving throw and ability damage',
}


def _selected(config):
    """Only selected properties, including independently enchanted components."""
    for slot, part in [('primary', config)] + [
        (key, config.get(key, {})) for key in ('secondary', 'shield_weapon', 'armor_spikes')
    ]:
        if isinstance(part, dict):
            for ability in part.get('abilities', []):
                yield slot, str(ability)


def _family_ids(family, direct):
    ids = set(direct)
    # Explicit variants are source-reviewed children of energy properties.
    energy = {'fire': 'fire', 'ice': 'cold', 'lightning': 'electricity', 'acid': 'acid', 'sonic': 'sonic'}.get(family)
    if energy:
        for key, ability in ABILITIES.items():
            effects = ability.get('effects') or {}
            if not isinstance(effects, dict):
                continue
            if effects.get('bonus_damage', {}).get('type') == energy:
                ids.add(key)
            if energy in effects.get('energy_resistance', {}):
                ids.add(key)
            # Variant metadata is checked explicitly, not inferred from prose.
            if ability.get('energy_type') == energy:
                ids.add(key)
    return ids


def visual_catalog(config=None, locale='en'):
    selected = list(_selected(config or {}))
    families, matches = [], []
    for family, label, treatment, role, direct in FAMILIES:
        ids = _family_ids(family, direct)
        examples = []
        for key in sorted(ids):
            ability = ABILITIES.get(key)
            if not ability:
                continue
            effects = ability.get('effects') or {}
            is_resistance = isinstance(effects, dict) and bool(effects.get('energy_resistance'))
            defensive_energy = is_resistance or str(ability.get('catalog_id')) == '55'
            actual_role = 'protection' if defensive_energy and family in ('fire', 'ice', 'lightning', 'acid', 'sonic') else role
            link = ability.get('url') or ''
            if locale == 'pt-br' and link.startswith('/') and not link.startswith('/pt-br/'):
                link = '/pt-br' + link
            item = {
                'family': family, 'ability_id': key,
                'label': ability.get('name_pt') if locale == 'pt-br' else ability.get('name'),
                'role': actual_role, 'role_label': _(ROLE_LABELS[actual_role]),
                'url': link, 'sources': ability.get('sources', []),
                'mechanical_effect_granted_by_visual': False,
            }
            item['label'] = item['label'] or ability.get('name', key)
            examples.append(item)
            for slot, chosen in selected:
                if chosen == key:
                    matches.append(dict(item, component=slot))
        families.append({'id': family, 'label': _(label), 'treatment': _(treatment),
                         'examples': examples, 'catalog_count': len({ABILITIES[x['ability_id']].get('catalog_id') for x in examples if ABILITIES[x['ability_id']].get('catalog_id')})})
    return {'families': families, 'matches': matches,
            'cosmetic_notice': _('Visual effects never grant properties, change prices or validate a configuration.')}
