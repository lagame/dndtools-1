# Create your views here.
import re

from django.shortcuts import get_object_or_404, render, render_to_response
from django.template.context import RequestContext
from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from dnd.menu import menu_item, submenu_item, MenuItem
from dnd.dnd_paginator import DndPaginator
from dnd.catalog_ordering import search_book_names
from dnd.filters import MonsterFilter
from dnd.localization import localize_record
from dnd.models import (
    Monster, MonsterSubtype, MonsterType, PublishedTranslation, Rulebook, SupplementalEntry,
)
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


def _render_monster_ability_links(text, labels):
    """Render reviewed internal Textile links and legacy names, escaping all text.

    SQ/SA are inline CharFields. Only root-relative catalog destinations are
    accepted here; no HTML, external URL or other Textile markup is trusted.
    Explicit links take precedence over automatic names to avoid nested anchors.
    """
    explicit = re.compile(r'"([^"\r\n]+)":(/[A-Za-z0-9_][A-Za-z0-9_/%?&=#.+~:-]*/?)(?=$|[\s,;)])')
    pattern = (re.compile('|'.join(re.escape(name) for name in
                                  sorted(labels, key=len, reverse=True)), re.I)
               if labels else None)

    def plain(value):
        if pattern is None:
            return str(escape(value))
        parts, last = [], 0
        for match in pattern.finditer(value):
            parts.append(str(escape(value[last:match.start()])))
            parts.append('<a href="%s">%s</a>' % (
                escape(labels[match.group(0).casefold()]), escape(match.group(0))))
            last = match.end()
        parts.append(str(escape(value[last:])))
        return ''.join(parts)

    parts, last = [], 0
    for match in explicit.finditer(text):
        parts.append(plain(text[last:match.start()]))
        parts.append('<a href="%s">%s</a>' % (escape(match.group(2)), escape(match.group(1))))
        last = match.end()
    parts.append(plain(text[last:]))
    return mark_safe(''.join(parts))


def _linkify_monster_abilities(request, monster, text):
    """Turn linked trait/ability names in SQ/SA into anchors (plain CharFields)."""
    if not text or text in ('-', '—'):
        return text
    entries = list(SupplementalEntry.objects.filter(
        kind='monstrous-traits',
        trait_detail__monsters=monster,
    ))
    entries.extend(SupplementalEntry.objects.filter(
        kind='special-abilities',
        ability_detail__monsters=monster,
    ))
    labels = {}
    for entry in entries:
        url = entry.get_absolute_url()
        labels[entry.name.casefold()] = url
        row = PublishedTranslation.objects.filter(
            resource='SupplementalEntry', target_pk=entry.pk, locale='pt-br',
        ).first()
        if row and (row.payload or {}).get('name'):
            labels[row.payload['name'].casefold()] = url
    return _render_monster_ability_links(text, labels)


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

    localize_record(request, monster)
    monster_speeds = monster.monsterspeed_set.select_related('type', ).all()
    monster_subtypes = monster.subtypes.all()
    monster_skills = monster.skills.select_related('skill').all()
    monster_feats = monster.feats.select_related('feat', 'feat__rulebook').all()
    level_adjustment = _safe_level_adjustment(monster.level_adjustment)
    monster_int = _display_monster_intelligence(monster)
    stat_abbr = _localized_monster_abbreviations(getattr(request, 'LANGUAGE_CODE', 'en-us'))
    special_attacks_html = _linkify_monster_abilities(request, monster, monster.special_attacks)
    special_qualities_html = _linkify_monster_abilities(request, monster, monster.special_qualities)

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
                                  'special_attacks_html': special_attacks_html,
                                  'special_qualities_html': special_qualities_html,
                                  'i_like_it_url': request.build_absolute_uri(),
                                  'inaccurate_url': request.build_absolute_uri(),
                                  'display_3e_warning': is_3e_edition(monster.rulebook.dnd_edition),
                              }, context_instance=RequestContext(request), )
