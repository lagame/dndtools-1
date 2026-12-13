import json
import re

from django.contrib.auth.models import User
from django.test import TestCase

from dnd.editorial import editable_form, save_catalog_entry, source_digest
from dnd.models import Deity, Pantheon, DeityPortfolio, PublishedTranslation


class DeityCatalogTests(TestCase):
    def test_textile_reference_labels_accept_commas_and_book_punctuation(self):
        from types import SimpleNamespace
        from dnd.utilities import update_html_cache_attributes
        obj=SimpleNamespace(description='"Dragonshape, Lesser":/spells/domains/dragon/ and "Dungeons & Dragons, p. 21":/rulebooks/ and "Manoplas da Garra [Relíquia]":/items/relic/')
        update_html_cache_attributes(obj,'description')
        self.assertIn('href="/spells/domains/dragon/"',obj.description_html)
        self.assertIn('href="/rulebooks/"',obj.description_html)
        self.assertIn('href="/items/relic/"',obj.description_html)
        self.assertNotIn('&quot;:',obj.description_html)

    def test_editorial_creation_retains_optional_json_list_defaults(self):
        form=editable_form('Deity')({'name':'Deity with optional metadata'})
        self.assertTrue(form.is_valid(),form.errors)
        entry=save_catalog_entry('Deity',form,User.objects.first(),creating=True)
        entry.refresh_from_db()
        self.assertEqual(entry.domain_references,[])
        self.assertEqual(entry.source_references,[])

    @classmethod
    def setUpTestData(cls):
        user = User.objects.create(username='deity-catalog-test')
        cls.pantheon = Pantheon.objects.create(name='Draconic', slug='draconic')
        cls.deity = Deity.objects.create(name='Aasterinian', slug='aasterinian',
                                        alignments='Chaotic-Neutral', portfolio='Play, Invention',
                                        favored_weapons='"Scimitar":/items/',
                                        description='*A dragon deity.*')
        cls.deity.pantheons.add(cls.pantheon)
        for obj, payload in (
            (cls.pantheon, {'name': 'Dracônico'}),
            (cls.deity, {'name': 'Aasterinian', 'alignments': 'Caótico e Neutro',
                         'portfolio': 'Brincadeiras, Invenção', 'favored_weapons': '"Cimitarra":/items/',
                         'description': '*Uma divindade dracônica.*'}),
        ):
            PublishedTranslation.objects.create(resource=type(obj).__name__, target_pk=obj.pk,
                                                payload=payload, source_digest=source_digest(obj, translation=True),
                                                author=user, reviewer=user)

    def test_english_and_portuguese_details_render_textile(self):
        for prefix, portfolio, weapon, description in (
            ('', 'Play, Invention', 'Scimitar', 'A dragon deity.'),
            ('/pt-br', 'Brincadeiras, Invenção', 'Cimitarra', 'Uma divindade dracônica.'),
        ):
            response = self.client.get(prefix + '/deities/aasterinian/')
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, portfolio)
            self.assertContains(response, '<strong>' + description + '</strong>', html=True)
            self.assertContains(response, weapon + '</a>')
            self.assertNotContains(response, 'translation-fallback')

    def test_bilingual_accent_insensitive_search_and_no_duplicate_deities(self):
        second = Pantheon.objects.create(name='Other Dragons', slug='other-dragons')
        self.deity.pantheons.add(second)
        for query in ('Aasterinian', 'invention', 'invencao', 'draconic', 'draconico'):
            with self.subTest(query=query):
                response = self.client.get('/pt-br/deities/', {'q': query})
                self.assertEqual(response.status_code, 200)
                self.assertEqual([d.pk for d in response.context['deity_list']], [self.deity.pk])
        response = self.client.get('/pt-br/deities/', {'q': 'no-such-deity'})
        self.assertEqual(list(response.context['deity_list']), [])

    def test_pantheon_search_membership_and_missing_category(self):
        response = self.client.get('/pt-br/deities/pantheons/', {'q': 'draconico'})
        self.assertEqual([p.pk for p in response.context['pantheon_list']], [self.pantheon.pk])
        response = self.client.get('/pt-br/deities/pantheons/draconic/')
        self.assertEqual([d.pk for d in response.context['deity_list']], [self.deity.pk])
        self.assertContains(response, 'Dracônico')
        self.assertEqual(self.client.get('/deities/pantheons/missing/').status_code, 404)

    def test_menu_and_structured_breadcrumbs_match_location_in_both_languages(self):
        for prefix in ('', '/pt-br'):
            for path, location in (('/deities/aasterinian/', '/deities/'),
                                   ('/deities/pantheons/draconic/', '/deities/pantheons/')):
                response = self.client.get(prefix + path)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'href="%s" aria-current="location"' % (prefix + location))
                data = [json.loads(s) for s in re.findall(
                    r'<script type="application/ld\+json">(.*?)</script>', response.content.decode(), re.S)]
                crumbs = next(d['itemListElement'] for d in data if d['@type'] == 'BreadcrumbList')
                self.assertTrue(crumbs[-1]['item'].endswith(prefix + path))

    def test_global_search_includes_deities_and_pantheons(self):
        for term, category in (('invencao', 'deities'), ('draconico', 'pantheons')):
            response = self.client.get('/pt-br/search/', {'q': term, 'category': category})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context['sections'][0]['results'])

    def test_portfolio_article_lists_its_deities_in_both_languages(self):
        portfolio = DeityPortfolio.objects.create(name='Invention', slug='invention')
        self.deity.portfolios.add(portfolio)
        for prefix in ('', '/pt-br'):
            response = self.client.get(prefix + '/deities/portfolios/invention/')
            self.assertEqual(response.status_code, 200)
            self.assertEqual([d.pk for d in response.context['deity_list']], [self.deity.pk])
            self.assertContains(response, 'href="%s/deities/portfolios/" aria-current="location"' % prefix)

    def test_different_supplement_references_remain_separate(self):
        self.deity.domain_references = [
            {'kind': 'domain', 'name': 'Dragon (Dr)', 'name_pt': 'Dragão (Dr)', 'quest_url': '/spells/domains/dragon/draconomicon--1/',
             'rulebooks': [], 'edition': 'Supplementals (3.5)'},
            {'kind': 'domain', 'name': 'Dragon (SpC)', 'name_pt': 'Dragão (SpC)', 'quest_url': '/spells/domains/dragon/spell-compendium--2/',
             'rulebooks': [], 'edition': 'Supplementals (3.5)'},
        ]
        self.deity.save()
        response = self.client.get('/deities/aasterinian/')
        self.assertContains(response, 'Dragon (Dr)')
        self.assertContains(response, 'Dragon (SpC)')
