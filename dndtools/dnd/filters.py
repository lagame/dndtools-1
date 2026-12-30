# -*- coding: utf-8 -*-

import django_filters2
from django import forms
from django.db.models import Exists, F, OuterRef, Prefetch, Q
from django.db.models.functions import Collate
from django.utils.translation import gettext_lazy as _
from django.utils.translation import get_language, pgettext_lazy
from django.utils.text import format_lazy
from dnd.models import (
    Spell, DndEdition, SpellSchool, SpellSubSchool, SpellDescriptor, FeatCategory,
    CharacterClass, CharacterClassVariant, Rulebook, Domain, Feat, Skill, SkillVariant, Item, Language, Race, Monster, MonsterType,
    RaceType, ItemSlot, ItemProperty, PublishedTranslation, Deity, Rule, CreatureTemplate)
from dnd.filters_fields import CatalogCharFilter, FeatMultiPrerequisiteFieldFilter
from dnd.character_classes.filtering import (AlignmentAxis, IncludeUnresolvedAlignment,
                                            NumericClassChoice, filter_alignments)
from dnd.character_classes.lookups import (ReferenceFilter, feat_text_filter, race_text_filter,
                                          skill_filter_choices, class_rulebook_choices, class_edition_choices)


def rulebook_choices(unknown_entry=True):
    rulebook_choices = [
        (edition.name,
         [(rulebook.slug, rulebook.name)
          for rulebook in edition.rulebook_set.all()])
        for edition in DndEdition.objects.all()]
    if unknown_entry:
        rulebook_choices.insert(0, ('', 'All'))

    return rulebook_choices


def edition_choices(unknown_entry=True):
    edition_choices = [(edition.slug, edition.name) for edition in
                       DndEdition.objects.all()]
    if unknown_entry:
        edition_choices.insert(0, ('', 'All'))

    return edition_choices

def race_choices(unknown_entry=True):
    race_choices = [(race.id, race.name) for race in Race.objects.all()]
    if unknown_entry:
        race_choices.insert(0, ('', 'Any'))

    return race_choices

def skill_choices(unknown_entry=True):
    skill_choices = [(skill.id, skill.name) for skill in Skill.objects.all()]
    if unknown_entry:
        skill_choices.insert(0, ('', 'Any'))
    
    return skill_choices
    
def feat_choices(unknown_entry=True):
    feat_choices = [(feat.id, feat.name) for feat in Feat.objects.all()]
    if unknown_entry:
        feat_choices.insert(0, ('', 'Any'))
    
    return feat_choices


def spell_level_choices():
    # String values so GET params ("1") validate; int choices were silently dropped.
    return [(str(i), str(i)) for i in range(0, 10)]


def character_class_choices():
    character_class_choices = [
        (clazz.slug, clazz.name) for clazz in CharacterClass.objects.all()
    ]
    character_class_choices.insert(0, ('', 'All'))

    return character_class_choices


def character_class_casting_choices():
    character_class_choices = [
        (clazz.slug, clazz.name) for clazz in
        CharacterClass.objects.filter(spellclasslevel__id__isnull=False).distinct()
    ]
    character_class_choices.insert(0, ('', 'All'))

    return character_class_choices


def domain_choices():
    domain_choices = [
        (domain.slug, domain.name) for domain in Domain.objects.all()
    ]
    domain_choices.insert(0, ('', 'All'))

    return domain_choices


def school_choices():
    return [('', 'All')] + [(school.slug, school.name) for school in SpellSchool.objects.all()]


def sub_school_choices():
    return [('', 'All')] + [(school.slug, school.name) for school in SpellSubSchool.objects.all()]


def descriptor_choices():
    return [('', 'All')] + [(descriptor.slug, descriptor.name) for descriptor in SpellDescriptor.objects.all()]


def _localized_item_choices(objects):
    objects = list(objects)
    if get_language() != 'pt-br':
        return [(obj.slug, obj.name) for obj in objects]
    from dnd.editorial import source_digest

    translations = {row.target_pk: row for row in PublishedTranslation.objects.filter(
        resource=objects[0]._meta.object_name, locale='pt-br',
        target_pk__in=[obj.pk for obj in objects])} if objects else {}
    return [(obj.slug, translations[obj.pk].payload['name']
             if obj.pk in translations and
             translations[obj.pk].source_digest == source_digest(obj, translation=True)
             else obj.name) for obj in objects]


def item_slot_choices():
    return [('', _('All'))] + _localized_item_choices(ItemSlot.objects.all())


def property_choices():
    return _localized_item_choices(ItemProperty.objects.all())


class TranslatedCatalogNameFilter(CatalogCharFilter):
    """Match English names and published PT-BR name payloads (even if digest is stale)."""

    def filter(self, qs, value):
        if not value:
            return super().filter(qs, value)
        from django.db.models import CharField
        from django.db.models.fields.json import KeyTextTransform
        from django.db.models.functions import Cast
        from dnd.search import COLLATION

        resource = qs.model._meta.object_name
        # Always match published PT labels too, including on the English UI, so
        # Portuguese queries keep working regardless of active language.
        # Display may still fall back to EN when the digest is stale.
        translated_ids = list(
            PublishedTranslation.objects.filter(resource=resource, locale='pt-br').alias(
                _pt_name=Collate(Cast(KeyTextTransform('name', 'payload'), CharField()), COLLATION)
            ).filter(_pt_name__contains=value).values_list('target_pk', flat=True)
        )
        alias = f'_catalog_ci_{self.creation_counter}'
        return qs.alias(**{alias: Collate(F(self.name), COLLATION)}).filter(
            Q(**{f'{alias}__contains': value}) | Q(pk__in=translated_ids))


# Backward-compatible alias used by ItemFilter.
ItemNameFilter = TranslatedCatalogNameFilter


def feat_category_choices():
    return [(category.slug, category.name) for category in FeatCategory.objects.all()]


class SpellFilter(django_filters2.FilterSet):
    name = TranslatedCatalogNameFilter(
        lookup_type='icontains', label=_('Spell name')
    )
    # noinspection PyShadowingBuiltins
    range = CatalogCharFilter(
        lookup_type='icontains',
    )
    casting_time = CatalogCharFilter(
        lookup_type='icontains',
    )
    spell_resistance = CatalogCharFilter(
        lookup_type='icontains',
    )
    area = CatalogCharFilter(
        lookup_type='icontains'
    )
    duration = CatalogCharFilter(
        lookup_type='icontains'
    )
    saving_throw = CatalogCharFilter(
        lookup_type='icontains'
    )

    school__slug = django_filters2.ChoiceFilter(
        choices=school_choices, label=_('School')
    )
    sub_school__slug = django_filters2.ChoiceFilter(
        choices=sub_school_choices, label=_('Sub-school')
    )
    descriptors__slug = django_filters2.ChoiceFilter(
        choices=descriptor_choices, label=_('Descriptor')
    )
    verbal_component = django_filters2.BooleanFilter()
    somatic_component = django_filters2.BooleanFilter()
    material_component = django_filters2.BooleanFilter()
    arcane_focus_component = django_filters2.BooleanFilter()
    divine_focus_component = django_filters2.BooleanFilter()
    xp_component = django_filters2.BooleanFilter()

    rulebook__dnd_edition__slug = django_filters2.MultipleChoiceFilter(
        choices=lambda: edition_choices(unknown_entry=False),
        label=_('Edition'),
    )
    rulebook__slug = django_filters2.ChoiceFilter(
        label=_('Rulebook'), choices=rulebook_choices
    )
    description = CatalogCharFilter(
        lookup_type='icontains',
    )
    class_levels__slug = django_filters2.ChoiceFilter(
        choices=character_class_casting_choices,
        help_text='Shows only classes with own spell lists',
        label=_('Class'),
        grouped=True,
    )
    spellclasslevel__level = django_filters2.MultipleChoiceFilter(
        choices=spell_level_choices(),
        label=_('Level for class'),
        help_text='Use ctrl to select more levels!',
        grouped=True,
    )
    domain_levels__slug = django_filters2.ChoiceFilter(
        choices=domain_choices,
        label=_('Domain'),
        grouped=True,
    )
    spelldomainlevel__level = django_filters2.MultipleChoiceFilter(
        choices=spell_level_choices(),
        label=_('Level for domain'),
        help_text='Use ctrl to select more levels!',
        grouped=True,
    )

    class Meta:
        model = Spell
        fields = [
            'name', 'range', 'spell_resistance', 'area', 'duration', 'saving_throw', 'casting_time',
            'school__slug', 'sub_school__slug', 'descriptors__slug',
            'verbal_component', 'somatic_component', 'material_component',
            'arcane_focus_component', 'divine_focus_component',
            'xp_component', 'rulebook__slug', 'rulebook__dnd_edition__slug', 'description',
            'class_levels__slug', 'spellclasslevel__level',
            'domain_levels__slug', 'spelldomainlevel__level', ]


class SpellFilterAdmin(SpellFilter):
    verified = django_filters2.BooleanFilter(
    )

    class Meta:
        model = SpellFilter.Meta.model
        fields = ['verified', ] + SpellFilter.Meta.fields


class ItemFilter(django_filters2.FilterSet):
    type_choices = [('', _('All'))] + [(code, _(label)) for code, label in Item.ITEM_TYPE]

    name = ItemNameFilter(
        lookup_type='icontains', label=_('Item name')
    )
    rulebook__dnd_edition__slug = django_filters2.MultipleChoiceFilter(
        choices=lambda: edition_choices(unknown_entry=False),
        label=_('Edition'),
    )
    rulebook__slug = django_filters2.ChoiceFilter(
        label=_('Rulebook'), choices=rulebook_choices
    )
    type = django_filters2.ChoiceFilter(
        label=_('Item Type'), choices=type_choices
    )
    body_slot__slug = django_filters2.ChoiceFilter(
        label=_('Body Slot'), choices=item_slot_choices
    )
    price_bonus = django_filters2.NumberFilter(
        label=_('Price bonus')
    )
    price_gp = django_filters2.RangeFilter(
        label=_('Price in GP (range)'), localize=True,
    )
    property__slug = django_filters2.MultipleChoiceFilter(
        label=_('Property'), choices=property_choices
    )

    class Meta:
        model = Item
        fields = ['name', 'rulebook__dnd_edition__slug', 'rulebook__slug',

                  'price_bonus', 'price_gp',
                  'type', 'body_slot__slug', 'property__slug']


class LanguageFilter(django_filters2.FilterSet):
    name = CatalogCharFilter(
        lookup_type='icontains', label=_('Language name')
    )

    class Meta:
        model = Language
        fields = ['name', ]


def class_name_filter(qs, value):
    if not value:
        return qs
    classes = TranslatedCatalogNameFilter(name='name').filter(CharacterClass.objects.all(), value)
    return qs.filter(character_class__in=classes)


class ClassVariantTextFilter(CatalogCharFilter):
    """Search source text and current PT-BR text for this same class variant."""

    def filter(self, qs, value):
        if not value:
            return qs
        from django.db.models import CharField
        from django.db.models.fields.json import KeyTextTransform
        from django.db.models.functions import Cast
        from dnd.editorial import source_digest
        from dnd.search import COLLATION

        candidates = dict(PublishedTranslation.objects.filter(
            resource='CharacterClassVariant', locale='pt-br').alias(
                _pt_text=Collate(Cast(KeyTextTransform(self.name, 'payload'), CharField()), COLLATION)
            ).filter(_pt_text__contains=value).values_list('target_pk', 'source_digest'))
        # Names may remain visible when a digest is stale; body text falls back to EN.
        fresh_ids = [pk for pk, obj in qs.filter(pk__in=candidates).in_bulk().items()
                     if source_digest(obj, translation=True) == candidates[pk]]
        english = super().filter(qs, value)
        return qs.filter(Q(pk__in=english.values('pk')) | Q(pk__in=fresh_ids))


class ClassMultipleChoiceFilter(django_filters2.MultipleChoiceFilter):
    def filter(self, qs, value):
        # The visible "Any" option is an empty string, never a related object ID.
        return super().filter(qs, [item for item in value or () if item])


class CharacterClassFilter(django_filters2.FilterSet):
    character_class__name = CatalogCharFilter(
        lookup_type='icontains', label=_('Class name'), action=class_name_filter
    )
    character_class__prestige = django_filters2.BooleanFilter(label=_('Prestige class'))
    rulebook__slug = django_filters2.ChoiceFilter(
        label=_('Rulebook'), choices=class_rulebook_choices
    )
    rulebook__dnd_edition__slug = django_filters2.MultipleChoiceFilter(
        choices=class_edition_choices,
        label=_('Edition'),
    )
    required_bab = django_filters2.RangeFilter(
        label=_('Required Base Attack (range)'),
    )
    skill_points = django_filters2.RangeFilter(
        label=_('Skill points/level (range)'),
    )
    class_features = ClassVariantTextFilter(
        label=_('Class feature'),
        lookup_type='icontains',
    )
    hit_die = django_filters2.RangeFilter(
        label=_('Hit die (range)'),
    )
    required_races__race = ReferenceFilter(
        Race, label=format_lazy('{}: {}', _('Requirements'), _('Race'))
    )
    class_skills = ClassMultipleChoiceFilter(
        label=_('Class skills'), choices=skill_filter_choices
    )
    required_skills__skill = ClassMultipleChoiceFilter(
        label=format_lazy('{}: {}', _('Requirements'), _('Skills')), choices=skill_filter_choices
    )
    required_feats__feat = ReferenceFilter(
        Feat, label=_('Required feats')
    )
    requirements = ClassVariantTextFilter(
        label=_('Requirement'), lookup_type='icontains',
    )
    feat_query = CatalogCharFilter(label=_('Required feats'), action=feat_text_filter)
    race_query = CatalogCharFilter(label=_('Race'), action=race_text_filter)
    hit_die_values = NumericClassChoice(name='hit_die', label=_('Hit die'),
        choices=lambda: [(str(v), 'd%s' % v) for v in CharacterClassVariant.objects.filter(
            hit_die__gt=0).order_by('hit_die').values_list('hit_die', flat=True).distinct()],
        widget=forms.CheckboxSelectMultiple)
    skill_point_values = NumericClassChoice(name='skill_points', label=_('Skill points'),
        choices=lambda: [(str(v), '%s + Int' % v) for v in CharacterClassVariant.objects.filter(
            skill_points__gt=0).order_by('skill_points').values_list('skill_points', flat=True).distinct()],
        widget=forms.CheckboxSelectMultiple)
    alignment_order = AlignmentAxis(label=_('Order and chaos'),
        choices=[('L', _('Lawful')), ('N', _('Neutral')), ('C', _('Chaotic'))])
    alignment_moral = AlignmentAxis(label=_('Good and evil'),
        choices=[('G', pgettext_lazy('Alignment axis', 'Good')), ('N', _('Neutral')),
                 ('E', pgettext_lazy('Alignment axis', 'Evil'))])
    include_unresolved_alignment = IncludeUnresolvedAlignment(
        label=_('Also include conditional or unspecified alignments'))

    @property
    def qs(self):
        result = super().qs
        if not hasattr(self, '_alignment_qs'):
            if self.is_bound and self.form.is_valid():
                values = self.form.cleaned_data
                result = filter_alignments(result, values.get('alignment_order'), values.get('alignment_moral'),
                                           values.get('include_unresolved_alignment'))
            self._alignment_qs = result
        return self._alignment_qs

    @property
    def form(self):
        form = super().form
        if getattr(form, '_class_fields_configured', False):
            return form
        for name in ('required_bab', 'skill_points', 'hit_die'):
            for widget, caption in zip(form.fields[name].widget.widgets, (_('Minimum'), _('Maximum'))):
                widget.attrs['aria-label'] = format_lazy('{} — {}', form.fields[name].label, caption)
                widget.attrs['placeholder'] = caption
                widget.attrs['inputmode'] = 'numeric'
        for name in ('rulebook__slug', 'class_skills', 'required_skills__skill'):
            field = form.fields[name]
            field.choices = [(value, (_('All') if name == 'rulebook__slug' else _('Any')) if value == '' else label)
                             for value, label in field.choices]
        edition = form.fields['rulebook__dnd_edition__slug']
        edition.choices = list(edition.choices)
        edition.widget.attrs['size'] = max(1, min(4, len(edition.choices)))
        form._class_fields_configured = True
        return form

    class Meta:
        model = CharacterClassVariant
        fields = ['character_class__name', 'rulebook__slug', 'rulebook__dnd_edition__slug',
                  'character_class__prestige',
                  'required_bab', 'skill_points',
                  'class_features', 'hit_die', 'class_skills', 'required_races__race',
                  'required_skills__skill', 'required_feats__feat', 'requirements', 'feat_query', 'race_query',
                  'hit_die_values', 'skill_point_values', 'alignment_order', 'alignment_moral',
                  'include_unresolved_alignment']


def rulebook_year_choices():
    years = set(Rulebook.objects.exclude(year__isnull=True).values_list('year', flat=True))
    years.update(str(value.year) for value in Rulebook.objects.exclude(
        published__isnull=True).values_list('published', flat=True))
    return [('', _('All'))] + [(year, year) for year in sorted(
        (year for year in years if year.isdigit() and len(year) == 4), reverse=True)]


RULEBOOK_CONTENT = {
    'spells': Spell,
    'feats': Feat,
    'classes': CharacterClassVariant,
    'items': Item,
    'races': Race,
    'monsters': Monster,
    'templates': CreatureTemplate,
}


def rulebook_year_filter(qs, year):
    if year:
        return qs.filter(Q(year=year) | (
            (Q(year__isnull=True) | Q(year='')) & Q(published__year=year)))
    return qs


def rulebook_content_filter(qs, content):
    if content:
        model = RULEBOOK_CONTENT[content]
        return qs.alias(_has_catalog_entries=Exists(
            model.objects.filter(rulebook_id=OuterRef('pk')))).filter(
                _has_catalog_entries=True)
    return qs


class RulebookFilter(django_filters2.FilterSet):
    name = CatalogCharFilter(
        lookup_type='icontains', label=_('Title contains')
    )
    description = CatalogCharFilter(
        lookup_type='icontains', label=_('Description contains')
    )
    dnd_edition__slug = django_filters2.ChoiceFilter(
        label=_('Edition'), choices=edition_choices
    )
    publication_type = django_filters2.ChoiceFilter(
        label=_('Type of book'), choices=Rulebook.PUBLICATION_TYPES,
    )
    publication_year = django_filters2.ChoiceFilter(
        label=_('Publication year'), choices=rulebook_year_choices,
        action=rulebook_year_filter,
    )
    content = django_filters2.ChoiceFilter(
        label=_('Includes'), choices=[
            ('', _('All content')),
            ('spells', _('Spells')), ('feats', _('Feats')),
            ('classes', _('Classes')), ('items', _('Items')),
            ('races', _('Races')), ('monsters', _('Monsters')),
            ('templates', _('Creature templates')),
        ], action=rulebook_content_filter,
    )

    class Meta:
        model = Rulebook
        fields = ['name', 'description', 'dnd_edition__slug', 'publication_type',
                  'publication_year', 'content']


class FeatFilter(django_filters2.FilterSet):
    name = TranslatedCatalogNameFilter(
        lookup_type='icontains', label=_('Feat name')
    )
    feat_categories__slug = django_filters2.MultipleChoiceFilter(
        choices=feat_category_choices,
        label=_('Feat category')
    )
    rulebook__slug = django_filters2.MultipleChoiceFilter(
        choices=lambda: rulebook_choices(unknown_entry=False),
        label=_('Rulebook'),
    )
    rulebook__dnd_edition__slug = django_filters2.MultipleChoiceFilter(
        choices=lambda: edition_choices(unknown_entry=False),
        label=_('Edition'),
    )
    description = CatalogCharFilter(
        lookup_type='icontains',
    )
    benefit = CatalogCharFilter(
        lookup_type='icontains',
    )
    special = CatalogCharFilter(
        lookup_type='icontains',
    )
    normal = CatalogCharFilter(
        lookup_type='icontains',
    )
    prerequisite = FeatMultiPrerequisiteFieldFilter(
        label=_('Prerequisites'),
    )

    class Meta:
        model = Feat
        fields = ['name', 'feat_categories__slug', 'rulebook__slug', 'rulebook__dnd_edition__slug', 'description',
                  'benefit', 'special',
                  'normal', ]


class SpellDomainFilter(django_filters2.FilterSet):
    name = CatalogCharFilter(
        lookup_type='icontains', label=_('Domain name')
    )

    class Meta:
        model = Domain
        fields = ['name', ]


class SpellDescriptorFilter(django_filters2.FilterSet):
    name = CatalogCharFilter(
        lookup_type='icontains', label=_('Descriptor name')
    )

    class Meta:
        model = SpellDescriptor
        fields = ['name', ]


class SkillCheckChoiceFilter(django_filters2.ChoiceFilter):
    def filter(self, qs, value):
        # SkillFilter applies all choices to one source variant below.
        return qs


class SkillFilter(django_filters2.FilterSet):
    name = TranslatedCatalogNameFilter(
        lookup_type='icontains', label=_('Skill name')
    )
    trained_only = django_filters2.BooleanFilter(label=_('Trained only'))
    armor_check_penalty = django_filters2.BooleanFilter(label=_('Armor check penalty'))
    edition = SkillCheckChoiceFilter(label=_('Edition'), required=True, initial='3.5', choices=(('3.5', 'D&D 3.5'), ('3.0', 'D&D 3.0')))
    check_choices = (('', _('All')), ('possible', _('Allowed or conditional'))) + SkillVariant.CHECK_OPTIONS
    retry_status = SkillCheckChoiceFilter(label=_('Retry'), choices=check_choices)
    take_10_status = SkillCheckChoiceFilter(label=_('Take 10'), choices=check_choices)
    take_20_status = SkillCheckChoiceFilter(label=_('Take 20'), choices=check_choices)
    base_skill = django_filters2.ChoiceFilter(
        label=_('Key ability'),
        choices=(
            ('', _('All')),
            ('STR', pgettext_lazy('ability abbreviation', 'STR')),
            ('CON', pgettext_lazy('ability abbreviation', 'CON')),
            ('DEX', pgettext_lazy('ability abbreviation', 'DEX')),
            ('INT', pgettext_lazy('ability abbreviation', 'INT')),
            ('WIS', pgettext_lazy('ability abbreviation', 'WIS')),
            ('CHA', pgettext_lazy('ability abbreviation', 'CHA')),
            ('None', _('None')),
        )
    )

    class Meta:
        model = Skill
        fields = ['name', 'trained_only', 'armor_check_penalty', 'base_skill']

    def __init__(self, data=None, *args, **kwargs):
        data = data.copy() if data is not None else {}
        if not data.get('edition'):
            data['edition'] = '3.5'
        super().__init__(data, *args, **kwargs)

    @property
    def qs(self):
        if not hasattr(self, '_skill_qs'):
            from dnd.skills.check_options import matching_variants
            qs = super().qs
            values = self.form.cleaned_data if self.is_bound and self.form.is_valid() else {}
            variants = matching_variants(values)
            qs = qs.filter(pk__in=variants.values('skill_id'))
            self._skill_qs = qs.prefetch_related(Prefetch('skillvariant_set', queryset=variants, to_attr='check_variants'))
        return self._skill_qs


class RuleFilter(django_filters2.FilterSet):
    name = CatalogCharFilter(
        lookup_type='icontains'
    )

    class Meta:
        model = Rule
        fields = ['name', ]


class DeityFilter(django_filters2.FilterSet):
    name = TranslatedCatalogNameFilter(
        lookup_type='icontains', label=_('Deity name')
    )

    class Meta:
        model = Deity
        fields = ['name']


class MonsterFilter(django_filters2.FilterSet):
    name = TranslatedCatalogNameFilter(
        lookup_type='icontains', label=_('Monster name')
    )
    rulebook__slug = django_filters2.ChoiceFilter(
        label=_('Rulebook'), choices=rulebook_choices
    )
    rulebook__dnd_edition__slug = django_filters2.MultipleChoiceFilter(
        choices=lambda: edition_choices(unknown_entry=False),
        label=_('Edition'),
    )

    class Meta:
        model = Monster
        fields = [
            'name', 'rulebook__slug', 'rulebook__dnd_edition__slug', ]


class LinkedMonsterFilter(django_filters2.FilterSet):
    """Monster list scoped to a trait/ability M2M, with the same PT name search."""

    name = TranslatedCatalogNameFilter(
        lookup_type='icontains', label=_('Monster name')
    )
    rulebook__slug = django_filters2.ChoiceFilter(label=_('Rulebook'), choices=[])
    type__slug = django_filters2.ChoiceFilter(label=_('Tipo de criatura'), choices=[])

    class Meta:
        model = Monster
        fields = ['name', 'rulebook__slug', 'type__slug']

    def __init__(self, data=None, queryset=None, *args, **kwargs):
        super().__init__(data, queryset=queryset, *args, **kwargs)
        base = queryset if queryset is not None else Monster.objects.none()
        book_ids = base.values_list('rulebook_id', flat=True).distinct()
        type_ids = base.values_list('type_id', flat=True).distinct()
        books = Rulebook.objects.filter(pk__in=book_ids).order_by('name')
        types = MonsterType.objects.filter(pk__in=type_ids).order_by('name')
        self.filters['rulebook__slug'].extra['choices'] = (
            [('', _('All'))] + [(book.slug, book.name) for book in books]
        )
        self.filters['type__slug'].extra['choices'] = (
            [('', _('All'))] + [(kind.slug, kind.name) for kind in types]
        )


class RaceFilter(django_filters2.FilterSet):
    name = CatalogCharFilter(
        lookup_type='icontains', label=_('Race name')
    )
    rulebook__slug = django_filters2.ChoiceFilter(
        label=_('Rulebook'), choices=rulebook_choices
    )
    rulebook__dnd_edition__slug = django_filters2.MultipleChoiceFilter(
        choices=lambda: edition_choices(unknown_entry=False),
        label=_('Edition'),
    )

    class Meta:
        model = Race
        fields = [
            'name', 'rulebook__slug', 'rulebook__dnd_edition__slug', ]


class RaceTypeFilter(django_filters2.FilterSet):
    save_type_choices = [raceTypePair for raceTypePair in RaceType.BASE_SAVE_TYPE_CHOICES]
    save_type_choices.insert(0, ('', 'All'))

    base_attack_type_choices = [raceTypePair for raceTypePair in RaceType.BASE_ATTACK_TYPE_CHOICES]
    base_attack_type_choices.insert(0, ('', 'All'))

    name = CatalogCharFilter(
        lookup_type='icontains', label=_('Race type name')
    )
    hit_die_size = django_filters2.RangeFilter(
        label=_('Hit Die Size'),
        help_text='(range from-to)',
    )
    base_attack_type = django_filters2.ChoiceFilter(
        label=_('Base Attack Type'), choices=base_attack_type_choices
    )
    base_fort_save_type = django_filters2.ChoiceFilter(
        label=_('Fort Save Type'), choices=save_type_choices
    )
    base_reflex_save_type = django_filters2.ChoiceFilter(
        label=_('Reflex Save Type'), choices=save_type_choices
    )
    base_will_save_type = django_filters2.ChoiceFilter(
        label=_('Will Save Type'), choices=save_type_choices
    )

    class Meta:
        model = RaceType
        fields = ['name', 'hit_die_size', 'base_fort_save_type', 'base_reflex_save_type', 'base_will_save_type']
