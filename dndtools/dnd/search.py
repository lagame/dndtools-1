"""Ranked, accent-insensitive search over the published catalog."""

from django.core.paginator import Paginator
from django.db.models import Case, CharField, F, IntegerField, Q, Value, When
from django.db.models.functions import Cast, Collate
from django.db.models.fields.json import KeyTextTransform
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.http import urlencode
from django.utils.text import slugify
from django.utils.translation import gettext as _gettext
from django.utils.translation import gettext_lazy as _
from django.utils.translation import override

from dnd.models import (
    CharacterClass, CharacterClassVariant, Deity, DndEdition, Domain, Feat, FeatCategory,
    Item, Language, Monster, MonsterSubtype, MonsterType, Race, RaceType,
    Rule, Rulebook, RuleCondition, Skill, Spell, SpellDescriptor, SpellSchool,
    SpellSubSchool,
    CreatureTemplate, SupplementalEntry,
    PublishedTranslation, Pantheon, DeityPortfolio,
)


COLLATION = 'utf8mb4_0900_ai_ci'
SOURCES = (
    ('spells', _('Spells'), Spell, 'name', ('description',), ('rulebook__dnd_edition',)),
    ('feats', _('Feats'), Feat, 'name', ('description', 'benefit', 'special', 'normal'),
     ('rulebook__dnd_edition',)),
    ('classes', _('Classes'), CharacterClassVariant, 'character_class__name',
     ('class_features',), ('character_class', 'rulebook__dnd_edition')),
    ('skills', _('Skills'), Skill, 'name', (), ()),
    ('races', _('Races'), Race, 'name', ('description',), ('rulebook__dnd_edition',)),
    ('monsters', _('Monsters'), Monster, 'name', ('description', 'combat'),
     ('rulebook__dnd_edition',)),
    ('templates', _('Creature templates'), CreatureTemplate, 'name', ('description', 'mechanical_changes'),
     ('rulebook__dnd_edition',)),
    ('reference', _('Additional mechanics'), SupplementalEntry, 'name', ('description', 'mechanics'),
     ('rulebook__dnd_edition',)),
    ('items', _('Items'), Item, 'name', ('description',), ('rulebook__dnd_edition',)),
    ('rulebooks', _('Rulebooks'), Rulebook, 'name', ('description',), ('dnd_edition',)),
    ('editions', _('Editions'), DndEdition, 'name', (), ()),
    ('domains', _('Domains'), Domain, 'name', (), ()),
    ('languages', _('Languages'), Language, 'name', (), ()),
    ('deities', _('Deities'), Deity, 'name', ('description', 'portfolio', 'favored_weapons', 'pantheons__name'), ()),
    ('pantheons', _('Pantheons'), Pantheon, 'name', (), ()),
    ('portfolios', _('Portfolios'), DeityPortfolio, 'name', (), ()),
    ('rules', _('Rules'), Rule, 'name', ('body',), ('rulebook__dnd_edition',)),
    ('conditions', _('Conditions'), RuleCondition, 'name', ('description',), ()),
    ('schools', _('Spell schools'), SpellSchool, 'name', (), ()),
    ('subschools', _('Spell sub-schools'), SpellSubSchool, 'name', (), ()),
    ('descriptors', _('Descriptors'), SpellDescriptor, 'name', (), ()),
    ('feat_categories', _('Feat categories'), FeatCategory, 'name', (), ()),
    ('race_types', _('Race types'), RaceType, 'name', (), ()),
    ('monster_types', _('Monster types'), MonsterType, 'name', (), ()),
    ('monster_subtypes', _('Monster subtypes'), MonsterSubtype, 'name', (), ()),
)

# How each source scopes to a DndEdition slug list. Sources missing here are
# edition-agnostic and are hidden when an edition filter is active.
EDITION_LOOKUPS = {
    'spells': 'rulebook__dnd_edition__slug__in',
    'feats': 'rulebook__dnd_edition__slug__in',
    'classes': 'rulebook__dnd_edition__slug__in',
    'races': 'rulebook__dnd_edition__slug__in',
    'monsters': 'rulebook__dnd_edition__slug__in',
    'templates': 'rulebook__dnd_edition__slug__in',
    'reference': 'rulebook__dnd_edition__slug__in',
    'items': 'rulebook__dnd_edition__slug__in',
    'rulebooks': 'dnd_edition__slug__in',
    'editions': 'slug__in',
    'rules': 'rulebook__dnd_edition__slug__in',
}

# PT query fragments → English catalog terms (class features, etc.).
SEARCH_ALIASES = {
    'ataque furtivo': ('Sneak Attack',),
    'furtivo': ('Sneak Attack',),
    'evasão': ('Evasion',),
    'esquiva sobrenatural': ('Uncanny Dodge',),
}


def _translation_models():
    models = {source[2].__name__: source[2] for source in SOURCES}
    models['CharacterClass'] = CharacterClass
    return models


def _approve_translations(rows):
    """Keep published translations for known catalog models (digest may be stale)."""
    grouped = {}
    for row in rows:
        grouped.setdefault(row.resource, []).append(row)
    approved = {}
    models_by_name = _translation_models()
    for resource, candidate_rows in grouped.items():
        model = models_by_name.get(resource)
        if not model:
            continue
        objects = model.objects.in_bulk([row.target_pk for row in candidate_rows])
        for row in candidate_rows:
            # Match even when EN edits made the digest stale — same policy as
            # TranslatedCatalogNameFilter / catalog_ordering.
            if row.target_pk in objects:
                approved[(resource, row.target_pk)] = row.payload
    return approved


def _translated_results(query, names_only=False):
    """Find published PT-BR translations matching query."""
    expression = KeyTextTransform('name', 'payload') if names_only else F('payload')
    rows = PublishedTranslation.objects.filter(locale='pt-br').alias(
        _text=Collate(Cast(expression, CharField()), COLLATION)).filter(_text__contains=query)
    return _approve_translations(rows)


def _translations_for_objects(resource, pks):
    """Load published PT payloads for specific result rows (for display titles)."""
    if not pks:
        return {}
    rows = PublishedTranslation.objects.filter(
        resource=resource, locale='pt-br', target_pk__in=list(pks))
    return _approve_translations(rows)


def _english_names_for_pt_query(query):
    """English record names whose published PT name contains the query."""
    rows = list(PublishedTranslation.objects.filter(locale='pt-br').alias(
        _pt_name=Collate(Cast(KeyTextTransform('name', 'payload'), CharField()), COLLATION),
    ).filter(_pt_name__contains=query).values_list('resource', 'target_pk'))
    if not rows:
        return ()
    by_resource = {}
    for resource, pk in rows:
        by_resource.setdefault(resource, []).append(pk)
    aliases = []
    models_by_name = _translation_models()
    for resource, pks in by_resource.items():
        model = models_by_name.get(resource)
        if not model:
            continue
        for obj in model.objects.filter(pk__in=pks):
            if resource == 'CharacterClassVariant':
                name = obj.character_class.name
            else:
                name = getattr(obj, 'name', '') or ''
            if name:
                aliases.append(name)
    return tuple(aliases)


def _search_queries(query):
    """Primary query plus EN aliases so PT terms hit English body text."""
    terms = []
    seen = set()

    def add(term):
        key = term.casefold()
        if term and key not in seen:
            terms.append(term)
            seen.add(key)

    add(query)
    for alias in SEARCH_ALIASES.get(query.casefold(), ()):
        add(alias)
    for alias in _english_names_for_pt_query(query):
        add(alias)
    return tuple(terms)


def _translated_ids_for_source(key, model_name, translated):
    ids = [pk for (resource, pk) in translated if resource == model_name]
    if key == 'classes':
        class_ids = [pk for (resource, pk) in translated if resource == 'CharacterClass']
        if class_ids:
            ids.extend(
                CharacterClassVariant.objects.filter(
                    character_class_id__in=class_ids,
                ).values_list('pk', flat=True)
            )
    return list(dict.fromkeys(ids))


def _matches(source, queries, names_only=False, translated_ids=(), name_ids=(),
             edition_slugs=()):
    key, _, model, name, fields, related = source
    if isinstance(queries, str):
        queries = (queries,)
    queries = tuple(query for query in queries if query)
    if not queries and not translated_ids:
        return model.objects.none()
    aliases = {'_search_name': Collate(F(name), COLLATION)}
    if not names_only:
        aliases.update({f'_search_field_{index}': Collate(F(field), COLLATION)
                        for index, field in enumerate(fields)})
    matches = Q()
    for query in queries:
        matches |= Q(_search_name__contains=query)
        if not names_only:
            for index in range(len(fields)):
                matches |= Q(**{f'_search_field_{index}__contains': query})
    if translated_ids:
        matches |= Q(pk__in=translated_ids)
    queryset = model.objects.select_related(*related).alias(**aliases).filter(matches)
    if key == 'deities':
        queryset = queryset.distinct()
    if edition_slugs:
        lookup = EDITION_LOOKUPS.get(key)
        if not lookup:
            return queryset.none()
        queryset = queryset.filter(**{lookup: edition_slugs})
    name_id_set = set(name_ids or ())
    rank_cases = []
    for query in queries:
        rank_cases.extend([
            When(_search_name__exact=query, then=Value(0)),
            When(_search_name__startswith=query, then=Value(1)),
            When(_search_name__contains=query, then=Value(2)),
        ])
    if name_id_set:
        rank_cases.append(When(pk__in=name_id_set, then=Value(2)))
    return queryset.annotate(_rank=Case(
        *rank_cases, default=Value(3), output_field=IntegerField(),
    )).order_by('_rank', name, 'pk')


def _result(source, obj, translated=None):
    key, label = source[:2]
    if key == 'reference':
        label = dict(SupplementalEntry.KINDS).get(obj.kind, label)
    title = obj.character_class.name if key == 'classes' else obj.name
    original_title = title
    payload = (translated or {}).get((obj._meta.object_name, obj.pk))
    if key == 'classes' and not (payload and payload.get('name')):
        payload = (translated or {}).get(('CharacterClass', obj.character_class_id))
    if payload and payload.get('name'):
        title = payload['name']
    book = getattr(obj, 'rulebook', None)
    edition = book.dnd_edition if book else getattr(obj, 'dnd_edition', None)
    if key == 'editions':
        edition = obj
    rank = getattr(obj, '_rank', 3)
    return {
        'title': title, 'original_title': original_title if title != original_title else '',
        'url': obj.get_absolute_url(), 'category': label,
        'book': book.name if book else '',
        'edition': edition.name if edition else '',
        'rank': rank,
        'match': 'name' if rank < 3 else 'mention',
    }


def _alignment_result(query, edition_slugs, show_pt):
    """The 3.5 SRD reference is served by a static view, without a Rule row."""
    if edition_slugs and 'core-35' not in edition_slugs:
        return None
    title = 'Alignment and description'
    with override('pt-br'):
        pt_title = _gettext(title)
    term = slugify(query)
    names = (slugify(title), slugify(pt_title))
    if not term or not any(term in name for name in names):
        return None
    rank = 0 if term in names else 1 if any(name.startswith(term) for name in names) else 2
    return {'title': pt_title if show_pt else title, 'original_title': title if show_pt else '',
            'url': reverse('alignment_and_description'), 'category': _gettext('Rules'),
            'book': 'SRD 3.5', 'edition': 'Core (3.5)', 'rank': rank, 'match': 'name'}


def _result_window(matches, static_result, selected, page_number):
    count = matches.count() + int(static_result is not None)
    page = Paginator(range(count), 30).get_page(page_number) if selected else None
    start = max(0, page.start_index() - 1) if page else 0
    end = page.end_index() if page else min(8, count)
    if static_result is None:
        return count, page, list(matches[start:end]), None
    # Keep higher-ranking SQL hits first. Shift the database window by one
    # once the static result has appeared, including on subsequent pages.
    position = matches.filter(_rank__lt=static_result['rank']).count()
    objects = list(matches[start - int(position < start):end - int(position < end)])
    return count, page, objects, position - start if start <= position < end else None


def _query_params(query, selected='', edition_slugs=(), names_only=False, page=None):
    params = []
    if query:
        params.append(('q', query))
    if selected:
        params.append(('category', selected))
    for slug in edition_slugs:
        params.append(('edition', slug))
    if names_only:
        params.append(('names_only', '1'))
    if page:
        params.append(('page', str(page)))
    return urlencode(params)


def _active_chips(query, selected, edition_slugs, names_only, editions_by_slug, category_labels):
    chips = []
    base = {'q': query} if query else {}
    if selected:
        params = [(k, v) for k, v in base.items()]
        for slug in edition_slugs:
            params.append(('edition', slug))
        if names_only:
            params.append(('names_only', '1'))
        chips.append({
            'label': '%s: %s' % (_gettext('Category'), category_labels.get(selected, selected)),
            'url': '?' + urlencode(params) if params else '?',
        })
    for slug in edition_slugs:
        params = [(k, v) for k, v in base.items()]
        if selected:
            params.append(('category', selected))
        for other in edition_slugs:
            if other != slug:
                params.append(('edition', other))
        if names_only:
            params.append(('names_only', '1'))
        edition = editions_by_slug.get(slug)
        chips.append({
            'label': '%s: %s' % (_gettext('Edition'), edition.name if edition else slug),
            'url': '?' + urlencode(params) if params else '?',
        })
    if names_only:
        params = [(k, v) for k, v in base.items()]
        if selected:
            params.append(('category', selected))
        for slug in edition_slugs:
            params.append(('edition', slug))
        chips.append({
            'label': _gettext('Names only'),
            'url': '?' + urlencode(params) if params else '?',
        })
    return chips


def search(request):
    query = request.GET.get('q', '').strip()[:100]
    selected = request.GET.get('category', '')
    names_only = request.GET.get('names_only') in {'1', 'true', 'on', 'yes'}
    edition_slugs = tuple(dict.fromkeys(
        slug for slug in request.GET.getlist('edition') if slug
    ))
    editions = list(DndEdition.objects.order_by('name'))
    editions_by_slug = {edition.slug: edition for edition in editions}
    unknown_editions = [slug for slug in edition_slugs if slug not in editions_by_slug]
    edition_slugs = tuple(slug for slug in edition_slugs if slug in editions_by_slug)
    error = ''
    if selected and selected not in {source[0] for source in SOURCES}:
        error = 'Unknown search category. Select a category from the list.'
    elif unknown_editions:
        error = 'Unknown edition filter. Select an edition from the list.'
    sections = []
    # Always match published PT-BR names so Portuguese queries work even on the
    # English UI; only localize result titles when the active locale is pt-br.
    show_pt = request.LANGUAGE_CODE == 'pt-br'
    queries = _search_queries(query) if query else ()
    translated_names = _translated_results(query, names_only=True) if query else {}
    translated = (
        translated_names if names_only or not query
        else {**_translated_results(query, names_only=False), **translated_names}
    )
    if query and not error:
        for source in SOURCES:
            key, label = source[:2]
            if selected and selected != key:
                continue
            if edition_slugs and key not in EDITION_LOOKUPS:
                continue
            model_name = source[2].__name__
            ids = _translated_ids_for_source(key, model_name, translated)
            name_ids = _translated_ids_for_source(key, model_name, translated_names)
            matches = _matches(
                source, queries, names_only=names_only, translated_ids=ids,
                name_ids=name_ids, edition_slugs=edition_slugs,
            )
            static_result = _alignment_result(query, edition_slugs, show_pt) if key == 'rules' else None
            count, page, objects, static_position = _result_window(
                matches, static_result, selected, request.GET.get('page'))
            if not count and not selected:
                continue
            display = {}
            if show_pt and objects:
                display = _translations_for_objects(
                    model_name, [obj.pk for obj in objects])
                if key == 'classes':
                    display.update(_translations_for_objects(
                        'CharacterClass',
                        [obj.character_class_id for obj in objects],
                    ))
            results = [_result(source, obj, display) for obj in objects]
            if static_position is not None:
                results.insert(static_position, static_result)
            sections.append({
                'key': key, 'label': label, 'count': count,
                'results': results,
                'page': page,
                'more_url': (
                    '?' + _query_params(query, selected=key, edition_slugs=edition_slugs,
                                        names_only=names_only)
                    if not selected and count > 8 else ''
                ),
            })
        if not selected:
            sections.sort(key=lambda section: (
                section['results'][0]['rank'] if section['results'] else 99,
                -section['count'],
                str(section['label']),
            ))
    category_labels = {key: str(label) for key, label, *_ in SOURCES}
    active_filters = _active_chips(
        query, selected, edition_slugs, names_only, editions_by_slug, category_labels,
    ) if (selected or edition_slugs or names_only) and query else []
    total_results = sum(section['count'] for section in sections)
    return render(request, 'dnd/search.html', {
        'query': query, 'selected': selected, 'sections': sections,
        'categories': SOURCES, 'search_error': error,
        'editions': editions, 'selected_editions': edition_slugs,
        'names_only': names_only, 'active_filters': active_filters,
        'total_results': total_results,
        'query_params': _query_params(query, selected=selected,
                                      edition_slugs=edition_slugs, names_only=names_only),
    }, status=400 if error else 200)


def search_suggest(request):
    query = request.GET.get('q', '').strip()[:100]
    if len(query) < 2:
        response = JsonResponse({'results': []})
        response['Cache-Control'] = 'private, no-store'
        return response
    valid_edition_slugs = set(DndEdition.objects.values_list('slug', flat=True))
    edition_slugs = tuple(dict.fromkeys(
        slug for slug in request.GET.getlist('edition') if slug in valid_edition_slugs
    ))
    candidates = []
    selected = request.GET.get('category', '')
    queries = _search_queries(query)
    translated = _translated_results(query, names_only=True)
    show_pt = request.LANGUAGE_CODE == 'pt-br'
    for source in SOURCES:
        if selected and selected != source[0]:
            continue
        if edition_slugs and source[0] not in EDITION_LOOKUPS:
            continue
        key = source[0]
        model_name = source[2].__name__
        ids = _translated_ids_for_source(key, model_name, translated)
        # Alias expansion can hit EN names (e.g. "Iron Will" → Tower of Iron Will)
        # whose PT title does not contain the typed query. Load display titles by
        # pk like the full search page, not only query-matched translation rows.
        objects = list(_matches(
            source, queries, names_only=True, translated_ids=ids, name_ids=ids,
            edition_slugs=edition_slugs,
        )[:3])
        display = {}
        if show_pt and objects:
            display = _translations_for_objects(model_name, [obj.pk for obj in objects])
            if key == 'classes':
                display.update(_translations_for_objects(
                    'CharacterClass',
                    [obj.character_class_id for obj in objects],
                ))
        candidates.extend(_result(source, obj, display) for obj in objects)
        if key == 'rules':
            static_result = _alignment_result(query, edition_slugs, show_pt)
            if static_result:
                candidates.append(static_result)
    candidates.sort(key=lambda result: (result['rank'], result['title'].casefold(), result['category']))
    response = JsonResponse({'results': [
        {key: value for key, value in item.items() if key not in {'rank', 'match'}}
        for item in candidates[:8]
    ]})
    response['Cache-Control'] = 'private, no-store'
    return response
