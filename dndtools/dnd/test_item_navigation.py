import json
import re
from urllib.parse import urlsplit

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils.translation import override

from dnd.editorial import source_digest
from dnd.items.categories import classified_items
from dnd.models import DndEdition, Item, ItemProperty, ItemSlot, PublishedTranslation, Rulebook


class ItemNavigationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        edition = DndEdition.objects.create(name='Core 3.5', system='DnD 3.5', slug='core-35', core=True)
        cls.book = Rulebook.objects.create(name='Source Book', abbr='SRC', slug='source-book', dnd_edition=edition)
        body = ItemSlot.objects.create(name='Body', slug='body')
        shield = ItemSlot.objects.create(name='Armor or shield', slug='armor-or-shield')
        reviewer = User.objects.create(username='item-navigation-review')
        for name, slug, typ, slot, price in (
            ('Padded Armor', 'padded-armor', 'MUN', body, 5),
            ('Potion Bracer', 'potion-bracer', 'MUN', None, 100),
            ('Tactical Vest', 'tactical-vest', 'MUN', None, 5),
            ('Mithral Heavy Shield', 'mithral-heavy-shield', 'MUN', shield, 1020),
            ('Robe of Stars', 'robe-stars', 'MAG', body, 58000),
            ('Rod of Cancellation', 'rod-cancellation', 'MAG', None, 11000),
            ('Gilded Brooch', 'brooch', 'MAG', None, 1000),
        ):
            item = Item.objects.create(name=name, slug=slug, type=typ, body_slot=slot,
                                       rulebook=cls.book, price_gp=price, description='Catalog rules.')
            PublishedTranslation.objects.create(resource='Item', target_pk=item.pk, locale='pt-br',
                                                source_digest=source_digest(item, translation=True),
                                                payload={'name': name + ' PT', 'description': 'Regras do catálogo.'},
                                                author=reviewer, reviewer=reviewer)

    def test_lists_and_details_share_classification(self):
        expected = {'padded-armor': 'armor-and-shields', 'potion-bracer': 'by-rulebook',
                    'tactical-vest': 'by-rulebook', 'mithral-heavy-shield': 'armor-and-shields',
                    'robe-stars': 'worn-magic-items', 'rod-cancellation': 'rods', 'brooch': 'magical'}
        self.assertEqual(dict(classified_items(Item.objects.all()).values_list('slug', 'catalog_category')), expected)
        with override('en-us'):
            for category, slugs in (
                ('armor-and-shields', {'padded-armor', 'mithral-heavy-shield'}), ('rods', {'rod-cancellation'}),
                ('worn-magic-items', {'robe-stars'}),
                ('mundane', {'padded-armor', 'potion-bracer', 'tactical-vest', 'mithral-heavy-shield'}),
                ('magical', {'robe-stars', 'rod-cancellation', 'brooch'}),
            ):
                with self.subTest(category=category):
                    url = reverse('item_category', args=(category,))
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual({item.slug for item in response.context['item_list']}, slugs)
            self.assertEqual(self.client.get('/items/categories/unknown/').status_code, 404)

    def test_mic_source_sections_classify_specific_equipment_without_changing_body_slots(self):
        mic = Rulebook.objects.create(name='Magic Item Compendium', slug='magic-item-compendium',
            abbr='MIC', dnd_edition=self.book.dnd_edition)
        held = ItemSlot.objects.create(name='Held', slug='held')
        body = ItemSlot.objects.get(slug='body')
        melee = ItemProperty.objects.create(name='Melee weapon', slug='melee-weapon')
        expected = {}
        for slug, page, slot, kind, prop, category in (
            ('bearskin-armor', 16, body, 'MAG', None, 'armor-and-shields'),
            ('wrapped-tower', 24, held, 'MAG', None, 'armor-and-shields'),
            ('zombie-hide-armor', 24, body, 'MAG', None, 'armor-and-shields'),
            ('clasp-of-energy-protection', 24, held, 'MAG', None, 'augment-crystals'),
            ('arrow-biting', 46, held, 'MAG', None, 'weapons'),
            ('scourge-of-pain', 59, None, 'MAG', None, 'weapons'),
            ('weakening', 47, None, 'ENH', melee, 'weapon-enhancements'),
        ):
            item = Item.objects.create(rulebook=mic, name=slug, slug=slug, page=page,
                body_slot=slot, type=kind, property=prop, description='Source rules.')
            expected[item.pk] = category
        self.assertEqual(dict(classified_items(Item.objects.filter(rulebook=mic)).values_list(
            'pk', 'catalog_category')), expected)
        for prefix in ('', '/pt-br'):
            for category in ('armor-and-shields', 'weapons', 'augment-crystals'):
                page = self.client.get(prefix + '/items/categories/' + category + '/',
                    {'rulebook__slug': mic.slug})
                self.assertEqual({row.pk for row in page.context['item_list']},
                    {pk for pk, value in expected.items() if value == category})
        self.assertEqual(Item.objects.get(slug='bearskin-armor').body_slot, body)
        other = Item.objects.create(rulebook=self.book, name='Other held object', slug='other-held',
            page=59, body_slot=held, type='MAG', description='Another book.')
        self.assertNotEqual(classified_items(Item.objects.filter(pk=other.pk)).get().catalog_category, 'weapons')

    def test_mic_gauntlets_remain_visible_as_both_worn_equipment_and_weapons(self):
        mic = Rulebook.objects.create(name='Magic Item Compendium', slug='magic-item-compendium',
            abbr='MIC', dnd_edition=self.book.dnd_edition)
        hands = ItemSlot.objects.create(name='Hands', slug='hands')
        item = Item.objects.create(rulebook=mic, name='Gauntlets of Destruction',
            slug='gauntlets-of-destruction', page=192, body_slot=hands,
            type='MAG', description='Masterwork spiked gauntlets.')
        for prefix in ('', '/pt-br'):
            for category in ('weapons', 'worn-magic-items'):
                page = self.client.get(prefix + '/items/categories/' + category + '/',
                    {'rulebook__slug': mic.slug})
                self.assertEqual({row.pk for row in page.context['item_list']}, {item.pk})
            self.assertEqual(self.client.get(prefix + item.get_absolute_url()).context[
                'request'].item_category, 'weapons')

    def test_weapon_property_keeps_hand_worn_and_unslotted_mundane_weapons_in_list(self):
        melee = ItemProperty.objects.create(name='Melee weapon', slug='melee-weapon')
        hands = ItemSlot.objects.create(name='Hands', slug='hands')
        weapons = [Item.objects.create(name=name, slug=slug, type='MUN', body_slot=slot,
                                       property=melee, rulebook=self.book, description='Weapon rules.')
                   for name, slug, slot in [('Gauntlet', 'gauntlet', hands),
                                             ('Spiked gauntlet', 'gauntlet-spiked', hands),
                                             ('Rapier', 'rapier', None)]]
        Item.objects.create(name='Weapon property', slug='weapon-property', type='ENH',
                            property=melee, rulebook=self.book, description='Enhancement rules.')
        for prefix in ('', '/pt-br'):
            page = self.client.get(prefix + '/items/categories/weapons/')
            self.assertEqual({item.pk for item in page.context['item_list']}, {item.pk for item in weapons})
            for item in weapons:
                detail = self.client.get(prefix + item.get_absolute_url())
                self.assertEqual(detail.context['request'].item_category, 'weapons')

    def test_weapons_that_also_act_as_shields_are_found_in_both_filtered_lists(self):
        weapon=ItemSlot.objects.create(name='Weapon',slug='weapon')
        shield=ItemProperty.objects.create(name='Shield',slug='shield')
        items=[Item.objects.create(rulebook=self.book,name=name,slug=slug,type='MUN',body_slot=weapon,
                                   property=shield,description='A weapon that also grants a shield bonus.')
               for name,slug in [('Dwarven Buckler-Axe','dwarven-buckler-axe'),('Gnome Tortoise Blade','gnome-tortoise-blade')]]
        excluded=Item.objects.create(rulebook=self.book,name='Shield enhancement',slug='shield-enhancement',
                                     type='ENH',body_slot=weapon,property=shield,description='An enhancement, not a weapon.')
        for prefix in ('','/pt-br'):
            for route in ('/items/categories/weapons/','/equipment/armor/'):
                page=self.client.get(prefix+route,{'rulebook__slug':self.book.slug,'_filter':'1'})
                ids={item.pk for item in page.context['item_list']}
                self.assertTrue({item.pk for item in items}<=ids)
                self.assertNotIn(excluded.pk,ids)
            for item in items:
                detail=self.client.get(prefix+item.get_absolute_url())
                self.assertEqual(detail.context['request'].item_category,'armor-and-shields')

    def test_shield_attachment_is_visible_without_reclassifying_special_materials(self):
        shield = ItemProperty.objects.create(name='Shield', slug='shield')
        both = ItemProperty.objects.create(name='Armor or shield', slug='armor-or-shield')
        spikes = Item.objects.create(rulebook=self.book, name='Shield Spikes', slug='shield-spikes',
                                     type='MUN', property=shield, description='Shield attachment rules.')
        mithral = Item.objects.create(rulebook=self.book, name='Mithral', slug='mithral',
                                      type='MUN', property=both, description='Special material rules.')
        categories = dict(classified_items(Item.objects.filter(pk__in=[spikes.pk, mithral.pk]))
                          .values_list('pk', 'catalog_category'))
        self.assertEqual(categories, {spikes.pk: 'armor-and-shields', mithral.pk: 'special-materials'})
        for prefix in ('', '/pt-br'):
            response = self.client.get(prefix + '/equipment/armor/')
            self.assertIn(spikes.pk, {item.pk for item in response.context['item_list']})

    def test_complete_book_equipment_uses_verified_categories_without_global_name_matching(self):
        arcane = Rulebook.objects.create(name='Complete Arcane', slug='complete-arcane', dnd_edition=self.book.dnd_edition)
        divine = Rulebook.objects.create(name='Complete Divine', slug='complete-divine', dnd_edition=self.book.dnd_edition)
        expected = {}
        for book, name, typ, category in (
            (arcane, "Warlock's Scepter", 'MAG', 'rods'),
            (divine, 'Chromatic Rod', 'MAG', 'rods'),
            (arcane, 'Starmetal', 'MUN', 'special-materials'),
            (self.book, "Warlock's Scepter", 'MAG', 'magical'),
            (self.book, 'Chromatic Rod', 'MAG', 'magical'),
            (self.book, 'Starmetal', 'MUN', 'by-rulebook'),
        ):
            item = Item.objects.create(name=name, slug='verified-equipment-'+str(len(expected)),
                                       rulebook=book, type=typ, description='Source rules.')
            expected[item.pk] = category
        self.assertEqual(dict(classified_items(Item.objects.filter(pk__in=expected)).values_list('pk', 'catalog_category')), expected)
        for prefix in ('', '/pt-br'):
            for category in ('rods', 'special-materials'):
                page = self.client.get(prefix + '/items/categories/' + category + '/', {'rulebook__slug': arcane.slug})
                self.assertEqual({item.pk for item in page.context['item_list']},
                                 {pk for pk, assigned in expected.items() if assigned == category and Item.objects.get(pk=pk).rulebook_id == arcane.pk})

    def test_verified_materials_from_other_books_are_filterable_without_reclassifying_magic(self):
        material=ItemProperty.objects.create(name='Special material',slug='special-material')
        item=Item.objects.create(rulebook=self.book,name='Reviewed alloy',slug='reviewed-alloy',
                                 type='MUN',property=material,description='Material rules.')
        Item.objects.create(rulebook=self.book,name='Unrelated metal tool',slug='unrelated-metal-tool',
                            type='MUN',description='Ordinary tool rules.')
        Item.objects.create(rulebook=self.book,name='Enchanted object',slug='enchanted-object',
                            type='MAG',property=material,description='Magic rules.')
        for prefix in ('','/pt-br'):
            response=self.client.get(prefix+'/items/categories/special-materials/',{'rulebook__slug':self.book.slug})
            self.assertEqual({obj.pk for obj in response.context['item_list']},{item.pk})
            self.assertEqual(self.client.get(prefix+item.get_absolute_url()).context['request'].item_category,'special-materials')

    def test_wondrous_property_extends_other_items_without_absorbing_worn_items(self):
        wondrous = ItemProperty.objects.create(name='Wondrous item', slug='wondrous-item')
        held = ItemSlot.objects.create(name='Held', slug='held')
        item = Item.objects.create(rulebook=self.book, name='Curated vessel', slug='curated-vessel',
                                   type='MAG', body_slot=held, property=wondrous, description='Source rules.')
        worn = Item.objects.create(rulebook=self.book, name='Curated garment', slug='curated-garment',
                                   type='MAG', body_slot=ItemSlot.objects.get(slug='body'),
                                   property=wondrous, description='Source rules.')
        staff = Item.objects.create(rulebook=self.book, name='Staff of an unrelated source', slug='unrelated-staff',
                                    type='MAG', body_slot=held, description='Source rules.')
        expected = {item.pk: 'wondrous-items', worn.pk: 'worn-magic-items', staff.pk: 'magical'}
        self.assertEqual(dict(classified_items(Item.objects.filter(pk__in=expected)).values_list('pk', 'catalog_category')), expected)
        for prefix in ('', '/pt-br'):
            response = self.client.get(prefix + '/items/categories/wondrous-items/', {'rulebook__slug': self.book.slug})
            self.assertEqual({row.pk for row in response.context['item_list']}, {item.pk})

    def test_localized_breadcrumbs_menu_and_crafting_cost(self):
        for slug, leaf in [('padded-armor', 'armor-and-shields'), ('potion-bracer', 'by-rulebook'),
                           ('tactical-vest', 'by-rulebook'), ('mithral-heavy-shield', 'armor-and-shields'),
                           ('rod-cancellation', 'rods')]:
            item = Item.objects.get(slug=slug)
            for language in ('en-us', 'pt-br'):
                with self.subTest(slug=slug, language=language), override(language):
                    prefix = '/pt-br' if language == 'pt-br' else ''
                    response = self.client.get(item.get_absolute_url(), follow=True)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.context['request'].item_category, leaf)
                    path = response.context['category_path']
                    self.assertEqual(response.context['show_book_crumb'], leaf == 'by-rulebook')
                    self.assertContains(response, 'href="%s" aria-current="location"' % path[-1]['url'])
                    scripts = re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                                         response.content.decode(), flags=re.DOTALL)
                    schema = next(data for data in map(json.loads, scripts) if data['@type'] == 'BreadcrumbList')
                    crumbs = schema['itemListElement']
                    expected_urls = [prefix + '/', prefix + '/items/', *(link['url'] for link in path)]
                    if leaf == 'by-rulebook':
                        expected_urls.append(f'{prefix}/items/{self.book.slug}--{self.book.pk}/')
                    expected_urls.append(response.context['request'].path)
                    self.assertEqual([urlsplit(crumb['item']).path for crumb in crumbs], expected_urls)
                    self.assertEqual(crumbs[-1]['name'], item.name + (' PT' if prefix else ''))
                    if leaf == 'by-rulebook':
                        self.assertEqual(path[-1]['url'], prefix + '/items/by-rulebooks/')
                    elif leaf == 'armor-and-shields':
                        self.assertEqual(path[-1]['url'], prefix + '/equipment/armor/')
                        category_response = self.client.get(path[-1]['url'])
                        self.assertEqual(category_response.status_code, 200)
                        self.assertContains(category_response, item.get_absolute_url())
                    else:
                        self.assertEqual(path[-1]['url'], prefix + '/items/categories/' + leaf + '/')
                    if item.type == Item.ItemType.MUNDANE:
                        self.assertIsNone(response.context['calculated_cost'])
                        self.assertNotContains(response, 'Cost to Create:')
                        self.assertNotContains(response, 'Custo de criação:')
                    else:
                        self.assertEqual([x['url'] for x in path],
                                         [prefix + '/items/categories/' + key + '/' for key in ('magical', 'rods')])
                        for part in (('5.500 po', '440 XP', '11 dias') if language == 'pt-br'
                                     else ('5,500 gp', '440 XP', '11 days')):
                            self.assertContains(response, part)
