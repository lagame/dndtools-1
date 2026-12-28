import json
from io import StringIO
from types import SimpleNamespace

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase

from dnd.editorial import source_digest, translation_form
from dnd.models import DndEdition, Item, PublishedTranslation, Rulebook
from dnd.utilities import normalize_legacy_negative_penalties, update_html_cache_attributes


class ItemRequirementTests(SimpleTestCase):
    def test_negative_penalties_preserve_ranges_urls_and_prose(self):
        unchanged = '01--80 on d%; 81--100. "Link":/items/book--4/item--94/ Words--words.'
        self.assertEqual(normalize_legacy_negative_penalties(unchanged), unchanged)
        for original in ('--1 penalty', '--2 competence penalty', '--1 size', '--1 tamanho'):
            obj = SimpleNamespace(description='AC 20 (' + original + '). ' + unchanged)
            source = obj.description
            update_html_cache_attributes(obj, 'description', normalize_source=False)
            self.assertEqual(obj.description, source)
            self.assertIn(original[1:], obj.description_html)
            self.assertIn('href="/items/book--4/item--94/"', obj.description_html)

    def test_full_requirement_fits_without_editorial_abbreviation(self):
        item = Item(name='Amulet', description='Description')
        text = 'O nível de conjurador do criador deve ser pelo menos três vezes o bônus do amuleto.'
        form = translation_form(item)({'name': 'Amuleto', 'description': 'Descrição', 'required_extra': text})
        self.assertTrue(form.is_valid(), form.errors)
        field = item._meta.get_field('required_extra')
        self.assertEqual(field.clean(text, item), text)
        self.assertEqual(field.max_length, 255)


class ItemCacheRepairTests(TestCase):
    def setUp(self):
        edition = DndEdition.objects.create(name='Core 3.5', system='DnD 3.5', slug='core-35', core=True)
        book = Rulebook.objects.create(name='DMG', abbr='DMG', slug='dmg', dnd_edition=edition)
        self.source = ('This ring operates like a "_ring of feather falling._":'
                       '/items/dungeon-masters-guide-v35--4/ring-feather-falling--76/ '
                       'She takes a --4 penalty to Dexterity.')
        self.item = Item.objects.create(name='Ring', slug='ring', type=Item.ItemType.MAGIC,
                                       rulebook=book, description=self.source)
        Item.objects.filter(pk=self.item.pk).update(description_html='<p>old broken cache</p>')
        reviewer = User.objects.create(username='cache-test')
        self.translation = PublishedTranslation.objects.create(
            resource='Item', target_pk=self.item.pk, locale='pt-br',
            source_digest=source_digest(self.item, translation=True),
            payload={'name': 'Anel', 'description': 'Descrição preservada.'},
            author=reviewer, reviewer=reviewer,
        )

    def run_command(self, *extra):
        output = StringIO()
        call_command('rerender_item_caches', '--ids', str(self.item.pk), *extra, stdout=output)
        return json.loads(output.getvalue())

    def test_dry_run_commit_and_repeat_preserve_source_and_translation(self):
        before = PublishedTranslation.objects.values().get(pk=self.translation.pk)
        self.assertEqual(self.run_command()['changed'], 1)
        self.item.refresh_from_db()
        self.assertEqual(self.item.description_html, '<p>old broken cache</p>')
        self.assertEqual(self.run_command('--commit')['changed'], 1)
        self.item.refresh_from_db()
        self.assertEqual(self.item.description, self.source)
        self.assertIn('<a href="/items/dungeon-masters-guide-v35--4/ring-feather-falling--76/">', self.item.description_html)
        self.assertIn('-4 penalty', self.item.description_html)
        self.assertEqual(PublishedTranslation.objects.values().get(pk=self.translation.pk), before)
        self.assertEqual(self.run_command('--commit')['changed'], 0)

    def test_missing_id_prevents_any_update(self):
        with self.assertRaises(CommandError):
            call_command('rerender_item_caches', '--ids', str(self.item.pk), str(self.item.pk + 1000000), '--commit')
        self.item.refresh_from_db()
        self.assertEqual(self.item.description_html, '<p>old broken cache</p>')

    def test_long_requirement_survives_database_roundtrip(self):
        text = 'O nível de conjurador do criador deve ser pelo menos três vezes o bônus do amuleto.'
        self.item.required_extra = text
        self.item.save()
        self.item.refresh_from_db()
        self.assertEqual(self.item.required_extra, text)
