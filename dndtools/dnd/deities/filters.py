"""Shared, validated browsing criteria for deities and their related catalogs."""
import re
import unicodedata

from django import forms
from django.db.models import CharField, Q
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast, Collate
from django.utils.functional import cached_property
from django.utils.translation import get_language, gettext_lazy as _
import django_filters2

from dnd.filters import TranslatedCatalogNameFilter
from dnd.models import Deity, DeityPortfolio, DndEdition, Domain, Pantheon, PublishedTranslation, Rulebook

COLLATION = 'utf8mb4_0900_ai_ci'
ALIGNMENTS = {
    'LG': ('Lawful Good', _('Lawful good')), 'NG': ('Neutral Good', _('Neutral good')),
    'CG': ('Chaotic Good', _('Chaotic good')), 'LN': ('Lawful Neutral', _('Lawful neutral')),
    'N': ('Neutral', _('Neutral')), 'CN': ('Chaotic Neutral', _('Chaotic neutral')),
    'LE': ('Lawful Evil', _('Lawful evil')), 'NE': ('Neutral Evil', _('Neutral evil')),
    'CE': ('Chaotic Evil', _('Chaotic evil')),
}


def catalog_choices(model):
    names = {row.target_pk: row.payload.get('name') for row in PublishedTranslation.objects.filter(
        resource=model.__name__, locale='pt-br')} if get_language() == 'pt-br' else {}
    values = [(str(pk), names.get(pk) or name) for pk, name in model.objects.values_list('pk', 'name')]
    return sorted(values, key=lambda pair: ''.join(char for char in unicodedata.normalize('NFKD', pair[1])
                                                  if not unicodedata.combining(char)).casefold())


def translated_ids(resource, field, value):
    return PublishedTranslation.objects.filter(resource=resource, locale='pt-br').alias(
        search_text=Collate(Cast(KeyTextTransform(field, 'payload'), CharField()), COLLATION)
    ).filter(search_text__contains=value).values('target_pk')


def search_deities(queryset, value):
    if not value:
        return queryset
    translated = PublishedTranslation.objects.filter(locale='pt-br').alias(
        text=Collate(Cast('payload', CharField()), COLLATION)).filter(text__contains=value)
    return queryset.alias(
        search_name=Collate('name', COLLATION), search_portfolio=Collate('portfolio', COLLATION),
        search_weapons=Collate('favored_weapons', COLLATION),
        search_pantheon=Collate('pantheons__name', COLLATION),
        search_portfolio_name=Collate('portfolios__name', COLLATION),
    ).filter(Q(search_name__contains=value) | Q(search_portfolio__contains=value)
        | Q(search_weapons__contains=value) | Q(search_pantheon__contains=value)
        | Q(search_portfolio_name__contains=value)
        | Q(pk__in=translated.filter(resource='Deity').values('target_pk'))
        | Q(pantheons__pk__in=translated.filter(resource='Pantheon').values('target_pk'))
        | Q(portfolios__pk__in=translated.filter(resource='DeityPortfolio').values('target_pk'))).distinct()


def source_book_ids(references):
    result = []
    for reference in references or []:
        if not isinstance(reference, dict):
            continue
        url = reference.get('quest_url')
        match = re.fullmatch(r'/(?:pt-br/)?rulebooks/[^/]+/[^/]+--(\d+)/', url) if isinstance(url, str) else None
        if match:
            result.append(int(match[1]))
    return result


def filter_members(queryset, values):
    if values.get('deity_name'):
        queryset = TranslatedCatalogNameFilter(name='name').filter(queryset, values['deity_name'])
    for field in ('pantheon', 'portfolio'):
        if values.get(field):
            queryset = queryset.filter(**{field + 's__pk__in': values[field]})
    if values.get('domain'):
        queryset = queryset.filter(Q(primary_domains__domain_id__in=values['domain'])
                                   | Q(other_domains__domain_id__in=values['domain']))
    if values.get('alignment'):
        names = [re.escape(ALIGNMENTS[value][0]).replace(r'\ ', '[ -]+') for value in values['alignment']]
        pattern = r'(^|,)\s*(' + '|'.join(names) + r')\s*(,|$)'
        queryset = queryset.filter(Q(alignment__in=values['alignment']) | Q(alignments__iregex=pattern))
    if values.get('weapon'):
        term = values['weapon']
        queryset = queryset.alias(weapon_text=Collate('favored_weapons', COLLATION),
            legacy_weapon=Collate('favored_weapon__name', COLLATION)).filter(
                Q(weapon_text__contains=term) | Q(legacy_weapon__contains=term)
                | Q(pk__in=translated_ids('Deity', 'favored_weapons', term))
                | Q(favored_weapon_id__in=translated_ids('Item', 'name', term)))
    if values.get('rulebook') or values.get('edition'):
        books = Rulebook.objects.all()
        if values.get('rulebook'):
            books = TranslatedCatalogNameFilter(name='name').filter(books, values['rulebook'])
        if values.get('edition'):
            books = books.filter(dnd_edition_id__in=values['edition'])
        book_ids = set(books.values_list('pk', flat=True))
        # Source references are already published JSON, not an invented domain-book relation.
        # One batch reads their identities; all selected source criteria match the same book.
        matches = [pk for pk, refs in queryset.distinct().values_list('pk', 'source_references')
                   if book_ids.intersection(source_book_ids(refs))]
        queryset = queryset.filter(pk__in=matches)
    return queryset.distinct()


class CountFilter(django_filters2.NumberFilter):
    field_class = forms.IntegerField


class BrowseForm(forms.Form):
    def clean(self):
        values = super().clean()
        minimum, maximum = values.get('min_deities'), values.get('max_deities')
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error('max_deities', _('The maximum must be greater than or equal to the minimum.'))
        return values


class DeityBrowseFilter(django_filters2.FilterSet):
    q = django_filters2.CharFilter(label=_('Name or keyword'), max_length=200)
    rulebook = django_filters2.CharFilter(label=_('Rulebook'), max_length=200)
    edition = django_filters2.MultipleChoiceFilter(label=_('Edition'), choices=())
    pantheon = django_filters2.MultipleChoiceFilter(label=_('Pantheon'), choices=())
    portfolio = django_filters2.MultipleChoiceFilter(label=_('Portfolio'), choices=())
    alignment = django_filters2.MultipleChoiceFilter(label=_('Alignment'), choices=tuple(
        (code, label) for code, (_, label) in ALIGNMENTS.items()))
    weapon = django_filters2.CharFilter(label=_('Favored weapon'), max_length=200)
    domain = django_filters2.MultipleChoiceFilter(label=_('Domain'), choices=())
    deity_name = django_filters2.CharFilter(label=_('Deity name'), max_length=200)
    min_deities = CountFilter(label=_('Minimum number of deities'), min_value=0)
    max_deities = CountFilter(label=_('Maximum number of deities'), min_value=0)

    class Meta:
        model = Deity
        fields = []
        form = BrowseForm

    def __init__(self, data=None, **kwargs):
        data = data.copy() if data is not None else {}
        if not data.get('q') and data.get('name'):
            data['q'] = data['name']  # Preserve existing bookmarked name queries.
        super().__init__(data, **kwargs)
        model = self.queryset.model
        removed = ('deity_name', 'min_deities', 'max_deities') if model is Deity else (
            'pantheon' if model is Pantheon else 'portfolio',)
        for key in removed:
            self.filters.pop(key)
        if model is not Deity:
            self.filters['q'].label = _('Pantheon name') if model is Pantheon else _('Portfolio name')
        for key, choice_model in [('edition', DndEdition), ('pantheon', Pantheon),
                                   ('portfolio', DeityPortfolio), ('domain', Domain)]:
            if key in self.filters:
                self.filters[key].extra['choices'] = catalog_choices(choice_model)

    @cached_property
    def qs(self):
        queryset = self.queryset.all()
        if not self.form.is_valid():
            return queryset
        values = self.form.cleaned_data
        if queryset.model is Deity:
            return filter_members(search_deities(queryset, values.get('q')), values)
        if values.get('q'):
            queryset = TranslatedCatalogNameFilter(name='name').filter(queryset, values['q'])
        member_values = {key: value for key, value in values.items()
                         if key in ('deity_name', 'rulebook', 'edition', 'pantheon', 'portfolio', 'alignment', 'weapon', 'domain') and value}
        if member_values:
            members = filter_members(Deity.objects.all(), member_values)
            queryset = queryset.filter(deities__in=members).distinct()
        if values.get('min_deities') is not None:
            queryset = queryset.filter(deity_count__gte=values['min_deities'])
        if values.get('max_deities') is not None:
            queryset = queryset.filter(deity_count__lte=values['max_deities'])
        return queryset


class PantheonBrowseFilter(DeityBrowseFilter):
    class Meta(DeityBrowseFilter.Meta):
        model = Pantheon


class PortfolioBrowseFilter(DeityBrowseFilter):
    class Meta(DeityBrowseFilter.Meta):
        model = DeityPortfolio

