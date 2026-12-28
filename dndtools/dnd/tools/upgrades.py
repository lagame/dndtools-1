"""Magic Item Compendium pp. 233–234: existing items and Table 6–11.

Amounts are price increases, not the gold paid by a crafter. Common effects
are an explicit exception to the general multiple-abilities surcharge.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil

from django.utils.translation import gettext_lazy as _


SLOTS = {
    'arms': _('Arms'), 'body': _('Body'), 'face': _('Face'), 'feet': _('Feet'),
    'hands': _('Hands'), 'head': _('Head'), 'ring': _('Ring'), 'shoulders': _('Shoulders'),
    'throat': _('Throat'), 'torso': _('Torso'), 'waist': _('Waist'),
}


@dataclass(frozen=True)
class CommonEffect:
    label: object
    prices: dict
    slots: tuple
    spell: str


def _squared(values, multiplier):
    return {0: 0, **{value: value * value * multiplier for value in values}}


ABILITY_PRICES = _squared((2, 4, 6), 1000)
COMMON_EFFECTS = {
    'deflection': CommonEffect(_('AC: deflection bonus'), _squared(range(1, 6), 2000),
                               ('body', 'ring', 'shoulders'), 'Shield of Faith'),
    'armor': CommonEffect(_('AC: armor bonus (not an armor enhancement)'), _squared(range(1, 9), 1000),
                          ('arms', 'body'), 'Mage Armor'),
    'natural': CommonEffect(_('AC: enhancement bonus to natural armor'), _squared(range(1, 6), 2000),
                            ('body', 'torso'), 'Barkskin'),
    'cha': CommonEffect(_('Charisma: enhancement bonus'), ABILITY_PRICES, ('head', 'shoulders'), "Eagle's Splendor"),
    'con': CommonEffect(_('Constitution: enhancement bonus'), ABILITY_PRICES, ('throat', 'torso', 'waist'), "Bear's Endurance"),
    'dex': CommonEffect(_('Dexterity: enhancement bonus'), ABILITY_PRICES, ('arms', 'feet', 'hands'), "Cat's Grace"),
    'int': CommonEffect(_('Intelligence: enhancement bonus'), ABILITY_PRICES, ('face', 'head'), "Fox's Cunning"),
    'str': CommonEffect(_('Strength: enhancement bonus'), ABILITY_PRICES, ('arms', 'hands', 'waist'), "Bull's Strength"),
    'wis': CommonEffect(_('Wisdom: enhancement bonus'), ABILITY_PRICES, ('head', 'throat'), "Owl's Wisdom"),
    'energy': CommonEffect(_('Resistance to one energy type'), {0: 0, 5: 4000, 10: 12000, 20: 28000, 30: 44000},
                           ('body', 'ring', 'shoulders', 'torso'), 'Resist Energy'),
    'saves': CommonEffect(_('Saving throws: resistance bonus'), _squared(range(1, 6), 1000),
                          ('shoulders', 'torso'), 'Resistance'),
}
ENERGIES = {'acid': _('Acid'), 'cold': _('Cold'), 'electricity': _('Electricity'),
            'fire': _('Fire'), 'sonic': _('Sonic')}


def creation_for_increase(increase):
    increase = Fraction(increase)
    if increase <= 0:
        raise ValueError('The new price must exceed the old price.')
    return {'increase': increase, 'gp': increase / 2, 'xp': ceil(increase / 25),
            'days': max(1, ceil(increase / 1000))}


def common_effect_cost(effect_key, old, new, slot, *, nonmagical_armor=False):
    effect = COMMON_EFFECTS[effect_key]
    if old not in effect.prices or new not in effect.prices or new <= old:
        raise ValueError('Select a supported improvement.')
    if slot not in effect.slots:
        raise ValueError('The chosen slot is not supported by Table 6–11.')
    if effect_key == 'armor' and nonmagical_armor:
        raise ValueError('Cannot add an armor bonus to an item already giving nonmagical armor or shield AC.')
    result = creation_for_increase(effect.prices[new] - effect.prices[old])
    result.update(old_effect_price=effect.prices[old], new_effect_price=effect.prices[new],
                  surcharge=0, minimum_caster_level=3 * new if effect_key == 'saves' else None)
    return result


def combine_worn_effects(existing_price, added_price):
    """Combine two independent ordinary effects in a shared body slot (MIC p. 233).

    This is deliberately not a recursive formula for arbitrary multi-effect
    bundles or for common effects, armor, weapons, consumables or slotless items.
    """
    if existing_price <= 0 or added_price <= 0:
        raise ValueError('Both effects need positive standalone prices.')
    surcharge = Fraction(min(existing_price, added_price), 2)
    increase = Fraction(added_price) + surcharge
    result = creation_for_increase(increase)
    result.update(surcharge=surcharge, final_price=existing_price + increase)
    return result


def combine_effect_list(effects, slot):
    """Price an explicit list, keeping common effects out of the 50% surcharge.

    Affinity is an adjudicated input, not inferred from a slot name. For an
    already adjusted reference price, normalize the source multiplier before
    applying the destination multiplier. Custom results are estimates (DMG 285).
    """
    if slot not in SLOTS or len(effects) < 2:
        raise ValueError('Choose a worn slot and at least two effects.')
    factors = {'matching': Fraction(1), 'unusual': Fraction(3, 2)}
    rows, common_keys = [], set()
    for effect in effects:
        common = effect.get('common', '')
        if common:
            if common not in COMMON_EFFECTS:
                raise ValueError('Invalid common effect or slot.')
            key = (common, effect.get('energy') if common == 'energy' else '')
            if key in common_keys or (common == 'energy' and effect.get('energy') not in ENERGIES):
                raise ValueError('List each common bonus only once; use its current and desired values.')
            common_keys.add(key)
            rule = COMMON_EFFECTS[common]
            old, new = effect.get('old', 0), effect['new']
            if slot not in rule.slots or old not in rule.prices or new not in rule.prices or new < old or new == 0:
                raise ValueError('Invalid common effect or slot.')
            before, after = Fraction(rule.prices[old]), Fraction(rule.prices[new])
            factor = Fraction(1)
        else:
            if effect['price'] <= 0:
                raise ValueError('Every effect needs a positive reference price.')
            if effect.get('source_affinity') not in factors or effect.get('affinity') not in factors:
                raise ValueError('Confirm source and destination affinity for every ordinary effect.')
            if slot == 'ring' and effect['affinity'] != 'matching':
                raise ValueError('The wondrous-item affinity table does not assign an unusual-affinity surcharge to rings.')
            if effect.get('existing') and effect['source_affinity'] != effect['affinity']:
                raise ValueError('An existing effect must keep its current affinity; this operation adds effects to the same item.')
            factor = factors[effect['affinity']] / factors[effect['source_affinity']]
            after = Fraction(effect['price']) * factor
            before = Fraction(effect['price']) if effect.get('existing') else Fraction(0)
        rows.append({**effect, 'before': before, 'after': after, 'affinity_factor': factor})

    def total(field):
        ordinary = sorted((r[field] for r in rows if not r.get('common') and r[field]), reverse=True)
        common = sum((r[field] for r in rows if r.get('common')), Fraction(0))
        return common + (ordinary[0] + sum(ordinary[1:]) * Fraction(3, 2) if ordinary else 0)

    before, after = total('before'), total('after')
    result = creation_for_increase(after - before)
    result.update(before_price=before, final_price=after, effects=rows,
                  surcharge=after - sum(row['after'] for row in rows))
    return result


def improve_existing_price(old_price, new_price):
    """Difference between validated base magic prices for versions of the same effect."""
    if old_price < 0:
        raise ValueError('Prices cannot be negative.')
    result = creation_for_increase(new_price - old_price)
    result.update(final_price=new_price, surcharge=0)
    return result
