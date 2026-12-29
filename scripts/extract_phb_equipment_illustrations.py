"""Extract the illustrated PHB shop locally, at a common page scale of 150 dpi.

The coordinates refer to native embedded images, not to screenshots. Polygon
masks discard neighbouring objects without painting or reconstructing equipment.
Only the eight equipment plates are decoded. Existing unrelated manifest entries
and the original dagger sample are preserved. No application/database writes.

Usage: python -X utf8 scripts/extract_phb_equipment_illustrations.py
       python -X utf8 scripts/extract_phb_equipment_illustrations.py --record-visual-review
The latter command records an operator's review of the exact current PNG hashes;
it must only be run after the generated contact sheets have actually been read.
"""

from __future__ import annotations

import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import html
from io import BytesIO
import json
from pathlib import Path
import zipfile

import fitz
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PDF = Path(
    r"C:\Users\Cris\Downloads\Campanha de Forgotten Realms (Atual)\Inglês"
    r"\DnD 3.5e - Player_s Handbook (Premium Edition).pdf"
)
COLLECTION = "phb-equipment-page-scale-150dpi"
DPI = 150
PLATES = {116: 413, 119: 426, 120: 431, 121: 435,
          125: 449, 126: 453, 128: 460, 131: 473}
CATEGORIES = {"armas": "Armas e munições", "armaduras": "Armaduras",
              "escudos": "Escudos", "objetos": "Objetos e acessórios",
              "detalhes": "Detalhes ampliados na própria prancha"}
SPECS: list[dict] = []


def add(page, slug, pt, en, box, ids=(), polygon=None, note=None,
        category="armas", components=()):
    SPECS.append({"pdf_page": page, "slug": slug, "name_pt_br": pt,
                  "name_en": en, "crop_box_pixels": list(box),
                  "catalog_equipment_ids": list(ids), "polygon_pixels": polygon,
                  "notes": [note] if note else [], "category": category,
                  "components": list(components)})


# Printed p.115: polearms and monk weapons.
add(116, "dardo", "Dardo", "Dart", (29, 8, 209, 37), ["dart"])
add(116, "azagaia", "Azagaia", "Javelin", (28, 57, 466, 93), ["javelin"])
add(116, "lanca-curta", "Lança curta", "Shortspear", (28, 108, 489, 152), ["shortspear"])
add(116, "foice-longa", "Foice longa", "Scythe", (86, 18, 582, 240), ["scythe"],
    [(86, 239), (86, 200), (180, 155), (480, 155), (480, 18),
     (546, 18), (557, 173), (582, 173), (582, 240)])
add(116, "bordao", "Bordão", "Quarterstaff", (27, 238, 527, 269), ["quarterstaff"])
add(116, "ranseur", "Ranseur", "Ranseur", (27, 273, 827, 370), ["ranseur"])
add(116, "guisarme", "Guisarme", "Guisarme", (26, 374, 852, 437), ["guisarme"])
add(116, "glaive", "Glaive", "Glaive", (30, 442, 876, 508), ["glaive"])
add(116, "lanca-longa", "Lança longa", "Longspear", (29, 518, 888, 550), ["longspear"])
add(116, "lanca-de-cavalaria-media", "Lança de cavalaria (Média)", "Lance (Medium)",
    (26, 580, 925, 700), ["lance"],
    [(26, 620), (235, 620), (235, 580), (300, 580), (320, 611),
     (925, 611), (925, 700), (26, 700)])
add(116, "lanca-de-cavalaria-pequena", "Lança de cavalaria (Pequena)", "Lance (Small)",
    (435, 549, 905, 608), ["lance"])
add(116, "kama", "Kama", "Kama", (550, 0, 736, 131), ["kama"],
    [(550, 0), (736, 0), (736, 38), (615, 38), (615, 131), (550, 131)])
add(116, "chicote", "Chicote", "Whip", (629, 88, 785, 247), ["whip"])
add(116, "siangham", "Siangham", "Siangham", (823, 126, 1018, 159), ["siangham"])
add(116, "nunchaku", "Nunchaku", "Nunchaku", (934, 247, 992, 433), ["nunchaku"])
for slug, pt, box in [
    ("estrela", "estrela", (847, 7, 902, 59)),
    ("agulha", "agulha", (901, 0, 942, 65)),
    ("laminas", "lâminas curvas", (941, 4, 988, 58)),
]:
    add(116, f"shuriken-{slug}", f"Shuriken (desenho em {pt})", "Shurikens",
        box, ["shuriken_5"], note="Forma visual da prancha; não constitui um subtipo de regras.")

# Printed p.118: bows, crossbows and bludgeoning weapons.
add(119, "virotes-de-besta", "Virotes de besta", "Crossbow Bolts",
    (84, 17, 208, 139), ["bolts_crossbow_10"],
    note="Conjunto de virotes tal como desenhado, com sobreposição entre as peças.")
add(119, "besta-de-mao", "Besta de mão", "Hand Crossbow", (12, 139, 204, 251), ["crossbow_hand"])
add(119, "besta-leve", "Besta leve", "Light Crossbow", (35, 276, 327, 433), ["crossbow_light"],
    [(35, 276), (327, 276), (327, 378), (175, 378), (100, 433), (35, 433)])
add(119, "besta-pesada", "Besta pesada e manivela", "Heavy Crossbow (with Winch)",
    (9, 518, 341, 665), ["crossbow_heavy"],
    note="Manivela de recarga incluída na própria ilustração.", components=["Besta pesada", "Manivela"])
add(119, "carregador-cinco-virotes", "Carregador de cinco virotes", "5-Bolt Clip for Repeating Crossbow",
    (286, 375, 409, 473), ["bolts_5"])
add(119, "flechas-e-aljava", "Flechas e aljava", "Arrows & Quiver", (349, 0, 531, 380), ["arrows_20"],
    note="As flechas se sobrepõem à aljava; o conjunto conserva as partes visíveis originais.",
    components=["Flechas", "Aljava"])
add(119, "besta-de-repeticao", "Besta de repetição", "Repeating Crossbow",
    (432, 360, 758, 543), ["crossbow_repeating_heavy", "crossbow_repeating_light"],
    [(538, 360), (758, 360), (758, 543), (432, 543), (432, 399), (538, 399)],
    note="A legenda da prancha não especifica leve ou pesada; não foram inventadas duas artes.")
add(119, "clava-grande", "Clava grande", "Greatclub", (449, 555, 726, 691), ["greatclub"])
add(119, "porrete", "Porrete", "Sap", (753, 546, 892, 609), ["sap"])
add(119, "clava", "Clava", "Club", (765, 632, 957, 688), ["club"])
add(119, "arco-curto-composto", "Arco curto composto", "Composite Shortbow",
    (595, 17, 682, 318), ["shortbow_composite"])
add(119, "arco-curto", "Arco curto", "Shortbow", (678, 10, 743, 303), ["shortbow"])
add(119, "arco-longo", "Arco longo", "Longbow", (747, 14, 822, 499), ["longbow"])
add(119, "arco-longo-composto", "Arco longo composto", "Composite Longbow",
    (829, 10, 980, 526), ["longbow_composite"])

# Printed p.119: axes, gauntlets, net and chain.
add(120, "manopla", "Manopla", "Gauntlet", (113, 29, 227, 128), ["gauntlet"])
add(120, "manopla-com-cravos", "Manopla com cravos", "Spiked Gauntlet",
    (202, 94, 322, 196), ["gauntlet_spiked"])
add(120, "rede", "Rede", "Net", (29, 134, 103, 689), ["net"],
    note="Rede recolhida, conforme o desenho original; não é uma rede aberta reconstruída.")
add(120, "alabarda", "Alabarda", "Halberd", (124, 233, 248, 695), ["halberd"])
add(120, "tridente", "Tridente", "Trident", (252, 239, 341, 695), ["trident"])
add(120, "machado-orc-duplo", "Machado orc duplo", "Orc Double Axe",
    (385, 1, 844, 240), ["axe_orc_double"],
    [(385, 1), (844, 1), (844, 240), (720, 240), (720, 166), (513, 166), (513, 240), (385, 240)])
add(120, "machadinha", "Machadinha", "Handaxe", (529, 185, 708, 256), ["handaxe"])
add(120, "machado-de-batalha", "Machado de batalha", "Battleaxe", (412, 268, 645, 337), ["battleaxe"])
add(120, "machado-de-arremesso", "Machado de arremesso", "Throwing Axe", (686, 333, 870, 391), ["axe_throwing"])
add(120, "urgrosh-anao", "Urgrosh anão", "Dwarven Urgrosh", (855, 0, 994, 410), ["urgrosh_dwarven"],
    [(855, 0), (994, 0), (994, 410), (880, 410), (880, 160), (855, 160)])
add(120, "machado-de-guerra-anao", "Machado de guerra anão", "Dwarven Waraxe",
    (674, 385, 940, 536), ["waraxe_dwarven"],
    [(674, 385), (798, 385), (798, 420), (940, 420), (940, 472), (820, 472), (820, 536), (674, 536)])
add(120, "machado-grande", "Machado grande", "Greataxe", (695, 482, 1005, 697), ["greataxe"],
    [(841, 482), (1005, 482), (1005, 697), (841, 697), (841, 626), (695, 626), (695, 556), (841, 556)])
add(120, "corrente-com-cravos", "Corrente com cravos", "Spiked Chain", (335, 337, 677, 695), ["chain_spiked"])

# Printed p.120: swords, hammers, flails and picks.
add(121, "mangual-pesado", "Mangual pesado", "Heavy Flail", (27, 20, 262, 212), ["flail_heavy"],
    [(27, 20), (262, 20), (262, 62), (88, 62), (88, 212), (27, 212)])
add(121, "mangual", "Mangual", "Light Flail", (333, 20, 524, 111), ["flail"],
    [(333, 20), (524, 20), (524, 111), (477, 111), (477, 63), (333, 63)])
add(121, "mangual-atroz", "Mangual atroz", "Dire Flail", (119, 81, 479, 212), ["flail_dire"],
    [(119, 81), (479, 81), (479, 212), (417, 212), (417, 117), (179, 117), (179, 212), (119, 212)])
add(121, "maca-estrela", "Maça-estrela", "Morningstar", (183, 143, 411, 194), ["morningstar"])
add(121, "maca-pesada", "Maça pesada", "Heavy Mace", (29, 210, 265, 276), ["mace_heavy"])
add(121, "maca-leve", "Maça leve", "Light Mace", (294, 221, 479, 251), ["mace_light"])
add(121, "martelo-gnomo-com-gancho", "Martelo gnomo com gancho", "Gnome Hooked Hammer",
    (153, 286, 292, 388), ["hammer_gnome_hooked"])
add(121, "martelo-leve", "Martelo leve", "Light Hammer", (28, 373, 181, 466), ["hammer_light"],
    [(28, 373), (84, 373), (84, 390), (181, 390), (181, 434), (84, 434), (84, 466), (28, 466)])
add(121, "martelo-de-guerra", "Martelo de guerra", "Warhammer", (35, 440, 244, 574), ["warhammer"],
    [(170, 440), (244, 440), (244, 574), (170, 574), (170, 536), (35, 536), (35, 479), (170, 479)])
add(121, "picareta-leve", "Picareta leve", "Light Pick", (319, 315, 452, 397), ["pick_light"])
add(121, "picareta-pesada", "Picareta pesada", "Heavy Pick", (273, 408, 457, 540), ["pick_heavy"],
    [(273, 408), (457, 408), (457, 480), (345, 480), (345, 540), (273, 540)])
add(121, "funda", "Funda e bolsa de balas", "Sling (with Bullets in pouch)",
    (160, 577, 336, 675), ["sling", "bullets_sling_10"], components=["Funda", "Balas de funda"])
add(121, "adaga-de-soco", "Adaga de soco (katar)", "Punching Dagger (Katar)",
    (372, 600, 582, 669), ["dagger_punching"])
add(121, "kukri", "Kukri", "Kukri", (385, 496, 558, 571), ["kukri"])
add(121, "foice-curta", "Foice curta", "Sickle", (537, 28, 689, 168), ["sickle"])
add(121, "adaga", "Adaga", "Dagger", (780, 40, 925, 94), ["dagger"])
add(121, "espada-curta", "Espada curta", "Short Sword", (715, 96, 924, 151), ["sword_short"])
add(121, "espada-longa", "Espada longa", "Longsword", (586, 151, 924, 216), ["longsword"],
    [(586, 151), (924, 151), (924, 208), (850, 214), (835, 207), (586, 207)])
add(121, "espada-bastarda", "Espada bastarda", "Bastard Sword", (512, 201, 919, 301), ["sword_bastard"],
    [(512, 222), (807, 222), (807, 201), (836, 201), (836, 226), (919, 226), (919, 301), (512, 301)])
add(121, "espada-larga", "Espada larga", "Greatsword", (472, 296, 923, 392), ["greatsword"])
add(121, "espada-de-duas-laminas", "Espada de duas lâminas", "Two-Bladed Sword",
    (481, 395, 924, 438), ["sword_two_bladed"])
add(121, "alfange", "Alfange", "Falchion", (584, 448, 924, 535), ["falchion"])
add(121, "cimitarra", "Cimitarra", "Scimitar", (596, 537, 925, 602), ["scimitar"])
add(121, "sabre", "Sabre (rapier)", "Rapier", (679, 602, 924, 669), ["rapier"])

# Printed p.124: plate armour, shields, locked gauntlet.
for slug, pt, en, box, ids in [
    ("loriga-segmentada", "Loriga segmentada", "Banded Armor", (0, 45, 147, 338), ["banded_mail"]),
    ("cota-de-talas", "Cota de talas", "Splint Mail", (191, 42, 332, 352), ["splint_mail"]),
    ("peitoral-de-aco", "Peitoral de aço", "Breastplate", (358, 0, 507, 353), ["breastplate"]),
    ("meia-armadura", "Meia-armadura", "Half-Plate", (529, 45, 694, 355), ["half_plate"]),
    ("armadura-de-batalha", "Armadura de batalha", "Full Plate", (719, 0, 906, 390), ["full_plate"]),
]:
    add(125, slug, pt, en, box, ids, category="armaduras")
for slug, pt, en, box, ids in [
    ("escudo-de-corpo", "Escudo de corpo", "Tower Shield", (81, 350, 219, 655), ["shield_tower"]),
    ("broquel", "Broquel", "Buckler", (505, 389, 595, 475), ["buckler"]),
    ("escudo-de-madeira-com-cravos", "Escudo de madeira com cravos", "Spiked Wooden Shield", (490, 510, 618, 645), []),
    ("escudo-grande-de-metal", "Escudo grande de metal", "Large Metal Shield", (668, 435, 835, 656), ["shield_heavy_steel"]),
]:
    add(125, slug, pt, en, box, ids, category="escudos",
        note="Nome da legenda original. Tamanho, material e pontas desenhadas não acrescentam propriedades mecânicas não confirmadas.")
add(125, "manopla-de-seguranca", "Manopla de segurança", "Locked Gauntlet",
    (274, 387, 434, 532), ["gauntlet_locked"], category="objetos",
    note="A lâmina aparece na própria ilustração para demonstrar o uso da manopla.")

# Printed p.125: light/medium armour and original magnified construction details.
for slug, pt, en, box, ids in [
    ("armadura-acolchoada", "Armadura acolchoada", "Padded Armor", (0, 5, 170, 339), ["padded"]),
    ("corselete-de-couro", "Corselete de couro / couro batido", "Leather Armor (Plain or Studded)", (199, 4, 387, 304), ["leather", "studded_leather"]),
    ("gibao-de-peles", "Gibão de peles", "Hide Armor", (405, 0, 586, 356), ["hide"]),
    ("brunea", "Brunea", "Scale Mail", (611, 0, 805, 248), ["scale_mail"]),
    ("cota-de-malha", "Cota de malha", "Chainmail", (829, 11, 1003, 361), ["chainmail"]),
    ("camisao-de-cota-de-malha", "Camisão de cota de malha", "Chain Shirt", (196, 378, 377, 670), ["chain_shirt"]),
]:
    add(126, slug, pt, en, box, ids, category="armaduras",
        note="Couro simples e com rebites são opções mostradas no mesmo desenho original." if slug == "corselete-de-couro" else None)
add(126, "detalhe-aneis-da-malha", "Detalhe dos anéis da malha", "Close-Up of Chainmail",
    (422, 493, 586, 636), category="detalhes",
    note="Já é uma ampliação no livro. Não comparar seu tamanho com os equipamentos completos.")
add(126, "detalhe-escamas-da-brunea", "Detalhe das escamas da brunea", "Close-Up of Scale Mail",
    (607, 409, 832, 644), category="detalhes",
    note="Já é uma ampliação no livro. Não comparar seu tamanho com os equipamentos completos.")

# Printed p.127: shop sundries, alchemical substances and containers.
def obj(page, slug, pt, en, box, polygon=None, note=None, components=()):
    add(page, slug, pt, en, box, polygon=polygon, note=note,
        category="objetos", components=components)


obj(128, "frasco-pequeno", "Frasco pequeno", "Vial", (27, 27, 63, 115))
obj(128, "antidoto", "Antídoto", "Antitoxin", (103, 14, 161, 116))
obj(128, "frasco", "Frasco", "Flask", (204, 23, 260, 121))
obj(128, "agua-benta", "Água benta", "Holy Water", (40, 138, 102, 254))
obj(128, "acido", "Ácido", "Acid", (119, 158, 196, 253))
obj(128, "anel-de-sinete", "Anel de sinete", "Signet Ring", (238, 201, 290, 244))
obj(128, "fogo-alquimico", "Fogo alquímico", "Alchemist's Fire", (188, 262, 267, 380))
obj(128, "bolsa-de-cola", "Bolsa de cola", "Tanglefoot Bag", (14, 296, 157, 425))
obj(128, "pedra-trovao", "Pedra-trovão", "Thunderstone", (279, 345, 356, 424),
    [(279, 345), (331, 345), (331, 355), (356, 355), (356, 424), (279, 424)])
obj(128, "jarro-de-barro", "Jarro de barro", "Clay Jug", (307, 144, 459, 364),
    [(307, 144), (459, 144), (459, 364), (350, 364), (350, 350), (307, 350)])
obj(128, "palitos-fosforo", "Palitos de fósforo alquímicos", "Tindertwigs", (306, 28, 449, 148),
    note="Conjunto original de palitos, sem reconstrução das áreas em que se sobrepõem.")
obj(128, "bastoes-de-fumaca", "Bastões de fumaça", "Smokesticks", (474, 55, 632, 211),
    [(562, 55), (632, 55), (632, 90), (553, 211), (474, 211), (474, 180)])
obj(128, "tocha", "Tocha", "Torch", (565, 23, 762, 278),
    [(701, 23), (762, 23), (762, 85), (609, 278), (565, 256), (565, 228)])
obj(128, "bastao-solar", "Bastão solar", "Sunrod", (620, 105, 781, 291),
    [(749, 105), (781, 112), (781, 154), (712, 203), (672, 255),
     (654, 291), (620, 291), (626, 255), (661, 206), (710, 156)])
obj(128, "pe-de-cabra", "Pé de cabra", "Crowbar", (682, 153, 839, 339),
    [(806, 153), (839, 153), (813, 221), (765, 279), (706, 339), (682, 320), (697, 287), (763, 231), (795, 195)])
obj(128, "algibeira", "Algibeira", "Belt Pouch", (841, 44, 945, 205))
obj(128, "ferramentas-de-ladrao", "Ferramentas de ladrão", "Thieves' Tools", (746, 243, 977, 443),
    [(800, 247), (825, 243), (875, 250), (977, 318), (977, 443),
     (846, 443), (746, 350), (746, 310), (767, 293), (761, 285), (768, 274), (780, 258)],
    note="Estojo com as ferramentas sobrepostas conforme a prancha, não peças reconstruídas.")
obj(128, "luneta", "Luneta", "Spyglass", (417, 288, 575, 499),
    [(529, 288), (575, 302), (571, 329), (460, 499), (417, 479), (423, 448)])
obj(128, "estojo-de-mapas-pergaminhos", "Estojo de mapas ou pergaminhos", "Case for Maps or Scrolls",
    (405, 401, 649, 659), [(577, 401), (648, 447), (490, 659), (405, 631), (416, 589)])
obj(128, "espelho-de-aco", "Espelho de aço", "Steel Mirror", (672, 378, 786, 505))
obj(128, "lamparina-comum", "Lamparina comum", "Common Lamp", (582, 536, 774, 656))
obj(128, "lanterna-coberta", "Lanterna furta-fogo (foco direcionado)", "Bullseye Lantern", (783, 448, 967, 667))
obj(128, "grimorio-com-tinteiro", "Grimório e tinteiro", "Wizard's Spellbook and Ink", (20, 439, 415, 636),
    [(20, 439), (415, 439), (415, 627), (395, 633), (321, 633), (300, 624), (265, 635), (20, 635)],
    note="O tinteiro encobre parte da borda do livro. Conjunto preservado para não reconstruir a parte oculta; há também um recorte do tinteiro visível.",
    components=["Grimório", "Tinteiro"])
obj(128, "tinteiro", "Tinteiro", "Ink", (319, 568, 386, 638),
    [(341, 573), (351, 569), (367, 571), (372, 578), (371, 591), (380, 600),
     (384, 617), (378, 625), (363, 630), (341, 631), (328, 626), (322, 620),
     (324, 603), (333, 594), (338, 590), (339, 578)])
obj(128, "caneta-de-pena", "Caneta de pena", "Inkpen", (300, 626, 410, 669),
    [(300, 629), (328, 629), (410, 649), (410, 669), (300, 649)])

# Printed p.130: adventuring tools. The manacle drawings are separated by masks.
obj(131, "barraca", "Barraca", "Tent", (9, 48, 270, 177),
    note="Barraca dobrada, exatamente como está desenhada.")
obj(131, "arpeu-e-corda", "Arpéu e corda", "Grappling Hook and Rope", (272, 44, 498, 153),
    [(272, 44), (498, 44), (498, 113), (464, 113), (464, 153), (272, 153)],
    components=["Arpéu", "Corda"])
obj(131, "kit-de-cura", "Kit de cura", "Healer's Kit", (441, 28, 700, 239),
    [(521, 28), (700, 28), (700, 239), (441, 239), (441, 153), (462, 145), (468, 124), (511, 114), (521, 106)])
obj(131, "kit-de-escalada", "Kit de escalada", "Climber's Kit", (181, 168, 389, 293),
    note="A legenda original informa que o arreio e as luvas não estão mostrados; não foram criados.")
obj(131, "pitao", "Pitão", "Piton", (384, 173, 445, 233))
obj(131, "kit-de-disfarces", "Kit de disfarces", "Disguise Kit", (357, 241, 543, 401),
    [(404, 241), (543, 241), (543, 369), (473, 369), (473, 401), (357, 401), (357, 306), (404, 306)])
obj(131, "bolsa-de-componentes", "Bolsa de componentes de magia", "Spell Component Pouch", (558, 237, 672, 379))
obj(131, "lente-de-aumento", "Lente de aumento", "Lens", (722, 315, 825, 379),
    [(746, 315), (805, 315), (805, 331), (825, 331), (825, 376), (806, 379),
     (762, 379), (722, 357), (722, 343), (746, 343)])
obj(131, "lanterna-furta-fogo", "Lanterna coberta", "Hooded Lantern", (26, 207, 163, 445))
obj(131, "estrepes", "Estrepes", "Caltrops", (187, 337, 324, 480))
obj(131, "ariete-portatil", "Aríete portátil", "Portable Ram", (429, 378, 960, 474),
    [(481, 378), (960, 378), (960, 474), (429, 474), (429, 410), (481, 410)])
obj(131, "vara-de-tres-metros", "Vara de 3 m (10 pés)", "10-foot Pole", (32, 477, 953, 514),
    note="O comprimento vem do nome do item no livro, não de uma medição da ilustração.")
obj(131, "escada-de-tres-metros", "Escada de 3 m (10 pés)", "10-foot Ladder", (24, 523, 952, 660),
    note="O comprimento vem do nome do item no livro, não de uma medição da ilustração.")
obj(131, "algemas-obra-prima", "Algemas (obra-prima)", "Manacles (Masterwork)", (705, 0, 955, 340),
    [(705, 0), (900, 0), (900, 90), (797, 90), (797, 111), (776, 111),
     (745, 146), (745, 185), (790, 192), (817, 217), (831, 245),
     (955, 291), (955, 340), (835, 340), (835, 329), (705, 310)],
    note="Preservados o conjunto ligado por corrente e sua posição original; a outra figura de algemas foi excluída por máscara.")
obj(131, "algemas", "Algemas", "Manacles", (751, 91, 958, 205),
    [(789, 91), (958, 91), (958, 201), (808, 201), (800, 194),
     (780, 194), (780, 191), (751, 191), (751, 146), (789, 115)])


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/arial.ttf", size)


def write_owned(path, data, expected=None):
    """Do not overwrite a file changed since the last manifest/read."""
    if path.exists():
        actual = path.read_bytes()
        if actual == data:
            return
        if expected is None or digest(actual) != expected:
            raise RuntimeError(f"Arquivo existente sem correspondência de hash: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".phb-equipment-tmp")
    with temporary.open("xb") as out:
        out.write(data)
    temporary.replace(path)


def equipment_catalog():
    module = ast.parse((ROOT / "dndtools/dnd/tools/forge_equipment.py").read_text(encoding="utf-8"))
    for node in module.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "EQUIPMENT" for t in node.targets):
            items = ast.literal_eval(node.value)
            return {k: v for k, v in items.items() if any(s.get("book_id") == 6 for s in v.get("sources", []))}
    raise RuntimeError("Catálogo EQUIPMENT não encontrado.")


def make_coverage(entries):
    catalog = equipment_catalog()
    coverage = []
    for key, item in catalog.items():
        matches = [e["file_name"] for e in entries if key in e["catalog_equipment_ids"]]
        # A rules action/upgrade is not a separate, independently illustrated object.
        status = "illustrated" if matches else "no_dedicated_labelled_illustration"
        coverage.append({"id": key, "name_en": item["name"], "name_pt_br": item["name_pt"],
                         "kind": item["kind"], "status": status, "files": matches})
    return {"scope": "Pranchas identificadas do capítulo 7 e referências PHB do catálogo local. A lista de objetos recortados consta integralmente no manifesto.",
            "chapter_pdf_pages_checked": [112, 133], "illustrated_plate_pdf_pages": list(PLATES),
            "catalog_coverage": coverage,
            "goods_without_dedicated_illustration_examples": [
                "Backpack", "Barrel", "Basket", "Bedroll", "Bell", "Blanket, winter",
                "Block and tackle", "Bottle, wine, glass", "Bucket", "Candle", "Canvas",
                "Chain", "Chalk", "Chest", "Firewood", "Fishhook", "Fishing net",
                "Flint and steel", "Hammer", "Lock", "Mug/Tankard, clay", "Oil",
                "Paper", "Parchment", "Pick, miner's", "Pitcher, clay", "Pot, iron",
                "Rations, trail", "Sack", "Sealing wax", "Sewing needle", "Signal whistle",
                "Sledge", "Soap", "Spade or shovel", "Waterskin", "Whetstone",
                "Everburning torch", "Alchemist's lab", "Artisan's tools", "Holly and mistletoe",
                "Holy symbol", "Hourglass", "Musical instrument", "Scale, merchant's", "Water clock",
            ],
            "other_shop_sections_without_separate_equipment_plates": [
                "Roupas", "Comida, bebida e hospedagem", "Montarias e seus equipamentos",
                "Transporte", "Conjuração e serviços"],
            "notes": [
                "Ausência de recorte não é autorização para criar uma ilustração.",
                "A lista de exemplos de bens sem arte não se apresenta como inventário exaustivo de todos os preços e variantes da loja.",
                "Desenhos não confirmam materiais, modificações, tamanhos ou outras regras além de sua legenda.",
            ]}


def gallery(entries):
    esc = html.escape
    figures = []
    for e in entries:
        w, h = e["output"]["dimensions_pixels"].values()
        notes = " ".join(e["notes"])
        figures.append(f'''<figure data-category="{e['category']}" data-search="{esc(e['name_pt_br']+' '+e['name_en'], quote=True)}">
<figcaption><strong>{esc(e['name_pt_br'])}</strong><span>{esc(e['name_en'])}</span>
<small>Página {e['source']['printed_page']} · PDF {e['source']['pdf_page_1_based']}<br>{w} × {h} px · 150 DPI</small>
<a href="{e['file_name']}" download>Baixar PNG</a><details><summary>Observações</summary>{esc(notes)}</details></figcaption>
<div class="viewport"><img src="{e['file_name']}" alt="{esc(e['name_pt_br'], quote=True)}" loading="lazy" style="--w:{w};--h:{h}" width="{w}" height="{h}"></div></figure>''')
    buttons = '<option value="">Todas as categorias</option>' + ''.join(f'<option value="{k}">{v}</option>' for k, v in CATEGORIES.items())
    return ('''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Livro do Jogador: equipamentos ilustrados</title><style>
*{box-sizing:border-box}body{margin:0;font:16px system-ui,sans-serif;color:#252b32;background:#f5f3ef;--zoom:1}
header,main{max-width:1400px;margin:auto;padding:22px}header h1{font-size:27px}header p{max-width:1050px;line-height:1.6}
nav{position:sticky;top:0;z-index:2;background:#fff;padding:12px 22px;border-block:1px solid #ccd0d6;display:flex;gap:12px;flex-wrap:wrap;align-items:center}
input,select,button{font:inherit;padding:7px;border:1px solid #a4acb4;border-radius:4px}input{width:230px}a{color:#174e85}
figure{display:grid;grid-template-columns:230px minmax(0,1fr);gap:15px;margin:0 0 16px;background:white;border:1px solid #d2d6db;border-radius:6px;padding:16px}
figcaption{line-height:1.5}figcaption strong,figcaption span,figcaption small,figcaption a{display:block}figcaption small{color:#586370;margin-block:8px}details{font-size:12px;margin-top:9px}
.viewport{overflow:auto;padding:8px;background:#fff;display:flex;align-items:flex-start;min-height:85px}img{width:calc(var(--w)*var(--zoom)*1px);height:calc(var(--h)*var(--zoom)*1px);max-width:none;flex-shrink:0;object-fit:contain}
[hidden]{display:none!important}.warning{padding:12px;background:#fff3d0;border-left:4px solid #9b7922}@media(max-width:650px){figure{grid-template-columns:1fr}header,main{padding:12px}}
</style><header><h1>Equipamentos ilustrados do Livro do Jogador</h1>
<p>Recortes das oito pranchas originais do <em>Player's Handbook (Premium Edition), D&D 3.5</em>. Arte de Lars Grant-West. Todos os PNGs usam <strong>150 DPI e a mesma escala de página</strong>. A dimensão varia com o desenho original; nenhuma peça é aumentada sozinha para preencher um quadro.</p>
<p>Use o zoom conjunto para examinar e comparar. As áreas podem ter rolagem horizontal. O livro não estabelece escala física única entre pranchas; os dois detalhes de malha e escamas já são ampliações na própria fonte e ficam identificados à parte.</p>
<p class="warning">A fonte é raster de aproximadamente 150 DPI. Zoom amplia a visualização, sem recuperar detalhes ausentes. Conjuntos sobrepostos foram preservados quando separar exigiria reconstrução.</p>
<p><a href="livro-do-jogador-equipamentos-150dpi.zip">Baixar lote completo (ZIP)</a> · <a href="manifest.json">Manifesto</a> · <a href="cobertura.md">Cobertura e limitações</a></p></header>
<nav><label>Busca <input id="search" type="search" placeholder="Nome em português ou inglês"></label><select id="category">''' + buttons + '''</select>
<label>Zoom conjunto <select id="zoom"><option value="0.5">50%</option><option value="1" selected>100% (pixels nativos)</option><option value="1.5">150%</option><option value="2">200%</option><option value="3">300%</option></select></label><output id="count"></output></nav><main>''' + ''.join(figures) + '''</main>
<script>
const rows=[...document.querySelectorAll('figure')],s=document.querySelector('#search'),c=document.querySelector('#category');
const norm=x=>x.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function filter(){let n=0;for(const r of rows){r.hidden=!!((c.value&&r.dataset.category!==c.value)||!norm(r.dataset.search).includes(norm(s.value)));if(!r.hidden)n++}document.querySelector('#count').textContent=n+' recortes'}
s.addEventListener('input',filter);c.addEventListener('change',filter);document.querySelector('#zoom').addEventListener('change',e=>document.body.style.setProperty('--zoom',e.target.value));filter();
</script></html>''').encode("utf-8")


def contact_sheets(entries, output):
    """Review sheets show final files, at a single 0.8 scale in every cell."""
    files = {}
    for page in PLATES:
        subset = [e for e in entries if e["source"]["pdf_page_1_based"] == page]
        for start in range(0, len(subset), 8):
            batch = subset[start:start + 8]
            # Two columns; common scale, variable row height based on the drawings.
            rows = [batch[i:i + 2] for i in range(0, len(batch), 2)]
            heights = [max(e["output"]["dimensions_pixels"]["height"] for e in row) * .8 + 72 for row in rows]
            sheet = Image.new("RGB", (1580, int(sum(heights)) + 56), "#e2e7ed")
            draw = ImageDraw.Draw(sheet)
            draw.text((15, 10), f"PDF {page} / página impressa {page - 1} / escala de revisão comum: 80%", fill="black", font=font(20))
            y = 48
            for row, height in zip(rows, heights):
                for col, e in enumerate(row):
                    x = col * 790 + 12
                    draw.text((x, y + 2), e["name_pt_br"], fill="black", font=font(19))
                    draw.text((x, y + 26), f"{e['file_name']} | {e['output']['dimensions_pixels']}", fill="#405060", font=font(12))
                    image = Image.open(output / e["file_name"]).convert("RGBA")
                    image = image.resize((max(1, round(image.width * .8)), max(1, round(image.height * .8))), Image.Resampling.LANCZOS)
                    sheet.paste(image, (x, int(y + 50)), image)
                y += height
            data = BytesIO()
            sheet.save(data, "PNG")
            files[f"revisao/pdf-{page}-{start // 8 + 1}.png"] = data.getvalue()
    return files


def package(output, files, expected):
    data = BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in files:
            archive.write(output / name, name)
    name = "livro-do-jogador-equipamentos-150dpi.zip"
    write_owned(output / name, data.getvalue(), expected.get(name))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--output", type=Path, default=ROOT / "output/ilustracoes-equipamentos")
    parser.add_argument("--record-visual-review", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    manifest_path = output / "manifest.json"
    previous_bytes = manifest_path.read_bytes() if manifest_path.exists() else None
    previous = json.loads(previous_bytes) if previous_bytes else {"schema_version": 1, "entries": []}
    old_collection = previous.get("collection", {})
    expected = dict(old_collection.get("artifact_sha256", {}))
    previous_current = {e["file_name"]: e for e in previous["entries"] if e.get("collection_id") == COLLECTION}
    for name, entry in previous_current.items():
        expected[name] = entry["output"]["sha256"]
    preserved = [e for e in previous["entries"] if e.get("collection_id") != COLLECTION]
    archive_name = "livro-do-jogador-equipamentos-150dpi.zip"
    archive_path = output / archive_name
    if archive_path.exists():
        if old_collection.get("id") != COLLECTION:
            raise RuntimeError("ZIP preexistente sem manifesto desta coleção.")
        archive_expected = {**expected, "manifest.json": digest(previous_bytes)}
        archive_expected.update({e["file_name"]: e["output"]["sha256"] for e in preserved})
        with zipfile.ZipFile(archive_path) as archive:
            assert set(archive.namelist()) == set(old_collection["package_files"])
            for name in archive.namelist():
                if digest(archive.read(name)) != archive_expected.get(name):
                    raise RuntimeError(f"Conteúdo do ZIP mudou fora do extrator: {name}")
        expected[archive_name] = digest(archive_path.read_bytes())
    if args.record_visual_review:
        if not previous_current:
            raise RuntimeError("Gere e inspecione os recortes antes de registrar a revisão visual.")
        for name, e in previous_current.items():
            if digest((output / name).read_bytes()) != e["output"]["sha256"]:
                raise RuntimeError(f"PNG mudou após a revisão: {name}")
            e["validation"]["final_png_opened_and_visually_reviewed"] = True
            e["validation"]["visually_checked_at_utc"] = datetime.now(timezone.utc).isoformat()
        previous["collection"]["visual_review"] = "all_final_pngs_reviewed"
        write_owned(manifest_path, json_bytes(previous), digest(previous_bytes))
        package(output, previous["collection"]["package_files"], expected)
        print(json.dumps({"visual_review_recorded": len(previous_current)}, ensure_ascii=False))
        return

    names = [s["slug"] for s in SPECS]
    assert len(names) == len(set(names)), "Slugs repetidos"
    artifacts = {}
    entries = []
    with fitz.open(args.pdf) as document:
        decoded = {}
        for page_number, xref in PLATES.items():
            page = document[page_number - 1]
            pix = fitz.Pixmap(document, xref)
            original_space = pix.colorspace.name
            pix = fitz.Pixmap(fitz.csRGB, pix)
            decoded[page_number] = (Image.frombytes("RGB", (pix.width, pix.height), pix.samples),
                                    page.get_image_rects(xref)[0], original_space)
        for spec in SPECS:
            page_number = spec["pdf_page"]
            source, placement, original_space = decoded[page_number]
            box = spec["crop_box_pixels"]
            x0, y0, x1, y1 = box
            assert 0 <= x0 < x1 <= source.width and 0 <= y0 < y1 <= source.height, spec["slug"]
            crop = source.crop(box).convert("RGBA")
            mask = Image.new("L", crop.size, 255)
            if spec["polygon_pixels"]:
                mask = Image.new("L", crop.size, 0)
                ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in spec["polygon_pixels"]], fill=255)
                crop.putalpha(mask)
            width_points = (x1 - x0) * placement.width / source.width
            height_points = (y1 - y0) * placement.height / source.height
            size = (round(width_points * DPI / 72), round(height_points * DPI / 72))
            resampled = size != crop.size
            if resampled:
                crop = crop.resize(size, Image.Resampling.LANCZOS)
            # Content check: there must be visible ink, not just paper or an empty mask.
            visible_ink = sum(1 for r, g, b, a in crop.getdata() if a > 200 and min(r, g, b) < 150)
            assert visible_ink > 10, spec["slug"]
            image_data = BytesIO()
            crop.save(image_data, "PNG", dpi=(DPI, DPI))
            filename = f"padronizados/{spec['slug']}.png"
            payload = image_data.getvalue()
            artifacts[filename] = payload
            old = previous_current.get(filename)
            validation = {"pixel_pipeline_verified": True, "final_png_opened_and_visually_reviewed": False,
                          "visually_checked_at_utc": None, "user_approval": "pending"}
            if old and old["output"]["sha256"] == digest(payload):
                validation = old["validation"]
            entries.append({
                "collection_id": COLLECTION, "file_name": filename, "name_pt_br": spec["name_pt_br"],
                "name_en": spec["name_en"], "category": spec["category"],
                "components": spec["components"], "catalog_equipment_ids": spec["catalog_equipment_ids"],
                "source": {"book": "Player's Handbook (Premium Edition), D&D 3.5", "pdf_file": args.pdf.name,
                           "pdf_path": str(args.pdf.resolve()), "printed_page": page_number - 1,
                           "pdf_page_1_based": page_number, "pdf_page_index_0_based": page_number - 1,
                           "page_dimensions_points": {"width": 594, "height": 783},
                           "embedded_image": {"xref": PLATES[page_number], "dimensions_pixels": {"width": source.width, "height": source.height},
                                              "colorspace": original_space, "placement_page_points": list(placement),
                                              "effective_dpi_x": source.width / placement.width * 72,
                                              "effective_dpi_y": source.height / placement.height * 72},
                           "illustrator_credit": "Lars Grant-West (crédito/assinatura nas pranchas originais)"},
                "extraction": {"method": "embedded_image_crop_at_common_page_scale", "crop_box_pixels": dict(zip(["left", "top", "right", "bottom"], box)),
                               "coordinate_system": "Pixels nativos do xref; origem superior esquerda, x para a direita, y para baixo; right/bottom exclusivos.",
                               "polygon_pixels": spec["polygon_pixels"], "native_image_dimensions_pixels": {"width": source.width, "height": source.height},
                               "native_crop_dimensions_pixels": {"width": x1 - x0, "height": y1 - y0},
                               "crop_box_page_points": [placement.x0 + x0 / source.width * placement.width, placement.y0 + y0 / source.height * placement.height,
                                                        placement.x0 + x1 / source.width * placement.width, placement.y0 + y1 / source.height * placement.height],
                               "render_dpi": None, "render_scale": None, "output_dpi": DPI, "common_pixels_per_page_point": DPI / 72,
                               "resampling": "LANCZOS, correção subpercentual para a mesma escala de página" if resampled else None,
                               "color_conversion": f"{original_space} para RGB via PyMuPDF; alfa somente da máscara de isolamento."},
                "output": {"format": "PNG", "dimensions_pixels": {"width": crop.width, "height": crop.height}, "color_mode": "RGBA",
                           "dpi": DPI, "bytes": len(payload), "sha256": digest(payload)},
                "validation": validation,
                "notes": spec["notes"] + ["Mesma escala de página e densidade de 150 DPI para todo o lote; sem ajuste individual para preencher quadros.",
                                           "Proporção gráfica original preservada, com arredondamento inferior a um pixel. Não é uma escala física universal entre pranchas.",
                                           "Fundo original preservado dentro do recorte; nenhuma parte do equipamento foi redesenhada ou reconstruída."]})

    # Prepare everything before modifying any existing deliverable.
    artifacts["index.html"] = gallery(entries)
    artifacts["recortes.json"] = json_bytes({"collection_id": COLLECTION, "output_dpi": DPI, "plates": PLATES, "crops": SPECS})
    coverage = make_coverage(entries)
    artifacts["cobertura.json"] = json_bytes(coverage)
    counts = Counter(e["category"] for e in entries)
    lines = ["# Ilustrações de equipamentos do Livro do Jogador", "",
             f"{len(entries)} PNGs: " + "; ".join(f"{count} {CATEGORIES[key]}" for key, count in counts.items()) + ".", "",
             "Fonte: Player's Handbook (Premium Edition), D&D 3.5, arte de Lars Grant-West.",
             "Páginas impressas: 115, 118, 119, 120, 124, 125, 127 e 130 (PDF: +1).", "",
             "## Resolução e proporção", "",
             "Todos os arquivos padronizados têm 150 DPI e a mesma razão entre pontos da página e pixels. As fontes raster têm aproximadamente 150 DPI. Não houve ampliação artificial para aparentar mais detalhe. Correções inferiores a 0,23% e arredondamento de menos de um pixel alinham as densidades das oito imagens.",
             "A galeria não força imagens a ocupar a mesma largura/altura e seu zoom atua em todas ao mesmo tempo. As pranchas não definem medidas físicas oficiais entre si. Os dois detalhes de construção já são ampliados na fonte e ficam separados das peças.", "",
             "## Separação e limites da fonte", "",
             "As legendas são elementos do PDF separados das imagens embutidas. Não entraram nos PNGs. Máscaras poligonais apenas excluem regiões com objetos vizinhos, preservando os pixels originais dentro do recorte.",
             "O grimório tem parte da borda encoberta pelo tinteiro: o conjunto foi preservado e o tinteiro também foi recortado separadamente. Flechas com aljava, virotes, kits e acessórios sobrepostos permanecem como na fonte. A manopla de segurança inclui a lâmina usada no próprio desenho para demonstrar sua função. A barraca e a rede aparecem recolhidas; o kit de escalada não mostra arreio/luvas.",
             "Uma única arte representa as opções de couro simples/com rebites; a besta de repetição não distingue leve/pesada na legenda. Não foram inventadas imagens duplicadas para preencher variantes.", "",
             "## Registros do catálogo PHB sem ilustração própria identificada", ""]
    for row in coverage["catalog_coverage"]:
        if row["status"] != "illustrated":
            lines.append(f"- {row['name_pt_br']} / {row['name_en']} (`{row['id']}`).")
    lines += ["", "A lista inclui ações de ataque e modificações que não correspondem a uma peça isolada. Não tratar uma arte genérica de escudo como confirmação automática de todas as combinações de tamanho/material/cravos.",
              "", "## Outros bens sem desenho próprio nas pranchas", "",
              ", ".join(coverage["goods_without_dedicated_illustration_examples"]) + ".", "",
              "Esses exemplos não substituem o inventário completo de preços/variantes. Roupas, comida/hospedagem, montarias, transporte e serviços não possuem pranchas separadas de equipamentos neste capítulo. Não foram criadas artes para itens não ilustrados.",
              "", "## Arquivos e reprodução", "",
              "- `padronizados/`: lote atual com escala/densidade comum.",
              "- `index.html`: galeria local, busca PT/EN e zoom conjunto, sem dependências de rede.",
              "- `manifest.json`: origem, xref, coordenadas, máscara, dimensões, DPI, hashes e estado da inspeção visual por arquivo.",
              "- `recortes.json`: plano exato de recortes.", "- `revisao/`: pranchas de conferência dos PNGs finais, todas com a mesma redução de 80%.",
              ("- `adaga.png` na raiz: amostra histórica nativa, preservada; a galeria usa `padronizados/adaga.png`."
               if (output / "adaga.png").is_file() else "- A galeria usa `padronizados/adaga.png`; não há amostra histórica neste diretório."),
              "", "Reproduzir com `python -X utf8 scripts/extract_phb_equipment_illustrations.py`. A revisão visual é uma etapa humana/agente distinta; só registrar após abrir e conferir os resultados.",
              "", "O trabalho é exclusivamente local, sem importação no banco ou publicação no site.", ""]
    artifacts["cobertura.md"] = "\n".join(lines).encode("utf-8")
    for name, data in artifacts.items():
        path = output / name
        if path.exists() and path.read_bytes() != data and (name not in expected or digest(path.read_bytes()) != expected[name]):
            raise RuntimeError(f"Arquivo existente precisa ser conferido antes de sobrescrever: {path}")
    for name, data in artifacts.items():
        write_owned(output / name, data, expected.get(name))
    sheets = contact_sheets(entries, output)
    for name, data in sheets.items():
        write_owned(output / name, data, expected.get(name))
    artifacts.update(sheets)
    historical_sample = (output / "adaga.png").is_file()
    package_files = list(artifacts) + ["manifest.json"] + (["adaga.png"] if historical_sample else [])
    result = {**previous, "schema_version": 2, "current_collection_id": COLLECTION,
              "collection": {"id": COLLECTION, "output_dpi": DPI, "pixels_per_page_point": DPI / 72,
                             "plates_pdf_pages": list(PLATES), "counts": dict(counts), "png_count": len(entries),
                             "scope": "Todas as figuras de equipamentos das oito pranchas do capítulo 7, com detalhes ampliados identificados à parte.",
                             "visual_review": "pending" if any(not e["validation"]["final_png_opened_and_visually_reviewed"] for e in entries) else "all_final_pngs_reviewed",
                             "original_sample_preserved": "adaga.png" if historical_sample else None, "previous_single_item_stop_superseded_by_user_batch_request": True,
                             "artifact_sha256": {k: digest(v) for k, v in artifacts.items()}, "package_files": package_files},
              "entries": preserved + entries}
    write_owned(manifest_path, json_bytes(result), digest(previous_bytes) if previous_bytes else None)
    package(output, package_files, expected)
    # Read back every output: encoded pixel content, uniform DPI, dimensions, SHA.
    for entry in entries:
        path = output / entry["file_name"]
        assert digest(path.read_bytes()) == entry["output"]["sha256"]
        with Image.open(path) as image:
            image.load()
            assert image.size == tuple(entry["output"]["dimensions_pixels"].values())
            assert all(abs(d - DPI) < .02 for d in image.info["dpi"]), path
    readback = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert readback["entries"][:len(preserved)] == preserved
    print(json.dumps({"png_count": len(entries), "counts": dict(counts), "uniform_dpi": DPI,
                      "contact_sheets": list(sheets), "output": str(output),
                      "all_pngs_read_back": True, "original_manifest_entries_preserved": len(preserved)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
