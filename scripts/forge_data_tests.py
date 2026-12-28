"""Regression checks for the source audit, not a substitute for PDF review."""
import copy
import json
import sys
import unittest
from pathlib import Path
from forge_validate_data import validate

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'dndtools/dnd/tools/forge_data'
D=json.loads((BASE/'abilities.json').read_text(encoding='utf8'))
A=D['abilities']
S=json.loads((BASE/'catalog_snapshot.json').read_text(encoding='utf8'))

class ForgeDataTests(unittest.TestCase):
    def test_complete_catalogue(self):self.assertEqual(validate(D,S),[])
    def test_all_263_original_ids_present(self):self.assertEqual(len([a for k,a in A.items() if k==str(a.get('catalog_id'))]),263)
    def test_missing_entry_fails(self):
        d=copy.deepcopy(D);del d['abilities']['3'];self.assertTrue(validate(d,S))
    def test_zero_price_fails(self):
        d=copy.deepcopy(D);d['abilities']['3'].update(bonus_equivalent=0,fixed_gp='0');self.assertTrue(validate(d,S))
    def test_cycle_fails(self):
        d=copy.deepcopy(D);d['abilities']['6']['requires_abilities']=['7'];self.assertTrue(validate(d,S))
    def test_dangling_prerequisite_fails(self):
        d=copy.deepcopy(D);d['abilities']['3']['requires_abilities']=['absent'];self.assertTrue(validate(d,S))
    def test_power_resistance_no_default(self):
        self.assertFalse(A['334']['selectable'])
        self.assertEqual([A[f'334:{p}']['bonus_equivalent'] for p in [13,15,17,19]],[2,3,4,5])
    def test_agility_prices_are_incremental(self):self.assertEqual(sum(int(A[i]['fixed_gp']) for i in ['6','8','7']),12500)
    def test_agility_chain_preserved(self):self.assertEqual(A['7']['requires_abilities'],['8']);self.assertEqual(A['8']['requires_abilities'],['6'])
    def test_greater_anchoring_is_additional_one(self):self.assertEqual(A['10']['bonus_equivalent'],1);self.assertEqual(A['10']['synergy_replaces'],['9'])
    def test_acid_burst_missing_catalog_fk_recovered(self):self.assertEqual(A['579']['requires_abilities'],['600'])
    def test_soulbreaker_differs_by_source(self):self.assertEqual(A['358']['bonus_equivalent'],3);self.assertEqual(A['676']['requires_abilities'],['618']);self.assertEqual(A['676']['bonus_equivalent'],1)
    def test_versions_cannot_stack(self):self.assertIn('676',A['358']['excludes']);self.assertIn('358',A['676']['excludes'])
    def test_psychic_xph_price_not_next_paragraph(self):self.assertEqual(A['355']['fixed_gp'],'35000');self.assertEqual(A['355']['bonus_equivalent'],0)
    def test_caster_level_not_general_prerequisite(self):self.assertIsNone(A['145']['creation_requirements']['minimum_creator_level'])
    def test_explicit_caster_requirement(self):self.assertEqual(A['161']['creation_requirements']['minimum_creator_level'],12)
    def test_psionic_level_has_own_rule(self):self.assertEqual(A['343']['creation_requirements']['minimum_creator_level'],10)
    def test_sacred_boe_level_corrected(self):self.assertEqual(A['39']['caster_level'],8)
    def test_burst_not_double_charged(self):self.assertEqual(A['146']['bonus_equivalent'],2);self.assertEqual(A['146']['requires_abilities'],[]);self.assertIn('145',A['146']['excludes'])
    def test_energy_surge_typed_prerequisites(self):self.assertEqual(A['617:fire']['requires_any_abilities'],['145','146']);self.assertNotIn('147',A['617:fire']['requires_any_abilities'])
    def test_energy_defense_has_real_resistance_choices(self):
        choices=A['55:fire']['requires_any_abilities'];self.assertEqual(len(choices),3)
        self.assertEqual([A[i]['fixed_gp'] for i in choices],['18000','42000','66000'])
        self.assertTrue(all(A[i]['catalog_id'] is None for i in choices))
    def test_bows_are_not_crossbows(self):
        a=next(v for v in A.values() if v['name']=='Arcane Might');self.assertEqual(a['restrictions']['weapon_families'],['bow'])
    def test_changeling_only_spears(self):
        a=next(v for v in A.values() if v['name']=='Changeling');self.assertEqual(a['restrictions']['weapon_families'],['spear','shortspear','longspear'])
    def test_ranged_shield_excludes_tower(self):self.assertTrue(A['337']['restrictions']['excludes_tower_shield'])
    def test_keen_damage_types(self):self.assertEqual(A['151']['restrictions']['damage_types'],['piercing','slashing'])
    def test_impact_is_not_impaling(self):self.assertEqual(A['634']['effects']['critical_threat_multiplier'],2);self.assertNotIn('critical_threat_multiplier',A['635']['effects'])
    def test_magebane_exemption_is_per_property(self):self.assertTrue(A['641']['effects']['cold_iron_surcharge_exempt_ability']);self.assertNotIn('waives_cold_iron_magic_surcharge',A['641']['effects'])
    def test_roaring_thundering_incompatible(self):self.assertIn('162',A['48']['excludes']);self.assertIn('48',A['162']['excludes'])
    def test_mic_page_correction(self):self.assertEqual(A['579']['sources'][0]['page'],28)
    def test_balance_requires_normal_feat(self):self.assertEqual(A['14']['creation_requirements']['source_feats'],['Craft Magic Arms and Armor'])
    def test_all_originals_bound_to_visual_page_hashes(self):
        for k,a in A.items():
            if k==str(a.get('catalog_id')):self.assertTrue(a['sources'][0]['visual_evidence'],k)
    def test_plain_descriptions_have_no_html(self):
        for a in A.values():self.assertNotIn('<a ',a['description_plain'])
    def test_loader_has_no_django_dependency_and_copies(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('standalone_forge_data',BASE/'__init__.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        get_abilities=module.get_abilities
        x=get_abilities();x['3']['fixed_gp']='1';self.assertEqual(get_abilities()['3']['fixed_gp'],'0')

if __name__=='__main__':unittest.main(verbosity=2)
