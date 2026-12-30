"""Prepare the shared rules and taxonomy used by the two equipment packages."""
import hashlib
import json
from pathlib import Path
import re

from build_complete_equipment_package import OUT, reviewed_sources
from complete_equipment_source import joined, find_header
from build_dmg_catalog_package import canonical_english, staff_general_en, STAFF_GENERAL_PT, DMG_EN
from complete_equipment_tables import table


def between(text, first, last=None):
    start=text.index(first)
    return text[start:text.index(last,start) if last else len(text)].strip()


def tidy(text):
    text=re.sub(r'\s*•\s*','\n\n* ',text)
    return '\n\n'.join(re.sub(r'\s+',' ',part).strip() for part in text.split('\n\n') if part.strip())


def build():
    sections=reviewed_sources();sources=json.loads((OUT/'fontes.json').read_text(encoding='utf-8'))
    bodies={}
    for lang in ['en','pt']:
        rows=json.loads((OUT/f'arcane-{lang}-linhas-limpas.json').read_text(encoding='utf-8'))
        intro=joined(rows[:find_header(rows,'Magic Fruit' if lang=='en' else 'Frutas Mágicas')])
        intro=between(intro,'Everyone knows that potions' if lang=='en' else 'Todos sabem que as poções')
        scroll=sections[('arcane_wafers',lang)]['following_context']
        later=sections[('arcane_macrame',lang)]['following_context']
        contingent='A contingent spell is a single-use' if lang=='en' else 'Uma magia contingente é um efeito'
        books='Although most folks think of them' if lang=='en' else 'Embora a maioria das pessoas pense neles'
        alternate=intro+'\n\n'+scroll+'\n\n'+later[:later.index(contingent)].strip()
        # The scroll and potion examples have their own individual catalog entries.
        bodies[('alternate',lang)]=tidy(alternate)
        bodies[('contingent',lang)]=tidy(between(later,contingent,books))
        spellbooks=tidy(between(later,books))
        if lang=='pt':
            spellbooks=spellbooks.replace('protegidas contra togo','protegidas contra fogo').replace('dureza 8,13 pontos','dureza 8, 13 pontos')
            spellbooks=spellbooks.replace('sintonizar-se ao grimório embora seja','sintonizar-se ao grimório (embora seja')
            spellbooks=spellbooks.replace('pesa 12,5 kg','pesa 25 lb. (11,25 kg pela conversão do catálogo a partir do original inglês)')
            spellbooks=spellbooks.replace('um grimório comum é a soma','um grimório de construção incomum é a soma')
        headers=['Cover','Weight (lb.)','Hardness','Hit points','Cost (gp)'] if lang=='en' else ['Capa','Peso (lb.)','Dureza','Pontos de vida','Custo (PO)']
        cover=[['Leather',1,2,'+0',5],['Wood, thin',1,3,'+1',20],['Metal, soft',5,5,'+4',100],['Metal, hard',5,7,'+5',200],['Dragonhide',2,4,'+2',200],['Slipcase','+1','+1','+1','+20']]
        pages=[['Parchment',2,'+0',1,10],['Paper, linen',2,'+0',2,20],['Vellum',2,'+0',3,50],['Bone or ivory',4,'+0',4,100],['Metal foil',20,'+1',8,500]]
        if lang=='pt':
            for row,name in zip(cover,['Couro','Madeira fina','Metal macio','Metal duro','Couro de dragão','Estojo']):row[0]=name
            for row,name in zip(pages,['Pergaminho','Papel de linho','Velo','Osso ou marfim','Lâmina de metal']):row[0]=name
        spellbooks+=table(headers,cover)+table([('Pages (100)' if lang=='en' else 'Páginas (100)'),*headers[1:]],pages)
        spellbooks+='\n\n'+('Table 5-1 lists components, not complete spellbooks. Add the chosen cover and 100-page material; optional slipcase modifiers are additional. Magical protections are separate surcharges.' if lang=='en' else 'A Tabela 5-1 apresenta componentes, não grimórios completos. Some a capa escolhida e o material de 100 páginas; os modificadores do estojo opcional são adicionais. Proteções mágicas têm acréscimos separados.')
        bodies[('spellbooks',lang)]=spellbooks
        rows=json.loads((OUT/f'divine-{lang}-linhas-limpas.json').read_text(encoding='utf-8'))
        relic=joined(rows[:find_header(rows,'Armor of the Fallen Leaves' if lang=='en' else 'Adaga da Negação')])
        relic=between(relic,'A relic is a magic item' if lang=='en' else 'Uma relíquia é um item mágico')
        if lang=='pt':
            relic=relic.replace('por um clérigo que acredita','por um personagem que acredita')
            relic=relic.replace('sacrificar temporariamente uma magia especificada','sacrificar temporariamente um espaço de magia do nível especificado')
            relic=relic.replace('não poderá mais usar essa magia','não poderá mais usar esse espaço de magia')
            relic=relic.replace('Por exemplo, Jozan','O exemplo impresso a seguir diverge da ficha da estrela d’alva: a ficha específica exige um espaço de 7º nível, ou Fé Verdadeira com 13 DV. O catálogo segue essa ficha específica; o exemplo é preservado para documentar a divergência.\n\nPor exemplo, Jozan')
            relic=relic.replace('As relíquias geralmente não podem ser compradas','Se Jozan possuísse Fé Verdadeira, poderia igualmente usar a estrela d’alva a partir do 7º nível sem sacrificar um espaço de magia, segundo o exemplo original; veja a divergência com a ficha específica abaixo.\n\nAs relíquias geralmente não podem ser compradas')
            relic=relic.replace('As descrições a seguir indicam','O exemplo original usa um espaço de 4º nível para a estrela d’alva, mas a ficha específica da relíquia exige 7º nível ou Fé Verdadeira com 13 DV. Os registros deste catálogo seguem a exigência da ficha específica.\n\nAs descrições a seguir indicam')
            relic+='\n\nA recompensa sugerida no original para devolver uma relíquia perdida é metade de seu preço de mercado, sujeita à interpretação e à relação dos personagens com a igreja.'
        else:
            relic=relic.replace('For example, Jozan','The following original example conflicts with dawnstar’s specific entry, which requires a seventh-level slot or True Believer with at least 13 HD. The catalog follows that specific entry; the original example is retained to document the discrepancy.\n\nFor example, Jozan')
            relic+='\n\nThe original example uses a fourth-level slot for dawnstar, but the specific relic entry requires a seventh-level slot or True Believer with at least 13 HD. This catalog follows the specific entry.'
        bodies[('relics',lang)]=tidy(relic)
        staff=next(r['following_context'] for r in sections.values() if r['book']=='divine' and r['language']==lang and r['following_context'])
        bodies[('staffs',lang)]=tidy(staff)+'\n\n'+(staff_general_en() if lang=='en' else STAFF_GENERAL_PT.replace('Livro do Mestre, p. 243','original inglês do Livro do Mestre, p. 243'))
    definitions=[
        ('alternate','Alternate magic item forms','Formas alternativas de itens mágicos',55,137,139),
        ('contingent','Contingent spells','Magias contingentes',55,139,139),
        ('spellbooks','Spellbooks: use, construction and protection','Grimórios: uso, construção e proteção',55,139,141),
        ('relics','Relics: faith, use and availability','Relíquias: fé, uso e disponibilidade',56,91,92),
        ('staffs','Staffs: use and activation','Cajados: uso e ativação',56,104,104)]
    entries=[]
    for key,en,pt,book,start,end in definitions:
        slug=re.sub(r'[-\s]+','-',re.sub(r'[^\w\s-]','',en.lower())).strip('-_')
        entries.append(dict(key=key,resource='Rule',expected_slug=slug,en=dict(name=en,rulebook=book,page_from=start,page_to=end,section='',subsection='',body=canonical_english(bodies[key,'en'])),
                            pt_br=dict(name=pt,body=bodies[key,'pt']),source_reference=f"{'Complete Arcane' if book==55 else 'Complete Divine'} pp. {start}-{end}; supplied English and Portuguese editions"+('; Dungeon Master’s Guide (English) p.243' if key=='staffs' else '')))
    entries.append(dict(key='spellbook_property',resource='ItemProperty',expected_slug='spellbook',en=dict(name='Spellbook'),pt_br=dict(name='Grimório'),source_reference='Complete Arcane pp.140-141, spellbook enhancements'))
    entries.append(dict(key='wondrous_property',resource='ItemProperty',expected_slug='wondrous-item',en=dict(name='Wondrous item'),pt_br=dict(name='Item maravilhoso'),source_reference='Complete Arcane pp.147-150, wondrous item descriptions; Complete Divine pp.91-103, relics created with Craft Wondrous Item'))
    package=dict(schema='dndtools.equipment-support.v1',entries=entries,expected_existing=[],sources=[dict(file=Path(row['path']).name,sha256=row['sha256']) for row in sources.values()]+[dict(file=DMG_EN.name,sha256=hashlib.sha256(DMG_EN.read_bytes()).hexdigest())])
    (OUT/'suportes-rascunho.json').write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'suportes-conferencia.md').write_text('\n\n'.join(f"## {r['key']}\n\n{r['en'].get('body',r['en']['name'])}\n\nPT-BR\n\n{r['pt_br'].get('body',r['pt_br']['name'])}" for r in entries),encoding='utf-8')
    print('Prepared',len(entries),'support records')


if __name__=='__main__':build()
