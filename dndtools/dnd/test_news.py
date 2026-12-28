from datetime import date, datetime, timedelta, timezone
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo

from PIL import Image
from django.conf import settings
from django.contrib import admin
from django.contrib.auth.models import Permission, User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command, CommandError
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.utils.text import Truncator

from dnd.editorial import source_digest
from dnd.models import NewsEntry, PublishedTranslation
from dnd.news import NewsEntryForm, news_excerpt, news_today
from dnd.news_images import prepare_news_image


def upload(size=(1200, 800), suffix=b''):
    stream = BytesIO()
    exif = Image.Exif()
    exif[270] = 'private metadata'
    Image.new('RGB', size, '#336699').save(stream, 'JPEG', exif=exif)
    return SimpleUploadedFile('source.jpg', stream.getvalue() + suffix, content_type='image/jpeg')


class NewsDateTests(SimpleTestCase):
    def test_publication_day_uses_sao_paulo_at_utc_midnight(self):
        for hour, expected in [(0, date(2026, 12, 13)), (3, date(2026, 12, 14))]:
            with self.subTest(utc_hour=hour):
                instant = datetime(2026, 12, 14, hour, 30, tzinfo=timezone.utc)
                with patch('dnd.news.datetime', wraps=datetime) as clock:
                    clock.now.return_value = instant.astimezone(ZoneInfo('America/Sao_Paulo'))
                    self.assertEqual(news_today(), expected)
                    clock.now.assert_called_once_with(ZoneInfo('America/Sao_Paulo'))


class NewsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], 'test-owner-only')
        cls.entry = NewsEntry.objects.create(published=news_today(), title='A new post', body='Original news.')

    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.media = override_settings(MEDIA_ROOT=self.directory.name)
        self.media.enable()
        self.addCleanup(self.media.disable)


class NewsTests(NewsTestCase):
    def test_long_article_uses_cover_before_reading_column(self):
        self.entry.body = 'Unique opening. ' + ('Article content for reading. ' * 220)
        self.entry.featured_image = prepare_news_image(upload())
        self.entry.featured_image_alt = 'Translation desk'
        self.entry.save()
        response = self.client.get(self.entry.get_absolute_url())
        self.assertContains(response, 'news-longform')
        self.assertContains(response, 'news-article-cover')
        markup = response.content.decode()
        self.assertLess(markup.index('news-article-cover'), markup.index('Unique opening.'))

    def test_short_news_keeps_existing_layout(self):
        response = self.client.get(self.entry.get_absolute_url())
        self.assertNotContains(response, 'news-longform')
        self.assertNotContains(response, 'news-article-cover')

    def test_home_previews_opening_paragraph_and_keeps_full_localized_article(self):
        self.entry.body = 'Opening *paragraph* about the moon.\n\nh2. Full details\n\nExclusive article detail.'
        self.entry.featured_image = prepare_news_image(upload())
        self.entry.featured_image_alt = 'The moon'
        self.entry.save()
        PublishedTranslation.objects.create(resource='NewsEntry', target_pk=self.entry.pk, locale='pt-br',
            payload={'title': 'Notícia da Lua', 'body': 'Abertura sobre a *lua*.\n\nh2. Detalhes completos\n\nDetalhe exclusivo do artigo.'},
            source_digest=source_digest(self.entry, translation=True), author=self.owner, reviewer=self.owner)
        for prefix, intro, hidden, label in [('', 'Opening paragraph about the moon.', 'Exclusive article detail.', 'Read full article'),
                ('/pt-br', 'Abertura sobre a lua.', 'Detalhe exclusivo do artigo.', 'Ler notícia completa')]:
            with self.subTest(language=prefix or 'en-us'):
                home = self.client.get(prefix + '/')
                self.assertContains(home, intro)
                self.assertNotContains(home, hidden)
                self.assertContains(home, 'news-preview-thumbnail')
                self.assertContains(home, self.entry.featured_image.url)
                self.assertContains(home, label)
                self.assertContains(home, 'href="%s%s"' % (prefix, self.entry.get_absolute_url()))
                detail = self.client.get(prefix + self.entry.get_absolute_url())
                self.assertContains(detail, hidden)
                self.assertNotContains(detail, 'news-excerpt')
        self.entry.refresh_from_db()
        self.assertIn('Exclusive article detail.', self.entry.body)

    def test_excerpt_handles_html_boundaries_entities_and_limits(self):
        self.assertEqual(news_excerpt('<p>Moon &amp; <strong>stars</strong>.</p><p>More details.</p>'), 'Moon & stars.')
        self.assertEqual(news_excerpt('<table><tr><td>Moon</td><td>Stars</td></tr></table>'), 'Moon Stars')
        self.assertEqual(news_excerpt('<p></p><p>Moon<script>alert(1)</script></p>'), 'Moon')
        excerpt = news_excerpt('<p>' + 'moon ' * 150 + '</p>')
        self.assertEqual(excerpt, Truncator('moon ' * 150).words(48))
        self.assertEqual(news_excerpt('<p>' + 'x' * 500 + '</p>'), 'x' * 500)
        self.assertIn('Tools', news_excerpt('<p>' + 'word ' * 46 + 'D&amp;D Tools remaining words</p>'))

    def test_home_preview_without_image_keeps_a_link_and_has_no_empty_thumbnail(self):
        response = self.client.get('/')
        self.assertContains(response, 'news-preview-copy')
        self.assertNotContains(response, 'news-preview-thumbnail')
        self.assertContains(response, self.entry.get_absolute_url())

    def test_only_owner_can_publish_even_if_staff_has_model_permissions(self):
        member = User.objects.create_user('editor', is_staff=True)
        member.user_permissions.add(*Permission.objects.filter(content_type__model='newsentry'))
        request = RequestFactory().get('/')
        news_admin = admin.site._registry[NewsEntry]
        request.user = member
        for name in ('has_add_permission', 'has_change_permission', 'has_delete_permission'):
            self.assertFalse(getattr(news_admin, name)(request))
        request.user = self.owner
        self.assertTrue(news_admin.has_add_permission(request))

    @override_settings(FORUM_ENABLED=True)
    def test_news_permalink_and_home_offer_the_same_scoped_social_panel(self):
        for prefix, language in [('', 'en-us'), ('/pt-br', 'pt-br')]:
            detail = self.client.get(prefix + self.entry.get_absolute_url())
            self.assertContains(detail, 'data-news-frame')
            self.assertContains(detail, '/forum/app.php/news/%s?dnd_lang=%s' % (self.entry.pk, language))
            home = self.client.get(prefix + '/')
            self.assertContains(home, 'id="news-%s"' % self.entry.pk)
            self.assertContains(home, '&amp;compact=1')
            self.assertNotContains(detail, '&amp;compact=1')
        self.assertEqual(self.client.post(self.entry.get_absolute_url(), {'title': 'Hacked'}).status_code, 405)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.title, 'A new post')

    @override_settings(FORUM_ENABLED=False)
    def test_no_dead_forum_widget_when_the_forum_is_disabled(self):
        self.assertNotContains(self.client.get(self.entry.get_absolute_url()), 'data-news-frame')

    def test_hidden_or_scheduled_news_cannot_be_read_or_used_by_forum(self):
        for values in ({'enabled': False}, {'published': news_today() + timedelta(days=1)}):
            hidden = NewsEntry.objects.create(published=values.get('published', news_today()), enabled=values.get('enabled', True), title='Not public', body='Private draft')
            self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)
            self.assertEqual(self.client.get('/forum-record/news/%s/' % hidden.pk).status_code, 404)
            self.assertNotContains(self.client.get('/'), 'Private draft')
        response = self.client.get('/forum-record/news/%s/' % self.entry.pk)
        self.assertEqual(response.json(), {'name': self.entry.title, 'path': self.entry.get_absolute_url()})
        self.assertEqual(response['Cache-Control'], 'no-store')

    def test_technical_publication_key_is_not_translated(self):
        before = source_digest(self.entry, translation=True)
        self.entry.publication_key = 'stable-news-key'
        self.entry.save()
        self.assertEqual(before, source_digest(self.entry, translation=True))

    def test_adding_an_image_does_not_hide_an_existing_post_translation(self):
        before = source_digest(self.entry, translation=True)
        PublishedTranslation.objects.create(resource='NewsEntry', target_pk=self.entry.pk, locale='pt-br',
            payload={'title': 'Notícia traduzida', 'body': 'Texto em português.'},
            source_digest=before, author=self.owner, reviewer=self.owner)
        self.entry.featured_image = upload()
        self.entry.featured_image_alt = 'A blue illustration'
        self.entry.save()
        self.assertEqual(before, source_digest(self.entry, translation=True))
        self.assertContains(self.client.get('/pt-br' + self.entry.get_absolute_url()), 'Notícia traduzida')

    def test_forum_login_session_id_is_removed_from_shareable_permalink(self):
        response = self.client.get(self.entry.get_absolute_url() + '?sid=temporary-test-value')
        self.assertRedirects(response, self.entry.get_absolute_url())

    def test_uploaded_image_is_bounded_and_original_bytes_are_not_stored(self):
        self.entry.featured_image = upload(suffix=b'PRIVATE TRAILING PAYLOAD')
        self.entry.featured_image_alt = 'A blue illustration'
        self.entry.save()
        path = Path(self.entry.featured_image.path)
        self.assertEqual(path.suffix, '.webp')
        self.assertLessEqual(path.stat().st_size, 128 * 1024)
        self.assertNotIn(b'PRIVATE', path.read_bytes())
        with Image.open(path) as image:
            self.assertLessEqual(image.width, 960)
            self.assertLessEqual(image.height, 640)
            self.assertNotIn('exif', image.info)
        self.assertEqual(len(list(Path(self.directory.name).rglob('*.*'))), 1)

    def test_thumbnail_budget_also_holds_for_dense_images(self):
        source = BytesIO()
        Image.effect_noise((1600, 1200), 100).convert('RGB').save(source, 'PNG')
        result = prepare_news_image(SimpleUploadedFile('noise.png', source.getvalue()))
        self.assertLessEqual(result.size, 128 * 1024)

    def test_invalid_or_animated_images_are_rejected_before_persistence(self):
        bad = SimpleUploadedFile('fake.jpg', b'<svg onload="alert(1)"></svg>')
        self.entry.featured_image = bad
        with self.assertRaises(ValidationError):
            self.entry.save()
        self.entry.refresh_from_db()
        self.assertFalse(self.entry.featured_image)
        output = BytesIO()
        Image.new('RGB', (10, 10), 'red').save(output, 'PNG', save_all=True, append_images=[Image.new('RGB', (10, 10), 'blue')], duration=100)
        with self.assertRaises(ValidationError):
            prepare_news_image(SimpleUploadedFile('animated.png', output.getvalue()))
        self.assertEqual(list(Path(self.directory.name).rglob('*.webp')), [])

    def test_image_limits_reject_size_and_pixel_bombs(self):
        image = upload()
        image.size = 8 * 1024 * 1024 + 1
        with self.assertRaises(ValidationError):
            prepare_news_image(image)
        with patch('dnd.news_images.Image.open') as opened:
            opened.return_value.__enter__.return_value.format = 'JPEG'
            opened.return_value.__enter__.return_value.n_frames = 1
            opened.return_value.__enter__.return_value.width = 5000
            opened.return_value.__enter__.return_value.height = 5000
            with self.assertRaises(ValidationError):
                prepare_news_image(upload())

    def test_alt_text_is_required_by_the_owner_form(self):
        form = NewsEntryForm({'published': news_today(), 'title': 'New', 'body': 'Text', 'enabled': True}, files={'featured_image': upload()})
        self.assertFalse(form.is_valid())
        self.assertIn('featured_image_alt', form.errors)

    def test_owner_can_upload_and_remove_a_thumbnail_through_admin(self):
        from django.urls import reverse
        self.client.force_login(self.owner)
        response = self.client.post(reverse('admin:dnd_newsentry_add'), {
            'published': news_today().isoformat(), 'title': 'Owner post', 'body': 'A new image.', 'enabled': 'on',
            'featured_image': upload(), 'featured_image_alt': 'A blue illustration', '_save': 'Save',
        })
        self.assertEqual(response.status_code, 302)
        entry = NewsEntry.objects.get(title='Owner post')
        self.assertTrue(entry.featured_image.name.endswith('.webp'))
        self.assertLessEqual(Path(entry.featured_image.path).stat().st_size, 128 * 1024)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('admin:dnd_newsentry_change', args=[entry.pk]), {
                'published': news_today().isoformat(), 'title': entry.title, 'body': entry.body,
                'enabled': 'on', 'featured_image-clear': 'on', 'featured_image_alt': '', '_save': 'Save',
            })
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertFalse(entry.featured_image)

    def test_replacement_removal_and_bulk_delete_clean_only_unused_thumbnails(self):
        self.entry.featured_image = upload()
        self.entry.save()
        first = Path(self.entry.featured_image.path)
        shared = NewsEntry.objects.create(published=news_today(), title='Shared', body='Text', featured_image=self.entry.featured_image.name)
        with self.captureOnCommitCallbacks(execute=True):
            self.entry.featured_image = upload((200, 100))
            self.entry.save()
        self.assertTrue(first.exists())
        second = Path(self.entry.featured_image.path)
        with self.captureOnCommitCallbacks(execute=True):
            NewsEntry.objects.filter(pk=shared.pk).delete()
        self.assertFalse(first.exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.entry.featured_image = ''
            self.entry.save()
        self.assertFalse(second.exists())

    def test_text_update_does_not_reencode_the_image(self):
        self.entry.featured_image = upload()
        self.entry.save()
        with patch('dnd.news_images.prepare_news_image', side_effect=AssertionError('Unexpected re-encoding')):
            self.entry.body = 'Updated text'
            self.entry.save()


class PublishNewsTests(NewsTestCase):
    def setUp(self):
        super().setUp()
        self.path = Path(self.directory.name) / 'post.json'
        self.payload = {'key': 'qa-news', 'published': news_today().isoformat(),
                        'en': {'title': 'News', 'body': 'A "spell":/spells/.'},
                        'pt_br': {'title': 'Notícia', 'body': 'Uma "magia":/pt-br/spells/.'}}

    def invoke(self, apply=False, approval=None):
        self.path.write_text(json.dumps(self.payload), encoding='utf-8')
        output = StringIO()
        args = {'file': str(self.path), 'stdout': output}
        if apply:
            args.update(apply=True, expected_sha256=approval, backup_dir=str(Path(self.directory.name) / 'backups'))
        call_command('publish_news', **args)
        return json.loads(output.getvalue())

    def test_preview_is_read_only_and_missing_hash_cannot_publish(self):
        count = NewsEntry.objects.count()
        preview = self.invoke()
        self.assertEqual(preview['status'], 'preview')
        self.assertIn('/pt-br/spells/', preview['preview']['pt_br']['links'])
        self.assertEqual(NewsEntry.objects.count(), count)
        with self.assertRaises(CommandError):
            self.invoke(apply=True)
        self.assertEqual(NewsEntry.objects.count(), count)

    def test_bilingual_publication_image_and_repeat_are_idempotent(self):
        source = Path(self.directory.name) / 'source.jpg'
        source.write_bytes(upload().read())
        self.payload['image'] = {'path': source.name, 'alt_en': 'Blue art', 'alt_pt_br': 'Arte azul'}
        receipt = self.invoke(apply=True, approval=self.invoke()['approval_sha256'])
        entry = NewsEntry.objects.get(pk=receipt['id'])
        pt = PublishedTranslation.objects.get(resource='NewsEntry', target_pk=entry.pk)
        self.assertEqual(pt.payload['featured_image_alt'], 'Arte azul')
        self.assertEqual(pt.source_digest, source_digest(entry, translation=True))
        previous_image = entry.featured_image.name
        repeated = self.invoke(apply=True, approval=self.invoke()['approval_sha256'])
        self.assertEqual(repeated['status'], 'unchanged')
        entry.refresh_from_db()
        self.assertEqual(entry.featured_image.name, previous_image)
        self.assertEqual(NewsEntry.objects.filter(publication_key='qa-news').count(), 1)
        self.assertContains(self.client.get('/pt-br' + entry.get_absolute_url()), 'Arte azul')

    def test_preview_is_invalidated_by_concurrent_edit(self):
        receipt = self.invoke(apply=True, approval=self.invoke()['approval_sha256'])
        preview = self.invoke()
        NewsEntry.objects.filter(pk=receipt['id']).update(body='Concurrent edit')
        with self.assertRaises(CommandError):
            self.invoke(apply=True, approval=preview['approval_sha256'])
        self.assertEqual(NewsEntry.objects.get(pk=receipt['id']).body, 'Concurrent edit')

    def test_incomplete_translation_or_invalid_image_leaves_no_partial_post(self):
        self.payload['pt_br']['body'] = ''
        with self.assertRaises(CommandError):
            self.invoke()
        self.assertFalse(NewsEntry.objects.filter(publication_key='qa-news').exists())
        self.assertFalse(PublishedTranslation.objects.exists())

    def test_preview_rejects_links_that_would_display_as_text(self):
        self.payload['en']['body'] = '"Dragon #323":/rulebooks/supplementals-35--5/dragon-magazine-323--120/'
        with self.assertRaises(CommandError):
            self.invoke()
