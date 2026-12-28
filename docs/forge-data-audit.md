# Dados da Forja: cobertura e conferência

Inventário público capturado em 28/12/2026: **263 aprimoramentos**, mais 89 itens mundanos exportados para a frente de equipamentos e materiais. Nenhuma escrita no catálogo ou em produção foi feita por esta frente.

Os 263 registros foram confrontados visualmente com os PDFs locais para identidade, preço, compatibilidade, requisitos de criação e sinergias. A revisão não certifica a tradução integral das descrições já publicadas; essas descrições são reutilizadas com o vínculo original. O texto inglês de requisitos provém da fonte conferida.

O conjunto possui 291 entradas de seleção: 263 identidades originais, 13 variantes explícitas e 15 resistências do DMG necessárias para completar Energy Defense. Os três pais de variantes não são selecionáveis; restam 288 opções concretas. Os 15 suplementos não recebem IDs fictícios de banco.

## Fontes

| Livro | Registros do catálogo | Páginas visuais relevantes |
|---|---:|---|
| DnD 3.5e - Magic Item Compendium (Premium Edition).pdf | 180 | 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 225, 233, 234, 235 |
| DnD 3.5e - Dungeon Master_s Guide (Premium Edition).pdf | 30 | 217, 218, 219, 220, 221, 222, 223, 224, 225, 226 |
| DnD 3.5e - Expanded Psionics Handbook.pdf | 39 | 161, 162, 163, 164, 165, 166, 167 |
| DnD 3.5e - Book of Exalted Deeds.pdf | 13 | 112, 113, 114 |
| DnD 3.5e - Player's Guide to Faerun.pdf | 1 | 120 |

Hashes dos PDFs, páginas impressas/PDF e hashes das imagens por registro constam em `sources.json`, `abilities.json` e `audit.json`. O deslocamento desta edição é +1 página em todos os cinco PDFs; não foi presumido para outras edições.

## Diferenças documentadas

| Campo | Ocorrências |
|---|---:|
| caster_level | 2 |
| source_page | 114 |
| synergy | 17 |
| creation_feat_links | 43 |

Essas contagens são ocorrências de campo, não quantidades de aprimoramentos distintos. Muitas páginas do MIC estavam uma página adiante. As correções da camada Forja preservam o registro e URL existentes; a manutenção do catálogo fica documentada em `audit.json`.

## Decisões de regras

- MIC p. 225: o custo da sinergia soma o custo do pré-requisito; os efeitos substituem os anteriores. A propriedade continua qualificando para a cadeia de sinergias. Não aplicar a variante opcional do MIC retroativamente às versões de rajada do DMG.
- As versões homônimas MIC/XPH/BoED permanecem separadas, com exclusão de combinações duplicadas. Preço e efeito podem diferir substancialmente.
- O nível de conjurador nominal não é automaticamente requisito de fabricação. Requisitos explícitos permanecem separados. O XPH p. 161 exige o nível de manifestador para sua criação e é tratado distintamente.
- O preço de Power Resistance varia conforme a resistência escolhida; nenhum valor padrão foi inventado. Energy Surge e Energy Defense também exigem escolha explícita.
- Magebane isenta a adição dessa propriedade do adicional do ferro frio; não isenta todo o item ou outras melhorias.
- O exemplo numérico do MIC p. 225 indica 9.170 po para uma armadura completa +1 com Greater Anchoring. A fórmula da própria página e o custo da armadura completa produzem 10.650 po (1.650 + 9.000). A Forja conserva a fórmula, sem reproduzir esse total inconsistente do exemplo.
- Os vínculos antigos de talentos/magias não formam uma expressão lógica. A fonte distingue alternativas, condições de criação e condições de uso. O texto conferido é a autoridade; não foi fabricada uma regra AND a partir de todas as FKs.

## Cobertura por registro

| ID | Aprimoramento | Fonte/página | Categoria | Preço próprio | Pré-requisito de sinergia | Restrições |
|---|---|---|---|---|---|---|
| 126 | [Anarchic](/items/dungeon-masters-guide-v35--4/anarchic--126/) | Dungeon Master's Guide v.3.5 223 | weapon | +2 equivalente | — | {} |
| 127 | [Axiomatic](/items/dungeon-masters-guide-v35--4/axiomatic--127/) | Dungeon Master's Guide v.3.5 223 | weapon | +2 equivalente | — | {} |
| 134 | [Bane](/items/dungeon-masters-guide-v35--4/bane--134/) | Dungeon Master's Guide v.3.5 224 | weapon | +1 equivalente | — | {} |
| 141 | [Brilliant Energy](/items/dungeon-masters-guide-v35--4/brilliant-energy--141/) | Dungeon Master's Guide v.3.5 224 | weapon | +4 equivalente | — | {"melee_thrown_or_ammunition": true} |
| 142 | [Dancing](/items/dungeon-masters-guide-v35--4/dancing--142/) | Dungeon Master's Guide v.3.5 224 | weapon | +4 equivalente | — | {"melee": true} |
| 143 | [Defending](/items/dungeon-masters-guide-v35--4/defending--143/) | Dungeon Master's Guide v.3.5 224 | weapon | +1 equivalente | — | {"melee": true} |
| 144 | [Disruption](/items/dungeon-masters-guide-v35--4/disruption--144/) | Dungeon Master's Guide v.3.5 224 | weapon | +2 equivalente | — | {"damage_types": ["bludgeoning"], "melee": true} |
| 154 | [Distance](/items/dungeon-masters-guide-v35--4/distance--154/) | Dungeon Master's Guide v.3.5 224 | weapon | +1 equivalente | — | {"ranged": true} |
| 145 | [Flaming](/items/dungeon-masters-guide-v35--4/flaming--145/) | Dungeon Master's Guide v.3.5 224 | weapon | +1 equivalente | — | {} |
| 146 | [Flaming Burst](/items/dungeon-masters-guide-v35--4/flaming-burst--146/) | Dungeon Master's Guide v.3.5 224 | weapon | +2 equivalente | — | {} |
| 147 | [Frost](/items/dungeon-masters-guide-v35--4/frost--147/) | Dungeon Master's Guide v.3.5 224 | weapon | +1 equivalente | — | {} |
| 148 | [Ghost Touch](/items/dungeon-masters-guide-v35--4/ghost-touch--148/) | Dungeon Master's Guide v.3.5 224 | weapon | +1 equivalente | — | {} |
| 149 | [Holy](/items/dungeon-masters-guide-v35--4/holy--149/) | Dungeon Master's Guide v.3.5 225 | weapon | +2 equivalente | — | {} |
| 150 | [Icy Burst](/items/dungeon-masters-guide-v35--4/icy-burst--150/) | Dungeon Master's Guide v.3.5 225 | weapon | +2 equivalente | — | {} |
| 151 | [Keen](/items/dungeon-masters-guide-v35--4/keen--151/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {"damage_types": ["piercing", "slashing"]} |
| 152 | [Ki Focus](/items/dungeon-masters-guide-v35--4/ki-focus--152/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {"melee": true} |
| 153 | [Merciful](/items/dungeon-masters-guide-v35--4/merciful--153/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {} |
| 155 | [Mighty Cleaving](/items/dungeon-masters-guide-v35--4/mighty-cleaving--155/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {"melee": true} |
| 156 | [Returning](/items/dungeon-masters-guide-v35--4/returning--156/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {"thrown_only": true} |
| 157 | [Seeking](/items/dungeon-masters-guide-v35--4/seeking--157/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {"ranged": true} |
| 158 | [Shock](/items/dungeon-masters-guide-v35--4/shock--158/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {} |
| 159 | [Shocking Burst](/items/dungeon-masters-guide-v35--4/shocking-burst--159/) | Dungeon Master's Guide v.3.5 225 | weapon | +2 equivalente | — | {} |
| 160 | [Speed](/items/dungeon-masters-guide-v35--4/speed--160/) | Dungeon Master's Guide v.3.5 225 | weapon | +3 equivalente | — | {} |
| 161 | [Spell Storing](/items/dungeon-masters-guide-v35--4/spell-storing--161/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {"melee": true} |
| 163 | [Throwing](/items/dungeon-masters-guide-v35--4/throwing--163/) | Dungeon Master's Guide v.3.5 226 | weapon | +1 equivalente | — | {"melee": true} |
| 162 | [Thundering](/items/dungeon-masters-guide-v35--4/thundering--162/) | Dungeon Master's Guide v.3.5 225 | weapon | +1 equivalente | — | {} |
| 3 | [Unholy](/items/dungeon-masters-guide-v35--4/unholy--3/) | Dungeon Master's Guide v.3.5 226 | weapon | +2 equivalente | — | {} |
| 164 | [Vicious](/items/dungeon-masters-guide-v35--4/vicious--164/) | Dungeon Master's Guide v.3.5 226 | weapon | +1 equivalente | — | {"melee": true} |
| 60 | [Vorpal](/items/dungeon-masters-guide-v35--4/vorpal--60/) | Dungeon Master's Guide v.3.5 226 | weapon | +5 equivalente | — | {"damage_types": ["slashing"], "melee": true} |
| 165 | [Wounding](/items/dungeon-masters-guide-v35--4/wounding--165/) | Dungeon Master's Guide v.3.5 226 | weapon | +2 equivalente | — | {} |
| 311 | [Spellblade](/items/players-guide-to-faerun--22/spellblade--311/) | Player's Guide to Faerûn 120 | weapon | 6000 po | — | {} |
| 36 | [Angelic](/items/book-of-exalted-deeds--52/angelic--36/) | Book of Exalted Deeds 112 | armor, shield | +2 equivalente | — | {} |
| 42 | [Banishing](/items/book-of-exalted-deeds--52/banishing--42/) | Book of Exalted Deeds 113 | weapon | +3 equivalente | — | {} |
| 43 | [Blessed](/items/book-of-exalted-deeds--52/blessed--43/) | Book of Exalted Deeds 113 | weapon | +1 equivalente | — | {} |
| 37 | [Empyreal](/items/book-of-exalted-deeds--52/empyreal--37/) | Book of Exalted Deeds 112 | armor, shield | +2 equivalente | — | {} |
| 44 | [Enfeebling](/items/book-of-exalted-deeds--52/enfeebling--44/) | Book of Exalted Deeds 113 | weapon | +1 equivalente | — | {} |
| 38 | [Exalted](/items/book-of-exalted-deeds--52/exalted--38/) | Book of Exalted Deeds 112 | armor | +3 equivalente | — | {} |
| 45 | [Heavenly Burst](/items/book-of-exalted-deeds--52/heavenly-burst--45/) | Book of Exalted Deeds 113 | weapon | +2 equivalente | — | {} |
| 46 | [Paralyzing](/items/book-of-exalted-deeds--52/paralyzing--46/) | Book of Exalted Deeds 113 | weapon | +2 equivalente | — | {} |
| 47 | [Righteous](/items/book-of-exalted-deeds--52/righteous--47/) | Book of Exalted Deeds 114 | weapon | +4 equivalente | — | {} |
| 48 | [Roaring](/items/book-of-exalted-deeds--52/roaring--48/) | Book of Exalted Deeds 114 | weapon | +3 equivalente | — | {} |
| 39 | [Sacred](/items/book-of-exalted-deeds--52/sacred--39/) | Book of Exalted Deeds 112 | armor, shield | +2 equivalente | — | {} |
| 40 | [Soulfire](/items/book-of-exalted-deeds--52/soulfire--40/) | Book of Exalted Deeds 112 | armor | +4 equivalente | — | {} |
| 41 | [Twilight](/items/book-of-exalted-deeds--52/twilight--41/) | Book of Exalted Deeds 112 | armor | +1 equivalente | — | {} |
| 323 | [Aporter](/items/expanded-psionics-handbook--65/aporter-2--323/) | Expanded Psionics Handbook 162 | armor, shield | 40320 po | — | {} |
| 324 | [Averter](/items/expanded-psionics-handbook--65/averter-2--324/) | Expanded Psionics Handbook 162 | shield | 12960 po | — | {} |
| 342 | [Bodyfeeder](/items/expanded-psionics-handbook--65/bodyfeeder--342/) | Expanded Psionics Handbook 165 | weapon | +3 equivalente | — | {"melee": true} |
| 343 | [Collision](/items/expanded-psionics-handbook--65/collision--343/) | Expanded Psionics Handbook 165 | weapon | +2 equivalente | — | {} |
| 344 | [Coup de Grace](/items/expanded-psionics-handbook--65/coup-de-grace--344/) | Expanded Psionics Handbook 165 | weapon | +5 equivalente | — | {} |
| 345 | [Dislocator](/items/expanded-psionics-handbook--65/dislocator--345/) | Expanded Psionics Handbook 165 | weapon | +3 equivalente | — | {} |
| 346 | [Dissipater](/items/expanded-psionics-handbook--65/dissipater--346/) | Expanded Psionics Handbook 165 | weapon | +1 equivalente | — | {"melee": true} |
| 325 | [Ectoplasmic](/items/expanded-psionics-handbook--65/ectoplasmic--325/) | Expanded Psionics Handbook 162 | armor | 10800 po | — | {} |
| 326 | [Floating](/items/expanded-psionics-handbook--65/floating--326/) | Expanded Psionics Handbook 162 | armor | 4000 po | — | {} |
| 327 | [Gleaming](/items/expanded-psionics-handbook--65/gleaming--327/) | Expanded Psionics Handbook 162 | armor | +3 equivalente | — | {} |
| 347 | [Great Dislocator](/items/expanded-psionics-handbook--65/great-dislocator--347/) | Expanded Psionics Handbook 165 | weapon | +4 equivalente | — | {} |
| 328 | [Heartening](/items/expanded-psionics-handbook--65/heartening-2--328/) | Expanded Psionics Handbook 162 | shield | 720 po | — | {} |
| 329 | [Landing](/items/expanded-psionics-handbook--65/landing-2--329/) | Expanded Psionics Handbook 162 | armor | 4000 po | — | {} |
| 330 | [Linked](/items/expanded-psionics-handbook--65/linked-2--330/) | Expanded Psionics Handbook 163 | armor, shield | 6000 po | — | {} |
| 348 | [Lucky](/items/expanded-psionics-handbook--65/lucky--348/) | Expanded Psionics Handbook 165 | weapon | +1 equivalente | — | {"melee": true} |
| 331 | [Manifester](/items/expanded-psionics-handbook--65/manifester--331/) | Expanded Psionics Handbook 163 | shield | 10800 po | — | {} |
| 349 | [Manifester (Weapon)](/items/expanded-psionics-handbook--65/manifester-weapon--349/) | Expanded Psionics Handbook 165 | weapon | 16000 po | — | {} |
| 332 | [Mindarmor](/items/expanded-psionics-handbook--65/mindarmor-2--332/) | Expanded Psionics Handbook 163 | armor, shield | 24000 po | — | {} |
| 350 | [Mindcrusher](/items/expanded-psionics-handbook--65/mindcrusher--350/) | Expanded Psionics Handbook 165 | weapon | +2 equivalente | — | {"melee": true} |
| 351 | [Mindfeeder](/items/expanded-psionics-handbook--65/mindfeeder--351/) | Expanded Psionics Handbook 165 | weapon | +3 equivalente | — | {"melee": true} |
| 352 | [Parrying](/items/expanded-psionics-handbook--65/parrying--352/) | Expanded Psionics Handbook 166 | weapon | 8000 po | — | {"melee": true} |
| 333 | [Phasing](/items/expanded-psionics-handbook--65/phasing--333/) | Expanded Psionics Handbook 163 | armor | 65520 po | — | {} |
| 334 | [Power Resistance](/items/expanded-psionics-handbook--65/power-resistance--334/) | Expanded Psionics Handbook 163 | armor, shield | Escolher variante | — | {} |
| 353 | [Power Storing](/items/expanded-psionics-handbook--65/power-storing--353/) | Expanded Psionics Handbook 166 | weapon | +1 equivalente | — | {"melee": true} |
| 354 | [Psibane](/items/expanded-psionics-handbook--65/psibane--354/) | Expanded Psionics Handbook 166 | weapon | +2 equivalente | — | {} |
| 355 | [Psychic](/items/expanded-psionics-handbook--65/psychic--355/) | Expanded Psionics Handbook 166 | weapon | 35000 po | — | {"melee": true} |
| 356 | [Psychokinetic](/items/expanded-psionics-handbook--65/psychokinetic--356/) | Expanded Psionics Handbook 166 | weapon | +1 equivalente | — | {} |
| 357 | [Psychokinetic Burst](/items/expanded-psionics-handbook--65/psychokinetic-burst--357/) | Expanded Psionics Handbook 166 | weapon | +2 equivalente | — | {} |
| 335 | [Quickness](/items/expanded-psionics-handbook--65/quickness-2--335/) | Expanded Psionics Handbook 163 | armor | +1 equivalente | — | {} |
| 336 | [Radiant](/items/expanded-psionics-handbook--65/radiant-2--336/) | Expanded Psionics Handbook 163 | armor | +4 equivalente | — | {} |
| 337 | [Ranged](/items/expanded-psionics-handbook--65/ranged-2--337/) | Expanded Psionics Handbook 163 | shield | +1 equivalente | — | {"excludes_tower_shield": true} |
| 338 | [Seeing](/items/expanded-psionics-handbook--65/seeing--338/) | Expanded Psionics Handbook 163 | armor | 6000 po | — | {} |
| 358 | [Soulbreaker](/items/expanded-psionics-handbook--65/soulbreaker--358/) | Expanded Psionics Handbook 166 | weapon | +3 equivalente | — | {"melee": true} |
| 359 | [Sundering](/items/expanded-psionics-handbook--65/sundering--359/) | Expanded Psionics Handbook 166 | weapon | +1 equivalente | — | {"melee": true} |
| 360 | [Suppression](/items/expanded-psionics-handbook--65/suppression--360/) | Expanded Psionics Handbook 167 | weapon | +2 equivalente | — | {} |
| 361 | [Teleporting](/items/expanded-psionics-handbook--65/teleporting--361/) | Expanded Psionics Handbook 167 | weapon | +1 equivalente | — | {"ranged": true, "thrown_only": true} |
| 339 | [Time Buttress](/items/expanded-psionics-handbook--65/time-buttress-2--339/) | Expanded Psionics Handbook 163 | shield | +5 equivalente | — | {} |
| 340 | [Vanishing](/items/expanded-psionics-handbook--65/vanishing-2--340/) | Expanded Psionics Handbook 163 | armor, shield | +3 equivalente | — | {} |
| 341 | [Wall](/items/expanded-psionics-handbook--65/wall--341/) | Expanded Psionics Handbook 163 | shield | 20160 po | — | {} |
| 579 | [Acidic Burst](/items/magic-item-compendium--73/acidic-burst--579/) | Magic Item Compendium 28 | weapon | +1 equivalente | 600 | {} |
| 6 | [Agility](/items/magic-item-compendium--73/agility--6/) | Magic Item Compendium 6 | armor | 500 po | — | {} |
| 7 | [Agility, Greater](/items/magic-item-compendium--73/agility-greater--7/) | Magic Item Compendium 6 | armor | 8000 po | 8 | {} |
| 8 | [Agility, Improved](/items/magic-item-compendium--73/agility-improved--8/) | Magic Item Compendium 6 | armor | 4000 po | 6 | {} |
| 9 | [Anchoring](/items/magic-item-compendium--73/anchoring--9/) | Magic Item Compendium 6 | armor, shield | +1 equivalente | — | {} |
| 10 | [Anchoring, Greater](/items/magic-item-compendium--73/anchoring-greater--10/) | Magic Item Compendium 6 | armor, shield | +1 equivalente | 9 | {} |
| 11 | [Aporter](/items/magic-item-compendium--73/aporter--11/) | Magic Item Compendium 6 | armor, shield | 20000 po | — | {} |
| 580 | [Aquan](/items/magic-item-compendium--73/aquan--580/) | Magic Item Compendium 28 | weapon | +2 equivalente | — | {} |
| 581 | [Aquatic](/items/magic-item-compendium--73/aquatic--581/) | Magic Item Compendium 28 | weapon | 2000 po | — | {} |
| 582 | [Arcane Might](/items/magic-item-compendium--73/arcane-might--582/) | Magic Item Compendium 28 | weapon | +1 equivalente | — | {"weapon_families": ["bow"]} |
| 583 | [Auran](/items/magic-item-compendium--73/auran--583/) | Magic Item Compendium 28 | weapon | +2 equivalente | — | {} |
| 12 | [Averter](/items/magic-item-compendium--73/averter--12/) | Magic Item Compendium 7 | shield | 13000 po | — | {} |
| 13 | [Axeblock](/items/magic-item-compendium--73/axeblock--13/) | Magic Item Compendium 7 | armor, shield | +2 equivalente | — | {} |
| 14 | [Balance](/items/magic-item-compendium--73/balance--14/) | Magic Item Compendium 7 | armor | 3750 po | — | {} |
| 16 | [Balance, Greater](/items/magic-item-compendium--73/balance-greater--16/) | Magic Item Compendium 7 | armor | 18750 po | 15 | {} |
| 15 | [Balance, Improved](/items/magic-item-compendium--73/balance-improved--15/) | Magic Item Compendium 7 | armor | 11250 po | 14 | {} |
| 17 | [Bane Blind](/items/magic-item-compendium--73/bane-blind--17/) | Magic Item Compendium 7 | armor | 15000 po | — | {} |
| 584 | [Banishing](/items/magic-item-compendium--73/banishing-2--584/) | Magic Item Compendium 28 | weapon | +2 equivalente | — | {} |
| 18 | [Beastskin](/items/magic-item-compendium--73/beastskin--18/) | Magic Item Compendium 7 | armor | +2 equivalente | — | {} |
| 585 | [Berserker](/items/magic-item-compendium--73/berserker--585/) | Magic Item Compendium 29 | weapon | +1 equivalente | — | {"handedness": ["two_handed"], "melee": true} |
| 586 | [Binding](/items/magic-item-compendium--73/binding--586/) | Magic Item Compendium 29 | weapon | +1 equivalente | — | {} |
| 587 | [Blessed](/items/magic-item-compendium--73/blessed-2--587/) | Magic Item Compendium 29 | weapon | +1 equivalente | — | {} |
| 588 | [Blindsighted](/items/magic-item-compendium--73/blindsighted--588/) | Magic Item Compendium 29 | weapon | +2 equivalente | — | {} |
| 19 | [Blinking](/items/magic-item-compendium--73/blinking--19/) | Magic Item Compendium 9 | armor | 15000 po | — | {} |
| 589 | [Bloodfeeding](/items/magic-item-compendium--73/bloodfeeding--589/) | Magic Item Compendium 29 | weapon | +1 equivalente | — | {"melee": true} |
| 590 | [Bloodstone](/items/magic-item-compendium--73/bloodstone--590/) | Magic Item Compendium 29 | weapon | +1 equivalente | — | {"melee": true} |
| 20 | [Blueshine](/items/magic-item-compendium--73/blueshine--20/) | Magic Item Compendium 9 | armor | 1500 po | — | {"requires_metal": true} |
| 21 | [Blurring](/items/magic-item-compendium--73/blurring--21/) | Magic Item Compendium 9 | armor | +1 equivalente | — | {} |
| 22 | [Blurring, Greater](/items/magic-item-compendium--73/blurring-greater--22/) | Magic Item Compendium 9 | armor | +2 equivalente | 21 | {} |
| 591 | [Blurstrike](/items/magic-item-compendium--73/blurstrike--591/) | Magic Item Compendium 29 | weapon | +2 equivalente | — | {"melee": true} |
| 592 | [Bodyfeeder](/items/magic-item-compendium--73/bodyfeeder-2--592/) | Magic Item Compendium 30 | weapon | +3 equivalente | — | {} |
| 593 | [Brash](/items/magic-item-compendium--73/brash--593/) | Magic Item Compendium 30 | weapon | +1 equivalente | — | {"melee": true} |
| 594 | [Brutal Surge](/items/magic-item-compendium--73/brutal-surge--594/) | Magic Item Compendium 30 | weapon | +1 equivalente | — | {"melee": true} |
| 23 | [Buoyant](/items/magic-item-compendium--73/buoyant--23/) | Magic Item Compendium 9 | armor | 4000 po | — | {} |
| 24 | [Called](/items/magic-item-compendium--73/called--24/) | Magic Item Compendium 9 | armor, shield | 2000 po | — | {} |
| 595 | [Changeling](/items/magic-item-compendium--73/changeling--595/) | Magic Item Compendium 31 | weapon | 2000 po | — | {"weapon_families": ["spear", "shortspear", "longspear"]} |
| 596 | [Chargebreaker](/items/magic-item-compendium--73/chargebreaker--596/) | Magic Item Compendium 31 | weapon | +1 equivalente | — | {"melee": true} |
| 597 | [Charging](/items/magic-item-compendium--73/charging--597/) | Magic Item Compendium 31 | weapon | +1 equivalente | — | {"melee": true} |
| 598 | [Collision](/items/magic-item-compendium--73/collision-2--598/) | Magic Item Compendium 31 | weapon | +2 equivalente | — | {} |
| 25 | [Commander](/items/magic-item-compendium--73/commander--25/) | Magic Item Compendium 9 | armor, shield | 2000 po | — | {} |
| 599 | [Consumptive](/items/magic-item-compendium--73/consumptive--599/) | Magic Item Compendium 31 | weapon | +2 equivalente | — | {} |
| 600 | [Corrosive](/items/magic-item-compendium--73/corrosive--600/) | Magic Item Compendium 31 | weapon | +1 equivalente | — | {} |
| 601 | [Cursespewing](/items/magic-item-compendium--73/cursespewing--601/) | Magic Item Compendium 31 | weapon | +3 equivalente | — | {} |
| 26 | [Daylight](/items/magic-item-compendium--73/daylight--26/) | Magic Item Compendium 9 | armor, shield | 3000 po | — | {} |
| 602 | [Deadly Precision](/items/magic-item-compendium--73/deadly-precision--602/) | Magic Item Compendium 32 | weapon | +1 equivalente | — | {} |
| 27 | [Death Ward](/items/magic-item-compendium--73/death-ward--27/) | Magic Item Compendium 10 | armor, shield | +1 equivalente | — | {} |
| 28 | [Deepdweller](/items/magic-item-compendium--73/deepdweller--28/) | Magic Item Compendium 10 | armor | 12000 po | — | {} |
| 603 | [Defensive Surge](/items/magic-item-compendium--73/defensive-surge--603/) | Magic Item Compendium 32 | weapon | +1 equivalente | — | {"melee": true} |
| 604 | [Desiccating](/items/magic-item-compendium--73/desiccating--604/) | Magic Item Compendium 32 | weapon | +1 equivalente | — | {} |
| 605 | [Desiccating Burst](/items/magic-item-compendium--73/desiccating-burst--605/) | Magic Item Compendium 32 | weapon | +1 equivalente | 604 | {} |
| 606 | [Disarming](/items/magic-item-compendium--73/disarming--606/) | Magic Item Compendium 32 | weapon | +2 equivalente | — | {} |
| 607 | [Dislocator](/items/magic-item-compendium--73/dislocator-2--607/) | Magic Item Compendium 32 | weapon | +1 equivalente | — | {} |
| 608 | [Dislocator, Great](/items/magic-item-compendium--73/dislocator-great--608/) | Magic Item Compendium 33 | weapon | +1 equivalente | 607 | {} |
| 609 | [Dispelling](/items/magic-item-compendium--73/dispelling--609/) | Magic Item Compendium 33 | weapon | +1 equivalente | — | {} |
| 610 | [Dispelling, Greater](/items/magic-item-compendium--73/dispelling-greater--610/) | Magic Item Compendium 33 | weapon | +1 equivalente | 609 | {} |
| 29 | [Displacement](/items/magic-item-compendium--73/displacement--29/) | Magic Item Compendium 10 | armor | +1 equivalente | — | {} |
| 611 | [Divine Wrath](/items/magic-item-compendium--73/divine-wrath--611/) | Magic Item Compendium 33 | weapon | +1 equivalente | — | {} |
| 612 | [Domineering](/items/magic-item-compendium--73/domineering--612/) | Magic Item Compendium 33 | weapon | +2 equivalente | — | {} |
| 613 | [Doom Burst](/items/magic-item-compendium--73/doom-burst--613/) | Magic Item Compendium 33 | weapon | +2 equivalente | — | {} |
| 30 | [Dragondodger](/items/magic-item-compendium--73/dragondodger--30/) | Magic Item Compendium 10 | armor | +1 equivalente | — | {"armor_weights": ["light"]} |
| 614 | [Dragondoom](/items/magic-item-compendium--73/dragondoom--614/) | Magic Item Compendium 33 | weapon | +1 equivalente | — | {"melee": true} |
| 615 | [Dragonhunter](/items/magic-item-compendium--73/dragonhunter--615/) | Magic Item Compendium 33 | weapon | +1 equivalente | — | {"projectile_only": true} |
| 299 | [Eager](/items/magic-item-compendium--73/eager--299/) | Magic Item Compendium 34 | weapon | +1 equivalente | — | {"melee": true} |
| 31 | [Easy Travel](/items/magic-item-compendium--73/easy-travel--31/) | Magic Item Compendium 10 | armor | 1500 po | — | {} |
| 32 | [Ectoplasmic Feedback](/items/magic-item-compendium--73/ectoplasmic-feedback--32/) | Magic Item Compendium 10 | armor | +1 equivalente | — | {} |
| 54 | [Ectoplasmic Wall](/items/magic-item-compendium--73/ectoplasmic-wall--54/) | Magic Item Compendium 11 | shield | +2 equivalente | — | {} |
| 616 | [Energy Aura](/items/magic-item-compendium--73/energy-aura--616/) | Magic Item Compendium 34 | weapon | +2 equivalente | — | {} |
| 55 | [Energy Defense](/items/magic-item-compendium--73/energy-defense--55/) | Magic Item Compendium 11 | armor, shield | Escolher variante | — | {} |
| 56 | [Energy Immunity](/items/magic-item-compendium--73/energy-immunity--56/) | Magic Item Compendium 11 | armor, shield | +2 equivalente | — | {} |
| 617 | [Energy Surge](/items/magic-item-compendium--73/energy-surge--617/) | Magic Item Compendium 34 | weapon | Escolher variante | 600, 145, 147, 158 | {"melee": true} |
| 618 | [Enervating](/items/magic-item-compendium--73/enervating--618/) | Magic Item Compendium 34 | weapon | +2 equivalente | — | {} |
| 619 | [Ethereal Reaver](/items/magic-item-compendium--73/ethereal-reaver-2--619/) | Magic Item Compendium 34 | weapon | +3 equivalente | — | {"melee": true} |
| 620 | [Everbright](/items/magic-item-compendium--73/everbright--620/) | Magic Item Compendium 34 | weapon | 2000 po | — | {} |
| 57 | [Fearsome](/items/magic-item-compendium--73/fearsome--57/) | Magic Item Compendium 11 | armor, shield | 15000 po | — | {} |
| 621 | [Fiercebane](/items/magic-item-compendium--73/fiercebane--621/) | Magic Item Compendium 35 | weapon | +1 equivalente | 134 | {} |
| 622 | [Fleshgrinding](/items/magic-item-compendium--73/fleshgrinding--622/) | Magic Item Compendium 35 | weapon | +2 equivalente | — | {"damage_types": ["piercing", "slashing"], "melee": true} |
| 623 | [Force](/items/magic-item-compendium--73/force--623/) | Magic Item Compendium 35 | weapon | +2 equivalente | — | {"projectile_only": true} |
| 58 | [Freedom](/items/magic-item-compendium--73/freedom--58/) | Magic Item Compendium 11 | armor | +5 equivalente | — | {} |
| 624 | [Ghost Strike](/items/magic-item-compendium--73/ghost-strike--624/) | Magic Item Compendium 35 | weapon | +1 equivalente | 148 | {"melee": true} |
| 59 | [Ghost Ward](/items/magic-item-compendium--73/ghost-ward--59/) | Magic Item Compendium 11 | armor, shield | +1 equivalente | — | {} |
| 246 | [Gilled](/items/magic-item-compendium--73/gilled--246/) | Magic Item Compendium 11 | armor | 6000 po | — | {} |
| 247 | [Hammerblock](/items/magic-item-compendium--73/hammerblock--247/) | Magic Item Compendium 12 | armor, shield | +2 equivalente | — | {} |
| 625 | [Harmonizing](/items/magic-item-compendium--73/harmonizing--625/) | Magic Item Compendium 35 | weapon | +1 equivalente | — | {"melee": true} |
| 248 | [Healing](/items/magic-item-compendium--73/healing--248/) | Magic Item Compendium 12 | armor | 8000 po | — | {} |
| 272 | [Healing, Greater [Synergy]](/items/magic-item-compendium--73/healing-greater-synergy--272/) | Magic Item Compendium 12 | armor | 24000 po | 248 | {} |
| 249 | [Heartening](/items/magic-item-compendium--73/heartening--249/) | Magic Item Compendium 12 | shield | 2000 po | — | {} |
| 626 | [Heavenly Burst](/items/magic-item-compendium--73/heavenly-burst-2--626/) | Magic Item Compendium 36 | weapon | +1 equivalente | — | {} |
| 627 | [Hideaway](/items/magic-item-compendium--73/hideaway--627/) | Magic Item Compendium 36 | weapon | 2000 po | — | {} |
| 628 | [Holy Surge](/items/magic-item-compendium--73/holy-surge--628/) | Magic Item Compendium 36 | weapon | +1 equivalente | 149 | {"melee": true} |
| 629 | [Hunting](/items/magic-item-compendium--73/hunting--629/) | Magic Item Compendium 36 | weapon | +1 equivalente | — | {} |
| 630 | [Ignan](/items/magic-item-compendium--73/ignan--630/) | Magic Item Compendium 36 | weapon | +2 equivalente | — | {} |
| 631 | [Illuminating](/items/magic-item-compendium--73/illuminating--631/) | Magic Item Compendium 36 | weapon | 500 po | — | {} |
| 632 | [Illusion Bane](/items/magic-item-compendium--73/illusion-bane--632/) | Magic Item Compendium 36 | weapon | +1 equivalente | — | {} |
| 633 | [Illusion Theft](/items/magic-item-compendium--73/illusion-theft--633/) | Magic Item Compendium 37 | weapon | +2 equivalente | 632 | {} |
| 634 | [Impact](/items/magic-item-compendium--73/impact--634/) | Magic Item Compendium 37 | weapon | +1 equivalente | — | {"damage_types": ["bludgeoning"]} |
| 635 | [Impaling](/items/magic-item-compendium--73/impaling--635/) | Magic Item Compendium 37 | weapon | +1 equivalente | — | {"damage_types": ["piercing"], "melee": true} |
| 636 | [Impedance](/items/magic-item-compendium--73/impedance--636/) | Magic Item Compendium 37 | weapon | +2 equivalente | — | {} |
| 637 | [Implacable](/items/magic-item-compendium--73/implacable--637/) | Magic Item Compendium 37 | weapon | +3 equivalente | — | {} |
| 638 | [Incorporeal Binding](/items/magic-item-compendium--73/incorporeal-binding--638/) | Magic Item Compendium 38 | weapon | +1 equivalente | 148 | {"melee": true} |
| 639 | [Knockback](/items/magic-item-compendium--73/knockback--639/) | Magic Item Compendium 38 | weapon | +1 equivalente | — | {} |
| 250 | [Landing](/items/magic-item-compendium--73/landing--250/) | Magic Item Compendium 12 | armor | 4000 po | — | {} |
| 251 | [Linked](/items/magic-item-compendium--73/linked--251/) | Magic Item Compendium 12 | armor, shield | 6000 po | — | {} |
| 640 | [Lucky](/items/magic-item-compendium--73/lucky-2--640/) | Magic Item Compendium 38 | weapon | +1 equivalente | — | {} |
| 641 | [Magebane](/items/magic-item-compendium--73/magebane--641/) | Magic Item Compendium 38 | weapon | +1 equivalente | — | {} |
| 252 | [Magic-Eating](/items/magic-item-compendium--73/magic-eating--252/) | Magic Item Compendium 12 | armor | 10000 po | — | {} |
| 642 | [Maiming](/items/magic-item-compendium--73/maiming--642/) | Magic Item Compendium 38 | weapon | +1 equivalente | — | {} |
| 564 | [Manifester](/items/magic-item-compendium--73/manifester-2--564/) | Magic Item Compendium 12 | shield | 6000 po | — | {} |
| 643 | [Manifester (Weapon)](/items/magic-item-compendium--73/manifester-weapon-2--643/) | Magic Item Compendium 38 | weapon | 12000 po | — | {} |
| 253 | [Masking](/items/magic-item-compendium--73/masking--253/) | Magic Item Compendium 12 | armor | 40000 po | — | {} |
| 254 | [Menacing](/items/magic-item-compendium--73/menacing--254/) | Magic Item Compendium 13 | armor | 30000 po | — | {} |
| 644 | [Metalline](/items/magic-item-compendium--73/metalline--644/) | Magic Item Compendium 38 | weapon | +2 equivalente | — | {} |
| 645 | [Mighty Smiting](/items/magic-item-compendium--73/mighty-smiting--645/) | Magic Item Compendium 39 | weapon | +1 equivalente | — | {"melee": true} |
| 255 | [Mindarmor](/items/magic-item-compendium--73/mindarmor--255/) | Magic Item Compendium 13 | armor, shield | 3000 po | — | {} |
| 646 | [Mindcrusher](/items/magic-item-compendium--73/mindcrusher-2--646/) | Magic Item Compendium 39 | weapon | +2 equivalente | — | {} |
| 647 | [Mindfeeder](/items/magic-item-compendium--73/mindfeeder-2--647/) | Magic Item Compendium 39 | weapon | +1 equivalente | — | {} |
| 256 | [Mobility](/items/magic-item-compendium--73/mobility--256/) | Magic Item Compendium 13 | armor | +1 equivalente | — | {"armor_weights": ["light"]} |
| 648 | [Morphing](/items/magic-item-compendium--73/morphing--648/) | Magic Item Compendium 39 | weapon | +1 equivalente | — | {"melee_or_thrown": true} |
| 649 | [Necrotic Focus](/items/magic-item-compendium--73/necrotic-focus--649/) | Magic Item Compendium 39 | weapon | +3 equivalente | — | {"melee": true} |
| 257 | [Nimbleness](/items/magic-item-compendium--73/nimbleness--257/) | Magic Item Compendium 13 | armor | +1 equivalente | — | {} |
| 650 | [Paralytic Burst](/items/magic-item-compendium--73/paralytic-burst--650/) | Magic Item Compendium 39 | weapon | +2 equivalente | — | {} |
| 651 | [Paralyzing](/items/magic-item-compendium--73/paralyzing-2--651/) | Magic Item Compendium 39 | weapon | +1 equivalente | — | {"melee": true} |
| 652 | [Parrying](/items/magic-item-compendium--73/parrying-2--652/) | Magic Item Compendium 40 | weapon | +2 equivalente | — | {} |
| 653 | [Power Storing](/items/magic-item-compendium--73/power-storing-2--653/) | Magic Item Compendium 40 | weapon | +1 equivalente | — | {} |
| 654 | [Precise](/items/magic-item-compendium--73/precise--654/) | Magic Item Compendium 40 | weapon | +1 equivalente | — | {"ranged": true} |
| 655 | [Prismatic Burst](/items/magic-item-compendium--73/prismatic-burst--655/) | Magic Item Compendium 40 | weapon | 30000 po | — | {} |
| 656 | [Profane](/items/magic-item-compendium--73/profane--656/) | Magic Item Compendium 40 | weapon | +1 equivalente | — | {} |
| 657 | [Profane Burst](/items/magic-item-compendium--73/profane-burst--657/) | Magic Item Compendium 40 | weapon | +1 equivalente | 656 | {} |
| 658 | [Psibane](/items/magic-item-compendium--73/psibane-2--658/) | Magic Item Compendium 41 | weapon | +2 equivalente | — | {} |
| 659 | [Psychic](/items/magic-item-compendium--73/psychic-2--659/) | Magic Item Compendium 41 | weapon | +2 equivalente | — | {} |
| 660 | [Psychokinetic](/items/magic-item-compendium--73/psychokinetic-2--660/) | Magic Item Compendium 41 | weapon | +1 equivalente | — | {} |
| 661 | [Psychokinetic Burst](/items/magic-item-compendium--73/psychokinetic-burst-2--661/) | Magic Item Compendium 41 | weapon | +1 equivalente | 660 | {} |
| 662 | [Quick Loading](/items/magic-item-compendium--73/quick-loading--662/) | Magic Item Compendium 41 | weapon | +1 equivalente | — | {"weapon_families": ["crossbow"]} |
| 258 | [Quickness](/items/magic-item-compendium--73/quickness--258/) | Magic Item Compendium 13 | armor | 5000 po | — | {} |
| 259 | [Radiant](/items/magic-item-compendium--73/radiant--259/) | Magic Item Compendium 13 | armor | +4 equivalente | — | {} |
| 260 | [Ranged](/items/magic-item-compendium--73/ranged--260/) | Magic Item Compendium 13 | shield | +1 equivalente | — | {"excludes_tower_shield": true} |
| 663 | [Resounding](/items/magic-item-compendium--73/resounding--663/) | Magic Item Compendium 42 | weapon | +1 equivalente | — | {"melee": true} |
| 261 | [Retaliation](/items/magic-item-compendium--73/retaliation--261/) | Magic Item Compendium 14 | armor | +2 equivalente | — | {} |
| 664 | [Revealing](/items/magic-item-compendium--73/revealing--664/) | Magic Item Compendium 42 | weapon | +1 equivalente | — | {} |
| 262 | [Roaring](/items/magic-item-compendium--73/roaring-2--262/) | Magic Item Compendium 14 | armor | +3 equivalente | — | {} |
| 665 | [Sacred](/items/magic-item-compendium--73/sacred-2--665/) | Magic Item Compendium 42 | weapon | +1 equivalente | — | {} |
| 666 | [Sacred Burst](/items/magic-item-compendium--73/sacred-burst--666/) | Magic Item Compendium 42 | weapon | +1 equivalente | 665 | {} |
| 667 | [Screaming](/items/magic-item-compendium--73/screaming--667/) | Magic Item Compendium 42 | weapon | +1 equivalente | — | {} |
| 668 | [Screaming Burst](/items/magic-item-compendium--73/screaming-burst--668/) | Magic Item Compendium 42 | weapon | +1 equivalente | 667 | {} |
| 669 | [Shadowstrike](/items/magic-item-compendium--73/shadowstrike--669/) | Magic Item Compendium 43 | weapon | 5000 po | — | {} |
| 670 | [Shattermantle](/items/magic-item-compendium--73/shattermantle--670/) | Magic Item Compendium 43 | weapon | +1 equivalente | — | {} |
| 671 | [Shielding](/items/magic-item-compendium--73/shielding--671/) | Magic Item Compendium 43 | weapon | +1 equivalente | — | {"handedness": ["light"], "melee": true} |
| 672 | [Sizing](/items/magic-item-compendium--73/sizing--672/) | Magic Item Compendium 43 | weapon | 5000 po | — | {} |
| 673 | [Slow Burst](/items/magic-item-compendium--73/slow-burst--673/) | Magic Item Compendium 43 | weapon | 5000 po | — | {} |
| 263 | [Soulbound](/items/magic-item-compendium--73/soulbound--263/) | Magic Item Compendium 14 | armor, shield | +1 equivalente | — | {} |
| 674 | [Soulbound (Weapon)](/items/magic-item-compendium--73/soulbound-weapon--674/) | Magic Item Compendium 43 | weapon | +1 equivalente | — | {} |
| 675 | [Soulbound, Greater](/items/magic-item-compendium--73/soulbound-greater--675/) | Magic Item Compendium 43 | weapon | +2 equivalente | 674 | {} |
| 273 | [Soulbound, Greater [Synergy]](/items/magic-item-compendium--73/soulbound-greater-synergy--273/) | Magic Item Compendium 14 | armor, shield | +2 equivalente | 263 | {} |
| 676 | [Soulbreaker](/items/magic-item-compendium--73/soulbreaker-2--676/) | Magic Item Compendium 44 | weapon | +1 equivalente | 618 | {} |
| 677 | [Souldrinking](/items/magic-item-compendium--73/souldrinking--677/) | Magic Item Compendium 44 | weapon | +1 equivalente | 618 | {"melee": true} |
| 264 | [Spearblock](/items/magic-item-compendium--73/spearblock--264/) | Magic Item Compendium 14 | armor, shield | +2 equivalente | — | {} |
| 265 | [Speed](/items/magic-item-compendium--73/speed-2--265/) | Magic Item Compendium 14 | armor, shield | 6000 po | — | {} |
| 678 | [Spellstrike](/items/magic-item-compendium--73/spellstrike--678/) | Magic Item Compendium 44 | weapon | +1 equivalente | — | {} |
| 166 | [Stamina](/items/magic-item-compendium--73/stamina--166/) | Magic Item Compendium 15 | armor | 500 po | — | {} |
| 275 | [Stamina, Greater [Synergy]](/items/magic-item-compendium--73/stamina-greater-synergy--275/) | Magic Item Compendium 15 | armor | 8000 po | 274 | {} |
| 274 | [Stamina, Improved [Synergy]](/items/magic-item-compendium--73/stamina-improved-synergy--274/) | Magic Item Compendium 15 | armor | 4000 po | 166 | {} |
| 679 | [Stunning](/items/magic-item-compendium--73/stunning--679/) | Magic Item Compendium 44 | weapon | +1 equivalente | 667 | {} |
| 680 | [Stunning Surge](/items/magic-item-compendium--73/stunning-surge--680/) | Magic Item Compendium 44 | weapon | +1 equivalente | — | {} |
| 681 | [Stygian](/items/magic-item-compendium--73/stygian--681/) | Magic Item Compendium 44 | weapon | +1 equivalente | — | {} |
| 266 | [Styptic](/items/magic-item-compendium--73/styptic--266/) | Magic Item Compendium 15 | armor | +1 equivalente | — | {} |
| 682 | [Sundering](/items/magic-item-compendium--73/sundering-2--682/) | Magic Item Compendium 44 | weapon | +1 equivalente | — | {"melee": true} |
| 683 | [Sweeping](/items/magic-item-compendium--73/sweeping--683/) | Magic Item Compendium 44 | weapon | +1 equivalente | — | {"melee": true} |
| 684 | [Terran](/items/magic-item-compendium--73/terran--684/) | Magic Item Compendium 45 | weapon | +2 equivalente | — | {} |
| 267 | [Time Buttress](/items/magic-item-compendium--73/time-buttress--267/) | Magic Item Compendium 15 | shield | +5 equivalente | — | {} |
| 685 | [Transmuting](/items/magic-item-compendium--73/transmuting--685/) | Magic Item Compendium 45 | weapon | +2 equivalente | — | {} |
| 268 | [Twilight](/items/magic-item-compendium--73/twilight-2--268/) | Magic Item Compendium 15 | armor | +1 equivalente | — | {} |
| 4 | [Unholy surge](/items/magic-item-compendium--73/unholy-surge--4/) | Magic Item Compendium 45 | weapon | +1 equivalente | 3 | {"melee": true} |
| 686 | [Vampiric](/items/magic-item-compendium--73/vampiric--686/) | Magic Item Compendium 45 | weapon | +2 equivalente | — | {"melee": true} |
| 269 | [Vanishing](/items/magic-item-compendium--73/vanishing--269/) | Magic Item Compendium 15 | armor, shield | +3 equivalente | — | {} |
| 687 | [Vanishing (Weapon)](/items/magic-item-compendium--73/vanishing-weapon--687/) | Magic Item Compendium 45 | weapon | 8000 po | — | {"melee": true} |
| 270 | [Variable](/items/magic-item-compendium--73/variable--270/) | Magic Item Compendium 15 | shield | +1 equivalente | — | {} |
| 688 | [Venomous](/items/magic-item-compendium--73/venomous--688/) | Magic Item Compendium 45 | weapon | +1 equivalente | — | {} |
| 300 | [Warning](/items/magic-item-compendium--73/warning--300/) | Magic Item Compendium 46 | weapon | +1 equivalente | — | {} |
| 689 | [Weakening](/items/magic-item-compendium--73/weakening--689/) | Magic Item Compendium 46 | weapon | +1 equivalente | — | {} |
| 690 | [Whirling](/items/magic-item-compendium--73/whirling--690/) | Magic Item Compendium 46 | weapon | +1 equivalente | — | {"damage_types": ["slashing"], "melee": true} |
| 271 | [Woodwalk](/items/magic-item-compendium--73/woodwalk--271/) | Magic Item Compendium 15 | armor | 9000 po | — | {} |

## Limites e próxima ação

A validação automática comprova integridade, cobertura e casos mecânicos testados; ela não substitui a conferência visual nem a revisão independente. O cálculo e a interface são de frentes separadas e precisam passar seus testes integrados antes do deploy. A aprovação independente final dos dados e a implantação são conduzidas pela raiz.

As propriedades mágicas não são um simulador integral de combate. Efeitos condicionais continuam descritos e vinculados à fonte; apenas efeitos estatísticos explicitamente estruturados são aplicados pelo motor. A Forja não transforma nível nominal em requisito nem confirma automaticamente que um personagem conhece todas as magias de fabricação.

Créditos: regras e livros de Wizards of the Coast; suplemento de referência pública consultado: [SRD 3.5 — Magic Armor](https://www.d20srd.org/srd/magicItems/magicArmor.htm). Estruturação, comparação e rastreabilidade editorial: Codex, frente de dados da Forja.
