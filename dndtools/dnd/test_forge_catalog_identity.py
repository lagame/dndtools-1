from copy import deepcopy
from unittest.mock import patch

from django.test import TestCase

from dnd.models import DndEdition, Item, Rulebook
from dnd.tools.forge_views import _catalog


class ForgeCatalogIdentityTests(TestCase):
    def setUp(self):
        edition = DndEdition.objects.create(name='Core 3.5', system='DnD 3.5', slug='identity-35', core=True)
        self.book = Rulebook.objects.create(name='Verified source', abbr='VS', slug='identity-book', dnd_edition=edition)
        self.other = Rulebook.objects.create(name='Other source', abbr='OS', slug='identity-other', dnd_edition=edition)
        self.data = {'leather': dict(id='leather', name='Leather', name_pt='Corselete de couro',
                                    catalog_ids=[], sources=[{'book_id': self.book.pk}], kind='armor')}

    def test_new_record_connects_without_changing_pure_equipment_data(self):
        item = Item.objects.create(rulebook=self.book, name='Leather', slug='new-leather', type='MUN', description='Rules.')
        before = deepcopy(self.data)
        with patch('dnd.tools.forge_equipment.EQUIPMENT', self.data):
            for locale in ('en', 'pt-br'):
                rows, _, _ = _catalog(locale)
                self.assertEqual(rows[0]['catalog_ids'], [item.pk])
                self.assertEqual(rows[0]['catalog_url'], item.get_absolute_url())
        self.assertEqual(self.data, before)

    def test_names_from_other_books_magic_items_and_duplicates_do_not_resolve(self):
        Item.objects.create(rulebook=self.other, name='Leather', slug='other-leather', type='MUN', description='Rules.')
        Item.objects.create(rulebook=self.book, name='Leather', slug='magic-leather', type='MAG', description='Rules.')
        with patch('dnd.tools.forge_equipment.EQUIPMENT', self.data):
            self.assertEqual(_catalog('en')[0][0]['catalog_ids'], [])
        for suffix in ('a', 'b'):
            Item.objects.create(rulebook=self.book, name='Leather', slug='duplicate-leather-' + suffix,
                                type='MUN', description='Rules.')
        with patch('dnd.tools.forge_equipment.EQUIPMENT', self.data):
            self.assertEqual(_catalog('en')[0][0]['catalog_ids'], [])
