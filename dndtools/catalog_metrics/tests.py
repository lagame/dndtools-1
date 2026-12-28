from copy import deepcopy
from datetime import datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from dnd.models import PublishedTranslation
from dnd.editorial import source_digest
from spell_workflow.tests import Fixture
from .models import CatalogSnapshot
from .service import measure, public_panel, record_measurement, SCOPE


class PublicMetricsTests(Fixture, TestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    def observation(self, at=None):
        data = measure()
        data['observed_at'] = (at or datetime.now(dt_timezone.utc) - timedelta(minutes=1)).isoformat()
        return data

    def test_only_live_entries_with_content_count_not_drafts_or_metadata(self):
        other = self.make_spell('Other fictional spell')
        self.make_spell('Untranslated spell')
        self.proposal()
        for pk, payload in [(self.spell.pk, {'name': 'Nome parcial'}),
                            (other.pk, {'source_url': 'https://example.test', 'page': 5}),
                            (999999, {'name': 'Orphan'})]:
            PublishedTranslation.objects.create(resource='Spell', target_pk=pk, locale='pt-br',
                payload=payload, source_digest=source_digest(self.spell if pk == self.spell.pk else other, translation=True), author=self.actor, reviewer=self.actor)
        result = measure()
        row = next(r for r in result['categories'] if r['resource'] == 'Spell')
        self.assertEqual((row['total'], row['portuguese']), (3, 1))
        self.assertEqual(result['publications'], 1)
        self.assertIsNotNone(datetime.fromisoformat(result['observed_at']).tzinfo)

    def test_home_read_does_not_create_history_or_invent_past(self):
        self.assertEqual(public_panel()['history'], [])
        self.assertFalse(CatalogSnapshot.objects.exists())

    def test_stale_translation_hidden_from_readers_is_not_counted(self):
        PublishedTranslation.objects.create(resource='Spell', target_pk=self.spell.pk, locale='pt-br',
            payload={'name': 'Nome antigo'}, source_digest='0' * 64, author=self.actor, reviewer=self.actor)
        self.assertEqual(measure()['portuguese'], 0)

    @override_settings(USE_TZ=False, TIME_ZONE='Europe/Prague')
    def test_utc_order_survives_daylight_saving_clock_reversal(self):
        earlier = self.observation(datetime(2026, 10, 25, 0, 50, tzinfo=dt_timezone.utc))
        later = dict(earlier, observed_at='2026-10-25T01:10:00+00:00', total=2, portuguese=1)
        record_measurement(earlier)
        record_measurement(later)
        record_measurement(earlier)
        self.assertEqual(CatalogSnapshot.objects.count(), 1)
        self.assertEqual(CatalogSnapshot.objects.get().totals, later)

    def test_daily_collection_retains_newest_observation(self):
        at = datetime(2026, 1, 2, 1, 0, tzinfo=dt_timezone.utc)
        original = self.observation(at)
        row = record_measurement(original)
        self.assertEqual(str(row.day), '2026-01-01')
        newer = deepcopy(original)
        newer.update(observed_at=(at + timedelta(minutes=10)).isoformat(), total=20, portuguese=10)
        record_measurement(newer)
        record_measurement(original)
        self.assertEqual(CatalogSnapshot.objects.count(), 1)
        self.assertEqual(CatalogSnapshot.objects.get().totals['portuguese'], 10)
        history = public_panel()['history']
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]['observed_at'], newer['observed_at'])

    @override_settings(USE_TZ=True)
    def test_aware_database_settings_are_supported(self):
        row = record_measurement(self.observation())
        self.assertIsNotNone(row.observed_at.tzinfo)

    def test_invalid_future_naive_and_incompatible_observations_rejected(self):
        for override in ({'observed_at': '2026-01-01T00:00:00'},
                         {'observed_at': (datetime.now(dt_timezone.utc) + timedelta(days=1)).isoformat()},
                         {'scope': 'incompatible'}, {'total': -1}, {'total': 1, 'portuguese': 2}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                record_measurement(dict(self.observation(), **override))
        self.assertFalse(CatalogSnapshot.objects.exists())

    def test_history_excludes_other_counting_definitions(self):
        data = self.observation()
        CatalogSnapshot.objects.create(day='2026-01-01', scope='other', observed_at=datetime(2026, 1, 1), totals=data)
        self.assertEqual(public_panel()['history'], [])

    def test_portuguese_home_renders_real_counts_and_chart(self):
        response = self.client.get('/pt-br/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Regras, livros e descobertas.')
        self.assertContains(response, 'Evolução das traduções')
        self.assertContains(response, 'catalog-overview-data')
        self.assertContains(response, 'Rascunhos não entram nos números.')
        self.assertNotContains(response, 'Every adventure begins')
        self.assertFalse(CatalogSnapshot.objects.exists())
