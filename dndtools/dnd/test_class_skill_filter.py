from django.contrib.auth.models import User
from django.test import TestCase
from django.template.loader import render_to_string
from django.utils.translation import override

from dnd.filters import CharacterClassFilter
from dnd.models import (CharacterClass, CharacterClassVariant, CharacterClassVariantRequiresSkill,
                        CharacterClassVariantRequiresFeat, CharacterClassVariantRequiresRace,
                        DndEdition, Feat, PublishedTranslation, Race, RaceSize, Rulebook, Skill)
from dnd.editorial import source_digest


class ClassSkillFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.reviewer = User.objects.create_user(username="class-filter-reviewer")
        edition = DndEdition.objects.create(name='Class filter edition', slug='class-filter-edition', system='DnD 3.5', core=False)
        cls.book = Rulebook.objects.create(name='Class filter book', slug='class-filter-book', abbr='CF', dnd_edition=edition)
        cls.other_book = Rulebook.objects.create(name='Other class book', slug='class-filter-other', abbr='CO', dnd_edition=edition)
        cls.umd = Skill.objects.create(name='Use Magic Device', slug='class-filter-umd', base_skill='CHA', trained_only=True, armor_check_penalty=False)
        cls.hide = Skill.objects.create(name='Hide', slug='class-filter-hide', base_skill='DEX', trained_only=False, armor_check_penalty=True)
        def variant(name, prestige=False, book=None):
            character = CharacterClass.objects.create(name=name, slug='class-filter-' + name.lower(), prestige=prestige)
            return CharacterClassVariant.objects.create(character_class=character, rulebook=book or cls.book)
        cls.bard = variant('Bard')
        cls.rogue = variant('Rogue')
        cls.cdp = variant('Prestige', True)
        cls.requires = variant('Requires', True)
        cls.bard.class_skills.add(cls.umd)
        cls.rogue.class_skills.add(cls.umd, cls.hide)
        cls.cdp.class_skills.add(cls.umd)
        cls.other_bard = CharacterClassVariant.objects.create(character_class=cls.bard.character_class, rulebook=cls.other_book)
        cls.other_bard.class_skills.add(cls.hide)
        CharacterClassVariantRequiresSkill.objects.create(character_class_variant=cls.requires, skill=cls.umd,
            ranks=8, remove_comma=False)

    def results(self, data):
        filtered = CharacterClassFilter(data, queryset=CharacterClassVariant.objects.all())
        self.assertTrue(filtered.form.is_valid(), filtered.form.errors)
        return set(filtered.qs.values_list('pk', flat=True))

    def test_class_skill_includes_base_and_prestige_but_not_requirement_only(self):
        self.assertEqual(self.results({'class_skills': [str(self.umd.pk)]}),
                         {self.bard.pk, self.rogue.pk, self.cdp.pk})

    def test_class_skill_with_non_prestige_filter_keeps_bard_and_rogue(self):
        self.assertEqual(self.results({'class_skills': [str(self.umd.pk)], 'character_class__prestige': 'false'}),
                         {self.bard.pk, self.rogue.pk})

    def test_requirement_filter_retains_its_original_meaning(self):
        self.assertEqual(self.results({'required_skills__skill': [str(self.umd.pk)]}), {self.requires.pk})

    def test_book_filter_cannot_borrow_skills_from_another_variant(self):
        self.assertEqual(self.results({'class_skills': [str(self.umd.pk)], 'rulebook__slug': self.other_book.slug}), set())

    def test_multiple_skills_use_existing_or_semantics_without_duplicate_variants(self):
        self.assertEqual(self.results({'class_skills': [str(self.umd.pk), str(self.hide.pk)]}),
                         {self.bard.pk, self.rogue.pk, self.cdp.pk, self.other_bard.pk})

    def test_both_skill_criteria_can_be_combined(self):
        self.assertEqual(self.results({'class_skills': [str(self.umd.pk)], 'required_skills__skill': [str(self.umd.pk)]}), set())

    def test_labels_distinguish_class_skills_from_requirements(self):
        with override('pt-br'):
            filters = CharacterClassFilter.base_filters
            self.assertEqual(str(filters['class_skills'].label), 'Perícias de classe')
            self.assertEqual(str(filters['required_skills__skill'].label), 'Requisitos: Perícias')
            self.assertEqual(str(filters['character_class__prestige'].label), 'Classe de prestígio')

    def test_class_name_matches_published_portuguese_without_accents(self):
        PublishedTranslation.objects.create(author=self.reviewer, reviewer=self.reviewer, resource='CharacterClass', target_pk=self.rogue.character_class_id,
            locale='pt-br', payload={'name': 'Ládino'}, source_digest='outdated')
        self.assertEqual(self.results({'character_class__name': 'ladino'}), {self.rogue.pk})
        self.assertEqual(self.results({'character_class__name': 'Rogue'}), {self.rogue.pk})

    def test_portuguese_name_does_not_escape_other_filters(self):
        PublishedTranslation.objects.create(author=self.reviewer, reviewer=self.reviewer, resource='CharacterClass', target_pk=self.rogue.character_class_id,
            locale='pt-br', payload={'name': 'Ladino'}, source_digest='outdated')
        self.assertEqual(self.results({'character_class__name': 'Ladino', 'character_class__prestige': 'true'}), set())

    def test_text_filters_match_fresh_portuguese_and_english(self):
        self.bard.class_features = 'Bardic music'
        self.bard.requirements = 'Able to cast spells'
        self.bard.save()
        PublishedTranslation.objects.create(author=self.reviewer, reviewer=self.reviewer, resource='CharacterClassVariant', target_pk=self.bard.pk,
            locale='pt-br', payload={'class_features': 'Música de bardo', 'requirements': 'Capaz de conjurar magias'},
            source_digest=source_digest(self.bard, translation=True))
        for field, portuguese, english in (('class_features', 'musica', 'BARDIC'),
                                           ('requirements', 'conjurar', 'CAST')):
            with self.subTest(field=field):
                self.assertEqual(self.results({field: portuguese}), {self.bard.pk})
                self.assertEqual(self.results({field: english}), {self.bard.pk})

    def test_stale_body_translation_does_not_create_invisible_matches(self):
        PublishedTranslation.objects.create(author=self.reviewer, reviewer=self.reviewer, resource='CharacterClassVariant', target_pk=self.bard.pk,
            locale='pt-br', payload={'class_features': 'Música antiga', 'requirements': 'Conjurar magias'},
            source_digest='outdated')
        self.assertEqual(self.results({'class_features': 'musica'}), set())
        self.assertEqual(self.results({'requirements': 'conjurar'}), set())

    def test_translated_body_keeps_book_and_class_skill_constraints(self):
        PublishedTranslation.objects.create(author=self.reviewer, reviewer=self.reviewer, resource='CharacterClassVariant', target_pk=self.bard.pk,
            locale='pt-br', payload={'class_features': 'Música de bardo'},
            source_digest=source_digest(self.bard, translation=True))
        self.assertEqual(self.results({'class_features': 'musica', 'class_skills': [str(self.hide.pk)]}), set())
        self.assertEqual(self.results({'class_features': 'musica', 'rulebook__slug': self.other_book.slug}), set())

    def test_ranges_apply_both_bounds_and_single_bounds(self):
        for obj, value in ((self.bard, 6), (self.rogue, 8), (self.cdp, 10)):
            obj.hit_die = value
            obj.skill_points = value
            obj.required_bab = value
            obj.save()
        for field in ('hit_die', 'skill_points', 'required_bab'):
            with self.subTest(field=field):
                self.assertEqual(self.results({field + '_0': '7', field + '_1': '9'}), {self.rogue.pk})
                self.assertEqual(self.results({field + '_0': '8'}), {self.rogue.pk, self.cdp.pk})
                self.assertEqual(self.results({field + '_1': '6'}), {self.bard.pk})

    def test_any_skill_alone_or_with_a_selection_does_not_become_an_invalid_pk(self):
        all_ids = set(CharacterClassVariant.objects.values_list('pk', flat=True))
        for field in ('class_skills', 'required_skills__skill', 'required_feats__feat'):
            with self.subTest(field=field):
                self.assertEqual(self.results({field: ['']}), all_ids)
        self.assertEqual(self.results({'class_skills': ['', str(self.umd.pk)]}),
                         {self.bard.pk, self.rogue.pk, self.cdp.pk})

    def test_book_edition_and_prestige_criteria_combine_on_the_same_variant(self):
        data = {'rulebook__slug': self.book.slug,
                'rulebook__dnd_edition__slug': [self.book.dnd_edition.slug],
                'character_class__prestige': 'false', 'class_skills': [str(self.umd.pk)]}
        self.assertEqual(self.results(data), {self.bard.pk, self.rogue.pk})
        data['character_class__prestige'] = 'true'
        self.assertEqual(self.results(data), {self.cdp.pk})

    def test_feat_and_race_requirements_are_independent_and_composable(self):
        feat = Feat.objects.create(name='Class prerequisite', slug='class-prerequisite', rulebook=self.book)
        race = Race.objects.create(name='Class race', slug='class-race', rulebook=self.book,
                                   size=RaceSize.objects.create(name='Medium', order=5), space=5, reach=5)
        CharacterClassVariantRequiresFeat.objects.create(character_class_variant=self.requires, feat=feat, remove_comma=False)
        CharacterClassVariantRequiresRace.objects.create(character_class_variant=self.requires, race=race, remove_comma=False)
        data = {'required_feats__feat': [str(feat.pk)], 'required_races__race': str(race.pk)}
        self.assertEqual(self.results(data), {self.requires.pk})
        data['class_skills'] = [str(self.umd.pk)]
        self.assertEqual(self.results(data), set())

    def test_invalid_choice_is_reported_instead_of_silently_ignoring_one_criterion(self):
        filtered = CharacterClassFilter({'class_skills': ['not-a-skill']}, queryset=CharacterClassVariant.objects.all())
        self.assertFalse(filtered.form.is_valid())
        self.assertIn('class_skills', filtered.form.errors)

    def test_form_renders_both_canonical_skill_fields_for_no_script_and_legacy_queries(self):
        filtered = CharacterClassFilter({'class_skills': [str(self.umd.pk)],
                                        'required_skills__skill': [str(self.hide.pk)]},
                                       queryset=CharacterClassVariant.objects.all())
        html = render_to_string('dnd/character_classes/class_filter_fields.html', {'filter': filtered})
        self.assertIn('name="class_skills"', html)
        self.assertIn('name="required_skills__skill"', html)
        self.assertIn('data-class-skill-filter', html)
        self.assertIn('class="class-skill-mode" hidden', html)
        for name in ('hit_die', 'skill_points', 'required_bab'):
            for widget in filtered.form.fields[name].widget.widgets:
                self.assertIn('aria-label', widget.attrs)
