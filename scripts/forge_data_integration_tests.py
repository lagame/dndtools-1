"""Run against the real pure Forge engine and the shipped source-audited data."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'dndtools'))
from dnd.tools.forge import calculate_forge

class ForgeDataIntegrationTests(unittest.TestCase):
    def calc(self,item,abilities,**kwargs):
        return calculate_forge(dict(equipment_id=item,masterwork=True,enhancement=1,abilities=abilities,**kwargs))
    def test_flaming_cost(self):
        r=self.calc('longsword',['145']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['market_gp'],'8315')
    def test_keen_bludgeoning_rejected(self):self.assertFalse(self.calc('warhammer',['151'])['valid'])
    def test_keen_actual_critical(self):
        r=self.calc('longsword',['151']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['statistics']['critical'],'17-20/x2')
    def test_impact_actual_critical(self):
        r=self.calc('warhammer',['634']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['statistics']['critical'],'19-20/x3')
    def test_missing_synergy_rejected(self):self.assertFalse(self.calc('longsword',['579'])['valid'])
    def test_acid_burst_full_chain(self):
        r=self.calc('longsword',['600','579']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['magic_gp'],'18000')
    def test_burst_base_not_charged_twice(self):self.assertFalse(self.calc('longsword',['145','146'])['valid'])
    def test_full_plate_agility_chain(self):
        r=self.calc('full_plate',['6','8','7']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['market_gp'],'15150')
    def test_full_plate_greater_anchor_formula(self):
        r=self.calc('full_plate',['9','10']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['market_gp'],'10650')
    def test_pr_parent_cannot_be_selected(self):self.assertFalse(self.calc('full_plate',['334'])['valid'])
    def test_pr_selected_variant(self):
        r=self.calc('full_plate',['334:19']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['statistics']['power_resistance'],19)
    def test_energy_defense_wrong_prerequisite(self):
        self.assertFalse(self.calc('full_plate',['55:fire','source:dmg:energy-resistance:cold:10'])['valid'])
    def test_energy_defense_correct_prerequisite(self):
        r=self.calc('full_plate',['55:fire','source:dmg:energy-resistance:fire:10']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['market_gp'],'23650')
    def test_energy_surge_correct_variant(self):
        r=self.calc('longsword',['146','617:fire']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['magic_gp'],'32000')
    def test_energy_surge_wrong_variant(self):self.assertFalse(self.calc('longsword',['145','617:cold'])['valid'])
    def test_mic_and_xph_versions_do_not_stack(self):self.assertFalse(self.calc('longsword',['343','598'])['valid'])
    def test_included_base_is_preserved_when_upgraded(self):
        old={'equipment_id':'longsword','masterwork':True,'enhancement':1,'abilities':['145']}
        r=self.calc('longsword',['146'],existing=old);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['prices']['upgrade_market_gp'],'10000')
    def test_unrelated_ability_replacement_rejected(self):
        old={'equipment_id':'longsword','masterwork':True,'enhancement':1,'abilities':['145']}
        self.assertFalse(self.calc('longsword',['147'],existing=old)['valid'])
    def test_throwing_creates_eligible_ranged_use(self):
        r=self.calc('longsword',['163','154']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['statistics']['range_ft'],20)
    def test_plain_sword_cannot_take_distance(self):self.assertFalse(self.calc('longsword',['154'])['valid'])
    def test_native_thrown_weapon_distance(self):
        r=self.calc('dagger',['154']);self.assertTrue(r['valid'],r['errors']);self.assertEqual(r['statistics']['range_ft'],20)

if __name__=='__main__':unittest.main(verbosity=2)
