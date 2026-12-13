# -*- coding: utf-8 -*-
from django.shortcuts import render_to_response, get_object_or_404
from django.template import RequestContext
from dnd.menu import menu_item, submenu_item, MenuItem
from dnd.dnd_paginator import DndPaginator
from django.db.models import Count
from dnd.models import Deity, Pantheon, DeityPortfolio, Rulebook
from dnd.deities.filters import DeityBrowseFilter, PantheonBrowseFilter, PortfolioBrowseFilter, source_book_ids


@menu_item(MenuItem.CHARACTER_OPTIONS)
@submenu_item(MenuItem.CharacterOptions.DEITIES)
def deity_list(request):
    request.deity_section = 'deities'
    return _deity_list(request)


def _deity_list(request, pantheon=None, portfolio=None):
    queryset = Deity.objects.select_related('favored_weapon').prefetch_related('pantheons')
    if pantheon:
        queryset = queryset.filter(pantheons=pantheon)
    if portfolio:
        queryset = queryset.filter(portfolios=portfolio)
    f = DeityBrowseFilter(request.GET, queryset=queryset)

    form_submitted = 1 if '_filter' in request.GET else 0

    paginator = DndPaginator(f.qs, request)
    deities = list(paginator.items())
    referenced = {pk for deity in deities for pk in source_book_ids(deity.source_references)}
    books = Rulebook.objects.select_related('dnd_edition').in_bulk(referenced)
    for deity in deities:
        deity.catalog_source_books = [books[pk] for pk in dict.fromkeys(source_book_ids(deity.source_references)) if pk in books]

    return render_to_response('dnd/deities/deity_list.html',
                              {
                                  'request': request,
                                  'deity_list': deities,
                                  'paginator': paginator,
                                  'filter': f,
                                  'form_submitted': form_submitted,
                                  'pantheon': pantheon,
                                  'portfolio': portfolio,
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.CHARACTER_OPTIONS)
@submenu_item(MenuItem.CharacterOptions.DEITIES)
def deity_detail(request, deity_slug):
    request.deity_section = 'deities'
    # fetch the class
    deity = get_object_or_404(Deity.objects.select_related('favored_weapon', 'favored_weapon__rulebook'), slug=deity_slug)

    return render_to_response('dnd/deities/deity_detail.html',
                              {
                                  'deity': deity,
                                  'request': request,
                                  'i_like_it_url': request.build_absolute_uri(),
                                  'inaccurate_url': request.build_absolute_uri(),
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.CHARACTER_OPTIONS)
@submenu_item(MenuItem.CharacterOptions.DEITIES)
def pantheon_list(request):
    request.deity_section = 'pantheons'
    pantheons = Pantheon.objects.annotate(deity_count=Count('deities', distinct=True))
    filters = PantheonBrowseFilter(request.GET, queryset=pantheons)
    paginator = DndPaginator(filters.qs, request)
    return render_to_response('dnd/deities/pantheon_list.html',
                              {'request': request, 'pantheon_list': paginator.items(), 'paginator': paginator,
                               'filter': filters, 'form_submitted': '_filter' in request.GET},
                              context_instance=RequestContext(request))


@menu_item(MenuItem.CHARACTER_OPTIONS)
@submenu_item(MenuItem.CharacterOptions.DEITIES)
def pantheon_detail(request, pantheon_slug):
    request.deity_section = 'pantheons'
    return _deity_list(request, get_object_or_404(Pantheon, slug=pantheon_slug))


@menu_item(MenuItem.CHARACTER_OPTIONS)
@submenu_item(MenuItem.CharacterOptions.DEITIES)
def portfolio_list(request):
    request.deity_section = 'portfolios'
    rows = DeityPortfolio.objects.annotate(deity_count=Count('deities', distinct=True))
    filters = PortfolioBrowseFilter(request.GET, queryset=rows)
    paginator = DndPaginator(filters.qs, request)
    return render_to_response('dnd/deities/pantheon_list.html',
                              {'request': request, 'pantheon_list': paginator.items(), 'is_portfolio': True,
                               'paginator': paginator, 'filter': filters, 'form_submitted': '_filter' in request.GET},
                              context_instance=RequestContext(request))


@menu_item(MenuItem.CHARACTER_OPTIONS)
@submenu_item(MenuItem.CharacterOptions.DEITIES)
def portfolio_detail(request, portfolio_slug):
    request.deity_section = 'portfolios'
    return _deity_list(request, portfolio=get_object_or_404(DeityPortfolio, slug=portfolio_slug))

