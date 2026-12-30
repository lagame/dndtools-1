"""Regression checks for source damage and alternative creation prerequisites."""
import unittest
from unittest.mock import patch

from complete_equipment_source import clean_line,joined
from build_complete_equipment_package import metadata
from complete_equipment_requirements import Requirements
from assemble_warrior_adventurer_equipment import consumable_entries, variants, weapon_statistics


class SourceTests(unittest.TestCase):
    def test_only_overlapping_ligature_spaces_are_removed(self):
        spans=[dict(chars=[dict(c='ﬁ',bbox=[0,0,8,10]),dict(c=' ',bbox=[6,0,9,10]),
                           dict(c='r',bbox=[8,0,12,10]),dict(c='e',bbox=[12,0,16,10]),
                           dict(c=' ',bbox=[16,0,20,10]),dict(c='x',bbox=[20,0,24,10])])]
        self.assertEqual(clean_line(spans),'fire x')
        spans[0]['chars'][1]['bbox']=[8,0,12,10]
        self.assertEqual(clean_line(spans),'fi re x')

    def test_line_breaks_preserve_numeric_ranges_and_known_compounds(self):
        def row(text):return dict(text=text,bbox=[0,0,100,10],paragraph=False)
        self.assertEqual(joined([row('7th-'),row('level spell')]),'7th-level spell')
        self.assertEqual(joined([row('spell-'),row('like ability')],{'spell-like'}),'spell-like ability')
        self.assertEqual(joined([row('transmu-'),row('tation')]),'transmutation')

    def test_variant_caster_levels_and_fractional_weight_survive_parsing(self):
        item=metadata('Moderate evocation; CL 6th (lesser) or 9th (greater); Craft Wondrous Item; Price 8,000 gp (lesser), 18,000 gp (greater).')
        self.assertEqual((item['caster_level'],item['caster_level_qualifier']),(6,'(lesser) or 9th (greater)'))
        shield=metadata('Strong abjuration; CL 15th; Craft Magic Arms and Armor; Price 89,620 gp; Cost 45,320 gp + 3,544 XP; Weight 7-1/2 lb.')
        self.assertEqual(shield['weight'],'7.5')
        self.assertEqual(shield['cost_to_create'],'45,320 gp + 3,544 XP')


class RequirementsTests(unittest.TestCase):
    def setUp(self):
        self.refs=dict(feats=[dict(id=1,name='Craft Wondrous Item',rulebook_id=6,page=92),
                              dict(id=2,name='Craft Magic Arms and Armor',rulebook_id=6,page=92)],
                       spells=[dict(id=3,name='Chaos Hammer',rulebook_id=6,page=209),
                               dict(id=4,name='Limited Wish',rulebook_id=6,page=248),
                               dict(id=5,name='Miracle',rulebook_id=6,page=256),
                               dict(id=6,name='Fear',rulebook_id=6,page=229)])

    def test_chasuble_preserves_ability_or_spell_alternative(self):
        parser=Requirements(self.refs)
        root,feats,spells,extra=parser.make(dict(key='arcane_chasuble',book='arcane',kind='wondrous'),
            dict(requirements='Craft Wondrous Item, creator must be able to invoke an eldritch blast or cast chaos hammer'),{})
        self.assertEqual(root['op'],'all');self.assertEqual(root['children'][1]['op'],'any')
        self.assertEqual(root['children'][1]['children'][1]['target_id'],3)
        self.assertEqual(feats,['1']);self.assertEqual(spells,[])

    def test_shield_alternative_is_not_changed_into_two_required_spells(self):
        root,feats,spells,extra=Requirements(self.refs).make(dict(key='divine_resolute',book='divine',kind='relic'),
            dict(requirements='Craft Magic Arms and Armor, fear, limited wish or miracle'),{})
        self.assertEqual(root['children'][-1]['op'],'any')
        self.assertEqual(spells,['6'])

    def test_later_book_name_does_not_silently_supply_a_spell_version(self):
        self.refs['spells'].append(dict(id=7,name='Unconfirmed Spell',rulebook_id=86,page=123))
        parser=Requirements(self.refs)
        self.assertEqual(parser.reference('spell','Unconfirmed Spell',56),dict(kind='spell',original_name='Unconfirmed Spell'))
        self.assertEqual(len(parser.unresolved),1)

    def test_undefined_staff_spells_require_a_ruling_in_both_languages(self):
        self.refs['feats'].append(dict(id=8,name='Craft Staff',rulebook_id=6,page=92))
        parser=Requirements(self.refs)
        root,feats,spells,extra=parser.make(dict(key='divine_incarnation',book='divine',kind='staff'),
            dict(requirements='Craft Staff, greater incarnation, incarnation, lesser incarnation'),{})
        self.assertEqual(feats,['8']);self.assertEqual(spells,[])
        for node in root['children'][1:]:
            self.assertEqual(node['kind'],'condition')
            self.assertIn('DM ruling',node['en']);self.assertIn('decisão do Mestre',node['pt_br'])

    def test_explicit_source_book_selects_its_spell_version(self):
        self.refs['spells'] += [dict(id=20,name='Reviewed Spell',rulebook_id=54,page=140),
                                dict(id=21,name='Reviewed Spell',rulebook_id=56,page=141)]
        root,feats,spells,extra=Requirements(self.refs).make(
            dict(key='adventurer_item',book='adventurer',rulebook_id=54,kind='wondrous'),
            dict(requirements='Craft Wondrous Item, Reviewed Spell'),{})
        self.assertEqual(root['children'][1]['target_id'],20)
        self.assertEqual(spells,['20'])


class WarriorAdventurerTests(unittest.TestCase):
    def test_explosive_melee_and_ranged_are_distinct_prices(self):
        rows=variants(dict(key='warrior_explosive',en_heading='Explosive',pt_heading='Explosiva',kind='weapon_enhancement'),{})
        self.assertEqual([(r['suffix'],r['bonus']) for r in rows],[('melee',2),('ranged',3)])

    def test_dart_bundle_and_nonlethal_weapons_keep_table_meaning(self):
        darts=weapon_statistics('warrior_darts','en')
        self.assertIn('ten darts',darts);self.assertIn('not zero values',darts)
        self.assertIn('0.5 lb.',darts)
        self.assertIn('uses greater blowgun proficiency',darts)
        self.assertNotIn('|Proficiency|Exotic',darts)
        self.assertIn('|Proficiency|Exotic;',weapon_statistics('adventurer_longstaff','en'))
        self.assertIn('nonlethal',weapon_statistics('warrior_boomerang','en'))
        self.assertIn('não letal',weapon_statistics('warrior_mancatcher','pt'))

    def test_costly_scrolls_include_components_once_without_inflating_xp_or_days(self):
        refs=dict(feats=[dict(id=1,name='Scribe Scroll',rulebook_id=6,page=99)],
                  spells=[dict(id=2,name='Hindsight',rulebook_id=54,page=151,slug='hindsight'),
                          dict(id=3,name="Nightstalker's Transformation",rulebook_id=54,page=155,slug='nightstalkers-transformation')],
                  support_rules_existing=[])
        rows=[dict(kind='scroll',tradition='arcane',level=9,base_price=3825,source_page=131,
                   spell=dict(name='Hindsight',pt_name='Pós-Cognição',en_page=151,pt_page=152)),
              dict(kind='scroll',tradition='arcane',level=5,base_price=1125,source_page=131,
                   spell=dict(name='Nightstalker’s Transformation',pt_name='Transformação Noturna',en_page=155,pt_page=157))]
        with patch('assemble_warrior_adventurer_equipment.consumables',return_value=rows):
            result=consumable_entries(refs,Requirements(refs),{'scroll':{'id':18}})
        self.assertEqual([r['en']['price_gp'] for r in result],['4825','1425'])
        self.assertEqual([r['en']['cost_to_create'] for r in result],['2,912.50 gp + 153 XP; 4 days','862.50 gp + 45 XP; 2 days'])
        self.assertEqual([r['creation_requirements']['children'][-1]['cost_gp'] for r in result],['1000','300'])
        self.assertIn('Diamante em formato de ampulheta',result[0]['creation_requirements']['children'][-1]['pt_br'])


if __name__=='__main__':unittest.main()
