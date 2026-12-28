"""Pure, deterministic D&D 3.5 arms-and-armor calculator.

No ORM, network, random state, or persistence. Prices are decimal strings in gp.
Unknown rule constraints fail closed: a displayed price never validates an item.
The mundane item is purchased, not fabricated by the magical crafting formula.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from .forge_equipment import EQUIPMENT, MATERIALS, DAMAGE_BY_SIZE, CRAFT_TEMPLATES, CATALOG_CONFIGS, CATALOG_UNSUPPORTED

D = Decimal
SIZES = ('F', 'D', 'T', 'S', 'M', 'L', 'H', 'G', 'C')
SOURCE = {'book': "Dungeon Master's Guide v3.5", 'page': '282–286',
          'url': 'https://www.d20srd.org/srd/magicItems/creatingMagicItems.htm'}
FAQ = {'book': 'D&D v3.5 FAQ, 30 June 2008', 'page': '62–63',
       'url': 'https://www.d20pfsrd.com/wp-content/uploads/sites/12/2017/01/Main35FAQv06302008.pdf'}
ARMOR_SIZE = {'F': ('.5', '.1'), 'D': ('.5', '.1'), 'T': ('.5', '.1'),
              'S': ('1', '.5'), 'M': ('1', '1'), 'L': ('2', '2'),
              'H': ('4', '5'), 'G': ('8', '8'), 'C': ('16', '12')}
DRAGON_ARMOR = {'hide', 'banded_mail', 'half_plate', 'breastplate', 'full_plate'}


def money(value):
    """Lossless decimal representation; do not silently round fractional gp."""
    return format(D(value).normalize(), 'f')


def _ceil(value):
    return int(D(value).to_integral_value(rounding=ROUND_CEILING))


def _xp(value):
    # PHB general rule: round fractions down. Keep the exact quotient separately.
    return int((D(value)/25).to_integral_value(rounding=ROUND_FLOOR))


def _int(value, low, high, name, errors):
    if type(value) is not int or not low <= value <= high:
        errors.append({'code': 'invalid_' + name, 'message': 'Invalid integer: ' + name})
        return low
    return value


def _abilities(abilities):
    if abilities is None:
        try:
            from .forge_data import ABILITIES
            return ABILITIES
        except ImportError:
            return {}
    return abilities


def _issue(code, message, **extra):
    return dict(code=code, message=message, **extra)


def _effect_value(ability,key):
    effects=ability.get('effects') or {}
    if isinstance(effects,dict):return effects.get(key)
    return next((effect[key] for effect in effects if isinstance(effect,dict) and key in effect),None)


def _compatibility(equipment, ability):
    reasons = []
    category = ability.get('category', [])
    if isinstance(category, str): category = [category]
    if equipment['kind'] not in category:
        reasons.append('ability_wrong_category')
    restrictions = ability.get('restrictions') or {}
    supported = {'melee', 'ranged', 'ammunition', 'damage_types', 'excluded_equipment',
                 'equipment_ids', 'handedness', 'metal', 'wooden', 'armor_categories',
                 'shield', 'thrown', 'slashing_or_piercing', 'bludgeoning',
                 'weapon_families','armor_weights','requires_metal','excludes_tower_shield',
                 'melee_or_thrown','projectile_only','thrown_only','melee_thrown_or_ammunition'}
    for key, value in restrictions.items():
        if value is None: continue
        if key in {'melee', 'ranged', 'ammunition', 'thrown', 'wooden'}:
            if bool(equipment.get(key)) != value: reasons.append('ability_requires_' + key)
        elif key == 'metal':
            if bool(equipment.get('metal_parts')) != value: reasons.append('ability_requires_metal')
        elif key == 'damage_types':
            if not set(equipment.get('damage_types', [])) & set(value): reasons.append('ability_damage_type')
        elif key == 'excluded_equipment' and equipment['id'] in value: reasons.append('ability_excluded_equipment')
        elif key == 'equipment_ids' and equipment['id'] not in value: reasons.append('ability_equipment')
        elif key == 'handedness' and equipment.get('handedness') not in value: reasons.append('ability_handedness')
        elif key == 'armor_categories' and equipment['category'] not in value: reasons.append('ability_armor_category')
        elif key == 'shield' and (equipment['kind'] == 'shield') != value: reasons.append('ability_requires_shield')
        elif key == 'slashing_or_piercing' and value and not set(equipment.get('damage_types', [])) & {'slashing', 'piercing'}: reasons.append('ability_damage_type')
        elif key == 'bludgeoning' and value and 'bludgeoning' not in equipment.get('damage_types', []): reasons.append('ability_damage_type')
        elif key == 'weapon_families' and not set(value)&set(equipment.get('weapon_families',[])):reasons.append('ability_weapon_family')
        elif key == 'armor_weights' and equipment['category'] not in value:reasons.append('ability_armor_category')
        elif key == 'requires_metal' and value and not equipment.get('metal_parts'):reasons.append('ability_requires_metal')
        elif key == 'excludes_tower_shield' and value and equipment['id']=='shield_tower':reasons.append('ability_excludes_tower_shield')
        elif key == 'melee_or_thrown' and value and not (equipment.get('melee') or equipment.get('thrown')):reasons.append('ability_requires_melee_or_thrown')
        elif key == 'projectile_only' and value and not equipment.get('projectile'):reasons.append('ability_requires_projectile')
        elif key == 'thrown_only' and value and not equipment.get('thrown'):reasons.append('ability_requires_thrown')
        elif key == 'melee_thrown_or_ammunition' and value and not (equipment.get('melee') or equipment.get('thrown') or equipment.get('ammunition')):reasons.append('ability_requires_melee_thrown_ammunition')
    manual = (ability.get('review_status') != 'verified' or bool(ability.get('manual_conditions'))
              or any(k not in supported for k in restrictions)
              or ability.get('price_mode') == 'special' or ability.get('selectable') is False)
    return {'compatible': not reasons and not manual,
            'status': 'incompatible' if reasons else 'manual_review' if manual else 'compatible',
            'reasons': reasons or (['ability_requires_review'] if manual else [])}


def compatible_abilities(config, abilities=None):
    """Same structural restrictions as calculation; creation prerequisites remain visible.

    A manual condition is distinct from a known incompatibility. This function
    does not pretend that the character knows a prerequisite spell or feat.
    """
    key=config.get('equipment_id') if isinstance(config,dict) else None
    equipment = EQUIPMENT.get(key) if isinstance(key,str) else None
    if equipment is None: return {}
    abilities=_abilities(abilities)
    equipment=_equipment_context(_head_equipment(equipment,1 if config.get('component')=='secondary' else 0),config,abilities)
    return {str(key): _compatibility(equipment, ability)
            for key, ability in abilities.items()}


def _equipment_context(equipment,config,abilities=None):
    e=deepcopy(equipment);key=e['id']
    families=e.get('weapon_families',[])
    if 'crossbow' in key:families.append('crossbow')
    elif 'bow' in key and e.get('kind')=='weapon':families.append('bow')
    if key in ('spear','shortspear','longspear'):families.extend(['spear',key])
    e['weapon_families']=list(set(families))
    e['projectile']=bool(set(families)&{'bow','crossbow'} or key=='sling')
    # A thrown weapon is ranged in that attack mode, without becoming a
    # projectile launcher. A valid Throwing property confers the same ability.
    selected=config.get('abilities',[])
    if isinstance(selected,list) and abilities:
        for ability_id in selected:
            if not isinstance(ability_id,str):continue
            a=abilities.get(ability_id,{})
            if _effect_value(a,'thrown_range_ft') and _compatibility(e,a)['compatible']:
                e['thrown']=True
    e['ranged']=bool(e.get('ranged') or e.get('thrown'))
    if config.get('material')=='dragonhide':e['metal_parts']=False
    if config.get('material')=='mithral' and e['kind']=='armor':
        e['category']={'light':'light','medium':'light','heavy':'medium'}[e['category']]
    return e


def _head_equipment(equipment,index):
    e=deepcopy(equipment)
    if e['id']=='hammer_gnome_hooked':e['damage_types']=[('bludgeoning','piercing')[index]]
    if e['id']=='urgrosh_dwarven':e['damage_types']=[('slashing','piercing')[index]]
    return e


def catalog_configuration(item_id):
    """A verified identity map, not a fuzzy name matcher or a default selection."""
    key=str(item_id)
    if key in CATALOG_CONFIGS:return {'status':'mapped','config':deepcopy(CATALOG_CONFIGS[key])}
    for material in MATERIALS.values():
        if any(str(i)==key for i in material.get('catalog_ids',[])):
            return {'status':'needs_equipment','config':{'material':material['id']}}
    if key in CATALOG_UNSUPPORTED:return {'status':'unsupported',**deepcopy(CATALOG_UNSUPPORTED[key])}
    return {'status':'unknown','reason':'unmapped_catalog_identity'}


def compatible_materials(config):
    key=config.get('equipment_id') if isinstance(config,dict) else None
    e=EQUIPMENT.get(key) if isinstance(key,str) else None
    if e is None:return {}
    answer={}
    for key in MATERIALS:
        errors=[]
        stats=_base_stats(e,'M',D(e['weight_lb']))
        _material(e,key,D(e['base_gp']),D(e['weight_lb']),D(0),False,stats,errors,[])
        if e.get('fixed_material') and key!='standard':errors.append(_issue('fixed_material','This specific construction cannot replace its material.'))
        answer[key]={'compatible':not errors,'status':'compatible' if not errors else 'incompatible','reasons':[x['code'] for x in errors]}
    return answer


def _selected(config, equipment, abilities, errors):
    ids = config.get('abilities', [])
    if not isinstance(ids, list) or any(not isinstance(x, str) for x in ids):
        errors.append(_issue('invalid_abilities', 'Abilities must be a list of identifiers.'))
        return [], 0, D(0)
    if len(ids) != len(set(ids)):
        errors.append(_issue('duplicate_ability', 'The same ability cannot be selected twice.'))
    selected, bonus, fixed = [], 0, D(0)
    for key in ids:
        a = abilities.get(key)
        if a is None:
            errors.append(_issue('unknown_ability', 'Unknown ability.', ability_id=key)); continue
        c = _compatibility(equipment, a)
        for code in c['reasons']:
            errors.append(_issue(code, 'Ability is incompatible or needs an explicit ruling.', ability_id=key))
        if not set(a.get('requires_abilities', [])) <= set(ids):
            errors.append(_issue('missing_synergy_prerequisite', 'Required ability is missing.', ability_id=key))
        if a.get('requires_any_abilities') and not set(a['requires_any_abilities'])&set(ids):
            errors.append(_issue('missing_alternative_prerequisite','One of the required abilities must be selected.',ability_id=key))
        if set(a.get('excludes', [])) & set(ids):
            errors.append(_issue('incompatible_abilities', 'Mutually exclusive abilities.', ability_id=key))
        try:
            equivalent = a.get('bonus_equivalent', 0)
            price = D(a.get('fixed_gp', '0'))
            if type(equivalent) is not int or equivalent < 0 or not price.is_finite() or price < 0:
                raise ValueError()
        except (ValueError, TypeError, ArithmeticError):
            errors.append(_issue('invalid_ability_price', 'Ability pricing is not verified.', ability_id=key)); continue
        bonus += equivalent; fixed += price; selected.append(a)
    return selected, bonus, fixed


def _enchantment(config, equipment, abilities, errors):
    actual = _int(config.get('enhancement', 0), 0, 5, 'enhancement', errors)
    selected, bonus, fixed = _selected(config, _equipment_context(equipment,config,abilities), abilities, errors)
    if selected and actual < 1:
        errors.append(_issue('minimum_enhancement', 'Special abilities require at least +1 actual enhancement.'))
    equivalent = actual + bonus
    if equivalent > 10:
        errors.append(_issue('equivalent_limit', 'The non-epic equivalent bonus cannot exceed +10.'))
    factor = D(2000 if equipment['kind'] == 'weapon' else 1000)
    magic=D(equivalent ** 2) * factor + fixed
    if magic>200000:
        errors.append(_issue('epic_price_limit','The magical base exceeds the non-epic price limit.'))
    return {'actual': actual, 'equivalent': equivalent, 'fixed': fixed,
            'selected': selected, 'magic': magic}


def _base_stats(equipment, size, weight):
    result = {key: deepcopy(equipment.get(key)) for key in (
        'kind', 'category', 'handedness', 'damage_types', 'damage_relation', 'critical',
        'range_ft', 'armor_bonus', 'max_dex', 'armor_check_penalty', 'arcane_failure',
        'speed_30', 'speed_20', 'nonlethal', 'reach','hardness','material_hp_per_inch') if key in equipment}
    result.update(size=size, weight_lb=money(weight), equipment_id=equipment['id'])
    if equipment['kind'] == 'weapon':
        parts = equipment.get('damage', '').split('/')
        result['damage'] = equipment.get('damage_override',{}).get(size,
            '/'.join(DAMAGE_BY_SIZE.get(p, {}).get(size, p if size == 'M' or p=='' else '?') for p in parts))
    if equipment.get('special_rules'):result['special_rules']=deepcopy(equipment['special_rules'])
    if equipment['kind'] == 'armor' and size in ('F', 'D', 'T'):
        result['armor_bonus'] //= 2
    return result


def _material(equipment, material, base, weight, mw_cost, requested_mw, stats, errors, warnings, head=False):
    """Return mundane gp, effective masterwork, cold-iron enchantment surcharge.

    Per-head base/weight supplied by caller; flat weapon material surcharges are
    per independently enchanted head. Silver explicitly prices each head at90.
    """
    if material not in MATERIALS:
        errors.append(_issue('unknown_material', 'Unknown material.')); return base, requested_mw, D(0)
    if material == 'standard': return base + (mw_cost if requested_mw else 0), requested_mw, D(0)
    if equipment['kind'] not in ('weapon','armor','shield'):
        errors.append(_issue('material_accessory_requires_review','The material price for this accessory is not defined.'))
    if MATERIALS[material].get('review_status') != 'verified':
        errors.append(_issue('material_requires_review', 'The material rules require review.'))
        return base, False, D(0)
    kind, category = equipment['kind'], equipment['category']
    ammo = equipment.get('ammunition', False)
    if material in ('cold_iron', 'alchemical_silver') and kind != 'weapon':
        errors.append(_issue('material_weapon_only', 'This price rule applies to weapons only.'))
    if material in ('adamantine', 'cold_iron', 'alchemical_silver') and not equipment.get('metal_parts'):
        errors.append(_issue('material_requires_metal', 'The item has no suitable metal component.'))
    if material == 'mithral' and not equipment.get('primarily_metal'):
        errors.append(_issue('material_requires_mostly_metal', 'Mithral requires an item primarily made of metal.'))
    if material == 'darkwood' and not equipment.get('wooden'):
        errors.append(_issue('material_requires_wood', 'Darkwood requires a wooden or mostly wooden item.'))
    masterwork = material != 'alchemical_silver' and material != 'cold_iron' or requested_mw
    surcharge = D(0)
    if material == 'adamantine':
        premium = D(60 if ammo else 3000 if kind == 'weapon' else 2000 if kind == 'shield' else {'light':5000,'medium':10000,'heavy':15000}.get(category, 0))
        base += premium
        stats.update(hardness=20, material_hp_per_inch=40, ignores_hardness_below=20 if kind=='weapon' else None)
        if kind == 'armor': stats['damage_reduction'] = str({'light':1,'medium':2,'heavy':3}[category])+'/-'
    elif material == 'cold_iron':
        base = base*2 + (mw_cost if requested_mw else 0)
        surcharge = D(2000)
        stats.update(hardness=10, material_hp_per_inch=30)
    elif material == 'mithral':
        premium = D({'light':1000,'medium':4000,'heavy':9000}.get(category,1000)) if kind in ('armor','shield') else weight*500
        base += premium
        stats['weight_lb'] = money(weight/2)
        stats.update(hardness=15, material_hp_per_inch=30)
        if kind in ('armor','shield'):
            stats['arcane_failure'] = max(0, stats['arcane_failure']-10)
            if stats['max_dex'] is not None: stats['max_dex'] += 2
            stats['armor_check_penalty'] = min(0, stats['armor_check_penalty']+3)
            if kind == 'armor':
                stats['effective_category'] = {'light':'light','medium':'light','heavy':'medium'}[category]
                stats['proficiency_category'] = category
                if category=='medium': stats.update(speed_30=30,speed_20=20)
    elif material == 'darkwood':
        base += mw_cost + weight*10
        stats['weight_lb'] = money(weight/2)
        stats.update(hardness=5, material_hp_per_inch=10)
        if kind=='shield': stats['armor_check_penalty'] = min(0, stats['armor_check_penalty']+2)
    elif material == 'dragonhide':
        if not (equipment['id'] in DRAGON_ARMOR or kind=='shield' and equipment.get('shield_weapon')):
            errors.append(_issue('dragonhide_shape', 'The source does not provide dragonhide construction for this item.'))
        base = (base+mw_cost)*2
        stats.update(hardness=10, material_hp_per_inch=10, druid_compatible=True)
        warnings.append(_issue('dragonhide_supply', 'A suitable dragon hide is required; no energy immunity is implied.'))
    elif material == 'alchemical_silver':
        premium = D(2 if ammo else 90 if head else 20 if equipment.get('handedness')=='light' else 180 if equipment.get('handedness')=='two_handed' else 90)
        base += premium + (mw_cost if requested_mw else 0)
        stats.update(hardness=8, material_hp_per_inch=10, material_damage_modifier=-1, minimum_damage=1)
    else:
        errors.append(_issue('material_requires_review', 'This material has no automatic pricing rule.'))
    if kind in ('armor','shield') and material not in ('mithral','darkwood') and masterwork:
        stats['armor_check_penalty'] = min(0,stats['armor_check_penalty']+1)
    return base, masterwork, surcharge


def _requirements(enchants):
    result={'caster_level':0,'manifester_level':0,'listed_caster_level':0,'feats':[], 'spells':[], 'other':[], 'source_requirements':[]}
    for e in enchants:
        psionic=bool(e['selected']) and all(a.get('level_kind')=='manifester' for a in e['selected'])
        levelkey='manifester_level' if psionic else 'caster_level'
        result[levelkey]=max(result[levelkey], e['actual']*3)
        if e['magic']:
            result['feats'].append('Craft Psionic Arms and Armor' if psionic else 'Craft Magic Arms and Armor')
            # Both crafting feats require level 5. The enhancement's 3 x bonus
            # alone is not the minimum for a crafter following the base rules.
            result[levelkey] = max(result[levelkey], 5)
        for a in e['selected']:
            result['listed_caster_level']=max(result['listed_caster_level'],a.get('caster_level') or 0)
            req=a.get('creation_requirements',a.get('prerequisites',{})) or {}
            if isinstance(req,dict):
                levelkey='manifester_level' if req.get('minimum_creator_level_kind',a.get('level_kind'))=='manifester' else 'caster_level'
                result[levelkey]=max(result[levelkey],req.get('minimum_creator_level') or req.get('minimum_caster_level') or 0)
                for key in ('feats','spells','other'): result[key].extend(req.get(key,[]))
                result['feats'].extend(req.get('source_feats',[]))
                if req.get('text'):
                    result['source_requirements'].append({'ability_id':a.get('id'),'text':req['text'], 'alignment':req.get('alignment'),'level_kind':a.get('level_kind','caster')})
                    result['other'].append(req['text'])
            else: result['other'].append(req)
    for key in ('feats','spells','other'):
        unique=[]
        for item in result[key]:
            if item not in unique: unique.append(item)
        result[key]=unique
    return result


def _combat(stats, equipment, enchant, masterwork, config, errors):
    actual=enchant['actual']
    suppressed={str(key) for a in enchant['selected'] for key in a.get('synergy_replaces',[])}
    effects=[]
    for a in enchant['selected']:
        if str(a.get('id')) in suppressed:continue
        effects.extend(a.get('effects',[]) if isinstance(a.get('effects',[]),list) else [a['effects']] if a.get('effects') else [])
    stats['ability_effects']=deepcopy(effects)
    stats['usage_conditions']=[condition for a in enchant['selected'] for condition in a.get('usage_conditions',[])]
    if equipment['kind'] in ('armor','shield'):
        stats['enhancement_ac']=actual
        stats['total_armor_bonus']=stats['armor_bonus']+actual
        for effect in effects:
            if not isinstance(effect,dict):continue
            if 'power_resistance' in effect:stats['power_resistance']=effect['power_resistance']
            if 'armor_check_penalty_adjustment' in effect:
                # Dataset stores a reduction to the magnitude of the penalty.
                stats['armor_check_penalty']=min(0,stats['armor_check_penalty']-effect['armor_check_penalty_adjustment'])
            if 'max_dex_adjustment' in effect and stats.get('max_dex') is not None:
                stats['max_dex']+=effect['max_dex_adjustment']
            if 'arcane_spell_failure_adjustment' in effect:
                stats['arcane_failure']=max(0,stats['arcane_failure']+effect['arcane_spell_failure_adjustment'])
            if 'energy_resistance' in effect:
                for energy,amount in effect['energy_resistance'].items():
                    stats.setdefault('energy_resistance',{})[energy]=max(stats.get('energy_resistance',{}).get(energy,0),amount)
            if 'land_speed_enhancement_ft' in effect:stats['land_speed_enhancement_ft']=effect['land_speed_enhancement_ft']
        if type(config.get('dex_mod')) is int:
            stats['armor_dex_contribution']=min(config['dex_mod'],stats['max_dex']) if stats['max_dex'] is not None else config['dex_mod']
        return
    if equipment['kind']!='weapon': return
    stats.update(enhancement_attack=max(actual,1 if masterwork and equipment.get('attached_to')!='shield' else 0),enhancement_damage=actual,
                 actual_bonus=actual,equivalent_bonus=enchant['equivalent'])
    # Only explicitly structured effects change unconditional statistics.
    threat_doubled=False
    stats['ability_damage_modifier']=0
    can_throw=bool(equipment.get('thrown'))
    range_multiplier=1
    thrown_range=None
    for effect in effects:
        code=effect.get('code') if isinstance(effect,dict) else effect
        if (code in ('double_threat_range','keen','impact') or isinstance(effect,dict) and effect.get('critical_threat_multiplier')==2) and not threat_doubled:
            critical=stats.get('critical','x2')
            if '/' not in critical or critical.count('/')==1:
                import re
                m=re.match(r'(?:(\d+)-20/)?x(\d+)$',critical)
                if m:
                    start=int(m.group(1) or 20)
                    stats['critical']=f'{21-2*(21-start)}-20/x{m.group(2)}'
                    threat_doubled=True
        if isinstance(effect,dict):
            if 'damage_bonus' in effect:stats['ability_damage_modifier']+=effect['damage_bonus']
            if 'bonus_damage' in effect:stats.setdefault('conditional_bonus_damage',[]).append(deepcopy(effect['bonus_damage']))
            if 'range_multiplier' in effect:range_multiplier=max(range_multiplier,effect['range_multiplier'])
            if 'thrown_range_ft' in effect:
                thrown_range=effect['thrown_range_ft'];can_throw=True
            if effect.get('converts_damage_to_nonlethal'):stats['nonlethal']=True
        if isinstance(effect,dict) and effect.get('extra_attack_full_attack'):
            stats['extra_attack_full_attack']=max(stats.get('extra_attack_full_attack',0),effect['extra_attack_full_attack'])
    if thrown_range is not None:stats['range_ft']=thrown_range
    if stats.get('range_ft'):stats['range_ft']*=range_multiplier
    mode=config.get('attack_mode') or ('ranged' if equipment.get('handedness')=='ranged' else 'melee')
    if mode not in ('melee','ranged') or mode=='ranged' and not (equipment.get('ranged') or can_throw or equipment.get('ammunition')) or mode=='melee' and not equipment.get('melee'):
        errors.append(_issue('invalid_attack_mode','This weapon does not support the selected attack mode.'))
    stats['attack_mode']=mode
    str_mod=config.get('strength_mod');dex_mod=config.get('dex_mod');bab=config.get('base_attack_bonus')
    for name,value in [('strength_mod',str_mod),('dex_mod',dex_mod),('base_attack_bonus',bab)]:
        if value is not None: _int(value,-100 if name!='base_attack_bonus' else 0,100,name,errors)
    if str_mod is not None and type(str_mod) is int:
        # Shuriken use ammunition pricing/recovery, but are thrown independently.
        if equipment.get('ammunition') and not equipment.get('thrown'):
            damage=None
        elif 'crossbow' in equipment['id'] or not equipment.get('damage'):damage=0
        elif 'bow' in equipment['id']:
            damage=min(str_mod,config.get('composite_strength',0)) if equipment.get('composite') else min(str_mod,0)
        elif mode=='melee' and equipment.get('handedness')=='two_handed' and not equipment.get('double'):
            damage=int((D(str_mod)*D('1.5')).to_integral_value(rounding=ROUND_FLOOR)) if str_mod>0 else str_mod
        else:damage=str_mod
        stats['strength_damage']=damage
        if damage is not None: stats['damage_modifier']=actual+damage+stats.get('material_damage_modifier',0)+stats['ability_damage_modifier']
    attribute=dex_mod if mode=='ranged' else str_mod
    if type(attribute) is int:
        penalty=-2 if equipment.get('composite') and type(str_mod) is int and str_mod<config.get('composite_strength',0) else 0
        stats.update(ability_attack=attribute,composite_strength_penalty=penalty)
        if type(bab) is int:stats['attack_bonus']=bab+attribute+stats['enhancement_attack']+penalty
    stats['base_attack_bonus']=bab
    if not equipment.get('damage') and not equipment.get('ammunition'):
        stats['enhancement_damage']=0;stats['damage_modifier']=None


def _calculate(config, abilities, allow_existing=True, attached=False):
    errors=[]; warnings=[]
    result={'valid':False,'errors':errors,'warnings':warnings,'prices':None,'statistics':{},
            'components':[],'requirements':{},'sources':[SOURCE],'rules_status':'invalid'}
    if not isinstance(config,dict):
        errors.append(_issue('invalid_config','Configuration must be an object.'));return result
    equipment=EQUIPMENT.get(config.get('equipment_id')) if isinstance(config.get('equipment_id'),str) else None
    if equipment is None:
        errors.append(_issue('unknown_equipment','Unknown equipment identity.'));return result
    result['sources']+=deepcopy(equipment.get('sources',[]))
    size=config.get('size','M')
    if size not in SIZES:
        errors.append(_issue('invalid_size','Unknown size.'));return result
    if not equipment.get('craftable',True):errors.append(_issue('not_craftable','This is not a manufactured item.'))
    if type(config.get('nonhumanoid',False)) is not bool:errors.append(_issue('invalid_nonhumanoid','Nonhumanoid must be boolean.'))
    for attribute in ('strength_mod','dex_mod','base_attack_bonus'):
        if config.get(attribute) is not None:_int(config[attribute],0 if attribute=='base_attack_bonus' else -100,100,attribute,errors)
    if equipment.get('attached_to') and not attached:
        errors.append(_issue('requires_parent_item','This weapon component requires its armor or shield.'))
    quantity=_int(config.get('quantity',50 if equipment.get('ammunition') else 1),1,100000,'quantity',errors)
    if not equipment.get('ammunition') and quantity!=1:
        errors.append(_issue('quantity_non_ammunition','Quantity is only supported for ammunition.'))
    material=config.get('material','standard')
    if not isinstance(material,str): errors.append(_issue('invalid_material','Select one material.'));return result
    if equipment.get('fixed_material') and material!='standard':
        errors.append(_issue('fixed_material','This specific construction cannot replace its material.'))
    masterwork=config.get('masterwork',False)
    if type(masterwork) is not bool:errors.append(_issue('invalid_masterwork','Masterwork must be boolean.'))
    sw_request=config.get('shield_weapon')
    if equipment['kind']=='shield' and isinstance(sw_request,dict) and (sw_request.get('enhancement') or sw_request.get('abilities') or sw_request.get('masterwork')):
        masterwork=True # same physical masterwork shield, not a second300gp weapon
        config=dict(config,masterwork=True)
    if equipment['kind'] in ('armor','shield'):
        cf,wf=map(D,ARMOR_SIZE[size])
        if config.get('nonhumanoid',False):cf*=2
    elif size in ('S','M','L'):
        cf=D(2 if size=='L' else 1);wf=D('.5' if size=='S' else 2 if size=='L' else 1)
    else:
        cf=wf=D(1)
        errors.append(_issue('weapon_size_price_requires_ruling','Core weapon prices and weights are specified for Small, Medium and Large only. Damage remains available.'))
    base=D(equipment['base_gp'])*cf;weight=D(equipment['weight_lb'])*wf
    rating=_int(config.get('composite_strength',0),0,100,'composite_strength',errors)
    config=dict(config,composite_strength=rating)
    if rating and not equipment.get('composite'):errors.append(_issue('not_composite','Only a composite bow has a Strength rating.'))
    if equipment.get('composite'):base+=D(equipment['composite_increment_gp'])*rating*cf
    enchant=_enchantment(config,_head_equipment(equipment,0),abilities,errors)
    if equipment['kind']=='accessory' and (enchant['actual'] or enchant['selected']):errors.append(_issue('accessory_magic_requires_ruling','This accessory is not independently eligible for armor or weapon enchantment.'))
    enchants=[enchant]; configurations=[config]
    if equipment.get('double'):
        secondary=config.get('secondary',{})
        if not isinstance(secondary,dict):errors.append(_issue('invalid_secondary','Secondary head must be an object.'));secondary={}
        secondary=dict(secondary,material=secondary.get('material',material))
        configurations.append(secondary)
        enchants.append(_enchantment(secondary,_head_equipment(equipment,1),abilities,errors))
        if secondary.get('material')!=material and (material in ('mithral','darkwood') or secondary.get('material') in ('mithral','darkwood')):
            errors.append(_issue('partial_material_weight_requires_review','The source does not specify the separate weight of each head for this mixed material construction.'))
    elif config.get('secondary'):
        errors.append(_issue('not_double','This weapon has no second head.'))
    double_masterwork=equipment.get('double') and (
        masterwork or any(e['magic'] for e in enchants) or
        any(c.get('masterwork',False) or c.get('material',material) in ('adamantine','mithral','darkwood') for c in configurations))
    stats=_base_stats(equipment,size,weight)
    mundane=D(0); magic=D(0); enchantment_surcharge=D(0); days=0; components=[];head_stats=[];child_requirements=[]
    for index,(e,selection) in enumerate(zip(enchants,configurations)):
        head_equipment=_head_equipment(equipment,index)
        part_weight=weight/len(enchants);part_base=base/len(enchants)
        st=_base_stats(head_equipment,size,part_weight)
        if len(enchants)==2:
            st['damage']=st.get('damage','').split('/')[index]
            critical=st.get('critical','');st['critical']=critical.split('/')[index] if critical.startswith('x') and '/' in critical else critical
        part_material=selection.get('material',material)
        if not isinstance(part_material,str):
            errors.append(_issue('invalid_material','Select one material.'));part_material='standard'
        mw_selection=selection.get('masterwork',masterwork)
        if type(mw_selection) is not bool:errors.append(_issue('invalid_masterwork','Masterwork must be boolean.'))
        mw=bool(mw_selection) or bool(e['magic']) or equipment.get('masterwork_included',False) or bool(double_masterwork)
        mw_cost=D(6 if equipment.get('ammunition') else 300 if equipment['kind']=='weapon' else 150 if equipment['kind'] in ('armor','shield') else 0)
        if equipment.get('attached_to')=='shield':mw_cost=D(0)
        if equipment.get('masterwork_included'):mw_cost=D(0)
        cost,effective_mw,cold=_material(equipment,part_material,part_base,part_weight,mw_cost,mw,st,errors,warnings,head=len(enchants)==2)
        if part_material=='standard' and mw and not equipment.get('masterwork_included') and equipment['kind'] in ('armor','shield'):st['armor_check_penalty']=min(0,st['armor_check_penalty']+1)
        scale=D(quantity)/50 if equipment.get('ammunition') else D(1)
        part_surcharge=cold*scale if e['magic'] else D(0)
        enchantment_surcharge+=part_surcharge
        if part_surcharge and FAQ not in result['sources']:result['sources'].append(FAQ)
        part_magic=e['magic']*scale
        part_mundane=cost*quantity
        mundane+=part_mundane;magic+=part_magic
        days+=max(1,_ceil(part_magic/1000)) if part_magic else 0
        _combat(st,head_equipment,e,effective_mw,config,errors)
        st['material']=equipment.get('fixed_material',part_material);st['masterwork']=effective_mw
        head_stats.append(st)
        components.append({'code':'primary' if index==0 else 'secondary','mundane_gp':money(part_mundane),
                           'magic_gp':money(part_magic),'actual_bonus':e['actual'],'equivalent_bonus':e['equivalent'],
                           'fixed_gp':money(e['fixed']*scale),'material':part_material,
                           'enchantment_surcharge_gp':money(part_surcharge)})
        if part_material in MATERIALS:result['sources']+=deepcopy(MATERIALS[part_material].get('sources',[]))
        for a in e['selected']:result['sources']+=deepcopy(a.get('sources',[]))
    if len(head_stats)==1:stats=head_stats[0]
    else:
        stats['heads']=head_stats;stats['damage']='/'.join(x['damage'] for x in head_stats)
        stats['weight_lb']=money(sum(D(x['weight_lb']) for x in head_stats))
        warnings.append(_issue('double_weapon_modes','Head attack and damage statistics do not include two-weapon fighting penalties or off-hand Strength adjustments.'))
    stats['quantity']=quantity
    stats['total_weight_lb']=money(D(stats['weight_lb'])*quantity)
    template_key=config.get('craft_template')
    template=CRAFT_TEMPLATES.get(template_key) if isinstance(template_key,str) else None
    affinity_discount=D(0)
    if template_key:
        if template is None:errors.append(_issue('unknown_craft_template','Unknown construction template.'))
        elif equipment['kind'] not in template['category']:errors.append(_issue('craft_template_category','The template does not support this equipment.'))
        else:
            mundane+=D(template['fixed_gp'])
            stats['arcane_failure']=max(0,stats['arcane_failure']+template['arcane_failure_modifier'])
            stats['concentration_bonus']=1
            stats['craft_template']=template_key
            result['sources']+=deepcopy(template['sources'])
            for e in enchants:
                for a in e['selected']:
                    if str(a.get('id')) in template['affinity_ability_ids']:
                        if a.get('bonus_equivalent'):
                            errors.append(_issue('affinity_requires_review','Template affinity requires a separately identified fixed-price ability.'))
                        else:affinity_discount+=D(a['fixed_gp'])/2*D(template['affinity_gp_discount'])
    if config.get('shield_weapon') is not None:
        sw=config['shield_weapon']
        if not equipment.get('shield_weapon') or not isinstance(sw,dict):errors.append(_issue('shield_weapon_invalid','This shield cannot use that weapon component.'))
        else:
            expected='light' if 'light' in equipment['id'] else 'heavy'
            sid=sw.get('equipment_id','shield_'+expected)
            if sid not in ('shield_'+expected,'spiked_shield_'+expected):errors.append(_issue('shield_weapon_size','Weapon component does not match the shield.'))
            else:
                child={key:config[key] for key in ('strength_mod','dex_mod','base_attack_bonus') if key in config}
                child.update(sw,equipment_id=sid,size=size,quantity=1)
                if 'spiked' not in sid:
                    if sw.get('material',material)!=material:
                        errors.append(_issue('shared_shield_material','An unspiked shield bash uses the shield material.'))
                    child['material']='standard' # physical shield/material already priced in parent
                else:child.setdefault('material','standard')
                sub=_calculate(child,abilities,False,True)
                errors.extend(sub['errors']);warnings.extend(sub['warnings']);result['sources']+=sub['sources']
                if sub['valid']:
                    child_requirements.append(sub['requirements'])
                    p=sub['prices'];mundane+=D(p['mundane_gp']);magic+=D(p['magic_gp']);days+=p['craft_days']
                    enchantment_surcharge+=D(p['enchantment_surcharge_gp'])
                    if 'spiked' not in sid:
                        sub['statistics']['material']=material
                        if material=='adamantine':sub['statistics']['ignores_hardness_below']=20
                    stats['shield_weapon']=sub['statistics'];stats['total_weight_lb']=money(D(stats['total_weight_lb'])+D(sub['statistics']['total_weight_lb']))
                    components.extend(dict(c,code='shield_weapon') for c in sub['components'])
                    warnings.append(_issue('shield_bash','Shield armor enhancement does not improve attacks. Bashing normally forfeits its shield bonus until the next action.'))
    if config.get('armor_spikes') is not None:
        spike_config=config['armor_spikes']
        if equipment['kind']!='armor' or not isinstance(spike_config,dict):
            errors.append(_issue('armor_spikes_invalid','Armor spikes require a suit of armor and a weapon configuration.'))
        else:
            child={key:config[key] for key in ('strength_mod','dex_mod','base_attack_bonus') if key in config}
            child.update(spike_config,equipment_id='spiked_armor',size=size,quantity=1)
            sub=_calculate(child,abilities,False,True)
            errors.extend(sub['errors']);warnings.extend(sub['warnings']);result['sources']+=sub['sources']
            if sub['valid']:
                p=sub['prices'];mundane+=D(p['mundane_gp']);magic+=D(p['magic_gp']);days+=p['craft_days']
                enchantment_surcharge+=D(p['enchantment_surcharge_gp'])
                stats['armor_spikes']=sub['statistics'];stats['total_weight_lb']=money(D(stats['total_weight_lb'])+D(sub['statistics']['total_weight_lb']))
                components.extend(dict(c,code='armor_spikes') for c in sub['components'])
                child_requirements.append(sub['requirements'])
    result.update(statistics=stats,components=components,requirements=_requirements(enchants))
    for requirement in child_requirements:
        for key in ('caster_level','manifester_level','listed_caster_level'):
            result['requirements'][key]=max(result['requirements'][key],requirement[key])
        for key in ('feats','spells','other','source_requirements'):
            for item in requirement[key]:
                if item not in result['requirements'][key]:result['requirements'][key].append(item)
    if template and equipment['kind'] in template['category']:
        result['requirements']['other']+=template['requirements']
    if equipment.get('ammunition'):
        warnings.append(_issue('ammunition_launcher','Launcher and ammunition enhancement bonuses do not stack; use the higher bonus. Destruction and recovery follow ammunition rules.'))
    prices={'market_gp':money(mundane+magic+enchantment_surcharge),'mundane_gp':money(mundane),'magic_gp':money(magic),
            'enchantment_surcharge_gp':money(enchantment_surcharge),
            'craft_gp':money(mundane+magic/2+enchantment_surcharge-affinity_discount),'craft_xp':str(sum(_xp(c['magic_gp']) for c in components)),'craft_xp_exact':money(magic/25),'craft_days':days,
            'craft_affinity_discount_gp':money(affinity_discount),
            'upgrade_market_gp':None,'upgrade_craft_gp':None,'upgrade_xp':None,'upgrade_days':None}
    if allow_existing and config.get('existing') is not None and not errors:
        existing=config['existing']
        if not isinstance(existing,dict):errors.append(_issue('invalid_existing','Existing item must be an object.'))
        else:
            before_config={k:v for k,v in config.items() if k not in ('existing','enhancement','abilities','secondary','shield_weapon','armor_spikes','masterwork')}
            before_config.update(existing)
            for key in ('equipment_id','material','size','quantity','composite_strength','nonhumanoid','craft_template'):
                if key in existing and existing[key]!=config.get(key,{'material':'standard','size':'M','quantity':50 if equipment.get('ammunition') else 1,'composite_strength':0,'nonhumanoid':False}.get(key)):
                    errors.append(_issue('existing_base_changed','An upgrade cannot replace the existing physical base.',field=key))
            before_config.setdefault('enhancement',0);before_config.setdefault('abilities',[])
            before=_calculate(before_config,abilities,False,attached)
            if not before['valid']:errors.extend(before['errors'])
            else:
                _preserve_upgrade(config,existing,errors,abilities)
                for index,selection in enumerate(configurations):
                    prior=existing if index==0 else existing.get('secondary',{})
                    if not isinstance(prior,dict):continue
                    if selection.get('enhancement',0)<prior.get('enhancement',0) or not set(prior.get('abilities',[]))<=_included_abilities(selection.get('abilities',[]),abilities):
                        errors.append(_issue('upgrade_removes_enchantment','The upgrade must preserve existing enchantments.'))
                old=before['prices'];delta=magic-D(old['magic_gp'])
                if delta<0:errors.append(_issue('negative_upgrade','The new item is cheaper than the existing item.'))
                if D(prices['mundane_gp']) != D(old['mundane_gp']):
                    errors.append(_issue('existing_mundane_changed','Existing mundane items cannot retroactively become masterwork or change material.'))
                # Cold iron: each newly performed enhancement operation adds the
                # full surcharge, not XP/time (FAQ62–63). No charge for a no-op.
                upgrade_surcharge=D(0);upgrade_days=0;upgrade_xp=0
                prior_components={x['code']:x for x in before['components']}
                for part in components:
                    previous=prior_components.get(part['code'],{'magic_gp':'0'})
                    if previous.get('material') is not None and part['material']!=previous['material']:
                        errors.append(_issue('existing_base_changed','An upgrade cannot replace the existing physical base.',component=part['code']))
                    part_delta=D(part['magic_gp'])-D(previous['magic_gp'])
                    if part_delta<0:errors.append(_issue('upgrade_component_downgrade','An upgrade cannot reduce another component.'))
                    if part_delta>0:
                        upgrade_xp+=_xp(part_delta)
                        current_selection=config if part['code']=='primary' else config.get(part['code'],{})
                        prior_selection=existing if part['code']=='primary' else existing.get(part['code'],{})
                        added=set(current_selection.get('abilities',[]))-set(prior_selection.get('abilities',[]))
                        exempt=bool(added) and all(_effect_value(abilities.get(x,{}),'cold_iron_surcharge_exempt_ability') for x in added)
                        if current_selection.get('enhancement',0)!=prior_selection.get('enhancement',0):exempt=False
                        if not exempt:upgrade_surcharge+=D(part['enchantment_surcharge_gp'])
                        upgrade_days+=max(1,_ceil(part_delta/1000))
                upgrade_affinity=max(D(0),affinity_discount-D(old['craft_affinity_discount_gp']))
                prices.update(upgrade_market_gp=money(delta+upgrade_surcharge),upgrade_craft_gp=money(delta/2+upgrade_surcharge-upgrade_affinity),upgrade_xp=str(upgrade_xp),upgrade_xp_exact=money(delta/25),
                              upgrade_days=upgrade_days,upgrade_surcharge_gp=money(upgrade_surcharge))
    result['valid']=not errors
    result['prices']=prices if not errors else None
    result['rules_status']='verified_rules' if not errors else 'requires_review' if any('review' in e['code'] or 'ruling' in e['code'] for e in errors) else 'invalid'
    result['formulas']={'magic':'equivalent_bonus² × (2000 gp weapon; 1000 gp armor/shield) + fixed abilities',
                        'craft_gp':'mundane base + magical base / 2 + cold-iron enchantment surcharge', 'craft_xp':'floor(magical base / 25)',
                        'craft_days':'ceil(magical base / 1000), minimum 1 per independently crafted component',
                        'upgrade':'new magical base - existing magical base; no sale or resale assumption'}
    return result


def _included_abilities(ids,abilities):
    covered=set(ids)
    todo=list(ids)
    while todo:
        for key in abilities.get(todo.pop(),{}).get('included_abilities',[]):
            if key not in covered:covered.add(key);todo.append(key)
    return covered


def _preserve_upgrade(after,before,errors,abilities,path='primary'):
    """Price equality cannot authorize replacing an ability on another component."""
    if not isinstance(after,dict) or not isinstance(before,dict):return
    if type(after.get('enhancement',0)) is int and type(before.get('enhancement',0)) is int and after.get('enhancement',0)<before.get('enhancement',0):
        errors.append(_issue('upgrade_component_downgrade','An upgrade cannot reduce another component.',component=path))
    previous=before.get('abilities',[]);current=after.get('abilities',[])
    if isinstance(previous,list) and isinstance(current,list) and not set(previous)<=_included_abilities(current,abilities):
        errors.append(_issue('upgrade_removes_enchantment','The upgrade must preserve existing enchantments.',component=path))
    for field in ('material','equipment_id'):
        if field in before and field in after and before[field]!=after[field]:
            errors.append(_issue('existing_base_changed','An upgrade cannot replace the existing physical base.',field=field,component=path))
    for slot in ('secondary','shield_weapon','armor_spikes'):
        if before.get(slot):_preserve_upgrade(after.get(slot,{}),before[slot],errors,abilities,slot)


def calculate_forge(config, abilities=None):
    """Calculate a new item or additive upgrade without mutating input or data.

    Character feats/spells are prerequisites to check, not inferred approvals.
    Craft days are magical crafting days; mundane Craft checks are not modeled.
    """
    return deepcopy(_calculate(deepcopy(config),_abilities(abilities)))
