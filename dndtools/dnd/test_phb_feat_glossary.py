"""Glossary renames must not approve rules text against a newer source."""
import json
from io import StringIO
from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from dnd.editorial import source_digest
from dnd.localization import localize_record
from dnd.management.commands.publish_phb_feat_glossary import PAYLOAD
from dnd.models import DndEdition, Feat, PublishedTranslation, Rulebook


class PHBFeatGlossaryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(*settings.ADMINS[0])
        glossary = json.loads(PAYLOAD.read_text(encoding='utf-8'))
        cls.entries = glossary['entries']
        edition = DndEdition.objects.create(
            name='Test edition', slug='glossary-test', system='DnD 3.5', core=True)
        book = Rulebook.objects.create(
            name='Test handbook', slug=glossary['rulebook_slug'], dnd_edition=edition)
        Feat.objects.bulk_create([
            Feat(rulebook=book, name=row['en'], slug='glossary-feat-%s' % i,
                 description='Original English description.', benefit='Original English benefit.')
            for i, row in enumerate(cls.entries)
        ])
        feats = {feat.name: feat for feat in Feat.objects.filter(rulebook=book)}
        PublishedTranslation.objects.bulk_create([
            PublishedTranslation(
                resource='Feat', target_pk=feats[row['en']].pk, locale='pt-br',
                payload={'name': row['pt'], 'description': 'Descrição revisada.',
                         'benefit': 'Benefício revisado.', 'page': 100},
                source_digest=source_digest(feats[row['en']], translation=True),
                author=cls.owner, reviewer=cls.owner)
            for row in cls.entries
        ])
        cls.feat_pk = feats[cls.entries[0]['en']].pk
        cls.approved_name = cls.entries[0]['pt']

    def target(self):
        return (Feat.objects.get(pk=self.feat_pk), PublishedTranslation.objects.get(
            resource='Feat', target_pk=self.feat_pk, locale='pt-br'))

    def run_command(self, apply=True):
        out = StringIO()
        call_command('publish_phb_feat_glossary', apply=apply, stdout=out)
        return out.getvalue()

    def make_stale(self, feat):
        feat.benefit = 'New English rule requiring a separate translation review.'
        feat.save(update_fields=['benefit'])

    def assert_falls_back(self):
        fresh = Feat.objects.get(pk=self.feat_pk)
        self.assertTrue(localize_record(SimpleNamespace(LANGUAGE_CODE='pt-br'), fresh))
        self.assertEqual(fresh.benefit, 'New English rule requiring a separate translation review.')

    def test_stale_renamed_body_keeps_old_digest_and_english_fallback(self):
        feat, row = self.target()
        row.payload['name'] = 'Nome anterior'
        row.save(update_fields=['payload'])
        old_digest = row.source_digest
        self.make_stale(feat)
        self.assert_falls_back()

        self.run_command()

        row.refresh_from_db()
        self.assertEqual(row.payload['name'], self.approved_name)
        self.assertEqual(row.payload['benefit'], 'Benefício revisado.')
        self.assertEqual(row.payload['page'], 100)
        self.assertEqual(row.source_digest, old_digest)
        self.assertNotEqual(row.source_digest, source_digest(feat, translation=True))
        self.assert_falls_back()

    def test_stale_unchanged_name_does_not_write_or_refresh_review(self):
        feat, row = self.target()
        self.make_stale(feat)
        before = PublishedTranslation.objects.get(pk=row.pk).__dict__.copy()
        with CaptureQueriesContext(connection) as queries:
            output = self.run_command()
        row.refresh_from_db()
        self.assertEqual(row.payload, before['payload'])
        self.assertEqual(row.source_digest, before['source_digest'])
        self.assertEqual(row.approved_at, before['approved_at'])
        self.assertIn('0 feat names (109 unchanged)', output)
        self.assertFalse(any(q['sql'].lstrip().upper().startswith('UPDATE') for q in queries))
        self.assert_falls_back()

    def test_current_rename_preserves_review_and_existing_self_references(self):
        feat, row = self.target()
        old_digest = row.source_digest
        row.payload.update(name='Nome anterior', benefit='Nome anterior concede o benefício revisado.')
        row.save(update_fields=['payload'])

        self.run_command()

        row.refresh_from_db()
        self.assertEqual(row.source_digest, old_digest)
        self.assertEqual(row.payload['benefit'], self.approved_name + ' concede o benefício revisado.')
        self.assertEqual(row.payload['page'], 100)
        self.assertFalse(localize_record(SimpleNamespace(LANGUAGE_CODE='pt-br'), feat))
        self.assertEqual(feat.name, self.approved_name)

    def test_missing_translation_gets_a_current_name_only_payload(self):
        feat, row = self.target()
        row.delete()

        self.run_command()

        _, created = self.target()
        self.assertEqual(created.payload, {'name': self.approved_name})
        self.assertEqual(created.source_digest, source_digest(feat, translation=True))
        self.assertEqual(created.author_id, self.owner.pk)
        self.assertEqual(created.reviewer_id, self.owner.pk)

    def test_dry_run_leaves_all_rows_unchanged(self):
        feat, row = self.target()
        row.payload['name'] = 'Nome anterior'
        row.save(update_fields=['payload'])
        self.make_stale(feat)
        before = list(PublishedTranslation.objects.order_by('pk').values())

        output = self.run_command(apply=False)

        self.assertIn('1 feat names (108 unchanged)', output)
        self.assertIn('Dry-run only', output)
        self.assertEqual(list(PublishedTranslation.objects.order_by('pk').values()), before)

    def test_repeated_apply_does_not_write_unchanged_translations(self):
        _, row = self.target()
        row.payload['name'] = 'Nome anterior'
        row.save(update_fields=['payload'])
        self.run_command()
        before = list(PublishedTranslation.objects.order_by('pk').values())

        with CaptureQueriesContext(connection) as queries:
            self.run_command()

        self.assertEqual(list(PublishedTranslation.objects.order_by('pk').values()), before)
        self.assertFalse(any(q['sql'].lstrip().upper().startswith('UPDATE') for q in queries))
