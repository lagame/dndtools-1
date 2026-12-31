import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from dnd.editorial import editable_form, source_digest, translation_form
from dnd.management.commands.import_item_complementary_art import state_digest
from dnd.models import DndEdition, Item, PublishedTranslation, Rulebook
from dndproject import settings as project_settings


class ItemComplementaryArtTests(TestCase):
    def setUp(self):
        edition = DndEdition.objects.create(name='Core 3.5', slug='core-35', system='DnD 3.5', core=True)
        self.book = Rulebook.objects.create(dnd_edition=edition, name='Player Handbook', abbr='PHB', slug='phb')
        self.item = Item.objects.create(rulebook=self.book, type='MUN', name='Wooden shield',
                                        slug='wooden-shield', description='A shield.', price_gp='3.25')

    def _manifest(self, work, items=None):
        path = Path(work) / 'illustration.png'
        Image.new('RGB', (24, 18), 'white').save(path)
        entries = []
        for item in items or [self.item]:
            entries.append(dict(item_id=item.pk, expected_name=item.name,
                expected_rulebook_id=self.book.pk,
                expected_item_sha256=state_digest(Item.objects.filter(pk=item.pk).values().get()),
                image_file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                width=24, height=18, credit='D&D Tools · OpenAI', prompt_sha256='a' * 64))
        manifest = Path(work) / 'manifest.json'
        manifest.write_text(json.dumps(dict(schema='dndtools.item-complementary-art.v1',
            review=dict(decision='approved'), entries=entries)), encoding='utf-8')
        return manifest

    def test_import_preserves_source_scan_rules_translation_and_fingerprints(self):
        self.item.image_original.name = 'item_original/retained.png'
        self.item.original_image_source = 'Player Handbook'
        self.item.save(update_fields=('image_original', 'original_image_source'))
        before = Item.objects.filter(pk=self.item.pk).values().get()
        digests = (source_digest(self.item), source_digest(self.item, translation=True))
        reviewer = User.objects.create_user('art-reviewer')
        translation = PublishedTranslation.objects.create(resource='Item', target_pk=self.item.pk,
            locale='pt-br', source_digest=digests[1], author=reviewer, reviewer=reviewer,
            payload=dict(name='Escudo de madeira', description='Um escudo.'))
        with TemporaryDirectory() as work, TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            manifest = self._manifest(work)
            call_command('import_item_complementary_art', str(manifest), verbosity=0)
            self.item.refresh_from_db()
            self.assertFalse(self.item.image)
            receipt = Path(work) / 'receipt.json'
            call_command('import_item_complementary_art', str(manifest), '--commit', '--receipt', str(receipt), verbosity=0)
            self.item.refresh_from_db()
            after = Item.objects.filter(pk=self.item.pk).values().get()
            for key, value in before.items():
                if key not in ('image', 'image_provenance', 'image_credit'):
                    self.assertEqual(after[key], value, key)
            self.assertEqual((source_digest(self.item), source_digest(self.item, translation=True)), digests)
            translation.refresh_from_db()
            self.assertEqual(translation.source_digest, digests[1])
            self.assertEqual(json.loads(receipt.read_text())['items'][0]['provenance'], 'generated')
            with self.assertRaisesMessage(CommandError, 'state changed'):
                call_command('import_item_complementary_art', str(manifest), verbosity=0)
        self.assertNotIn('image_credit', editable_form('Item').base_fields)
        self.assertNotIn('image_provenance', translation_form(self.item).base_fields)

    def test_failed_second_copy_rolls_back_first_without_deleting_existing_files(self):
        second = Item.objects.create(rulebook=self.book, type='MUN', name='Second shield', slug='second-shield')
        with TemporaryDirectory() as work, TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            manifest = self._manifest(work, [self.item, second])
            existing = Path(media) / 'item_art' / ('%s.png' % second.pk)
            existing.parent.mkdir()
            existing.write_bytes(b'preserve existing media')
            receipt = Path(work) / 'receipt.json'
            with self.assertRaisesMessage(CommandError, 'Destination already exists'):
                call_command('import_item_complementary_art', str(manifest), '--commit', '--receipt', str(receipt), verbosity=0)
            self.item.refresh_from_db()
            self.assertFalse(self.item.image)
            self.assertFalse((existing.parent / ('%s.png' % self.item.pk)).exists())
            self.assertEqual(existing.read_bytes(), b'preserve existing media')
            self.assertFalse(receipt.exists())

    def test_hash_or_dimension_mismatch_is_rejected_before_writes(self):
        with TemporaryDirectory() as work:
            manifest = self._manifest(work)
            packet = json.loads(manifest.read_text())
            packet['entries'][0]['width'] = 100
            manifest.write_text(json.dumps(packet))
            with self.assertRaisesMessage(CommandError, 'dimensions'):
                call_command('import_item_complementary_art', str(manifest), verbosity=0)
            packet['entries'][0]['width'] = 24
            packet['entries'][0]['sha256'] = '0' * 64
            manifest.write_text(json.dumps(packet))
            with self.assertRaisesMessage(CommandError, 'hash mismatch'):
                call_command('import_item_complementary_art', str(manifest), verbosity=0)

    def test_detail_labels_generated_art_and_keeps_original_credit_separate(self):
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media), \
                patch.object(project_settings, 'MEDIA_ROOT', media):
            for directory in ('item_art', 'item_original'):
                folder = Path(media) / directory
                folder.mkdir()
                Image.new('RGB', (24, 18), 'white').save(folder / '1.png')
            self.item.image.name = 'item_art/1.png'
            self.item.image_original.name = 'item_original/1.png'
            self.item.image_provenance = 'generated'
            self.item.image_credit = 'D&D Tools · OpenAI'
            self.item.original_image_source = 'Player Handbook'
            self.item.original_image_credit = 'Original artist'
            self.item.save(update_fields=('image', 'image_original', 'image_provenance',
                                         'image_credit', 'original_image_source', 'original_image_credit'))
            response = self.client.get(self.item.get_absolute_url())
            portuguese = self.client.get('/pt-br' + self.item.get_absolute_url())
        self.assertContains(response, 'AI-generated complementary illustration')
        self.assertContains(response, 'item-complementary-image')
        self.assertContains(response, 'Original book image')
        self.assertContains(response, 'Original artist')
        self.assertContains(portuguese, 'Ilustração complementar gerada por IA')
