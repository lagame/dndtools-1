from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urlencode

from django.test import TestCase
from django.utils.translation import override

from django_filters2.filters import NumberFilter
from dnd.filters import ItemFilter
from dnd.models import DndEdition, Item, ItemProperty, Rulebook


class PaginationForms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.inputs = []
        self.pagination = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'form':
            self.inputs, self.pagination = [], False
        elif tag == 'input' and attrs.get('name'):
            self.inputs.append((attrs['name'], attrs.get('value', '')))
        elif tag == 'select' and attrs.get('name') == 'page_size':
            self.pagination = True

    def handle_endtag(self, tag):
        if tag == 'form' and self.pagination:
            self.forms.append(self.inputs)
            self.pagination = False


class EquipmentFilterInteractionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        core = DndEdition.objects.create(name='Core', system='DnD 3.5', slug='filter-core', core=True)
        supplement = DndEdition.objects.create(name='Supplement', system='DnD 3.5', slug='filter-supplement', core=False)
        cls.book = Rulebook.objects.create(name='Core book', slug='filter-core-book', abbr='FC', dnd_edition=core)
        other = Rulebook.objects.create(name='Other book', slug='filter-other-book', abbr='FO', dnd_edition=supplement)
        melee = ItemProperty.objects.create(name='Melee weapon', slug='filter-melee')
        ranged = ItemProperty.objects.create(name='Ranged weapon', slug='filter-ranged')
        ItemProperty.objects.create(name='Weapon', slug='filter-weapon')
        cls.editions = [core.slug, supplement.slug]
        cls.properties = [melee.slug, ranged.slug]
        cls.equipment_ids = set()
        for index, (book, prop, price) in enumerate([
            (cls.book, melee, '.01'), (cls.book, ranged, '.10'),
            (other, melee, '.01'), (other, ranged, '2'),
        ]):
            item = Item.objects.create(name='Piece ' + str(index), slug='filter-piece-' + str(index),
                type='MUN', rulebook=book, property=prop, price_gp=price, description='Equipment rules.')
            cls.equipment_ids.add(item.pk)
        cls.zero_bonus = Item.objects.create(name='Zero bonus', slug='filter-zero-bonus',
            type='ENH', rulebook=cls.book, price_bonus=0, description='No price bonus.')
        Item.objects.create(name='Positive bonus', slug='filter-positive-bonus',
            type='ENH', rulebook=cls.book, price_bonus=1, description='Positive price bonus.')
        Item.objects.create(name='No price', slug='filter-no-price',
            type='MUN', rulebook=cls.book, description='No price is specified.')

    def test_localized_prices_keep_book_filter_and_exact_copper_values(self):
        expected = set(Item.objects.filter(rulebook=self.book, price_gp__isnull=False).values_list('pk', flat=True))
        for prefix, lower, upper in [('/pt-br', '0,01', '0,10'), ('/pt-br', '.01', '.10'), ('', '.01', '.10')]:
            with self.subTest(prefix=prefix, lower=lower):
                page = self.client.get(prefix + '/items/', {'rulebook__slug':self.book.slug,
                    'price_gp_0':lower, 'price_gp_1':upper, '_filter':1})
                self.assertFalse(page.context['filter'].form.errors)
                self.assertEqual({item.pk for item in page.context['item_list']}, expected)
                self.assertEqual(page.context['paginator'].count(), 2)

    def test_empty_and_one_sided_ranges_remain_valid(self):
        for bounds, expected in [({}, 5), ({'price_gp_0':'0,10'}, 1), ({'price_gp_1':'0,01'}, 1)]:
            with self.subTest(bounds=bounds), override('pt-br'):
                f = ItemFilter(dict(bounds, rulebook__slug=self.book.slug), queryset=Item.objects.all())
                self.assertTrue(f.form.is_valid(), f.form.errors)
                self.assertEqual(f.qs.count(), expected)

    def test_grouped_price_bounds_follow_locale_and_reject_malformed_groups(self):
        item = Item.objects.create(name='Expensive piece', slug='filter-expensive-piece',
            type='MUN', rulebook=self.book, price_gp='1200.50', description='Equipment rules.')
        for prefix, lower, upper in [('/pt-br','1.000,00','1.500,00'),
                                    ('','1,000.00','1,500.00'), ('/pt-br','1000.00','1500.00')]:
            with self.subTest(prefix=prefix, lower=lower):
                page = self.client.get(prefix + '/items/', {'rulebook__slug':self.book.slug,
                    'price_gp_0':lower,'price_gp_1':upper})
                self.assertFalse(page.context['filter'].form.errors)
                self.assertEqual([row.pk for row in page.context['item_list']], [item.pk])
        for prefix, lower in [('/pt-br','1.00,00'), ('','1,00.00')]:
            page = self.client.get(prefix + '/items/', {'price_gp_0':lower})
            self.assertIn('price_gp', page.context['filter'].form.errors)
            self.assertContains(page, 'class="query-error"')

    def test_inverted_range_has_visible_validation_instead_of_silent_empty_results(self):
        for prefix in ['', '/pt-br']:
            page = self.client.get(prefix + '/items/', {'price_gp_0':'10','price_gp_1':'1','_filter':1})
            error = page.context['filter'].form.errors.as_data()['price_gp'][0]
            self.assertEqual(error.code, 'invalid_range')
            self.assertContains(page, 'class="query-error"')

    def test_zero_bonus_is_an_exact_filter_and_empty_value_keeps_all_records(self):
        for prefix in ['', '/pt-br']:
            page = self.client.get(prefix + '/items/', {'price_bonus':'0'})
            self.assertEqual({item.pk for item in page.context['item_list']}, {self.zero_bonus.pk})
            page = self.client.get(prefix + '/items/', {'price_bonus':''})
            self.assertEqual(page.context['paginator'].count(), Item.objects.count())

    def test_grouped_numeric_zero_selects_zero_records(self):
        query = NumberFilter(name='price_bonus').filter_grouped(Item.objects.all(), Decimal('0'))
        self.assertEqual(list(Item.objects.filter(**query).values_list('pk', flat=True)), [self.zero_bonus.pk])

    def test_page_size_submission_preserves_multiple_editions_properties_and_sort(self):
        params = [('rulebook__dnd_edition__slug', value) for value in self.editions]
        params += [('property__slug', value) for value in self.properties]
        params += [('order', 'cost'), ('page', '2')]
        for prefix in ['', '/pt-br']:
            with self.subTest(prefix=prefix):
                first = self.client.get(prefix + '/items/?' + urlencode(params))
                forms = PaginationForms()
                forms.feed(first.content.decode())
                self.assertTrue(forms.forms)
                pairs = forms.forms[0]
                self.assertNotIn('page', [key for key, _ in pairs])
                after = self.client.get(prefix + '/items/?' + urlencode(pairs + [('page_size','100')]))
                self.assertEqual(after.context['paginator'].page_size, 100)
                self.assertEqual({item.pk for item in after.context['item_list']}, self.equipment_ids)
                form = after.context['filter'].form
                self.assertEqual(set(form.cleaned_data['rulebook__dnd_edition__slug']), set(self.editions))
                self.assertEqual(set(form.cleaned_data['property__slug']), set(self.properties))
                self.assertEqual(after.context['paginator'].sort_key, 'cost')
