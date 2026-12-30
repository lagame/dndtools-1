"""Printed headings in both supplied Adventurer editions, not later spell revisions."""
import json
import re
from build_warrior_adventurer_equipment import OUT
from complete_equipment_requirements import normalized

SPELLS = {}
for line in '''Absorb Weapon|142|143|Absorver Arma
Accelerated Movement|142|152|Movimentação Acelerada
Allegro|142|143|Allegro
Arrow Mind|143|144|Arquearia Mental
Arrow Storm|143|155|Tempestade de Flechas
Balancing Lorecall|143|149|Estimular Equilíbrio
Blade Storm|144|155|Tempestade de Lâminas
Bladeweave|144|155|Teia de Lâminas
Bloodhound|144|146|Cão de Caça
Branch to Branch|144|150|Galho em Galho
Cacophonic Shield|144|148|Escudo da Cacofonia
Cloak of the Sea|144|151|Manto dos Mares
Critical Strike|145|151|Golpe Decisivo
Daggerspell Stance|145|153|Postura das Adagas Místicas
Dirge of Discord|145|152|Melodia da Discórdia
Dissonant Chord|145|143|Acorde Dissonante
Distort Speech|145|147|Distorcer a Fala
Distract Assailant|146|148|Distrair Assaltante
Divine Insight|147|147|Compreensão Divina
Easy Climb|147|148|Escalada Fácil
Easy Trail|147|153|Rastro Fácil
Embrace the Wild|147|142|Abraçar a Natureza
Entangling Staff|147|145|Cajado Constritor
Exacting Shot|148|156|Tiro Exato
Expeditious Retreat, Swift|149|154|Recuo Acelerado Rápido
Fly, Swift|149|158|Voo Rápido
Focusing Chant|149|146|Canto da Concentração
Foebane|149|143|Arma Anti-Inimigos
Forestfold|149|142|Abraço da Floresta
Golem Strike|149|144|Atacar Golem
Grave Strike|150|145|Atacar o Túmulo
Guided Shot|150|156|Tiro Conduzido
Harmonic Chorus|150|154|Refrão Harmônico
Haste, Swift|151|158|Velocidade Rápida
Hawkeye|151|152|Olhos de Águia
Healing Lorecall|151|148|Estimular Cura
Healthful Rest|151|147|Descanso Saudável
Herald’s Call|151|146|Chamado do Arauto
Hindsight|151|152|Pós-Cognição
Hymn of Praise|152|151|Hino de Louvor
Improvisation|152|151|Improviso
Infernal Threnody|152|157|Trenodia Infernal
Insidious Rhythm|152|154|Ritmo Insidioso
Insightful Feint|153|150|Finta Visionária
Inspirational Boost|153|143|Ânimo Inspirador
Instant Locksmith|153|147|Chaveiro Instantâneo
Instant Search|153|145|Busca Instantânea
Invisibility, Swift|153|151|Invisibilidade Rápida
Iron Silence|153|154|Silenciar Metais
Joyful Noise|154|155|Sons Alegres
Listening Coin|154|152|Moeda Espiã
Listening Lorecall|154|148|Estimular Audição
Master’s Touch|154|156|Toque do Mestre
Mindless Rage|155|150|Fúria Insana
Nature’s Favor|155|145|Auxílio da Natureza
Nightstalker’s Transformation|155|157|Transformação Noturna
Protégé|155|153|Pupilo
Shadow Form|156|150|Forma de Sombra
Sniper’s Eye|156|158|Visão do Franco-Atirador
Sniper’s Shot|157|152|Mira do Franco-Atirador
Sonic Weapon|157|144|Arma Sônica
Spectral Weapon|157|144|Arma Espectral
Speechlink|157|158|Vínculo Fonético
Tactical Precision|157|153|Precisão Tática
Train Animal|157|157|Treinar Animal
Vine Strike|158|145|Atacar Vinhas
Wail of Doom|158|157|Uivo da Destruição
War Cry|158|145|Brado de Guerra
Wracking Touch|158|156|Toque Destruidor
Wraithstrike|158|151|Golpe da Aparição'''.splitlines():
    name,en_page,pt_page,pt_name=line.split('|')
    SPELLS[normalized(name)]=dict(name=name,en_page=int(en_page),pt_page=int(pt_page),pt_name=pt_name)


def verify_headings():
    for lang in ('en','pt'):
        rows=json.loads((OUT/f'adventurer-{lang}-titulos-magias.json').read_text(encoding='utf-8'))
        for spell in SPELLS.values():
            page=spell[lang+'_page']
            titles=' '.join(r['text'] for r in rows if r['page']==page)
            key=normalized(titles).replace(',','').replace('- ','-')
            target=normalized(spell['name' if lang=='en' else 'pt_name']).replace(',','')
            assert target in key,(spell,lang,titles)


def consumables():
    result=[]
    # Named rows and their printed spell levels/prices are primary evidence;
    # no unlisted class or caster-level variants are synthesized.
    text=(OUT/'adventurer-en-p131.txt').read_text(encoding='utf-8')
    matches=list(re.finditer(r'(\d)(?:st|nd|rd|th)-Level (Arcane|Divine) Spell',text))
    for i,match in enumerate(matches):
        block=text[match.end():matches[i+1].start() if i+1<len(matches) else len(text)]
        for name,price in re.findall(r'([^\n]+)\s*\n\s*([\d,]+) gp',block):
            if normalized(name) not in SPELLS:continue
            result.append(dict(kind='scroll',tradition=match[2].lower(),spell=SPELLS[normalized(name)],
                               level=int(match[1]),base_price=int(price.replace(',','')),source_page=131))
    oils=[('Healthful Rest',1,50,'potion'),('Exacting Shot',1,100,'oil'),('Iron Silence',2,300,'oil'),
          ('Nature’s Favor',2,300,'potion'),('Sonic Weapon',2,300,'oil'),('Train Animal',2,300,'potion'),
          ('Absorb Weapon',3,750,'oil'),('Entangling Staff',3,750,'oil')]
    for name,level,price,kind in oils:
        result.append(dict(kind=kind,spell=SPELLS[normalized(name)],level=level,base_price=price,source_page=130))
    text=(OUT/'adventurer-en-p132.txt').read_text(encoding='utf-8').split('WONDROUS ITEMS')[0]
    for name,price in re.findall(r'([^\n]+)\s*\n\s*([\d,]+) gp',text):
        if normalized(name) not in SPELLS:continue
        price=int(price.replace(',',''))
        result.append(dict(kind='wand',spell=SPELLS[normalized(name)],level=1 if price==750 else 2,base_price=price,source_page=132))
    assert len(result)==105,len(result)
    assert sum(r['kind']=='scroll' and r['tradition']=='arcane' for r in result)==52
    assert sum(r['kind']=='scroll' and r['tradition']=='divine' for r in result)==32
    return result


if __name__=='__main__':
    verify_headings()
    print('Native source headings confirmed EN/PT:',len(SPELLS),'consumables:',len(consumables()))
