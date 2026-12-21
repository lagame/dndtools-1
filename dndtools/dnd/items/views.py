# Create your views here.
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, render_to_response
from django.template.context import RequestContext
from dnd.menu import menu_item, submenu_item, MenuItem
from dnd.dnd_paginator import DndPaginator
from dnd.catalog_ordering import search_book_names
from dnd.editorial import owner
from dnd.filters import ItemFilter
from dnd.item_requirements import active_row, presentation
from dnd.items.categories import BY_BOOK, TITLES, category_items, category_path, classified_items
from dnd.localization import localize_record
from dnd.models import Feat, Rulebook, Item, Spell
from dnd.views import is_3e_edition, permanent_redirect_view, permanent_redirect_object


@menu_item(MenuItem.ITEMS)
def item_index(request, category=None):
    queryset = Item.objects.select_related('rulebook', 'rulebook__dnd_edition', 'body_slot', 'property')
    if category:
        if category not in TITLES or category == BY_BOOK:
            raise Http404
        request.item_category = category
        queryset = category_items(classified_items(queryset), category)
    f = ItemFilter(request.GET, queryset=queryset.distinct())

    paginator = DndPaginator(f.qs, request)

    form_submitted = 1 if '_filter' in request.GET else 0

    return render_to_response('dnd/items/item_index.html',
                              {
                                  'request': request,
                                  'item_list': paginator.items(),
                                  'paginator': paginator,
                                  'filter': f,
                                  'category_title': TITLES.get(category),
                                  'category_path': category_path(category) if category else [],
                                  'form_submitted': form_submitted,
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.ITEMS)
@submenu_item(BY_BOOK)
def item_list_by_rulebook(request):
    rulebook_list = Rulebook.objects.select_related('dnd_edition').all()

    paginator = DndPaginator(rulebook_list, request)

    return render_to_response('dnd/items/item_list_by_rulebook.html',
                              {
                                  'request': request,
                                  'rulebook_list': paginator.items(),
                                  'paginator': paginator,
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.ITEMS)
@submenu_item(BY_BOOK)
def items_in_rulebook(request, rulebook_slug, rulebook_id):
    rulebook = get_object_or_404(Rulebook, pk=rulebook_id)
    if not rulebook.slug == rulebook_slug:
        return permanent_redirect_view(request, 'items_in_rulebook',
                                       kwargs={
                                           'rulebook_slug': rulebook.slug,
                                           'rulebook_id': rulebook_id, })

    item_list = search_book_names(rulebook.item_set.select_related(
        'rulebook', 'rulebook__dnd_edition', 'body_slot', 'property').all(), request)

    paginator = DndPaginator(item_list, request)

    return render_to_response('dnd/items/items_in_rulebook.html',
                              {
                                  'rulebook': rulebook,
                                  'item_list': paginator.items(),
                                  'paginator': paginator,
                                  'request': request,
                                  'display_3e_warning': is_3e_edition(rulebook.dnd_edition),
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.ITEMS)
def item_detail(request, rulebook_slug, rulebook_id, item_slug, item_id):
    item = get_object_or_404(classified_items(Item.objects.select_related(
        'rulebook', 'rulebook__dnd_edition', 'body_slot', 'aura',
        'activation', 'property', 'synergy_prerequisite', 'creation_requirements',
    ).prefetch_related(
        Prefetch('required_feats', queryset=Feat.objects.select_related('rulebook')),
        Prefetch('required_spells', queryset=Spell.objects.select_related('rulebook')),
    )), pk=item_id)
    assert isinstance(item, Item)

    if (item.slug != item_slug or
                unicode(item.rulebook.id) != rulebook_id or
                item.rulebook.slug != rulebook_slug):
        return permanent_redirect_object(request, item)

    structured = active_row(item)
    request.item_category = item.catalog_category
    localize_record(request, item)
    required_feats = item.required_feats.all()
    required_spells = item.required_spells.all()
    prerequisites = [(feat, False) for feat in required_feats]
    prerequisites.extend((spell, True) for spell in required_spells)
    # Free text can encode alternatives and citations. Only explicit relations become links.
    required_extra = item.required_extra.strip()
    prerequisites_end = '' if required_extra.endswith(('.', '!', '?', '…')) else '.'

    cost_to_create = item.cost_to_create
    calculated_cost = None
    if not cost_to_create and item.type != Item.ItemType.MUNDANE:
        if item.price_gp and not item.price_bonus:
            calculated_cost = {'gp': (item.price_gp + 1) // 2, 'xp': (item.price_gp + 24) // 25,
                               'days': (item.price_gp + 999) // 1000}
        elif item.price_bonus and not item.price_gp:
            cost_to_create = "Varies"
    if cost_to_create:
        cost_to_create = cost_to_create.removesuffix('.')

    return render_to_response('dnd/items/item_detail.html',
                              {
                                  'item': item,
                                  'aura_schools': item.aura_schools.all(),
                                  'structured_requirements': presentation(
                                      structured, include_portuguese=request.LANGUAGE_CODE == 'pt-br',
                                  ) if structured else None,
                                  'prerequisites': prerequisites,
                                  'required_extra': required_extra,
                                  'prerequisites_end': prerequisites_end,
                                  'can_edit_item': owner(request.user),
                                  'cost_to_create': cost_to_create,
                                  'calculated_cost': calculated_cost,
                                  'category_path': category_path(item.catalog_category),
                                  'show_book_crumb': item.catalog_category == BY_BOOK,
                                  'rulebook': item.rulebook,
                                  'request': request,
                                  # enum
                                  'ItemType': Item.ItemType,
                                  'i_like_it_url': request.build_absolute_uri(),
                                  'inaccurate_url': request.build_absolute_uri(),
                                  'display_3e_warning': is_3e_edition(item.rulebook.dnd_edition),
                              },
                              context_instance=RequestContext(request), )
