from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase
from django.utils.translation import override

from dnd.character_classes.filtering import ALIGNMENTS, alignment_options, selected_alignments
from dnd.filters import CharacterClassFilter
from dnd.models import (CharacterClass, CharacterClassVariant, DndEdition, Feat,
                        PublishedTranslation, Rulebook, Skill)


class AlignmentRestrictionTests(SimpleTestCase):
    def test_known_restrictions_are_compatibility_sets_not_keyword_matches(self):
        examples = {
            'Any': ALIGNMENTS, 'Lawful good': {'LG'}, 'Any nonlawful': {'NG','N','NE','CG','CN','CE'},
            'Any nongood': {'LN','LE','N','NE','CN','CE'},
            'Any neutral': {'NG','LN','N','CN','NE'}, 'One aspect must be Neutral': {'NG','LN','N','CN','NE'},
            'Neutral': {'N'}, 'Any but lawful good': ALIGNMENTS - {'LG'},
            'Any except neutral': ALIGNMENTS - {'N'},
            'Any nonevil and nonchaotic': {'LG','LN','NG','N'},
            'Any Nonchaotic, Nongood': {'LN','LE','N','NE'},
            'Lawful good or lawful neutral': {'LG','LN'},
            'Neutral good, lawful netural, neutral, chaotic neutral, or neutral evil': {'NG','LN','N','CN','NE'},
            'Any lawful, neutral good, or neutral evil': {'LG','LN','LE','NG','NE'},
            'Any good or true neutral': {'LG','NG','CG','N'},
            'Any good or chaotic': {'LG','NG','CG','CN','CE'},
            'Any evil (usually chaotic evil)': {'LE','NE','CE'},
            'Good. nonchaotic': {'LG','NG'},
        }
        for text, wanted in examples.items():
            with self.subTest(text=text):
                self.assertEqual(alignment_options(text), wanted)

    def test_unknown_and_dependent_restrictions_are_not_assumed_unrestricted(self):
        for text in ('', ' ', 'Within one step of deity.', 'Must match chosen deity',
                     'See legendary weapon entry.', 'The same alignment as the majority of the tribe.',
                     'Any evil (Black Robe), good (White Robe), or neutral (Red Robe).',
                     'Unrecognized restriction'):
            with self.subTest(text=text):
                self.assertIsNone(alignment_options(text))

    def test_axes_combine_or_within_and_across_and_handle_true_neutral(self):
        self.assertEqual(selected_alignments(['L','N'], ['G']), {'LG','NG'})
        self.assertEqual(selected_alignments(['N'], ['N']), {'N'})
        self.assertEqual(selected_alignments([], ['E']), {'LE','NE','CE'})


class ClassFilterOptionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='class-options-reviewer')
        e = DndEdition.objects.create(name='Options edition', slug='options-edition', system='DnD 3.5', core=False)
        cls.book = Rulebook.objects.create(name='Options book', slug='options-book', dnd_edition=e)
        cls.skill = Skill.objects.create(name='Use Magic Device', slug='use-magic-device-options', base_skill='CHA',
                                        trained_only=True, armor_check_penalty=False)
        PublishedTranslation.objects.create(resource='Skill', target_pk=cls.skill.pk, locale='pt-br',
            payload={'name':'Usar Instrumento Mágico'}, source_digest='names remain visible', author=cls.user, reviewer=cls.user)
        cls.feat = Feat.objects.create(name='Careful Attention', slug='careful-attention', rulebook=cls.book)
        PublishedTranslation.objects.create(resource='Feat', target_pk=cls.feat.pk, locale='pt-br',
            payload={'name':'Atenção Cuidadosa'}, source_digest='name', author=cls.user, reviewer=cls.user)
        Feat.objects.bulk_create([Feat(name='Lookup feat %02d' % n, slug='lookup-feat-%02d' % n, rulebook=cls.book) for n in range(45)])
        cls.variants = {}
        for name, alignment, die, points in [('Any','Any',6,6),('Paladin','Lawful good',10,2),
                                            ('Bard','Any nonlawful',6,6),('Conditional','Must match chosen deity',8,4),
                                            ('Unknown','',4,8)]:
            c = CharacterClass.objects.create(name='Option '+name, slug='option-'+name.lower(), prestige=False)
            cls.variants[name] = CharacterClassVariant.objects.create(character_class=c, rulebook=cls.book,
                                            alignment=alignment, hit_die=die, skill_points=points)

    def filter_ids(self, data):
        f = CharacterClassFilter(data, queryset=CharacterClassVariant.objects.all())
        self.assertTrue(f.form.is_valid(), f.form.errors)
        return set(f.qs.values_list('pk',flat=True))

    def test_alignment_matches_accepting_classes_and_unrestricted_classes(self):
        self.assertEqual(self.filter_ids({'alignment_order':['L'],'alignment_moral':['G']}),
                         {self.variants['Any'].pk,self.variants['Paladin'].pk})
        self.assertEqual(self.filter_ids({'alignment_order':['N'],'alignment_moral':['G']}),
                         {self.variants['Any'].pk,self.variants['Bard'].pk})

    def test_dependent_alignment_requires_explicit_inclusion(self):
        ids = self.filter_ids({'alignment_order':['L'],'alignment_moral':['G'],'include_unresolved_alignment':'on'})
        self.assertEqual(ids,{self.variants[key].pk for key in ('Any','Paladin','Conditional','Unknown')})

    def test_numeric_choices_and_alignment_combine(self):
        self.assertEqual(self.filter_ids({'hit_die_values':['6','10'],'skill_point_values':['2'],
                                         'alignment_order':['L'],'alignment_moral':['G']}),
                         {self.variants['Paladin'].pk})

    def test_skill_labels_follow_active_locale_but_keep_stable_ids(self):
        for locale, expected in [('en','Use Magic Device'),('pt-br','Usar Instrumento Mágico')]:
            with self.subTest(locale=locale), override(locale):
                f = CharacterClassFilter({},queryset=CharacterClassVariant.objects.all())
                self.assertEqual(dict(f.form.fields['class_skills'].choices)[str(self.skill.pk)],expected)

    def test_lookup_matches_both_languages_and_accents_and_localizes_labels(self):
        for term in ('atencao','Careful'):
            response=self.client.get('/pt-br/classes/filter-options/',{'kind':'feat','q':term})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['results'][0]['label'],'Atenção Cuidadosa')
        en=self.client.get('/classes/filter-options/',{'kind':'feat','q':'atencao'})
        self.assertEqual(en.json()['results'][0]['label'],'Careful Attention')

    def test_lookup_paginates_without_duplicates(self):
        ids=[]
        for number, count, more in [(1,20,True),(2,20,True),(3,5,False)]:
            data=self.client.get('/classes/filter-options/',{'kind':'feat','q':'Lookup feat','page':number}).json()
            self.assertEqual(len(data['results']),count)
            self.assertEqual(data['more'],more)
            ids.extend(row['id'] for row in data['results'])
        self.assertEqual(len(ids),len(set(ids)))

    def test_lookup_rejects_invalid_kind_page_and_short_query(self):
        self.assertEqual(self.client.get('/classes/filter-options/',{'kind':'user','q':'name'}).status_code,400)
        self.assertEqual(self.client.get('/classes/filter-options/',{'kind':'feat','q':'name','page':'bad'}).status_code,400)
        self.assertEqual(self.client.get('/classes/filter-options/',{'kind':'feat','q':'a'}).json()['results'],[])
        self.assertEqual(self.client.post('/classes/filter-options/',{'kind':'feat','q':'name'}).status_code,405)

    def test_book_choices_follow_the_active_language_without_changing_slugs(self):
        PublishedTranslation.objects.create(resource='Rulebook',target_pk=self.book.pk,locale='pt-br',
            payload={'name':'Livro de Opções'},source_digest='name',author=self.user,reviewer=self.user)
        with override('pt-br'):
            f=CharacterClassFilter({},queryset=CharacterClassVariant.objects.all())
            grouped=list(f.form.fields['rulebook__slug'].choices)
            self.assertIn((self.book.slug,'Livro de Opções'),grouped[1][1])
        with override('en'):
            f=CharacterClassFilter({},queryset=CharacterClassVariant.objects.all())
            grouped=list(f.form.fields['rulebook__slug'].choices)
            self.assertIn((self.book.slug,'Options book'),grouped[1][1])

    def test_initial_reference_widget_only_renders_selected_items(self):
        f=CharacterClassFilter({'required_feats__feat':[str(self.feat.pk)]},queryset=CharacterClassVariant.objects.all())
        html=render_to_string('dnd/character_classes/class_filter_fields.html',{'filter':f})
        self.assertIn('Careful Attention',html)
        self.assertNotIn('Lookup feat 00',html)
        self.assertNotIn('<option value="both">',html)

    def test_text_search_fallback_works_without_javascript(self):
        from dnd.models import CharacterClassVariantRequiresFeat
        CharacterClassVariantRequiresFeat.objects.create(character_class_variant=self.variants['Any'],feat=self.feat,remove_comma=False)
        self.assertEqual(self.filter_ids({'feat_query':'atencao'}),{self.variants['Any'].pk})
