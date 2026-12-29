"""Build a source-linked equipment curation draft from the user's local PDFs.

This does not publish. Its JSON and side-by-side review must be read against the
PDFs before use with the canonical editorial importer. Never infer rules from art.
"""
import ast
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/ilustracoes-equipamentos/catalogo/novos-registros'
HOME = Path.home()
PHB_EN = HOME / 'Downloads/Campanha de Forgotten Realms (Atual)/Inglês/DnD 3.5e - Player_s Handbook (Premium Edition).pdf'
PHB_PT = HOME / 'Desktop/impressao grafica/D&D 3.5 - Livro do Jogador - Última versão by Lagame.pdf'
DMG_EN = HOME / 'Downloads/Campanha de Forgotten Realms (Atual)/Inglês/DnD 3.5e - Dungeon Master_s Guide (Premium Edition).pdf'
DMG_PT = HOME / 'Downloads/dd-3e-livro-do-mestre-3-5-v-alta-resolucao-biblioteca-elfica.pdf'


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def equipment():
    module = ast.parse((ROOT / 'dndtools/dnd/tools/forge_equipment.py').read_text(encoding='utf-8'))
    return next(ast.literal_eval(node.value) for node in module.body if isinstance(node, ast.Assign)
                and any(getattr(target, 'id', None) == 'EQUIPMENT' for target in node.targets))


def source_lines(path, first, last, language):
    """Read columns independently; facing-page PT margins do not share a gutter."""
    lines = []
    with fitz.open(path) as doc:
        for number in range(first, last + 1):
            page = doc[number - 1]
            page_lines = []
            for block in page.get_text('dict')['blocks']:
                for line in block.get('lines', []):
                    spans = line['spans']
                    if not any('Celestia' in span['font'] and 7 < span['size'] < 12 for span in spans):
                        continue
                    if line['bbox'][1] < 35 or line['bbox'][3] > page.rect.height - 24:
                        continue
                    text = ''.join(span['text'] for span in spans).strip()
                    if not text:
                        continue
                    gutter = (280 if number % 2 else 312) if language == 'pt' else (312 if number % 2 else 280)
                    page_lines.append(dict(text=text, pdf_page=number, bbox=list(line['bbox']),
                                           column=int(line['bbox'][0] > gutter),
                                           first_font=spans[0]['font']))
            page_lines.sort(key=lambda row: (row['column'], round(row['bbox'][1], 1), row['bbox'][0]))
            # A line may be indented by the original paragraph or a later PDF correction.
            for col in (0, 1):
                rows = [row for row in page_lines if row['column'] == col]
                margin = min((row['bbox'][0] for row in rows), default=0)
                for row in rows:
                    row['paragraph'] = row['bbox'][0] > margin + 5
                    lines.append(row)
    return lines


def normalized_text(lines):
    paragraphs = []
    text = ''
    last = None
    for row in lines:
        value = row['text'].replace('\u00ad', '')
        if (row.get('paragraph') and text and not text.endswith('-') and last
                and row['bbox'][0] > last['bbox'][0] + 5):
            paragraphs.append(text)
            text = ''
        if text.endswith('-'):
            # Preserve known grammatical compounds; remove only layout hyphenation.
            before = re.search(r'([\w]+)-$', text)
            keep = before and (before.group(1).isdigit() or before.group(1).casefold() in {
                'one', 'two', 'off', 'full', 'half', 'non', 'self', 'long', 'short',
                'double', 'iron', 'gold', 'leather', 'extra', 'counter',
            })
            text = text + value if keep else text[:-1] + value
        else:
            text += (' ' if text else '') + value
        last = row
    if text:
        paragraphs.append(text)
    result = '\n\n'.join(re.sub(r'\s+', ' ', text).strip() for text in paragraphs)
    return result.replace('ﬁ', 'fi').replace('ﬂ', 'fl').replace('ﬀ', 'ff')


def extract_sections(lines, language):
    sections = {}
    active = None
    stops = ('Just as with weapons,', 'Of course, characters need', 'These special substances',
             'This equipment is particularly', 'Adventurers face all sorts',
             'Semelhante às armas,', 'É óbvio que um personagem', 'Os aventureiros enfrentam',
             'Essas substâncias especiais', 'Esses equipamentos são', 'A masterwork weapon',
             'Uma arma obra-prima', 'Your armor protects', 'A armadura de um personagem')
    for row in lines:
        text = row['text']
        match = re.match(r'^([A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][^:.!?]{1,70}):', text)
        heading = match.group(1) if match and (row['paragraph'] or 'Semibold' in row['first_font']) else None
        if text.startswith(stops):
            active = None
        if heading:
            active = heading
            if active in sections:
                # Subheadings such as Shield Bash Attacks occur in multiple entries.
                active = active + ' @' + str(row['pdf_page']) + '-' + str(row['column'])
            sections[active] = []
        if active:
            sections[active].append(row)
    return {key: dict(text=normalized_text(value), pdf_page=value[0]['pdf_page'],
                      printed_page=value[0]['pdf_page'] - (2 if language == 'pt' else 1),
                      lines=value) for key, value in sections.items()}


CORE_HEADINGS = {
    'dagger_punching': ('Dagger, Punching', 'Adaga de Soco'),
    'crossbow_heavy': ('Crossbow, Heavy', 'Besta Pesada'),
    'crossbow_hand': ('Crossbow, Hand', 'Besta de Mão'),
    'crossbow_repeating_heavy': ('Crossbow, Repeating', 'Besta de Repetição'),
    'crossbow_repeating_light': ('Crossbow, Repeating', 'Besta de Repetição'),
    'bolts_crossbow_10': ('Bolts', 'Virotes de Besta'),
    'bolts_5': ('Bolts', 'Virotes de Besta'),
    'bullets_sling_10': ('Bullets, Sling', 'Balas de Funda'),
    'sap': ('Sap', 'Porrete'), 'lance': ('Lance', 'Lança Montada'),
    'sai': ('Sai', 'Sai'), 'siangham': ('Siangham', 'Siangham'),
    'axe_orc_double': ('Axe, Orc Double', 'Machado Orc Duplo'),
    'flail_dire': ('Flail, Dire', 'Mangual Atroz'),
    'urgrosh_dwarven': ('Urgrosh, Dwarven', 'Urgrosh Anão'),
    'bolas': ('Bolas', 'Boleadeira'),
    'leather': ('Leather', 'Corselete de Couro'),
    'studded_leather': ('Studded Leather', 'Corselete de Couro Batido'),
    'chain_shirt': ('Chain Shirt', 'Camisão de Cota de Malha'),
    'hide': ('Hide', 'Gibão de Peles'), 'scale_mail': ('Scale Mail', 'Brunea'),
    'chainmail': ('Chainmail', 'Cota de Malha'), 'breastplate': ('Breastplate', 'Peitoral de Aço'),
    'splint_mail': ('Splint Mail', 'Cota de Talas'), 'banded_mail': ('Banded Mail', 'Loriga Segmentada'),
    'half_plate': ('Half-Plate', 'Meia Armadura'), 'full_plate': ('Full Plate', 'Armadura Completa'),
    'buckler': ('Buckler', 'Broquel'), 'shield_tower': ('Shield, Tower', 'Escudo de Corpo'),
    'shield_light_wooden': ('Shield, Light, Wooden or Steel', 'Escudo Pequeno de Madeira ou Metal'),
    'shield_light_steel': ('Shield, Light, Wooden or Steel', 'Escudo Pequeno de Madeira ou Metal'),
    'shield_heavy_wooden': ('Shield, Heavy, Wooden or Steel', 'Escudo Grande de Madeira ou Metal'),
    'shield_heavy_steel': ('Shield, Heavy, Wooden or Steel', 'Escudo Grande de Madeira ou Metal'),
    'gauntlet_locked': ('Gauntlet, Locked', 'Manopla de Segurança'),
    'spiked_armor': ('Armor Spikes', 'Cravos para Armaduras'),
}

# Table 7-8: the illustrated shop objects. Costs are in gold; weight is in pounds.
# Empty weight is the book's dash, not a guessed zero.
GOODS = [
    ('vial', 'Vial, ink or potion', 'Vidro para tinta ou poção', 'Vial', 'Vidro', '1', '.1', 'frasco-pequeno'),
    ('antitoxin', 'Antitoxin', 'Antídoto', 'Antitoxin', 'Antídoto', '50', None, 'antidoto'),
    ('flask', 'Flask (empty)', 'Frasco (vazio)', 'Flask', 'Frasco', '.03', '1.5', 'frasco'),
    ('holy_water', 'Holy water (flask)', 'Água benta (frasco)', 'Holy Water', 'Água Benta', '25', '1', 'agua-benta'),
    ('acid', 'Acid (flask)', 'Ácido (frasco)', 'Acid', 'Ácido', '10', '1', 'acido'),
    ('signet_ring', 'Signet ring', 'Anel de sinete', 'Signet Ring', 'Sinete', '5', None, 'anel-de-sinete'),
    ('alchemists_fire', "Alchemist's fire (flask)", 'Fogo alquímico (frasco)', 'Alchemist’s Fire', 'Fogo Alquímico', '20', '1', 'fogo-alquimico'),
    ('tanglefoot_bag', 'Tanglefoot bag', 'Bolsa de cola', 'Tanglefoot Bag', 'Bolsa de Cola', '50', '4', 'bolsa-de-cola'),
    ('thunderstone', 'Thunderstone', 'Pedra-trovão', 'Thunderstone', 'Pedra Trovão', '30', '1', 'pedra-trovao'),
    ('jug_clay', 'Jug, clay', 'Jarro de cerâmica', 'Jug, Clay', 'Jarro de Cerâmica', '.03', '9', 'jarro-de-barro'),
    ('smokestick', 'Smokestick', 'Bastão de fumaça', 'Smokestick', 'Bastão de Fumaça', '20', '.5', 'bastoes-de-fumaca'),
    ('torch', 'Torch', 'Tocha', 'Torch', 'Tocha', '.01', '1', 'tocha'),
    ('sunrod', 'Sunrod', 'Bastão solar', 'Sunrod', 'Bastão Solar', '2', '1', 'bastao-solar'),
    ('crowbar', 'Crowbar', 'Pé de cabra', 'Crowbar', 'Pé de Cabra', '2', '5', 'pe-de-cabra'),
    ('belt_pouch', 'Pouch, belt (empty)', 'Algibeira (vazia)', 'Pouch, Belt', 'Algibeira', '1', '.5', 'algibeira'),
    ('thieves_tools', "Thieves' tools", 'Instrumentos de ladrão', 'Thieves’ Tools', 'Instrumentos de Ladrão', '30', '1', 'ferramentas-de-ladrao'),
    ('spyglass', 'Spyglass', 'Luneta', 'Spyglass', 'Luneta', '1000', '1', 'luneta'),
    ('map_case', 'Case, map or scroll', 'Porta-mapas ou pergaminhos', 'Case, Map or Scroll', 'Porta-mapas', '1', '.5', 'estojo-de-mapas-pergaminhos'),
    ('steel_mirror', 'Mirror, small steel', 'Espelho de aço pequeno', 'Mirror, Small Steel', 'Espelho de Metal Pequeno', '10', '.5', 'espelho-de-aco'),
    ('lamp', 'Lamp, common', 'Lâmpada comum', 'Lamp, Common', 'Lâmpada', '.1', '1', 'lamparina-comum'),
    ('bullseye_lantern', 'Lantern, bullseye', 'Lanterna furta-fogo', 'Lantern, Bullseye', 'Lanterna Furta-Fogo', '12', '3', 'lanterna-coberta'),
    ('spellbook', "Spellbook, wizard's (blank)", 'Grimório de mago (em branco)', 'Spellbook, Wizard’s (Blank)', 'Grimório de Mago (em branco)', '15', '3', 'grimorio-com-tinteiro'),
    ('ink', 'Ink (1 oz. vial)', 'Tinta (vidro de 30 ml)', 'Ink', 'Tinta', '8', None, 'tinteiro'),
    ('inkpen', 'Inkpen', 'Caneta tinteiro', 'Inkpen', 'Caneta Tinteiro', '.1', None, 'caneta-de-pena'),
    ('tent', 'Tent', 'Tenda', 'Tent', 'Tenda', '10', '20', 'barraca'),
    ('grappling_hook', 'Grappling hook', 'Arpéu', 'Grappling Hook', 'Arpéu', '1', '4', 'arpeu-e-corda'),
    ('healers_kit', "Healer's kit", 'Kit de primeiros socorros', 'Healer’s Kit', 'Kit de Primeiros Socorros', '50', '1', 'kit-de-cura'),
    ('climbers_kit', "Climber's kit", 'Kit de escalada', 'Climber’s Kit', 'Kit de Escalada', '80', '5', 'kit-de-escalada'),
    ('piton', 'Piton', 'Píton', 'Piton', 'Píton', '.1', '.5', 'pitao'),
    ('disguise_kit', 'Disguise kit', 'Kit de disfarces', 'Disguise Kit', 'Kit de Disfarces', '50', '8', 'kit-de-disfarces'),
    ('component_pouch', 'Spell component pouch', 'Bolsa de componentes de magia', 'Spell Component Pouch', 'Bolsa de Componentes de Magia', '5', '2', 'bolsa-de-componentes'),
    ('magnifying_glass', 'Magnifying glass', 'Lente de aumento', 'Magnifying Glass', 'Lente de Aumento', '100', None, 'lente-de-aumento'),
    ('hooded_lantern', 'Lantern, hooded', 'Lanterna coberta', 'Lantern, Hooded', 'Lanterna Coberta', '7', '2', 'lanterna-furta-fogo'),
    ('caltrops', 'Caltrops', 'Estrepes', 'Caltrops', 'Estrepes', '1', '2', 'estrepes'),
    ('portable_ram', 'Ram, portable', 'Aríete portátil', 'Ram, Portable', 'Aríete', '10', '20', 'ariete-portatil'),
    ('pole_10', 'Pole, 10-foot', 'Vara de 3 m', 'Pole, 10-foot', 'Vara (3 m)', '.2', '8', 'vara-de-tres-metros'),
    ('ladder_10', 'Ladder, 10-foot', 'Escada de 3 m', 'Ladder, 10-foot', 'Escada (3 m)', '.05', '20', 'escada-de-tres-metros'),
    ('manacles_masterwork', 'Manacles, masterwork', 'Algemas (obra-prima)', 'Manacles and Manacles, Masterwork', 'Algemas e Algemas (obra-prima)', '50', '2', 'algemas-obra-prima'),
    ('manacles', 'Manacles', 'Algemas', 'Manacles and Manacles, Masterwork', 'Algemas e Algemas (obra-prima)', '15', '2', 'algemas'),
]


def section(sections, heading):
    result = dict(sections[heading])
    # These are internal paragraphs of the same physical equipment, not new items.
    extras = {'Sai': ['A sai é uma arma especial para monges (veja o Capítulo 3'],
              'Shield, Heavy, Wooden or Steel': ['Wooden or Steel', 'Shield Bash Attacks'],
              'Shield, Light, Wooden or Steel': ['Wooden or Steel @126-1', 'Shield Bash Attacks @126-1'],
              'Escudo Grande de Madeira ou Metal': ['Madeira ou Aço', 'Ataques com Escudo'],
              'Escudo Pequeno de Madeira ou Metal': ['Madeira ou Aço @127-0', 'Ataques com Escudo @127-0']}
    extra_keys = extras.get(heading, [])
    if heading == 'Sai' and extra_keys[0] not in sections:
        extra_keys = []  # The English paragraph does not have a colon in its opening sentence.
    result['text'] += ''.join('\n\n' + sections[key]['text'] for key in extra_keys)
    return result


def core_table(item, pt=False):
    if item['kind'] in ('armor', 'shield'):
        keys = [('armor_bonus', 'Bônus de armadura/escudo' if pt else 'Armor/shield bonus'),
                ('max_dex', 'Bônus máximo de Destreza' if pt else 'Maximum Dex bonus'),
                ('armor_check_penalty', 'Penalidade de armadura' if pt else 'Armor check penalty'),
                ('arcane_failure', 'Falha de magia arcana (%)' if pt else 'Arcane spell failure (%)')]
        rows = [(label, '—' if item[key] is None else str(item[key])) for key, label in keys]
        if item['kind'] == 'armor':
            for key, base in [('speed_30', 30), ('speed_20', 20)]:
                value = Decimal(item[key]) * Decimal('.3') if pt else item[key]
                rows.append((f'Deslocamento (base {base * .3:g} m)' if pt else f'Speed (base {base} ft.)',
                             str(value).replace('.', ',') + ' m' if pt else str(value) + ' ft.'))
    elif item['kind'] == 'weapon' and not item['ammunition']:
        types = {'bludgeoning': 'concussão', 'piercing': 'perfuração', 'slashing': 'corte'}
        relation = (' e ' if item['damage_relation'] == 'and' else ' ou ') if pt else ' ' + item['damage_relation'] + ' '
        rows = [('Dano (Pequeno)' if pt else 'Damage (Small)', item['damage_small']),
                ('Dano (Médio)' if pt else 'Damage (Medium)', item['damage']),
                ('Decisivo' if pt else 'Critical', item['critical']),
                ('Tipo de dano' if pt else 'Damage type', relation.join(types[t] if pt else t for t in item['damage_types']))]
        if item['range_ft']:
            rows.append(('Incremento de distância' if pt else 'Range increment',
                         str(Decimal(item['range_ft']) * Decimal('.3')).replace('.', ',') + ' m' if pt else str(item['range_ft']) + ' ft.'))
        if item.get('nonlethal'):
            rows.append(('Dano não letal' if pt else 'Nonlethal damage', 'Sim' if pt else 'Yes'))
    else:
        return ''
    return '\n\n|_. ' + ('Característica|_. Valor|' if pt else 'Statistic|_. Value|') + '\n' + '\n'.join('|%s|%s|' % row for row in rows)


def correct_phb(entry):
    """Explicit source corrections found while reading the full EN/PT passages."""
    text = entry['pt_br']['description']
    replacements = {
        'tornado seus golpes': 'tornando seus golpes', 'utilizála': 'utilizá-la',
        'tomando-a uma armadura': 'tornando-a uma armadura',
        'na mesma roda e vice-versa': 'na mesma rodada e vice-versa',
        'Um\n\nbônus': 'Um bônus', 'O\n\nbônus': 'O bônus',
        'magias á distância': 'magias que tenham o portador como alvo',
        'extra--planares': 'extraplanares', 'tornandose': 'tornando-se',
        'ê capaz de se libertar': 'é capaz de se libertar',
        'A cola se toma frágil': 'A cola se torna frágil',
        'suando os reflexos': 'usando os reflexos', 'circunstância rios testes': 'circunstância nos testes',
    }
    for before, after in replacements.items():
        text = text.replace(before, after)
    fixes = {
        'vial': [('comporta 500 ml de líquido', 'comporta cerca de 30 ml (1 onça líquida)')],
        'manacles': [('CD 30 ou CD 50', 'CD 30 ou CD 35')],
        'manacles_masterwork': [('CD 30 ou CD 50', 'CD 30 ou CD 35')],
        'hooded_lantern': [('um cone de 9 m de comprimento', 'uma área de 9 m de raio'),
                           ('em um cone de 18 m', 'em uma área de 18 m de raio')],
        'jug_clay': [('4 1 de líquido', '4 litros de líquido')],
        'acid': [('Um impacto direto causa 1d6 pontos de dano.', 'Um impacto direto causa 1d6 pontos de dano de ácido.')],
        'alchemists_fire': [('Um impacto direto causa 1d6 pontos de dano.', 'Um impacto direto causa 1d6 pontos de dano de fogo.')],
        'magnifying_glass': [('O processo exige uma ação de rodada completa.', 'O processo exige pelo menos uma ação de rodada completa.')],
        'gauntlet_locked': [('Ele ainda será capaz de conjurar magias que não tenham componentes gestuais, mas sua outra mão deve estar livre.',
                             'Ele ainda será capaz de conjurar magias com componentes gestuais, desde que sua outra mão esteja livre.')],
        'caltrops': [('Uma bolsa de 1 kg', 'Uma bolsa de 0,9 kg (2 lb.)'),
                     ('Uma centopeia gigante', 'Uma centopeia monstruosa Pequena'),
                     ('um gigante do fogo usando uma bola de fogo', 'um gigante do fogo usando botas do seu tamanho')],
        'lamp': [('uma área de 4,5 m de raio e permanece', 'uma área de 4,5 m de raio, fornece iluminação precária até 9 m de raio e permanece'),
                 ('Ela ilumina melhor que uma tocha, mas diferente de uma lanterna, sua chama é desprotegida e pode se extinguir facilmente, uma situação muito perigosa para os aventureiros.',
                  'Sua chama é mais uniforme que a de uma tocha, mas, diferente de uma lanterna, ela usa uma chama aberta e seu óleo pode derramar facilmente, o que a torna perigosa para a maioria das aventuras.')],
        'chainmail': [('A maior parte do peso', 'Várias camadas de malha protegem as áreas vitais. A maior parte do peso')],
        'breastplate': [('Uma camisa ou camisão de couro é colocado sob o peitoral', 'Um traje leve ou saia de couro batido é colocado sob o peitoral')],
    }
    corrections = []
    for before, after in fixes.get(entry['key'], []):
        if before not in text:
            raise ValueError('Correction no longer matches source: ' + entry['key'] + ': ' + before)
        text = text.replace(before, after)
        corrections.append(dict(before=before, after=after))
    if entry['key'] == 'full_plate':
        text = text.replace('\n\n|_. Característica', '\n\nEssa armadura também é conhecida como armadura de batalha.\n\n|_. Característica')
    if entry['key'] in ('belt_pouch', 'tent', 'climbers_kit', 'disguise_kit'):
        entry['en']['description'] += '\n\nTable 7–8: A version made for a Small character weighs one-quarter as much. Small containers also hold one-quarter the normal amount.'
        text += '\n\nTabela 7–8: A versão para um personagem Pequeno pesa um quarto do valor indicado. Recipientes Pequenos também comportam um quarto da capacidade normal.'
    entry['pt_br']['description'] = text
    entry['corrections_against_english'] = corrections


def build_phb():
    sources = {lang: json.loads((OUT / f'phb-source-sections-{lang}.json').read_text(encoding='utf-8')) for lang in ('en', 'pt')}
    identities = json.loads((ROOT / 'output/ilustracoes-equipamentos/catalogo/phb-identidades-antes.json').read_text(encoding='utf-8'))['phb']
    existing_ids = {row['id'] for row in identities}
    entries = []
    for key, (head_en, head_pt) in CORE_HEADINGS.items():
        item = equipment()[key]
        if existing_ids.intersection(item['catalog_ids']):
            continue
        en, pt = section(sources['en'], head_en), section(sources['pt'], head_pt)
        price = Decimal(item['base_gp'])
        weight = Decimal(item['weight_lb'])
        if item['ammunition']:
            price *= item['pack_quantity']
            weight *= item['pack_quantity']
        name_pt = item['name_pt']
        if key == 'full_plate':
            name_pt = 'Armadura completa (de batalha)'
        entries.append(dict(key=key, source_reference=f"Player's Handbook v3.5, pp. {item['sources'][0]['page']}, {en['printed_page']}; Livro do Jogador, p. {pt['printed_page']}",
                            en=dict(resource='Item', type='MUN', name=item['name'], rulebook=6,
                                    page=en['printed_page'], price_gp=str(price), weight=str(weight),
                                    description=en['text'] + core_table(item)),
                            pt_br=dict(name=name_pt, description=pt['text'] + core_table(item, True)),
                            source_pages=dict(en=en['printed_page'], pt_br=pt['printed_page']),
                            kind=item['kind'], equipment_key=key))
    for key, name, name_pt, head_en, head_pt, price, weight, art in GOODS:
        en, pt = section(sources['en'], head_en), section(sources['pt'], head_pt)
        entries.append(dict(key=key, source_reference=f"Player's Handbook v3.5, Table 7-8 p. 128 and p. {en['printed_page']}; Livro do Jogador p. {pt['printed_page']}",
                            en=dict(resource='Item', type='MUN', name=name, rulebook=6,
                                    page=en['printed_page'], price_gp=price, weight=weight,
                                    description=en['text']), pt_br=dict(name=name_pt, description=pt['text']),
                            source_pages=dict(en=en['printed_page'], pt_br=pt['printed_page']),
                            kind='goods', art_slug=art))
    for entry in entries:
        correct_phb(entry)
        if entry['kind'] == 'armor':
            entry['en'].update(body_slot='2', property='7' if equipment()[entry['key']]['category'] == 'light' else '3')
        elif entry['kind'] == 'shield':
            entry['en'].update(body_slot='3', property='5')
        elif entry['key'] in ('spiked_armor', 'gauntlet_locked'):
            entry['en'].update(body_slot='2', property='3')
        elif entry['kind'] == 'weapon':
            data = equipment()[entry['key']]
            entry['en']['body_slot'] = '6' if data['ammunition'] else '7'
            if not data['ammunition']:
                entry['en']['property'] = '2' if data['melee'] else '8'
        for lang in ('en', 'pt_br'):
            entry[lang]['description'] = re.sub(r':(?=[A-Z])', ': ', entry[lang]['description'])
        entry['pt_br']['description'] += '\n\nFonte: Livro do Jogador v3.5, p. %d; estatísticas conferidas com o original inglês.' % entry['source_pages']['pt_br']
    write_json(OUT / 'phb-draft.json', dict(schema='dndtools.equipment-curation.v1', entries=entries,
        sources=[dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for path in (PHB_EN, PHB_PT)],
        expected_existing=identities))
    review = ['# PHB - curadoria completa a conferir\n']
    for entry in entries:
        review += ['## ' + entry['key'], entry['source_reference'],
                   'EN: ' + entry['en']['name'] + ' | ' + str(entry['en']['price_gp']) + ' gp | ' + str(entry['en']['weight']) + ' lb.',
                   entry['en']['description'], '\nPT: ' + entry['pt_br']['name'], entry['pt_br']['description'], '\n---\n']
    (OUT / 'phb-review.md').write_text('\n\n'.join(review), encoding='utf-8')
    print('PHB draft:', len(entries), 'new physical equipment records')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for language, path, first in [('en', PHB_EN, 115), ('pt', PHB_PT, 116)]:
        lines = source_lines(path, first, 133, language)
        sections = extract_sections(lines, language)
        write_json(OUT / f'phb-source-sections-{language}.json', sections)
        print(language, len(sections), 'sections; source SHA-256', hashlib.sha256(path.read_bytes()).hexdigest())
    build_phb()
