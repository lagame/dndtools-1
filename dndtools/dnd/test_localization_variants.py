"""Translations must cover the selected source text, not only its catalog name."""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.utils.crypto import get_random_string
from django.utils import translation

from dnd.editorial import source_digest
from dnd.models import (CharacterClass, CharacterClassVariant, DndEdition, Feat, Item,
                        Monster, MonsterType, MonstrousTraitDetail, Race, RaceSize, RaceSpeed,
                        RaceSpeedType, PublishedTranslation, Rulebook, RuleCondition, Skill,
                        SkillVariant, SupplementalEntry, TextFeatPrerequisite)
from dnd.monsters.views import (
    _display_monster_intelligence,
    _localized_monster_abbreviations,
    _safe_level_adjustment,
)


class VariantTranslationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(
            settings.ADMINS[0][0], settings.ADMINS[0][1], get_random_string(20))
        edition = DndEdition.objects.create(name='Core 3.5', slug='core-35', system='DnD 3.5', core=True)
        cls.book = Rulebook.objects.create(name='Test Handbook', slug='test-handbook', dnd_edition=edition)

    def translate(self, obj, payload):
        return PublishedTranslation.objects.create(
            resource=obj._meta.object_name, target_pk=obj.pk, locale='pt-br', payload=payload,
            source_digest=source_digest(obj, translation=True), author=self.owner, reviewer=self.owner)

    def test_proficiency_reference_uses_published_name_edition_and_language(self):
        core = Rulebook.objects.create(name="Player's Handbook v.3.5", slug='players-handbook-v35',
                                       dnd_edition=self.book.dnd_edition)
        dagger = Item.objects.create(name='Dagger', slug='dagger', type=Item.ItemType.MUNDANE,
                                     rulebook=core, description='A simple weapon.')
        self.translate(dagger, {'name': 'Adaga'})
        psion = CharacterClass.objects.create(name='Psion', slug='psion', prestige=False)
        variant = CharacterClassVariant.objects.create(character_class=psion, rulebook=self.book,
            class_features='*Weapon and Armor Proficiency*: Psions are proficient with the club, dagger, and shortspear.')
        self.translate(variant, {'class_features': '*Usar armas e armaduras*: Psiônicos sabem usar clava, adaga e lança curta.'})
        initial_digest = source_digest(variant, translation=True)
        for lang, word in [('en-us', 'dagger'), ('pt-br', 'adaga')]:
            with translation.override(lang):
                dest = dagger.get_absolute_url()
                for path in (psion.get_absolute_url(), psion.get_absolute_url_mobile()):
                    response = self.client.get(path, follow=True)
                    self.assertContains(response, f'<a class="catalog-auto-link" href="{dest}">{word}</a>', html=True)
                self.assertEqual(self.client.get(dest, follow=True).status_code, 200)
        variant.refresh_from_db()
        self.assertEqual(initial_digest, source_digest(variant, translation=True))
        self.assertNotIn('catalog-auto-link', variant.class_features_html)
        # A second plausible source must not win by insertion order.
        duplicate = Item.objects.create(name='Dagger', slug='another-dagger', type=Item.ItemType.MUNDANE,
                                        rulebook=self.book, description='Another version.')
        for prefix in ('', '/pt-br'):
            self.assertNotContains(self.client.get(prefix + '/classes/psion/'), 'class="catalog-auto-link"')
        duplicate.delete()
        dagger.description = 'A revised source description.'
        dagger.save()
        self.assertNotContains(self.client.get('/pt-br/classes/psion/'), 'class="catalog-auto-link"')

    def test_selected_variant_controls_fallback_on_desktop_and_mobile(self):
        skill = Skill.objects.create(name='Focus', slug='focus', base_skill='INT', trained_only=False, armor_check_penalty=False)
        skill_variant = SkillVariant.objects.create(skill=skill, rulebook=self.book, description='English skill text.')
        character_class = CharacterClass.objects.create(name='Thinker', slug='thinker', prestige=False)
        class_variant = CharacterClassVariant.objects.create(
            character_class=character_class, rulebook=self.book, class_features='English class text.')
        for base, variant, field in ((skill, skill_variant, 'description'),
                                     (character_class, class_variant, 'class_features')):
            self.translate(base, {'name': 'Nome traduzido', **({'base_skill': 'Int'} if base == skill else {})})
            paths = [base.get_absolute_url(), base.get_absolute_url_mobile()]
            for path in paths:
                with self.subTest(path=path, state='base only'):
                    response = self.client.get('/pt-br' + path, follow=True)
                    self.assertContains(response, 'Nome traduzido')
                    self.assertTrue(response.context['translation_fallback'])
            row = self.translate(variant, {field: 'Texto da variante traduzido.'})
            for path in paths:
                with self.subTest(path=path, state='both translated'):
                    response = self.client.get('/pt-br' + path, follow=True)
                    self.assertContains(response, 'Texto da variante traduzido.')
                    self.assertFalse(response.context['translation_fallback'])
                    self.assertNotContains(self.client.get(path, follow=True), 'Texto da variante traduzido.')
            setattr(variant, field, 'Updated English text.')
            variant.save()
            for path in paths:
                with self.subTest(path=path, state='stale variant'):
                    response = self.client.get('/pt-br' + path, follow=True)
                    self.assertTrue(response.context['translation_fallback'])
                    self.assertContains(response, 'Updated English text.')
                    self.assertNotContains(response, 'Texto da variante traduzido.')
            row.delete()

    def test_skill_check_translation_renders_table_and_preserves_english(self):
        skill = Skill.objects.create(name='Study', slug='study', base_skill='INT', trained_only=False, armor_check_penalty=False)
        variant = SkillVariant.objects.create(skill=skill, rulebook=self.book,
            check_text='English check.\n\n|_. Task|_. DC|\n|English task|20|')
        original = source_digest(variant)
        self.translate(skill, {'name': 'Estudo', 'base_skill': 'Int'})
        self.translate(variant, {'check_text': 'Teste traduzido.\n\n|_. Tarefa|_. CD|\n|Tarefa traduzida|20|'})
        for path in (skill.get_absolute_url(), skill.get_absolute_url_mobile()):
            with self.subTest(path=path):
                portuguese = self.client.get('/pt-br' + path, follow=True)
                self.assertContains(portuguese, 'Teste traduzido.')
                self.assertContains(portuguese, '<td>Tarefa traduzida</td>', html=True)
                self.assertNotContains(portuguese, 'English check.')
                english = self.client.get(path, follow=True)
                self.assertContains(english, 'English check.')
                self.assertNotContains(english, 'Teste traduzido.')
        variant.refresh_from_db()
        self.assertEqual(source_digest(variant), original)

    def test_feat_text_prerequisite_uses_current_translation_and_keeps_english(self):
        feat = Feat.objects.create(rulebook=self.book, name='Focused Study',
                                   slug='focused-study', description='Study.', benefit='Learn.')
        prerequisite = TextFeatPrerequisite.objects.create(feat=feat, text='1st level only or special training')
        self.translate(prerequisite, {'text': 'Apenas no 1º nível ou treinamento especial'})
        for path in (feat.get_absolute_url(), feat.get_absolute_url_mobile()):
            self.assertContains(self.client.get('/pt-br' + path, follow=True),
                                'Apenas no 1º nível ou treinamento especial')
            self.assertContains(self.client.get(path, follow=True), '1st level only or special training')
        prerequisite.text = 'Updated original requirement'
        prerequisite.save()
        self.assertContains(self.client.get('/pt-br' + feat.get_absolute_url()), prerequisite.text)
        self.assertNotContains(self.client.get('/pt-br' + feat.get_absolute_url()),
                               'Apenas no 1º nível ou treinamento especial')

    def test_feat_page_uses_devir_override_only_in_portuguese(self):
        """EN PHB page stays on the record; PT can show LdJ page via payload.page."""
        feat = Feat.objects.create(
            rulebook=self.book, name='Blind-Fight', slug='blind-fight-page',
            description='Fight without sight.', benefit='Reroll concealment.', page=89,
        )
        self.translate(feat, {
            'name': 'Lutar às Cegas',
            'description': feat.description,
            'benefit': feat.benefit,
            'page': 98,
        })
        pt = self.client.get('/pt-br' + feat.get_absolute_url())
        self.assertContains(pt, 'Lutar às Cegas')
        self.assertContains(pt, 'p. 98')
        self.assertNotContains(pt, 'p. 89')
        en = self.client.get(feat.get_absolute_url())
        self.assertContains(en, 'Blind-Fight')
        self.assertContains(en, 'p. 89')
        feat.refresh_from_db()
        self.assertEqual(feat.page, 89)

    def test_race_localizes_size_speed_and_distinct_space_and_reach(self):
        size = RaceSize.objects.create(name='Medium', order=1)
        land = RaceSpeedType.objects.create(name='Land')
        race = Race.objects.create(rulebook=self.book, size=size, name='Test Folk',
                                   slug='test-folk', space=5, reach=10)
        speed = RaceSpeed.objects.create(race=race, type=land, speed=30)
        self.translate(size, {'name': 'Médio'})
        self.translate(land, {'name': 'Terrestre'})
        for path in (race.get_absolute_url(), race.get_absolute_url_mobile()):
            pt = self.client.get('/pt-br' + path, follow=True)
            for text in ('Médio', 'Terrestre 9 m', '1,5 m', '3 m'):
                self.assertContains(pt, text)
            en = self.client.get(path, follow=True)
            for text in ('Medium', 'Land 30 ft.', '5 ft.', '10 ft.'):
                self.assertContains(en, text)
        race.refresh_from_db()
        speed.refresh_from_db()
        self.assertEqual((race.space, race.reach, speed.speed), (5, 10, 30))

    def test_distance_display_preserves_zero_and_missing_values(self):
        from dnd.templatetags.custom_filters import catalog_distance_feet, catalog_weight_pounds
        with translation.override('pt-br'):
            self.assertEqual(catalog_distance_feet(0), '0 m')
            self.assertEqual(catalog_distance_feet(5), '1,5 m')
            self.assertEqual(catalog_distance_feet(None), '—')
            self.assertEqual(catalog_weight_pounds(0), '0 kg')
            self.assertEqual(catalog_weight_pounds(3), '1,35 kg')
            self.assertEqual(catalog_weight_pounds(120), '54 kg')
            self.assertEqual(catalog_weight_pounds(None), '—')
        with translation.override('en-us'):
            self.assertEqual(catalog_distance_feet(0), '0 ft.')
            self.assertEqual(catalog_distance_feet(5), '5 ft.')
            self.assertEqual(catalog_weight_pounds(3), '3 lb.')
            self.assertEqual(catalog_weight_pounds(3.0), '3 lb.')

    def test_monster_skill_sign_is_independent_of_translated_extra(self):
        from dnd.models import MonsterHasSkill
        monster = Monster.objects.create(
            rulebook=self.book, size=RaceSize.objects.create(name='Medium', order=1),
            type=MonsterType.objects.create(name='Outsider', slug='outsider'),
            name='Guard', slug='guard', hit_dice='1d8', initiative=1, armor_class='12',
            touch_armor_class=10, flat_footed_armor_class=11, base_attack=1, grapple=1,
            attack='slam', full_attack='slam', space=5, reach=5, fort_save=1, reflex_save=2,
            will_save=2, str=10, dex=12, con=10, int=10, wis=10, cha=10, challenge_rating=1)
        for name, ranks, extra, translated in [('Tumble', -3, '', ''), ('Hide', -1, '', ''),
                                               ('Survival', 3, '5 on other planes', '5 em outros planos'),
                                               ('Use Rope', 7, '9 on bindings', '9 para amarrar'),
                                               ('Craft', 0, 'alchemy', 'alquimia')]:
            skill = Skill.objects.create(name=name, slug=name.lower(), base_skill='DEX',
                                         trained_only=False, armor_check_penalty=False)
            link = MonsterHasSkill.objects.create(monster=monster, skill=skill, ranks=ranks, extra=extra)
            link.refresh_from_db()
            self.assertEqual(link.ranks, ranks)
            if extra:
                self.translate(link, {'extra': translated})
        from dnd.models import MonsterHasFeat
        feat = Feat.objects.create(name='Alertness', slug='alertness', rulebook=self.book)
        MonsterHasFeat.objects.create(monster=monster, feat=feat, extra='B')
        for path in (monster.get_absolute_url(), monster.get_absolute_url_mobile()):
            for prefix, note, rope, craft, label in [
                    ('', 'on other planes', 'on bindings', 'alchemy', 'Bonus feat'),
                    ('/pt-br', 'em outros planos', 'para amarrar', 'alquimia', 'Talento adicional')]:
                response = self.client.get(prefix + path, follow=True)
                for value in ('&minus;3', '&minus;1', '+3 (+5 ' + note + ')', '+7 (+9 ' + rope + ')',
                              '(' + craft + ') +0', 'aria-label="' + label + '"'):
                    self.assertContains(response, value)
                for marker in ('(negative)', '(negativo)'):
                    self.assertNotContains(response, marker)

    def test_monster_detail_localizes_size_type_saves_and_hides_bogus_level_adjustment(self):
        size = RaceSize.objects.create(name='Medium', order=1)
        monster_type = MonsterType.objects.create(name='Aberration', slug='aberration')
        monster = Monster.objects.create(
            rulebook=self.book, size=size, type=monster_type, name='Filcher',
            slug='filcher', hit_dice='5d8 (22 hp)', initiative=8, armor_class='17',
            touch_armor_class=14, flat_footed_armor_class=13, base_attack=3, grapple=3,
            attack='bite +3 melee (1d4)', full_attack='bite +3 melee (1d4)', space=5,
            reach=5, special_attacks='-', fort_save=1, reflex_save=5, will_save=5,
            str=10, dex=18, con=11, int=7, wis=12, cha=10, challenge_rating=3,
            level_adjustment=155)
        self.assertIsNone(_safe_level_adjustment(155))
        self.assertEqual(_safe_level_adjustment(4), 4)
        self.assertEqual(_localized_monster_abbreviations('pt-br')['will'], 'Von')
        self.assertEqual(_localized_monster_abbreviations('pt-br')['str'], 'For')
        vermin_type = MonsterType.objects.create(name='Vermin', slug='vermin-mindless')
        vermin = Monster.objects.create(
            rulebook=self.book, size=size, type=vermin_type, name='Stag Beetle Test',
            slug='stag-beetle-test', hit_dice='7d8+21 (52 hp)', initiative=0, armor_class='19',
            touch_armor_class=9, flat_footed_armor_class=19, base_attack=5, grapple=15,
            attack='bite', full_attack='bite', space=10, reach=5, fort_save=8, reflex_save=2,
            will_save=2, str=23, dex=10, con=17, int=0, wis=10, cha=9, challenge_rating=4)
        self.assertIsNone(_display_monster_intelligence(vermin))
        self.assertEqual(_display_monster_intelligence(monster), 7)
        vermin_en = self.client.get(vermin.get_absolute_url(), follow=True)
        self.assertContains(vermin_en, 'Int —')
        self.assertNotContains(vermin_en, 'Int 0')
        pt = self.client.get('/pt-br' + monster.get_absolute_url(), follow=True)
        for text in ('Médio', 'Aberração', 'toque 14', 'desprevenido 13', 'Von +5',
                     'For 10', 'Des 18', 'Sab 12', 'Car 10', 'Resistências:'):
            self.assertContains(pt, text)
        self.assertNotContains(pt, 'surpreso 13')
        self.assertNotContains(pt, '+155')
        self.assertNotContains(pt, 'Salvaguarda')
        self.assertContains(pt, 'Ajuste de nível')
        self.assertContains(pt, 'Perícias:')
        self.assertContains(pt, 'Talentos:')
        self.assertNotContains(pt, 'Ataques especiais:')
        en = self.client.get(monster.get_absolute_url(), follow=True)
        for text in ('Medium', 'Aberration', 'touch 14', 'flat-footed 13', 'Will +5', 'Str 10',
                     'Level adjustment:', 'Skills:', 'Feats:'):
            self.assertContains(en, text)
        self.assertNotContains(en, '+155')
        self.assertNotContains(en, 'Special Attacks:')

    def test_monster_index_filter_matches_portuguese_and_english_names(self):
        size = RaceSize.objects.create(name='Large', order=2)
        monster_type = MonsterType.objects.create(name='Magical Beast', slug='magical-beast')
        manticore = Monster.objects.create(
            rulebook=self.book, size=size, type=monster_type, name='Manticore',
            slug='manticore', hit_dice='6d10+24 (57 hp)', initiative=2, armor_class='17',
            touch_armor_class=11, flat_footed_armor_class=15, base_attack=6, grapple=15,
            attack='claws +10 melee (2d4+5)', full_attack='2 claws +10 melee (2d4+5)',
            space=10, reach=5, fort_save=9, reflex_save=7, will_save=3, str=20, dex=15,
            con=19, int=7, wis=12, cha=9, challenge_rating=5)
        self.translate(manticore, {'name': 'Manticora'})
        detail = manticore.get_absolute_url()
        params = {'name': 'Manticora', 'rulebook__slug': self.book.slug, '_filter': '1'}
        listing = self.client.get('/pt-br/monsters/', params).content.decode()
        self.assertIn('Manticora', listing)
        self.assertIn(detail, listing)
        english_query = self.client.get(
            '/pt-br/monsters/', {'name': 'manticore', 'rulebook__slug': self.book.slug, '_filter': '1'}
        ).content.decode()
        self.assertIn(detail, english_query)
        english_locale = self.client.get(
            '/monsters/', {'name': 'Manticora', 'rulebook__slug': self.book.slug, '_filter': '1'}
        ).content.decode()
        self.assertIn(detail, english_locale)
        self.assertIn('>Manticore</a>', english_locale)
        self.assertNotIn('>Manticora</a>', english_locale)

        # Stale source_digest must not hide the published PT name from filters
        # or from the list/table display via {% localized %}.
        PublishedTranslation.objects.filter(
            resource='Monster', target_pk=manticore.pk, locale='pt-br'
        ).update(source_digest='0' * 64)
        stale_listing = self.client.get('/pt-br/monsters/', params).content.decode()
        self.assertIn(detail, stale_listing)
        self.assertIn('Manticora', stale_listing)
        self.assertNotIn('>Manticore<', stale_listing)

    def test_flat_footed_glossary_publishes_desprevenido_and_renders_description(self):
        condition = RuleCondition.objects.create(
            name='Flat-Footed',
            description=(
                'A creature that hasn\'t yet taken an action during combat is flat-footed, '
                'not yet able to react normally to the situation. A flat-footed creature is '
                'denied its Dexterity bonus to AC and can\'t make attacks of opportunity.'
            ),
        )
        PublishedTranslation.objects.create(
            resource='RuleCondition', target_pk=condition.pk, locale='pt-br',
            payload={'name': 'Surpreso', 'description': 'Texto errado com surpreso.'},
            source_digest=source_digest(condition, translation=True),
            author=self.owner, reviewer=self.owner)
        call_command('publish_flat_footed_glossary', '--apply')
        row = PublishedTranslation.objects.get(
            resource='RuleCondition', target_pk=condition.pk, locale='pt-br')
        self.assertEqual(row.payload['name'], 'Desprevenido')
        self.assertIn('desprevenida', row.payload['description'])
        self.assertNotIn('surpreso', row.payload['description'].lower())
        page = self.client.get('/pt-br' + condition.get_absolute_url())
        self.assertContains(page, 'Desprevenido')
        self.assertContains(page, 'criatura desprevenida')
        self.assertNotContains(page, 'Surpreso')

    def test_trait_creature_list_matches_monster_catalog_search_and_sort(self):
        size = RaceSize.objects.create(name='Large', order=2)
        vermin = MonsterType.objects.create(name='Vermin', slug='vermin')
        stag = Monster.objects.create(
            rulebook=self.book, size=size, type=vermin, name='Giant Stag Beetle',
            slug='giant-stag-beetle', hit_dice='7d8+21 (52 hp)', initiative=0, armor_class='19',
            touch_armor_class=9, flat_footed_armor_class=19, base_attack=5, grapple=15,
            attack='Bite +10 melee (4d6+9)', full_attack='Bite +10 melee (4d6+9)',
            space=10, reach=5, fort_save=8, reflex_save=2, will_save=2, str=23, dex=10,
            con=17, int=0, wis=10, cha=9, challenge_rating=4)
        bee = Monster.objects.create(
            rulebook=self.book, size=size, type=vermin, name='Giant Bee',
            slug='giant-bee', hit_dice='3d8 (13 hp)', initiative=2, armor_class='14',
            touch_armor_class=12, flat_footed_armor_class=12, base_attack=2, grapple=4,
            attack='Sting +3 melee (1d4+2)', full_attack='Sting +3 melee (1d4+2)',
            space=5, reach=5, fort_save=3, reflex_save=5, will_save=2, str=11, dex=14,
            con=11, int=0, wis=12, cha=9, challenge_rating=1)
        self.translate(stag, {'name': 'Besouro-Cervo Gigante'})
        entry = SupplementalEntry.objects.create(
            kind='monstrous-traits', rulebook=self.book, name='Vermin Traits',
            slug='vermin-traits', page=1, mechanics='Mindless.', description='Bugs.')
        detail = MonstrousTraitDetail.objects.create(
            entry=entry, ability_type='Ex', role='quality')
        detail.monsters.set([stag, bee])
        url = entry.get_absolute_url()
        listing = self.client.get('/pt-br' + url).content.decode()
        self.assertIn('order=name', listing)
        self.assertIn('order=type', listing)
        self.assertIn('order=book', listing)
        self.assertIn('Besouro-Cervo Gigante', listing)
        self.assertIn('Giant Bee', listing)
        pt_search = self.client.get(
            '/pt-br' + url, {'name': 'besouro', '_filter': '1'}
        ).content.decode()
        self.assertIn('Besouro-Cervo Gigante', pt_search)
        self.assertIn(stag.get_absolute_url(), pt_search)
        self.assertNotIn(bee.get_absolute_url(), pt_search)
        self.assertIn('1 resultado encontrado.', pt_search)
