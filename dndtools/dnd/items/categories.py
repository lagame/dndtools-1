"""Share category rules; dual-role equipment can have one breadcrumb and two lists."""

from django.db.models import Case, CharField, Q, Value, When
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from dnd.models import Item


MAGIC = 'magical'
MUNDANE = 'mundane'
BY_BOOK = 'by-rulebook'

# MIC specific armor occupies Body/held, and specific weapons are usually held.
# Keep the printed body slot; use the verified source sections for classification.
MIC_MAGIC = Q(type=Item.ItemType.MAGIC, rulebook__slug='magic-item-compendium')
MIC_WORN_WEAPONS = MIC_MAGIC & Q(slug='gauntlets-of-destruction')  # MIC p.192.
MIC_ARMOR = MIC_MAGIC & (Q(page__range=(16, 23)) | Q(slug__in=(
    'wrapped-tower', 'zombie-hide-armor',  # Both precede the augment section on p.24.
)))
MIC_WEAPONS = (MIC_MAGIC & Q(page__range=(46, 63))) | MIC_WORN_WEAPONS

# Some equipment records have only a general body slot. The canonical slugs below
# identify published equipment or material, independent of the displayed language.
ARMOR = Q(body_slot__slug__in=('armor', 'armor-or-shield')) | Q(slug__in=(
    'padded-armor', 'thistledown-padded-armor', 'githcraft-armor-and-shields',
)) | Q(type=Item.ItemType.MUNDANE, property__slug='shield') | MIC_ARMOR
WEAPONS = Q(body_slot__slug__in=('weapon', 'ammunition')) | Q(slug__in=(
    'dagger', 'longbow', 'quarterstaff',
)) | Q(type=Item.ItemType.MUNDANE, property__slug__in=('weapon', 'melee-weapon', 'ranged-weapon')) | MIC_WEAPONS
ENHANCEMENT = Q(type=Item.ItemType.ENHANCEMENT)
MAGIC_ITEM = Q(type=Item.ItemType.MAGIC)
MAGIC_OR_ENHANCEMENT = MAGIC_ITEM | ENHANCEMENT
RODS = Q(name__istartswith='Rod of ') | Q(slug__in=(
    'immovable-rod', 'python-rod', 'viper-rod', 'metamagic-rod',
)) | Q(name__istartswith='Metamagic Rod,') | Q(
    rulebook__slug='complete-arcane', name__iexact="Warlock's Scepter",
) | Q(rulebook__slug='complete-divine', name__iexact='Chromatic Rod')

# Each leaf has a title, a parent menu, and a database predicate. Order resolves
# overlaps such as a shield with an armor property versus an enhancement alone.
CATEGORIES = {
    'armor-and-shields': (_('Armor and shields'), None, ~ENHANCEMENT & ARMOR),
    'weapons': (_('Weapons'), None, ~ENHANCEMENT & WEAPONS),
    'special-materials': (_('Special materials'), None, Q(type=Item.ItemType.MUNDANE) & (Q(property__slug='special-material') | Q(slug__in=(
        'adamantine', 'darkwood', 'dragonhide', 'iron-cold', 'cold-iron', 'mithral', 'silver-alchemical',
    )) | Q(rulebook__slug='complete-arcane', name__iexact='Starmetal'))),
    'rods': (_('Rods'), MAGIC, MAGIC_ITEM & RODS),
    'rings': (_('Rings'), MAGIC, MAGIC_ITEM & Q(body_slot__slug='ring')),
    'psionic-items': (_('Psionic items'), MAGIC, MAGIC_ITEM & Q(
        rulebook__slug='expanded-psionics-handbook', page__range=(157, 182))),
    # MIC p.24 begins with two specific armor/shield entries before the crystals.
    'augment-crystals': (_('Augment crystals'), MAGIC, MAGIC_ITEM & Q(rulebook__slug='magic-item-compendium') & (
        Q(page__in=(25, 26, 64, 65, 66)) | (Q(page=24) & ~Q(slug__in=('wrapped-tower', 'zombie-hide-armor'))))),
    'worn-magic-items': (_('Worn magic items'), MAGIC, MAGIC_ITEM & Q(body_slot__slug__in=(
        'body', 'arms', 'face', 'feet', 'hands', 'head', 'shoulders', 'throat', 'torso', 'waist',
    ))),
    'wondrous-items': (_('Other wondrous items'), MAGIC, MAGIC_ITEM & (
        Q(property__slug='wondrous-item') | Q(
            rulebook__slug='dungeon-masters-guide-v35', page__range=(246, 268)))),
    'armor-enhancements': (_('Armor and shield enhancements'), MAGIC, ENHANCEMENT & Q(
        property__slug__in=('armor', 'armor-or-shield', 'shield', 'metal-armor', 'light-armor'))),
    'weapon-enhancements': (_('Weapon enhancements'), MAGIC, ENHANCEMENT & Q(
        property__slug__in=('weapon', 'melee-weapon', 'ranged-weapon'))),
}
TITLES = {key: category[0] for key, category in CATEGORIES.items()}
TITLES.update({MAGIC: _('Magical items'), MUNDANE: _('Mundane / alchemical'), BY_BOOK: _('Items by rulebook')})


def classified_items(queryset):
    return queryset.annotate(catalog_category=Case(
        *(When(condition, then=Value(key)) for key, (_, _, condition) in CATEGORIES.items()),
        When(MAGIC_OR_ENHANCEMENT, then=Value(MAGIC)),
        default=Value(BY_BOOK), output_field=CharField(),
    ))


def category_items(queryset, category):
    if category == MAGIC:
        return queryset.filter(MAGIC_OR_ENHANCEMENT)
    if category == MUNDANE:
        return queryset.filter(type=Item.ItemType.MUNDANE)
    if category in ('weapons', 'armor-and-shields'):
        return queryset.filter(CATEGORIES[category][2])
    if category == 'worn-magic-items':
        return queryset.filter(Q(catalog_category=category) | MIC_WORN_WEAPONS)
    return queryset.filter(catalog_category=category)


def category_link(key):
    if key == 'armor-and-shields':
        url = reverse('equipment_armor')
    else:
        url = reverse('item_list_by_rulebook') if key == BY_BOOK else reverse('item_category', args=(key,))
    return {'label': TITLES[key], 'url': url}


def category_path(key):
    parent = CATEGORIES[key][1] if key in CATEGORIES else None
    return [category_link(value) for value in (parent, key) if value]
