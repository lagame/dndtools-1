"""Source inventory for the supplied Complete Warrior / Adventurer editions."""
import hashlib
import json
from pathlib import Path
import re

from complete_equipment_source import find_header, joined

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/curadoria-equipamentos-proxima-etapa-20261230'
BASES = []


def register(book, kind, text):
    for line in text.strip().splitlines():
        key, en, pt = line.split('|')
        BASES.append(dict(key=book+'_'+key, book=book, rulebook_id=61 if book=='warrior' else 54,
                          kind=kind, en_heading=en, pt_heading=pt))


register('warrior', 'armor_enhancement', '''anti_impact|Anti-Impact|Anti-Impacto
axeblock|Axeblock|Anti-Cortante
hammerblock|Hammerblock|Anti-Concussão
spearblock|Spearblock|Anti-Perfurante''')
register('warrior', 'armor', 'unending|Armor of the Unending Hunt|Armadura da Caçada Infindável')
register('warrior', 'weapon_enhancement', '''blood_seeking|Blood Seeking|Sanguinária
deflecting|Deflecting|Deflexão
disarming|Disarming|Desarme
exit_wound|Exit Wound|Munição Perfurante
explosive|Explosive|Explosiva
knockback|Knockback|Derrubada
last_resort|Last Resort|Último Recurso''')
register('warrior', 'magic_weapon', '''burrowing|Burrowing Arrow|Flecha Penetrante
last_rider|Lance of the Last Rider|Lança do Cavaleiro Remanescente
oglien|Oglien’s Final Answer|Resposta Final de Oglien''')
register('warrior', 'wondrous', '''dawn|Bracers of Dawn|Braçadeiras da Aurora
dwarven_forge|Gauntlet of the Dwarven Forge|Manopla da Forja dos Anões
lassitude|Gauntlet of Lassitude|Manopla da Lassidão
utterdeath|Gauntlet of Utterdeath|Manopla da Erradicação
sacred|Sacred Scabbard|Bainha Sagrada
courage|Standard of Courage|Estandarte da Coragem
heroism|Standard of Heroism|Estandarte do Heroísmo
no_retreat|Standard of No Retreat|Estandarte da Fuga Impossível''')
register('warrior', 'material', '''silver|Pandemonic Silver|Prata do Pandemônio
susalian|Susalian Chainweave|Malha de Aço Susaliana
thinaun|Thinaun|Thinaun''')
register('warrior', 'weapon', '''blowgun|Blowgun, Greater|Zarabatana Grande
bolas|Bolas, Barbed|Boleadeira com Farpas
boomerang|Boomerang|Bumerangue
buckler_axe|Buckler-Axe, Dwarven|Machado-Broquel dos Anões
darts|Dart, Blowgun|Dardo de Zarabatana
greatbow|Greatbow|Arco Grande
composite_greatbow|Greatbow, Composite|Arco Grande Composto
greatspear|Greatspear|Lança Grande
double_hammer|Hammer, Double|Martelo Duplo
lajatang|Lajatang|Lajatang
lightblade|Lightblade, Elven|Lâmina Élfica Leve
mancatcher|Mancatcher|Apanhador
maul|Maul|Malho
dire_pick|Pick, Dire|Picareta Atroz
poleaxe|Poleaxe, Heavy|Alabarda Pesada
scourge|Scourge|Flagelo
thinblade|Thinblade, Elven|Lâmina Élfica Fina
tortoise|Tortoise Blade, Gnome|Lâmina da Tartaruga dos Gnomos
warmace|Warmace|Maça de Guerra''')
register('adventurer', 'weapon', '''barbed_dagger|Dagger, Barbed|Adaga Dentada
longaxe|Longaxe|Machado Longo
longstaff|Longstaff|Bordão Longo
quickblade|Rapier, Quickblade|Sabre Rápido
broadblade|Sword, Short, Broadblade|Gládio''')
register('adventurer', 'alchemy', '''blend|Blend Cream|Creme da Camuflagem
candle|Candle, Focusing|Vela do Foco
catstink|Catstink|Fedegato
fareye|Fareye Oil|Óleo de Vistalonga
flash|Flash Pellet|Pelota Luminosa
freeglide|Freeglide|Gel-Sabão
hawk|Hawk’s Ointment|Unguento da Águia
healer|Healer’s Balm|Bálsamo de Cura
keenear|Keenear Powder|Pó de Ouvidobom
lockslip|Lockslip Grease|Graxa de Engrenagem
draught|Nature’s Draught|Bebida Natural
softfoot|Softfoot|Passomacio
suregrip|Suregrip|Apertofirme''')
register('adventurer', 'device', '''retainer|Capsule Retainer|Porta-Cápsulas
tooth|Alchemical Tooth|Dente Alquímico
weapon_retainer|Weapon Capsule Retainer|Fort a-Cápsulas para Arma''')
register('adventurer', 'oral_capsule', '''antitoxin|Antitoxin Capsule|Cápsula de Antitoxina
ironman|Ironman Capsule|Cápsula do Vigor
leap|Leap Capsule|Cápsula do Salto
stability|Stability Capsule|Cápsula da Estabilidade
strongarm|Strongarm Capsule|Cápsula de Força
swiftstride|Swiftstride Capsule|Cápsula da Velocidade''')
register('adventurer', 'weapon_capsule', '''ghostblight|Ghostblight|Anti-Fantasma
quickflame|Quickflame|Chamas Instantâneas
quickfrost|Quickfrost|Gelo Instantâneo
quickspark|Quickspark|Faíscas Instantâneas
quicksilver|Quicksilver|Prata Instantânea''')
register('adventurer', 'tool', '''animal_kit|Animal Training Kit|Kit de Adestramento de Animais
balance|Balance Pole|Vara de Equilíbrio
camouflage|Camouflage Kit|Kit de Camuflagem
forgery|Forgery Kit|Kit de Falsificação
listening|Listening Cone|Cone de Audição
longspoon|Thieves’ Tools, Longspoon|Ferramentas de Ladrão de Longo Alcance
saddle|Saddle, Masterwork|Sela (Obra-Prima)''')
register('adventurer', 'instrument', '''drum|Drum|Tambor
fiddle|Fiddle|Rabeca
flute|Flute|Flauta
harp|Harp|Harpa
horn|Horn|Trompa
lute|Lute|Alaúde
lyre|Lyre|Lira
mandolin|Mandolin|Bandolim
panpipes|Pan Pipes|Flautas de Pã''')
register('adventurer', 'armor_enhancement', '''beastskin|Beastskin|Pele da Fera
focused|Focused|Concentração''')
register('adventurer', 'weapon_enhancement', '''sizing|Sizing|Tamanho Variável
deadly|Deadly Precision|Precisão Letal''')
register('adventurer', 'magic_weapon', '''deception|Blade of Deception|Lâmina Traiçoeira
songs|Bow of Songs|Arco das Canções
bowstaff|Bowstaff|Bordoarco
leopard|Claws of the Leopard|Garras de Leopardo
defense|Dagger of Defense|Adaga da Defesa
guerrilla|Guerrilla Spear|Lança Guerrilheira
songblade|Songblade|Canções''')
register('adventurer', 'ring', '''filcher|Filcher’s Friend|Amigo dos Gatunos
lockpicking|Lockpicking|Abrir Fechaduras''')
register('adventurer', 'wondrous', '''aberrant|Amulet of Aberrant Empathy|Amuleto da Empatia Aberrante
might|Armbands of Might|Braçadeiras do Poder
valor|Badge of Valor|Medalha da Bravura
eloquence|Choker of Eloquence|Gargantilha da Eloquência
obedience|Collar of Obedience|Coleira da Obediência
rulership|Crown of Steady Rulership|Coroa da Liderança Inabalável
snake|Flute of the Snake|Flauta da Serpente
maestro|Harp of the Immortal Maestro|Harpa do Maestro Imortal
effort|Headband of Conscious Effort|Tiara do Esforço Consciente
caltrops|Jumping Caltrops|Estrepes Saltadores
minstrel|Lute of the Wandering Minstrel|Alaúde do Menestrel Peregrino
muse|Mandolin of the Inspiring Muse|Bandolim da Musa Inspiradora
lies|Mask of Lies|Máscara das Mentiras
gallantry|Medal of Gallantry|Medalha da Galhardia
monocle|Monocle of Perusal|Monóculo do Comprador
papyrus|Papyrus of Deception|Papiro da Trapaça
draconic|Pendant of Draconic Empathy|Pingente da Empatia Dracônica
possum|Possum Pouch|Bolsa do Marsupial
stone|Rope of Stone|Corda de Pedra
sandals|Sandals of Harmonious Balance|Sandálias do Equilíbrio Harmonioso
scarf|Scarf of Warmth|Cachecol Caloroso
shawl|Shawl of Bewitching|Xale do Feitiço
spectacles|Spellsight Spectacles|Óculos da Visão Arcana
spool|Spool of Endless Rope|Carretel de Corda Infinita
strings|Strings of Spell Storing|Cordas de Armazenar Magia
stylus|Stylus of the Masterful Hand|Caneta da Caligrafia Magistral
trumpeter|Trumpeter’s Gift|Dom do Trompetista
tunic|Tunic of Steady Spellcasting|Túnica da Conjuração Serena
gasp|Vial of the Last Gasp|Frasco do Último Suspiro''')


def extract():
    sections=[]
    for book in ('warrior','adventurer'):
        for lang in ('en','pt'):
            rows=json.loads((OUT/f'{book}-{lang}-linhas.json').read_text(encoding='utf-8'))
            positions=[]
            for base in BASES:
                if base['book']!=book:continue
                subset=rows[:500] if book=='warrior' and base['key']=='warrior_disarming' else rows
                try:positions.append((find_header(subset,base[lang+'_heading']),base))
                except ValueError as error: print('HEADING',book,lang,str(error))
            positions.sort(key=lambda pair:pair[0])
            compounds={v.casefold() for v in re.findall(r'\b\w+(?:-\w+)+\b',' '.join(r['text'] for r in rows))}
            for index,(start,base) in enumerate(positions):
                end=positions[index+1][0] if index+1<len(positions) else len(rows)
                selected=rows[start:end];text=joined(selected,compounds)
                if base['kind'] in ('armor','magic_weapon','armor_enhancement','weapon_enhancement','wondrous','ring'):
                    # A magic entry ends with its own price/cost/weight sentence;
                    # section introductions after it are not part of this item.
                    marker='Price' if lang=='en' else 'Preço'
                    match=re.search(r'\b'+marker+r'.*?(?:\.(?=\s+[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ]|$)|$)',text,re.S)
                    if match:text=text[:match.end()]
                sections.append(dict(**base,language=lang,source_page=selected[0]['pdf_page']-(1 if lang=='en' else 4),
                                     text=text,rows=selected))
    (OUT/'secoes-extraidas.json').write_text(json.dumps(sections,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Bases',len(BASES),'sections',len(sections),'expected',2*len(BASES))


if __name__=='__main__':extract()
