from django.test import SimpleTestCase
from dnd.tools.forge_visual_catalog import FAMILIES, visual_catalog


class VisualCatalogTests(SimpleTestCase):
    def test_every_explicit_link_has_an_audited_identity(self):
        from dnd.tools.forge_data import ABILITIES
        for _, _, _, _, identifiers in FAMILIES:
            for identifier in identifiers:
                self.assertIn(identifier, ABILITIES)
                self.assertTrue(ABILITIES[identifier]['sources'])

    def test_holy_is_not_automatically_positive_energy(self):
        result = visual_catalog({'abilities': ['149']})
        self.assertEqual(result['matches'], [])
        result = visual_catalog({'abilities': ['665']})
        self.assertEqual(result['matches'][0]['family'], 'positive')

    def test_psychokinetic_source_versions_remain_distinct(self):
        self.assertEqual(visual_catalog({'abilities': ['356']})['matches'], [])
        self.assertEqual(visual_catalog({'abilities': ['660']})['matches'][0]['family'], 'force')

    def test_resistance_is_not_labeled_attack_damage(self):
        matches = visual_catalog({'abilities': ['259']})['matches']
        fire = next(m for m in matches if m['family'] == 'fire')
        self.assertEqual(fire['role'], 'protection')
        self.assertFalse(fire['mechanical_effect_granted_by_visual'])

    def test_secondary_components_and_portuguese_links(self):
        matches = visual_catalog({'secondary': {'abilities': ['600']}}, 'pt-br')['matches']
        self.assertEqual(matches[0]['component'], 'secondary')
        self.assertTrue(matches[0]['url'].startswith('/pt-br/items/'))

    def test_energy_defense_is_labeled_defensive_not_weapon_damage(self):
        matches = visual_catalog({'abilities': ['55:fire']})['matches']
        self.assertEqual(matches[0]['family'], 'fire')
        self.assertEqual(matches[0]['role'], 'protection')

    def test_empty_cosmetic_configuration_has_no_claimed_mechanics(self):
        catalog = visual_catalog({})
        self.assertEqual(len(catalog['families']), 14)
        self.assertEqual(catalog['matches'], [])
