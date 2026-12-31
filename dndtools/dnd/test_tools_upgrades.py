from fractions import Fraction

from django.test import SimpleTestCase, TestCase
from dnd.tools.upgrades import COMMON_EFFECTS, common_effect_cost, combine_worn_effects, combine_effect_list, improve_existing_price
from dnd import test_tools
from dnd.models import Item, ItemSlot


class UpgradeRulesTest(SimpleTestCase):
    @staticmethod
    def ordinary(price, existing=False, source='matching', destination='matching'):
        return {'price': price, 'existing': existing, 'source_affinity': source, 'affinity': destination}

    def test_multiple_effects_reprice_existing_bundle_and_are_order_independent(self):
        # Existing feather falling + jumping costs 5,800. Adding force shield
        # makes the 8,500 effect primary; the former primary also gets +50%.
        effects = [self.ordinary(2500, True), self.ordinary(2200, True), self.ordinary(8500)]
        result = combine_effect_list(effects, 'ring')
        self.assertEqual((result['before_price'], result['final_price'], result['increase']), (5800, 15550, 9750))
        self.assertEqual(combine_effect_list(list(reversed(effects)), 'ring')['final_price'], 15550)

    def test_affinity_and_common_effects_are_not_charged_twice(self):
        effects = [self.ordinary(10000, True), self.ordinary(2000, destination='unusual'),
                   {'common': 'dex', 'old': 0, 'new': 2}]
        result = combine_effect_list(effects, 'feet')
        self.assertEqual((result['final_price'], result['increase']), (18500, 8500))
        # Same ordinary effect with an already adjusted reference price.
        effects[1] = self.ordinary(3000, source='unusual', destination='unusual')
        self.assertEqual(combine_effect_list(effects, 'feet')['final_price'], 18500)
        effects[1]['affinity'] = 'matching'
        self.assertEqual(combine_effect_list(effects, 'feet')['final_price'], 17000)

    def test_common_effect_improvements_and_separate_energies(self):
        effects = [{'common': 'energy', 'energy': 'fire', 'old': 5, 'new': 10},
                   {'common': 'energy', 'energy': 'cold', 'old': 0, 'new': 5}]
        result = combine_effect_list(effects, 'body')
        self.assertEqual((result['before_price'], result['final_price'], result['increase']), (4000, 16000, 12000))
        effects[1]['energy'] = 'fire'
        with self.assertRaises(ValueError):
            combine_effect_list(effects, 'body')

    def test_unchecked_affinity_invalid_slot_duplicate_bonus_and_no_improvement(self):
        bad_lists = [
            [self.ordinary(1000), self.ordinary(2000, destination='')],
            [self.ordinary(1000, True, destination='unusual'), self.ordinary(2000)],
            [self.ordinary(1000, True), {'common': 'int', 'old': 0, 'new': 2}],
            [{'common': 'dex', 'old': 0, 'new': 2}, {'common': 'dex', 'old': 0, 'new': 4}],
            [self.ordinary(1000, True), self.ordinary(2000, True)],
        ]
        for effects in bad_lists:
            with self.subTest(effects=effects), self.assertRaises(ValueError):
                combine_effect_list(effects, 'feet')
    def test_all_table_611_steps_against_printed_increments(self):
        steps = {
            'deflection': (2000, 6000, 10000, 14000, 18000),
            'armor': (1000, 3000, 5000, 7000, 9000, 11000, 13000, 15000),
            'natural': (2000, 6000, 10000, 14000, 18000),
            'cha': (4000, 12000, 20000), 'con': (4000, 12000, 20000),
            'dex': (4000, 12000, 20000), 'int': (4000, 12000, 20000),
            'str': (4000, 12000, 20000), 'wis': (4000, 12000, 20000),
            'energy': (4000, 8000, 16000, 16000), 'saves': (1000, 3000, 5000, 7000, 9000),
        }
        for key, increases in steps.items():
            effect = COMMON_EFFECTS[key]
            values = sorted(effect.prices)
            for old, new, expected in zip(values, values[1:], increases):
                with self.subTest(effect=key, old=old, new=new):
                    quote = common_effect_cost(key, old, new, effect.slots[0])
                    self.assertEqual(quote['increase'], expected)
                    self.assertEqual(quote['gp'], expected / 2)
                    self.assertEqual(quote['xp'], expected / 25)
                    self.assertEqual(quote['surcharge'], 0)

    def test_mic_dexterity_boots_and_example_discrepancy(self):
        first = common_effect_cost('dex', 0, 2, 'feet')
        self.assertEqual((first['increase'], first['gp'], first['xp'], first['days']), (4000, 2000, 160, 4))
        improved = common_effect_cost('dex', 2, 4, 'feet')
        self.assertEqual((improved['increase'], improved['gp'], improved['xp'], improved['days']), (12000, 6000, 480, 12))
        self.assertEqual(common_effect_cost('dex', 0, 6, 'feet')['increase'], 36000)

    def test_slot_and_armor_footnote_and_saving_throw_requirements(self):
        with self.assertRaises(ValueError):
            common_effect_cost('wis', 0, 2, 'hands')
        with self.assertRaises(ValueError):
            common_effect_cost('armor', 0, 1, 'body', nonmagical_armor=True)
        self.assertEqual(common_effect_cost('saves', 1, 5, 'shoulders')['minimum_caster_level'], 15)
        for old, new in ((2, 2), (4, 2), (1, 4), (0, 8)):
            with self.assertRaises(ValueError):
                common_effect_cost('dex', old, new, 'feet')

    def test_combination_examples_in_both_orders(self):
        feather = combine_worn_effects(2500, 2200)
        self.assertEqual((feather['increase'], feather['gp'], feather['xp'], feather['days']), (3300, 1650, 132, 4))
        force = combine_worn_effects(2500, 8500)
        self.assertEqual((force['increase'], force['final_price']), (9750, 12250))
        self.assertEqual(combine_worn_effects(8500, 2500)['final_price'], 12250)
        self.assertEqual(combine_worn_effects(101, 100)['gp'], Fraction(150, 2))

    def test_same_effect_upgrade_and_invalid_prices(self):
        quote = improve_existing_price(2315, 98315)
        self.assertEqual((quote['increase'], quote['gp'], quote['xp'], quote['days']), (96000, 48000, 3840, 96))
        for old, new in ((100, 100), (200, 100), (-1, 100)):
            with self.assertRaises(ValueError):
                improve_existing_price(old, new)


class UpgradePagesTest(TestCase):
    """Reuse the catalog fixture; test upgrade forms as a user sees them."""
    setUpTestData = classmethod(test_tools.ToolPagesTest.setUpTestData.__func__)
    def test_common_effect_pages_and_missing_slot(self):
        for prefix in ('', '/pt-br'):
            page = self.client.get(prefix + '/tools/item-upgrades/', {'effect': 'dex', 'old': 2, 'new': 4, 'slot': 'feet'})
            self.assertEqual(page.context['result']['days'], 12)
            self.assertEqual(page.context['result']['gp'], 6000)
            self.assertContains(page, 'Magic Item Compendium')
        page = self.client.get('/tools/item-upgrades/')
        self.assertIsNone(page.context['result'])
        self.assertContains(page, 'Complete these choices')

    def test_spell_created_source_or_added_effect_blocks_crafting_costs_even_when_stale(self):
        from django.contrib.auth.models import User
        from dnd.item_requirements import item_source_digest
        from dnd.models import EditorialProposal, ItemCreationRequirements

        feet = ItemSlot.objects.create(name='Feet', slug='feet')
        torch = self.sword
        torch.price_gp, torch.body_slot = 110, feet
        torch.save()
        other = Item.objects.create(rulebook=self.book, name='Ordinary crafted item', slug='ordinary-crafted',
                                    type=Item.ItemType.MAGIC, price_gp=1000, body_slot=feet)
        reviewer = User.objects.get(username='tools-reviewer')
        proposal = EditorialProposal.objects.create(resource='Item', action='item_reqs',
            status='approved', author=reviewer, reviewer=reviewer, payload={})
        ItemCreationRequirements.objects.create(item=torch, proposal=proposal,
            source={'rulebook_id': self.book.pk, 'pages': [1], 'creation_method': 'spellcasting'},
            source_digest=item_source_digest(torch), requirements={'kind': 'spell', 'original_name': self.fireball.name})
        for stale in (False, True):
            if stale:
                torch.description += ' Changed source.'
                torch.save(update_fields=['description'])
            for method in ('common', 'combine', 'improve'):
                for is_added in (False, True):
                    if method == 'common' and is_added:
                        continue
                    first, second = (other, torch) if is_added else (torch, other)
                    params = dict(method=method, item=first.pk, item_base=str(first.pk),
                        added_item=second.pk, added_base=str(second.pk), confirmed='yes', slot='feet',
                        old_price=first.price_gp, new_price=2000, effect='dex', old=0, new=2,
                        e0_source_affinity='matching', e0_affinity='matching',
                        e1_source_affinity='matching', e1_affinity='matching')
                    for prefix in ('', '/pt-br'):
                        with self.subTest(stale=stale, method=method, is_added=is_added, locale=prefix):
                            page = self.client.get(prefix+'/tools/item-upgrades/', params)
                            self.assertIsNone(page.context['result'])
                            self.assertEqual(page.context['spellcasting_item'].pk, torch.pk)
                            self.assertContains(page, 'data-creation-method="spellcasting"')
                            self.assertNotContains(page, 'class="tool-price-value"')

    def test_invalid_common_slots_and_nonmagical_armor_hide_result(self):
        for params in ({'effect': 'wis', 'slot': 'hands'},
                       {'effect': 'armor', 'slot': 'body', 'item_kind': 'armor'},
                       {'effect': 'armor', 'slot': 'body'},
                       {'effect': 'dex', 'slot': 'feet', 'old': 4, 'new': 2}):
            page = self.client.get('/tools/item-upgrades/', params)
            self.assertIsNone(page.context['result'])
            self.assertNotContains(page, 'class="tool-price-value"')

    def test_combining_requires_explicit_scope_and_uses_cheaper_effect(self):
        params = {'method': 'combine', 'old_price': 2500, 'new_price': 8500, 'slot': 'ring'}
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertIsNone(page.context['result'])
        params['confirmed'] = 'yes'
        params.update(e0_source_affinity='matching', e0_affinity='matching',
                      e1_source_affinity='matching', e1_affinity='matching')
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertEqual(page.context['result']['increase'], 9750)
        params['method'] = 'improve'
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertEqual(page.context['result']['increase'], 6000)

    def test_catalog_selection_prices_slots_and_previous_confirmation(self):
        ring = ItemSlot.objects.create(name='Ring', slug='ring')
        feet = ItemSlot.objects.create(name='Feet', slug='feet')
        self.sword.body_slot = ring
        self.sword.save()
        added = Item.objects.create(rulebook=self.book, name='Greater Ring', slug='greater-ring',
                                    type=Item.ItemType.MAGIC, price_gp=8500, body_slot=ring)
        params = {'method': 'combine', 'item': self.sword.pk, 'added_item': added.pk,
                  'old_price': 1, 'new_price': 1, 'slot': 'feet', 'confirmed': 'yes'}
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertEqual((page.context['old_price'], page.context['new_price'], page.context['slot']), (2000, 8500, 'ring'))
        self.assertIsNone(page.context['result'])  # A prior confirmation cannot approve a different selection.
        params.update(item_base=str(self.sword.pk), added_base=str(added.pk), old_price=2000, new_price=8500)
        params.update(e0_source_affinity='matching', e0_affinity='matching',
                      e1_source_affinity='matching', e1_affinity='matching')
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertEqual(page.context['result']['increase'], 9500)
        added.body_slot = feet
        added.save()
        page = self.client.get('/tools/item-upgrades/', params)
        # A different source slot is not automatically an affinity mismatch.
        self.assertEqual(page.context['result']['increase'], 9500)

    def test_component_list_add_remove_mismatch_and_translation(self):
        params = {'method': 'combine', 'slot': 'feet', 'old_price': 5800,
                  'confirmed': 'yes', 'effect_count': 3,
                  'e0_price': 2500, 'e0_status': 'existing',
                  'e1_price': 2200, 'e1_status': 'existing', 'e2_price': 8500}
        for index in range(3):
            params['e%d_source_affinity' % index] = 'matching'
            params['e%d_affinity' % index] = 'matching'
        for prefix in ('', '/pt-br'):
            page = self.client.get(prefix + '/tools/item-upgrades/', params)
            self.assertEqual(page.context['result']['increase'], 9750)
        params['old_price'] = 5000
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertIsNone(page.context['result'])
        self.assertNotContains(page, 'class="tool-price-value"')
        params.update(old_price=5800, effects_action='add')
        page = self.client.get('/tools/item-upgrades/', params)
        self.assertEqual(page.context['effect_count'], 4)
        self.assertIsNone(page.context['result'])
        params.update(effect_count=4, effects_action='remove')
        self.assertEqual(self.client.get('/tools/item-upgrades/', params).context['result']['increase'], 9750)
        params.update(effect_count=3, effects_action='', slot='ring', e2_common='deflection', e2_type_base='ordinary')
        self.assertEqual(self.client.get('/tools/item-upgrades/', params).context['result']['increase'], 2000)

    def test_slotless_catalog_entry_cannot_be_disguised_as_worn_item(self):
        self.sword.body_slot = ItemSlot.objects.create(name='held', slug='held')
        self.sword.save()
        page = self.client.get('/tools/item-upgrades/', {'item': self.sword.pk, 'slot': 'feet'})
        self.assertIsNone(page.context['result'])
        Item.objects.create(rulebook=self.book, name='Ring Property', slug='ring-property',
                            type=Item.ItemType.ENHANCEMENT, price_bonus=1)
        data = self.client.get('/tools/search/', {'type': 'upgrade-item', 'q': 'Ring'}).json()
        self.assertEqual([row['id'] for row in data['results']], [self.sword.pk])
