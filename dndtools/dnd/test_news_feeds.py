from datetime import date, timedelta
from xml.etree import ElementTree as ET
from unittest.mock import patch

from django.test import override_settings

from dnd.editorial import source_digest
from dnd.models import NewsEntry, PublishedTranslation
from dnd.news import news_today
from dnd.test_news import NewsTestCase, upload


@override_settings(PUBLIC_HOST='dndtools.quest')
class NewsFeedTests(NewsTestCase):
    def setUp(self):
        super().setUp()
        self.entry.body = 'Read "the catalog":/spells/.'
        self.entry.featured_image = upload()
        self.entry.featured_image_alt = 'A blue illustration'
        self.entry.save()
        PublishedTranslation.objects.create(resource='NewsEntry', target_pk=self.entry.pk, locale='pt-br',
            payload={'title': 'Novidade traduzida', 'body': 'Veja "o catálogo":/pt-br/spells/.',
                     'featured_image_alt': 'Uma ilustração azul'},
            source_digest=source_digest(self.entry, translation=True), author=self.owner, reviewer=self.owner)

    def test_rss_and_atom_use_translated_absolute_links_and_shared_thumbnail(self):
        for prefix, title, alt in [('', 'A new post', 'A blue illustration'),
                                   ('/pt-br', 'Novidade traduzida', 'Uma ilustração azul')]:
            for suffix in ('feed/', 'atom/'):
                response = self.client.get(prefix + '/' + suffix)
                self.assertEqual(response.status_code, 200)
                root = ET.fromstring(response.content)
                if suffix == 'feed/':
                    item = root.find('./channel/item')
                    self.assertEqual(root.findtext('./channel/language'), 'pt-br' if prefix else 'en-us')
                    self.assertEqual(item.findtext('title'), title)
                    self.assertEqual(item.findtext('guid'), 'https://dndtools.quest' + prefix + self.entry.get_absolute_url())
                    self.assertIn('-0300', item.findtext('pubDate'))
                    body = item.findtext('description')
                else:
                    ns = {'a': 'http://www.w3.org/2005/Atom'}
                    item = root.find('a:entry', ns)
                    self.assertEqual(item.findtext('a:title', namespaces=ns), title)
                    body = item.findtext('a:summary', namespaces=ns)
                self.assertIn('https://dndtools.quest' + self.entry.featured_image.url, body)
                self.assertIn(alt, body)
                self.assertIn('https://dndtools.quest' + prefix + '/spells/', body)
                self.assertIn('?comments=1', body)
                self.assertNotIn('<iframe', body)

    def test_private_future_and_legacy_entries_are_excluded_and_recent_entries_are_bounded(self):
        for values in ({'enabled': False}, {'published': news_today() + timedelta(days=1)},
                       {'published': date(2010, 1, 1)}):
            NewsEntry.objects.create(title='Not in the feed', body='Private body',
                published=values.get('published', news_today()), enabled=values.get('enabled', True))
        response = self.client.get('/feed/')
        self.assertNotContains(response, 'Private body')
        for index in range(24):
            NewsEntry.objects.create(title='Post %s' % index, body='Public', published=news_today())
        root = ET.fromstring(self.client.get('/feed/').content)
        self.assertEqual(len(root.findall('./channel/item')), 20)

    def test_etag_revalidation_head_and_publishing_changes(self):
        for path in ('/feed/', '/atom/', '/pt-br/feed/', '/pt-br/atom/'):
            response = self.client.get(path)
            etag = response['ETag']
            self.assertIn('max-age=300', response['Cache-Control'])
            cached = self.client.get(path, HTTP_IF_NONE_MATCH=etag)
            self.assertEqual(cached.status_code, 304, (path, etag, cached.get('ETag')))
            self.assertEqual(cached.content, b'')
            head = self.client.head(path)
            self.assertEqual(head.status_code, 200)
            self.assertEqual(head.content, b'')
            self.assertEqual(head['ETag'], etag)
            self.assertEqual(self.client.post(path).status_code, 405)
        old = self.client.get('/feed/')['ETag']
        before = ET.fromstring(self.client.get('/atom/').content).findtext('{http://www.w3.org/2005/Atom}entry/{http://www.w3.org/2005/Atom}updated')
        from django.utils import timezone
        future = timezone.now() + timedelta(minutes=1)
        self.entry.body = 'Updated public text.'
        with patch('django.utils.timezone.now', return_value=future):
            self.entry.save()
        after = ET.fromstring(self.client.get('/atom/').content).findtext('{http://www.w3.org/2005/Atom}entry/{http://www.w3.org/2005/Atom}updated')
        self.assertNotEqual(before, after)
        self.assertNotEqual(self.client.get('/feed/')['ETag'], old)
        self.assertContains(self.client.get('/pt-br/feed/'), 'Updated public text.')

    def test_feed_sanitizes_html_and_does_not_expose_interactive_content(self):
        NewsEntry.objects.filter(pk=self.entry.pk).update(body_html='<p>Hello<script>alert(1)</script><iframe src="/forum/"></iframe><a href="javascript:alert(1)">bad</a><a href="/spells/">safe</a></p>')
        body = ET.fromstring(self.client.get('/feed/').content).findtext('./channel/item/description')
        self.assertNotIn('<script', body)
        self.assertNotIn('<iframe', body)
        self.assertNotIn('javascript:', body)
        self.assertIn('href="https://dndtools.quest/spells/"', body)

    def test_pt_translation_query_count_does_not_grow_per_post(self):
        # One news query and one translation batch; request-local translations avoid N+1.
        from django.contrib.sites.models import Site
        Site.objects.get_current()  # Isolate catalog queries from the framework's site cache.
        self.addCleanup(Site.objects.clear_cache)
        for index in range(8):
            NewsEntry.objects.create(title='Untranslated %s' % index, body='Original', published=news_today())
        with self.assertNumQueries(2):
            response = self.client.get('/pt-br/feed/')
        self.assertContains(response, 'Novidade traduzida')
        self.assertContains(response, 'Untranslated 7')

    @override_settings(FORUM_ENABLED=True)
    def test_pages_offer_locale_specific_autodiscovery_and_copy_control(self):
        for prefix in ('', '/pt-br'):
            for path in (prefix + '/', prefix + self.entry.get_absolute_url()):
                response = self.client.get(path)
                self.assertContains(response, 'type="application/rss+xml"')
                self.assertContains(response, 'type="application/atom+xml"')
                self.assertContains(response, 'href="https://dndtools.quest' + prefix + '/feed/"')
                self.assertContains(response, 'data-copy-feed')
                self.assertContains(response, 'data-news-feed-url')
        self.assertContains(self.client.get('/pt-br' + self.entry.get_absolute_url() + '?comments=1'), '&amp;comments=1')

    @override_settings(FORUM_ENABLED=False)
    def test_news_page_omits_social_embed_when_forum_is_disabled(self):
        response = self.client.get(self.entry.get_absolute_url() + '?comments=1')
        self.assertNotContains(response, 'data-news-frame')
        self.assertContains(response, 'data-copy-feed')
