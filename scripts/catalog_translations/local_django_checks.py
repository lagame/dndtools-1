"""Disposable local database only; never run this fixture on the VPS."""
import os
import sys
if os.environ.get('DND_TRANSLATION_LOCAL_TEST') != '1':
    raise SystemExit('Requires the explicitly marked local test container.')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dndproject.settings')
sys.path.insert(0, '/app/dndtools')
import django
django.setup()
from pathlib import Path
from types import SimpleNamespace
import unittest
import uuid

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.test.runner import DiscoverRunner
from dnd.editorial import source_digest
from dnd.models import DndEdition, Rulebook, PublishedTranslation, EditorialProposal

namespace = {}
base = Path(__file__).parent
exec((base / 'validation.py').read_text(encoding='utf-8'), namespace)
exec((base / 'remote_runtime.py').read_text(encoding='utf-8'), namespace)


class WorkflowTests(TestCase):
    def setUp(self):
        self.actor = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], uuid.uuid4().hex)
        self.edition = DndEdition.objects.create(name='Worker 3.5', slug='worker-35', core=False, system='DnD 3.5')
        self.book = Rulebook.objects.create(name='Original book', slug='original-book', abbr='QA',
            description='Range 30 feet; damage 2d6+3.', dnd_edition=self.edition)
        self.payload = {'name': 'Livro original', 'description': 'Alcance 9 m; dano 2d6+3.'}

    def entry(self, obj=None, payload=None):
        obj = obj or self.book
        old = PublishedTranslation.objects.filter(resource='Rulebook', target_pk=obj.pk, locale='pt-br').first()
        result = namespace['record'](obj, old)
        result.update(payload=payload or self.payload, review_note='Revisão local de números, medidas e fidelidade.')
        return result

    def publish(self, entries):
        return namespace['publish']({'batch_id': 'local-test', 'entries': entries})

    def test_publish_and_retry_are_idempotent_and_do_not_change_source(self):
        entry = self.entry()
        original = source_digest(self.book, translation=True)
        first = self.publish([entry])
        second = self.publish([entry])
        self.assertFalse(first['records'][0]['unchanged'])
        self.assertTrue(second['records'][0]['unchanged'])
        self.assertEqual(EditorialProposal.objects.count(), 1)
        self.book.refresh_from_db()
        self.assertEqual(original, source_digest(self.book, translation=True))

    def test_concurrent_source_change_is_rejected(self):
        entry = self.entry()
        self.book.description = 'Another source'
        self.book.save()
        with self.assertRaises(ValueError):
            self.publish([entry])
        self.assertEqual(PublishedTranslation.objects.count(), 0)

    def test_concurrent_translation_is_not_overwritten(self):
        entry = self.entry()
        PublishedTranslation.objects.create(resource='Rulebook', target_pk=self.book.pk, locale='pt-br',
            payload={'name': 'Tradução manual', 'description': 'Outra redação.'},
            source_digest=entry['source_digest'], author=self.actor, reviewer=self.actor)
        with self.assertRaises(ValueError):
            self.publish([entry])
        self.assertEqual(PublishedTranslation.objects.get().payload['name'], 'Tradução manual')

    def test_whole_batch_rolls_back_on_late_conflict(self):
        other = Rulebook.objects.create(name='Another book', slug='another-book', abbr='QA2',
            description=self.book.description, dnd_edition=self.edition)
        entries = [self.entry(), self.entry(other)]
        other.description = 'Changed source'
        other.save()
        with self.assertRaises(ValueError):
            self.publish(entries)
        self.assertEqual(PublishedTranslation.objects.count(), 0)
        self.assertEqual(EditorialProposal.objects.count(), 0)

    def test_print_page_override_is_preserved_and_restore_is_guarded(self):
        prior = PublishedTranslation.objects.create(resource='Rulebook', target_pk=self.book.pk, locale='pt-br',
            payload={'name': 'Livro antigo', 'description': 'Texto anterior.', 'page': 266},
            source_digest=source_digest(self.book, translation=True), author=self.actor, reviewer=self.actor)
        old_payload = dict(prior.payload)
        entry = self.entry()
        before = namespace['preview']([entry])
        receipt = self.publish([entry])
        self.assertEqual(PublishedTranslation.objects.get().payload['page'], 266)
        namespace['restore']({'before': before, 'receipt': receipt})
        self.assertEqual(PublishedTranslation.objects.get().payload, old_payload)

    def test_restore_refuses_later_manual_edit(self):
        entry = self.entry()
        before = namespace['preview']([entry])
        receipt = self.publish([entry])
        row = PublishedTranslation.objects.get()
        row.payload['name'] = 'Edição posterior'
        row.save()
        with self.assertRaises(ValueError):
            namespace['restore']({'before': before, 'receipt': receipt})
        self.assertEqual(PublishedTranslation.objects.get().payload['name'], 'Edição posterior')

    def test_changed_mechanics_cannot_be_published(self):
        entry = self.entry(payload={'name': 'Livro', 'description': 'Alcance 9 m; dano 3d6+3.'})
        with self.assertRaises(ValueError):
            self.publish([entry])
        self.assertEqual(PublishedTranslation.objects.count(), 0)


settings.DATABASES['default'].setdefault('TEST', {})['NAME'] = 'test_dnd_catalog_worker_20261214'
result = DiscoverRunner(verbosity=1, interactive=False, keepdb=True).run_tests(['__main__.WorkflowTests'])
raise SystemExit(bool(result))
