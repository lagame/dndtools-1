from html.parser import HTMLParser
from io import StringIO
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import AnonymousUser, User
from django.core.management import call_command
from django.test import RequestFactory, SimpleTestCase, TestCase

from dnd.editorial import source_digest
from dnd.mobile.items.views import item_detail_mobile
from dnd.models import DndEdition, Item, PublishedTranslation, Rulebook
from dnd.templatetags.catalog_html import safe_catalog_html
from dnd.templatetags.catalog_i18n import localized_html
from dnd.utilities import normalize_legacy_bullet_lists, update_html_cache_attributes

RING_EN = ('This ring has two modes of operation at night:\n'
           '\u2022 Ball lightning (special)\n'
           '\u2022 Shooting stars (special)\n'
           '\u2022 Spark shower (special)\n'
           '\u2022 Light (2/night)\n'
           'The first special function releases balls of lightning.')
RING_PT = ('Este anel tem dois modos de operação à noite:\n'
           '\u2022 Relâmpago esférico (especial)\n'
           '\u2022 Estrelas cadentes (especial)\n'
           '\u2022 Chuva de faíscas (especial)\n'
           '\u2022 Luz (2/noite)\n'
           'A primeira função especial libera esferas de relâmpago.')
RING_EN_ITEMS = ['Ball lightning (special)', 'Shooting stars (special)',
                 'Spark shower (special)', 'Light (2/night)']
RING_PT_ITEMS = ['Relâmpago esférico (especial)', 'Estrelas cadentes (especial)',
                 'Chuva de faíscas (especial)', 'Luz (2/noite)']


class Structure(HTMLParser):
    """Collect paragraphs and list items with their list nesting depth."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.paragraphs, self.items, self.lists = [], [], 0
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag in ('ul', 'ol'):
            self.lists += 1
            self.stack.append(tag)
        elif tag in ('p', 'li'):
            self.stack.append([tag, len([t for t in self.stack if t in ('ul', 'ol')]), ''])

    def handle_endtag(self, tag):
        if tag not in ('ul', 'ol', 'p', 'li'):
            return
        while self.stack:
            top = self.stack.pop()
            if isinstance(top, list):
                kind, depth, text = top
                target = self.items if kind == 'li' else self.paragraphs
                target.append((depth, ' '.join(text.split())) if kind == 'li' else ' '.join(text.split()))
                if kind == tag:
                    break
            elif top == tag:
                break

    def handle_data(self, data):
        for entry in reversed(self.stack):
            if isinstance(entry, list):
                entry[2] += data
                break


def structure(html):
    parser = Structure()
    parser.feed(str(html))
    parser.close()
    return parser


def render(value, field='description'):
    obj = SimpleNamespace(**{field: value})
    update_html_cache_attributes(obj, field)
    return obj, getattr(obj, field + '_html')


def render_without_bullet_lists(value, field='description'):
    with mock.patch('dnd.utilities.normalize_legacy_bullet_lists', side_effect=lambda text: text):
        return render(value, field)[1]


class LegacyBulletListRenderingTests(SimpleTestCase):
    def assert_ring_list(self, source, items, before, after):
        obj, html = render(source)
        parsed = structure(safe_catalog_html(html))
        self.assertEqual(parsed.lists, 1)
        self.assertEqual(parsed.items, [(1, item) for item in items])
        self.assertEqual(parsed.paragraphs, [before, after])
        self.assertNotIn('\u2022', html)
        self.assertEqual(obj.description, source)

    def test_english_and_portuguese_bullets_render_as_lists(self):
        self.assert_ring_list(RING_EN, RING_EN_ITEMS, 'This ring has two modes of operation at night:',
                              'The first special function releases balls of lightning.')
        self.assert_ring_list(RING_PT, RING_PT_ITEMS, 'Este anel tem dois modos de operação à noite:',
                              'A primeira função especial libera esferas de relâmpago.')

    def test_text_without_leading_bullets_is_returned_untouched(self):
        for value in ('', 'Plain text.', 'Middle \u2022 bullet.', '* native\n# list', '\u2022\n\u2022   \n'):
            with self.subTest(value=value):
                self.assertIs(normalize_legacy_bullet_lists(value), value)

    def test_bullet_without_space_and_crlf_line_endings(self):
        source = 'Benefits:\r\n\u2022Healing (self only).\r\n\u2022 Removal of poisons.\r\nAfterwards.'
        self.assertEqual(normalize_legacy_bullet_lists(source),
                         'Benefits:\r\n\r\n* Healing (self only).\r\n* Removal of poisons.\r\n\r\nAfterwards.')
        obj, html = render(source)
        parsed = structure(html)
        self.assertEqual(parsed.items, [(1, 'Healing (self only).'), (1, 'Removal of poisons.')])
        self.assertEqual(parsed.paragraphs, ['Benefits:', 'Afterwards.'])
        self.assertEqual(obj.description, source)

    def test_bullet_items_keep_inline_textile(self):
        source = 'Choose one:\n\u2022 *Bold* option with "a link":/spells/fireball/.\n\u2022 _Second_ option'
        parsed = structure(render(source)[1])
        self.assertEqual(parsed.items, [(1, 'Bold option with a link.'), (1, 'Second option')])
        self.assertIn('<a href="/spells/fireball/">a link</a>', render(source)[1])

    def test_indented_bullets_become_a_nested_list(self):
        source = 'Options:\n\u2022 First\n   \u2022 First detail\n\u2022 Second'
        html = render(source)[1]
        self.assertEqual(structure(html).items, [(2, 'First detail'), (1, 'First'), (1, 'Second')])
        self.assertRegex(html, r'<li>First\s*<ul>\s*<li>First detail</li>\s*</ul></li>')

    def test_native_textile_lists_render_as_before(self):
        for source in ('Intro.\n\n* One\n** One A\n* Two\n\nEnd.',
                       'Steps:\n\n# First\n## First A\n# Second',
                       '* Native item\n\n\u2022 Legacy item\n\n* Native again'):
            with self.subTest(source=source):
                if '\u2022' not in source:
                    self.assertEqual(render(source)[1], render_without_bullet_lists(source))
                else:
                    self.assertEqual([text for _, text in structure(render(source)[1]).items],
                                     ['Native item', 'Legacy item', 'Native again'])

    def test_text_without_leading_bullets_renders_as_before(self):
        for source in (
            'See "Dungeon Master\'s Guide":/rulebooks/dmg/ for details.',
            '*Special*: A _rare_ ability.\n\n-----\n\nMore text.',
            'Separator \u2022 inside a sentence.\nSecond line.',
            'bc. code\n\u2022 not a list',
            'bc.. extended code\n\n\u2022 still code\n\np. Back to prose.',
            'notextile. \u2022 raw text',
            'pre. \u2022 preformatted',
        ):
            with self.subTest(source=source):
                self.assertEqual(render(source)[1], render_without_bullet_lists(source))
                self.assertNotIn('<li>', render(source)[1])


class LegacyBulletTableTests(SimpleTestCase):
    def test_class_tables_render_as_before(self):
        sources = (
            ('advancement', '|_\\6. |_\\10=. Magias por Nível |_.\n |_. Nível |_. BBA |_. Fort |_. Ref |_. Von '
                            '|_. Especial |_. 0 |_. 1º |_. 2º |_. 3º |_. 4º |_. 5º |_. 6º |_. 7º |_. 8º |_. 9º |_.\n'
                            '| 1º | +0 | +2 | +0 | +2 | Companheiro animal | 3 | 1 | -- | -- | -- | -- | -- | -- | -- | -- |\n'),
            ('class_features', '|_. Nível |_. Especial |_.\n | 1º | \u2022 Uma habilidade |\n'),
            ('description', 'Prose before.\n|_. Task|_. DC|\n|\u2022 Climb|20|\n|Swim|15|\n'),
            ('description', '|_. Level|_. Special|\n|1st|First line\n\u2022 continued cell|\n\nAfter.'),
        )
        for field, source in sources:
            with self.subTest(source=source):
                obj, html = render(source, field)
                self.assertEqual(html, render_without_bullet_lists(source, field))
                self.assertNotIn('<li>', html)
                self.assertEqual(getattr(obj, field), source)


class LegacyBulletBlockTests(SimpleTestCase):
    def test_blocks_without_list_support_render_as_before(self):
        for source in ('bq.. Quote\n\n\u2022 a\n\u2022 b\n\np. End',
                       'p(cls).. Intro\n\n\u2022 a\n\u2022 b\n\nMore',
                       'bq. Quote\n\u2022 a',
                       '- term := def\n\u2022 a\n\u2022 b =:'):
            with self.subTest(source=source):
                self.assertEqual(render(source)[1], render_without_bullet_lists(source))

    def test_indented_continuation_stays_in_the_item(self):
        parsed = structure(render('Intro:\n\u2022 First wraps\n  onto two lines\n\u2022 Second')[1])
        self.assertEqual(parsed.lists, 1)
        self.assertEqual(parsed.items, [(1, 'First wraps onto two lines'), (1, 'Second')])
        self.assertEqual(parsed.paragraphs, ['Intro:'])

    def test_bullets_join_an_adjacent_native_list(self):
        parsed = structure(render('* native\n\u2022 legacy\n* native2')[1])
        self.assertEqual(parsed.lists, 1)
        self.assertEqual([text for _, text in parsed.items], ['native', 'legacy', 'native2'])

    def test_bullets_next_to_tables_keep_both_blocks(self):
        for source in ('Intro:\n\u2022 a\n|x|y|\n|1|2|',
                       '|x|y|\n|1|2|\n\u2022 a',
                       'Intro\n| A | B |\n|---|---|\n| \u2022 x | y |\n\n\u2022 z'):
            with self.subTest(source=source):
                html = render(source)[1]
                self.assertEqual(html.count('<table>'), 1)
                self.assertEqual(html.count('<li>'), 1)


class LegacyBulletTranslationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        edition = DndEdition.objects.create(name='Core 3.5', system='DnD 3.5', slug='core-35', core=True)
        book = Rulebook.objects.create(name='Dungeon Master Guide', abbr='DMG', slug='dmg', dnd_edition=edition)
        cls.ring = Item.objects.create(name='Ring of Shooting Stars', slug='ring-shooting-stars',
                                       type=Item.ItemType.MAGIC, rulebook=book, price_gp=50000,
                                       description=RING_EN)
        cls.plain = Item.objects.create(name='Plain Ring', slug='plain-ring', type=Item.ItemType.MAGIC,
                                        rulebook=book, price_gp=1000, description=RING_EN)
        reviewer = User.objects.create(username='bullet-list-review')
        PublishedTranslation.objects.create(
            resource='Item', target_pk=cls.ring.pk, locale='pt-br',
            source_digest=source_digest(cls.ring, translation=True),
            payload={'name': 'Anel das Estrelas Cadentes', 'description': RING_PT},
            author=reviewer, reviewer=reviewer)

    def request(self, language):
        request = RequestFactory().get('/')
        request.LANGUAGE_CODE = language
        request.user = AnonymousUser()
        return request

    def items(self, html):
        return [text for _, text in structure(html).items]

    def test_saved_record_caches_the_list_and_keeps_the_source(self):
        self.ring.refresh_from_db()
        self.assertEqual(self.ring.description, RING_EN)
        self.assertEqual(self.items(self.ring.description_html), RING_EN_ITEMS)

    def test_rerender_command_updates_only_stale_caches(self):
        stale = '<p>' + RING_EN.replace('\n', '<br />') + '</p>'
        Item.objects.filter(pk=self.ring.pk).update(description_html=stale)
        out = StringIO()
        call_command('rerender_bullet_caches', stdout=out)
        self.assertIn('Item pk=%s description_html' % self.ring.pk, out.getvalue())
        self.ring.refresh_from_db()
        self.assertEqual(self.ring.description_html, stale)
        call_command('rerender_bullet_caches', '--commit', stdout=StringIO())
        self.ring.refresh_from_db()
        self.assertEqual(self.ring.description, RING_EN)
        self.assertEqual(self.items(self.ring.description_html), RING_EN_ITEMS)
        out = StringIO()
        call_command('rerender_bullet_caches', stdout=out)
        self.assertIn('0 caches would change', out.getvalue())

    def test_localized_html_renders_published_translation_list(self):
        html = localized_html({'request': self.request('pt-br')}, self.ring, 'description')
        self.assertEqual(self.items(html), RING_PT_ITEMS)
        self.assertIn('Este anel tem dois modos de operação à noite:', html)

    def test_localized_html_falls_back_to_english_record(self):
        for language, obj in (('pt-br', self.plain), ('en-us', self.ring)):
            with self.subTest(language=language, item=obj.slug):
                html = localized_html({'request': self.request(language)}, obj, 'description')
                self.assertEqual(self.items(html), RING_EN_ITEMS)

    def description(self, response):
        content = response.content.decode()
        start = content.index('nice-textile')
        return content[start:content.index('</div>', start)]

    def test_desktop_detail_pages_render_lists(self):
        for prefix, items, excluded in (('', RING_EN_ITEMS, RING_PT_ITEMS[0]),
                                        ('/pt-br', RING_PT_ITEMS, RING_EN_ITEMS[0])):
            with self.subTest(prefix=prefix):
                response = self.client.get(prefix + self.ring.get_absolute_url())
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.items(self.description(response)), items)
                self.assertNotContains(response, excluded)

    def test_legacy_mobile_urls_redirect_to_pages_with_lists(self):
        mobile = self.ring.get_absolute_url_mobile()
        self.assertTrue(mobile.startswith('/m/'))
        for prefix, items in (('', RING_EN_ITEMS), ('/pt-br', RING_PT_ITEMS)):
            with self.subTest(prefix=prefix):
                response = self.client.get(prefix + mobile, follow=True)
                self.assertEqual(response.redirect_chain[0][1], 301)
                self.assertEqual(response.redirect_chain[-1][0], prefix + self.ring.get_absolute_url())
                self.assertEqual(self.items(self.description(response)), items)

    def test_mobile_detail_template_renders_lists(self):
        url = self.ring.get_absolute_url_mobile()
        kwargs = {'rulebook_slug': self.ring.rulebook.slug, 'rulebook_id': str(self.ring.rulebook.pk),
                  'item_slug': self.ring.slug, 'item_id': str(self.ring.pk)}
        for language, items in (('en-us', RING_EN_ITEMS), ('pt-br', RING_PT_ITEMS)):
            with self.subTest(language=language):
                request = RequestFactory().get(url)
                request.LANGUAGE_CODE = language
                request.user = AnonymousUser()
                response = item_detail_mobile(request, **kwargs)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(self.items(self.description(response)), items)
