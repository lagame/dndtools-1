from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils.translation import override

from dnd.editorial import source_digest
from dnd.models import Deity, DeityPortfolio, DndEdition, Domain, DomainVariant, Pantheon, PublishedTranslation, Rulebook


class DeityBrowseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create(username='browse-translator')
        cls.e35 = DndEdition.objects.create(name='Browse 3.5', system='DnD 3.5', slug='browse35', core=True)
        cls.e30 = DndEdition.objects.create(name='Browse 3.0', system='DnD 3.0', slug='browse30', core=False)
        cls.b35 = Rulebook.objects.create(name='Moon Source', abbr='MS', slug='moon-source', dnd_edition=cls.e35)
        cls.b30 = Rulebook.objects.create(name='Old Manual', abbr='OM', slug='old-manual', dnd_edition=cls.e30)
        cls.moon = Pantheon.objects.create(name='Moon Court', slug='moon-court')
        cls.sun = Pantheon.objects.create(name='Sun Court', slug='sun-court')
        cls.empty = Pantheon.objects.create(name='Empty Court', slug='empty-court')
        cls.night = DeityPortfolio.objects.create(name='Night', slug='night')
        cls.magic = DeityPortfolio.objects.create(name='Magic', slug='magic')
        cls.sea = DeityPortfolio.objects.create(name='Sea', slug='sea')
        cls.domain = Domain.objects.create(name='Moon domain', slug='moon-domain')
        with override('en-us'):
            cls.refs35 = [{'name': cls.b35.name, 'quest_url': cls.b35.get_absolute_url()}]
            cls.refs30 = [{'name': cls.b30.name, 'quest_url': cls.b30.get_absolute_url()}]
        cls.lady = Deity.objects.create(name='Moon Lady', slug='moon-lady', portfolio='Night',
            alignments='Chaotic-Good, Neutral-Good', favored_weapons='Mace', source_references=cls.refs35)
        cls.lord = Deity.objects.create(name='Sun Lord', slug='sun-lord', portfolio='Magic',
            alignment='LG', alignments='Lawful-Good', favored_weapons='Sword', source_references=cls.refs30)
        cls.ocean = Deity.objects.create(name='Sea Lord', slug='sea-lord', portfolio='Sea',
            alignments='Neutral-Evil', source_references=cls.refs35 + cls.refs30)
        cls.lady.pantheons.add(cls.moon, cls.sun)
        cls.lord.pantheons.add(cls.moon)
        cls.lady.portfolios.add(cls.night)
        cls.lord.portfolios.add(cls.magic)
        cls.ocean.portfolios.add(cls.sea)
        variant = DomainVariant.objects.create(domain=cls.domain, rulebook=cls.b35)
        variant.deities.add(cls.lady)
        for obj, payload in [(cls.lady, {'name':'Dama da Lua','favored_weapons':'Maça'}),
                             (cls.moon, {'name':'Corte da Lua'}), (cls.night, {'name':'Noite'}),
                             (cls.b35, {'name':'Fonte Lunar'})]:
            PublishedTranslation.objects.create(resource=obj._meta.object_name, target_pk=obj.pk,
                locale='pt-br', payload=payload, source_digest=source_digest(obj,translation=True),
                author=cls.owner,reviewer=cls.owner)

    def ids(self, path, params=None):
        response = self.client.get(path, params or {})
        self.assertEqual(response.status_code,200)
        key = 'deity_list' if '/pantheons/' not in path and '/portfolios/' not in path else 'pantheon_list'
        return [obj.pk for obj in response.context[key]]

    def test_all_three_indexes_offer_the_standard_controls_and_clear_action(self):
        for prefix in ('','/pt-br'):
            for path in ['/deities/','/deities/pantheons/','/deities/portfolios/']:
                response=self.client.get(prefix+path)
                self.assertContains(response,'class="filter-panel"')
                self.assertContains(response,'class="result-count"')
                self.assertContains(response,'name="page_size"')
                self.assertContains(response,'name="rulebook"')
                self.assertContains(response,'name="edition"')
                self.assertContains(response,'name="alignment"')
                self.assertContains(response,'name="domain"')
                self.assertNotContains(response,'id="deity-search"')

    def test_names_and_weapons_match_both_languages_without_accents(self):
        for prefix in ('','/pt-br'):
            self.assertEqual(self.ids(prefix+'/deities/',{'q':'dama da lua'}),[self.lady.pk])
            self.assertEqual(self.ids(prefix+'/deities/',{'weapon':'maca'}),[self.lady.pk])
            self.assertEqual(self.ids(prefix+'/deities/pantheons/',{'q':'corte da lua'}),[self.moon.pk])
        self.assertEqual(self.ids('/deities/',{'name':'moon lady'}),[self.lady.pk])

    def test_combined_member_criteria_must_match_one_deity(self):
        params={'portfolio':str(self.night.pk),'alignment':'LG'}
        self.assertEqual(self.ids('/deities/pantheons/',params),[])
        params['alignment']='CG'
        self.assertEqual(set(self.ids('/deities/pantheons/',params)),{self.moon.pk,self.sun.pk})

    def test_book_and_edition_must_match_the_same_actual_source(self):
        self.assertEqual(set(self.ids('/deities/',{'rulebook':'fonte lunar','edition':str(self.e35.pk)})),{self.lady.pk,self.ocean.pk})
        self.assertEqual(self.ids('/deities/',{'rulebook':'Moon Source','edition':str(self.e30.pk)}),[])
        self.assertEqual(self.ids('/deities/',{'rulebook':'Old Manual','edition':str(self.e30.pk),'pantheon':str(self.moon.pk)}),[self.lord.pk])

    def test_neutral_does_not_include_neutral_good_or_evil(self):
        self.assertEqual(self.ids('/deities/',{'alignment':'N'}),[])
        self.assertEqual(self.ids('/deities/',{'alignment':['CG','LG']}),[self.lady.pk,self.lord.pk])

    def test_domain_is_a_real_domain_variant_relation(self):
        self.assertEqual(self.ids('/deities/',{'domain':str(self.domain.pk)}),[self.lady.pk])
        self.assertEqual(set(self.ids('/deities/pantheons/',{'domain':str(self.domain.pk)})),{self.moon.pk,self.sun.pk})

    def test_portfolios_use_matching_member_pantheon_and_alignment(self):
        self.assertEqual(self.ids('/deities/portfolios/',{'pantheon':str(self.moon.pk),'alignment':'LG'}),[self.magic.pk])
        self.assertEqual(self.ids('/deities/portfolios/',{'deity_name':'dama da lua'}),[self.night.pk])

    def test_filtered_group_count_still_represents_all_members(self):
        response=self.client.get('/deities/pantheons/',{'deity_name':'Moon Lady'})
        counts={row.pk:row.deity_count for row in response.context['pantheon_list']}
        self.assertEqual(counts,{self.moon.pk:2,self.sun.pk:1})
        self.assertEqual(self.ids('/deities/pantheons/',{'min_deities':'2','max_deities':'2'}),[self.moon.pk])

    def test_invalid_values_show_errors_without_partially_filtering(self):
        for params in [{'alignment':'not-an-alignment'},{'min_deities':'-1'},
                       {'min_deities':'1.5'},{'min_deities':'5','max_deities':'2'},
                       {'portfolio':'999999'}]:
            response=self.client.get('/deities/pantheons/',dict(params,q='no matching name',_filter='1'))
            self.assertTrue(response.context['filter'].form.errors)
            self.assertEqual(response.context['paginator'].count(),3)
            self.assertContains(response,'role="alert"')

    def test_sorting_count_is_numeric_and_names_are_localized(self):
        group=Pantheon.objects.create(name='Large Court',slug='large-court')
        for index in range(10):
            deity=Deity.objects.create(name='Member %02d'%index,slug='member-%02d'%index)
            deity.pantheons.add(group)
        rows=self.client.get('/deities/pantheons/',{'order':'-deities'}).context['pantheon_list']
        self.assertEqual([row.deity_count for row in rows],[10,2,1,0])
        translated=self.client.get('/pt-br/deities/pantheons/',{'order':'name'})
        self.assertEqual(translated.context['pantheon_list'][0].pk,self.moon.pk)

    def test_pagination_preserves_criteria_and_filter_chips(self):
        for index in range(23):Pantheon.objects.create(name='Page %02d'%index,slug='page-%02d'%index)
        response=self.client.get('/deities/pantheons/',{'q':'Page','page_size':'20','page':'2','order':'-name','_filter':'1'})
        self.assertEqual(len(response.context['pantheon_list']),3)
        self.assertEqual(response.context['paginator'].count(),23)
        self.assertContains(response,'class="active-filters"')
        self.assertContains(response,'q=Page')
        self.assertContains(response,'order=-name')

    def test_source_columns_resolve_books_and_do_not_add_queries_per_row(self):
        with CaptureQueriesContext(connection) as first:
            response=self.client.get('/deities/',{'page_size':'100'})
        self.assertContains(response,self.b35.get_absolute_url())
        for index in range(12):
            deity=Deity.objects.create(name='Additional %02d'%index,slug='additional-%02d'%index,source_references=self.refs35)
            deity.pantheons.add(self.moon)
        with CaptureQueriesContext(connection) as second:
            self.client.get('/deities/',{'page_size':'100'})
        self.assertLessEqual(len(second),len(first)+1)
