"""Rule examples and adversarial configurations for the pure Forge calculator."""
import json
from copy import deepcopy
from decimal import Decimal
from unittest import TestCase
from dnd.tools.forge import calculate_forge, compatible_abilities, catalog_configuration
from dnd.tools.forge_equipment import EQUIPMENT, MATERIALS, DAMAGE_BY_SIZE


def ability(key, bonus=0, fixed='0', category=None, **extra):
    return dict(id=key,name=key,category=category or ['weapon'],bonus_equivalent=bonus,
                fixed_gp=fixed,review_status='verified',price_mode='bonus' if bonus else 'fixed',**extra)


ABILITIES={
 'flaming':ability('flaming',1),
 'keen':ability('keen',1,restrictions={'damage_types':['piercing','slashing']},effects=['double_threat_range']),
 'fixed':ability('fixed',fixed='5000'),
 'greater':ability('greater',2,requires_abilities=['flaming']),
 'vorpal':ability('vorpal',5,restrictions={'melee':True,'damage_types':['slashing']}),
 'shadow':ability('shadow',fixed='3750',category=['armor']),
 'uncertain':ability('uncertain',1,manual_conditions=['requires a ruling']),
}


class ForgeRulesTests(TestCase):
    def test_crafting_feat_level_is_not_just_three_times_enhancement(self):
        mundane = calculate_forge({'equipment_id': 'longsword'})
        self.assertEqual(mundane['requirements']['caster_level'], 0)
        magic = calculate_forge({'equipment_id': 'longsword', 'enhancement': 1})
        self.assertEqual(magic['requirements']['caster_level'], 5)
        stronger = calculate_forge({'equipment_id': 'longsword', 'enhancement': 3})
        self.assertEqual(stronger['requirements']['caster_level'], 9)
        psionic = calculate_forge(
            {'equipment_id': 'longsword', 'enhancement': 1, 'abilities': ['psi']},
            {'psi': ability('psi', 1, level_kind='manifester')})
        self.assertEqual(psionic['requirements']['manifester_level'], 5)
        self.assertEqual(psionic['requirements']['caster_level'], 0)

    def quote(self,**config):
        return calculate_forge(dict(equipment_id='longsword',**config),ABILITIES)

    def test_official_flaming_longsword(self):
        r=self.quote(enhancement=1,abilities=['flaming'])
        self.assertTrue(r['valid'],r['errors'])
        p=r['prices'];self.assertEqual((p['market_gp'],p['craft_gp'],p['craft_xp'],p['craft_days']),('8315','4315','320',8))

    def test_cold_iron_faq_market_not_xp(self):
        p=self.quote(enhancement=2,material='cold_iron')['prices']
        self.assertEqual((p['market_gp'],p['craft_gp'],p['craft_xp'],p['craft_days']),('10330','6330','320',8))

    def test_cold_iron_upgrade_charges_again(self):
        r=self.quote(enhancement=2,material='cold_iron',existing={'enhancement':1,'masterwork':True})
        self.assertTrue(r['valid'],r['errors'])
        p=r['prices'];self.assertEqual((p['upgrade_market_gp'],p['upgrade_craft_gp'],p['upgrade_xp'],p['upgrade_days']),('8000','5000','240',6))

    def test_noop_upgrade_no_cold_iron_fee(self):
        p=self.quote(enhancement=1,material='cold_iron',existing={'enhancement':1,'masterwork':True})['prices']
        self.assertEqual(p['upgrade_market_gp'],'0')

    def test_masterwork_does_not_stack(self):
        mundane=self.quote(masterwork=True)['statistics']
        magic=self.quote(masterwork=True,enhancement=2)['statistics']
        self.assertEqual((mundane['enhancement_attack'],mundane['enhancement_damage']),(1,0))
        self.assertEqual((magic['enhancement_attack'],magic['enhancement_damage']),(2,2))

    def test_fixed_abilities_not_bonus_or_one_point_five(self):
        p=self.quote(enhancement=1,abilities=['fixed','flaming'])['prices']
        self.assertEqual(p['market_gp'],'13315')

    def test_limits_actual_and_equivalent(self):
        self.assertFalse(self.quote(enhancement=6)['valid'])
        self.assertTrue(self.quote(enhancement=5,abilities=['vorpal'])['valid'])
        self.assertFalse(self.quote(enhancement=5,abilities=['vorpal','flaming'])['valid'])

    def test_no_ability_without_real_one(self):
        for config in ({'masterwork':True,'abilities':['flaming']},{'abilities':['fixed']}):
            self.assertIsNone(self.quote(**config)['prices'])

    def test_synergy_requires_prerequisite(self):
        self.assertFalse(self.quote(enhancement=1,abilities=['greater'])['valid'])
        self.assertTrue(self.quote(enhancement=1,abilities=['flaming','greater'])['valid'])

    def test_duplicate_and_manual_no_price(self):
        for abilities in (['flaming','flaming'],['unknown'],['uncertain']):
            self.assertIsNone(self.quote(enhancement=1,abilities=abilities)['prices'])

    def test_compatibility_filter_same_as_calculation(self):
        c=compatible_abilities({'equipment_id':'mace_heavy'},ABILITIES)
        self.assertEqual(c['keen']['status'],'incompatible')
        self.assertEqual(c['uncertain']['status'],'manual_review')
        self.assertEqual(c['flaming']['status'],'compatible')

    def test_mithral_full_plate_includes_masterwork(self):
        r=calculate_forge({'equipment_id':'full_plate','material':'mithral'},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'10500')
        s=r['statistics'];self.assertEqual((s['weight_lb'],s['max_dex'],s['armor_check_penalty'],s['arcane_failure']),('25',3,-3,25))
        self.assertEqual((s['effective_category'],s['proficiency_category']),('medium','heavy'))

    def test_darkwood_shield_total_reduction_two(self):
        r=calculate_forge({'equipment_id':'shield_heavy_wooden','material':'darkwood'},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'257')
        self.assertEqual(r['statistics']['armor_check_penalty'],0)
        self.assertEqual(r['statistics']['weight_lb'],'5')

    def test_dragonhide_double_masterwork_price(self):
        r=calculate_forge({'equipment_id':'full_plate','material':'dragonhide'},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'3300')
        self.assertTrue(r['statistics']['druid_compatible'])
        self.assertFalse(calculate_forge({'equipment_id':'chainmail','material':'dragonhide'},ABILITIES)['valid'])

    def test_adamantine_different_shapes(self):
        r=calculate_forge({'equipment_id':'breastplate','material':'adamantine'},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'10200')
        self.assertEqual(r['statistics']['damage_reduction'],'2/-')
        self.assertFalse(calculate_forge({'equipment_id':'quarterstaff','material':'adamantine'},ABILITIES)['valid'])

    def test_silver_minus_one_and_no_extra_masterwork(self):
        r=self.quote(material='alchemical_silver',strength_mod=2)
        self.assertEqual(r['prices']['market_gp'],'105')
        self.assertEqual(r['statistics']['damage_modifier'],1)

    def test_mithral_does_not_change_weapon_handedness(self):
        r=self.quote(material='mithral')
        self.assertEqual(r['statistics']['handedness'],'one_handed')
        self.assertEqual(r['prices']['market_gp'],'2015')
        self.assertFalse(calculate_forge({'equipment_id':'scythe','material':'mithral'},ABILITIES)['valid'])

    def test_ammunition_per_unit_not_per_pack(self):
        r=calculate_forge({'equipment_id':'arrows_20','enhancement':1,'quantity':50},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'2302.5')
        self.assertEqual(r['statistics']['total_weight_lb'],'7.5')
        one=calculate_forge({'equipment_id':'arrows_20','enhancement':1,'quantity':1},ABILITIES)
        self.assertEqual(one['prices']['market_gp'],'46.05')

    def test_shuriken_is_ammunition(self):
        r=calculate_forge({'equipment_id':'shuriken_5','enhancement':1,'quantity':5},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'231')
        self.assertEqual(r['statistics']['total_weight_lb'],'0.5')

    def test_thrown_shuriken_add_strength_without_changing_ammunition_cost(self):
        for strength in (-2, 0, 3):
            with self.subTest(strength=strength):
                r=calculate_forge({'equipment_id':'shuriken_5','enhancement':1,'quantity':5,
                                   'strength_mod':strength,'dex_mod':2,'base_attack_bonus':4},ABILITIES)
                self.assertTrue(r['valid'],r['errors'])
                self.assertEqual(r['statistics']['strength_damage'],strength)
                self.assertEqual(r['statistics']['damage_modifier'],strength+1)
                self.assertEqual(r['statistics']['attack_bonus'],7)
                self.assertEqual(r['prices']['market_gp'],'231')

    def test_launcher_ammunition_still_requires_launcher_for_strength_damage(self):
        r=calculate_forge({'equipment_id':'arrows_20','enhancement':1,'strength_mod':3},ABILITIES)
        self.assertIsNone(r['statistics']['strength_damage'])
        self.assertNotIn('damage_modifier',r['statistics'])

    def test_double_heads_independent(self):
        r=calculate_forge({'equipment_id':'quarterstaff','enhancement':1,'secondary':{'enhancement':2}},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'10600')
        self.assertEqual(r['prices']['craft_days'],10)
        self.assertEqual([x['actual_bonus'] for x in r['statistics']['heads']],[1,2])

    def test_one_magic_head_still_needs_masterwork_double_weapon(self):
        r=calculate_forge({'equipment_id':'quarterstaff','enhancement':1},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'2600')
        self.assertEqual([x['enhancement_attack'] for x in r['statistics']['heads']],[1,1])
        self.assertEqual([x['enhancement_damage'] for x in r['statistics']['heads']],[1,0])

    def test_double_cold_iron_one_head_base_half(self):
        r=calculate_forge({'equipment_id':'sword_two_bladed','material':'cold_iron','secondary':{'material':'standard'}},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'150')

    def test_shield_weapon_separate_enhancement(self):
        r=calculate_forge({'equipment_id':'shield_heavy_steel','enhancement':2,'shield_weapon':{'enhancement':1}},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'6170')
        self.assertEqual(r['statistics']['total_armor_bonus'],4)
        self.assertEqual(r['statistics']['shield_weapon']['enhancement_damage'],1)
        self.assertEqual(r['statistics']['total_weight_lb'],'15')

    def test_tower_shield_cannot_bash(self):
        self.assertFalse(calculate_forge({'equipment_id':'shield_tower','shield_weapon':{'enhancement':1}},ABILITIES)['valid'])

    def test_masterwork_shield_does_not_give_attack_bonus(self):
        r=calculate_forge({'equipment_id':'shield_heavy_steel','masterwork':True,'shield_weapon':{'masterwork':True}},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'170')
        self.assertEqual(r['statistics']['shield_weapon']['enhancement_attack'],0)

    def test_only_weapon_side_still_requires_masterwork_shield(self):
        r=calculate_forge({'equipment_id':'shield_heavy_steel','masterwork':False,'shield_weapon':{'enhancement':1}},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'2170')
        self.assertEqual(r['statistics']['armor_check_penalty'],-1)

    def test_armor_spikes_independent(self):
        r=calculate_forge({'equipment_id':'full_plate','enhancement':2,'armor_spikes':{'enhancement':1}},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'8000')
        self.assertEqual(r['statistics']['armor_spikes']['enhancement_damage'],1)
        self.assertEqual(r['statistics']['total_armor_bonus'],10)

    def test_composite_strength_rating_and_shortfall(self):
        r=calculate_forge({'equipment_id':'longbow_composite','composite_strength':3,'strength_mod':2,'dex_mod':4,'base_attack_bonus':6},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'400')
        self.assertEqual(r['statistics']['strength_damage'],2)
        self.assertEqual(r['statistics']['attack_bonus'],8)
        r=calculate_forge({'equipment_id':'longbow_composite','composite_strength':3,'strength_mod':5},ABILITIES)
        self.assertEqual(r['statistics']['strength_damage'],3)

    def test_normal_bow_no_positive_strength(self):
        r=calculate_forge({'equipment_id':'longbow','strength_mod':4},ABILITIES)
        self.assertEqual(r['statistics']['strength_damage'],0)

    def test_size_damage_and_price_large(self):
        r=self.quote(size='L')
        self.assertEqual((r['statistics']['damage'],r['statistics']['weight_lb'],r['prices']['market_gp']),('2d6','8','30'))
        r=self.quote(size='S');self.assertEqual((r['statistics']['damage'],r['prices']['market_gp']),('1d6','15'))

    def test_unusual_armor_size_has_explicit_rule(self):
        r=calculate_forge({'equipment_id':'full_plate','size':'H','nonhumanoid':True},ABILITIES)
        self.assertEqual((r['prices']['market_gp'],r['statistics']['weight_lb']),('12000','250'))
        r=calculate_forge({'equipment_id':'full_plate','size':'T'},ABILITIES)
        self.assertEqual(r['statistics']['armor_bonus'],4)

    def test_unknown_weapon_size_cost_no_fake_price(self):
        r=self.quote(size='H');self.assertIsNone(r['prices']);self.assertEqual(r['statistics']['damage'],'3d6')

    def test_upgrade_uses_difference(self):
        r=self.quote(enhancement=1,abilities=['flaming'],existing={'enhancement':1,'masterwork':True})
        self.assertEqual(r['prices']['upgrade_market_gp'],'6000')
        self.assertEqual(r['prices']['upgrade_craft_gp'],'3000')

    def test_cannot_upgrade_non_masterwork(self):
        self.assertIsNone(self.quote(enhancement=1,existing={'enhancement':0,'masterwork':False})['prices'])

    def test_cannot_change_physical_base_or_remove_ability(self):
        self.assertIsNone(self.quote(enhancement=2,existing={'enhancement':1,'material':'mithral'})['prices'])
        self.assertIsNone(self.quote(enhancement=2,existing={'enhancement':1,'abilities':['flaming']})['prices'])

    def test_inputs_immutable_and_json_serializable(self):
        cfg={'equipment_id':'longsword','enhancement':1,'abilities':['flaming']};old=deepcopy(cfg)
        data=deepcopy(ABILITIES);r=calculate_forge(cfg,ABILITIES)
        self.assertEqual(cfg,old);self.assertEqual(data,ABILITIES);json.dumps(r)

    def test_malformed_requests_fail_closed(self):
        for config in [None,{}, {'equipment_id':'not_an_item'}, {'equipment_id':'longsword','enhancement':True},
                       {'equipment_id':'longsword','enhancement':-1}, {'equipment_id':'longsword','abilities':'flaming'},
                       {'equipment_id':'longsword','quantity':2}, {'equipment_id':'longsword','material':['mithral','adamantine']}]:
            r=calculate_forge(config,ABILITIES);self.assertFalse(r['valid']);self.assertIsNone(r['prices'])

    def test_core_catalog_integrity(self):
        self.assertEqual(len(DAMAGE_BY_SIZE),9)
        for key,item in EQUIPMENT.items():
            self.assertEqual(key,item['id']);self.assertTrue(item['name_pt']);self.assertTrue(item['sources'])
            self.assertGreaterEqual(Decimal(item['base_gp']),0)
            self.assertGreaterEqual(Decimal(item['weight_lb']),0)
        self.assertEqual(set(MATERIALS),{'standard','adamantine','cold_iron','darkwood','dragonhide','mithral','alchemical_silver'})

    def test_special_material_catalog_identity_is_not_default_weapon(self):
        self.assertEqual(catalog_configuration(314),{'status':'needs_equipment','config':{'material':'mithral'}})
        self.assertEqual(catalog_configuration(2114)['config']['equipment_id'],'longsword')
        self.assertEqual(catalog_configuration(2084)['reason'],'edition_30_requires_conversion')
        self.assertEqual(catalog_configuration(999999)['status'],'unknown')

    def test_published_thistledown_not_charged_masterwork_twice(self):
        r=calculate_forge({'equipment_id':'thistledown_padded','enhancement':1},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'1405')
        self.assertEqual((r['statistics']['max_dex'],r['statistics']['arcane_failure']),(10,0))
        self.assertIsNone(calculate_forge({'equipment_id':'thistledown_padded','material':'mithral'},ABILITIES)['prices'])

    def test_githcraft_separate_from_material(self):
        r=calculate_forge({'equipment_id':'full_plate','material':'mithral','craft_template':'githcraft'},ABILITIES)
        self.assertEqual(r['prices']['market_gp'],'11100')
        self.assertEqual(r['statistics']['arcane_failure'],20)
        self.assertEqual(r['statistics']['concentration_bonus'],1)
        self.assertIn('Githyanki creator',r['requirements']['other'])

    def test_githcraft_affinity_changes_only_craft_gp(self):
        data={'332':ability('332',fixed='24000',category=['armor'])}
        r=calculate_forge({'equipment_id':'full_plate','craft_template':'githcraft','enhancement':1,'abilities':['332']},data)
        self.assertEqual(r['prices']['market_gp'],'27250')
        self.assertEqual(r['prices']['craft_gp'],'13550')
        self.assertEqual(r['prices']['craft_xp'],'1000')
        self.assertEqual(r['prices']['craft_days'],25)

    def test_explicit_supplement_damage_override(self):
        r=calculate_forge({'equipment_id':'pincer_staff','size':'L'},ABILITIES)
        self.assertEqual(r['statistics']['damage'],'2d6')
        self.assertEqual(DAMAGE_BY_SIZE['1d10']['L'],'2d8')

    def test_synergy_costs_accumulate_effects_replace(self):
        data={'a':ability('a',1,effects=['resistance_5']),
              'b':ability('b',1,requires_abilities=['a'],synergy_replaces=['a'],effects=['resistance_10'])}
        r=calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['a','b']},data)
        self.assertEqual(r['prices']['magic_gp'],'18000')
        self.assertEqual(r['statistics']['ability_effects'],['resistance_10'])

    def test_nominal_caster_level_not_creation_requirement(self):
        data={'a':ability('a',1,caster_level=18,creation_requirements={'minimum_caster_level':7,'spells':['x']})}
        r=calculate_forge({'equipment_id':'longsword','enhancement':2,'abilities':['a']},data)
        self.assertEqual((r['requirements']['caster_level'],r['requirements']['listed_caster_level']),(7,18))

    def test_shield_weapon_requirements_not_lost(self):
        data={'a':ability('a',1,creation_requirements={'minimum_caster_level':9,'spells':['x']})}
        r=calculate_forge({'equipment_id':'shield_heavy_steel','shield_weapon':{'enhancement':1,'abilities':['a']}},data)
        self.assertEqual(r['requirements']['caster_level'],9)
        self.assertEqual(r['requirements']['spells'],['x'])

    def test_shield_upgrade_cannot_replace_equal_price_ability(self):
        data={'a':ability('a',1),'b':ability('b',1)}
        cfg={'equipment_id':'shield_heavy_steel','shield_weapon':{'enhancement':1,'abilities':['b']},
             'existing':{'shield_weapon':{'enhancement':1,'abilities':['a']}}}
        self.assertIsNone(calculate_forge(cfg,data)['prices'])

    def test_malformed_nested_material_does_not_crash(self):
        r=calculate_forge({'equipment_id':'quarterstaff','secondary':{'material':[]}},ABILITIES)
        self.assertFalse(r['valid']);self.assertIsNone(r['prices'])

    def test_partial_ammunition_xp_rounds_down(self):
        r=calculate_forge({'equipment_id':'arrows_20','quantity':1,'enhancement':1},ABILITIES)
        self.assertEqual((r['prices']['craft_xp'],r['prices']['craft_xp_exact']),('1','1.6'))

    def test_new_constraint_vocabulary(self):
        data={'bow':ability('bow',1,restrictions={'weapon_families':['bow']}),
              'light':ability('light',1,category=['armor'],restrictions={'armor_weights':['light']})}
        self.assertTrue(calculate_forge({'equipment_id':'shortbow','enhancement':1,'abilities':['bow']},data)['valid'])
        self.assertFalse(calculate_forge({'equipment_id':'crossbow_light','enhancement':1,'abilities':['bow']},data)['valid'])
        self.assertTrue(calculate_forge({'equipment_id':'breastplate','material':'mithral','enhancement':1,'abilities':['light']},data)['valid'])

    def test_no_damage_is_not_turned_into_damage_by_plus_one(self):
        r=calculate_forge({'equipment_id':'net','enhancement':1,'strength_mod':4},ABILITIES)
        self.assertEqual(r['statistics']['enhancement_damage'],0)
        self.assertIsNone(r['statistics']['damage_modifier'])

    def test_each_head_has_its_own_damage_type(self):
        r=calculate_forge({'equipment_id':'hammer_gnome_hooked','enhancement':1,'abilities':['keen']},ABILITIES)
        self.assertFalse(r['valid'])
        r=calculate_forge({'equipment_id':'hammer_gnome_hooked','secondary':{'enhancement':1,'abilities':['keen']}},ABILITIES)
        self.assertTrue(r['valid'],r['errors'])
        self.assertEqual(r['statistics']['heads'][1]['critical'],'19-20/x4')

    def test_real_keen_and_speed_effect_schema(self):
        data={'keen':ability('keen',1,effects={'critical_threat_multiplier':2}),
              'speed':ability('speed',3,effects={'extra_attack_full_attack':1})}
        r=calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['keen','speed']},data)
        self.assertEqual(r['statistics']['critical'],'17-20/x2')
        self.assertEqual(r['statistics']['extra_attack_full_attack'],1)

    def test_psionic_requirement_uses_manifester_level(self):
        data={'pr':ability('pr',2,category=['armor'],level_kind='manifester',caster_level=9,
                           creation_requirements={'minimum_creator_level':9,'text':'Craft Psionic Arms and Armor, power resistance'},
                           effects={'power_resistance':13})}
        r=calculate_forge({'equipment_id':'full_plate','enhancement':1,'abilities':['pr']},data)
        self.assertEqual(r['requirements']['manifester_level'],9)
        self.assertEqual(r['requirements']['caster_level'],0)
        self.assertEqual(r['statistics']['power_resistance'],13)

    def test_any_of_synergy_prerequisite(self):
        data={'a':ability('a',1),'b':ability('b',1),'c':ability('c',1,requires_any_abilities=['a','b'])}
        self.assertFalse(calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['c']},data)['valid'])
        self.assertTrue(calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['b','c']},data)['valid'])

    def test_magebane_exempts_only_the_added_property(self):
        data={'magebane':ability('magebane',1,effects={'cold_iron_surcharge_exempt_ability':True})}
        cfg={'equipment_id':'longsword','material':'cold_iron','enhancement':1,'abilities':['magebane'],
             'existing':{'enhancement':1,'masterwork':True}}
        r=calculate_forge(cfg,data)
        self.assertEqual(r['prices']['upgrade_market_gp'],'6000')
        self.assertEqual(r['prices']['upgrade_craft_gp'],'3000')
        cfg['enhancement']=2
        r=calculate_forge(cfg,data)
        self.assertEqual(r['prices']['upgrade_surcharge_gp'],'2000')

    def test_shield_upgrade_cannot_trade_actual_bonus_for_ability(self):
        r=calculate_forge({'equipment_id':'shield_heavy_steel','shield_weapon':{'enhancement':1,'abilities':['flaming']},
                          'existing':{'shield_weapon':{'enhancement':2}}},ABILITIES)
        self.assertIsNone(r['prices'])

    def test_ammunition_enhancement_applies_to_launcher_damage(self):
        r=calculate_forge({'equipment_id':'arrows_20','enhancement':2},ABILITIES)
        self.assertEqual(r['statistics']['enhancement_damage'],2)


    def test_second_head_filter_matches_calculation(self):
        cfg={'equipment_id':'hammer_gnome_hooked'}
        self.assertFalse(compatible_abilities(cfg,ABILITIES)['keen']['compatible'])
        self.assertTrue(compatible_abilities(dict(cfg,component='secondary'),ABILITIES)['keen']['compatible'])

    def test_result_does_not_expose_shared_source_or_effect_data(self):
        from dnd.tools.forge import SOURCE
        data={'x':ability('x',1,effects={'damage_bonus':5})}
        before=deepcopy(data);source=deepcopy(SOURCE)
        r=calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['x']},data)
        r['sources'][0]['url']='changed'
        r['statistics']['ability_effects'][0]['damage_bonus']=99
        self.assertEqual(data,before);self.assertEqual(SOURCE,source)

    def test_throwing_spear_uses_dex_attack_and_single_strength_damage(self):
        cfg={'equipment_id':'spear','strength_mod':5,'dex_mod':2,'base_attack_bonus':6}
        melee=calculate_forge(cfg,ABILITIES)
        ranged=calculate_forge(dict(cfg,attack_mode='ranged'),ABILITIES)
        self.assertEqual((melee['statistics']['attack_bonus'],melee['statistics']['strength_damage']),(11,7))
        self.assertEqual((ranged['statistics']['attack_bonus'],ranged['statistics']['strength_damage']),(8,5))
        self.assertFalse(calculate_forge({'equipment_id':'longsword','attack_mode':'ranged'},ABILITIES)['valid'])

    def test_real_collision_and_energy_damage_remain_distinct(self):
        from dnd.tools.forge_data import ABILITIES as real
        r=calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['598','145'],'strength_mod':4},real)
        self.assertTrue(r['valid'],r['errors'])
        self.assertEqual(r['statistics']['damage_modifier'],10)
        self.assertEqual(r['statistics']['conditional_bonus_damage'][0]['dice'],'1d6')
        self.assertFalse(r['statistics']['conditional_bonus_damage'][0]['critical_multiplied'])

    def test_real_armor_adjustments_and_dex_limit(self):
        from dnd.tools.forge_data import ABILITIES as real
        r=calculate_forge({'equipment_id':'full_plate','enhancement':1,'abilities':['257','41'],'dex_mod':5},real)
        self.assertTrue(r['valid'],r['errors'])
        self.assertEqual((r['statistics']['armor_check_penalty'],r['statistics']['max_dex'],r['statistics']['arcane_failure']),(-3,2,25))
        self.assertEqual(r['statistics']['armor_dex_contribution'],2)

    def test_resistance_uses_greater_same_energy_and_keeps_other_energy(self):
        data={'a':ability('a',fixed='1000',category=['armor'],effects={'energy_resistance':{'fire':10,'cold':10}}),
              'b':ability('b',fixed='1000',category=['armor'],effects={'energy_resistance':{'fire':20}})}
        cfg={'equipment_id':'full_plate','enhancement':1,'abilities':['a','b']}
        a=calculate_forge(cfg,data)
        b=calculate_forge(dict(cfg,abilities=['b','a']),data)
        self.assertEqual(a['statistics']['energy_resistance'],{'fire':20,'cold':10})
        self.assertEqual(a['statistics']['energy_resistance'],b['statistics']['energy_resistance'])

    def test_throwing_range_effect_is_order_independent(self):
        data={'a':ability('a',1,effects={'range_multiplier':2}),
              'b':ability('b',1,effects={'thrown_range_ft':10})}
        cfg={'equipment_id':'longsword','enhancement':1,'attack_mode':'ranged','abilities':['a','b']}
        self.assertEqual(calculate_forge(cfg,data)['statistics']['range_ft'],20)
        self.assertEqual(calculate_forge(dict(cfg,abilities=['b','a']),data)['statistics']['range_ft'],20)

    def test_magic_property_can_require_manifester_level_separately(self):
        from dnd.tools.forge_data import ABILITIES as real
        r=calculate_forge({'equipment_id':'longsword','enhancement':1,'abilities':['653']},real)
        self.assertTrue(r['valid'],r['errors'])
        self.assertEqual(r['requirements']['caster_level'],5)
        self.assertEqual(r['requirements']['manifester_level'],12)
        self.assertNotIn('Craft Psionic Arms and Armor',r['requirements']['feats'])

    def test_attached_component_inherits_character_attributes(self):
        r=calculate_forge({'equipment_id':'full_plate','strength_mod':4,'base_attack_bonus':6,'armor_spikes':{'enhancement':1}},ABILITIES)
        self.assertEqual(r['statistics']['armor_spikes']['attack_bonus'],11)
        self.assertEqual(r['statistics']['armor_spikes']['damage_modifier'],5)


    def test_burst_upgrade_can_replace_its_included_energy_property(self):
        from dnd.tools.forge_data import ABILITIES as real
        cfg={'equipment_id':'longsword','enhancement':1,'abilities':['146'],
             'existing':{'enhancement':1,'abilities':['145'],'masterwork':True}}
        r=calculate_forge(cfg,real)
        self.assertTrue(r['valid'],r['errors'])
        self.assertEqual(r['prices']['upgrade_market_gp'],'10000')
        cfg['abilities']=['147']
        self.assertIsNone(calculate_forge(cfg,real)['prices'])

    def test_included_property_upgrade_does_not_authorize_removing_other_head(self):
        from dnd.tools.forge_data import ABILITIES as real
        cfg={'equipment_id':'quarterstaff','enhancement':1,'abilities':['146'],
             'secondary':{'enhancement':1,'abilities':['147']},
             'existing':{'enhancement':1,'abilities':['145'],'masterwork':True,
                         'secondary':{'enhancement':1,'abilities':['145'],'masterwork':True}}}
        self.assertIsNone(calculate_forge(cfg,real)['prices'])


    def test_distance_on_dagger_and_valid_throwing_weapon_not_projectile(self):
        from dnd.tools.forge_data import ABILITIES as real
        dagger=calculate_forge({'equipment_id':'dagger','enhancement':1,'abilities':['154'],'attack_mode':'ranged'},real)
        self.assertTrue(dagger['valid'],dagger['errors'])
        self.assertEqual(dagger['statistics']['range_ft'],20)
        cfg={'equipment_id':'longsword','enhancement':1,'abilities':['163','154'],'attack_mode':'ranged'}
        thrown=calculate_forge(cfg,real)
        self.assertTrue(thrown['valid'],thrown['errors'])
        self.assertEqual(thrown['statistics']['range_ft'],20)
        cfg['abilities']=['154']
        self.assertIsNone(calculate_forge(cfg,real)['prices'])
        data=dict(real,projectile=ability('projectile',1,restrictions={'projectile_only':True}))
        cfg['abilities']=['163','projectile']
        self.assertIsNone(calculate_forge(cfg,data)['prices'])


    def test_invalid_current_upgrade_configuration_never_reaches_price_delta(self):
        for field,value in [('enhancement','2'),('abilities',[{}]),('abilities',None),('secondary','invalid')]:
            cfg={'equipment_id':'quarterstaff','enhancement':2,'masterwork':True,
                 'existing':{'enhancement':1,'masterwork':True}}
            cfg[field]=value
            with self.subTest(field=field,value=value):
                r=calculate_forge(cfg,ABILITIES)
                self.assertFalse(r['valid']);self.assertIsNone(r['prices'])
