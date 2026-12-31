from fractions import Fraction

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import translation

from dnd.models import (
    CharacterClass, DndEdition, Item, PublishedTranslation, Race, RaceSize, Rulebook, Spell,
    SpellClassLevel, SpellSchool,
)
from dnd.templatetags.tool_format import tool_number, tool_signed
from dnd.tools import abilities, pricing
from dnd.editorial import source_digest


class PricingRulesTest(SimpleTestCase):
    def test_reference_spell_items(self):
        fireball = pricing.quote_spell_item('scroll', 3, 5, min_caster_level=5)
        self.assertEqual(fireball.market_price, 375)
        self.assertEqual(pricing.quote_spell_item('potion', 1, 1).market_price, 50)
        wand = pricing.quote_spell_item('wand', 1, 1)
        self.assertEqual((wand.market_price, wand.create_gp, wand.create_xp, wand.days, wand.charges),
                         (750, 375, 30, 1, 50))
        self.assertTrue(fireball.eligible)

    def test_level_zero_spells_count_as_half(self):
        scroll = pricing.quote_spell_item('scroll', 0, 1)
        self.assertEqual(scroll.market_price, Fraction(25, 2))
        self.assertEqual(scroll.create_gp, Fraction(25, 4))
        self.assertEqual(scroll.create_xp, 1)  # DMG p. 287, level-zero scroll table.

    def test_components_are_paid_per_charge(self):
        wand = pricing.quote_spell_item('wand', 2, 3, material_gp=10, xp_component=1)
        self.assertEqual(wand.base_price, 4500)
        self.assertEqual(wand.component_price, 10 * 50 + 1 * 5 * 50)
        self.assertEqual(wand.create_gp, 2250 + 500)
        self.assertEqual(wand.create_xp, 180 + 50)
        self.assertEqual(wand.days, 5)
        scroll = pricing.quote_spell_item('scroll', 8, 15, xp_component=500)
        self.assertEqual(scroll.market_price, 3000 + 2500)
        self.assertEqual(scroll.create_xp, 120 + 500)

    def test_potion_takes_one_day(self):
        self.assertEqual(pricing.quote_spell_item('potion', 3, 5).days, 1)
        self.assertEqual(pricing.quote_spell_item('potion', 3, 5, material_gp=10000).days, 1)
        self.assertEqual(pricing.quote_spell_item('scroll', 5, 9).days, 2)
        self.assertEqual(pricing.quote_spell_item('wand', 3, 5).days, 12)
        self.assertEqual(pricing.quote_spell_item('scroll', 9, 17).days, 4)

    def test_eligibility(self):
        problems = pricing.quote_spell_item('potion', 4, 7).problems
        self.assertIn(('spell_level_too_high', 3), problems)
        self.assertIn(('spell_level_too_high', 4), pricing.quote_spell_item('wand', 5, 9).problems)
        self.assertEqual(pricing.quote_spell_item('scroll', 9, 17).problems, [])
        self.assertIn(('caster_level_too_low', 5), pricing.quote_spell_item('scroll', 3, 4, min_caster_level=5).problems)
        self.assertIn(('personal_range', None), pricing.quote_spell_item('potion', 1, 1, personal_range=True).problems)
        self.assertEqual(pricing.quote_spell_item('scroll', 1, 1, personal_range=True).problems, [])
        with self.assertRaises(ValueError):
            pricing.quote_spell_item('scroll', 10, 20)
        with self.assertRaises(ValueError):
            pricing.quote_spell_item('scroll', 1, 0)

    def test_minimum_caster_levels(self):
        self.assertEqual(pricing.minimum_caster_level('wizard', 3), (5, True))
        self.assertEqual(pricing.minimum_caster_level('sorcerer', 3), (6, True))
        self.assertEqual(pricing.minimum_caster_level('bard', 6), (16, True))
        self.assertEqual(pricing.minimum_caster_level('paladin', 4), (7, True))
        self.assertEqual(pricing.minimum_caster_level('ranger', 1), (2, True))
        self.assertEqual(pricing.minimum_caster_level('cleric', 9), (17, True))
        self.assertEqual(pricing.minimum_caster_level('death-master', 2), (3, False))
        self.assertEqual(pricing.minimum_caster_level('bard', 8), (15, False))

    def test_item_creation_cost_matches_reference_sword(self):
        sword = pricing.item_creation_cost(8000, full_cost=315)
        self.assertEqual((sword['gp'], sword['xp'], sword['days']), (4315, 320, 8))
        self.assertEqual(pricing.item_creation_cost(1001), {'gp': 501, 'xp': 41, 'days': 2, 'magic_gp': 501,
                                                            'full_cost': 0})
        self.assertEqual(pricing.item_creation_cost(1)['days'], 1)
        with self.assertRaises(ValueError):
            pricing.item_creation_cost(-1)


class AbilityRulesTest(SimpleTestCase):
    def test_point_buy(self):
        elite = dict(zip(abilities.ABILITIES, abilities.STANDARD_ARRAYS['elite']))
        nonelite = dict(zip(abilities.ABILITIES, abilities.STANDARD_ARRAYS['nonelite']))
        self.assertEqual(abilities.point_buy_total(elite), 25)
        self.assertEqual(abilities.point_buy_total(nonelite), 15)
        self.assertEqual(abilities.point_buy_cost(18), 16)
        with self.assertRaises(ValueError):
            abilities.point_buy_cost(19)
        self.assertEqual(abilities.step_cost(14, 1), 2)
        self.assertEqual(abilities.step_cost(17, 1), 3)
        self.assertIsNone(abilities.step_cost(18, 1))
        self.assertIsNone(abilities.step_cost(8, -1))

    def test_modifiers_and_racial_adjustments(self):
        self.assertEqual([abilities.ability_modifier(score) for score in (1, 7, 8, 9, 10, 11, 18)],
                         [-5, -2, -1, -1, 0, 0, 4])
        scores = dict.fromkeys(abilities.ABILITIES, 10)
        final = abilities.final_scores(scores, {'con': 2, 'cha': -2, 'int': None})
        self.assertEqual((final['con'], final['cha'], final['int'], final['str']), (12, 8, None, 10))


class ToolFormatTest(SimpleTestCase):
    def test_casting_insight_is_not_class_access(self):
        scores = {'int': 18, 'wis': 12, 'cha': 9}
        self.assertEqual(abilities.casting_insight(scores, 'wizard', 3)['dc'], 17)
        self.assertIsNone(abilities.casting_insight(scores, 'wizard', 9)['dc'])
        self.assertIsNone(abilities.casting_insight(scores, 'sorcerer', 0)['dc'])
        self.assertFalse(abilities.casting_insight(scores, 'paladin', 0)['class_has_level'])
        self.assertFalse(abilities.casting_insight({'cha': 30}, 'bard', 7)['class_has_level'])
        self.assertFalse(abilities.casting_insight({'int': None}, 'wizard', 1)['meets_ability'])

    def test_numbers_follow_language(self):
        with translation.override('en-us'):
            self.assertEqual(tool_number(4315), '4,315')
            self.assertEqual(tool_number(Fraction(25, 2)), '12.5')
            self.assertEqual(tool_number(Fraction(25, 4)), '6.25')
        with translation.override('pt-br'):
            self.assertEqual(tool_number(4315), '4.315')
            self.assertEqual(tool_number(Fraction(25, 2)), '12,5')
        self.assertEqual((tool_signed(2), tool_signed(0), tool_signed(-1)), ('+2', '+0', '−1'))


class ToolPagesTest(TestCase):
    def test_ability_export_and_casting_requirements(self):
        params = dict.fromkeys(abilities.ABILITIES, 8)
        params.update(int=18, budget=25, spell_level=3, casting_class='wizard')
        page = self.client.get('/pt-br/tools/ability-scores/', params)
        self.assertEqual(page.context['casting_insight']['dc'], 17)
        data = self.client.get('/tools/ability-scores/', {**params, 'export': 'json'}).json()
        self.assertTrue(data['valid_point_buy'])
        self.assertEqual(data['final_scores']['int'], 18)
        self.assertNotIn('export', data['configuration'])
        bad = self.client.get('/tools/ability-scores/', {**params, 'budget': 0, 'export': 'json'})
        self.assertEqual(bad.status_code, 422)
        self.assertFalse(bad.json()['valid_point_buy'])

    @classmethod
    def setUpTestData(cls):
        edition = DndEdition.objects.create(name='3.5 Core', system='DnD 3.5', slug='core-35', core=True)
        cls.book = Rulebook.objects.create(dnd_edition=edition, name='Test Handbook', abbr='TH', slug='test-handbook')
        school = SpellSchool.objects.create(name='Evocation', slug='evocation')
        flags = dict(verbal_component=True, somatic_component=True, material_component=False,
                     arcane_focus_component=False, divine_focus_component=False, xp_component=False,
                     meta_breath_component=False, true_name_component=False)
        cls.fireball = Spell.objects.create(rulebook=cls.book, school=school, name='Fireball', slug='fireball',
                                            range='Long (400 ft. + 40 ft./level)', area='20-ft.-radius spread',
                                            description='Boom.', **flags)
        cls.shield = Spell.objects.create(rulebook=cls.book, school=school, name='Shield', slug='shield',
                                          range='Personal', description='A disk of force.', **flags)
        cls.wizard = CharacterClass.objects.create(name='Wizard', slug='wizard', prestige=False)
        cls.sorcerer = CharacterClass.objects.create(name='Sorcerer', slug='sorcerer', prestige=False)
        swordsage = CharacterClass.objects.create(name='Swordsage', slug='swordsage', prestige=False)
        for spell, level in ((cls.fireball, 3), (cls.shield, 1)):
            SpellClassLevel.objects.create(spell=spell, character_class=cls.wizard, level=level)
            SpellClassLevel.objects.create(spell=spell, character_class=cls.sorcerer, level=level)
        SpellClassLevel.objects.create(spell=cls.fireball, character_class=swordsage, level=3)
        reviewer = User.objects.create_user('tools-reviewer')
        PublishedTranslation.objects.create(resource='Spell', target_pk=cls.fireball.pk, locale='pt-br',
                                            payload={'name': 'Bola de Fogo'}, source_digest='stale',
                                            author=reviewer, reviewer=reviewer)
        size = RaceSize.objects.create(name='Medium', order=1)
        cls.dwarf = Race.objects.create(rulebook=cls.book, size=size, name='Dwarf', slug='dwarf', space=5, reach=5,
                                        con=2, cha=-2)
        cls.sword = Item.objects.create(rulebook=cls.book, name='Ring of Testing', slug='ring-of-testing',
                                        type=Item.ItemType.MAGIC, caster_level=5, price_gp=2000,
                                        description='A ring.')

    def test_index_menu_and_indexing_policy(self):
        page = self.client.get(reverse('tools_index'))
        self.assertContains(page, reverse('tools_item_creation'))
        self.assertContains(page, reverse('tools_ability_scores'))
        self.assertNotContains(page, 'noindex')
        self.assertContains(page, 'hreflang="pt-BR"')
        self.assertContains(self.client.get('/pt-br/tools/'), 'Ferramentas')
        result = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
        self.assertContains(result, '<meta name="robots" content="noindex, follow">', html=True)
        self.assertContains(result, 'rel="canonical" href="https://')
        self.assertContains(self.client.get('/robots.txt'), 'Disallow: /tools/search/')

    def test_spell_quotes_use_class_level_and_minimum_caster_level(self):
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
        self.assertEqual(page.context['caster_level'], 5)
        self.assertEqual([quote.market_price for quote in page.context['quotes']], [375, 750, 11250])
        self.assertEqual([quote.eligible for quote in page.context['quotes']], [True, False, True])
        potion = page.content.decode().split('data-kind="potion">', 1)[1].split('</article>', 1)[0]
        self.assertNotIn('tool-price-value', potion)
        self.assertNotIn('tool-facts', potion)
        self.assertNotIn('swordsage', [option['slug'] for option in page.context['class_options']])
        self.assertContains(page, self.fireball.get_absolute_url())
        sorcerer = self.client.get(reverse('tools_item_creation'), {
            'spell': self.fireball.pk, 'cls': 'sorcerer', 'cl': 5, 'base': '%s:wizard:3' % self.fireball.pk})
        self.assertEqual(sorcerer.context['caster_level'], 6)
        raised = self.client.get(reverse('tools_item_creation'), {
            'spell': self.fireball.pk, 'cls': 'wizard', 'cl': 9, 'cl_step': '1',
            'base': '%s:wizard:3' % self.fireball.pk})
        self.assertEqual(raised.context['caster_level'], 10)
        self.assertEqual(raised.context['quotes'][0].market_price, 750)

    def test_personal_spells_cannot_be_potions(self):
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.shield.pk})
        potion = page.context['quotes'][1]
        self.assertFalse(potion.eligible)
        self.assertContains(page, 'Spells with a range of Personal cannot be potions.')

    def test_costly_components_do_not_silently_default_to_free(self):
        self.fireball.xp_component = True
        self.fireball.save()
        page = self.client.get('/tools/item-creation/', {'spell': self.fireball.pk})
        self.assertFalse(page.context['quotes'][0].eligible)
        self.assertContains(page, 'Confirm the costly components')
        page = self.client.get('/tools/item-creation/', {'spell': self.fireball.pk, 'xp': 100, 'component_reviewed': 'yes', 'component_spell': self.fireball.pk})
        self.assertTrue(page.context['quotes'][0].eligible)
        self.assertEqual(page.context['quotes'][0].create_xp, 115)

    def test_potion_targets_and_missing_headers(self):
        for target, area, effect, expected in (
            ('Creature touched', '', '', True),
            ('One humanoid', '', '', True),
            ('', '20-ft.-radius spread', '', False),
            ('', '', 'Ray', False),
            ('One weapon', '', '', False),
            ('', '', '', None),
            ('See text', '', '', None),
            ('Creature touched', 'See text', '', None),
        ):
            with self.subTest(target=target, area=area, effect=effect):
                Spell.objects.filter(pk=self.fireball.pk).update(target=target, area=area, effect=effect)
                page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
                potion = page.context['quotes'][1]
                self.assertEqual(potion.eligible, expected is True)
                self.assertEqual(bool(potion.checks), expected is None)
                self.assertEqual(bool(potion.problems), expected is False)
                if expected is None:
                    self.assertContains(page, 'Check requirements')

    def test_shield_other_and_maneuvers_are_not_potions(self):
        Spell.objects.filter(pk=self.fireball.pk).update(slug='shield-other', area='', target='One creature')
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
        self.assertIn(('potion_caster_target', None), page.context['quotes'][1].problems)
        SpellClassLevel.objects.filter(spell=self.fireball).exclude(character_class__slug='swordsage').delete()
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
        self.assertTrue(all(('not_a_spell', None) in q.problems for q in page.context['quotes']))

    def test_missing_or_unknown_class_progressions_are_not_approved(self):
        SpellClassLevel.objects.filter(spell=self.fireball).delete()
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
        self.assertTrue(all('missing_spell_levels' in q.checks for q in page.context['quotes']))
        custom = CharacterClass.objects.create(name='Custom Caster', slug='custom-caster', prestige=False)
        SpellClassLevel.objects.create(spell=self.fireball, character_class=custom, level=3)
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk})
        self.assertTrue(all('unknown_progression' in q.checks for q in page.context['quotes']))

    def test_manual_level_without_spell_and_search_fallback(self):
        page = self.client.get(reverse('tools_item_creation'), {'level': 0, 'cls': 'wizard'})
        self.assertEqual(page.context['quotes'][0].market_price, Fraction(25, 2))
        self.assertContains(page, 'Choose a spell from the catalog')
        search = self.client.get(reverse('tools_item_creation'), {'q': 'fire'})
        self.assertContains(search, '?spell=%d' % self.fireball.pk)
        portuguese = self.client.get('/pt-br/tools/item-creation/', {'q': 'bola de'})
        self.assertContains(portuguese, 'Bola de Fogo')

    def test_partial_and_json_responses(self):
        partial = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk, 'partial': '1'})
        self.assertNotContains(partial, '<html')
        self.assertContains(partial, 'data-tool-form')
        self.assertEqual(partial['X-Robots-Tag'], 'noindex')
        data = self.client.get(reverse('tools_search'), {'type': 'spell', 'q': 'Fire'}).json()
        self.assertEqual(data['results'][0]['id'], self.fireball.pk)
        data = self.client.get('/pt-br/tools/search/', {'type': 'spell', 'q': 'bola'}).json()
        self.assertEqual(data['results'][0], {'id': self.fireball.pk, 'name': 'Bola de Fogo',
                                              'original': 'Fireball', 'book': 'Test Handbook'})
        items = self.client.get(reverse('tools_search'), {'type': 'item', 'q': 'ring'}).json()
        self.assertEqual(items['results'][0]['id'], self.sword.pk)

    def test_item_mode(self):
        page = self.client.get(reverse('tools_item_creation'), {'mode': 'item', 'price': 8000, 'full': 315})
        self.assertEqual(page.context['market_price'], 8315)
        self.assertEqual(page.context['cost']['gp'], 4315)
        self.assertContains(page, '8,315')
        picked = self.client.get(reverse('tools_item_creation'), {'mode': 'item', 'item': self.sword.pk})
        self.assertEqual(picked.context['price'], 2000)
        self.assertEqual(picked.context['cost'], {'gp': 1000, 'xp': 80, 'days': 2, 'magic_gp': 1000, 'full_cost': 0})
        preset = self.client.get(reverse('tools_item_creation'), {'mode': 'item', 'price': 8000, 'full': 0,
                                                                   'full_preset': 300})
        self.assertEqual(preset.context['full'], 300)
        self.assertEqual(self.client.get(self.sword.get_absolute_url()).context['calculated_cost']['gp'], 1000)

    def test_item_selection_resets_previous_price_but_keeps_later_override(self):
        url = reverse('tools_item_creation')
        for old_price in (0, 8000):
            page = self.client.get(url, {'mode': 'item', 'item': self.sword.pk,
                                        'item_base': '', 'price': old_price, 'full': 315})
            self.assertEqual((page.context['price'], page.context['full']), (2000, 0))
            self.assertEqual(page.context['cost']['gp'], 1000)
            self.assertContains(page, 'name="item_base" value="%s"' % self.sword.pk)
        override = self.client.get(url, {'mode': 'item', 'item': self.sword.pk,
                                        'item_base': str(self.sword.pk), 'price': 8000, 'full': 315})
        self.assertEqual(override.context['cost']['gp'], 4315)
        self.assertEqual(override.context['market_price'], 8315)
        other = Item.objects.create(rulebook=self.book, name='Other Ring', slug='other-ring',
                                    type=Item.ItemType.MAGIC, price_gp=6000)
        changed = self.client.get(url, {'mode': 'item', 'item': other.pk, 'item_base': str(self.sword.pk),
                                       'price': 8000, 'full': 315})
        self.assertEqual((changed.context['price'], changed.context['full']), (6000, 0))

    def test_named_scroll_uses_reviewed_component_before_localization(self):
        from dnd.item_requirements import item_source_digest
        from dnd.models import EditorialProposal, ItemCreationRequirements

        item = self.sword
        item.price_gp = 4825
        item.save(update_fields=['price_gp'])
        reviewer = User.objects.get(username='tools-reviewer')
        proposal = EditorialProposal.objects.create(resource='ItemCreationRequirements', action='item_reqs',
            status='approved', author=reviewer, reviewer=reviewer, payload={})
        row = ItemCreationRequirements.objects.create(
            item=item, proposal=proposal, source={'rulebook_id': self.book.pk, 'pages': [131]},
            source_digest=item_source_digest(item), requirements={
                'kind': 'component', 'en': 'Diamond: 1,000 gp, consumed when scribing.',
                'pt_br': 'Diamante: 1.000 PO, consumido ao escrever.', 'cost_gp': '1000'})
        PublishedTranslation.objects.create(
            resource='Item', target_pk=item.pk, locale='pt-br', payload={'name': 'Pergaminho de teste'},
            source_digest=source_digest(item, translation=True), author=reviewer, reviewer=reviewer)
        for url in (reverse('tools_item_creation'), '/pt-br/tools/item-creation/'):
            response = self.client.get(url, {'mode': 'item', 'item': item.pk})
            self.assertEqual((response.context['price'], response.context['full'], response.context['market_price']),
                             (3825, 1000, 4825))
            self.assertEqual(response.context['cost']['gp'], Fraction(5825, 2))
            self.assertEqual((response.context['cost']['xp'], response.context['cost']['days']), (153, 4))
            override = self.client.get(url, {'mode': 'item', 'item': item.pk, 'item_base': item.pk,
                                            'price': 1125, 'full': 300})
            self.assertEqual(override.context['cost']['gp'], Fraction(1725, 2))
        item.description += ' Source changed.'
        item.save(update_fields=['description'])
        self.assertNotEqual(item_source_digest(item), row.source_digest)
        response = self.client.get(reverse('tools_item_creation'), {'mode': 'item', 'item': item.pk})
        self.assertEqual(response.context['full'], 0)

    def test_reviewed_masterwork_parts_are_paid_in_full_for_named_items(self):
        from dnd.item_requirements import item_source_digest
        from dnd.models import EditorialProposal, ItemCreationRequirements

        item = self.sword
        reviewer = User.objects.get(username='tools-reviewer')
        proposal = EditorialProposal.objects.create(resource='ItemCreationRequirements', action='item_reqs',
            status='approved', author=reviewer, reviewer=reviewer, payload={})
        for market, base, expected_gp, xp, days in ((26320, 320, 13320, 1040, 26), (6610, 610, 3610, 240, 6)):
            item.price_gp = market
            item.save(update_fields=['price_gp'])
            ItemCreationRequirements.objects.update_or_create(item=item, defaults={
                'proposal': proposal, 'source': {'rulebook_id': self.book.pk, 'pages': [59]},
                'source_digest': item_source_digest(item), 'requirements': {
                    'kind': 'component', 'en': 'Masterwork base equipment incorporated in the final item.',
                    'pt_br': 'Equipamento-base obra-prima incorporado ao item final.', 'cost_gp': str(base)}})
            for prefix in ('', '/pt-br'):
                response = self.client.get(prefix + '/tools/item-creation/', {'mode': 'item', 'item': item.pk})
                self.assertEqual((response.context['price'], response.context['full']), (market - base, base))
                self.assertEqual((response.context['cost']['gp'], response.context['cost']['xp'],
                                  response.context['cost']['days']), (expected_gp, xp, days))

    def test_spell_created_item_never_uses_crafting_estimate_even_with_stale_source_or_query_override(self):
        from dnd.item_requirements import item_source_digest
        from dnd.models import EditorialProposal, ItemCreationRequirements

        item = self.sword
        item.price_gp = 110
        item.cost_to_create = '50 gp in material; supply the object and the spell casting'
        item.save()
        reviewer = User.objects.get(username='tools-reviewer')
        proposal = EditorialProposal.objects.create(resource='Item', action='item_reqs',
            status='approved', author=reviewer, reviewer=reviewer, payload={})
        ItemCreationRequirements.objects.create(item=item, proposal=proposal,
            source={'rulebook_id': self.book.pk, 'pages': [1], 'creation_method': 'spellcasting'},
            source_digest=item_source_digest(item),
            requirements={'kind': 'spell', 'original_name': self.fireball.name})
        for stale in (False, True):
            if stale:
                item.description += ' Source changed.'
                item.save(update_fields=['description'])
            for prefix in ('', '/pt-br'):
                response = self.client.get(prefix + '/tools/item-creation/', {
                    'mode': 'item', 'item': item.pk, 'item_base': str(item.pk), 'price': 10000, 'full': 0})
                self.assertIsNone(response.context['cost'])
                self.assertEqual(response.context['creation_method_current'], not stale)
                self.assertContains(response, 'data-creation-method="spellcasting"')
                self.assertNotContains(response, 'id="tool-price"')
                self.assertNotContains(response, 'tool-result tool-result-wide is-ok')
                self.assertContains(response, item.get_absolute_url())

    def test_specific_item_cost_is_preserved_and_fresh_translation_used(self):
        self.sword.cost_to_create = '1,200 gp, 80 XP, 2 days.'
        self.sword.save()
        reviewer = User.objects.get(username='tools-reviewer')
        row = PublishedTranslation.objects.create(
            resource='Item', target_pk=self.sword.pk, locale='pt-br',
            payload={'name': 'Anel de Teste', 'cost_to_create': '1.200 po, 80 XP, 2 dias.'},
            source_digest=source_digest(self.sword, translation=True), author=reviewer, reviewer=reviewer)
        en = self.client.get(reverse('tools_item_creation'), {'mode': 'item', 'item': self.sword.pk})
        self.assertEqual(en.context['book_cost'], '1,200 gp, 80 XP, 2 days')
        self.assertContains(en, 'Published creation cost')
        pt = self.client.get('/pt-br/tools/item-creation/', {'mode': 'item', 'item': self.sword.pk})
        self.assertEqual(pt.context['book_cost'], '1.200 po, 80 XP, 2 dias')
        self.assertContains(pt, 'Custo de criação publicado')
        self.assertEqual(pt.context['cost']['gp'], 1000)  # Explicitly a separate generic estimate.
        row.source_digest = 'obsolete'
        row.save(update_fields=['source_digest'])
        stale = self.client.get('/pt-br/tools/item-creation/', {'mode': 'item', 'item': self.sword.pk})
        self.assertEqual(stale.context['book_cost'], '1,200 gp, 80 XP, 2 days')

    def test_money_inputs_keep_copper_precision(self):
        page = self.client.get(reverse('tools_item_creation'), {'mode': 'item', 'price': '1001', 'full': '0.5'})
        self.assertEqual(page.context['cost']['gp'], 501)
        self.assertEqual(page.context['market_price'], Fraction(2003, 2))
        page = self.client.get(reverse('tools_item_creation'), {'spell': self.fireball.pk, 'material': '0.5'})
        self.assertEqual(page.context['quotes'][0].create_gp, 188)

    def test_ability_scores(self):
        page = self.client.get(reverse('tools_ability_scores'))
        self.assertEqual((page.context['spent'], page.context['remaining']), (0, 25))
        elite = self.client.get(reverse('tools_ability_scores'), {'preset': 'elite', 'race': self.dwarf.pk})
        rows = {row['key']: row for row in elite.context['rows']}
        self.assertEqual(elite.context['spent'], 25)
        self.assertEqual((rows['con']['final'], rows['con']['modifier']), (15, 2))
        self.assertEqual((rows['cha']['final'], rows['cha']['modifier']), (6, -2))
        self.assertFalse(rows['str']['can_raise'])
        self.assertContains(elite, self.dwarf.get_absolute_url())
        raised = self.client.get(reverse('tools_ability_scores'), {'str': 8, 'budget': 32, 'op': 'str:up'})
        self.assertEqual(raised.context['scores']['str'], 9)
        swapped = self.client.get(reverse('tools_ability_scores'), {'str': 15, 'dex': 8, 'op': 'dex:swap'})
        self.assertEqual((swapped.context['scores']['str'], swapped.context['scores']['dex']), (8, 15))
        clamped = self.client.get(reverse('tools_ability_scores'), {'str': 40, 'budget_preset': 32})
        self.assertEqual((clamped.context['scores']['str'], clamped.context['budget']), (18, 32))
        self.assertContains(self.client.get('/pt-br/tools/ability-scores/'), 'Força')

    def test_spell_page_links_to_calculator(self):
        page = self.client.get(self.fireball.get_absolute_url())
        self.assertContains(page, '%s?spell=%d' % (reverse('tools_item_creation'), self.fireball.pk))
