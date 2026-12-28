from django.db.models import CharField, Q
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast, Collate
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _, pgettext_lazy

from dnd.models import CharacterClass, Item, PublishedTranslation, Race, Spell, SpellClassLevel
from dnd.tools import abilities, pricing

COLLATION = 'utf8mb4_0900_ai_ci'
CLASS_PRIORITY = ('wizard', 'sorcerer', 'cleric', 'druid', 'bard', 'paladin', 'ranger')
ARCANE_CLASSES = frozenset({'wizard', 'sorcerer', 'bard'})
DIVINE_CLASSES = frozenset({'cleric', 'druid', 'paladin', 'ranger'})
SPELL_KIND_LABELS = {'scroll': _('Scroll'), 'potion': _('Potion'), 'wand': _('Wand')}
ABILITY_LABELS = {
    'str': (_('Strength'), pgettext_lazy('ability', 'STR')),
    'dex': (_('Dexterity'), pgettext_lazy('ability', 'DEX')),
    'con': (_('Constitution'), pgettext_lazy('ability', 'CON')),
    'int': (_('Intelligence'), pgettext_lazy('ability', 'INT')),
    'wis': (_('Wisdom'), pgettext_lazy('ability', 'WIS')),
    'cha': (_('Charisma'), pgettext_lazy('ability', 'CHA')),
}
FULL_COST_PRESETS = (300, 150)
SEARCH_LIMIT = 10


def _int_param(request, name, default, low, high):
    try:
        value = int(request.GET.get(name, ''))
    except ValueError:
        return default
    return min(max(value, low), high)


def _pk_param(request, name):
    value = request.GET.get(name, '')
    return int(value) if value.isdigit() else None


def _pt_names(request, resource, pks):
    """Published PT-BR names; like catalog listings, a stale digest keeps the name."""
    if request.LANGUAGE_CODE != 'pt-br' or not pks:
        return {}
    rows = PublishedTranslation.objects.filter(resource=resource, locale='pt-br', target_pk__in=list(pks))
    return {row.target_pk: row.payload['name'] for row in rows if row.payload.get('name')}


def _named(request, objects, resource=None):
    names = _pt_names(request, resource or type(objects[0]).__name__, [obj.pk for obj in objects]) if objects else {}
    for obj in objects:
        obj.display_name = names.get(obj.pk, obj.name)
        obj.english_name = obj.name if obj.display_name != obj.name else ''
    return objects


def _search(request, model, query, queryset=None):
    query = query.strip()[:80]
    if len(query) < 2:
        return []
    pt_ids = []
    if request.LANGUAGE_CODE == 'pt-br':
        pt_ids = list(PublishedTranslation.objects.filter(resource=model.__name__, locale='pt-br').alias(
            _pt=Collate(Cast(KeyTextTransform('name', 'payload'), CharField()), COLLATION),
        ).filter(_pt__contains=query).values_list('target_pk', flat=True)[:200])
    queryset = (queryset if queryset is not None else model.objects.all()).select_related('rulebook')
    queryset = queryset.alias(_name=Collate('name', COLLATION)).filter(Q(_name__contains=query) | Q(pk__in=pt_ids))
    objects = _named(request, list(queryset[:80]), model.__name__)
    folded = query.casefold()

    def rank(obj):
        names = (obj.display_name.casefold(), obj.name.casefold())
        return (folded not in names, not any(name.startswith(folded) for name in names),
                len(obj.display_name), obj.display_name)

    return sorted(objects, key=rank)[:SEARCH_LIMIT]


def _render_tool(request, template, context):
    partial = request.GET.get('partial') == '1'
    context['partial'] = partial
    response = render(request, template % ('_body' if partial else ''), context)
    if partial:
        response['Cache-Control'] = 'private, no-store'
        response['X-Robots-Tag'] = 'noindex'
    return response


def tools_index(request):
    return render(request, 'dnd/tools/index.html')


def _is_personal(spell):
    spell_range = (spell.range or '').strip().casefold()
    return spell_range.startswith('personal') and ' or ' not in spell_range


def _class_options(request, spell):
    if spell is None:
        classes = _named(request, list(CharacterClass.objects.filter(slug__in=CLASS_PRIORITY)))
        return [{'slug': cls.slug, 'name': cls.display_name, 'level': None} for cls in
                sorted(classes, key=lambda cls: CLASS_PRIORITY.index(cls.slug))]
    rows = list(SpellClassLevel.objects.filter(spell=spell).select_related('character_class')
                .exclude(character_class__slug__in=pricing.NON_SPELL_CLASSES))
    classes = _named(request, [row.character_class for row in rows])
    options = [{'slug': row.character_class.slug, 'name': row.character_class.display_name, 'level': row.level}
               for row in rows]
    return sorted(options, key=lambda option: (
        CLASS_PRIORITY.index(option['slug']) if option['slug'] in CLASS_PRIORITY else len(CLASS_PRIORITY),
        option['name'].casefold())) if classes else []


def _spell_context(request):
    spell = None
    spell_id = _pk_param(request, 'spell')
    if spell_id:
        spell = Spell.objects.select_related('rulebook', 'school').filter(pk=spell_id).first()
        if spell:
            _named(request, [spell])
    query = request.GET.get('q', '').strip()[:80]
    candidates = [] if spell else _search(request, Spell, query)
    options = _class_options(request, spell)
    if spell and not options:
        options = _class_options(request, None)
        spell_has_levels = False
    else:
        spell_has_levels = spell is not None
    by_slug = {option['slug']: option for option in options}
    selected = by_slug.get(request.GET.get('cls')) or (options[0] if options else None)
    if spell_has_levels:
        level = selected['level']
    else:
        level = _int_param(request, 'level', 1, 0, 9)
    class_slug = selected['slug'] if selected else ''
    min_cl, exact = pricing.minimum_caster_level(class_slug, level)
    signature = '%s:%s:%s' % (spell.pk if spell else '', class_slug, level)
    if request.GET.get('base') == signature:
        caster_level = _int_param(request, 'cl', min_cl, pricing.MIN_CASTER_LEVEL, pricing.MAX_CASTER_LEVEL)
    else:
        caster_level = min_cl
    step = request.GET.get('cl_step')
    if step == 'min':
        caster_level = min_cl
    elif step in ('-1', '1'):
        caster_level = min(max(caster_level + int(step), pricing.MIN_CASTER_LEVEL), pricing.MAX_CASTER_LEVEL)
    material = _int_param(request, 'material', 0, 0, 1_000_000)
    xp = _int_param(request, 'xp', 0, 0, 100_000)
    personal = bool(spell and _is_personal(spell))
    potion_target = pricing.potion_target_status(spell.target, spell.area, spell.effect) if spell else None
    # DMG p. 286 explicitly excludes this spell: the drinker is caster and target.
    shield_other = bool(spell and spell.slug == 'shield-other')
    non_spell = bool(spell and not spell_has_levels and SpellClassLevel.objects.filter(
        spell=spell, character_class__slug__in=pricing.NON_SPELL_CLASSES).exists())
    quotes = []
    for kind in pricing.SPELL_ITEM_KINDS:
        quote = pricing.quote_spell_item(kind, level, caster_level, material, xp, min_cl, personal,
                                        potion_target=potion_target)
        if non_spell:
            quote.problems.append(('not_a_spell', None))
        elif spell and not spell_has_levels:
            quote.checks.append('missing_spell_levels')
        elif not exact:
            quote.checks.append('unknown_progression')
        if kind == 'potion' and shield_other:
            quote.problems.append(('potion_caster_target', None))
        quote.label = SPELL_KIND_LABELS[kind]
        quotes.append(quote)
    return {
        'spell': spell, 'query': query, 'candidates': candidates, 'spell_has_levels': spell_has_levels,
        'class_options': options, 'selected_class': selected, 'spell_level': level,
        'spell_levels': range(10), 'caster_level': caster_level, 'min_caster_level': min_cl,
        'min_caster_level_exact': exact, 'signature': signature, 'material': material, 'xp': xp,
        'quotes': quotes, 'personal_range': personal,
        'magic_tradition': 'arcane' if class_slug in ARCANE_CLASSES else
                           'divine' if class_slug in DIVINE_CLASSES else '',
        'costly_material_hint': bool(spell and spell.material_component and ' gp' in (spell.description or '')),
        'xp_component_hint': bool(spell and spell.xp_component),
        'can_lower_cl': caster_level > pricing.MIN_CASTER_LEVEL,
        'can_raise_cl': caster_level < pricing.MAX_CASTER_LEVEL,
    }


def _item_context(request):
    item = None
    item_id = _pk_param(request, 'item')
    if item_id:
        item = Item.objects.select_related('rulebook').exclude(type=Item.ItemType.MUNDANE).filter(pk=item_id).first()
        if item:
            _named(request, [item])
    query = request.GET.get('q', '').strip()[:80]
    candidates = [] if item else _search(request, Item, query, Item.objects.exclude(type=Item.ItemType.MUNDANE))
    catalog_price = item.price_gp if item and item.price_gp and not item.price_bonus else None
    item_signature = str(item.pk) if item else ''
    changed_item = bool(item and request.GET.get('item_base') != item_signature)
    price = (catalog_price or 0) if changed_item else _int_param(request, 'price', catalog_price or 0, 0, 10_000_000)
    if changed_item:
        full = 0
    elif 'full_preset' in request.GET:
        full = _int_param(request, 'full_preset', 0, 0, 1_000_000)
    else:
        full = _int_param(request, 'full', 0, 0, 1_000_000)
    cost = pricing.item_creation_cost(price, full) if price else None
    return {
        'item': item, 'query': query, 'candidates': candidates, 'price': price, 'full': full,
        'catalog_price': catalog_price, 'cost': cost, 'market_price': price + full,
        'item_signature': item_signature,
        'full_cost_presets': FULL_COST_PRESETS,
        'book_cost': (item.cost_to_create.removesuffix('.') if item and item.cost_to_create
                      and item.cost_to_create != '-' else ''),
    }


def item_creation(request):
    mode = 'item' if request.GET.get('mode') == 'item' else 'spell'
    context = {'mode': mode}
    context.update(_spell_context(request) if mode == 'spell' else _item_context(request))
    return _render_tool(request, 'dnd/tools/item_creation%s.html', context)


def tool_search(request):
    kind = request.GET.get('type')
    if kind == 'item':
        objects = _search(request, Item, request.GET.get('q', ''), Item.objects.exclude(type=Item.ItemType.MUNDANE))
    else:
        objects = _search(request, Spell, request.GET.get('q', ''))
    response = JsonResponse({'results': [
        {'id': obj.pk, 'name': obj.display_name, 'original': obj.english_name, 'book': obj.rulebook.name}
        for obj in objects
    ]})
    response['Cache-Control'] = 'private, no-store'
    return response


def _race_options(request):
    races = _named(request, list(Race.objects.select_related('rulebook__dnd_edition')))
    for race in races:
        race.edition = getattr(race.rulebook.dnd_edition, 'system', '').replace('DnD ', 'D&D ')
    return sorted(races, key=lambda race: (race.edition != 'D&D 3.5', race.edition, race.display_name.casefold()))


def _race_adjustments(race):
    if race is None:
        return {}
    return {ability: getattr(race, ability) for ability in abilities.ABILITIES}


def _apply_op(scores, op):
    ability, _, action = op.partition(':')
    if ability not in abilities.ABILITIES:
        return
    if action in ('up', 'down'):
        delta = 1 if action == 'up' else -1
        if abilities.step_cost(scores[ability], delta) is not None:
            scores[ability] += delta
    elif action == 'swap':
        index = abilities.ABILITIES.index(ability)
        if index:
            previous = abilities.ABILITIES[index - 1]
            scores[ability], scores[previous] = scores[previous], scores[ability]


def ability_scores(request):
    scores = {ability: _int_param(request, ability, abilities.MIN_SCORE, abilities.MIN_SCORE, abilities.MAX_SCORE)
              for ability in abilities.ABILITIES}
    preset = request.GET.get('preset', '')
    if preset in abilities.STANDARD_ARRAYS:
        scores = dict(zip(abilities.ABILITIES, abilities.STANDARD_ARRAYS[preset]))
    elif preset == 'reset':
        scores = dict.fromkeys(abilities.ABILITIES, abilities.MIN_SCORE)
    _apply_op(scores, request.GET.get('op', ''))
    if 'budget_preset' in request.GET:
        budget = _int_param(request, 'budget_preset', abilities.DEFAULT_BUDGET, 0, abilities.MAX_CUSTOM_BUDGET)
    else:
        budget = _int_param(request, 'budget', abilities.DEFAULT_BUDGET, 0, abilities.MAX_CUSTOM_BUDGET)
    races = _race_options(request)
    race = next((race for race in races if race.pk == _pk_param(request, 'race')), None)
    adjustments = _race_adjustments(race)
    final = abilities.final_scores(scores, adjustments)
    spent = abilities.point_buy_total(scores)
    remaining = budget - spent
    rows = []
    for ability in abilities.ABILITIES:
        score = scores[ability]
        up = abilities.step_cost(score, 1)
        down = abilities.step_cost(score, -1)
        name, abbreviation = ABILITY_LABELS[ability]
        rows.append({
            'key': ability, 'name': name, 'abbreviation': abbreviation, 'score': score,
            'cost': abilities.point_buy_cost(score), 'up_cost': up, 'down_refund': -down if down is not None else None,
            'can_raise': up is not None and up <= remaining, 'can_lower': down is not None,
            'adjustment': adjustments.get(ability, 0), 'final': final[ability],
            'modifier': abilities.ability_modifier(final[ability]) if final[ability] is not None else None,
        })
    return _render_tool(request, 'dnd/tools/ability_scores%s.html', {
        'rows': rows, 'budget': budget, 'budgets': abilities.POINT_BUY_BUDGETS, 'spent': spent,
        'remaining': remaining, 'spent_percent': min(100, round(spent * 100 / budget)) if budget else 100,
        'races': races, 'race': race, 'scores': scores,
        'arrays': abilities.STANDARD_ARRAYS, 'point_buy_costs': sorted(abilities.POINT_BUY_COSTS.items()),
    })
