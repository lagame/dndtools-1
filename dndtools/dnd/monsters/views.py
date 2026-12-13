# Create your views here.
from django.shortcuts import get_object_or_404, render, render_to_response
from django.template.context import RequestContext
from django.utils.translation import gettext_lazy as _
from dnd.menu import menu_item, submenu_item, MenuItem
from dnd.dnd_paginator import DndPaginator
from dnd.catalog_ordering import search_book_names
from dnd.filters import MonsterFilter
from dnd.models import Rulebook, Monster, MonsterType, MonsterSubtype
from dnd.views import is_3e_edition, permanent_redirect_view, permanent_redirect_object


def _safe_level_adjustment(value, max_abs=20):
    """Hide clearly invalid imported values (e.g. page numbers like 155)."""
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if abs(parsed) <= max_abs else None


# SRD 3.5: Vermin/Ooze are Mindless (Int —). Most Constructs are too.
# Quest stores Int — as 0 because Monster.int is non-nullable.
_MINDLESS_TYPES_FOR_INT_DASH = frozenset({'Vermin', 'Ooze', 'Construct'})


def _display_monster_intelligence(monster):
    """Return Int score, or None to render as — for mindless types stored as 0."""
    try:
        value = int(monster.int)
    except (TypeError, ValueError):
        return None
    type_name = getattr(getattr(monster, 'type', None), 'name', None)
    if value == 0 and type_name in _MINDLESS_TYPES_FOR_INT_DASH:
        return None
    return value


def _localized_monster_abbreviations(language_code):
    if language_code == 'pt-br':
        return {
            'fort': 'Fort',
            'ref': 'Ref',
            'will': 'Von',
            'str': 'For',
            'dex': 'Des',
            'con': 'Con',
            'int': 'Int',
            'wis': 'Sab',
            'cha': 'Car',
        }
    return {
        'fort': 'Fort',
        'ref': 'Ref',
        'will': 'Will',
        'str': 'Str',
        'dex': 'Dex',
        'con': 'Con',
        'int': 'Int',
        'wis': 'Wis',
        'cha': 'Cha',
    }


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_type_list(request):
    return render(request, 'dnd/monsters/monster_kind_list.html', {
        'kinds': MonsterType.objects.order_by('name'), 'kind_label': _('Types'),
    })


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_subtype_list(request):
    return render(request, 'dnd/monsters/monster_kind_list.html', {
        'kinds': MonsterSubtype.objects.order_by('name'), 'kind_label': _('Subtypes'),
    })


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_type_detail(request, slug):
    kind = get_object_or_404(MonsterType, slug=slug)
    monsters = Monster.objects.filter(type=kind).select_related('rulebook').order_by('name')
    return render(request, 'dnd/monsters/monster_kind_detail.html', {
        'kind': kind, 'kind_label': _('type'), 'monsters': monsters,
    })


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_subtype_detail(request, slug):
    kind = get_object_or_404(MonsterSubtype, slug=slug)
    monsters = Monster.objects.filter(subtypes=kind).select_related('rulebook').order_by('name')
    return render(request, 'dnd/monsters/monster_kind_detail.html', {
        'kind': kind, 'kind_label': _('subtype'), 'monsters': monsters,
    })


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_index(request):
    f = MonsterFilter(request.GET, queryset=Monster.objects.select_related(
        'rulebook', 'rulebook__dnd_edition').distinct())

    paginator = DndPaginator(f.qs, request)

    form_submitted = 1 if '_filter' in request.GET else 0

    return render_to_response('dnd/monsters/monster_index.html',
                              {
                                  'request': request,
                                  'monster_list': paginator.items(),
                                  'paginator': paginator,
                                  'filter': f,
                                  'form_submitted': form_submitted,
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_list_by_rulebook(request):
    rulebook_list = Rulebook.objects.select_related('dnd_edition').all()

    paginator = DndPaginator(rulebook_list, request)

    return render_to_response('dnd/monsters/monster_list_by_rulebook.html',
                              {
                                  'request': request,
                                  'rulebook_list': paginator.items(),
                                  'paginator': paginator,
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monsters_in_rulebook(request, rulebook_slug, rulebook_id):
    rulebook = get_object_or_404(Rulebook, pk=rulebook_id)
    if not rulebook.slug == rulebook_slug:
        return permanent_redirect_view(request, 'monsters_in_rulebook',
                                       kwargs={
                                           'rulebook_slug': rulebook.slug,
                                           'rulebook_id': rulebook_id, })

    monster_list = search_book_names(rulebook.monster_set.select_related(
        'rulebook', 'rulebook__dnd_edition').all(), request)

    paginator = DndPaginator(monster_list, request)

    return render_to_response('dnd/monsters/monsters_in_rulebook.html',
                              {
                                  'rulebook': rulebook,
                                  'monster_list': paginator.items(),
                                  'paginator': paginator,
                                  'request': request,
                                  'display_3e_warning': is_3e_edition(rulebook.dnd_edition),
                              }, context_instance=RequestContext(request), )


@menu_item(MenuItem.BESTIARY)
@submenu_item(MenuItem.Bestiary.MONSTERS)
def monster_detail(request, rulebook_slug, rulebook_id, monster_slug, monster_id):
    monster = get_object_or_404(
        Monster.objects.select_related('rulebook', 'rulebook__dnd_edition', 'size',
                                       'type', ),
        pk=monster_id)
    if (monster.slug != monster_slug or
                unicode(monster.rulebook.id) != rulebook_id or
                monster.rulebook.slug != rulebook_slug):
        return permanent_redirect_object(request, monster)

    assert isinstance(monster, Monster)

    monster_speeds = monster.monsterspeed_set.select_related('type', ).all()
    monster_subtypes = monster.subtypes.all()
    monster_skills = monster.skills.select_related('skill').all()
    monster_feats = monster.feats.select_related('feat', 'feat__rulebook').all()
    level_adjustment = _safe_level_adjustment(monster.level_adjustment)
    monster_int = _display_monster_intelligence(monster)
    stat_abbr = _localized_monster_abbreviations(getattr(request, 'LANGUAGE_CODE', 'en-us'))


    return render_to_response('dnd/monsters/monster_detail.html',
                              {
                                  'monster': monster,
                                  'rulebook': monster.rulebook,
                                  'request': request,
                                  'monster_speeds': monster_speeds,
                                  'monster_subtypes': monster_subtypes,
                                  'monster_skills': monster_skills,
                                  'monster_feats': monster_feats,
                                  'level_adjustment': level_adjustment,
                                  'monster_int': monster_int,
                                  'stat_abbr': stat_abbr,
                                  'i_like_it_url': request.build_absolute_uri(),
                                  'inaccurate_url': request.build_absolute_uri(),
                                  'display_3e_warning': is_3e_edition(monster.rulebook.dnd_edition),
                              }, context_instance=RequestContext(request), )
