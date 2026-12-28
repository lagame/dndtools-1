"""Visual state is transport only: real engine results must remain identical."""
import json
from pathlib import Path
from django.http import QueryDict
from django.test import SimpleTestCase
from dnd.test_tools_forge_ui import ForgeInterfaceTests
from dnd.tools.forge_visual_ui import visual_context


class VisualStateTests(SimpleTestCase):
    def state(self, query):
        return visual_context(QueryDict(query))

    def test_legacy_effect_migrates_to_single_array(self):
        value = self.state('visual_effect=fire')
        self.assertEqual(value['state']['effects'], ['fire'])

    def test_three_effects_and_zero_intensity(self):
        state = self.state('visual_effects=fire&visual_effects=ice&visual_effects=lightning&visual_intensity=0')['state']
        self.assertEqual(state['effects'], ['fire', 'ice', 'lightning'])
        self.assertEqual(state['intensity'], 0)

    def test_unknown_duplicate_excess_and_conflicting_effects_warn(self):
        for query in ('visual_effects=unknown', 'visual_effects=fire&visual_effects=fire',
                      'visual_effects=fire&visual_effects=ice&visual_effects=light&visual_effects=force',
                      'visual_effects=fire&visual_effect=ice'):
            with self.subTest(query=query):
                value = self.state(query)
                self.assertEqual(value['state']['effects'], [])
                self.assertTrue(value['warnings'])

    def test_duration_and_intensity_do_not_accept_arbitrary_values(self):
        for raw in ('-1', '151', 'nan', 'bad'):
            value = self.state('visual_duration=10&visual_intensity=' + raw)
            self.assertEqual(value['state']['duration'], 4)
            self.assertEqual(value['state']['intensity'], 100)
            self.assertTrue(value['warnings'])

    def test_finite_decimal_intensity_survives_saved_definition(self):
        self.assertEqual(self.state('visual_intensity=123.5')['state']['intensity'], 123.5)
        for value in ('NaN', 'Infinity', '-Infinity', '1e300'):
            self.assertTrue(self.state('visual_intensity=' + value)['warnings'])

    def test_saved_id_bounded_and_ascii(self):
        for value in ('-1', '0', '1e9', '１２', '9' * 5000):
            self.assertEqual(self.state('saved_id=' + value)['saved_id'], '')
        self.assertEqual(self.state('saved_id=123')['saved_id'], '123')
        self.assertEqual(self.state('saved_id=123&saved_revision=4')['saved_revision'], '4')
        self.assertEqual(self.state('saved_id=123&saved_revision=-1')['saved_revision'], '')

    def test_mode_step_and_pause_are_not_persisted_visual_values(self):
        value = self.state('mode=advanced&step=3&visual_paused=true')
        self.assertEqual((value['mode'], value['step']), ('advanced', 3))
        self.assertNotIn('paused', value['state'])

    def test_no_unavailable_tier_fabricated(self):
        value = self.state('visual_model=shield&visual_art_tier=greater')
        self.assertEqual(value['state']['art_tier'], 'base')
        self.assertTrue(value['warnings'])


class VisualRulesIsolationTests(ForgeInterfaceTests):
    def test_visual_changes_do_not_change_any_mechanical_result(self):
        base = self.data(equipment='longsword', enhancement=1)
        visual = self.data(equipment='longsword', enhancement=1, visual_model='shield',
                           visual_effects=['fire', 'ice', 'lightning'], visual_intensity=150)
        self.assertEqual(base['configuration'], visual['configuration'])
        self.assertEqual(base['result'], visual['result'])

    def test_invalid_visual_does_not_invalidate_valid_item(self):
        result = self.data(equipment='longsword', visual_effects=['not-a-rule'])
        self.assertTrue(result['valid'])

    def test_visual_bootstrap_has_no_large_example_catalog(self):
        result = self.data(equipment='longsword')
        self.assertEqual(len(result['visual_catalog']['families']), 14)
        self.assertTrue(all('examples' not in row for row in result['visual_catalog']['families']))

    def test_saved_definition_has_visual_metadata_separate_from_rules(self):
        response = self.request(equipment='longsword', export='json', visual_effect='fire')
        data = json.loads(response.content)
        self.assertEqual(data['visual']['effects'], ['fire'])
        self.assertNotIn('effects', data['configuration'])

    def test_my_dnd_is_explicit_review_post_and_no_local_storage(self):
        source = Path(__file__).resolve().parents[1]
        template = (source / 'templates/dnd/tools/forge_visual_panel.html').read_text(encoding='utf-8')
        script = (source / 'static/js/forge-visual-ui.js').read_text(encoding='utf-8')
        self.assertIn('action="/forum/app.php/my-dnd/forge/review" method="post"', template)
        self.assertIn('<textarea id="forge-interest-draft"', template)
        self.assertNotIn('localStorage', script)
        self.assertNotIn('.submit()', script)
