"""Build separate bilingual equipment variants from the reviewed native sources."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from math import ceil

from build_warrior_adventurer_equipment import BASES, OUT
from warrior_adventurer_source_review import reviewed
from warrior_adventurer_spells import consumables, verify_headings
from build_complete_equipment_package import metadata
from complete_equipment_source import canonical_english
from complete_equipment_requirements import Requirements, condition, group, normalized

# Cost, Small damage, Medium damage, critical, range increment in ft,
# Medium weight in lb, damage type, wielding group. CW Table 4-6 / CAdv Table 4-1.
WEAPONS={
 'warrior_buckler_axe':(20,'1d4','1d6','×3',None,4,'slashing','light'),
 'warrior_lightblade':(50,'1d4','1d6','18–20/×2',None,1,'piercing','light'),
 'warrior_tortoise':(10,'1d4','1d6','19–20/×2',None,3,'piercing','light'),
 'warrior_maul':(15,'1d8','1d10','×3',None,20,'bludgeoning','one-handed'),
 'warrior_dire_pick':(30,'1d6','1d8','×4',None,12,'piercing','one-handed'),
 'warrior_scourge':(20,'1d6','1d8','×2',None,2,'slashing','one-handed'),
 'warrior_thinblade':(100,'1d6','1d8','18–20/×2',None,3,'piercing','one-handed'),
 'warrior_warmace':(25,'1d10','1d12','×2',None,10,'bludgeoning','one-handed'),
 'warrior_greatspear':(25,'1d10','2d6','×3',10,9,'piercing','two-handed'),
 'warrior_double_hammer':(70,'1d6/1d6','1d8/1d8','×3',None,18,'bludgeoning','two-handed'),
 'warrior_lajatang':(90,'1d6/1d6','1d8/1d8','×2',None,7,'slashing','two-handed'),
 'warrior_mancatcher':(20,'1d3','1d4','×2',None,8,'bludgeoning','two-handed'),
 'warrior_poleaxe':(20,'1d10','2d6','×3',None,15,'piercing or slashing','two-handed'),
 'warrior_blowgun':(15,'1d2','1d3','×2',10,2,'piercing','ranged'),
 'warrior_darts':(1,'—','—','—',None,Decimal('.5'),'—','ammunition'),
 'warrior_bolas':(10,'1d3','1d4','×2',10,3,'piercing','ranged'),
 'warrior_boomerang':(10,'1d3','1d4','×2',20,2,'bludgeoning','ranged'),
 'warrior_greatbow':(150,'1d8','1d10','×3',120,6,'piercing','ranged'),
 'warrior_composite_greatbow':(200,'1d8','1d10','×3',130,6,'piercing','ranged'),
 'adventurer_barbed_dagger':(35,'1d3','1d4','19–20/×2',None,1,'piercing','light'),
 'adventurer_broadblade':(75,'1d4','1d6','19–20/×2',None,3,'piercing','light'),
 'adventurer_quickblade':(75,'1d4','1d6','18–20/×2',None,3,'piercing','one-handed'),
 'adventurer_longaxe':(35,'1d10','1d12','×3',None,15,'slashing','two-handed'),
 'adventurer_longstaff':(15,'1d4/1d4','1d6/1d6','×2',None,6,'bludgeoning','two-handed'),
}
GEAR={
 'blend':(50,1,20),'candle':(100,1,25),'catstink':(50,None,20),
 'fareye':(25,None,20),'flash':(50,None,25),'freeglide':(20,None,20),
 'hawk':(50,None,25),'healer':(10,None,20),'keenear':(20,None,20),
 'lockslip':(50,None,20),'draught':(50,None,25),'softfoot':(50,1,20),'suregrip':(20,None,20),
 'retainer':(100,None,None),'tooth':(300,None,None),'weapon_retainer':(100,None,None),
 'antitoxin':(15,None,20),'ironman':(15,None,20),'leap':(15,None,25),
 'stability':(15,None,20),'strongarm':(125,None,35),'swiftstride':(15,None,35),
 'ghostblight':(100,None,35),'quickflame':(25,None,25),'quickfrost':(25,None,25),
 'quickspark':(25,None,25),'quicksilver':(50,None,30),
 'animal_kit':(75,15,None),'balance':(5,5,None),'camouflage':(40,5,None),
 'forgery':(40,5,None),'listening':(20,1,None),'longspoon':(80,3,None),
}
SKILLS={
 'creator must be an elf':'O criador deve ser um elfo.',
 'creator must have bardic music ability':'O criador deve possuir a habilidade música de bardo.',
 'creator must have bardic music class feature':'O criador deve possuir a característica de classe música de bardo.',
 'creator must have 5 ranks in Climb':'O criador deve possuir 5 graduações em Escalar.',
 'creator must be a spellcaster of at least 6th level':'O criador deve ser um conjurador de pelo menos 6º nível.',
 **{f'creator must have {r} ranks in Perform (string instruments)':f'O criador deve possuir {r} graduações em Atuação (instrumentos de corda).' for r in (5,10,15)},
}


def table(headers, rows):
    return '|_. '+'|_. '.join(headers)+'|\n'+'\n'.join('|'+'|'.join(map(str,row))+'|' for row in rows)


def weapon_statistics(key, lang):
    price,small,medium,critical,distance,weight,damage,hand=WEAPONS[key]
    pt=lang=='pt'
    kind={'slashing':'cortante','piercing':'perfurante','bludgeoning':'concussão',
          'piercing or slashing':'perfurante ou cortante','—':'—'}[damage] if pt else damage
    wield={'light':'leve','one-handed':'uma mão','two-handed':'duas mãos','ranged':'à distância','ammunition':'munição'}[hand] if pt else hand
    dist=(str(Decimal(distance)*Decimal('.3')).replace('.',',')+' m' if pt else str(distance)+' ft.') if distance else '—'
    rows=[('Preço' if pt else 'Cost',f'{price} '+('PO' if pt else 'gp')),
          ('Proficiência' if pt else 'Proficiency',
           ('Munição; segue a proficiência da zarabatana grande' if pt else 'Ammunition; uses greater blowgun proficiency') if key=='warrior_darts' else
           ('Exótica; consulte as exceções de empunhadura na descrição' if pt else 'Exotic; see specific handling exceptions in the description')),
          ('Dano (Pequena)' if pt else 'Damage (Small)',small),('Dano (Média)' if pt else 'Damage (Medium)',medium),
          ('Decisivo' if pt else 'Critical',critical),('Incremento de distância' if pt else 'Range increment',dist),
          ('Peso (Média)' if pt else 'Weight (Medium)',f'{weight} lb.'),('Tipo de dano' if pt else 'Damage type',kind),
          ('Grupo' if pt else 'Group',wield)]
    result=table(['Estatística','Valor'] if pt else ['Statistic','Value'],rows)
    result+='\n\n'+('Os dados da tabela são para armas Pequenas e Médias; o peso é da arma Média. Uma arma Pequena pesa metade e uma Grande o dobro.' if pt else 'Damage is listed for Small and Medium weapons; weight is for Medium weapons. Small weapons weigh half and Large weapons twice as much.')
    if key in ('warrior_mancatcher','warrior_boomerang'):
        result+='\n\n'+('Esta arma causa dano não letal.' if pt else 'This weapon deals nonlethal damage.')
    if key in ('warrior_greatspear','warrior_mancatcher','warrior_poleaxe'):
        result+='\n\n'+('Arma de haste (alcance): atinge a 3 m, mas não alvos adjacentes de tamanho apropriado, conforme as regras gerais de armas de haste.' if pt else 'Reach weapon: it can strike 10 feet away, but not adjacent targets, under the normal reach weapon rules.')
    if key=='warrior_darts':
        result+='\n\n'+('Preço e peso para um lote de 10 dardos. Os traços na tabela indicam que o dano e alcance dependem da zarabatana; não são valores zero.' if pt else 'Price and weight are for ten darts. Dashes in the source table refer to the blowgun’s damage and range; they are not zero values.')
    if key=='warrior_composite_greatbow':
        result+='\n\n'+('O preço-base é 200 PO, sem bônus de Força positivo. Cada ponto de bônus de Força acrescenta 200 PO; use as regras de arcos compostos para a graduação escolhida.' if pt else 'The base price is 200 gp, without a positive Strength rating. Each point of Strength rating adds 200 gp; apply the composite bow rules for the chosen rating.')
    return result


def material_table(key,lang):
    pt=lang=='pt'
    if key=='warrior_silver':
        rows=[('Leve / Light','0–10',10),('Moderado / Moderate','11–20',13),('Forte / Strong','21–30',16),
              ('Severo / Severe','31–50',19),('Tempestade / Windstorm','51–74',22),
              ('Furacão / Hurricane','75–174',25),('Tornado','175–300',28)]
        wind=table(['Vento','Velocidade (mph)','CD de Vontade'] if pt else ['Wind','Speed (mph)','Will save DC'],rows)
        costs=[('Arma leve cortante/perfurante' if pt else 'Light slashing/piercing weapon','+9.000 PO' if pt else '+9,000 gp'),
               ('Arma de uma mão ou uma cabeça de arma dupla' if pt else 'One-handed weapon or one head of a double weapon','+11.000 PO' if pt else '+11,000 gp'),
               ('Arma de duas mãos ou ambas as cabeças de arma dupla' if pt else 'Two-handed weapon or both heads of a double weapon','+13.000 PO' if pt else '+13,000 gp')]
        return wind+'\n\n'+table(['Peça','Acréscimo'] if pt else ['Item','Surcharge'],costs)
    if key=='warrior_susalian':
        rows=[('Armadura leve' if pt else 'Light armor',28000),('Armadura média' if pt else 'Medium armor',35000),('Armadura pesada' if pt else 'Heavy armor',42000)]
    else:
        rows=[('Arma leve' if pt else 'Light weapon',10000),('Arma de uma mão ou uma cabeça de arma dupla' if pt else 'One-handed weapon or one head of a double weapon',15000),('Arma de duas mãos ou ambas as cabeças de arma dupla' if pt else 'Two-handed weapon or both heads of a double weapon',20000)]
    return table(['Peça','Acréscimo (PO)'] if pt else ['Item','Surcharge (gp)'],[(name,'+'+str(cost)) for name,cost in rows])


def variants(base,meta):
    key=base['key'];name=base['en_heading'];pt=base['pt_heading']
    if key=='warrior_explosive':
        return [dict(suffix=tag,en=name+f' ({tag})',pt=pt+f' ({pt_tag})',bonus=bonus) for tag,pt_tag,bonus in [('melee','corpo a corpo',2),('ranged','à distância',3)]]
    if key=='adventurer_eloquence':
        return [dict(suffix=tag,en=name+f', {tag}',pt=pt+f' ({pt_tag})',price=str(price)) for tag,pt_tag,price in [('lesser','menor',6000),('greater','maior',24000)]]
    if key=='adventurer_weapon_retainer':
        return [dict(suffix=tag,en=en,pt=pt_name,price=str(price)) for tag,en,pt_name,price in [
            ('single','Weapon Capsule Retainer','Porta-cápsulas para arma',100),('triple','Triple Weapon Capsule Retainer','Porta-cápsulas para arma triplo',450)]]
    if key=='adventurer_longspoon':
        return [dict(suffix=tag,en=name+(', Masterwork' if tag=='masterwork' else ''),pt=pt+(' (obra-prima)' if tag=='masterwork' else ''),price=str(price)) for tag,price in [('normal',80),('masterwork',150)]]
    if key=='adventurer_saddle':
        return [dict(suffix=tag,en=f'Masterwork {tag.title()} Saddle',pt='Sela '+pt_tag+' (obra-prima)',price=str(price),weight=str(weight)) for tag,pt_tag,price,weight in [('military','militar',210,40),('riding','de montaria',180,30)]]
    if base['kind']=='instrument':return [dict(suffix='',en='Masterwork '+name,pt=pt+' (obra-prima)',price='100',weight='3')]
    if base['kind']=='ring':name='Ring of '+name;pt='Anel '+('Amigo dos Gatunos' if key.endswith('filcher') else 'de Abrir Fechaduras')
    if key=='warrior_darts':name='Blowgun Darts (10)';pt='Dardos de zarabatana (10)'
    if key=='adventurer_songblade':pt='Lâmina das Canções'
    return [dict(suffix='',en=name,pt=pt,price=meta.get('price_gp'))]


def creation(base,meta,refs):
    children=[];feats=[];spells=[]
    for token in re.split(r'[,;]\s*',' '.join(meta['requirements'].split())):
        token=token.strip().strip('†')
        if token in SKILLS:children.append(condition(token,SKILLS[token]));continue
        assert not token.startswith('creator'),(base['key'],token)
        kind='feat' if token.startswith(('Craft ','Forge ','Combat Casting')) else 'spell'
        node=refs.reference(kind,token,base['rulebook_id']);children.append(node)
        if node.get('target_id'):
            if kind=='spell':spells.append(str(node['target_id']))
            elif token.startswith(('Craft ','Forge ','Scribe ','Brew ')):feats.append(str(node['target_id']))
    return group('all',children),feats,spells


def consumable_entries(refs,requirements,support):
    result=[]
    for row in consumables():
        kind=row['kind'];spell=row['spell'];level=row['level'];base=row['base_price']
        multiplier=25 if kind=='scroll' else 750 if kind=='wand' else 50
        cl=base//(multiplier*level);assert cl*multiplier*level==base
        name=spell['name'];pt_name=spell['pt_name'];tradition=row.get('tradition')
        extra=1000 if name=='Hindsight' else 300 if name=='Nightstalker’s Transformation' else 0
        price=base+extra;cost=Decimal(base)/2+extra;xp=base//25
        days=1 if kind in ('potion','oil') else ceil(base/1000)
        prefix=(('Scroll, '+tradition.title()+': ','Pergaminho '+('arcano' if tradition=='arcane' else 'divino')+': ')
                if kind=='scroll' else {'wand':('Wand of ','Varinha de '),'potion':('Potion of ','Poção de '),'oil':('Oil of ','Óleo de ')}[kind])
        en_name=prefix[0]+name;pt_item=prefix[1]+pt_name
        leaf=requirements.reference('spell',name,54)
        assert leaf.get('reference',{}).get('page')==spell['en_page'],(name,'Confirm printed spell page before building final consumables')
        feat=requirements.reference('feat',{'scroll':'Scribe Scroll','wand':'Craft Wand','potion':'Brew Potion','oil':'Brew Potion'}[kind],6)
        children=[feat,leaf]
        if extra:
            children.append(dict(kind='component',cost_gp=str(extra),
                en=('Hourglass-shaped diamond worth at least 1,000 gp, consumed when scribing (Complete Adventurer pp.151–152).' if extra==1000 else 'Potion of cat’s grace, 300 gp, consumed when scribing (Complete Adventurer p.155; Dungeon Master’s Guide p.230).'),
                pt_br=('Diamante em formato de ampulheta de pelo menos 1.000 PO, consumido ao escrever (Completo do Aventureiro pp.151–152 EN / 152–153 PT).' if extra==1000 else 'Poção de agilidade do gato, 300 PO, consumida ao escrever (Completo do Aventureiro p.155 EN / 157 PT; Livro do Mestre p.230 EN).')))
        core='scrolls' if kind=='scroll' else 'potions' if kind in ('potion','oil') else None
        rule=next((r for r in refs['support_rules_existing'] if r['slug']==core),None) if core else None
        link='/'+'spells/complete-adventurer--54/'+next(r['slug']+'--'+str(r['id'])+'/' for r in refs['spells'] if r['id']==leaf['target_id'])
        en=f'This {kind} stores '+('one use of ' if kind!='wand' else '50 charges of ')+f'"{name}":{link}. Spell level {level}; caster level {cl}. '
        pt=('Este pergaminho' if kind=='scroll' else 'Esta varinha' if kind=='wand' else 'Esta poção' if kind=='potion' else 'Este óleo')+(' contém um uso de ' if kind!='wand' else ' contém 50 cargas de ')+f'"{pt_name}":/pt-br{link} ({name}). Nível da magia {level}; nível de conjurador {cl}. '
        en+=f'Spell definition: Complete Adventurer p.{spell["en_page"]} (English); p.{spell["pt_page"]} (Portuguese). Follow that spell’s targets, duration, saving throw and spell resistance; the stored effect is not an unrestricted bonus.'
        pt+=f'Definição da magia: Completo do Aventureiro p.{spell["en_page"]} (inglês), p.{spell["pt_page"]} (português). Aplique os alvos, duração, resistência e resistência à magia da versão citada; o efeito armazenado não é um bônus irrestrito.'
        if kind=='scroll':
            en+='\n\n'+tradition.title()+' spell-completion scroll, used once. Decipher the writing first. Normal use requires the right arcane/divine type, the spell on your class list and the requisite ability score; if your caster level is lower, apply the scroll caster-level check and possible mishap. Use Magic Device offers its own separate checks. Activation normally takes a standard action and provokes attacks of opportunity, or the longer casting time of the spell. The creator supplies consumed components when scribing; they are not paid again when reading.'
            pt+='\n\nPergaminho '+('arcano' if tradition=='arcane' else 'divino')+' de ativação por conclusão de magia, uso único. Decifre a escrita primeiro. O uso normal exige o tipo arcano/divino apropriado, a magia na lista de sua classe e a habilidade mínima; se seu nível de conjurador for inferior, aplique o teste de nível para pergaminhos e eventual acidente. Usar Instrumento Mágico oferece testes próprios. A ativação normalmente exige ação padrão e provoca ataques de oportunidade, ou o tempo de execução maior da magia. O criador fornece os componentes consumidos ao escrever; eles não são pagos novamente ao ler.'
        elif kind=='wand':
            en+='\n\nSpell-trigger activation, normally a standard action that does not provoke attacks of opportunity, or the longer casting time of the spell. The user must have the spell on a class list (even if not yet able to cast it), or meet Use Magic Device’s own requirements. A new wand has 50 charges and each use spends one. This is the new, fully charged version; a used wand has fewer charges.'
            pt+='\n\nAtivação por gatilho de magia, normalmente uma ação padrão que não provoca ataques de oportunidade, ou o tempo de execução maior da magia. O usuário precisa ter a magia na lista de uma classe (mesmo sem ainda conseguir conjurá-la), ou cumprir os requisitos próprios de Usar Instrumento Mágico. Uma varinha nova possui 50 cargas e cada uso consome uma. Este registro é da versão nova e totalmente carregada; uma varinha usada tem menos cargas.'
        else:
            en+='\n\nSingle-use '+kind+'. '+('Drink the potion' if kind=='potion' else 'Apply the oil to the eligible object')+' as a standard action that provokes attacks of opportunity. No spellcasting training is required. A potion treats the drinker as both caster and target; an oil follows the spell’s permitted object targets.'
            pt+='\n\n'+('Poção' if kind=='potion' else 'Óleo')+' de uso único. '+('Ingerir a poção' if kind=='potion' else 'Aplicar o óleo ao objeto permitido')+' exige uma ação padrão que provoca ataques de oportunidade. Não é necessário treinamento mágico. Uma poção trata quem a ingere como conjurador e alvo; um óleo segue os objetos-alvo permitidos pela magia.'
            if name in ('Nature’s Favor','Train Animal'):
                en+=' This spell affects animals; it is not a potion for arbitrary creature types.'
                pt+=' Esta magia afeta animais; não é uma poção para qualquer tipo de criatura.'
        if rule and rule.get('url'):
            url=rule['url']
            en+='\n\n"Complete format rules":'+url
            pt+='\n\n"Regras completas do formato":/pt-br'+url
        en+=f'\n\nMarket price: {price:,} gp; base spell price {base:,} gp'+(f' + {extra:,} gp in consumed components' if extra else '')+'.'
        pt+=f'\n\nPreço de mercado: {price:,} PO; preço-base da magia {base:,} PO'.replace(',','.')+(f' + {extra:,} PO em componentes consumidos'.replace(',','.') if extra else '')+'.'
        key=f'adventurer_{kind}_'+(tradition+'_' if tradition else '')+re.sub('[^a-z0-9]+','_',normalized(name)).strip('_')
        data=dict(resource='Item',type='MAG',rulebook=54,page=row['source_page'],name=canonical_english(en_name),price_gp=str(price),
            caster_level=cl,body_slot='4',description=canonical_english(en),cost_to_create=f'{cost:,.2f} gp + {xp} XP; {days} day'+('s' if days!=1 else ''),
            required_feats=[str(feat['target_id'])],required_spells=[str(leaf['target_id'])])
        if kind in ('scroll','wand'):data['activation']=str(support[kind]['id']) if support else 'DRAFT_'+kind
        translated=dict(name=pt_item,page=row['source_page'],description=pt,
            cost_to_create=f'{cost:,.2f}'.replace(',','X').replace('.',',').replace('X','.')+f' PO + {xp} XP; {days} dia'+('s' if days!=1 else ''))
        result.append(dict(key=key,en=data,pt_br=translated,creation_requirements=group('all',children),
            source_review_pages=sorted({row['source_page'],spell['en_page'],152 if name=='Hindsight' else spell['en_page']}),
            source_reference=f"Complete Adventurer p.{row['source_page']} table; spell p.{spell['en_page']} EN / {spell['pt_page']} PT; DMG pp.213,229,238,245,287–288.",
            source_pages=dict(en=row['source_page'],pt_br=row['source_page']),spell=spell,base_price=base,component_cost=extra))
    return result


def build(support_receipt=None,references=None):
    sources=reviewed();refs=json.loads((references or OUT/'referencias-producao-iniciais.json').read_text(encoding='utf-8'))
    requirements=Requirements(refs)
    support={r['key']:r for r in json.loads(support_receipt.read_text(encoding='utf-8'))['result']['entries']} if support_receipt else {}
    def support_id(key):return str(support[key]['id']) if support else 'DRAFT_'+key
    entries=[]
    for base in BASES:
        key=base['key'];kind=base['kind'];en=sources[key,'en'];pt=sources[key,'pt']
        meta=metadata(en['text'])
        if kind in ('weapon','material','alchemy','device','oral_capsule','weapon_capsule','tool','instrument'):
            assert not meta,(key,'Unexpected magic metadata')
        else:assert meta,(key,'Missing magic metadata')
        for variant in variants(base,meta):
            texts={'en':en['text'],'pt':pt['text']};price=variant.get('price');weight=variant.get('weight',meta.get('weight'))
            if kind=='weapon':price=str(WEAPONS[key][0]);weight=str(WEAPONS[key][5])
            if key.startswith('adventurer_') and key[11:] in GEAR:
                price=variant.get('price') or str(GEAR[key[11:]][0]);weight=GEAR[key[11:]][1]
            for lang in ('en','pt'):
                prefix=base[lang+'_heading']+':'
                # find_header also supports a heading split around an illustration.
                colon=texts[lang].find(':')
                texts[lang]=(variant['en' if lang=='en' else 'pt']+texts[lang][colon:]) if colon>=0 else texts[lang]
                if kind=='weapon':texts[lang]+='\n\n'+weapon_statistics(key,lang)
                if kind=='material':
                    texts[lang]+='\n\n'+material_table(key,lang)+'\n\n'+('Os valores são acréscimos ao preço da peça, não preços de uma arma ou armadura completa. Um objeto só pode ser feito de um material especial, exceto armas duplas.' if lang=='pt' else 'These are surcharges on the item, not prices for a complete weapon or armor. An object can be made from only one special material, except double weapons.')
                if kind=='instrument':texts[lang]+='\n\n'+('Versão obra-prima: +2 de bônus de circunstância nos testes de Atuação com o instrumento (Livro do Jogador p.130). Os ajustes à música de bardo acima exigem tanto esta qualidade quanto a habilidade música de bardo. Preço de 100 PO e peso de 3 lb. da tabela geral de instrumentos obras-primas, Livro do Jogador p.128.' if lang=='pt' else 'Masterwork version: +2 circumstance bonus on Perform checks with the instrument (Player’s Handbook p.130). The bardic music adjustments above require both masterwork quality and the bardic music ability. The 100 gp price and 3 lb. weight follow the general masterwork instrument table, Player’s Handbook p.128.')
                if variant['suffix']:
                    texts[lang]+='\n\n'+('Este registro corresponde à variante: '+variant['pt']+'.' if lang=='pt' else 'This record is the '+variant['en']+' variant.')
                if kind in ('alchemy','device','oral_capsule','weapon_capsule','tool'):
                    label={'alchemy':'4–2','device':'4–3' if key!='adventurer_weapon_retainer' else '4–4','oral_capsule':'4–3','weapon_capsule':'4–4','tool':'4–5'}[kind]
                    texts[lang]+='\n\n'+('Preço: '+str(price)+' PO. Tabela '+label+'.' if lang=='pt' else 'Cost: '+str(price)+' gp. Table '+label+'.')
                    dc=GEAR.get(key[11:],(None,None,None))[2]
                    if dc:texts[lang]+=(' Ofícios (alquimia), CD '+str(dc)+'.' if lang=='pt' else ' Craft (alchemy) DC '+str(dc)+'.')
                shared=('doses' if kind=='alchemy' else 'oral' if kind=='oral_capsule' or key in ('adventurer_retainer','adventurer_tooth')
                        else 'weapon_capsules' if kind=='weapon_capsule' or key=='adventurer_weapon_retainer' else 'music' if kind=='instrument' else None)
                if shared:
                    url=support[shared]['url'] if support else '/rules/DRAFT-'+shared+'/'
                    if shared=='oral':
                        texts[lang]+='\n\n'+('Apenas criaturas vivas com anatomia discernível se beneficiam. Só é possível usar um porta-cápsulas OU um dente de cada vez, com uma cápsula. Uso: ação rápida com o dispositivo; sem ele, ação padrão. Recarregar exige ação de rodada completa e provoca ataques de oportunidade.' if lang=='pt' else 'Only living creatures with discernible anatomy benefit. Wear only one retainer OR tooth at a time, holding one capsule. Use is a swift action with the device, or a standard action without it. Reloading takes a full-round action and provokes attacks of opportunity.')
                    if shared=='weapon_capsules':
                        texts[lang]+='\n\n'+('Aplicável a armas corpo a corpo ou de arremesso, não de projétil. A cápsula não funciona como ataque direto. Aplicar com um porta-cápsulas instalado exige ação rápida, sem provocar ataques de oportunidade; sem ele, exige ação padrão e provoca ataques de oportunidade.' if lang=='pt' else 'For melee or thrown weapons, not projectile weapons. The capsule is not a direct attack. Applying it with an attached retainer takes a swift action without provoking attacks of opportunity; without one, it takes a standard action and provokes attacks of opportunity.')
                    texts[lang]+='\n\n"'+('Regras gerais completas' if lang=='pt' else 'Complete shared rules')+'":'+('/pt-br' if lang=='pt' else '')+url
            typ='ENH' if kind.endswith('_enhancement') else 'MAG' if meta else 'MUN'
            data=dict(resource='Item',name=canonical_english(variant['en']),type=typ,rulebook=base['rulebook_id'],
                      page=(154 if base['book']=='warrior' and kind=='weapon' else en['source_page']),
                      price_gp=price,weight=None if weight is None else str(weight))
            translated=dict(name=variant['pt'],page=(154 if base['book']=='warrior' and kind=='weapon' else pt['source_page']))
            if weight is not None:
                kg=Decimal(str(weight))*Decimal('.45')
                note=f"Peso {weight} lb. ({format(kg,'f').replace('.',',')} kg pela conversão do catálogo a partir do original inglês)"
                texts['pt']=re.sub(r'\b[Pp]eso:?\s*[\d.,]+\s*kg\.?',lambda _:note,texts['pt'])
            if kind=='weapon':data.update(body_slot='6' if key=='warrior_darts' else '7',property='5' if key in ('warrior_buckler_axe','warrior_tortoise') else '8' if WEAPONS[key][-1] in ('ranged','ammunition') else '2')
            elif kind=='material':data.update(property=support_id('material'))
            elif kind=='armor':data.update(body_slot='2',property='3')
            elif kind=='armor_enhancement':data['property']='5' if key=='adventurer_focused' else '4' if key in ('warrior_axeblock','warrior_hammerblock','warrior_spearblock') else '3'
            elif kind=='weapon_enhancement':data['property']='8' if key in ('warrior_blood_seeking','warrior_exit_wound','warrior_knockback') or key=='warrior_explosive' and variant['suffix']=='ranged' else '2' if key in ('warrior_deflecting','warrior_last_resort') or key=='warrior_explosive' and variant['suffix']=='melee' else '1'
            elif kind=='magic_weapon':data.update(body_slot='6' if key=='warrior_burrowing' else '7',property='8' if key in ('warrior_burrowing','adventurer_songs') else '1' if key=='adventurer_bowstaff' else '2')
            elif kind=='ring':data['body_slot']='5'
            elif kind=='wondrous':
                data['property']='10'
                slots={'warrior_dawn':8,'warrior_dwarven_forge':11,'warrior_lassitude':11,'warrior_utterdeath':11,
                       'adventurer_aberrant':14,'adventurer_might':8,'adventurer_eloquence':14,'adventurer_obedience':14,
                       'adventurer_rulership':12,'adventurer_effort':12,'adventurer_lies':9,'adventurer_monocle':9,
                       'adventurer_draconic':14,'adventurer_sandals':10,'adventurer_scarf':14,'adventurer_shawl':13,
                       'adventurer_spectacles':9,'adventurer_tunic':15}
                if key in slots:data['body_slot']=str(slots[key])
            if meta:
                data.update(aura={'Faint':'4','Moderate':'2','Strong':'1'}[meta['aura']],caster_level=meta['caster_level'])
                school_text=meta['schools'].lower().replace('transmutaion','transmutation')
                data['aura_schools']=[str(s['id']) for s in refs['schools'] if s['id']<=9 and s['name'].lower() in school_text]
                assert data['aura_schools'],(key,meta['schools'])
                if meta['price_bonus']:data['price_bonus']=variant.get('bonus',meta['price_bonus'])
                cost=meta['cost_to_create']
                if key=='adventurer_leopard':cost='19,305 gp + 1,520 XP'
                if cost:
                    data['cost_to_create']=cost
                    match=re.search(r'\bCusto(?: para criar)?\s+(.+?)(?:;|\.(?:\s|$)|$)',texts['pt'])
                    assert match,(key,'PT creation cost missing')
                    translated['cost_to_create']=match[1].strip()
                root,feats,spells=creation(base,meta,requirements)
                data['required_feats']=feats;data['required_spells']=spells
            for lang,fields in [('en',data),('pt',translated)]:
                fields['description']=canonical_english(texts[lang]) if lang=='en' else texts[lang]
            entry=dict(key=key+('_'+variant['suffix'] if variant['suffix'] else ''),base_key=key,en=data,pt_br=translated,
                source_reference=f"Complete {base['book'].title()} p.{en['source_page']} (EN), p.{pt['source_page']} (PT-BR); supplied local editions.",
                source_review_pages=sorted({data['page'],en['source_page'],*{r['pdf_page']-1 for r in en['rows'] if r['pdf_page']-1 <= (158 if kind=='weapon' and base['book']=='warrior' else en['source_page']+2)}}),
                source_pages=dict(en=en['source_page'],pt_br=pt['source_page']),
                corrections=en['corrections']+pt['corrections'])
            if meta:entry['creation_requirements']=root
            if kind=='weapon':
                table_page=154 if base['book']=='warrior' else 116
                entry['source_reference']+=f' Weapon statistics table p.{table_page}.'
                entry['source_review_pages']=sorted(set(entry['source_review_pages'])|{table_page})
            entries.append(entry)
    verify_headings()
    if references:entries+=consumable_entries(refs,requirements,support)
    package=dict(schema='dndtools.equipment-curation.v1',entries=entries,
        expected_existing=refs['existing_items'],sources=json.loads((OUT/'fontes.json').read_text(encoding='utf-8')),draft=not bool(support))
    (OUT/'equipamentos-descritos-rascunho.json').write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding='utf-8')
    existing={r['name'] for r in refs['existing_items'] if r['rulebook_id']==61}
    supplements=[r for r in entries if r['en']['rulebook']==61 and r['en']['name'] in existing]
    (OUT/'complementos-mundanos-revisados.json').write_text(json.dumps(supplements,ensure_ascii=False,indent=2),encoding='utf-8')
    for book,bid in [('warrior',61),('adventurer',54)]:
        selected=[r for r in entries if r['en']['rulebook']==bid and r not in supplements]
        assert len(selected)==(44 if bid==61 else 199 if references else 94),(book,len(selected))
        packet=dict(package,entries=selected,expected_existing=[r for r in refs['existing_items'] if r['rulebook_id']==bid])
        (OUT/f'equipamentos-{book}-revisados.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'referencias-sem-vinculo.json').write_text(json.dumps(requirements.unresolved,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Prepared described records',len(entries),'unresolved references',len(requirements.unresolved))
    return package


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--support-receipt',type=Path);parser.add_argument('--references',type=Path)
    args=parser.parse_args();build(args.support_receipt,args.references)
