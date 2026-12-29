"""Curate the illustrated DMG equipment using both supplied local editions.

The Portuguese OCR is not authoritative for numbers. Explicit translations and
tables below are checked against the English passages; illustrations never imply
an extra ability, a potion identity, a market price or a crafting prerequisite.
"""
import ast
import hashlib
import json
import re
from pathlib import Path

import fitz

from build_equipment_catalog_package import (ROOT, OUT, DMG_EN, DMG_PT, normalized_text,
                                            source_lines, write_json)


PT = {
'elven_chain': '''Cota de malha élfica: Esta cota de malha extremamente leve é feita de anéis muito finos de mitral. O deslocamento de quem a veste é de 9 m para criaturas Médias ou 6 m para criaturas Pequenas. Sua chance de falha de magia arcana é 20%, seu bônus máximo de Destreza é +4 e sua penalidade de armadura é -2. Ela é considerada uma armadura leve e pesa 20 lb. (9 kg, pela conversão do catálogo).

Sem aura (não mágica); preço 4.150 PO.''',
'holy_avenger': '''Vingadora sagrada: Esta espada longa de ferro frio +2 torna-se uma espada longa de ferro frio sagrada +5 nas mãos de um paladino.

Ela concede resistência à magia igual a 5 + o nível do paladino ao portador e a qualquer pessoa adjacente. Também permite que o portador use dissipar magia maior uma vez por rodada, como uma ação padrão, com o nível de classe do paladino. Só é possível usar a dissipação em área; as versões de dissipação direcionada e contramágica não estão disponíveis.

Abjuração forte; NC 18º; Criar Armaduras e Armas Mágicas, aura sagrada, o criador deve ser bom; preço 120.630 PO; custo 60.630 PO + 4.800 XP.''',
'flame_tongue': '''Língua flamejante: Esta é uma espada longa da explosão flamejante +1. Uma vez por dia, a espada pode disparar um raio de fogo contra um alvo a até 9 m, como um ataque de toque à distância. Se acertar, o raio causa 4d6 pontos de dano por fogo.

Evocação moderada; NC 12º; Criar Armaduras e Armas Mágicas, raio ardente e uma das magias lâmina flamejante, coluna de chamas ou bola de fogo; preço 20.715 PO; custo 10.515 PO + 816 XP.''',
'three_wishes': '''Anel dos três desejos: Este anel possui três rubis. Cada rubi armazena uma magia desejo, ativada pelo anel. Quando um desejo é utilizado, o rubi correspondente desaparece. Para um anel gerado aleatoriamente, jogue 1d3 para determinar quantos rubis restam. Quando todos os desejos são usados, o anel torna-se um item não mágico.

Evocação forte, se milagre for usado; NC 20º; Forjar Anel, desejo ou milagre; preço 97.950 PO; custo 11.475 PO + 15.918 XP.''',
'immovable_rod': '''Bastão imóvel: Este bastão é uma barra achatada de ferro com um pequeno botão em uma das pontas. Quando o botão é pressionado, como uma ação de movimento, o bastão permanece onde está, mesmo que isso desafie a gravidade. O proprietário pode erguê-lo ou posicioná-lo onde desejar, pressionar o botão e soltá-lo. Aventureiros usam o bastão para prender cordas, bloquear portas e diversas outras tarefas. Muitos consideram útil possuir mais de um. Vários bastões imóveis podem formar uma escada, embora apenas dois sejam necessários.

O bastão suporta até 8.000 lb. antes de cair. Se uma criatura tentar empurrá-lo, precisa obter sucesso em um teste de Força CD 30 para movê-lo até 3 m em uma rodada.

Transmutação moderada; NC 10º; Criar Bastão, levitar; preço 5.000 PO.''',
'staff_frost': '''Cajado de frio: Com um diamante reluzente em cada ponta, este cajado coberto de runas permite usar as seguintes magias:

* Tempestade glacial (1 carga)
* Muralha de gelo (1 carga)
* Cone glacial (2 cargas)

Evocação moderada; NC 10º; Criar Cajado, cone glacial, tempestade glacial e muralha de gelo; preço 56.250 PO.

Um cajado recém-criado possui 50 cargas. A ativação usa gatilho de magia, conforme as regras gerais de cajados do Livro do Mestre, p. 243.''',
'staff_earth_stone': '''Cajado da terra e pedras: Este cajado tem uma esmeralda do tamanho de um punho em sua ponta, brilhando com poder latente. Ele permite usar as seguintes magias:

* Criar passagens (1 carga)
* Mover terra (1 carga)

Transmutação moderada; NC 11º; Criar Cajado, mover terra e criar passagens; preço 80.500 PO.

Um cajado recém-criado possui 50 cargas. A ativação usa gatilho de magia, conforme as regras gerais de cajados do Livro do Mestre, p. 243.''',
'crystal_ball': '''Bola de cristal: Esta é a forma mais comum de instrumento de vidência: uma esfera de cristal de cerca de 15 cm de diâmetro. O personagem pode usá-la para enxergar a praticamente qualquer distância ou em outros planos de existência, como a magia vidência; um teste de Vontade CD 16 anula o efeito.

Certas bolas de cristal possuem poderes adicionais que podem ser usados, através do item, sobre o alvo observado. O preço principal desta ficha corresponde à versão básica; a tabela apresenta também as variantes do livro.

Adivinhação moderada; NC 10º; Criar Item Maravilhoso, vidência e quaisquer magias adicionais incorporadas ao item; peso 7 lb. (3,15 kg, pela conversão do catálogo).''',
'helm_brilliance': '''Elmo brilhante: Este elmo de aparência comum assume sua forma verdadeira e manifesta seus poderes quando o usuário o veste e pronuncia a palavra de comando. Feito de prata brilhante e aço polido, um elmo recém-criado possui dez diamantes, vinte rubis, trinta opalas de fogo e quarenta opalas. Sob luz intensa, ele cintila e reflete raios em todas as direções a partir das pontas adornadas de joias. As gemas têm as seguintes funções:

* Diamante: rajada prismática, CD 20 para os testes de resistência.
* Rubi: muralha de fogo.
* Opala de fogo: bola de fogo, 10d6 de dano, Reflexos CD 20 reduz à metade.
* Opala: luz do dia.

O elmo pode ser usado uma vez por rodada, mas cada gema realiza seu poder similar a magia apenas uma vez. Enquanto ainda houver joias não esgotadas, o elmo ativado também possui os poderes abaixo:

* Emite luz azulada quando há mortos-vivos a até 9 m. A luz causa 1d6 pontos de dano por rodada a todos esses mortos-vivos dentro do alcance.
* O usuário pode ordenar que qualquer arma que esteja empunhando se torne flamejante. Essa propriedade se soma às habilidades que a arma já possuir, exceto se ela já for flamejante. O comando demora 1 rodada para surtir efeito.
* Concede resistência a fogo 30. Essa proteção não se acumula com proteções semelhantes de outras fontes, como resistência a energia.

Quando todas as joias perdem a magia, o elmo perde seus poderes e as gemas viram pó sem valor. Remover uma joia a destrói.

Se uma criatura usando o elmo sofrer dano por fogo mágico, depois de considerar a proteção contra fogo, e falhar em um teste adicional de Vontade CD 15, as gemas restantes se sobrecarregam e detonam. Cada diamante restante produz uma rajada prismática que escolhe aleatoriamente uma criatura dentro do alcance, possivelmente o próprio usuário. Os rubis produzem muralhas de fogo em linhas retas que se estendem do usuário em direções aleatórias. As opalas de fogo produzem bolas de fogo centradas no usuário. As opalas e o próprio elmo são destruídos.

Aura forte e variada; NC 13º; Criar Item Maravilhoso, detectar mortos-vivos, bola de fogo, lâmina flamejante, luz, rajada prismática, proteção contra energia e muralha de fogo; preço 125.000 PO; peso 3 lb. (1,35 kg, pela conversão do catálogo).''',
'cloak_arachnida': '''Manto da aranha: Esta veste negra, bordada em seda com um padrão de teias, permite ao usuário escalar como se estivesse sob o efeito de patas de aranha. Também concede imunidade a aprisionamento por magias teia ou teias de qualquer tipo: o usuário pode atravessá-las à metade de seu deslocamento normal.

Uma vez por dia, o usuário pode conjurar teia. Ele também recebe +2 de bônus de sorte em todos os testes de Fortitude contra veneno de aranhas.

Conjuração e transmutação tênues; NC 6º; Criar Item Maravilhoso, patas de aranha e teia; preço 14.000 PO; peso 1 lb. (0,45 kg, pela conversão do catálogo).''',
'ioun_stones': '''Pedras iônicas: Estas pedras cristalinas flutuam no ar e precisam estar a até 90 cm do proprietário para funcionar. Ao adquirir uma pedra, o personagem deve segurá-la e soltá-la; ela então começa a orbitar sua cabeça a uma distância de 1d3 pés, isto é, 30 a 90 cm. Depois disso, é preciso agarrar ou capturar a pedra com uma rede para separá-la de seu proprietário. Ele pode recolhê-la voluntariamente para guardá-la, por exemplo enquanto dorme, mas perde seus benefícios durante esse período. As pedras têm CA 24, 10 pontos de vida e dureza 5.

A regeneração da pedra branco-pérola funciona como um anel de regeneração: só cura dano sofrido enquanto o personagem usa a pedra. As pedras lavanda-clara e lavanda com verde funcionam como um bastão de absorção, mas exigem uma ação preparada para absorver uma magia e não podem fornecer energia para conjurar magias. As magias armazenadas na pedra púrpura-vibrante precisam ser inseridas por um conjurador, mas qualquer pessoa pode usá-las, conforme as regras do anel do armazenamento de magias menor.

Aura moderada e variada; NC 12º; Criar Item Maravilhoso, o criador deve ser de pelo menos 12º nível. A tabela identifica as 16 variantes; não há um único preço para toda a família.''',
'periapt_health': '''Periapto da saúde: O usuário desta gema azul em uma corrente de prata fica imune a doenças, inclusive doenças sobrenaturais; consulte a Tabela 8–2: Doenças, do Livro do Mestre.

Conjuração tênue; NC 5º; Criar Item Maravilhoso, remover doença; preço 7.500 PO.''',
'robe_eyes': '''Robe dos olhos: Esta veste valiosa parece um robe comum até ser vestida. As dezenas de padrões mágicos semelhantes a olhos permitem ao usuário enxergar em todas as direções ao mesmo tempo. Ele também recebe visão no escuro de 36 m. O robe enxerga todas as formas de criaturas e objetos invisíveis ou etéreos a até 36 m.

O usuário recebe +10 de bônus de competência em testes de Procurar e Observar. Mantém seu bônus de Destreza na CA mesmo quando desprevenido e não pode ser flanqueado. Porém, não consegue desviar ou fechar os olhos diante de uma criatura com ataque visual.

Uma magia luz ou chama contínua conjurada diretamente sobre o robe o cega por 1d3 minutos. Luz do dia o cega por 2d4 minutos.

Adivinhação moderada; NC 11º; Criar Item Maravilhoso, visão da verdade; preço 120.000 PO; peso 1 lb. (0,45 kg, pela conversão do catálogo).''',
'scarab_protection': '''Escaravelho da proteção: Este objeto parece um medalhão de prata com formato de besouro. Se for segurado durante 1 rodada, surge uma inscrição que informa ao portador sua natureza protetora.

O possuidor recebe resistência à magia 20. O escaravelho também absorve ataques que drenam energia, como a pancada de uma cria vampírica; efeitos de morte, como dedo da morte; e efeitos de energia negativa, como infligir ferimentos críticos. Depois de absorver doze desses ataques, ele vira pó e é destruído.

Abjuração e necromancia fortes; NC 18º; Criar Item Maravilhoso, proteção contra a morte e resistência à magia; preço 38.000 PO.''',
'book_vile_darkness': '''Livro da escuridão perversa: Esta obra de maldade indescritível alimenta conjuradores divinos malignos, sejam leais e maus, neutros e maus ou caóticos e maus. Estudar todo o conteúdo exige uma semana. Depois disso, um conjurador maligno recebe +1 de bônus inerente em Sabedoria e um nível de experiência. Recebe XP suficiente para ficar no ponto médio entre o mínimo necessário para seu novo nível e o mínimo para o nível seguinte.

Personagens leais e neutros, neutros ou caóticos e neutros que toquem o livro sofrem 5d4 pontos de dano. Ler suas páginas torna-os malignos, a menos que passem em um teste de Vontade CD 13. Os convertidos procuram imediatamente um clérigo maligno para confirmar a nova tendência com penitência.

Conjuradores divinos que não sejam bons nem maus e leiam o livro perdem 2d6 × 1.000 XP, em um resultado de 01–50 em 1d%, ou tornam-se malignos sem receber seus benefícios, em um resultado de 51–100. Conjuradores divinos bons que examinem as páginas devem passar em Fortitude CD 16 ou morrer. Se sobreviverem, precisam passar em Vontade CD 15 ou sofrer confusão contínua, como a magia insanidade. Nesse último caso, mesmo com sucesso no teste, o personagem perde 20.000 XP menos 1.000 para cada ponto de Sabedoria. Esse cálculo nunca pode produzir ganho de XP.

Outros personagens bons sofrem 5d6 pontos de dano apenas por manusear o tomo. Se olharem seu interior, há 80% de chance de um planar maligno atacá-los naquela noite.

Evocação forte [mal]; NC 19º; peso 3 lb. (1,35 kg, pela conversão do catálogo). Trata-se de um artefato menor; o livro não fornece preço de mercado nem receita comum de fabricação.''',
}


SPECS = [
    # key, English heading/name, PT name, source PT page, price, weight, slot, aura, CL, schools
    ('elven_chain','Elven Chain','Elven chain','Cota de malha élfica',219,'4150','20',2,None,None,[]),
    ('holy_avenger','Holy Avenger','Holy avenger','Vingadora sagrada',228,'120630','4',7,1,18,[1]),
    ('flame_tongue','Flame Tongue','Flame tongue','Língua flamejante',228,'20715','4',7,2,12,[5]),
    ('three_wishes','Three Wishes','Ring of three wishes','Anel dos três desejos',232,'97950',None,5,1,20,[]),
    ('immovable_rod','Immovable Rod','Immovable rod','Bastão imóvel',234,'5000','5',4,2,10,[7]),
    ('staff_frost','Frost @245-1','Staff of frost','Cajado de frio',244,'56250','5',4,2,10,[5]),
    ('staff_earth_stone','Earth and Stone','Staff of earth and stone','Cajado da terra e pedras',245,'80500','5',4,2,11,[7]),
    ('crystal_ball','Crystal Ball','Crystal ball','Bola de cristal',248,'42000','7',4,2,10,[3]),
    ('helm_brilliance','Helm of Brilliance','Helm of brilliance','Elmo brilhante',252,'125000','3',12,1,13,[26]),
    ('cloak_arachnida','Cloak of Arachnida','Cloak of arachnida','Manto da aranha',258,'14000','1',13,4,6,[2,7]),
    ('ioun_stones','Ioun Stones','Ioun stones','Pedras iônicas',260,None,None,None,2,12,[26]),
    ('periapt_health','Periapt of Health','Periapt of health','Periapto da saúde',261,'7500',None,14,4,5,[2]),
    ('robe_eyes','Robe of Eyes','Robe of eyes','Robe dos olhos',263,'120000','1',1,2,11,[3]),
    ('scarab_protection','Scarab of Protection','Scarab of protection','Escaravelho da proteção',253,'38000',None,14,1,18,[1,6]),
    ('book_vile_darkness','Book of Vile Darkness','Book of vile darkness','Livro da escuridão perversa',278,None,'3',4,1,19,[5]),
    ('deck_many_things','Deck of Many Things','Deck of many things','Baralho das surpresas',276,None,None,4,1,20,[1,2,3,4,5,6,7,8]),
]


def en_text(section):
    text = normalized_text(section['lines'])
    text = re.sub(r'(?<![.!?:;])\n\n(?=[a-z])', ' ', text)
    text = text.replace('DC_30', 'DC 30')
    text = text.split('Helm of Comprehend Languages and Read')[0].rstrip()
    text = re.sub(r'\s*•\s*', '\n\n* ', text)
    return text


def canonical_english(text):
    # A negative sign is numeric data, not a Textile em dash. Preserve ranges.
    text = re.sub(r'(?<![\w/])[–−](?=\d)', '-', text)
    module = ast.parse((ROOT/'dndtools/dnd/utilities.py').read_text(encoding='utf-8'))
    function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'remove_special_chars')
    scope = {'re': re}
    exec(compile(ast.Module(body=[function], type_ignores=[]), 'canonical-source-normalization', 'exec'), scope)
    return scope['remove_special_chars'](text, strict=True)


def textile_table(headers, rows):
    return '\n\n|' + '|'.join('_. ' + h for h in headers) + '|\n' + '\n'.join('|'+'|'.join(map(str,row))+'|' for row in rows)


IOUN = [
    ('Clear','Spindle','Sustains creature without food or water','4000','Transparente','Fuso','Sustenta a criatura sem comida ou água'),
    ('Dusty rose','Prism','+1 insight bonus to AC','5000','Rosa empoeirado','Prisma','+1 de bônus de intuição na CA'),
    ('Deep red','Sphere','+2 enhancement bonus to Dexterity','8000','Vermelho intenso','Esfera','+2 de bônus de aprimoramento em Destreza'),
    ('Incandescent blue','Sphere','+2 enhancement bonus to Wisdom','8000','Azul incandescente','Esfera','+2 de bônus de aprimoramento em Sabedoria'),
    ('Pale blue','Rhomboid','+2 enhancement bonus to Strength','8000','Azul-claro','Romboide','+2 de bônus de aprimoramento em Força'),
    ('Pink','Rhomboid','+2 enhancement bonus to Constitution','8000','Rosa','Romboide','+2 de bônus de aprimoramento em Constituição'),
    ('Pink and green','Sphere','+2 enhancement bonus to Charisma','8000','Rosa e verde','Esfera','+2 de bônus de aprimoramento em Carisma'),
    ('Scarlet and blue','Sphere','+2 enhancement bonus to Intelligence','8000','Escarlate e azul','Esfera','+2 de bônus de aprimoramento em Inteligência'),
    ('Dark blue','Rhomboid','Alertness (as the feat)','10000','Azul-escuro','Romboide','Prontidão, como o talento'),
    ('Vibrant purple','Prism','Stores three levels of spells, as a ring of spell storing','36000','Púrpura-vibrante','Prisma','Armazena três níveis de magias, como um anel do armazenamento de magias'),
    ('Iridescent','Spindle','Sustains creature without air','18000','Iridescente','Fuso','Sustenta a criatura sem ar'),
    ('Pale lavender','Ellipsoid','Absorbs spells of 4th level or lower (1)','20000','Lavanda-clara','Elipsoide','Absorve magias de 4º nível ou inferior (1)'),
    ('Pearly white','Spindle','Regenerate 1 point of damage per hour','20000','Branco-pérola','Fuso','Regenera 1 ponto de dano por hora'),
    ('Pale green','Prism','+1 competence bonus on attack rolls, saves, skill checks, and ability checks','30000','Verde-claro','Prisma','+1 de bônus de competência em ataques, resistências, testes de perícia e de habilidade'),
    ('Orange','Prism','+1 caster level','30000','Laranja','Prisma','+1 no nível de conjurador'),
    ('Lavender and green','Ellipsoid','Absorbs spells of 8th level or lower (2)','40000','Lavanda e verde','Elipsoide','Absorve magias de 8º nível ou inferior (2)'),
]

DECK = [
    ('Balance','Balança','XI. Justice','Two of spades','Change alignment instantly.','XI. A Justiça','Dois de espadas','Mude de tendência imediatamente.'),
    ('Comet','Cometa','Two of swords','Two of diamonds','Defeat the next monster you meet to gain one level.','Dois de espadas','Dois de ouros','Derrote o próximo monstro encontrado para ganhar um nível.'),
    ('Donjon','Masmorra','Four of swords','Ace of spades','You are imprisoned.','Quatro de espadas','Ás de espadas','Você é aprisionado.'),
    ('Euryale','Euríale','Ten of swords','Queen of spades','-1 penalty on all saving throws henceforth.','Dez de espadas','Dama de espadas','-1 de penalidade em todos os testes de resistência, permanentemente.'),
    ('Fates','As Parcas','Three of cups','Ace of hearts','Avoid any situation you choose ... once.','Três de copas','Ás de copas','Evite uma situação à sua escolha, uma única vez.'),
    ('Flames','Chamas','XV. The Devil','Queen of clubs','Enmity between you and an outsider.','XV. O Diabo','Dama de paus','Inimizade entre você e um planar.'),
    ('Fool','Tolo','0. The Fool','Joker (with trademark)','Lose 10,000 experience points and you must draw again.','0. O Tolo','Coringa com marca','Perca 10.000 XP e compre outra carta obrigatoriamente.'),
    ('Gem','Gema','Seven of cups','Two of hearts','Gain your choice of twenty-five pieces of jewelry or fifty gems.','Sete de copas','Dois de copas','Receba, à sua escolha, 25 joias ou 50 gemas.'),
    ('Idiot','Idiota','Two of pentacles','Two of clubs','Lose Intelligence (permanent drain). You may draw again.','Dois de pentáculos','Dois de paus','Perca Inteligência por dreno permanente. Você pode comprar outra carta.'),
    ('Jester','Bufão','XII. The Hanged Man','Joker (without trademark)','Gain 10,000 XP or two more draws from the deck.','XII. O Enforcado','Coringa sem marca','Receba 10.000 XP ou compre mais duas cartas.'),
    ('Key','Chave','V. The Hierophant','Queen of hearts','Gain a major magic weapon.','V. O Hierofante','Dama de copas','Receba uma arma mágica maior.'),
    ('Knight','Cavaleiro','Page of swords','Jack of hearts','Gain the service of a 4th-level fighter.','Valete de espadas','Valete de copas','Receba os serviços de um guerreiro de 4º nível.'),
    ('Moon','Lua','XVIII. The Moon','Queen of diamonds','You are granted 1d4 wishes.','XVIII. A Lua','Dama de ouros','Receba 1d4 desejos.'),
    ('Rogue','Ladino','Five of swords','Jack of spades','One of your friends turns against you.','Cinco de espadas','Valete de espadas','Um de seus amigos torna-se seu inimigo.'),
    ('Ruin','Ruína','XVI. The Tower','King of spades','Immediately lose all wealth and real property.','XVI. A Torre','Rei de espadas','Perca imediatamente toda a riqueza e as propriedades mundanas.'),
    ('Skull','Crânio','XIII. Death','Jack of clubs','Defeat dread wraith or be forever destroyed.','XIII. A Morte','Valete de paus','Derrote uma aparição tórrida ou seja destruído para sempre.'),
    ('Star','Estrela','XVII. The Star','Jack of diamonds','Immediately gain a +2 inherent bonus to one ability score.','XVII. A Estrela','Valete de ouros','Receba imediatamente +2 de bônus inerente em uma habilidade.'),
    ('Sun','Sol','XIX. The Sun','King of diamonds','Gain beneficial medium wondrous item and 50,000 XP.','XIX. O Sol','Rei de ouros','Receba um item maravilhoso médio útil e 50.000 XP.'),
    ('Talons','Garras','Queen of pentacles','Ace of clubs','All magic items you possess disappear permanently.','Dama de pentáculos','Ás de paus','Todos os seus itens mágicos desaparecem permanentemente.'),
    ('Throne','Trono','Four of staves','King of hearts','Gain a +6 bonus on Diplomacy checks plus a small keep.','Quatro de bastões','Rei de copas','Receba +6 em testes de Diplomacia e uma pequena fortaleza.'),
    ('Vizier','Vizir','IX. The Hermit','Ace of diamonds','Know the answer to your next dilemma.','IX. O Eremita','Ás de ouros','Saiba a resposta para seu próximo dilema.'),
    ('The Void','O Vácuo','Eight of swords','King of clubs','Body functions, but soul is trapped elsewhere.','Oito de espadas','Rei de paus','O corpo continua funcionando, mas a alma é aprisionada em outro lugar.'),
]


def potion_table():
    """Read all probability, name and price cells from the two printed table halves."""
    with fitz.open(DMG_EN) as doc:
        page = doc[230]
        result = []
        for offset in (0, 252):
            grouped = {}
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    for span in line['spans']:
                        x, y, x1, _ = span['bbox']
                        if ('Scala' not in span['font'] or span['size'] > 9
                                or not 74+offset <= x < 313+offset or y < 50):
                            continue
                        grouped.setdefault(round(y, 1), []).append((x-offset, span['text']))
            for y, spans in sorted(grouped.items()):
                spans.sort()
                ranges = [[], [], []]
                words = []
                for x, text in spans:
                    if x < 102: ranges[0].append(text)
                    elif x < 128: ranges[1].append(text)
                    elif x < 158: ranges[2].append(text)
                    else: words.append(text)
                value = ' '.join(words).strip()
                price = re.search(r'([\d,]+)\s+gp\s*$', value)
                if price:
                    result.append([' '.join(r).strip() or '—' for r in ranges] +
                                  [value[:price.start()].strip(), price.group(1)])
                elif value and result and not any(ranges) and 'Market' not in value and 'Potion' != value:
                    result[-1][3] += ' ' + value
    assert len(result) == 85
    for column in range(3):
        covered = []
        for row in result:
            value = row[column]
            if value == '—': continue
            bounds = [int(n) for n in value.split('–')]
            covered.extend(range(bounds[0], bounds[-1] + 1))
        assert sorted(covered) == list(range(1, 101)), (column, covered)
    return result


def potion_name_pt(name, spells):
    name = re.sub(r'\s+', ' ', name).replace('’', "'")
    aliases = {'Lesser restoration': 'Restoration, Lesser', 'Greater magic fang': 'Magic Fang, Greater',
               'Greater magic weapon': 'Magic Weapon, Greater'}
    generic = {'Protection from (alignment)': 'Proteção contra (tendência)',
               'Magic circle against (alignment)': 'Círculo mágico contra (tendência)'}
    original = name
    for en, pt in generic.items():
        if name.casefold().startswith(en.casefold()):
            name = pt + name[len(en):]
            break
    else:
        candidates = []
        for spell in spells:
            variants = [spell['name']]
            variants += [key for key, value in aliases.items() if value.casefold() == spell['name'].casefold()]
            for en in variants:
                if name.casefold().startswith(en.casefold()) and spell.get('name_pt'):
                    candidates.append((len(en), en, spell['name_pt']))
        if not candidates:
            raise ValueError('Untranslated potion row: ' + original)
        _, en, pt = max(candidates)
        name = pt + name[len(en):]
    return (name.replace('(potion or oil)', '(poção ou óleo)').replace('(potion)', '(poção)')
            .replace('(oil)', '(óleo)').replace('(type)', '(tipo)').replace('/magic', '/mágico'))


def reference(kind, name, rows):
    matches = [row for row in rows if row['name'].strip().casefold() == name.casefold()]
    if len(matches) != 1:
        raise ValueError((kind, name, matches))
    row = matches[0]
    return dict(kind=kind, original_name=row['name'].strip(), target_id=row['id'],
                reference=dict(rulebook_id=6, page=row['page']))


def deck_text(en, pt):
    english = en_text(en['Deck of Many Things'])
    portuguese = en_text(pt['Baralho das Surpresas'])
    portuguese = (portuguese.replace('pos sível', 'possível').replace('ba ralho', 'baralho')
                  .replace('Se puxar o coringa', 'Se puxar o Bufão').replace('do Enforcado ou do Tolo', 'do Bufão ou do Tolo'))
    english += textile_table(['Plaque','Tarot card','Playing card','Summary of effect'],
                             [[r[0] if r[0] != 'Fates' else 'The Fates',r[2],r[3],r[4]] for r in DECK])
    portuguese += textile_table(['Carta','Tarô','Baralho comum','Resumo do efeito'],
                                [[r[1],r[5],r[6],r[7]] for r in DECK])
    for en_key, pt_key, *_ in DECK:
        english += '\n\n' + en_text(en[en_key])
        if pt_key == 'Garras':
            body = 'Garras: Quando esta carta é retirada, todos os itens mágicos que o personagem possui ou carrega desaparecem instantânea e irrevogavelmente.'
        elif pt_key == 'Estrela':
            body = 'Estrela: Os 2 pontos são acrescentados a um único valor de habilidade escolhido pelo personagem. Não podem ser divididos entre duas habilidades.'
        else:
            body = en_text(pt[pt_key])
        if pt_key == 'Sol':
            body = body.split('Garras:')[0].strip()
        if pt_key == 'Lua':
            body = body.replace('arcana de 0º nível', 'arcana de 9º nível')
            body = body.replace('cheia = quatro, crescente = três, minguante = 2, nova = 1',
                                'cheia = quatro, gibosa = três, meia-lua = dois, quarto = um')
        if pt_key == 'Idiota':
            body = body.replace('causa dano permanente de 1d4+1', 'drena permanentemente 1d4+1')
        for before, after in {'persona gem':'personagem','perso nagem':'personagem','aprisiona mento':'aprisionamento',
                              'carta trás':'carta traz','Caso contraria a':'Caso contrário, a',
                              'reali dade':'realidade','al gumas':'algumas','descanada':'descartada',
                              'exceto o rolo':'exceto o Tolo','uni item':'um item','pro priedades':'propriedades',
                              'Maravilho sos':'Maravilhosos','má gicos':'mágicos','Todas 35 escolas':'Todas as escolas',
                              'uma sobrenatural':'uma fonte de sabedoria sobrenatural'}.items():
            body = body.replace(before,after)
        body = body.replace('já se passou A reversão', 'já se passou. A reversão')
        portuguese += '\n\n' + body
    portuguese += '\n\nArtefato menor: não há preço de mercado nem receita comum de fabricação.'
    english += '\n\nMinor artifact: no market price or standard crafting recipe is provided.'
    return english, portuguese


POTIONS_PT = '''Poções e óleos: Uma poção é um líquido mágico cujo efeito surge quando é ingerido. Óleos mágicos são semelhantes, mas são aplicados externamente. Uma poção ou óleo só pode ser usado uma vez. Ele pode reproduzir uma magia de até 3º nível cujo tempo de execução seja inferior a 1 minuto.

Poções funcionam como magias conjuradas sobre quem as ingere. O usuário não escolhe os detalhes do efeito: o criador já os definiu. Por exemplo, uma poção de proteção contra energia protege contra um tipo específico de energia escolhido pelo criador. Quem bebe é o alvo e o conjurador efetivo do efeito; embora a poção determine o nível de conjurador, o usuário ainda controla efeitos que permitam isso, como levitar. Quem aplica um óleo é o conjurador efetivo, mas o objeto é o alvo. Ao aplicar óleo de falar com os mortos, por exemplo, o usuário faz as perguntas.

Descrição física: Uma poção ou óleo típico contém 1 onça de líquido, cerca de 30 ml, em um vidro ou frasco de cerâmica com tampa firme. O recipiente geralmente tem até 2,5 cm de largura e 5 cm de altura. Possui CA 13, 1 ponto de vida, dureza 1 e CD 12 para quebrá-lo. O frasco comporta 1 onça de líquido.

Identificação: Além dos métodos normais, os personagens podem provar uma pequena amostra para tentar determinar a natureza do conteúdo. Personagens experientes podem memorizar sabores: por exemplo, um líquido com gosto de amêndoas pode ter sido uma poção de curar ferimentos moderados. O Mestre pode recompensar anotações mantendo os sabores consistentes ou variar essa associação ocasionalmente.

Ativação: Beber uma poção ou aplicar um óleo não exige perícia especial. O usuário tira a tampa e engole o líquido ou espalha o óleo. Aplicam-se as regras abaixo:

* Beber uma poção ou aplicar um óleo em um equipamento é uma ação padrão. O efeito é imediato.
* O uso provoca ataques de oportunidade. Um ataque bem-sucedido contra o usuário, inclusive um ataque de agarrar, exige um teste de Concentração, como na conjuração. Se falhar, o personagem não consegue beber a poção. O adversário também pode atacar o recipiente com seu ataque de oportunidade e destruí-lo; consulte o Livro do Jogador, p. 165.
* A criatura precisa conseguir engolir o líquido ou espalhar o óleo. Criaturas incorpóreas não podem usar poções ou óleos.
* Qualquer criatura corpórea pode beber uma poção, mas precisa engoli-la. Qualquer criatura corpórea pode usar um óleo.
* Administrar cuidadosamente uma poção a uma criatura inconsciente é uma ação de rodada completa, derramando o líquido pela garganta. Aplicar um óleo a uma criatura inconsciente também exige uma ação de rodada completa.

Geração aleatória: Use a Tabela 7–17: Poções e Óleos, reproduzida abaixo. Para os detalhes de cada efeito, consulte a magia correspondente no Livro do Jogador. O nível de conjurador de uma poção padrão é o mínimo necessário para conjurar a magia, salvo indicação diferente. As cores e os formatos dos frascos na ilustração não identificam uma magia específica.'''

STAFF_GENERAL_PT = '''Regras gerais de cajados (Livro do Mestre, p. 243): Um cajado é uma haste longa que armazena várias magias. Diferente das varinhas, cada tipo de cajado contém uma seleção específica de magias. Um cajado recém-criado possui 50 cargas.

Um cajado típico tem de 1,20 m a 2,10 m de comprimento, de 5 cm a 7,5 cm de espessura e pesa aproximadamente 5 lb. A maioria é de madeira; exemplares de osso, metal ou vidro são extremamente exóticos. Eles podem ter uma gema ou adorno na ponta, ponteiras de metal, entalhes ou runas. Um cajado típico se parece com um bastão de caminhada ou bordão e possui CA 7, 10 pontos de vida, dureza 5 e CD 24 para quebrá-lo.

Cajados usam ativação por gatilho de magia. Conjurar uma magia do cajado normalmente é uma ação padrão que não provoca ataques de oportunidade. Se a magia tiver tempo de execução maior, usa-se esse tempo. Para ativar o cajado, o personagem precisa empunhá-lo em pelo menos uma mão, ou seu equivalente para criaturas não humanoides.

Para geração aleatória, consulte a Tabela 7–25. Em uma jogada de 1d%, um resultado de 01–30 indica que um desenho, inscrição ou detalhe fornece uma pista sobre a função do cajado; 31–100 não fornece essa pista.

As magias do cajado usam o valor da habilidade e os talentos relevantes do usuário para definir a CD de resistência. Se o nível de conjurador do usuário for maior que o do cajado, ele pode usar seu próprio nível ao ativá-lo. Assim, um conjurador poderoso pode aumentar a CD, o alcance, a duração e outros parâmetros dependentes do nível; suas magias também podem ser mais difíceis de dissipar e superar resistência à magia com mais facilidade, especialmente com o talento Magia Penetrante. Diferente das varinhas, limitadas a magias de 4º nível ou inferior, um cajado pode armazenar magias de qualquer nível. O nível mínimo de conjurador de um cajado é 8º.'''


def staff_general_en():
    lines=source_lines(DMG_EN,244,244,'en')
    start=next(i for i,r in enumerate(lines) if r['text'].startswith('A staff is a long shaft'))
    end=next(i for i,r in enumerate(lines[start:],start) if r['text'].startswith('Abjuration:'))
    text=normalized_text(lines[start:end])
    return 'General staff rules (DMG p. 243): '+re.sub(r'(?<![.!?:;])\n\n(?=[a-z])',' ',text)


def potions_text(spells):
    lines = source_lines(DMG_EN,230,230,'en')
    begin = next(i for i,row in enumerate(lines) if row['text'].startswith('A potion is a magic liquid'))
    end = next(i for i,row in enumerate(lines[begin:],begin) if row['text'].startswith('Rings bestow magical powers'))
    text = normalized_text(lines[begin:end])
    text = re.sub(r'(?<![.!?:;])\n\n(?=[a-z])', ' ', text)
    table = potion_table()
    text += textile_table(['Minor (d%)','Medium (d%)','Major (d%)','Potion or oil','Market price'],
                          [[*r[:4],r[4]+' gp'] for r in table])
    pt = POTIONS_PT + textile_table(['Menor (1d%)','Médio (1d%)','Maior (1d%)','Poção ou óleo','Preço de mercado'],
                                [[*r[:3],potion_name_pt(r[3],spells),r[4].replace(',','.')+' PO'] for r in table])
    text += '\n\nThis illustration shows a family of containers; appearance does not identify the stored spell.'
    return text, pt


def build():
    en = json.loads((OUT/'dmg-source-sections-en.json').read_text(encoding='utf-8'))
    pt = json.loads((OUT/'dmg-source-sections-pt.json').read_text(encoding='utf-8'))
    spells = json.loads((OUT/'magias-referencias.json').read_text(encoding='utf-8'))['spells']
    feats = json.loads((OUT/'talentos-referencias.json').read_text(encoding='utf-8'))
    refs = json.loads((OUT/'producao-referencias.json').read_text(encoding='utf-8'))
    entries = []
    feat_names = {'holy_avenger':'Craft Magic Arms and Armor', 'flame_tongue':'Craft Magic Arms and Armor',
                  'three_wishes':'Forge Ring','immovable_rod':'Craft Rod','staff_frost':'Craft Staff',
                  'staff_earth_stone':'Craft Staff', **{key:'Craft Wondrous Item' for key in (
                      'crystal_ball','helm_brilliance','cloak_arachnida','ioun_stones','periapt_health','robe_eyes','scarab_protection')}}
    mandatory = {'holy_avenger':['Holy Aura'],'flame_tongue':['Scorching Ray'],'immovable_rod':['Levitate'],
                 'staff_frost':['Cone of Cold','Ice Storm','Wall of Ice'],'staff_earth_stone':['Move Earth','Passwall'],
                 'crystal_ball':['Scrying'],'helm_brilliance':['Detect Undead','Fireball','Flame Blade','Light','Prismatic Spray','Protection from Energy','Wall of Fire'],
                 'cloak_arachnida':['Spider Climb','Web'],'periapt_health':['Remove Disease'],
                 'robe_eyes':['True Seeing'],'scarab_protection':['Death Ward','Spell Resistance']}
    costs = {'holy_avenger':('60,630 gp + 4,800 XP','60.630 PO + 4.800 XP'),
             'flame_tongue':('10,515 gp + 816 XP','10.515 PO + 816 XP'),
             'three_wishes':('11,475 gp + 15,918 XP','11.475 PO + 15.918 XP'),
             'ioun_stones':('Varies','Varia'),'book_vile_darkness':('-','-'),'deck_many_things':('-','-')}
    for key,heading,name,name_pt,page_pt,price,weight,slot,aura,cl,schools in SPECS:
        section = en[heading]
        english = en_text(section)
        portuguese = PT.get(key, '')
        if key == 'deck_many_things':
            english, portuguese = deck_text(en,pt)
        if key == 'book_vile_darkness':
            english += '\n\nMinor artifact: no market price or standard crafting recipe is provided.'
        if key.startswith('staff_'):
            english += '\n\n'+staff_general_en()
            portuguese += '\n\n'+STAFF_GENERAL_PT
        if key == 'crystal_ball':
            english += '\n\nThe main price is for the basic crystal ball. The following variants have separate prices.'
            english += textile_table(['Crystal ball type','Market price'],[
                ['Basic crystal ball','42,000 gp'],['With see invisibility','50,000 gp'],
                ['With detect thoughts (Will DC 13 negates)','51,000 gp'],['With telepathy (1)','70,000 gp'],['With true seeing','80,000 gp']])
            portuguese += textile_table(['Tipo de bola de cristal','Preço de mercado'],[
                ['Bola de cristal básica','42.000 PO'],['Com ver o invisível','50.000 PO'],
                ['Com detectar pensamentos (Vontade CD 13 anula)','51.000 PO'],['Com telepatia (1)','70.000 PO'],['Com visão da verdade','80.000 PO']])
            english += '\n\n(1) The viewer can send and receive silent mental messages with the person appearing in the ball. Once per day the viewer may also try to implant a suggestion, as the spell (Will DC 14 negates).'
            portuguese += '\n\n(1) O usuário pode trocar mensagens mentais silenciosas com a pessoa observada. Uma vez por dia, também pode tentar implantar uma sugestão, como a magia, Vontade CD 14 anula.'
        if key == 'ioun_stones':
            english += textile_table(['Color','Shape','Effect','Market price'],[[r[0],r[1],r[2],f'{int(r[3]):,} gp'] for r in IOUN])
            portuguese += textile_table(['Cor','Forma','Efeito','Preço de mercado'],[[r[4],r[5],r[6],f'{int(r[3]):,}'.replace(',','.')+' PO'] for r in IOUN])
            english += '\n\n(1) After absorbing twenty spell levels, the stone burns out and turns dull gray, forever useless.\n\n(2) After absorbing fifty spell levels, the stone burns out and turns dull gray, forever useless.'
            portuguese += '\n\n(1) Após absorver vinte níveis de magia, a pedra se esgota e fica cinza, tornando-se inútil para sempre.\n\n(2) Após absorver cinquenta níveis de magia, a pedra se esgota e fica cinza, tornando-se inútil para sempre.'
        data = dict(resource='Item', name=name, type='MUN' if key=='elven_chain' else 'MAG',
                    rulebook=4, page=section['printed_page'], price_gp=price, weight=weight, body_slot=str(slot) if slot else None,
                    description=canonical_english(english))
        translated = dict(name=name_pt, description=portuguese + f'\n\nFonte em português: Livro do Mestre v3.5, p. {page_pt}. Regras e números conferidos com o original inglês.')
        if aura: data['aura']=str(aura)
        if cl: data['caster_level']=cl
        if schools: data['aura_schools']=[str(i) for i in schools]
        if key=='elven_chain':data['property']='7'
        if key in ('holy_avenger','flame_tongue'):data['property']='2'
        if key in costs:
            data['cost_to_create'],translated['cost_to_create']=costs[key]
        children = []
        if key in feat_names:
            leaf = reference('feat',feat_names[key],feats)
            data['required_feats']=[str(leaf['target_id'])]
            children.append(leaf)
        spell_leaves=[reference('spell',name,spells) for name in mandatory.get(key,[])]
        if spell_leaves:
            data['required_spells']=[str(leaf['target_id']) for leaf in spell_leaves]
            children.extend(spell_leaves)
        if key=='flame_tongue':
            children.append(dict(op='any',children=[reference('spell',n,spells) for n in ('Flame Blade','Flame Strike','Fireball')]))
            data['required_extra']='flame blade, flame strike, or fireball'
            translated['required_extra']='lâmina flamejante, coluna de chamas ou bola de fogo'
        if key=='three_wishes':
            children.append(dict(op='any',children=[reference('spell',n,spells) for n in ('Wish','Miracle')]))
            data['required_extra']='wish or miracle'
            translated['required_extra']='desejo ou milagre'
        if key in ('holy_avenger','ioun_stones'):
            extra = ('creator must be good','o criador deve ser bom') if key=='holy_avenger' else ('creator must be 12th level','o criador deve ser de pelo menos 12º nível')
            data['required_extra'],translated['required_extra']=extra
            children.append(dict(kind='condition',en=extra[0],pt_br=extra[1]))
        entry = dict(key=key, en=data, pt_br=translated, source_pages=dict(en=section['printed_page'],pt_br=page_pt),
                     source_reference=f"Dungeon Master's Guide v3.5, p. {section['printed_page']}; Livro do Mestre v3.5 p. {page_pt}")
        entry['source_review_pages']=sorted({row['pdf_page']-1 for row in section['lines']})
        if children:
            entry['creation_requirements']=dict(op='all',children=children) if len(children)>1 else children[0]
        entries.append(entry)
    english,portuguese=potions_text(spells)
    entries.append(dict(key='potions_oils', en=dict(resource='Item',type='MAG',name='Potions and oils',rulebook=4,
        page=229,price_gp=None,weight=None,description=canonical_english(english),cost_to_create='Varies',required_feats=['274']),
        pt_br=dict(name='Poções e óleos',description=portuguese+'\n\nFontes: Livro do Mestre v3.5, regras gerais de poções e óleos; original inglês pp. 229–230.',cost_to_create='Varia'),
        source_pages=dict(en=229,pt_br=228),source_reference="Dungeon Master's Guide v3.5 pp. 229-230; Livro do Mestre v3.5 pp. 228-229",
        source_review_pages=[229,230],
        creation_requirements=dict(op='all',children=[reference('feat','Brew Potion',feats),
            dict(kind='condition',en='Spell, caster level and any extra component costs depend on the chosen potion or oil.',
                 pt_br='A magia, o nível de conjurador e os custos adicionais de componentes dependem da poção ou óleo escolhido.')])) )
    result=dict(schema='dndtools.equipment-curation.v1',entries=entries,
        expected_existing=[row for row in refs['items'] if row['rulebook_id']==4],
        sources=[dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for path in (DMG_EN,DMG_PT)])
    write_json(OUT/'dmg-draft.json',result)
    review=['# DMG - conferência integral EN/PT\n']
    for entry in entries:
        review.extend(['## '+entry['key'],entry['source_reference'],json.dumps({k:v for k,v in entry['en'].items() if k!='description'},ensure_ascii=False),
                       entry['en']['description'],'\nPT: '+entry['pt_br']['name'],entry['pt_br']['description'],
                       json.dumps(entry.get('creation_requirements'),ensure_ascii=False),'\n---\n'])
    (OUT/'dmg-review.md').write_text('\n\n'.join(review),encoding='utf-8')
    print('DMG draft:',len(entries),'records; potions 85 rows; ioun stones 16 rows; deck 22 cards; crystal balls 5 variants')


if __name__ == '__main__':
    build()
