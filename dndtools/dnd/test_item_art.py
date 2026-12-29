import hashlib
import json
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from dnd.editorial import source_digest
from dnd.models import DndEdition, Item, PublishedTranslation, Rulebook
from dndproject import settings as project_settings


class ItemOriginalArtTests(TestCase):
    def setUp(self):
        edition = DndEdition.objects.create(name='3.5 Core', system='DnD 3.5', slug='core-35', core=True)
        self.book = Rulebook.objects.create(dnd_edition=edition, name='Player Handbook', abbr='PHB', slug='phb')
        self.item = Item.objects.create(rulebook=self.book, type=Item.ItemType.MUNDANE,
                                        name='Longsword', slug='longsword', description='A sword.')

    def test_create_items_with_both_images_preserves_each_upload(self):
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            names = set()
            for index, color in enumerate(('red', 'blue')):
                stream = BytesIO()
                Image.new('RGB', (20, 12), color).save(stream, format='PNG')
                payload = stream.getvalue()
                item = Item.objects.create(rulebook=self.book, type=Item.ItemType.MUNDANE,
                    name='New item', slug='new-item-%s' % index,
                    image=ContentFile(payload, name='same-name.png'),
                    image_original=ContentFile(payload, name='same-name.png'))
                item.refresh_from_db()
                before = (item.image.name, item.image_original.name)
                for field in (item.image, item.image_original):
                    self.assertNotIn(field.name, names)
                    names.add(field.name)
                    self.assertEqual(Path(field.path).read_bytes(), payload)
                item.name = 'Renamed item'
                item.save()
                item.refresh_from_db()
                self.assertEqual((item.image.name, item.image_original.name), before)

    def test_existing_item_upload_keeps_id_based_path(self):
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            stream = BytesIO()
            Image.new('RGB', (20, 12), 'white').save(stream, format='PNG')
            for name, directory in (('image', 'item_art'), ('image_original', 'item_original')):
                field = getattr(self.item, name)
                field.save('upload.PNG', ContentFile(stream.getvalue()))
                self.assertEqual(field.name, '%s/%s.png' % (directory, self.item.pk))

    def _manifest(self, directory, item=None):
        directory = Path(directory)
        image_path = directory / 'images' / 'longsword.png'
        image_path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (24, 18), '#aabbcc').save(image_path)
        payload = image_path.read_bytes()
        entry = {
            'item_id': (item or self.item).pk, 'expected_name': 'Longsword',
            'expected_rulebook_id': self.book.pk, 'image_file': 'images/longsword.png',
            'sha256': hashlib.sha256(payload).hexdigest(), 'source_book': 'Player Handbook',
            'source_page': 116, 'source_pdf_page': 116, 'source_credit': 'Wizards of the Coast',
            'source_pdf_sha256': 'a' * 64, 'notes': 'Original page crop; paper background preserved.',
        }
        manifest = directory / 'import-manifest.json'
        manifest.write_text(json.dumps({'schema': 'dndtools.item-art.v1', 'entries': [entry]}), encoding='utf-8')
        return manifest

    def test_item_detail_displays_original_scan_and_visible_provenance(self):
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media), \
                patch.object(project_settings, 'MEDIA_ROOT', media):
            image = Path(media) / 'item_original' / '42.png'
            image.parent.mkdir(parents=True)
            Image.new('RGB', (20, 12), 'white').save(image)
            self.item.image_original.name = 'item_original/42.png'
            self.item.original_image_source = 'Player Handbook'
            self.item.original_image_source_page = '116'
            self.item.original_image_credit = 'Wizards of the Coast'
            self.item.save(update_fields=('image_original', 'original_image_source',
                                          'original_image_source_page', 'original_image_credit'))
            response = self.client.get(self.item.get_absolute_url())
        self.assertContains(response, 'Original book image of Longsword')
        self.assertContains(response, '/media/item_original/42.png')
        self.assertContains(response, 'Player Handbook, page 116')
        self.assertContains(response, 'Art credit: Wizards of the Coast')

    def test_import_dry_run_and_commit_are_manifest_bound_and_preserve_rules(self):
        with TemporaryDirectory() as work, TemporaryDirectory() as media:
            manifest = self._manifest(work)
            receipt = Path(work) / 'receipt.json'
            original_description = self.item.description
            with override_settings(MEDIA_ROOT=media):
                call_command('import_item_original_art', str(manifest), verbosity=0)
                self.item.refresh_from_db()
                self.assertFalse(self.item.image_original)
                call_command('import_item_original_art', str(manifest), '--commit', '--receipt', str(receipt), verbosity=0)
                self.item.refresh_from_db()
            self.assertTrue(self.item.image_original)
            self.assertEqual(self.item.description, original_description)
            data = json.loads(receipt.read_text(encoding='utf-8'))
            self.assertEqual(data['items'][0]['image_sha256'], json.loads(manifest.read_text())['entries'][0]['sha256'])

    def test_art_import_preserves_approved_translation_and_rule_edits_still_invalidate_it(self):
        reviewer = User.objects.create(username='art-translation-reviewer')
        before = source_digest(self.item, translation=True)
        PublishedTranslation.objects.create(resource='Item', target_pk=self.item.pk, locale='pt-br',
            payload={'name': 'Espada longa', 'description': 'Uma espada de lâmina longa.'},
            source_digest=before, author=reviewer, reviewer=reviewer)
        with TemporaryDirectory() as work, TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            manifest = self._manifest(work)
            call_command('import_item_original_art', str(manifest), '--commit',
                         '--receipt', str(Path(work) / 'receipt.json'), stdout=StringIO())
            self.item.refresh_from_db()
            self.assertEqual(source_digest(self.item, translation=True), before)
            self.assertContains(self.client.get('/pt-br' + self.item.get_absolute_url()),
                                'Uma espada de lâmina longa.')
            self.item.description = 'A changed rule.'
            self.item.save()
            self.assertNotEqual(source_digest(self.item, translation=True), before)

    def test_import_refuses_existing_art_and_hash_mismatch(self):
        with TemporaryDirectory() as work:
            manifest = self._manifest(work)
            payload = json.loads(manifest.read_text(encoding='utf-8'))
            payload['entries'][0]['sha256'] = '0' * 64
            manifest.write_text(json.dumps(payload), encoding='utf-8')
            with self.assertRaises(CommandError):
                call_command('import_item_original_art', str(manifest), verbosity=0)

    def test_import_refuses_to_replace_an_existing_original_even_when_blank_file_missing(self):
        with TemporaryDirectory() as work:
            manifest = self._manifest(work)
            self.item.image_original.name = 'item_original/missing.png'
            self.item.save(update_fields=('image_original',))
            with self.assertRaisesMessage(CommandError, 'already has an original image'):
                call_command('import_item_original_art', str(manifest), verbosity=0)
