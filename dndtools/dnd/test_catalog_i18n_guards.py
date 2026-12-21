"""Regression guards for PT-BR catalog search, suggest titles, and list ordering."""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from dnd.editorial import source_digest
from dnd.filters import SpellFilter, spell_level_choices
from dnd.models import (
    CharacterClass, DndEdition, Feat, PublishedTranslation, Rule, Rulebook, Spell,
    SpellClassLevel, SpellSchool, SupplementalEntry,
)
from dnd.spells.filtering import SpellCatalogForm, filter_spells


class CatalogI18nGuardTests(TestCase):
    def test_alignment_reference_respects_language_category_and_edition(self):
        DndEdition.objects.create(name='Core (3.5)', system='DnD 3.5', slug='core-35', core=True)
        for prefix, query, title in (('', 'tendencia e descricao', 'Alignment and description'),
                                     ('/pt-br', 'Alignment and description', 'Tendência e descrição')):
            path = prefix + '/rules/alignment-and-description/'
            for edition, category, expected in [('core-35', 'rules', True),
                                                (self.edition.slug, 'rules', False),
                                                ('core-35', 'spells', False)]:
                params = {'q': query, 'category': category, 'names_only': '1', 'edition': edition}
                with self.subTest(prefix=prefix, edition=edition, category=category):
                    response = self.client.get(prefix + '/search/', params)
                    self.assertEqual(response.status_code, 200)
                    results = [r for section in response.context['sections'] for r in section['results']]
                    self.assertEqual([r['title'] for r in results if r['url'] == path], [title] if expected else [])
                    suggested = self.client.get(prefix + '/search/suggest/', params).json()['results']
                    self.assertEqual([r['title'] for r in suggested if r['url'] == path], [title] if expected else [])

    def test_alignment_reference_paginates_without_repeating_or_skipping_other_rules(self):
        Rule.objects.bulk_create([Rule(rulebook=self.book, name='Alignment %02d' % i,
                                       slug='alignment-test-%02d' % i, body='Test', body_html='Test')
                                  for i in range(31)])
        urls = []
        for number, size in [(1, 30), (2, 2)]:
            page = self.client.get('/search/', {'q': 'Alignment', 'category': 'rules', 'page': number})
            section = page.context['sections'][0]
            self.assertEqual(section['count'], 32)
            self.assertEqual(len(section['results']), size)
            urls.extend(r['url'] for r in section['results'])
        self.assertEqual(len(set(urls)), 32)
        self.assertIn('/rules/alignment-and-description/', urls)

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create(username='i18n-guard')
        cls.edition = DndEdition.objects.create(
            name='3.5 Core', system='DnD 3.5', slug='core-35-guard', core=True)
        cls.book = Rulebook.objects.create(
            dnd_edition=cls.edition, name="Player's Handbook v.3.5",
            abbr='PH', slug='players-handbook-v35-guard')
        cls.school = SpellSchool.objects.create(name='Abjuration', slug='abjuration-guard')
        cls.wizard = CharacterClass.objects.create(
            name='Wizard', slug='wizard-guard', prestige=False)

        # Feat set that reproduces EN-vs-PT alphabetical divergence.
        cls.acrobatic = Feat.objects.create(
            rulebook=cls.book, name='Acrobatic', slug='acrobatic-guard',
            description='Balance.', benefit='+2 Jump')
        cls.agile = Feat.objects.create(
            rulebook=cls.book, name='Agile', slug='agile-guard',
            description='Flexible.', benefit='+2 Balance')
        cls.alertness = Feat.objects.create(
            rulebook=cls.book, name='Alertness', slug='alertness-guard',
            description='Aware.', benefit='+2 Listen')
        cls.animal = Feat.objects.create(
            rulebook=cls.book, name='Animal Affinity', slug='animal-affinity-guard',
            description='Animals.', benefit='+2 Handle Animal')
        for feat, pt_name in (
            (cls.acrobatic, 'Acrobático'),
            (cls.agile, 'Ágil'),
            (cls.alertness, 'Prontidão'),
            (cls.animal, 'Afinidade com Animais'),
        ):
            PublishedTranslation.objects.create(
                resource='Feat', target_pk=feat.pk, locale='pt-br',
                payload={'name': pt_name, 'description': feat.description,
                         'benefit': feat.benefit},
                source_digest=source_digest(feat, translation=True),
                author=cls.user, reviewer=cls.user,
            )

        cls.fireball = Spell.objects.create(
            rulebook=cls.book, school=cls.school, name='Fireball', slug='fireball-guard',
            description='A burst of flame.', verbal_component=True,
            somatic_component=True, material_component=True,
            arcane_focus_component=False, divine_focus_component=False,
            xp_component=False, meta_breath_component=False, true_name_component=False,
        )
        cls.shield = Spell.objects.create(
            rulebook=cls.book, school=cls.school, name='Shield', slug='shield-guard',
            description='Invisible barrier.', verbal_component=True,
            somatic_component=True, material_component=False,
            arcane_focus_component=False, divine_focus_component=False,
            xp_component=False, meta_breath_component=False, true_name_component=False,
        )
        SpellClassLevel.objects.create(
            spell=cls.fireball, character_class=cls.wizard, level=3)
        SpellClassLevel.objects.create(
            spell=cls.shield, character_class=cls.wizard, level=1)
        PublishedTranslation.objects.create(
            resource='Spell', target_pk=cls.fireball.pk, locale='pt-br',
            payload={'name': 'Bola de Fogo', 'description': cls.fireball.description},
            source_digest=source_digest(cls.fireball, translation=True),
            author=cls.user, reviewer=cls.user,
        )

        cls.iron_will = Feat.objects.create(
            rulebook=cls.book, name='Iron Will', slug='iron-will-guard',
            description='Strong will.', benefit='+2 Will')
        cls.tower = SupplementalEntry.objects.create(
            kind='psionics', rulebook=cls.book,
            name='Tower of Iron Will', slug='tower-of-iron-will-guard',
            mechanics='Psionic defense.', description='',
        )
        PublishedTranslation.objects.create(
            resource='Feat', target_pk=cls.iron_will.pk, locale='pt-br',
            payload={'name': 'Vontade de Ferro', 'description': cls.iron_will.description,
                     'benefit': cls.iron_will.benefit},
            source_digest=source_digest(cls.iron_will, translation=True),
            author=cls.user, reviewer=cls.user,
        )
        PublishedTranslation.objects.create(
            resource='SupplementalEntry', target_pk=cls.tower.pk, locale='pt-br',
            payload={'name': 'Torre da Vontade Férrea',
                     'mechanics': cls.tower.mechanics, 'description': ''},
            source_digest=source_digest(cls.tower, translation=True),
            author=cls.user, reviewer=cls.user,
        )

    def test_feat_index_defaults_to_portuguese_alphabetical_order(self):
        """Without ?order=, PT UI must not sort by English names (Alertness/Prontidão)."""
        response = self.client.get('/pt-br/feats/', {
            'rulebook__slug': self.book.slug, '_filter': '1',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['paginator'].sort_key, 'name')
        names = [feat.name for feat in response.context['feat_list']]
        # English name order would put Alertness before Animal Affinity.
        self.assertEqual(names, [
            'Acrobatic', 'Animal Affinity', 'Agile', 'Alertness', 'Iron Will',
        ])
        html = response.content.decode()
        self.assertLess(html.find('Afinidade com Animais'), html.find('Prontidão'))
        self.assertLess(html.find('Ágil'), html.find('Prontidão'))

    def test_spell_name_filter_matches_published_portuguese_title(self):
        form = SpellCatalogForm({'name': 'Bola'}, is_staff=False)
        self.assertTrue(form.is_valid(), form.errors)
        rows = filter_spells(Spell.objects.all(), form.cleaned_data)
        self.assertEqual(list(rows.values_list('name', flat=True)), ['Fireball'])
        # English UI spelling still works.
        form_en = SpellCatalogForm({'name': 'Fire'}, is_staff=False)
        self.assertTrue(form_en.is_valid())
        self.assertIn(
            self.fireball.pk,
            filter_spells(Spell.objects.all(), form_en.cleaned_data).values_list('pk', flat=True),
        )

    def test_spell_sort_by_level_is_preserved_through_paginator(self):
        response = self.client.get('/pt-br/spells/', {
            'class_levels__slug': self.wizard.slug,
            'spellclasslevel__level': ['1', '3'],
            'sort': 'level',
            '_filter': '1',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['paginator'].sort_key, 'level')
        ordered = list(response.context['paginator'].items())
        self.assertEqual([spell.name for spell in ordered], ['Shield', 'Fireball'])

    def test_legacy_spell_level_choices_are_strings(self):
        choices = spell_level_choices()
        self.assertTrue(all(isinstance(value, str) for value, _label in choices))
        # GET sends strings; int choices used to fail validation silently.
        filt = SpellFilter(
            {'class_levels__slug': self.wizard.slug, 'spellclasslevel__level': ['3']},
            queryset=Spell.objects.all(),
        )
        self.assertEqual(filt.form.errors, {})
        self.assertIn(self.fireball, list(filt.qs))
        self.assertNotIn(self.shield, list(filt.qs))

    def test_suggest_and_full_search_agree_on_alias_hit_titles(self):
        query = {'q': 'Vontade de Ferro'}
        suggest = self.client.get('/pt-br' + reverse('search_suggest'), query)
        self.assertEqual(suggest.status_code, 200)
        suggest_titles = {item['title'] for item in suggest.json()['results']}
        self.assertIn('Vontade de Ferro', suggest_titles)
        self.assertIn('Torre da Vontade Férrea', suggest_titles)
        self.assertNotIn('Tower of Iron Will', suggest_titles)

        page = self.client.get('/pt-br/search/', query)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Torre da Vontade Férrea')
        self.assertContains(page, 'Vontade de Ferro')
        # EN original may appear as secondary label, but primary suggest title path is PT.
        self.assertNotContains(page, '>Tower of Iron Will<')
