"""Reverse catalog lookup with the same pricing engine used by the calculator."""
from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from dnd.models import CharacterClass, PublishedTranslation, Rulebook, Spell, SpellClassLevel
from dnd.tools import pricing
from dnd.tools.views import CLASS_PRIORITY, CREATION_FEATS, SPELL_KIND_LABELS, _int_param, _money_param, _named


def discover_items(request):
    kind = request.GET.get('kind', 'potion')
    if kind not in pricing.SPELL_ITEM_KINDS:
        kind = 'potion'
    source_ids = {int(pk) for pk in request.GET.getlist('books') if pk.isdecimal() and len(pk) < 10}
    query = request.GET.get('q', '').strip()[:80]
    class_slug = request.GET.get('cls', '')
    if class_slug not in CLASS_PRIORITY:
        class_slug = ''
    budget = _money_param(request, 'budget') if request.GET.get('budget') else None
    basis = 'create' if request.GET.get('basis') == 'create' else 'buy'
    creator_cl = _int_param(request, 'creator_cl', 0, 0, 20)
    include_components = request.GET.get('components') == 'yes'
    queryset = SpellClassLevel.objects.filter(
        character_class__slug__in=CLASS_PRIORITY,
        spell__rulebook__dnd_edition__system='DnD 3.5',
        level__lte=pricing.SPELL_ITEM_KINDS[kind].max_spell_level,
    ).select_related('spell__rulebook', 'character_class').defer('spell__description', 'spell__description_html')
    if class_slug:
        queryset = queryset.filter(character_class__slug=class_slug)
    if source_ids:
        queryset = queryset.filter(spell__rulebook_id__in=source_ids)
    if query:
        translated = PublishedTranslation.objects.filter(resource='Spell', locale='pt-br', payload__name__icontains=query).values('target_pk')
        queryset = queryset.filter(Q(spell__name__icontains=query) | Q(spell_id__in=translated))
    matches, needs_review = [], 0
    for row in queryset.order_by('spell_id', 'character_class_id'):
        spell = row.spell
        personal = (spell.range or '').strip().casefold().startswith('personal')
        target = pricing.potion_target_status(spell.target, spell.area, spell.effect)
        cl, exact = pricing.minimum_caster_level(row.character_class.slug, row.level)
        quote = pricing.quote_spell_item(kind, row.level, cl, min_caster_level=cl,
                                        personal_range=personal, potion_target=target)
        if kind == 'potion' and spell.slug == 'shield-other':
            continue
        if quote.problems:
            continue
        if (quote.checks or not exact or row.extra or spell.extra_components or spell.corrupt_component
                or spell.true_name_component or spell.meta_breath_component):
            needs_review += 1
            continue
        minimum_creator = max(cl, CREATION_FEATS[kind][1])
        if creator_cl and minimum_creator > creator_cl:
            continue
        component_pending = spell.material_component or spell.xp_component or spell.arcane_focus_component
        if component_pending and not include_components:
            needs_review += 1
            continue
        amount = quote.create_gp if basis == 'create' else quote.market_price
        if budget is not None and amount > budget:
            continue
        matches.append({'spell': spell, 'class': row.character_class, 'level': row.level,
                        'cl': cl, 'creator_cl': minimum_creator, 'quote': quote,
                        'amount': amount, 'component_pending': component_pending})
    matches.sort(key=lambda row: (row['amount'], row['spell'].name, row['class'].name, row['spell'].pk))
    page = Paginator(matches, 30).get_page(request.GET.get('page', 1))
    _named(request, [row['spell'] for row in page.object_list], 'Spell')
    _named(request, [row['class'] for row in page.object_list], 'CharacterClass')
    for row in page.object_list:
        row['url'] = reverse('tools_item_creation') + '?' + urlencode({'spell': row['spell'].pk, 'cls': row['class'].slug})
    params = request.GET.copy()
    params.pop('page', None)
    books = _named(request, list(Rulebook.objects.filter(dnd_edition__system='DnD 3.5', spell__isnull=False).distinct()), 'Rulebook')
    classes = _named(request, list(CharacterClass.objects.filter(slug__in=CLASS_PRIORITY)), 'CharacterClass')
    return render(request, 'dnd/tools/discovery.html', {
        'kind': kind, 'kinds': SPELL_KIND_LABELS.items(), 'books': books, 'source_ids': source_ids,
        'classes': classes, 'class_slug': class_slug, 'budget': budget, 'basis': basis,
        'query': query, 'creator_cl': creator_cl, 'include_components': include_components,
        'page': page, 'needs_review': needs_review, 'page_query': params.urlencode(),
        'feat_name': CREATION_FEATS[kind][0],
    })
