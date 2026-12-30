"""Expand reviewed source descriptions into separately priced catalog records."""
import hashlib
import json
import re
from decimal import Decimal

from build_complete_equipment_package import OUT,BASES,reviewed_sources,metadata
from build_dmg_catalog_package import canonical_english
from complete_equipment_requirements import Requirements
from complete_equipment_tables import integrate


def variants(base,meta):
    key=base['key'];en=base['en_heading'];pt=base['pt_heading']
    if key in ('arcane_fury','arcane_vest'):
        prices=[26800,38800,58800,77600,95600] if key=='arcane_fury' else [1000,4000,9000,16000,25000]
        return [dict(suffix=str(i),en=en+f' +{i}',pt=pt+f' +{i}',price=str(price),bonus=i) for i,price in enumerate(prices,1)]
    if key=='arcane_chasuble':
        return [dict(suffix=degree,en=en+f', {degree}',pt=pt+f' ({degree_pt})',price=str(price),caster_level=cl,degree=degree,degree_pt=degree_pt) for degree,degree_pt,price,cl in [('lesser','menor',8000,6),('greater','maior',18000,9)]]
    if base['kind']=='metamagic_rod':
        kind=key.split('_',1)[1]
        prices={'chaining':[27200,108000,243000],'cooperation':[2700,10500,24300],'sculpting':[5400,21600,48600],'substitution':[2700,10500,24300]}[kind]
        result=[]
        for degree,pt_degree,price,limit in zip(['lesser','normal','greater'],['menor','normal','maior'],prices,[3,6,9]):
            energies=[('Acid','ácido'),('Cold','frio'),('Electricity','eletricidade'),('Fire','fogo')] if kind=='substitution' else [('','')]
            for energy,pt_energy in energies:
                name='Metamagic Rod, '+kind.title()+(f' ({energy}, {degree.title()})' if energy else f' ({degree.title()})')
                pt_name=('Bastão metamágico: substituir '+pt_energy if energy else 'Bastão metamágico: '+{'chaining':'corrente','cooperation':'cooperar','sculpting':'esculpir'}[kind])+f' ({pt_degree})'
                result.append(dict(suffix=degree+('_'+energy.lower() if energy else ''),en=name,pt=pt_name,price=str(price),spell_limit=limit,energy_en=energy.lower(),energy_pt=pt_energy,degree=degree,degree_pt=pt_degree))
        return result
    if base['kind']=='spellbook_enhancement':
        en='Spellbook, '+en;pt='Grimório: '+pt.replace('d›Água',"d’Água")
    elif base['kind']=='ring':en='Ring of '+en;pt='Anel '+('da ' if key=='arcane_theurgy' else 'do ')+pt
    elif base['kind']=='staff':
        if en.startswith('The '):en='the '+en[4:]
        en='Staff of '+en
        adjective=key.startswith(('divine_beatific_','divine_diabolical_','divine_saintly_','divine_wanton_'))
        prefix={'arcane_entrapment':'do ','arcane_ethereal_action':'da ','arcane_eyes':'dos ',
                'arcane_fiendish_darkness':'da ','arcane_mastery':'da ','arcane_night':'da ',
                'arcane_opening':'da ','arcane_skulls_staff':'dos ','arcane_transportation':'do ',
                'arcane_vision':'da ','divine_building':'da ','divine_fauna':'da ',
                'divine_gaol':'do ','divine_homeland':'da ','divine_hunting':'dos ',
                'divine_incarnation':'da ','divine_jetstream':'do ','divine_oaken':'do ',
                'divine_pain':'da ','divine_planar':'da ','divine_soul':'da ',
                'divine_storms':'das ','divine_true_belief':'da ','divine_vaporous':'da ',
                'divine_winds':'dos '}
        pt='Cajado '+('' if adjective else prefix[key])+pt
    if key=='arcane_mac_fuirmidh':pt=pt.replace('Citara','Cítara')
    return [dict(suffix='',en=en,pt=pt,price=meta.get('price_gp'))]


ARMOR={'arcane_crimson_coat','arcane_mithralmist_shirt','divine_fallen_leaves','divine_millennial'}
SHIELDS={'arcane_spiteful_imp','divine_resolute','divine_severed'}
MELEE={'divine_ancestral_virtue','divine_obeisance','divine_cudgel','divine_denial','divine_dawnstar','divine_hearthfire','divine_many','divine_desperate','divine_unerring','divine_ruby','divine_gnomes','divine_retribution','divine_thews','divine_virtue'}
SLOTS={
 'arcane_many_pockets':16,'arcane_spell_resistance':16,'arcane_book_blood':4,'arcane_chasuble':14,
 'arcane_dyrr':1,'arcane_lenses':9,'arcane_phoenix':12,'arcane_vest':15,
 'divine_champion':16,'divine_journey':10,'divine_last_breath':4,'divine_chromatic':4,
 'divine_dragonscale':13,'divine_executioner':12,'divine_blood_lord':11,'divine_talon':11,
 'divine_glitterdepth':14,'divine_platinum':12,'divine_purple_plume':12,'divine_map':4,
 'divine_pipes':4,'divine_ebonsilk':1,'divine_reversal':4,'divine_recluse':4,
 'divine_scrolls':4,'divine_unyielding':4,'divine_disembodied':15,'divine_crusade':15,
 'divine_ancient_lore':4,'divine_stilled_tongue':4,
 **{f'arcane_{key}':4 for key in ['fochluchan','mac_fuirmidh','doss','canaith','cli','anstruth','ollamh']}}

SOURCE_NOTES={
 'arcane_rug':(
     'The English PDF prints Spd 0 ft.; the supplied Portuguese edition prints Desl. 9 m. This catalog adopts 9 m (30 ft.) as an explicit editorial choice requested by the owner. No official erratum confirming that speed was found in the supplied errata. The separate command range remains 30 ft. (9 m).',
     'O PDF inglês imprime Spd 0 ft.; a edição portuguesa fornecida imprime Desl. 9 m. O catálogo adota 9 m (30 pés) como decisão editorial expressamente solicitada pelo proprietário. Não foi encontrada confirmação desse deslocamento na errata oficial fornecida. A distância para dar comandos continua sendo, separadamente, 9 m (30 pés).'),
 'arcane_curdled_death':(
     'The English original includes 6 HD in both the “4 to 6” and “6 or more” groups, while the Portuguese edition places only creatures with more than 6 HD in the last group. This overlap is unresolved in the supplied errata; the DM must decide the effect on a creature with exactly 6 HD.',
     'O original inglês inclui 6 DV tanto no grupo “4 a 6” quanto no grupo “6 ou mais”, enquanto a edição portuguesa reserva o último grupo para criaturas com mais de 6 DV. Essa sobreposição não é resolvida pela errata fornecida; o Mestre deve decidir o efeito sobre uma criatura com exatamente 6 DV.'),
 'divine_incarnation':(
     'Greater incarnation, incarnation and lesser incarnation are the names printed in this staff’s description, but no spells with these names are defined in the supplied Complete Divine or Player’s Handbook. The supplied official errata does not identify replacements. The price and printed names are preserved; use and creation require a ruling from the DM. No spell equivalence is assumed.',
     'Encarnação maior, encarnação e encarnação menor são os nomes impressos na descrição deste cajado, mas não há magias com esses nomes definidas nos exemplares fornecidos do Completo do Divino ou do Livro do Jogador. A errata oficial fornecida não identifica substituições. O preço e os nomes impressos foram preservados; uso e criação exigem uma decisão do Mestre. Nenhuma equivalência com outra magia foi presumida.'),
}


def general(base,lang,rules):
    key=base['key'];kind=base['kind'];paragraphs=[]
    if kind in ('potion_form','scroll_form'):
        paragraphs.append(('Alternate form of a '+('potion' if kind=='potion_form' else 'scroll')+'. Spell effect, caster level, price and components vary. Creation requires both the original creation feat and Craft Wondrous Item.' if lang=='en' else 'Forma alternativa de '+('poção' if kind=='potion_form' else 'pergaminho')+'. O efeito mágico, o nível de conjurador, o preço e os componentes variam. A criação exige o talento da forma original e Criar Item Maravilhoso.'))
        support='alternate'
    elif kind=='spellbook_enhancement':
        paragraphs.append('The listed fixed gp amount is a surcharge on the spellbook, not the price of a complete book.' if lang=='en' else 'O valor fixo em PO indicado é um acréscimo ao grimório, não o preço de um livro completo.')
        support='spellbooks'
    elif kind=='staff':
        paragraphs.append('A newly created staff has 50 charges and uses spell-trigger activation. It uses its wielder’s ability score and relevant feats; the wielder can use a higher personal caster level. See the complete staff rules below.' if lang=='en' else 'Um cajado recém-criado tem 50 cargas e usa ativação por gatilho de magia. Ele utiliza a habilidade e os talentos relevantes do portador; o portador pode usar seu próprio nível de conjurador quando este for maior. Consulte as regras completas de cajados abaixo.')
        support='staffs'
    elif kind=='relic':
        paragraphs.append('Relic: the listed market price is a treasure-design reference, not guaranteed shop availability. The divine spell slot must remain dedicated each day; True Believer also requires sufficient character level under the general relic rules.' if lang=='en' else 'Relíquia: o preço de mercado é referência para montar tesouros, sem garantia de compra em loja. O espaço de magia divina deve permanecer dedicado a cada dia; Fé Verdadeira também exige nível de personagem suficiente conforme as regras gerais de relíquias.')
        support='relics'
    else:support=None
    if support:
        url=rules[support]['url']
        if lang=='pt':url='/pt-br'+url
        paragraphs.append('"'+('Complete shared rules' if lang=='en' else 'Regras gerais completas')+'":'+url)
    if key in {f'arcane_{n}' for n in ['fochluchan','mac_fuirmidh','doss','canaith','cli','anstruth','ollamh']}:
        paragraphs.append('The negative level imposed by a bardic instrument never causes actual level loss and cannot be removed, even by restoration, while that instrument is held.' if lang=='en' else 'O nível negativo imposto por um instrumento bárdico nunca causa perda real de nível e não pode ser removido, nem com restauração, enquanto o instrumento for empunhado.')
    return '\n\n'.join(paragraphs)


def build(support_receipt=None,references_path=None):
    refs=json.loads((references_path or OUT/'referencias-producao-v2.json').read_text(encoding='utf-8'));sources=reviewed_sources()
    if support_receipt:
        receipt=json.loads(support_receipt.read_text(encoding='utf-8'))
        rules={r['key']:r for r in receipt.get('result',receipt)['entries']}
        assert all(not r.get('draft') for r in rules.values())
    else:
        rules={key:dict(url='/rules/DRAFT-'+key+'/',draft=True) for key in ['alternate','spellbooks','staffs','relics']}
        rules['spellbook_property']=dict(id='DRAFT')
        rules['wondrous_property']=dict(id='DRAFT_WONDROUS')
    requirements=Requirements(refs);entries=[]
    for base in BASES:
        key=base['key'];en=sources[key,'en'];pt=sources[key,'pt'];meta=metadata(en['text'])
        for variant in variants(base,meta):
            english=integrate(key,'en',en['text']);portuguese=integrate(key,'pt',pt['text'])
            english=english.replace(en['heading']+':',variant['en']+':',1)
            portuguese=portuguese.replace(pt['heading']+':',variant['pt']+':',1)
            weight_note=None
            if meta.get('weight'):
                kg=(Decimal(meta['weight'])*Decimal('0.45')).quantize(Decimal('0.01'))
                kg_pt=format(kg,'f').rstrip('0').rstrip('.').replace('.',',')
                # Retain the exact English pounds and use the site's established
                # PT convention, rather than contradicting the header's weight.
                replacement=f"Peso {meta['weight'].replace('.',',')} lb. ({kg_pt} kg pela conversão do catálogo a partir do original inglês)"
                match=re.search(r'\bPeso:?\s*[\d.,]+\s*kg\.?',portuguese)
                assert match,(key,'Printed Portuguese weight missing')
                weight_note=dict(before=match.group(0),after=replacement,reason='Preserve original English pounds and the catalog convention of 0.45 kg/lb consistently in the PT body and header.')
                portuguese=portuguese[:match.start()]+replacement+portuguese[match.end():]
            if variant['suffix']:
                spec=(f"This record is the {variant.get('degree',variant['suffix'])} variant"+(f" for {variant['energy_en']}" if variant.get('energy_en') else '')+f". Market price: {int(variant['price']):,} gp.")
                spec_pt=(f"Este registro corresponde à variante {variant.get('degree_pt','+'+variant['suffix'])}"+(f" de {variant['energy_pt']}" if variant.get('energy_pt') else '')+f". Preço de mercado: {int(variant['price']):,} PO.").replace(',','.')
                if 'spell_limit' in variant:
                    spec+=f" This rod affects spells of level {variant['spell_limit']} or lower."
                    spec_pt+=f" Este bastão afeta magias de {variant['spell_limit']}º nível ou inferior."
                english+='\n\n'+spec;portuguese+='\n\n'+spec_pt
            english+='\n\n'+general(base,'en',rules);portuguese+='\n\n'+general(base,'pt',rules)
            if key in SOURCE_NOTES:
                english+='\n\nh3. Source ambiguity\n\n'+SOURCE_NOTES[key][0]
                portuguese+='\n\nh3. Dúvida na fonte\n\n'+SOURCE_NOTES[key][1]
            kind=base['kind'];typ='ENH' if kind.endswith('_enhancement') else ('MUN' if kind=='material' else 'MAG')
            data=dict(resource='Item',name=canonical_english(variant['en']),type=typ,rulebook=55 if base['book']=='arcane' else 56,page=en['source_page'],price_gp=variant['price'],weight=meta.get('weight'),description=canonical_english(english.strip()))
            translated=dict(name=variant['pt'],description=portuguese.strip(),page=pt['source_page'])
            if key=='arcane_starmetal':data['price_gp']=None
            if key in ARMOR:data.update(body_slot='2',property='7' if key in ('arcane_mithralmist_shirt','divine_millennial') else '3')
            elif key in SHIELDS:data.update(body_slot='3',property='5')
            elif key in MELEE:data.update(body_slot='7',property='2')
            elif key=='divine_wintermoon':data.update(body_slot='7',property='8')
            elif key=='divine_raptor':data.update(body_slot='6',property='8')
            elif kind=='armor_enhancement':data['property']='3'
            elif kind=='weapon_enhancement':data['property']='2' if key=='arcane_skillful' else '1'
            elif kind=='spellbook_enhancement':data['property']=str(rules['spellbook_property']['id'])
            elif kind=='ring':data['body_slot']='5'
            elif key in SLOTS:data['body_slot']=str(SLOTS[key])
            if kind=='wondrous' or (kind=='relic' and any(feat in meta['requirements'] for feat in ('Craft Wondrous Item','Create Wondrous Item'))):
                data['property']=str(rules['wondrous_property']['id'])
            if 'price_bonus' in meta and meta['price_bonus'] is not None:data['price_bonus']=meta['price_bonus']
            if meta:
                data.update(aura={'Faint':'4','Moderate':'2','Strong':'1'}[meta['aura']],caster_level=variant.get('caster_level',meta['caster_level']))
                data['aura_schools']=[str(r['id']) for r in refs['schools'] if r['id']<=9 and r['name'].lower() in meta['schools'].lower()]
                if re.search(r'\bvar(?:ied|ious)\b',meta['schools']):data['aura_schools']=['26']
                if meta['cost_to_create']:
                    data['cost_to_create']=re.sub(r',\s+(?=\d)',',',meta['cost_to_create'])
                    match=re.search(r'\bCusto\s+(.+?)(?:;|\.(?:\s|$)|$)',pt['text'])
                    assert match,(key,'Portuguese cost missing')
                    translated['cost_to_create']=match.group(1).strip()
            root,feats,spells,extra=requirements.make(base,meta,sources,variant)
            if feats:data['required_feats']=feats
            if spells:data['required_spells']=spells
            if extra:
                assert max(map(len,extra))<=255,(key,extra)
                data['required_extra'],translated['required_extra']=extra
            assert max(len(variant['en']),len(variant['pt']))<=64,(key,variant)
            entry=dict(key=key+('_'+variant['suffix'] if variant['suffix'] else ''),base_key=key,en=data,pt_br=translated,
                       source_reference=f"{'Complete Arcane' if base['book']=='arcane' else 'Complete Divine'} p.{en['source_page']} (EN), p.{pt['source_page']} (PT-BR); supplied local editions",
                       source_review_pages=sorted({r['pdf_page']-1 for r in en['rows']}),source_pages=dict(en=en['source_page'],pt_br=pt['source_page']))
            if root:entry['creation_requirements']=root
            if weight_note:entry['weight_normalization']=weight_note
            if key=='divine_hunting':entry['source_reference']+='; official Complete Divine errata 2004-09-10, p.105 correction (spirit bear/wolf to phantom bear/wolf)'
            entries.append(entry)
    assert len(entries)==163,len(entries)
    assert sum(e['en']['rulebook']==55 for e in entries)==94
    package=dict(schema='dndtools.equipment-curation.v1',entries=entries,expected_existing=refs['existing_items'],
                 sources=json.loads((OUT/'fontes.json').read_text(encoding='utf-8')),draft=support_receipt is None)
    package['errata']=[dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (OUT/'CompArcaneErrata03162005.pdf',OUT/'CompDiv_Errata09102004.pdf')]
    path=OUT/('equipamentos-final.json' if support_receipt else 'equipamentos-rascunho.json')
    path.write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'referencias-sem-vinculo.json').write_text(json.dumps(requirements.unresolved,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Prepared',len(entries),'bilingual equipment records; unresolved creation references:',len(requirements.unresolved))
    print('Package SHA256',hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    import argparse
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--support-receipt',type=Path)
    parser.add_argument('--references',type=Path);args=parser.parse_args()
    build(args.support_receipt,args.references)
