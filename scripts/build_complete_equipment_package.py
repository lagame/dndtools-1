"""Source inventory and review drafts for Complete Arcane/Divine equipment."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from complete_equipment_source import columns,find_header,joined


ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/curadoria-equipamentos-complete-arcane-divine'
BASES=[]
END_MARKERS={
 'en':['Unlike potions, scrolls require','When a scroll is found in the course of a campaign,',
       'Though the introduction of new magic items to a campaign',
       'While most sorcerers and wizards rarely choose to wear armor,',
       'The following armors are usually preconstructed',
       'The following magic rings have powers and abilities',
       'Rods are scepterlike devices,', 'Metamagic rods hold the essence',
       'Few magic items are as distinctive', 'Although many of the items described here',
       'Instruments of the Bards:', 'Like the staffs described in Chapter 7',
       'Not all foes can be defeated by spells.'],
 'pt':['Ao contrário das poções,', 'Quando um pergaminho é encontrado',
       'Embora a introdução de novos itens mágicos',
       'Embora a maioria dos feiticeiros e magos raramente',
       'As armaduras a seguir geralmente são fabricadas',
       'Os anéis mágicos a seguir possuem poderes', 'Os bastões são instrumentos parecidos',
       'Esses bastões armazenam a essência', 'Poucos itens mágicos são tão característicos',
       'Embora muitos dos itens aqui descritos', 'Instrumentos Bárdicos:',
       'Assim como os equipamentos descritos no Capítulo 7',
       'Nem todos os inimigos podem ser derrotados com magias.'],
}
SOURCE_FIXES={
 'arcane_wafers':[('pode armazenar uma poção da mesma forma','pode armazenar uma magia da mesma forma','EN: stores a spell, not a potion inside the wafer.')],
 'arcane_starmetal':[('criaturas planares','criaturas extraplanares','EN explicitly says extraplanar creatures on the Material Plane.')],
 'arcane_book_energy_major':[('Preço +1.000 PO','Preço +3.000 PO','EN description and Table 5-2 give the major protection surcharge as +3,000 gp.'),
                             ('fogo ou sônicos','fogo e sônicos','EN protection applies to all five energy types, not a choice of one.')],
 'arcane_book_energy_minor':[('fogo ou sônicos','fogo e sônicos','EN protection applies to all five energy types, not a choice of one.')],
 'arcane_sculpting':[('24.300 PO (maior)','48.600 PO (maior)','EN greater rod costs 48,600 gp; PT repeats the substitution price.')],
 'arcane_eyes':[('Criar Bastão','Criar Cajado','EN requires Craft Staff, not Craft Rod.')],
 'arcane_mac_fuirmidh':[('Criar Armaduras e Armas Mágicas','Criar Item Maravilhoso','EN requires Craft Wondrous Item for this instrument.')],
 'arcane_canaith':[('Variada (tênue)','Variada (moderada)','EN aura is moderate, consistent with caster level 8.')],
 'arcane_dyrr':[('uma parede de lâminas giratórias','uma parede circular de lâminas giratórias','EN allows only the ringed wall form.')],
 'arcane_phoenix':[('asas encolhidas','asas abertas','EN describes wings unfurled.'),
                    ('as patas protegendo a testa','as patas protegendo as têmporas','EN places the legs at the temples, not the brow.')],
 'arcane_rug':[('o adversário ficará imobilizado','o tapete manterá o adversário agarrado','EN establishes a grapple hold, not the pinned condition.')],
 'arcane_stones':[('nâo é enviada','não é enviada','Portuguese spelling.'),
                  ('ciente de isso ocorreu','ciente de que isso ocorreu','Portuguese grammar.')],
 'arcane_mastery':[('cajado axiomático da repulsão +4','cajado axiomático repelente +4','Clouting is the Repelente weapon property, not the repulsion spell.'),
                   ('habilidade especial repulsão','habilidade especial repelente','Correct cross-reference to the preceding Clouting/Repelente entry.')],
 'divine_millennial':[('um camisão de cota de malha +3','uma cota de malha +3','EN base is chainmail, not chain shirt.'),
                     ('sob alguma iluminação','sob iluminação mais intensa que a iluminação fraca','EN fast healing requires better than shadowy illumination.'),
                     ('ND 10°','NC 10°','EN gives caster level 10, not challenge rating.')],
 'divine_fallen_leaves':[('Essa armadura completa selvagem +3','Essa armadura completa não metálica selvagem +3','EN explicitly specifies nonmetallic armor.'),
                          ('Custo 20.555 PO','Custo 20.775 PO','EN descriptive creation cost is 20,775 gp.')],
 'divine_ancestral_virtue':[('“zelar por ferimentos honrosos” (curar ferimentos leves)','“zelar por ferimentos honrosos” (curar ferimentos moderados)','EN personality refers to cure moderate wounds, matching its power list.'),
                            ('26. 780 PO','26.780 PO','Remove a spurious space in the printed cost.')],
 'divine_journey':[('conDragão azul experiente (ND 16) Três tesouros de 16º nível sobre a plataforma Desce Sobe Meio-dragão clérigo 15 cede','concede','Remove labels of the unrelated inset map embedded in the text extraction.')],
 'divine_seed_pouch':[('deTodo o complexo de cavernas tem magias tranca arcana superpostas Sobe Detritos leves 1 meio-dragão clérigo 12 e 3 meio-dragões ranger 6/algoz 6 Um quadrado = 1,5 m voto','devoto','Remove unrelated inset-map labels; preserve the sentence across the illustration.'),
                      ('não é divido','não é dividido','Portuguese spelling.')],
 'divine_map':[('sacrificar uma magia divina de 9º nível','sacrificar uma magia divina de 5º nível','EN requires a fifth-level slot; nine is the separate minimum HD condition.')],
 'divine_platinum':[('Santificar Relíquia, alterar forma','Santificar Relíquia, Criar Item Maravilhoso, alterar forma','Restore Craft Wondrous Item present in EN creation prerequisites.'),
                    ('a setes dragoas','a sete dragoas','Portuguese spelling.')],
 'divine_desperate':[('Esse sabre +2 torna-se um sabre afiado +4 quando seu portador atinge a metade de seus pontos de vida, e um sabre afiado dissonante +5 se o personagem estiver com menos de três quartos do seu total de pontos de vida.',
                      'Esse sabre afiado +2 torna-se um sabre afiado +4 quando seu portador estiver com menos da metade do seu total normal de pontos de vida, e um sabre afiado dissonante +5 se estiver com menos de um quarto desse total.',
                      'EN base weapon is keen, and the thresholds are strictly less than one-half and one-quarter of full normal hit points.')],
 'divine_severed':[('com +4 de bônus sempre, que a relíquia for atingida por um inimigo em combate','com +4 de bônus, uma vez por rodada, quando a relíquia for atingida por um inimigo em combate corpo a corpo','Restore EN once-per-round limit and melee trigger.')],
 'divine_virtue':[('Essa espada longa +3 dourada','Essa espada longa sagrada +3 dourada','EN weapon has the holy special ability, omitted in PT.')],
 'divine_retribution':[('lança do retomo +2','lança do retorno +2','Correct extracted property name.'),
                        ('Se o usuário foi atingido por um sucesso decisivo,','Se o usuário foi atingido por um sucesso decisivo desse adversário na rodada anterior,','Restore EN timing and identity of the critical-hit trigger.')],
 'divine_resolute':[('mitral soldadas, cada uma de cor diferente','mitral rebitadas, cada uma de tamanho diferente','EN specifies riveted strips of differing sizes.'),
                    ('escud o dos resolutos','escudo dos resolutos','Remove an extraction split.')],
 'divine_stilled_tongue':[('2d4 magias arcanas','2d4 magias de mago','EN specifies wizard spells, not all arcane lists.'),
                          ('Criar Item Maravilhoso, página secreta','Criar Item Maravilhoso, Escrever Pergaminho, página secreta','Restore Scribe Scroll required by EN.')],
 'divine_oaken':[('Criar Bastão','Criar Cajado','EN creation line explicitly requires Craft Staff.')],
 'divine_jetstream':[('andar no ar','caminhar no vento','EN spell is wind walk, not air walk.'),
                     ('Andar no ar','Caminhar no vento','EN spell is wind walk, not air walk.')],
 'divine_winds':[('apenas elementais do ar','apenas um elemental do ar Grande','EN limits this use to one Large air elemental.')],
 'divine_homeland':[('Adivinhação (moderada); Criar Cajado','Adivinhação (moderada); NC 11º; Criar Cajado','Restore caster level 11 printed in EN.'),
                    ('comunhão com o natureza','comunhão com a natureza','Correct extracted Portuguese spelling of the spell name.')],
 'divine_beatific_lesser':[('Preço 28.366 PO','Preço 28.266 PO','EN descriptive text is primary; Table 4-2 and PT differ by 100 gp.')],
 'divine_diabolical_lesser':[('Preço 28.366-PO','Preço 28.266 PO','EN descriptive text is primary; restore the amount and currency spacing.')],
 'divine_saintly_lesser':[('Preço 28.366 PO','Preço 28.266 PO','EN descriptive text is primary; Table 4-2 and PT differ by 100 gp.')],
 'divine_wanton_lesser':[('Preço 28.366 PO','Preço 28.266 PO','EN descriptive text is primary; Table 4-2 and PT differ by 100 gp.')],
}


def group(book,kind,text):
    for line in text.strip().splitlines():
        key,english,portuguese=line.split('|')
        BASES.append(dict(key=book+'_'+key,book=book,kind=kind,en_heading=english,pt_heading=portuguese))


group('arcane','potion_form','''fruit|Magic Fruit|Frutas Mágicas
tiles|Magic Tiles|Tabletes Mágicos
skulls|Skull Talismans|Crânios Talismãs
wafers|Spell Wafers|Hóstias Mágicas''')
group('arcane','scroll_form','''gemstone|Gemstone|Joia
incendiary|Incendiary|Incendiário
macrame|Macrame|Macramé''')
group('arcane','spellbook_enhancement','''book_energy_minor|Resistant to Energy (Minor)|Resistente a Energia (Menor)
book_energy_major|Resistant to Energy (Major)|Resistente a Energia (Maior)
book_glamered|Glamered|Encantado
book_pungent|Pungent|Pungente
book_levitating|Levitating|Levitante
book_waterproof|Waterproof|À Prova d›Água
book_trapped|Spelltrapped|Armadilha Mágica''')
group('arcane','material','''starmetal|Starmetal|Metal Estelar''')
group('arcane','armor_enhancement','''death_ward|Death Ward|Proteção Contra a Morte
magic_eating|Magic-Eating|Devoradora de Magias
proof_transmutation|Proof against Transmutation|À Prova de Transmutação''')
group('arcane','armor','''crimson_coat|Crimson Coat of Ilpharzz|Casaco Escarlate de Ilpharzz
mithralmist_shirt|Mithralmist Shirt|Camisão de Mitral das Névoas
spiteful_imp|The Spiteful Imp|O Diabrete Vingativo''')
group('arcane','weapon_enhancement','''clouting|Clouting|Repelente
magebane|Magebane|Anti-Mago
skillful|Skillful|Habilidosa''')
group('arcane','ring','''arcane_might|Arcane Might|Poder Arcano
lore|Lore|Conhecimento
spell_battle|Spell-Battle|Controle Mágico
theurgy|Theurgy|Teurgia''')
group('arcane','rod','''fury|Rod of Fury|Bastão da Fúria
interference|Rod of Interference|Bastão da Interferência
warlocks_scepter|Warlock’s Scepter|Cetro do Bruxo''')
group('arcane','metamagic_rod','''chaining|Metamagic, Chaining|Metamágico, Corrente
cooperation|Metamagic, Cooperation|Metamágico, Cooperar
sculpting|Metamagic, Sculpting|Metamágico, Esculpir
substitution|Metamagic, Substitution|Metamágico, Substituir''')
group('arcane','staff','''entrapment|Entrapment|Aprisionamento
ethereal_action|Ethereal Action|Ação Etérea
eyes|Eyes|Olhos
fiendish_darkness|Fiendish Darkness|Escuridão Demoníaca
mastery|Mastery|Maestria
night|Night|Noite
opening|Opening|Abertura
skulls_staff|Skulls|Crânios
transportation|Transportation|Transporte
vision|Vision|Visão''')
group('arcane','wondrous','''curdled_death|Aroma of Curdled Death|Aroma da Morte Coagulada
dreams|Aroma of Dreams|Aroma dos Sonhos
many_pockets|Belt of Many Pockets|Cinto de Muitos Bolsos
spell_resistance|Belt of Spell Resistance|Cinto da Resistência à Magia
book_blood|Book of Blood|Livro de Sangue
chasuble|Chasuble of Fell Power|Cásula do Poder Maligno
contract|Contract of Nepthas|Contrato de Nephtas
dust|Dust of Dispersion|Pó da Dispersão
dyrr|Dyrr’s Impervious Vestment|Roupa Impermeável de Dyrr
fochluchan|Fochluchan Bandore|Bandurra Fochluchana
mac_fuirmidh|Mac-Fuirmidh Cithern|Citara de Mac-Fuirmidh
doss|Doss Lute|Alaúde de Doss
canaith|Canaith Mandolin|Bandolim de Canaith
cli|Cli Lyre|Lira de Cli
anstruth|Anstruth Harp|Harpa de Anstruth
ollamh|Ollamh Harp|Harpa de Ollamh
lenses|Lenses of Darkness|Lentes da Escuridão
phoenix|Phoenix Helm|Elmo da Fênix
powder|Powder of the Black Veil|Pó do Véu Negro
rug|Rug of Welcome|Tapete de Boas-Vindas
stones|Sending Stones|Pedras Mensageiras
thought|Thought Bottle|Garrafa dos Pensamentos
vest|Vest of Resistance|Colete da Resistência''')
group('divine','relic','''fallen_leaves|Armor of the Fallen Leaves|Armadura das Folhas Mortas
raptor|Arrow, Raptor|Flecha Raptora
ancestral_virtue|Axe of Ancestral Virtue|Machado da Virtude Ancestral
champion|Belt of the Champion|Cinturão do Campeão
journey|Boots of the Unending Journey|Botas da Viagem Interminável
wintermoon|Bow of the Wintermoon|Arco da Lua Invernal
last_breath|Censer of the Last Breath|Incensário do Último Suspiro
obeisance|Chain of Obeisance|Corrente da Obediência
chromatic|Chromatic Rod|Bastão Cromático
dragonscale|Cloak, Dragonscale|Capa de Escamas de Dragão
cornucopia|Cornucopia of the Needful|Cornucópia dos Necessitados
cudgel|Cudgel that Never Forgets|Maça que Nunca Esquece
denial|Dagger of Denial|Adaga da Negação
dawnstar|Dawnstar|Estrela D’Alva
seed_pouch|Ehlonna’s Seed Pouch|Bolsa de Sementes de Ehlonna
pit|Enveloping Pit|Fosso Expansível
executioner|Executioner’s Hood|Capuz do Executor
blood_lord|Gauntlets of the Blood-Lord|Manoplas do Senhor do Sangue
talon|Gauntlet of the Talon|Manoplas com Garras
glitterdepth|Gem of the Glitterdepth|Gema das Profundezas Cintilantes
platinum|Helm, Platinum|Elmo de Platina
purple_plume|Helm of the Purple Plume|Elmo da Pluma Púrpura
hearthfire|Hooked Hammer of the Hearthfire|Martelo com Gancho da Lareira
map|Map of Unseen Lands|Mapa das Terras Desconhecidas
millennial|Millennial Chainmail|Cota de Malha Milenar
many|Morningstar of the Many|Maça-Estrela Múltipla
pipes|Pipes of Frenzied Revelry|Flauta do Delírio Amoroso
desperate|Rapier of Desperate Measures|Sabre das Medidas Desesperadas
unerring|Rapier of Unerring Direction|Sabre da Direção Infalível
ebonsilk|Robe of Ebonsilk|Robe de Seda Ébano
reversal|Rod of Reversal|Bastão da Reversão
recluse|Rod of the Recluse|Bastão do Recluso
ruby|Ruby Blade|Lâmina de Rubi
scrolls|Scrolls of Uncertain Provenance|Pergaminhos de Origem Incerta
sun|Shard of the Sun|Fragmento do Sol
resolute|Shield of the Resolute|Escudo dos Resolutos
severed|Shield of the Severed Hand|Escudo da Mão Amputada
gnomes|Skewer-of-Gnomes|Espeto para Gnomos
retribution|Spear of Retribution|Lança da Retribuição
unyielding|Staff of the Unyielding Oak|Cajado do Carvalho Inflexível
thews|Sword of Mighty Thews|Espada dos Músculos Poderosos
virtue|Sword of Virtue beyond Reproach|Espada da Virtude Irrepreensível
disembodied|Tabard of the Disembodied|Tabardo do Desincorporado
crusade|Tabard of the Great Crusade|Tabardo da Grande Cruzada
ancient_lore|Tome of Ancient Lore|Tomo do Conhecimento Antigo
stilled_tongue|Tome of the Stilled Tongue|Tomo da Língua Arrancada''')
group('divine','staff','''beatific_lesser|The Beatific, Lesser|Beatífico Menor
beatific_greater|The Beatific, Greater|Beatífico Maior
building|Building|Construção
diabolical_lesser|The Diabolical, Lesser|Diabólico Menor
diabolical_greater|The Diabolical, Greater|Diabólico Maior
fauna|Fauna|Fauna
gaol|The Gaol|Carcereiro
homeland|Homeland|Terra Natal
hunting|Hunting Spirits|Espíritos Caçadores
incarnation|Incarnation|Encarnação
jetstream|The Jetstream|Vendaval
oaken|Oaken Battle|Carvalho da Batalha
pain|Pain|Dor
planar|Planar Defense|Defesa Planar
saintly_lesser|The Saintly, Lesser|Santificado Menor
saintly_greater|The Saintly, Greater|Santificado Maior
soul|Soul-Ward|Proteção Espiritual
storms|Storms|Tempestades
true_belief|True Belief|Fé Verdadeira
vaporous|Vaporous Menace|Ameaça Vaporosa
wanton_lesser|The Wanton, Lesser|Dissoluto Menor
wanton_greater|The Wanton, Greater|Dissoluto Maior
winds|Winds|Ventos''')


def extract():
    sources=json.loads((OUT/'fontes.json').read_text(encoding='utf-8'))
    result=[]
    for book,first,last in [('arcane',138,151),('divine',92,107)]:
        for language in ['en','pt']:
            path=Path(sources[book+'-'+language]['path'])
            assert hashlib.sha256(path.read_bytes()).hexdigest()==sources[book+'-'+language]['sha256']
            start,end=(first,last) if language=='en' else (first+3,last+3)
            rows=columns(path,start,end,language)
            if book=='arcane' and language=='en':
                # Table 5-2 contains some Celestia labels; it interrupts the two
                # columns of running prose. Its values are curated separately.
                rows=[row for row in rows if not (row['pdf_page']==143 and row['bbox'][1]<360
                    or row['pdf_page']==144 and row['bbox'][1]<300)]
            compounds={word.casefold() for word in re.findall(r'\b\w+(?:-\w+)+\b','\n'.join(row['text'] for row in rows))}
            (OUT/(book+'-'+language+'-linhas-limpas.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
            positions=[]
            for base in BASES:
                if base['book']!=book:continue
                try:positions.append((find_header(rows,base[language+'_heading']),base))
                except ValueError as error:print('HEADING_REVIEW',book,language,str(error))
            positions.sort(key=lambda entry:entry[0])
            for index,(start,base) in enumerate(positions):
                end=positions[index+1][0] if index+1<len(positions) else len(rows)
                selected=rows[start:end]
                text=joined(selected,compounds)
                cuts=[text.index(marker) for marker in END_MARKERS[language] if marker in text]
                cutoff=min(cuts) if cuts else len(text)
                result.append(dict(key=base['key'],book=book,kind=base['kind'],language=language,
                    heading=base[language+'_heading'],source_page=selected[0]['pdf_page']-(1 if language=='en' else 4),
                    rows=selected,text=text[:cutoff].strip(),following_context=text[cutoff:].strip()))
    (OUT/'secoes-rascunho.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Source bases:',len(BASES),'matched source sections:',len(result))


def reviewed_sources():
    rows=json.loads((OUT/'secoes-rascunho.json').read_text(encoding='utf-8'))
    assert len(rows)==2*len(BASES)
    result={}
    for row in rows:
        text=row['text'];changes=[]
        if row['key']=='arcane_fury':
            text=re.sub(r'\s+',' ',text).replace('good/ law','good/law')
            if row['language']=='pt':text=text.replace(' Abjuração (forte);','\n\nAbjuração (forte);')
        if row['language']=='en':
            if row['key']=='arcane_rug':
                before='Spd 0 ft.';after='Spd 30 ft.'
                assert before in text
                text=text.replace(before,after)
                changes.append(dict(before=before,after=after,reason='Owner-requested editorial choice on 2026-12-30: preserve the Portuguese edition speed of 9 m. The English PDF prints 0 ft.; this divergence is documented, not presented as a confirmed official erratum.'))
            if row['key']=='divine_dawnstar':
                before='Cost 31,108 + 2,464 XP';after='Cost 31,108 gp + 2,464 XP'
                assert before in text
                text=text.replace(before,after)
                changes.append(dict(before=before,after=after,reason='Restore the omitted currency unit, explicitly confirmed as PO in the Portuguese creation-cost line.'))
            if row['key']=='divine_hunting':
                for before,after in [('Spirit bear','Phantom bear'),('Spirit wolf','Phantom wolf'),('spirit bear','phantom bear'),('spirit wolf','phantom wolf')]:
                    assert before in text
                    text=text.replace(before,after)
                    changes.append(dict(before=before,after=after,reason='Official Complete Divine errata, 2004-09-10, p.105.'))
            if row['key']=='divine_virtue':
                before='Heironeous divine spell slot or and either sacrifice an 8th-level have'
                assert before in text
                text=text.replace(before,'Heironeous and either sacrifice an 8th-level divine spell slot or have')
                changes.append(dict(before=before,after='Heironeous and either sacrifice an 8th-level divine spell slot or have',reason='Restore reading order around the illustrated sword, verified on EN p.102.'))
            if row['key']=='divine_desperate':
                assert text.endswith('; Cost.')
                text=text[:-len('; Cost.')]+'.'
                changes.append(dict(before='; Cost.',after='.',reason='The source ends with an empty Cost label; no creation amount is provided or inferred.'))
        if row['language']=='pt':
            for before,after,reason in SOURCE_FIXES.get(row['key'],[]):
                pattern=r'\s+'.join(re.escape(word) for word in before.split())
                assert re.search(pattern,text),(row['key'],before)
                text=re.sub(pattern,lambda _:after,text)
                changes.append(dict(before=before,after=after,reason=reason))
            if row['kind']=='staff' and 'Criar Varinha' in text:
                changes.append(dict(before='Criar Varinha',after='Criar Cajado',reason='EN requires Craft Staff rather than Craft Wand.'))
                text=text.replace('Criar Varinha','Criar Cajado')
            if 'Gari Glittergold' in text:
                changes.append(dict(before='Gari Glittergold',after='Garl Glittergold',reason='Proper deity name confirmed against EN.'))
                text=text.replace('Gari Glittergold','Garl Glittergold')
            if row['key']=='arcane_mastery':
                addition='Encantamento (forte); NC 17º; Criar Cajado, âncora dimensional, dominar monstro, imobilizar pessoa, cólera da ordem, repulsão, o criador deve ser Leal; Preço 223.000 PO.'
                assert 'NC 17' not in text
                text+='\n\n'+addition
                changes.append(dict(before='Creation statistics absent from PT entry.',after=addition,reason='Full creation line translated from EN p.146.'))
        text=re.sub(r'(?<![.!?:;])\n\n(?=[a-záàâãéêíóôõúç])',' ',text)
        if row['language']=='pt' and row['kind']=='relic':
            text,count=re.subn(r'sacrificar uma magia(?: divina)? d[eo] (\d+)([º°]) nível',
                              r'sacrificar um espaço de magia divina de \1\2 nível',text)
            if count:changes.append(dict(before='sacrificar uma magia [divina]',after='sacrificar um espaço de magia divina',reason='EN specifies a divine spell slot, not expending one prepared spell. Daily renewal is explained in the linked relic rule.'))
        text=re.sub(r'\s*•\s*','\n\n* ',text)
        text=re.sub(r'(\(\d+ charges?\)|\(\d+ cargas?\))\s+(?=[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ])',r'\1\n\n',text)
        if row['language']=='en':
            start=metadata(text).get('source_span')
            if start:text=text.replace(start,'\n\n'+start,1).strip()
        result[(row['key'],row['language'])]=dict(row,text=text,corrections=changes)
    return result


def metadata(text):
    found=list(re.finditer(r'\b(Faint|Moderate|Strong)\s+([^;]*);\s*CL\s*(\d+)(?:st|nd|rd|th)([^;]*);(.*?)\bPrice\s+(.+)',text,re.S))
    if not found:return {}
    match=found[-1];price=match.group(6)
    gp=re.match(r'\+?([\d,]+)\s*gp',price)
    bonus=re.match(r'\+(\d+)\s+bonus',price)
    weight=re.search(r'\bWeight\s+([\d.]+(?:-\d+/\d+)?)\s+lb',price)
    weight_value=weight.group(1) if weight else None
    if weight_value and '-' in weight_value:
        whole,fraction=weight_value.split('-');top,bottom=fraction.split('/')
        weight_value=str(int(whole)+int(top)/int(bottom))
    cost=re.search(r'\bCost\s+(.+?)(?:;|\.(?:\s|$)|$)',price)
    return dict(aura=match.group(1),schools=match.group(2),caster_level=int(match.group(3)),
        caster_level_qualifier=match.group(4).strip(),requirements=match.group(5).strip(' ;\n'),price_text=price.strip(),price_gp=gp.group(1).replace(',','') if gp else None,
        price_bonus=int(bonus.group(1)) if bonus else None,weight=weight_value,
        cost_to_create=cost.group(1).strip() if cost else '',source_span=match.group(0))


def review():
    sources=reviewed_sources();report=[];meta=[]
    for base in BASES:
        english=sources[(base['key'],'en')];portuguese=sources[(base['key'],'pt')]
        fields=metadata(english['text']);meta.append(dict(key=base['key'],kind=base['kind'],source_page=english['source_page'],**fields))
        report.extend(['## '+base['key'],f"EN p. {english['source_page']} / PT p. {portuguese['source_page']}",
            english['text'],'\nPT-BR:\n'+portuguese['text'],'\nFIELDS: '+json.dumps(fields,ensure_ascii=False),
            '\nCORRECTIONS: '+json.dumps(portuguese['corrections'],ensure_ascii=False),'\n---\n'])
    (OUT/'conferencia-integral-rascunho.md').write_text('\n\n'.join(report),encoding='utf-8')
    (OUT/'metadados-primarios.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'secoes-corrigidas.json').write_text(json.dumps(list(sources.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    print('Prepared',len(BASES),'bilingual source comparisons; metadata parsed for',sum('caster_level' in m for m in meta),'bases.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--extract',action='store_true');parser.add_argument('--review',action='store_true');args=parser.parse_args()
    if args.extract:extract()
    if args.review:review()
