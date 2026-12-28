"""Presentation/transport tests use the real pure engine and no database.

The single synthetic ability is test data, never shipped to the forge catalog.
"""
import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from django.http import QueryDict
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import path
from django.utils.translation import override as language_override

from dnd.tools import forge_views as views
from dnd.tools.forge_equipment import EQUIPMENT, MATERIALS

urlpatterns = [path('tools/forge/', views.forge_view, name='tools_forge')]
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates',
              'DIRS': [str(Path(__file__).resolve().parents[1] / 'templates')],
              'OPTIONS': {'libraries': {'tool_format': 'dnd.templatetags.tool_format', 'versioned_static': 'dnd.templatetags.versioned_static'}}}]


def catalog(locale):
    equipment = [dict(deepcopy(e), key=k, label=e['name_pt'] if locale == 'pt-br' else e['name']) for k, e in EQUIPMENT.items()]
    materials = [dict(deepcopy(e), key=k, label=e['name_pt'] if locale == 'pt-br' else e['name']) for k, e in MATERIALS.items()]
    # Proved mapping only inside this fixture; unrelated catalog IDs must reject.
    next(e for e in equipment if e['key'] == 'longsword')['catalog_ids'] = [999001]
    return equipment, materials, []


@override_settings(ROOT_URLCONF=__name__, TEMPLATES=TEMPLATES, SECRET_KEY='forge-ui-test-only',
                   STATIC_DIR=str(Path(__file__).resolve().parents[1] / 'static'), STATIC_URL='/static/')
class ForgeInterfaceTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.catalog_patch = patch.object(views, '_catalog', side_effect=catalog)
        self.catalog_patch.start()
        self.addCleanup(self.catalog_patch.stop)

    def request(self, **params):
        language = params.pop('_language', 'en')
        request = self.factory.get('/tools/forge/', params)
        request.LANGUAGE_CODE = language
        return views.forge_view(request)

    def data(self, **params):
        return json.loads(self.request(format='json', **params).content)

    def post(self, params):
        request = self.factory.post('/tools/forge/', params)
        request.LANGUAGE_CODE = 'en'
        return views.forge_view(request)

    def test_private_post_recalculates_and_exports_without_redirect(self):
        params = {'equipment': 'longsword', 'enhancement': '1', 'name': 'Private <script>', 'partial': '1',
                  'description': 'á' * 1800, 'visual_effects': ['fire', 'ice'],
                  'visual_intensity': '123.5', 'saved_id': '123', 'saved_revision': '4'}
        for export in ('', 'json', 'html'):
            with self.subTest(export=export):
                response = self.post(dict(params, **({'export': export} if export else {})))
                self.assertEqual(response.status_code, 200)
                self.assertNotIn('Location', response)
                self.assertIn('no-store', response['Cache-Control'])
                self.assertEqual(response['Referrer-Policy'], 'no-referrer')
                if export == 'json':
                    data = json.loads(response.content)
                    self.assertEqual(data['custom']['description'], params['description'])
                    self.assertEqual(data['custom']['name'], params['name'])
                    self.assertEqual(data['result']['prices']['market_gp'], '2315')
                    self.assertEqual(data['visual']['effects'], ['fire', 'ice'])
                else:
                    self.assertContains(response, 'Private &lt;script&gt;')

    def test_handoff_requires_bounded_ascii_identity_without_duplicate_fields(self):
        base = {'forge_query': 'equipment=longsword&name=Private&partial=1', 'saved_id': '123', 'saved_revision': '4'}
        self.assertEqual(self.post(base).status_code, 200)
        for key in ('saved_id', 'saved_revision'):
            for value in ('', '0', '-1', '2147483648', '１２', '²', '9' * 5000, ['1', '2']):
                with self.subTest(key=key, value=str(value)[:20]):
                    self.assertEqual(self.post(dict(base, **{key: value})).status_code, 400)
                    direct = dict(base, equipment='longsword', **{key: value})
                    direct.pop('forge_query')
                    self.assertEqual(self.post(direct).status_code, 400)
        for query in ('equipment=longsword&saved_id=456', 'equipment=longsword&visual_model=shield'):
            self.assertEqual(self.post(dict(base, forge_query=query)).status_code, 400)
        self.assertEqual(self.post(dict(base, forge_query=['equipment=longsword'] * 2)).status_code, 400)

    def test_post_transport_is_bounded_and_preserves_book_filters(self):
        response = self.post({'equipment': 'longsword', 'format': 'json', 'books': ['missing-book']})
        self.assertFalse(json.loads(response.content)['valid'])
        self.assertEqual(self.post({'description': 'x' * (views.MAX_HANDOFF_BODY + 1)}).status_code, 413)

    def test_real_engine_quote_has_components_and_budget(self):
        data = self.data(equipment='longsword', enhancement=1, budget=3000)
        self.assertTrue(data['valid'])
        self.assertEqual(data['result']['prices']['market_gp'], '2315')
        self.assertEqual(data['result']['budget']['remaining'], '685')
        self.assertIn('Primary component', data['html'])
        self.assertIn('315', data['html'])
        self.assertIn('2,000', data['html'])

    def test_portuguese_crafting_requirement_and_formula_are_localized(self):
        with language_override('pt-br'):
            data = self.data(equipment='longsword', enhancement=1, _language='pt-br')
        self.assertIn('Criar Armas e Armaduras Mágicas', data['html'])
        self.assertNotIn('Craft Magic Arms and Armor', data['html'])
        self.assertNotIn('equivalent_bonus', data['html'])

    def test_invalid_numeric_input_never_exports_price(self):
        data = self.data(equipment='longsword', enhancement='1.5')
        self.assertFalse(data['valid'])
        self.assertIsNone(data['result']['prices'])
        self.assertNotIn('data-forge-export', data['html'])
        self.assertEqual(self.request(equipment='longsword', enhancement='99', export='json').status_code, 400)

    def test_unknown_equipment_and_unknown_catalog_do_not_fall_back(self):
        data = self.data(equipment='invented')
        self.assertFalse(data['valid'])
        data = self.data(catalog_item='999002')
        self.assertEqual(data['configuration']['equipment_id'], '')
        self.assertIn('no verified forge configuration', data['html'])

    def test_catalog_prefill_requires_exact_unique_proven_mapping(self):
        data = self.data(catalog_item='999001')
        self.assertEqual(data['configuration']['equipment_id'], 'longsword')
        self.assertTrue(data['valid'])

    def test_ammunition_default_quantity_and_explicit_single(self):
        key = next(k for k, e in EQUIPMENT.items() if e.get('ammunition'))
        self.assertEqual(self.data(equipment=key)['configuration']['quantity'], 50)
        self.assertEqual(self.data(equipment=key, quantity=1)['configuration']['quantity'], 1)

    def test_comparison_signed_and_tamper_rejected(self):
        original = self.data(equipment='longsword', enhancement=1, name='First sword')
        second = self.data(equipment='longsword', enhancement=2, compare=original['quote_token'])
        self.assertIn('First sword', second['html'])
        self.assertIn('Pinned comparison', second['html'])
        tampered = self.data(equipment='longsword', compare=original['quote_token'] + 'x')
        self.assertIn('comparison could not be restored', tampered['html'])

    def test_custom_text_escaped_in_result_and_html_export(self):
        attack = '<img src=x onerror=alert(1)>'
        data = self.data(equipment='longsword', name=attack, description='<script>alert(2)</script>')
        self.assertNotIn('<img src=x', data['html'])
        self.assertIn('&lt;img', data['html'])
        response = self.request(equipment='longsword', name=attack, export='html')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('<img src=x', response.content.decode())
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')

    def test_json_export_is_structured_and_fixed_filename(self):
        response = self.request(equipment='longsword', name='../../file', export='json')
        data = json.loads(response.content)
        self.assertEqual(data['schema'], 'dndtools.forge.v1')
        self.assertEqual(data['configuration']['equipment_id'], 'longsword')
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="forge-item.json"')

    def test_shuriken_export_preserves_strength_damage(self):
        response = self.request(equipment='shuriken_5', enhancement=1, strength_mod=3, export='json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['result']['valid'])
        self.assertEqual(data['result']['statistics']['strength_damage'], 3)
        self.assertEqual(data['result']['statistics']['damage_modifier'], 4)

    def test_upgrade_retains_mundane_base_and_charges_increment(self):
        data = self.data(equipment='longsword', operation='upgrade', masterwork='yes', enhancement=2, existing_enhancement=1)
        self.assertTrue(data['valid'], data['result']['errors'])
        self.assertEqual(data['result']['prices']['upgrade_market_gp'], '6000')
        self.assertIn('Cost to improve your item', data['html'])

    def test_double_head_and_shield_have_separate_statistics(self):
        key = next(k for k, e in EQUIPMENT.items() if e.get('double'))
        data = self.data(equipment=key, double='yes', enhancement=1, secondary_enhancement=2)
        self.assertTrue(data['valid'], data['result']['errors'])
        self.assertEqual(len(data['result']['stat_groups']), 2)
        data = self.data(equipment='shield_heavy_steel', shield_attack='yes', shield_equipment='shield_heavy', shield_enhancement=1)
        self.assertTrue(data['valid'], data['result']['errors'])
        self.assertEqual(data['result']['stat_groups'][0]['label'], 'Shield weapon')

    def test_form_is_usable_without_js_and_has_unique_controls(self):
        response = self.request(equipment='longsword', partial='1')
        html = response.content.decode()
        self.assertIn('method="post"', html)
        self.assertIn('name="abilities"', html)
        self.assertNotIn('class="tool-actions"', html)
        self.assertIn('name="secondary_material"', html)

    def test_bab_separate_from_item_attack(self):
        data = self.data(equipment='longsword', enhancement=1, strength_mod=3, base_attack_bonus=5)
        self.assertEqual(data['result']['statistics']['attack_bonus'], 9)
        self.assertIn('Attack bonus including base attack bonus', data['html'])

    def test_thrown_mode_reaches_engine_without_recalculating_in_view(self):
        data = self.data(equipment='spear', enhancement=1, strength_mod=4, dex_mod=2,
                         base_attack_bonus=5, attack_mode='ranged')
        self.assertTrue(data['valid'], data['result']['errors'])
        self.assertEqual(data['configuration']['attack_mode'], 'ranged')
        self.assertEqual(data['result']['statistics']['ability_attack'], 2)
        self.assertEqual(data['result']['statistics']['strength_damage'], 4)
        self.assertFalse(self.data(equipment='spear', attack_mode='invented')['valid'])

    def test_unsafe_urls_blocked(self):
        for url in ('javascript:alert(1)', '//evil.example', '/\\evil', 'https://user:pass@example.com', 'https://[broken', '/x\ny'):
            self.assertEqual(views._safe_link(url), '')
        self.assertEqual(views._safe_link('/items/item--1/'), '/items/item--1/')

    def test_envelope_rejects_nan_and_overlong_abilities(self):
        _, _, budget, _, _, errors = views.parse_forge_params(QueryDict('budget=NaN&abilities=' + 'x' * 101))
        self.assertIsNone(budget)
        self.assertEqual(len(errors), 2)

    def test_allowed_books_and_manual_conditions_cannot_produce_a_price(self):
        base_catalog = catalog('en')
        ability = {'id': 'test-only', 'key': 'test-only', 'name': 'Test ability', 'label': 'Test ability',
                   'category': ['weapon'], 'bonus_equivalent': 1, 'fixed_gp': '0',
                   'price_mode': 'bonus', 'review_status': 'verified', 'restrictions': {},
                   'sources': [{'book_id': 1, 'book': 'Test source'}]}
        with patch.object(views, '_catalog', return_value=(*base_catalog[:2], [ability])):
            allowed = self.data(equipment='longsword', enhancement=1, abilities=['test-only'], books=['1', '6', "Player's Handbook v3.5"])
            self.assertTrue(allowed['valid'])
            denied = self.data(equipment='longsword', enhancement=1, abilities=['test-only'], books=['2'])
            self.assertFalse(denied['valid'])
            self.assertIsNone(denied['result']['prices'])
            ability['manual_conditions'] = ['A condition requiring a ruling.']
            manual = self.data(equipment='longsword', enhancement=1, abilities=['test-only'])
            self.assertFalse(manual['valid'])
            self.assertIn('Test ability', manual['html'])

    def test_catalog_material_does_not_invent_equipment(self):
        data = self.data(catalog_item='314')
        self.assertEqual(data['configuration']['material'], 'mithral')
        self.assertFalse(data['valid'])
        self.assertEqual(data['configuration']['equipment_id'], '')

    def test_nojs_double_and_shield_form_options_are_real_components(self):
        html = self.request(equipment='shield_heavy_steel', partial='1').content.decode()
        section = html.split('id="forge-shield-equipment"', 1)[1].split('</select>', 1)[0]
        self.assertIn('value="shield_heavy"', section)
        self.assertNotIn('value="longsword"', section)

    def test_armor_spikes_are_independent_and_preserve_existing_weapon(self):
        data = self.data(equipment='full_plate', enhancement=2, shield_attack='yes',
                         shield_equipment='spiked_armor', shield_enhancement=1)
        self.assertTrue(data['valid'], data['result']['errors'])
        self.assertIn('armor_spikes', data['configuration'])
        self.assertNotIn('shield_weapon', data['configuration'])
        self.assertEqual(data['result']['stat_groups'][0]['label'], 'Armor spikes')
        data = self.data(equipment='full_plate', operation='upgrade', enhancement=2, existing_enhancement=1,
                         shield_attack='yes', shield_equipment='spiked_armor', shield_enhancement=2,
                         existing_shield_enhancement=1)
        self.assertTrue(data['valid'], data['result']['errors'])
        self.assertEqual(data['configuration']['existing']['armor_spikes']['enhancement'], 1)
        wrong = self.data(equipment='full_plate', shield_attack='yes', shield_equipment='shield_heavy')
        self.assertFalse(wrong['valid'])
        self.assertIsNone(wrong['result']['prices'])


@override_settings(ROOT_URLCONF=__name__, TEMPLATES=TEMPLATES, SECRET_KEY='forge-ui-test-only',
                   STATIC_DIR=str(Path(__file__).resolve().parents[1] / 'static'), STATIC_URL='/static/')
class ForgeCatalogIntegrationTests(SimpleTestCase):
    """Real published-catalog IDs and the shipped pure rules data, no fixtures."""
    def quote(self, **params):
        request = RequestFactory().get('/tools/forge/', dict(format='json', **params))
        request.LANGUAGE_CODE = 'en'
        return json.loads(views.forge_view(request).content)

    def test_unholy_real_identity_has_requirements_and_canonical_link(self):
        data = self.quote(equipment='longsword', enhancement=1, abilities=['3'])
        self.assertTrue(data['valid'], data.get('result'))
        self.assertEqual(data['result']['prices']['market_gp'], '18315')
        self.assertIn('/items/dungeon-masters-guide-v35--4/unholy--3/', data['html'])
        self.assertIn('unholy blight', data['html'].lower())

    def test_synergy_requires_prior_ability_not_just_a_bonus(self):
        missing = self.quote(equipment='longsword', enhancement=1, abilities=['4'])
        self.assertFalse(missing['valid'])
        self.assertIsNone(missing['result']['prices'])
        complete = self.quote(equipment='longsword', enhancement=1, abilities=['3', '4'])
        self.assertTrue(complete['valid'], complete['result']['errors'])

    def test_real_catalog_parent_requires_variant_and_equipment(self):
        data = self.quote(catalog_item='334')
        self.assertEqual(data['configuration']['equipment_id'], '')
        self.assertEqual(data['configuration']['abilities'], [])
        self.assertFalse(data['valid'])
        equipment, materials, abilities = views._catalog('en')
        self.assertNotIn('334', {a['key'] for a in abilities})
        self.assertTrue(any(a.get('catalog_id') == 334 for a in abilities))

    def test_book_filter_rechecks_signed_comparison_and_materials(self):
        prior = self.quote(equipment='longsword', enhancement=1, abilities=['3'])
        only_phb = ['6', "Player's Handbook v3.5"]
        data = self.quote(equipment='longsword', enhancement=1, books=only_phb, compare=prior['quote_token'])
        self.assertTrue(data['valid'], data['result']['display_errors'])
        self.assertIn('outside the allowed sourcebooks: Unholy', data['html'])
        self.assertNotIn('18,315', data['html'])
        material = self.quote(equipment='longsword', material='adamantine', books=only_phb)
        self.assertFalse(material['valid'])
        self.assertIsNone(material['result']['prices'])
        self.assertIn('Adamantine', material['html'])

    def test_book_filter_rejects_equipment_source_not_only_abilities(self):
        data = self.quote(equipment='longsword', books=['73'])
        self.assertFalse(data['valid'])
        self.assertIn('outside the allowed sourcebooks: Longsword', data['html'])
