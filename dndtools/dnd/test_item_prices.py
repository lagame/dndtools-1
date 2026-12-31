import json
from decimal import Decimal
from fractions import Fraction

from django import forms
from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.exceptions import IrreversibleError
from django.test import RequestFactory, TestCase, TransactionTestCase
from django.utils.translation import override

from dnd.catalog_ordering import order_catalog
from dnd.editorial_import import preview_digest, publish_rows, validated_rows
from dnd.editorial import source_digest
from dnd.models import DndEdition, Item, ItemSlot, Rulebook
from dnd.templatetags.custom_filters import _catalog_thousands_separator, catalog_weight_pounds


class ItemPriceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        edition = DndEdition.objects.create(name='Core 3.5', system='DnD 3.5', slug='price-35', core=True)
        cls.book = Rulebook.objects.create(dnd_edition=edition, name='Price source', abbr='PS', slug='price-source')
        cls.owner = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], 'test-only-password')

    def test_trusted_import_round_trips_copper_silver_free_and_large_prices(self):
        prices = ['0.01', '0.10', '0', '1000', '4294967295']
        content = json.dumps([
            dict(resource='Item', source_reference='Price source, p. 1', rulebook=self.book.pk,
                 name='Goods ' + price, type='MUN', price_gp=price, description='Verified goods rules.')
            for price in prices])
        rows = validated_rows(content, 'Item', None, json_file=True)
        self.assertEqual(publish_rows(content, 'Item', None, self.owner, json_file=True,
                                     expected_digest=preview_digest(rows)), len(prices))
        actual = dict(Item.objects.values_list('name', 'price_gp'))
        self.assertEqual(actual, {'Goods ' + price: Decimal(price) for price in prices})
        for invalid in ('-0.01', '0.001', '10000000000'):
            with self.subTest(invalid=invalid), self.assertRaises(forms.ValidationError):
                validated_rows(json.dumps([dict(resource='Item', source_reference='p. 1',
                    rulebook=self.book.pk, name='Invalid price', type='MUN',
                    price_gp=invalid, description='Rules.')]), 'Item', None, json_file=True)

    def test_database_rejects_negative_price(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Item.objects.create(rulebook=self.book, name='Invalid', slug='invalid-price',
                                type='MUN', price_gp=Decimal('-0.01'), description='Rules.')

    def test_editorial_digest_preserves_whole_gold_and_exact_fractional_values(self):
        item = Item.objects.create(rulebook=self.book, name='Legacy price', slug='legacy-price-digest',
                                   type='MUN', price_gp=1000, description='Unchanged rules.')
        legacy = source_digest(item)  # The in-memory price is still the original integer.
        item.refresh_from_db()
        self.assertEqual(source_digest(item), legacy)
        item.price_gp = Decimal('.10')
        fraction = source_digest(item)
        item.price_gp = Decimal('.1')
        self.assertEqual(source_digest(item), fraction)
        item.price_gp = Decimal('.11')
        self.assertNotEqual(source_digest(item), fraction)

    def test_numeric_cost_ordering_and_fractional_range_filter(self):
        # Reverse insertion order catches integer truncation in the CASE expression.
        for name, price in [('Silver', '.1'), ('Copper', '.01'), ('Free', '0')]:
            Item.objects.create(rulebook=self.book, name=name, slug='price-' + name.lower(),
                                type='MUN', price_gp=price, description='Rules.')
        request = RequestFactory().get('/', {'order': 'cost'})
        ordered, _ = order_catalog(Item.objects.all(), request)
        self.assertEqual(list(ordered.values_list('name', flat=True)), ['Free', 'Copper', 'Silver'])
        from dnd.filters import ItemFilter
        filtered = ItemFilter({'price_gp_0': '.01', 'price_gp_1': '.05'}, queryset=Item.objects.all())
        self.assertEqual(list(filtered.qs.values_list('name', flat=True)), ['Copper'])

    def test_prices_render_exactly_in_both_languages_and_free_is_visible_in_lists(self):
        item = Item.objects.create(rulebook=self.book, name='Copper goods', slug='copper-goods',
                                   type='MUN', price_gp='.01', weight=10, description='Rules.')
        for lang, price, weight in [('en', '0.01 gp', '10 lb.'), ('pt-br', '0,01 po', '4,5 kg')]:
            with self.subTest(lang=lang):
                page = self.client.get(('' if lang == 'en' else '/pt-br') + item.get_absolute_url())
                self.assertContains(page, price)
                self.assertContains(page, weight)
        Item.objects.filter(pk=item.pk).update(price_gp=0)
        self.assertContains(self.client.get('/items/'), '0 gp')

    def test_decimal_separators_and_whole_weights(self):
        for lang, expected in [('en', '1,200.1'), ('pt-br', '1.200,1')]:
            with override(lang):
                self.assertEqual(_catalog_thousands_separator(Decimal('1200.10')), expected)
                self.assertEqual(_catalog_thousands_separator(Decimal('0.00')), '0')
        with override('en'):
            self.assertEqual(catalog_weight_pounds(100), '100 lb.')
            self.assertEqual(catalog_weight_pounds(0), '0 lb.')
            self.assertEqual(catalog_weight_pounds(1.25), '1.25 lb.')

    def test_catalog_to_upgrade_tool_preserves_decimal_prices_and_accepts_common_effects(self):
        ring = ItemSlot.objects.create(name='Ring', slug='ring')
        item = Item.objects.create(rulebook=self.book, name='Priced ring', slug='priced-ring',
                                   type='MAG', body_slot=ring, price_gp='1200.10', description='Ring rules.')
        for prefix in ('', '/pt-br'):
            common = self.client.get(prefix + '/tools/item-upgrades/',
                                     {'item': item.pk, 'method': 'common', 'effect': 'deflection',
                                      'old': 1, 'new': 2})
            self.assertEqual(common.context['result']['final_price'], Fraction('7200.10'))
            improve = self.client.get(prefix + '/tools/item-upgrades/',
                                      {'item': item.pk, 'item_base': item.pk, 'method': 'improve',
                                       'old_price': '1200.10', 'new_price': '1500.25', 'confirmed': 'yes'})
            self.assertEqual(improve.context['result']['increase'], Fraction('300.15'))
            self.assertContains(improve, 'value="1200.10"')


class ItemPriceMigrationTests(TransactionTestCase):
    old = [('dnd', '0031_item_original_art')]
    new = [('dnd', '0032_item_fractional_gold_prices')]

    def test_migration_preserves_existing_prices_and_blocks_lossy_reverse(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        executor.migrate(self.old)
        try:
            apps = executor.loader.project_state(self.old).apps
            edition = apps.get_model('dnd', 'DndEdition').objects.create(
                name='Migration edition', system='DnD 3.5', slug='migration-price', core=True)
            book = apps.get_model('dnd', 'Rulebook').objects.create(
                name='Migration source', slug='migration-price', abbr='MP', dnd_edition=edition)
            old_item = apps.get_model('dnd', 'Item')
            for index, price in enumerate([None, 0, 10, 4294967295]):
                old_item.objects.create(name='Price %s' % index, slug='migrate-price-%s' % index,
                                        rulebook=book, type='MUN', price_gp=price, description='Full rules preserved.',
                                        description_html='<p>Full rules preserved.</p>', required_extra='No loss.')
            before = list(old_item.objects.order_by('pk').values())
            executor = MigrationExecutor(connection)
            executor.migrate(self.new)
            new_item = executor.loader.project_state(self.new).apps.get_model('dnd', 'Item')
            after = list(new_item.objects.order_by('pk').values())
            self.assertEqual(before, after)  # int and Decimal compare numerically; all other fields exact.
            new_item.objects.filter(pk=after[0]['id']).update(price_gp=Decimal('.01'))
            with self.assertRaises(IrreversibleError):
                MigrationExecutor(connection).migrate(self.old)
            self.assertEqual(new_item.objects.get(pk=after[0]['id']).price_gp, Decimal('.01'))
        finally:
            MigrationExecutor(connection).migrate(latest)
