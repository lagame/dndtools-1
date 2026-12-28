from datetime import datetime, timedelta, timezone as datetime_timezone
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from dnd.editorial import source_digest, translatable_fields
from dnd.models import DndEdition, Rulebook, PublishedTranslation, EditorialProposal, TranslationWorkerReport, CharacterClass, CharacterClassVariant
from dnd.translation_glossary import relevant_terms
from dnd.translation_progress import coverage, report_snapshot, translation_state


class TranslationCentralTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], 'local-test-password')
        cls.staff = User.objects.create_user('translation-staff', 'staff@example.test', 'local-test-password', is_staff=True)
        cls.edition = DndEdition.objects.create(name='Core test', slug='core-test', system='DnD 3.5', core=True)
        cls.book = Rulebook.objects.create(name='Reference Source', slug='reference-source', abbr='RS',
                                           description='A book about heroes.', dnd_edition=cls.edition)

    def setUp(self):
        cache.clear()
        self.client.force_login(self.owner)

    def publish(self, **changes):
        payload = {'name': 'Fonte de Referência', 'description': 'Um livro sobre heróis.'}
        payload.update(changes)
        return PublishedTranslation.objects.create(resource='Rulebook', target_pk=self.book.pk, locale='pt-br',
            payload=payload, source_digest=source_digest(self.book, translation=True), author=self.owner, reviewer=self.owner)

    def snapshot(self):
        return {'run_id': '20261214T005426-f1107ddcccb1', 'status': 'completed', 'published': 485,
                'blocked': 31, 'batches': 66, 'started_at': datetime.now(datetime_timezone.utc).isoformat(), 'retained': [{
                    'resource': 'Rulebook', 'id': self.book.pk, 'source_digest': source_digest(self.book, translation=True),
                    'reason': 'Changed reference', 'retry_after': (datetime.now(datetime_timezone.utc) + timedelta(days=7)).isoformat(),
                    'candidate': {'name': 'Candidato privado', 'description': 'Texto candidato.'}}]}

    def test_anonymous_and_staff_cannot_read_private_data(self):
        url = reverse('translation_central')
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(reverse('translation_comparison', args=('Rulebook', self.book.pk))).status_code, 403)

    def test_unrelated_superuser_is_not_the_owner(self):
        other = User.objects.create_superuser('another-admin', 'another@example.test', 'local-test-password')
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse('translation_central')).status_code, 403)

    def test_coverage_distinguishes_missing_partial_current_and_stale(self):
        self.assertEqual(translation_state(self.book, None), 'missing')
        row = self.publish()
        self.assertEqual(translation_state(self.book, row), 'current')
        row.payload.pop('description')
        self.assertEqual(translation_state(self.book, row), 'partial')
        self.book.description = 'A changed English source.'
        self.assertEqual(translation_state(self.book, row), 'stale')

    def test_edition_menu_uses_published_name_only_in_portuguese(self):
        from django.test import RequestFactory
        from dnd.navigation import catalog_navigation
        PublishedTranslation.objects.create(
            resource='DndEdition', target_pk=self.edition.pk, locale='pt-br',
            payload={'name': 'Livros básicos'}, author=self.owner, reviewer=self.owner,
            source_digest=source_digest(self.edition, translation=True))

        def links(items):
            for item in items:
                yield item['url'], item['label']
                yield from links(item['children'])

        for locale, expected in [('pt-br', 'Livros básicos'), ('en-us', self.edition.name)]:
            request = RequestFactory().get('/')
            request.LANGUAGE_CODE = locale
            self.assertIn((self.edition.get_absolute_url(), expected), list(links(catalog_navigation(request))))

    def test_unchanged_source_url_is_not_english_prose(self):
        from dnd.models import DeityPortfolio
        url = 'https://example.org/' + 'the-heroes-and-the-book-with-you-' * 3
        obj = DeityPortfolio(name='Heroes', source_url=url)
        row = PublishedTranslation(payload={'name': 'Heróis', 'source_url': url},
                                   source_digest=source_digest(obj, translation=True))
        self.assertEqual(translation_state(obj, row), 'current')
        row.payload.pop('source_url')
        self.assertEqual(translation_state(obj, row), 'partial')

    def test_unchanged_english_prose_is_partial(self):
        self.book.description = 'The heroes and the book show you how to play with your friends. ' * 3
        self.book.save()
        row = self.publish(description=self.book.description)
        self.assertEqual(translation_state(self.book, row), 'partial')

    def test_accent_insensitive_search_and_status_filters(self):
        self.publish()
        response = self.client.get(reverse('translation_central'), {'q': 'referencia', 'state': 'current', 'resource': 'Rulebook'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page'].paginator.count, 1)
        self.assertContains(response, 'Fonte de Referência')
        self.assertEqual(self.client.get(reverse('translation_central'), {'state': 'missing', 'resource': 'Rulebook'}).context['page'].paginator.count, 0)

    def test_book_presentation_is_not_whole_book_coverage(self):
        self.publish()
        result = coverage(refresh=True)
        book_row = next(row for row in result['rows'] if row['resource'] == 'Rulebook' and row['id'] == self.book.pk)
        self.assertEqual(book_row['books'], [self.book.pk])
        self.assertEqual(book_row['state'], 'current')

    def test_coverage_does_not_call_relation_string_methods(self):
        parent = CharacterClass.objects.create(name='Preview class', slug='preview-class', prestige=False)
        variant = CharacterClassVariant.objects.create(character_class=parent, rulebook=self.book, class_features='A class feature.')
        with patch.object(CharacterClassVariant, '__str__', side_effect=AssertionError('Unexpected relation traversal')):
            result = coverage(refresh=True)
        row = next(r for r in result['rows'] if r['resource'] == 'CharacterClassVariant' and r['id'] == variant.pk)
        self.assertEqual(row['name'], 'Preview class')

    def test_candidate_is_visible_but_not_published(self):
        report_snapshot(self.snapshot())
        central = self.client.get(reverse('translation_central'))
        self.assertEqual(len(central.context['retained']), 1)
        response = self.client.get(reverse('translation_comparison', args=('Rulebook', self.book.pk)),
                                   {'candidate_run': self.snapshot()['run_id']})
        self.assertContains(response, 'Candidato privado')
        self.assertFalse(PublishedTranslation.objects.exists())
        self.assertFalse(EditorialProposal.objects.exists())

    def test_resolved_record_no_longer_appears_in_quarantine(self):
        report_snapshot(self.snapshot())
        self.publish()
        response = self.client.get(reverse('translation_central'))
        self.assertEqual(response.context['retained'], [])

    def test_retry_eligible_records_are_separated(self):
        data = self.snapshot()
        data['retained'][0]['retry_after'] = (datetime.now(datetime_timezone.utc) - timedelta(minutes=1)).isoformat()
        report_snapshot(data)
        response = self.client.get(reverse('translation_central'))
        self.assertEqual(len(response.context['retry_records']), 1)
        self.assertEqual(response.context['retained'], [])

    def test_comparison_escapes_active_markup(self):
        self.publish(description='<script>alert("not executed")</script>')
        response = self.client.get(reverse('translation_comparison', args=('Rulebook', self.book.pk)))
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(')

    def test_existing_correction_form_is_prefilled(self):
        self.publish()
        response = self.client.get(reverse('editorial_translate', args=('Rulebook', self.book.pk)))
        self.assertEqual(response.context['form'].initial['name'], 'Fonte de Referência')
        self.assertFalse(EditorialProposal.objects.exists())

    def test_stale_candidate_cannot_prefill_the_correction(self):
        data = self.snapshot()
        report_snapshot(data)
        self.book.description = 'Changed after generation.'
        self.book.save()
        response = self.client.get(reverse('editorial_translate', args=('Rulebook', self.book.pk)), {'candidate_run': data['run_id']})
        self.assertNotIn('name', response.context['form'].initial)

    def test_reports_exclude_local_paths_and_credentials(self):
        data = self.snapshot()
        data.update(folder='C:/private', ssh_identity='private-key', error='secret transport detail')
        report_snapshot(data)
        report = TranslationWorkerReport.objects.get()
        for key in ('folder', 'ssh_identity', 'error'):
            self.assertNotIn(key, report.snapshot)

    def test_report_rejects_non_catalog_records(self):
        data = self.snapshot()
        data['retained'][0]['resource'] = 'User'
        with self.assertRaises(ValueError):
            report_snapshot(data)
        self.assertFalse(TranslationWorkerReport.objects.exists())

    def test_reports_are_read_only_over_http_and_private_responses_not_cached(self):
        response = self.client.get(reverse('translation_central'))
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.post(reverse('translation_central'), {}).status_code, 405)

    def test_formal_glossary_wins_over_published_pair_and_uses_word_boundaries(self):
        terms = relevant_terms('Flat-Footed characters.', [('Flat-Footed', 'Surpreso'), ('at', 'em')])
        self.assertEqual(terms[0]['pt'], 'Desprevenido')
        self.assertEqual(len(terms), 1)
