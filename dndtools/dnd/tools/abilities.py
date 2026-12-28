"""Ability score generation rules from the D&D 3.5 Dungeon Master's Guide (p. 169)."""

ABILITIES = ('str', 'dex', 'con', 'int', 'wis', 'cha')
POINT_BUY_COSTS = {8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 6, 15: 8, 16: 10, 17: 13, 18: 16}
MIN_SCORE = min(POINT_BUY_COSTS)
MAX_SCORE = max(POINT_BUY_COSTS)
POINT_BUY_BUDGETS = (15, 22, 25, 28, 32)
DEFAULT_BUDGET = 25
MAX_CUSTOM_BUDGET = 6 * POINT_BUY_COSTS[MAX_SCORE]
STANDARD_ARRAYS = {
    'elite': (15, 14, 13, 12, 10, 8),
    'nonelite': (13, 12, 11, 10, 9, 8),
}

CASTING_ABILITIES = {'wizard': 'int', 'cleric': 'wis', 'druid': 'wis',
                     'paladin': 'wis', 'ranger': 'wis', 'sorcerer': 'cha', 'bard': 'cha'}


def casting_insight(scores, class_slug, spell_level):
    """Attribute prerequisite and base save DC, not access to a spell/class level."""
    ability = CASTING_ABILITIES.get(class_slug)
    if ability is None or not 0 <= spell_level <= 9:
        raise ValueError('Choose a basic casting class and a spell level from 0 to 9.')
    score = scores.get(ability)
    maximum = 6 if class_slug == 'bard' else 4 if class_slug in ('paladin', 'ranger') else 9
    class_has_level = spell_level <= maximum and not (spell_level == 0 and class_slug in ('paladin', 'ranger'))
    meets_ability = score is not None and score >= 10 + spell_level
    return {'ability': ability, 'score': score, 'required': 10 + spell_level,
            'class_has_level': class_has_level, 'meets_ability': meets_ability,
            'dc': 10 + spell_level + ability_modifier(score) if meets_ability and class_has_level else None}


def ability_modifier(score):
    return (score - 10) // 2


def point_buy_cost(score):
    try:
        return POINT_BUY_COSTS[score]
    except KeyError:
        raise ValueError('point buy scores go from %d to %d' % (MIN_SCORE, MAX_SCORE)) from None


def point_buy_total(scores):
    return sum(point_buy_cost(scores[ability]) for ability in ABILITIES)


def step_cost(score, delta):
    """Points needed (or refunded) to move one step; None if the step leaves the table."""
    target = score + delta
    if target not in POINT_BUY_COSTS:
        return None
    return POINT_BUY_COSTS[target] - POINT_BUY_COSTS[score]


def final_scores(scores, adjustments):
    """Apply racial adjustments after the purchase. A None adjustment means the race has no
    such ability (for example, undead without Constitution)."""
    result = {}
    for ability in ABILITIES:
        adjustment = adjustments.get(ability, 0)
        result[ability] = None if adjustment is None else scores[ability] + adjustment
    return result
