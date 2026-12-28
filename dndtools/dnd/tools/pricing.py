"""Magic item pricing rules from the D&D 3.5 Dungeon Master's Guide (pp. 282-288)."""

import math
import re
from dataclasses import dataclass, field
from fractions import Fraction


@dataclass(frozen=True)
class SpellItemKind:
    key: str
    multiplier: int
    charges: int
    max_spell_level: int


SPELL_ITEM_KINDS = {
    'scroll': SpellItemKind('scroll', 25, 1, 9),
    'potion': SpellItemKind('potion', 50, 1, 3),
    'wand': SpellItemKind('wand', 750, 50, 4),
}

# Minimum caster level for each spell level (index = spell level), DMG Table 7-33.
_PROGRESSIONS = {
    'full': (1, 1, 3, 5, 7, 9, 11, 13, 15, 17),
    'spontaneous': (1, 1, 4, 6, 8, 10, 12, 14, 16, 18),
    'bard': (1, 2, 4, 7, 10, 13, 16),
    'half': (None, 2, 4, 5, 7),
}
CLASS_PROGRESSIONS = {
    'wizard': 'full', 'cleric': 'full', 'druid': 'full',
    'sorcerer': 'spontaneous', 'bard': 'bard',
    'paladin': 'half', 'ranger': 'half',
}
# Martial adepts list maneuvers in the spell tables; maneuvers cannot be put in items.
NON_SPELL_CLASSES = frozenset({'swordsage', 'warblade', 'crusader'})

MIN_CASTER_LEVEL = 1
MAX_CASTER_LEVEL = 20


def minimum_caster_level(class_slug, spell_level):
    """Return (caster level, exact). Classes outside the DMG table use the wizard pattern."""
    progression = CLASS_PROGRESSIONS.get(class_slug)
    table = _PROGRESSIONS[progression or 'full']
    if spell_level < len(table) and table[spell_level]:
        return table[spell_level], progression is not None
    return max(1, spell_level * 2 - 1), False


@dataclass
class SpellItemQuote:
    kind: str
    spell_level: int
    caster_level: int
    base_price: Fraction
    component_price: Fraction
    market_price: Fraction
    create_gp: Fraction
    create_xp: Fraction
    days: int
    charges: int
    multiplier: int
    problems: list = field(default_factory=list)
    checks: list = field(default_factory=list)

    @property
    def eligible(self):
        return not self.problems and not self.checks


def potion_target_status(target='', area='', effect=''):
    """Conservative interpretation of the catalog header, not a spell-text rules engine.

    Mixed or missing headers require review. Object-only spells may make oils,
    which are outside this potion calculator.
    """
    target = (target or '').strip().casefold()
    if area or effect:
        return None if target else False
    if not target:
        return None
    if re.search(r'\b(creatures?|humanoids?|animals?|persons?)\b', target):
        return True
    if target == 'you' or re.search(r'\b(objects?|weapons?)\b', target):
        return False
    return None


def quote_spell_item(kind, spell_level, caster_level, material_gp=0, xp_component=0,
                     min_caster_level=1, personal_range=False, potion_target=None):
    """Price a scroll, potion or wand. Problems are (code, value) pairs; the price is still given."""
    item = SPELL_ITEM_KINDS[kind]
    if not 0 <= spell_level <= 9:
        raise ValueError('spell level must be between 0 and 9')
    if not MIN_CASTER_LEVEL <= caster_level <= MAX_CASTER_LEVEL:
        raise ValueError('caster level must be between 1 and 20')
    level_factor = Fraction(1, 2) if spell_level == 0 else Fraction(spell_level)
    base = level_factor * caster_level * item.multiplier
    material = Fraction(material_gp) * item.charges
    xp = Fraction(xp_component) * item.charges
    problems = []
    if spell_level > item.max_spell_level:
        problems.append(('spell_level_too_high', item.max_spell_level))
    if caster_level < min_caster_level:
        problems.append(('caster_level_too_low', min_caster_level))
    if kind == 'potion' and personal_range:
        problems.append(('personal_range', None))
    checks = []
    if kind == 'potion' and not personal_range:
        if potion_target is False:
            problems.append(('potion_target', None))
        elif potion_target is None:
            checks.append('potion_target_unknown')
    return SpellItemQuote(
        kind=kind, spell_level=spell_level, caster_level=caster_level, base_price=base,
        component_price=material + xp * 5, market_price=base + material + xp * 5,
        create_gp=base / 2 + material, create_xp=math.ceil(base / 25) + xp,
        days=1 if kind == 'potion' else max(1, math.ceil(base / 1000)),
        charges=item.charges, multiplier=item.multiplier, problems=problems, checks=checks,
    )


def item_creation_cost(magic_price, full_cost=0, *, round_gold=True):
    """Creation cost of a magic item: half of the magic part in gold, plus parts paid in full
    (masterwork item, special material, costly components), 1/25 of the magic part in XP and
    one day per 1,000 gp of it. Rounded up to whole gp and XP as the item pages do."""
    if magic_price < 0 or full_cost < 0:
        raise ValueError('prices cannot be negative')
    half = Fraction(magic_price) / 2
    gold = math.ceil(half) if round_gold else half
    return {
        'gp': gold + full_cost if round_gold else gold + Fraction(full_cost),
        'xp': math.ceil(Fraction(magic_price) / 25),
        'days': max(1, math.ceil(Fraction(magic_price) / 1000)),
        'magic_gp': gold,
        'full_cost': full_cost,
    }
