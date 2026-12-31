from decimal import Decimal, InvalidOperation
from fractions import Fraction
from urllib.parse import urlencode

from django.db.models import CharField, Q
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast, Collate
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _, pgettext_lazy

from dnd.models import CharacterClass, Feat, Item, PublishedTranslation, Race, Rulebook, Spell, SpellClassLevel
from dnd.localization import localize_record
from dnd.item_requirements import active_row, component_cost
from dnd.tools import abilities, pricing, upgrades

COLLATION = 'utf8mb4_0900_ai_ci'
CLASS_PRIORITY = ('wizard', 'sorcerer', 'cleric', 'druid', 'bard', 'paladin', 'ranger')
ARCANE_CLASSES = frozenset({'wizard', 'sorcerer', 'bard'})
DIVINE_CLASSES = frozenset({'cleric', 'druid', 'paladin', 'ranger'})
SPELL_KIND_LABELS = {'scroll': _('Scroll'), 'potion': _('Potion'), 'wand': _('Wand')}
CREATION_FEATS = {'scroll': ('Scribe Scroll', 1), 'potion': ('Brew Potion', 3), 'wand': ('Craft Wand', 5)}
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


def _money_param(request, name, default=0, high=10_000_000):
    try:
        value = Decimal(request.GET.get(name, ''))
        if not value.is_finite() or value.as_tuple().exponent < -2:
            return default
    except InvalidOperation:
        return default
    return min(max(value, Decimal(0)), Decimal(high))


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


def _reference(request, model, name):
    obj = model.objects.filter(name__iexact=name, rulebook__dnd_edition__system='DnD 3.5').order_by(
        '-rulebook__dnd_edition__core', 'pk').first()
    return _named(request, [obj])[0] if obj else None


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
    material = _money_param(request, 'material', high=1_000_000)
    xp = _int_param(request, 'xp', 0, 0, 100_000)
    component_reviewed = (request.GET.get('component_reviewed') == 'yes' and spell is not None
                          and request.GET.get('component_spell') == str(spell.pk))
    costly_material_hint = bool(spell and spell.material_component and ' gp' in (spell.description or ''))
    component_check_needed = bool(spell and (spell.xp_component or costly_material_hint))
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
        if spell is None:
            quote.checks.append('choose_spell')
        if component_check_needed and not component_reviewed:
            quote.checks.append('costly_components_unknown')
        if kind == 'potion' and shield_other:
            quote.problems.append(('potion_caster_target', None))
        quote.feat_name, quote.creator_minimum = CREATION_FEATS[kind]
        quote.feat = _reference(request, Feat, quote.feat_name)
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
        'costly_material_hint': costly_material_hint,
        'component_reviewed': component_reviewed, 'component_check_needed': component_check_needed,
        'xp_component_hint': bool(spell and spell.xp_component),
        'can_lower_cl': caster_level > pricing.MIN_CASTER_LEVEL,
        'can_raise_cl': caster_level < pricing.MAX_CASTER_LEVEL,
    }


def _created_by_spellcasting(item):
    # Keep the reviewed exception even when the content needs a fresh review.
    published = getattr(item, 'creation_requirements', None) if item else None
    return bool(published and published.source.get('creation_method') == 'spellcasting')


def _item_context(request):
    item = None
    reviewed_full = Decimal(0)
    spellcasting_creation = False
    creation_method_current = False
    item_id = _pk_param(request, 'item')
    if item_id:
        item = Item.objects.select_related('rulebook', 'creation_requirements').exclude(
            type=Item.ItemType.MUNDANE).filter(pk=item_id).first()
        if item:
            requirements = active_row(item)
            spellcasting_creation = _created_by_spellcasting(item)
            creation_method_current = requirements is not None
            if requirements:
                reviewed_full = component_cost(requirements['requirements'])
            _named(request, [item])
            # Use the same fresh translated cost/page as the item's own detail view.
            localize_record(request, item)
    query = request.GET.get('q', '').strip()[:80]
    candidates = [] if item else _search(request, Item, query, Item.objects.exclude(type=Item.ItemType.MUNDANE))
    catalog_price = item.price_gp if item and item.price_gp and not item.price_bonus else None
    base_price = max(Decimal(0), (catalog_price or 0) - reviewed_full)
    item_signature = str(item.pk) if item else ''
    changed_item = bool(item and request.GET.get('item_base') != item_signature)
    price = base_price if changed_item else _money_param(request, 'price', base_price)
    if changed_item:
        full = reviewed_full
    elif 'full_preset' in request.GET:
        full = _int_param(request, 'full_preset', 0, 0, 1_000_000)
    else:
        full = _money_param(request, 'full', reviewed_full, high=1_000_000)
    cost = pricing.item_creation_cost(price, full, round_gold=False) if price and not spellcasting_creation else None
    return {
        'item': item, 'query': query, 'candidates': candidates, 'price': price, 'full': full,
        'catalog_price': catalog_price, 'cost': cost, 'market_price': price + full,
        'item_signature': item_signature,
        'spellcasting_creation': spellcasting_creation, 'creation_method_current': creation_method_current,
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
    if kind in ('item', 'upgrade-item'):
        queryset = (Item.objects.filter(type=Item.ItemType.MAGIC) if kind == 'upgrade-item'
                    else Item.objects.exclude(type=Item.ItemType.MUNDANE))
        objects = _search(request, Item, request.GET.get('q', ''), queryset)
    else:
        objects = _search(request, Spell, request.GET.get('q', ''))
    response = JsonResponse({'results': [
        {'id': obj.pk, 'name': obj.display_name, 'original': obj.english_name, 'book': obj.rulebook.name}
        for obj in objects
    ]})
    response['Cache-Control'] = 'private, no-store'
    return response


def _combination_rows(request, item, added_item, old_price, new_price, reset_first, reset_second):
    """Explicit components; never recursively treat a combined item as one effect."""
    count = _int_param(request, 'effect_count', 2, 2, 20)
    action = request.GET.get('effects_action')
    if action == 'add':
        count = min(count + 1, 20)
    elif action == 'remove':
        count = max(count - 1, 2)
    rows = []
    for index in range(count):
        prefix = 'e%d_' % index
        source = item if index == 0 else added_item if index == 1 else None
        reset = reset_first if index == 0 else reset_second if index == 1 else False
        common = request.GET.get(prefix + 'common', '')
        if common not in upgrades.COMMON_EFFECTS:
            common = ''
        changed = request.GET.get(prefix + 'type_base', common or 'ordinary') != (common or 'ordinary')
        rule = upgrades.COMMON_EFFECTS.get(common)
        default_price = old_price if index == 0 else new_price if index == 1 else 0
        rows.append({
            'index': index, 'prefix': prefix, 'source': source,
            'name': source.display_name if source else request.GET.get(prefix + 'name', '')[:160],
            'price': default_price if reset else _money_param(request, prefix + 'price', default_price),
            'existing': request.GET.get(prefix + 'status', 'existing' if index == 0 else 'new') == 'existing',
            'source_affinity': '' if reset else request.GET.get(prefix + 'source_affinity', ''),
            'affinity': '' if reset else request.GET.get(prefix + 'affinity', ''),
            'common': common, 'label': rule.label if rule else '',
            'old': 0 if changed else _int_param(request, prefix + 'old', 0, 0, 99),
            'new': min(v for v in rule.prices if v) if rule and changed else _int_param(request, prefix + 'new', 0, 0, 99),
            'values': sorted(rule.prices) if rule else [],
            'energy': request.GET.get(prefix + 'energy', 'fire'),
            'spell': _reference(request, Spell, rule.spell) if rule else None,
            'spell_name': rule.spell if rule else '',
        })
    return rows


def item_upgrades(request):
    method = request.GET.get('method', 'common')
    if method not in ('common', 'combine', 'improve'):
        method = 'common'
    item = Item.objects.select_related('rulebook', 'body_slot', 'creation_requirements').filter(
        pk=_pk_param(request, 'item'), type=Item.ItemType.MAGIC).first()
    if item:
        _named(request, [item])
        localize_record(request, item)
    added_item = None
    if method != 'common':
        added_item = Item.objects.select_related('rulebook', 'body_slot', 'creation_requirements').filter(
            pk=_pk_param(request, 'added_item'), type=Item.ItemType.MAGIC).first()
        if added_item:
            _named(request, [added_item])
            localize_record(request, added_item)
    effect_key = request.GET.get('effect', 'dex')
    if effect_key not in upgrades.COMMON_EFFECTS:
        effect_key = 'dex'
    effect = upgrades.COMMON_EFFECTS[effect_key]
    changed_effect = request.GET.get('effect_base', effect_key) != effect_key
    old = 0 if changed_effect else _int_param(request, 'old', 0, 0, 99)
    new = min(v for v in effect.prices if v) if changed_effect else _int_param(request, 'new', min(v for v in effect.prices if v), 0, 99)
    raw_slot = (item.body_slot.name if item and item.body_slot else '').strip().casefold()
    aliases = {'armor': 'body', 'armour': 'body', 'rings': 'ring', 'neck': 'throat'}
    known_slot = aliases.get(raw_slot, raw_slot)
    known_slot = known_slot if known_slot in upgrades.SLOTS else ''
    slot = known_slot or request.GET.get('slot', '')
    item_kind = ('ring' if slot == 'ring' else 'armor' if raw_slot in ('armor', 'armour', 'shield')
                 else request.GET.get('item_kind', 'wondrous'))
    if item_kind not in ('wondrous', 'ring', 'armor'):
        item_kind = 'wondrous'
    physical_armor = 'yes' if item_kind == 'armor' else request.GET.get('physical_armor', '')
    catalog_price = item.price_gp if item and not item.price_bonus else None
    changed_item = bool(item and request.GET.get('item_base') != str(item.pk))
    old_price = (catalog_price or 0) if changed_item else _money_param(request, 'old_price', catalog_price or 0)
    new_price = _money_param(request, 'new_price')
    changed_added = bool(added_item and request.GET.get('added_base') != str(added_item.pk))
    if changed_added:
        new_price = added_item.price_gp or 0
    confirmed = request.GET.get('confirmed') == 'yes' and not changed_item and not changed_added
    energy = request.GET.get('energy', 'fire')
    if energy not in upgrades.ENERGIES:
        energy = 'fire'
    result, errors, combination_rows = None, [], []
    spellcasting_item = next((source for source in (item, added_item) if _created_by_spellcasting(source)), None)
    if spellcasting_item:
        errors.append(_('Consult the item’s spell and specific rules before improving or combining it. This calculator cannot price that process.'))
    if method in ('common', 'combine') and item and not known_slot:
        errors.append(_('This catalog entry has no confirmed wearable slot for this operation.'))
    if method in ('common', 'combine') and ((item_kind == 'ring' and slot != 'ring') or (item_kind == 'armor' and slot != 'body')):
        errors.append(_('The item type and body slot must agree.'))
    if method == 'common':
        if old not in effect.prices or new not in effect.prices or new <= old:
            errors.append(_('Choose an ending bonus greater than the current bonus from the listed values.'))
        if slot not in effect.slots:
            errors.append(_('Choose one of the supported body slots listed for this effect.'))
        if effect_key == 'armor' and physical_armor != 'no':
            errors.append(_('Confirm that the item does not already grant nonmagical armor or shield AC. This armor bonus cannot be added to such an item.'))
        if not errors:
            result = upgrades.common_effect_cost(effect_key, old, new, slot, nonmagical_armor=False)
            result['final_price'] = Fraction(old_price) + result['increase'] if old_price else None
    else:
        if method == 'combine' and (item_kind == 'armor' or raw_slot in ('weapon', 'ammunition', 'held', 'armor or shield')):
            errors.append(_('Weapon, armor and slotless-item combinations require their own pricing rules.'))
        if item and added_item and item.pk == added_item.pk:
            errors.append(_('Choose a different item or a stronger published version.'))
        added_raw_slot = (added_item.body_slot.name if added_item and added_item.body_slot else '').strip().casefold()
        if method == 'combine' and added_raw_slot in ('armor', 'armour', 'shield', 'armor or shield', 'weapon', 'held', 'ammunition'):
            errors.append(_('Weapon, armor and slotless-item combinations require their own pricing rules.'))
        if method == 'combine' and added_item and not added_raw_slot:
            errors.append(_('This catalog entry has no confirmed wearable slot for this operation.'))
        if not confirmed:
            errors.append(_('Confirm the scope of this operation before calculating.'))
        if method == 'improve' and (old_price <= 0 or new_price <= 0):
            errors.append(_('Enter both published prices.'))
        if method == 'combine' and slot not in upgrades.SLOTS:
            errors.append(_('Choose the shared body slot.'))
        if method == 'improve' and new_price <= old_price:
            errors.append(_('The new version must cost more than the current version.'))
        if method == 'combine':
            combination_rows = _combination_rows(request, item, added_item, old_price, new_price, changed_item, changed_added)
            if not errors:
                try:
                    result = upgrades.combine_effect_list(combination_rows, slot)
                    if old_price and result['before_price'] != old_price:
                        errors.append(_('The listed existing effects do not reproduce the current item price. Check every component before estimating an upgrade.'))
                except (ValueError, KeyError) as exc:
                    errors.append(_(str(exc)))
                if errors:
                    result = None
        elif not errors:
            result = upgrades.improve_existing_price(old_price, new_price)
    feat_name, creator_minimum = ('Forge Ring', 12) if item_kind == 'ring' else (
        ('Craft Magic Arms and Armor', 5) if item_kind == 'armor' else ('Craft Wondrous Item', 3))
    query = request.GET.get('q', '').strip()[:80]
    added_query = request.GET.get('q_added', '').strip()[:80]
    book = Rulebook.objects.filter(name__iexact='Magic Item Compendium').first()
    return _render_tool(request, 'dnd/tools/item_upgrades%s.html', {
        'method': method, 'item': item, 'query': query,
        'added_item': added_item, 'added_query': added_query,
        'added_signature': str(added_item.pk) if added_item else '',
        'added_candidates': [] if added_item else _search(request, Item, added_query, Item.objects.filter(type=Item.ItemType.MAGIC)),
        'candidates': [] if item else _search(request, Item, query, Item.objects.filter(type=Item.ItemType.MAGIC)),
        'item_signature': str(item.pk) if item else '', 'effect_key': effect_key, 'effect': effect,
        'effects': upgrades.COMMON_EFFECTS.items(), 'values': sorted(effect.prices),
        'slot': slot, 'known_slot': known_slot, 'slots': upgrades.SLOTS.items(),
        'supported_slots': [upgrades.SLOTS[s] for s in effect.slots], 'old': old, 'new': new,
        'physical_armor': physical_armor, 'old_price': old_price, 'new_price': new_price,
        'item_kind': item_kind,
        'energy': energy, 'energies': upgrades.ENERGIES.items(), 'confirmed': confirmed,
        'result': result, 'errors': errors, 'reference_book': book, 'spellcasting_item': spellcasting_item,
        'combination_rows': combination_rows, 'effect_count': len(combination_rows),
        'required_spell': _reference(request, Spell, effect.spell) if method == 'common' else None,
        'required_spell_name': effect.spell, 'required_feat': _reference(request, Feat, feat_name),
        'required_feat_name': feat_name, 'creator_minimum': creator_minimum,
    })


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
    casting_class = request.GET.get('casting_class', 'wizard')
    if casting_class not in abilities.CASTING_ABILITIES:
        casting_class = 'wizard'
    spell_level = _int_param(request, 'spell_level', 1, 0, 9)
    insight = abilities.casting_insight(final, casting_class, spell_level)
    share_params = {**scores, 'budget': budget, 'casting_class': casting_class, 'spell_level': spell_level}
    if race:
        share_params['race'] = race.pk
    if request.GET.get('export') == 'json':
        data = {'rules': 'D&D 3.5 DMG p. 169; PHB chapter 1', 'valid_point_buy': remaining >= 0,
                'base_scores': scores, 'racial_adjustments': adjustments, 'final_scores': final,
                'budget': budget, 'spent': spent, 'race_id': race.pk if race else None,
                'casting_insight': insight, 'configuration': share_params}
        response = JsonResponse(data, status=200 if remaining >= 0 else 422)
        response['Content-Disposition'] = 'attachment; filename="dndtools-abilities.json"'
        return response
    return _render_tool(request, 'dnd/tools/ability_scores%s.html', {
        'rows': rows, 'budget': budget, 'budgets': abilities.POINT_BUY_BUDGETS, 'spent': spent,
        'remaining': remaining, 'spent_percent': min(100, round(spent * 100 / budget)) if budget else 100,
        'races': races, 'race': race, 'scores': scores,
        'arrays': abilities.STANDARD_ARRAYS, 'point_buy_costs': sorted(abilities.POINT_BUY_COSTS.items()),
        'casting_class': casting_class, 'casting_classes': _class_options(request, None),
        'spell_level': spell_level, 'spell_levels': range(10), 'casting_insight': insight,
        'casting_ability_label': ABILITY_LABELS[insight['ability']][0],
        'share_query': urlencode(share_params),
        'forge_query': urlencode({key: abilities.ability_modifier(final[ability]) for key, ability in
                                (('strength_mod', 'str'), ('dex_mod', 'dex')) if final[ability] is not None}),
    })
