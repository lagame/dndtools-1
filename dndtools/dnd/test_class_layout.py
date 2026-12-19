from types import SimpleNamespace

from django import forms
from django.http import QueryDict
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.translation import override
from dnd.templatetags.catalog_ui import filter_chips


class ClassLayoutTests(SimpleTestCase):
    def context(self, prestige=False, **changes):
        values = dict(hit_die=6, alignment='Any Nonlawful', starting_gold='4d4 × 10', skill_points=6,
                      requirements_html='', required_bab=None, class_features='A class feature.',
                      class_features_html='', advancement_html='', class_skills=SimpleNamespace(all=lambda: []))
        values.update(changes)
        return {'character_class': SimpleNamespace(prestige=prestige),
                'character_class_variant': SimpleNamespace(**values)}

    def test_class_facts_are_one_definition_list_with_all_values(self):
        with override('en'):
            html = render_to_string('dnd/character_classes/class_facts.html', self.context())
        self.assertEqual(html.count('<dl '), 1)
        self.assertEqual(html.count('<dt>'), 4)
        for value in ('d6', 'Any Nonlawful', '4d4 × 10', '6 + Int'):
            self.assertIn(value, html)
        self.assertNotIn('<h4>', html)

    def test_absent_facts_do_not_create_an_empty_panel(self):
        html = render_to_string('dnd/character_classes/class_facts.html', self.context(
            hit_die=None, alignment='', starting_gold='', skill_points=None))
        self.assertNotIn('<dl', html)

    def test_prestige_alignment_is_only_a_requirement(self):
        for template in ('dnd/character_classes/character_class_variant_inner.html',
                         'dnd/mobile/character_classes/character_class_variant_inner.html'):
            with self.subTest(template=template), override('en'):
                html = render_to_string(template, self.context(prestige=True, alignment='Lawful Good'))
                self.assertIn('class-requirements', html)
                self.assertEqual(html.count('Lawful Good'), 1)
                self.assertIn('Requirements', html)
                self.assertIn('class-facts', html)

    def test_any_alignment_does_not_add_empty_prestige_requirements(self):
        for template in ('dnd/character_classes/character_class_variant_inner.html',
                         'dnd/mobile/character_classes/character_class_variant_inner.html'):
            html = render_to_string(template, self.context(prestige=True, alignment='Any'))
            self.assertNotIn('class-requirements', html)

    def test_requirement_links_and_rank_values_survive_in_both_templates(self):
        context = self.context(prestige=True, required_bab=5)
        for key, related in (('skills', 'skill'), ('feats', 'feat'), ('races', 'race')):
            target = SimpleNamespace(name='Required ' + related,
                                     get_absolute_url='/' + key + '/example/',
                                     get_absolute_url_mobile='/m/' + key + '/example/')
            context['required_' + key] = [SimpleNamespace(**{related: target}, ranks=8,
                extra='', text_before='', text_after='', remove_comma=False)]
        for prefix in ('', 'mobile/'):
            with self.subTest(prefix=prefix), override('en'):
                html = render_to_string('dnd/' + prefix + 'character_classes/character_class_variant_inner.html', context)
                self.assertIn('+5', html)
                self.assertIn('8 ranks', html)
                for key in ('skills', 'feats', 'races'):
                    path = ('/m/' if prefix else '/') + key + '/example/'
                    self.assertIn('href="' + path + '"', html)

    def test_portuguese_labels_and_escaping_are_preserved(self):
        with override('pt-br'):
            html = render_to_string('dnd/character_classes/class_facts.html', self.context(
                alignment='<script>invalid</script>'))
        self.assertIn('Dado de vida', html)
        self.assertIn('Pontos de perícia', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>', html)


class ClassFilterChipTests(SimpleTestCase):
    def test_boolean_chip_uses_the_visible_choice_label(self):
        class FilterForm(forms.Form):
            prestige = forms.NullBooleanField(label='Classe de prestígio')
        request = SimpleNamespace(GET=QueryDict('prestige=false'), path='/classes/')
        with override('pt-br'):
            chips = filter_chips({'request': request, 'spell_filter_form': FilterForm(request.GET)})
        self.assertEqual(chips[0]['label'], 'Classe de prestígio: Não')
        self.assertEqual(chips[0]['url'], '/classes/')

    def test_range_chips_keep_and_remove_each_bound_independently(self):
        from django_filters2.fields import RangeField
        class FilterForm(forms.Form):
            hit_die = RangeField(label='Dado de vida', required=False)
        form = FilterForm()
        for widget, label in zip(form.fields['hit_die'].widget.widgets, ('Mínimo', 'Máximo')):
            widget.attrs['aria-label'] = label
        request = SimpleNamespace(GET=QueryDict('hit_die_0=6&hit_die_1=10&page=3'), path='/classes/')
        chips = filter_chips({'request': request, 'spell_filter_form': form})
        self.assertEqual([c['label'] for c in chips], ['Mínimo: 6', 'Máximo: 10'])
        self.assertEqual(chips[0]['url'], '/classes/?hit_die_1=10')
        self.assertEqual(chips[1]['url'], '/classes/?hit_die_0=6')
