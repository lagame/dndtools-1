"""Build the audited Forge layer without changing the live catalogue.

PDF extraction discovers fields; explicit audit decisions below bind those fields
to the pages actually inspected. Re-running this command never confers review on
new catalogue records. Unknown entries fail closed.
"""
from __future__ import annotations
import hashlib
import json
import re
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dndtools/dnd/tools/forge_data'
EVIDENCE = ROOT / '_artefatos-agentes/forge-data'
BOOK_KEYS = {73:'mic',4:'dmg',65:'xph',52:'boed',22:'pgf'}
AUDITED_SNAPSHOT_SHA256='ad15ab6ed42ef566bbf331578b3a11a28d30a4364babf745b9f1d93d5bb36564'
AUDITED_SOURCE_SHA256={
 'mic':'76e546b44ed188f0d4118799c65d44a2fb781d77182cb46d927f89e7a0942bac',
 'dmg':'a2fdd73c01062cd83fae33ff83283e88d6c42413c1d9a3f9de7a2399418bd941',
 'xph':'edb839b96c8f11136f641c976980a59b0094bbf08abf9ed05df8653649e2e541',
 'boed':'3b96cc83ffe16900224dc6c439cd7cef9540fc8a1ebd0425a91282983b71e708',
 'pgf':'8c83c97b39b860a05094aa4eafef241af9dd05bde068c159378fa852e1ba4af7'}
REVIEWED_PAGES = {'mic':list(range(5,8))+list(range(9,16))+list(range(28,47))+[225,233,234,235],
                  'dmg':list(range(217,227)), 'xph':list(range(161,168)),
                  'boed':[112,113,114], 'pgf':[120]}

def compact(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def sha(value):
    return hashlib.sha256(compact(value).encode()).hexdigest()

def clean(text):
    text = re.sub(r'(?<=\w)-\s*\n(?=\w)', '', text)
    return re.sub(r'\s+',' ',text.replace('\ufb01','fi').replace('\ufb02','fl')).strip()

def norm(name):
    return clean(re.sub(r'\[.*?\]|\(Weapon\)','',name,flags=re.I)).casefold()

def plain(text):
    text=re.sub(r'"([^"\n]+)":(?:https?://|/)[^\s|<>]+',r'\1',text)
    text=re.sub(r'<[^>]*>','',text)
    return html.unescape(text)

def restrictions(prop, item):
    p=prop.lower(); r={}
    category=['armor','shield'] if 'armor or shield' in p else ['armor'] if 'armor' in p else ['shield'] if 'shield' in p else ['weapon']
    if 'melee or thrown' in p:r['melee_or_thrown']=True
    elif 'melee' in p:r['melee']=True
    if 'ranged' in p and category==['weapon']:r['ranged']=True
    if 'projectile' in p:r['projectile_only']=True
    if 'bludgeoning' in p:r['damage_types']=['bludgeoning']
    elif 'piercing or slashing' in p:r['damage_types']=['piercing','slashing']
    elif 'piercing' in p:r['damage_types']=['piercing']
    elif 'slashing' in p:r['damage_types']=['slashing']
    if 'two-handed' in p:r['handedness']=['two_handed']
    elif 'light melee' in p:r['handedness']=['light']
    if 'light armor' in p:r['armor_weights']=['light']
    if 'metal armor' in p:r['requires_metal']=True
    if 'bow' in p:r['weapon_families']=['crossbow'] if p.strip()=='crossbow' else ['bow']
    if 'spear, shortspear' in p:r['weapon_families']=['spear','shortspear','longspear']
    # Restrictions stated in body/table, not represented by catalogue property.
    name=norm(item['name']);book=item['rulebook_id']
    if name=='ranged' and category==['shield']:r['excludes_tower_shield']=True
    if book==4:
        if name in ['keen']:r['damage_types']=['piercing','slashing']
        if name=='disruption':r.update(melee=True,damage_types=['bludgeoning'])
        if name=='vorpal':r.update(melee=True,damage_types=['slashing'])
        if name in ['dancing','defending','spell storing','mighty cleaving']:r['melee']=True
        if name=='returning':r['thrown_only']=True
        if name=='brilliant energy':r['melee_thrown_or_ammunition']=True
    if book==65 and name=='teleporting':r['thrown_only']=True
    return category,r

# Explicit MIC synergy edges checked against each entry and general rule p.225.
SYNERGIES = {7:[8],8:[6],10:[9],16:[15],15:[14],22:[21],272:[248],273:[263],275:[274],274:[166],
 579:[600],605:[604],608:[607],610:[609],621:[134],624:[148],628:[149],633:[632],638:[148],
 657:[656],661:[660],666:[665],668:[667],675:[674],676:[618],677:[618],679:[667],4:[3]}

def source_for(item, mic_entries, texts):
    key=BOOK_KEYS[item['rulebook_id']]
    name=norm(item['name'])
    if key=='mic':
        candidates=[e for e in mic_entries if norm(e['heading'])==name]
        if len(candidates)>1:
            armor='weapon' not in item['property_name'].lower()
            candidates=[e for e in candidates if (e['page']<20)==armor]
        if len(candidates)!=1:raise ValueError(('MIC identity',item['id'],name,len(candidates)))
        e=candidates[0];text=clean(e['text'])
        return text,e['page'],e['pages']
    pages=texts[key]; seq=sorted(map(int,pages)); joined='';positions=[]
    for page in seq:
        positions.append((len(joined),page)); joined+='\n'+pages[str(page)]
    searchname=re.sub(r'\s*\(Weapon\)','',item['name'],flags=re.I)
    pattern=re.compile(r'(?im)(?:^|\n)\s*'+re.escape(searchname).replace(r'\ ',r'\s+')+r':')
    found=list(pattern.finditer(joined))
    if len(found)>1:
        found=[min(found,key=lambda m:abs(max((p for pos,p in positions if pos<=m.end()),default=seq[0])-item['page']))]
    if len(found)!=1:raise ValueError(('source identity',item['id'],name,len(found)))
    start=found[0].start()+len(found[0].group())-len(found[0].group().lstrip()); page=max((p for pos,p in positions if pos<=start),default=seq[0])
    tail=joined[start:]
    # Every non-MIC property closes with its crafting/price stat block.
    end=re.search(r'(?is)\bPrice\s*\+?[\d,]+\s*(?:bonus|gp)[^.]*\.',tail)
    if item['id']==355:
        end=re.search(r'\bPrice\s*\+35,000\.',tail)
    if not end:raise ValueError(('source price',item['id']))
    tail=tail[:end.end()]
    lastpage=max((p for pos,p in positions if pos<=start+end.end()),default=page)
    return clean(tail),page,list(range(page,lastpage+1))

def build():
    if hashlib.sha256((OUT/'catalog_snapshot.json').read_bytes()).hexdigest()!=AUDITED_SNAPSHOT_SHA256:
        raise ValueError('Snapshot changed; new entries and deltas need an explicit source audit.')
    snapshot=json.loads((OUT/'catalog_snapshot.json').read_text(encoding='utf8'))
    sources=json.loads((OUT/'sources.json').read_text(encoding='utf8'))
    if {k:v['sha256'] for k,v in sources.items()}!=AUDITED_SOURCE_SHA256:
        raise ValueError('PDF version changed; previous visual review cannot be transferred.')
    entries=json.loads((EVIDENCE/'mic-entries.json').read_text(encoding='utf8'))
    for e in entries:
        if ' Price:' in e['heading']:
            e['heading'],extra=e['heading'].split(' Price:',1);e['text']='Price:'+extra+'\n'+e['text']
    texts={k:json.loads((EVIDENCE/f'{k}-pages.json').read_text(encoding='utf8')) for k in BOOK_KEYS.values()}
    items=[i for i in snapshot['items'] if i['type']=='ENH']
    if len(items)!=263:raise ValueError('Catalogue changed: perform a new audit before replacing this coverage.')
    abilities={};deltas=[]
    for item in items:
        ident=str(item['id']);key=BOOK_KEYS[item['rulebook_id']]
        text,page,pages=source_for(item,entries,texts)
        if not set(pages)<=set(REVIEWED_PAGES[key]):raise ValueError(('unreviewed pages',ident,pages))
        prop=item['property_name']
        if key=='mic':
            m=re.search(r'Property:\s*(.*?)(?:Caster Level:|Aura:|Activation:|Synergy Prerequisite:)',text)
            if m:prop=m.group(1).strip()
            price=re.search(r'Price(?: \(Item Level\))?:\s*\+([\d,]+)\s*(bonus|gp)',text)
            level=re.search(r'Caster Level:\s*(\d+)',text)
            req=re.search(r'Prerequisites:\s*(.*?)(?:Cost to Create:|$)',text)
        else:
            price=re.search(r'Price\s*\+?([\d,]+)\s*(bonus|gp)',text)
            if item['id']==355:price=re.search(r'Price\s*\+?([\d,]+)\s*(gp)',text.replace('Price +35,000.','Price +35,000 gp.'))
            level=re.search(r'\b(?:CL|ML)\s*(\d+)',text)
            req=re.search(r'(Craft (?:Magic|Psionic) Arms and Armor.*?)(?:;\s*Price)',text)
        if not price and item['id']!=334:raise ValueError(('price missing',ident,text[:250]))
        bonus=int(price[1].replace(',','')) if price and price[2]=='bonus' else 0
        fixed=str(int(price[1].replace(',',''))) if price and price[2]=='gp' else '0'
        cl=int(level[1]) if level else item['caster_level']
        if not req and item['id'] in SYNERGIES:
            base=next(i for i in items if i['id']==SYNERGIES[item['id']][0])
            base_text,_,_=source_for(base,entries,texts)
            req=re.search(r'Prerequisites:\s*(.*?)(?:Cost to Create:|$)',base_text)
            if not req and base['id'] in SYNERGIES:
                base=next(i for i in items if i['id']==SYNERGIES[base['id']][0])
                base_text,_,_=source_for(base,entries,texts)
                req=re.search(r'Prerequisites:\s*(.*?)(?:Cost to Create:|$)',base_text)
        if not req:raise ValueError(('requirements missing',ident))
        raw_req=req[1].strip().rstrip('.')
        category,r=restrictions(prop,item)
        source={'book_id':item['rulebook_id'],'book':item['rulebook']['name'],'page':page,'pages':pages,
                'pdf_pages':[p+sources[key]['printed_to_pdf_offset'] for p in pages],
                'pdf_sha256':sources[key]['sha256'],'url':item['url'],
                'edition':'D&D 3.5','source_key':key}
        source['visual_evidence']=[{'page':p,'image':f'{key}-{p}.png',
             'sha256':hashlib.sha256((EVIDENCE/f'{key}-{p}.png').read_bytes()).hexdigest()} for p in pages]
        trans=item.get('translation') or {}
        a={'id':ident,'catalog_id':item['id'],'name':item['name'],'name_pt':trans.get('name') or item['name'],
           'url':item['url'],'category':category,'bonus_equivalent':bonus,'fixed_gp':fixed,
           'price_mode':'bonus' if bonus else 'fixed','caster_level':cl,
           'level_kind':'manifester' if key=='xph' else 'caster',
           'restrictions':r,'requires_abilities':[str(i) for i in SYNERGIES.get(item['id'],[])],
           'requires_any_abilities':[],'synergy_replaces':[str(i) for i in SYNERGIES.get(item['id'],[])],
           'excludes':[],'effects':{},'manual_conditions':[],'usage_conditions':[],
           'creation_requirements':{'text':raw_req,'catalog_feats':item['required_feats'],
                 'catalog_spells':item['required_spells'],'catalog_links_are_not_boolean_logic':True,
                 'minimum_creator_level':None,'alignment':None,'other':[]},
           'description':item['description'],'description_pt':trans.get('description',''),
           'sources':[source],'source_excerpt_sha256':hashlib.sha256(text.encode()).hexdigest(),
           'review_status':'verified','review_scope':['identity','price','compatibility','synergy','creation_requirements'],
           'reviewer':'Codex /root/conclusao','selectable':True,
           'rules_text_verified':text,'catalog_description_is_not_approval':True}
        if item['page']!=page:deltas.append({'id':ident,'field':'source_page','catalog':item['page'],'verified':page})
        if item['id']!=334 and ((item['price_bonus'] or 0)!=bonus or str(int(item['price_gp'] or 0))!=fixed):
            deltas.append({'id':ident,'field':'price','catalog':[item['price_bonus'],item['price_gp']],'verified':[bonus,fixed]})
        if item['caster_level']!=cl:deltas.append({'id':ident,'field':'caster_level','catalog':item['caster_level'],'verified':cl})
        if a['requires_abilities'] and str(item['synergy_prerequisite_id']) not in a['requires_abilities']:
            deltas.append({'id':ident,'field':'synergy','catalog':item['synergy_prerequisite_id'],'verified':a['requires_abilities']})
        # The CL printed in a header is not automatically a minimum crafting CL.
        m=re.search(r'(?:creator must be (?:a caster|of)|(?:caster|manifester) level)\s*(?:of at least )?(\d+)',raw_req,re.I)
        if m:a['creation_requirements']['minimum_creator_level']=int(m[1])
        for alignment in ['good','evil','lawful','chaotic']:
            if re.search(r'creator must be '+alignment,raw_req,re.I):a['creation_requirements']['alignment']=alignment
        abilities[ident]=a
    enrich(abilities,sources)
    families={}
    for a in abilities.values():
        if not a.get('catalog_id'):continue
        family=norm(a['name']).replace('great dislocator','dislocator, great')+':'+','.join(a['category'])
        families.setdefault(family,[]).append(a['id'])
    for family,ids in families.items():
        for ident in ids:
            abilities[ident]['version_family']=family
            abilities[ident]['alternative_version_ids']=[i for i in ids if i!=ident]
            abilities[ident]['excludes']=sorted(set(abilities[ident]['excludes']+[i for i in ids if i!=ident]))
    for ident,a in abilities.items():
        a['description_plain']=plain(a['description']);a['description_pt_plain']=plain(a['description_pt'])
        req=a['creation_requirements'];text=req['text']
        req['source_feats']=[f for f in ['Craft Magic Arms and Armor','Craft Psionic Arms and Armor','Empower Spell','Spirited Charge','Precise Shot','Improved Sunder','Great Sunder'] if f in text]
        req['source_expression']=text
        req['spells_logic']='Alternatives and conjunctions remain explicit in source_expression; catalogue foreign keys are not a boolean expression.'
        if a.get('catalog_id'):
            known={f['name'] for f in req.get('catalog_feats',[])}
            if known!=set(req['source_feats']):
                deltas.append({'id':ident,'field':'creation_feat_links','catalog':sorted(known),'verified':req['source_feats']})
    for key,s in sources.items():
        s['visual_reviewed_pages']=REVIEWED_PAGES[key]
        s['reviewer']='Codex /root/conclusao'
        s['visual_review_scope']='Source paragraphs, price and crafting blocks; no automatic approval of extraction.'
    (OUT/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    document={'schema_version':1,'catalog_snapshot_sha256':hashlib.sha256((OUT/'catalog_snapshot.json').read_bytes()).hexdigest(),
              'catalog_coverage':263,'abilities':abilities}
    (OUT/'abilities.json').write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (OUT/'audit.json').write_text(json.dumps({'catalog_count':263,'reviewed_catalog_count':263,'catalog_deltas':deltas,
       'automatic_mutations':False,'sources':sources,'record_hashes':{i:sha(a) for i,a in abilities.items()}},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print({'catalog':len(items),'selectable':sum(a['selectable'] for a in abilities.values()),'deltas':len(deltas)})

def enrich(a,sources):
    # Complete, explicit rules which do not appear in the Property header.
    a['617']['requires_any_abilities']=['600','145','147','158']
    a['617']['synergy_replaces_any']=['600','145','147','158']
    a['617']['selection_options']={'energy':['acid','fire','cold','electricity']}
    a['617']['repeatable_per_option']='energy'
    a['617']['selectable']=False;a['617']['price_mode']='variant'
    a['617']['selection_reason']='Selecione a propriedade de energia à qual o surto está vinculado.'
    for energy,prereqs,label in [('acid',['600','579'],'ácido'),('fire',['145','146'],'fogo'),
                                 ('cold',['147','150'],'frio'),('electricity',['158','159'],'eletricidade')]:
        variant=json.loads(json.dumps(a['617']));variant.update(id=f'617:{energy}',name=f'Energy Surge ({energy})',
          name_pt=f'Surto de Energia ({label})',selectable=True,price_mode='bonus',requires_any_abilities=prereqs,
          synergy_replaces_any=prereqs,selection_options={},energy_type=energy)
        a[variant['id']]=variant
    a['55']['selectable']=False;a['55']['price_mode']='variant'
    a['55']['selection_reason']='Selecione o tipo de energia e sua resistência prévia.'
    energies={'acid':'ácido','cold':'frio','electricity':'eletricidade','fire':'fogo','sonic':'sônico'}
    for energy,label in energies.items():
        ids=[]
        for tier,cost,cl in [(10,18000,3),(20,42000,7),(30,66000,11)]:
            ident=f'source:dmg:energy-resistance:{energy}:{tier}';ids.append(ident)
            page=217 if energy=='acid' and tier<30 else 219 if energy=='sonic' or (energy=='fire' and tier>10) else 218
            a[ident]={'id':ident,'catalog_id':None,'name':f'{energy.title()} Resistance {tier}',
                 'name_pt':f'Resistência a {label} {tier}','url':'https://www.d20srd.org/srd/magicItems/magicArmor.htm',
                 'category':['armor','shield'],'bonus_equivalent':0,'fixed_gp':str(cost),'price_mode':'fixed',
                 'caster_level':cl,'level_kind':'caster','restrictions':{},'requires_abilities':[],
                 'requires_any_abilities':[],'synergy_replaces':[],
                 'excludes':[f'source:dmg:energy-resistance:{energy}:{t}' for t in [10,20,30] if t!=tier],
                 'effects':{'energy_resistance':{energy:tier}},'manual_conditions':[],'usage_conditions':[],
                 'creation_requirements':{'text':'Craft Magic Arms and Armor, resist energy','catalog_feats':[],
                    'catalog_spells':[],'minimum_creator_level':None,'alignment':None,'other':[]},
                 'description':f'Resists the first {tier} points of {energy} damage per attack.',
                 'description_pt':f'Resiste aos primeiros {tier} pontos de dano {label} por ataque.',
                 'sources':[{'book_id':4,'book':"Dungeon Master's Guide v.3.5",'page':page,'pages':[page],
                    'pdf_pages':[page+1],'pdf_sha256':sources['dmg']['sha256'],
                    'url':'https://www.d20srd.org/srd/magicItems/magicArmor.htm','edition':'D&D 3.5','source_key':'dmg'}],
                 'review_status':'verified','review_scope':['identity','price','compatibility','creation_requirements'],
                 'reviewer':'Codex /root/conclusao','selectable':True,'supplemental':True,
                 'supplement_reason':'Complete the existing MIC Energy Defense prerequisite without inventing a catalogue ID.'}
        variant=json.loads(json.dumps(a['55']));variant.update(id=f'55:{energy}',name=f'Energy Defense ({energy})',
            name_pt=f'Defesa de Energia ({label})',selectable=True,price_mode='bonus',requires_any_abilities=ids,
            selection_options={},energy_type=energy)
        a[variant['id']]=variant
    a['334']['selectable']=False;a['334']['price_mode']='variant'
    a['334']['selection_reason']='Selecione a resistência a poder: 13, 15, 17 ou 19.'
    for pr,bonus in [(13,2),(15,3),(17,4),(19,5)]:
        new=json.loads(json.dumps(a['334']));new.update(id=f'334:{pr}',name=f'Power Resistance ({pr})',name_pt=f'Resistência a Poder ({pr})',
             bonus_equivalent=bonus,price_mode='bonus',selectable=True,effects={'power_resistance':pr})
        new['excludes']=[f'334:{n}' for n in [13,15,17,19] if n!=pr];a[new['id']]=new
    for ident in ['151','634']:
        if ident in a:a[ident]['effects']={'critical_threat_multiplier':2,'nonstacking_group':'expanded_critical_threat'}
    a['160']['effects']={'extra_attack_full_attack':1,'nonstacking_group':'haste_extra_attack'}
    for ident,kind in [('145','fire'),('147','cold'),('158','electricity'),('600','acid')]:
        a[ident]['effects']['bonus_damage']={'dice':'1d6','type':kind,'activation':'command','critical_multiplied':False}
    for ident,kind in [('667','sonic'),('660','force'),('356','ectoplasmic')]:
        a[ident]['effects']['bonus_damage']={'dice':'1d4','type':kind,'activation':'command','critical_multiplied':False}
    for ident in ['598','343']:a[ident]['effects']['damage_bonus']=5
    a['153']['effects'].update(converts_damage_to_nonlethal=True,bonus_damage={'dice':'1d6','type':'nonlethal','activation':'continuous; suppressible by command','critical_multiplied':False})
    a['154']['effects']['range_multiplier']=2
    a['163']['effects']['thrown_range_ft']=10
    a['257']['effects'].update(armor_check_penalty_adjustment=-2,max_dex_adjustment=1)
    for ident in ['41','268']:a[ident]['effects']['arcane_spell_failure_adjustment']=-10
    for ident in ['258','335']:a[ident]['effects']['land_speed_enhancement_ft']=5
    for ident in ['259','336']:a[ident]['effects']['energy_resistance']={e:10 for e in ['acid','cold','electricity','fire','sonic']}
    a['300']['effects']['initiative_bonus']={'value':5,'type':'insight','condition':'weapon held'}
    a['299']['effects']['initiative_bonus']={'value':2,'type':'untyped','condition':'weapon wielded'}
    a['299']['effects']['conditional_damage_bonus']={'value':2,'condition':'surprise round and first round of combat'}
    # DMG burst prices are total +2; they do not require buying base energy twice.
    for ident,base in [('146','145'),('150','147'),('159','158')]:
        a[ident]['included_abilities']=[base];a[ident]['excludes'].append(base)
        a[ident]['effects']=json.loads(json.dumps(a[base]['effects']))
        a[ident]['effects']['critical_burst_damage']={'type':a[base]['effects']['bonus_damage']['type'],
              'by_critical_multiplier':{'2':'1d10','3':'2d10','4':'3d10'},'activation':'critical hit; base energy need not be active'}
    for ident in ['48']:
        a[ident]['excludes'].append('162');a['162']['excludes'].append(ident)
    for ident,item in a.items():
        name=norm(item['name']);req=item['creation_requirements']
        if name=='magebane':item['effects']['cold_iron_surcharge_exempt_ability']=True
        if name=='woodwalk':item['usage_conditions'].append('O usuário precisa da habilidade de classe Woodland Stride.')
        if name in ['aquan','auran','ignan','terran']:
            req['other'].append({'creator_subtype':{'aquan':'water','auran':'air','ignan':'fire','terran':'earth'}[name]})
        if name=='soulbound' or name.startswith('soulbound, greater'):
            req['other'].append({'essentia_pool':4 if 'greater' in name else 2})
        if name=='spell storing':req['minimum_creator_level']=12
        if name=='power storing':req['minimum_creator_level']=12
        if name=='power storing':req['minimum_creator_level_kind']='manifester'
        if item.get('level_kind')=='manifester':
            req['minimum_creator_level']=item['caster_level']
            req['minimum_creator_level_source']='Expanded Psionics Handbook, p. 161 (manifester-level requirement, distinct from magic item CL).'
        if name=='ki focus':req['other'].append({'creator_class':'monk'})
        if name=='spellblade':item['selection_options']={'spell':'single targeted spell; not area or effect'}
        if name in ['bane','fiercebane']:item['selection_options']={'creature':'one type or one humanoid/outsider subtype'}
        if name=='blueshine':req['other'].append({'skill':'Craft (alchemy)','ranks':5})
        if name=='styptic':req['other'].append({'skill':'Heal','ranks':10})
        if name=='divine wrath':req['other'] += [{'ability':'turn undead'},{'creator_alignment':'good'}]
        if name=='harmonizing':req['other'].append({'ability':'bardic music'})
        if name=='sacred' and item['sources'][0]['book_id']==52:req['other'].append({'ability_any':['turn undead','rebuke undead']})

if __name__=='__main__':build()
