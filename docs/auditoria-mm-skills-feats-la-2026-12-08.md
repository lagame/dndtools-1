# Auditoria MM v.3.5 — Skills, Feats, Level Adjustment e Página

**Data:** 2026-12-08 (atualizado: follow-up fill-gaps + deploy pipeline 1600)  
**Escopo:** auditoria inicial + correções em prod (M2M/Textile/links/digests) + deploy do pipeline de imagem  
**Lote:** Monster Manual v.3.5 na Quest — 265 fichas (9 históricas + 256 da expansão/import em massa: 234 + 22 skip)  
**Base de comparação:** [dndtools.one Ethereal Filcher](https://dndtools.one/monsters-npcs/ethereal-filcher-253) · PDF Premium EN no Desktop · rodapé impresso do livro

---

## 1) Veredito Ethereal Filcher (Ladrão Etéreo)

**Não é ocultação seletiva de PT.** Skills/Feats faltam no EN e no PT da Quest porque **nunca foram importados** no modelo relacional. O Level Adjustment “sumiu” depois do fix de +155 porque o valor no DB ficou `NULL` (correto para “—” da fonte) e o **template esconde a linha inteira** quando LA é `None`.

| Sintoma | Causa provável | EN Quest | PT Quest | one / livro |
|---|---|---|---|---|
| Skills ausentes | Import/parse incompleto (não cria `MonsterHasSkill`) | some | some | one: presentes |
| Feats ausentes | Import/parse incompleto (não cria `MonsterHasFeat`) | some | some | one: presentes |
| LA ausente / estranho | Parse puxou `155` do texto “page 155…”; view `_safe_level_adjustment` e/ou fix outlier → `NULL`; template só renderiza se `!= None` | some (linha oculta) | some (linha oculta) | one: label com — |
| **Página 105 vs 104** | Parse usa **página do arquivo PDF** (`índice_0based + 1`), não o número **impresso no rodapé** | **105 (errado)** | **105 (errado)** | livro/scan: **104**; one (print do usuário): **104** |

**Filcher no DB (prod, leitura 2026-12-08):**

- `pk=334`, slug `ethereal-filcher`, **`page=105` (deveria ser 104)**
- PDF Premium: `page_count=322`; entrada do Filcher no **índice 104** (viewer 1-based = 105); rodapé impresso = **104**
- `level_adjustment=NULL` (já limpo; parse original tinha `155`)
- `skills=[]`, `feats=[]`
- Payload PT (`PublishedTranslation`) **não carrega** skills/feats/LA — só campos de texto traduzíveis (`name`, `armor_class`, `attack`, `description`, `combat`, etc.). Isso é esperado: skills/feats são M2M, não campos do payload PT.

---

## 2) Modelo, view e template (repo)

### Modelo `Monster` (`dndtools/dnd/models.py`)

Campos escalares relevantes: `special_attacks`, `special_qualities`, `environment`, `treasure`, `advancement`, `level_adjustment` (`SmallIntegerField` null), `description`, `combat`.

Relações:

- `MonsterHasSkill` → `monster.skills` (skill + ranks + extra)
- `MonsterHasFeat` → `monster.feats` (feat + extra)
- `MonsterSpeed` → velocidades

### View (`dnd/monsters/views.py`)

```python
monster_skills = monster.skills.select_related('skill').all()
monster_feats = monster.feats.select_related('feat', 'feat__rulebook').all()
level_adjustment = _safe_level_adjustment(monster.level_adjustment)
```

`_safe_level_adjustment`: retorna `None` se `abs(valor) > 20` (esconde page-numbers importados como LA, ex. 155).

### Template (`monster_detail.html`)

- Skills: `{% if monster_skills %}` → **some se queryset vazio**
- Feats: `{% if monster_feats %}` → **some se queryset vazio**
- LA: `{% if level_adjustment != None %}` → **some se NULL / filtrado**
- Special Attacks/Qualities/Environment/Treasure: escondidos só se string vazia; string `"-"` **aparece** (comportamento Quest ≠ one para SA vazio)

Conclusão de renderização: o template **não “capa” PT**. Ele esconde coleções vazias e LA nulo — iguais em EN e PT.

---

## 3) Comparação campo a campo — Filcher

Fontes:

- one: https://dndtools.one/monsters-npcs/ethereal-filcher-253  
- Quest EN: https://dndtools.quest/monsters/monster-manual-v35--5/ethereal-filcher--334/  
- Quest PT: https://dndtools.quest/pt-br/monsters/monster-manual-v35--5/ethereal-filcher--334/

| Campo | one | Quest EN | Quest PT | Nota |
|---|---|---|---|---|
| Nome | Ethereal Filcher | Ethereal Filcher | Ladrão Etéreo | OK |
| Página | 104 (print usuário / livro) | **105** | **105** | Bug off-by-one do parse; livro impresso = **104** |
| Size/Type | Medium Aberration | Medium Aberration | Médio Aberração | OK |
| HD / Init / Speed | 5d8 (22), +8, 40 ft | igual | 22 PV, 12 m | OK |
| AC / touch / flat-footed | 17 / 14 / 13 | igual | toque 14, surpreso 13* | *glossário flat-footed é outro trabalho |
| BAB/Grp / Attack | +3/+3, Bite | igual | traduzido | OK |
| Space/Reach | 5/5 | 5 ft. | 1,5 m | OK |
| Special Attacks | (vazio) | `-` | `-` | parse gravou `"-"` |
| Special Qualities | Darkvision 60-ft (Ex), Detect Magic… | Darkvision 60 ft., detect magic, ethereal jaunt | Visão no escuro 18 m, detect magic… | parcialmente traduzido |
| Saves / Abilities | presentes | presentes | presentes (Von/For/Des…) | OK |
| **Skills** | Listen +9, Sleight of Hand +12, Spot +9 | **ausente** | **ausente** | dado M2M vazio |
| **Feats** | Dodge, Improved Initiative | **ausente** | **ausente** | dado M2M vazio |
| Environment | Undergrounds | Underground | Underground | PT não traduziu string |
| Organization / CR / Treasure / Alignment / Advancement | presentes | presentes | presentes (treasure parcial) | OK |
| **Level Adjustment** | label com —/vazio | **linha ausente** | **linha ausente** | NULL no DB; template oculta |
| Description / Combat | presentes | presentes | PT híbrido/EN residual | payload PT incompleto no prose |
| Skills raciais no combate | texto Skills: +8/+4… | está no bloco Combat | está no Combat | **texto** veio no combat; **linha Skills do bloco** não |

---

## 4) Auditoria em lote — MM v.3.5 (prod)

Totais atuais (query read-only):

| Métrica | Total MM (265) | Históricos (9) | Importados expansão (256) |
|---|---:|---:|---:|
| Sem skills (`MonsterHasSkill` = 0) | **256** | 0 | **256 (100%)** |
| Sem feats (`MonsterHasFeat` = 0) | **256** | 0 | **256 (100%)** |
| Com skills e feats | 9 | 9 | 0 |
| `level_adjustment` NULL | 60 | 2 | 58 |
| `level_adjustment` em faixa ±20 | 205 | 7 | 198 |
| Outliers LA abs>20 **ainda no DB** | **0** | 0 | 0 (já limpos) |
| `special_attacks` vazio ou `-` | 50 | 1 | 49 |
| `special_qualities` vazio ou `-` | 1 | 0 | 1 |
| `treasure` vazio | 47 | 0 | 47 |
| `environment` vazio | 0 | 0 | 0 |
| `description` vazio | 11 | 0 | 11 |
| `combat` vazio | 10 | 0 | 10 |
| PT publicado (`PublishedTranslation`) | 265 | 9 | 256 |

Os 9 com skills/feats são exatamente os pré-existentes listados no import (`EXISTING_NAMES`): Minotaur, Achaierai, Night Hag, Nightmare, Nymph, Chain Devil (Kyton), Imp, Gargoyle, Planetouched - Aasimar.

### Parse original (antes do fix de LA)

De `mm35-en-parsed.json` (241 entradas do primeiro passe):

- **0/241** com chave `skills` / `feats` no payload (parser **não extrai**)
- LA ≤20: 194 · LA abs>20 (suspeitos): **38** · LA None: 9
- Filcher: `level_adjustment: 155` (eco de “page 155 of the Player’s Handbook” no combate)
- Skip22 + import principal = 256 criados sem skills/feats

### Pipeline que confirma a causa

1. `_parse_mm_en.py` — `NEXT_COMMON` inclui `"Skills"`/`"Feats"` só como delimitadores; **nunca** chama `field_after(..., "Skills")` / `"Feats"`.
2. `_import_mm_monsters_en.py` — cria `Monster` + `MonsterSpeed` via editorial; **não** cria `MonsterHasSkill` / `MonsterHasFeat`.
3. PT apply — traduz campos de texto; não preenche M2M.

Bug extra de LA no parse: `field_after("Level Adjustment")` captura o restante do bloco (descrição/combate) quando não há próximo rótulo; `parse_la` faz `re.search(r"([+-]?\d+)", ...)` e engole o primeiro número (ex. page **155**).

---

## 4b) Auditoria de `page` (livro impresso vs Quest)

### Causa no código (`_parse_mm_en.py`)

```python
for i in range(8, min(304, doc.page_count)):
    ...
    page_map.append((len("\n".join(chunks)), i + 1))  # <- usa índice PDF 0-based + 1
```

No PDF Premium EN usado no import (`…Monster Manual I (Premium Edition).pdf`, **322** páginas de arquivo):

| Conceito | Filcher |
|---|---|
| Índice PyMuPDF (0-based) | 104 |
| Página do viewer (1-based) | 105 |
| **Número impresso no rodapé** | **104** |
| Valor gravado no Quest | **105** |

Calibração em dezenas de páginas do corpo (8…300): **rodapé impresso = índice 0-based**; o parse grava `i+1`. Logo **Quest = página_impressa + 1** de forma estrutural — não é um off-by-one “só do Filcher”, nem confusão com “322” (isso é o *page_count* do arquivo / fim do PDF).

### Lote (cruzamento nome → página do PDF → rodapé)

Fonte: `inventory/page-audit-2026-12-08.json` (263 nomes do parse+skip com `page` no payload).

| Status | Qtd | Observação |
|---|---:|---|
| **off-by-one (+1)** | **239** | Quase todo o passe principal |
| match (página = rodapé) | 22 | **Exatamente o lote skip22** |
| delta +2 | 1 | Beholder (possível heading/página errada na detecção) |
| delta grande | 1 | Lizard (colisão de heading / entrada animal) |

Por origem do import:

| Sub-lote | +1 vs rodapé | match |
|---|---:|---:|
| Import principal (234) | **232** | 0 (2 ruídos Beholder/Lizard na detecção) |
| Skip22 (22) | 0 | **22** (páginas alinhadas ao rodapé) |
| Históricos (9) | (não reparseados neste JSON de import; fora do foco do off-by-one do parse MM) | — |

**Conclusão page:** o passe principal confundiu **página do arquivo PDF** com **página impressa do livro**. O skip22, por outro caminho de preenchimento, ficou com páginas corretas. Corrigir depois: `page = printed_footer` (ou `pdf_index`, não `pdf_index + 1`) e regravar os ~232–239 afetados — **não executado nesta auditoria**.

Exemplos +1 (Quest → impresso): Ethereal Filcher 105→104 · Allip 11→10 · Ankheg 15→14 · Assassin Vine 21→20 · Achaierai 10→9.

Exemplos skip22 OK: Angel Solar 12 · Athach 21 · Balor 40 · Pit Fiend / Marilith / Erinyes (página = rodapé).

---

## 5) Classificação de causa

| Problema | Classificação | Detalhe |
|---|---|---|
| Skills/Feats ausentes no lote importado | **Import/parse incompleto** | Não é hide de template “por política PT”; EN Quest também some. Template só esconde queryset vazio. |
| LA +155 no Filcher | **Parse incompleto/errado** | Número de página no texto de combate. |
| LA não aparece agora | **Fix + view + template** | Outliers zerados/`NULL`; `_safe_level_adjustment` esconde abs>20; template não mostra linha se `None`. Para Filcher, “—” legítimo fica invisível (diferença vs one). |
| **`page` 105 vs 104** | **Off-by-one sistemático do parse** | `i+1` (viewer/arquivo) em vez do rodapé impresso (`i`). Afeta ~232 do lote principal; skip22 OK. |
| PT sem skills/feats | **Não é falha de cópia PT** | Relações estruturais EN; PT não tem o que localizar se M2M está vazio. |
| Treasure/Environment em inglês no PT | Lacuna de tradução de string | Separado de skills/feats. |
| SA como `-` | Parse grava hífen | Template trata como truthy e exibe. |

**Resposta direta à pergunta do usuário:** não “capamos” Skills/Feats de propósito. A importação MM em massa **não populou** esses campos. O LA do Filcher foi um falso positivo de parse; o fix anti-+155 está certo em esconder/limpar lixo, mas o template atual também esconde o “—” legítimo. A página **105** é bug de mapeamento PDF→livro (**deveria 104**).

---

## 6) Top exemplos (Quest + one quando aplicável)

### Sem skills/feats (importados) — alto CR

| Monstro | Quest | one (busca típica) |
|---|---|---|
| Ethereal Filcher #334 | [/monsters/.../ethereal-filcher--334/](https://dndtools.quest/monsters/monster-manual-v35--5/ethereal-filcher--334/) | [ethereal-filcher-253](https://dndtools.one/monsters-npcs/ethereal-filcher-253) |
| Angel, Solar #499 | [/.../angel-solar--499/](https://dndtools.quest/monsters/monster-manual-v35--5/angel-solar--499/) | solar no catálogo one |
| Balor #501 | [/.../balor--501/](https://dndtools.quest/monsters/monster-manual-v35--5/balor--501/) | balor no one |
| Pit Fiend #506 | [/.../pit-fiend--506/](https://dndtools.quest/monsters/monster-manual-v35--5/pit-fiend--506/) | pit-fiend no one |
| Tarrasque #437 | [/.../tarrasque--437/](https://dndtools.quest/monsters/monster-manual-v35--5/tarrasque--437/) | tarrasque no one |
| Titan #439 | [/.../titan--439/](https://dndtools.quest/monsters/monster-manual-v35--5/titan--439/) | titan no one |

### Com skills/feats (somente históricos)

| Monstro | Quest | Observação |
|---|---|---|
| Minotaur #1 | `/monsters/monster-manual-v35--5/minotaur--1/` | baseline com M2M |
| Achaierai #2 | `.../achaierai--2/` | 9 skills / 3 feats |
| Imp #7 | `.../imp--7/` | 9 skills / 2 feats |
| Gargoyle #8 | `.../gargoyle--8/` | 3 skills / 2 feats |

### LA limpo (era outlier no parse → NULL no DB)

Allip, Behir, Bodak, Chaos Beast, Ethereal Filcher, Gelatinous Cube, Marut, Nightcrawler, etc. (38 suspeitos no parse; 0 outliers restantes no DB).

---

## 7) Recomendações (não executar agora)

1. **Reparse Skills/Feats do PDF EN**  
   Extrair linhas `Skills:` / `Feats:` do stat block; mapear para `Skill`/`Feat` existentes; criar `MonsterHasSkill` / `MonsterHasFeat` via editorial (só nos 256 importados, ou gap-fill onde count=0).

2. **Não depender do texto “Skills:” dentro de Combat**  
   Esse parágrafo é bônus racial narrativo; a linha do bloco (Listen +9…) é o dado estruturado que o one mostra.

3. **Corrigir `parse_la`**  
   - Limitar valor ao que está na própria linha `Level Adjustment:`  
   - Tratar `—`/`-` como `None` sem varrer o restante do bloco  
   - Opcional: rejeitar LA absurdo (>20 ou ≈ page number) já no parse

4. **UX de LA no template**  
   Decidir produto:  
   - A) mostrar sempre `Level adjustment: —` quando `NULL` (paridade com one), ou  
   - B) manter oculto quando `NULL`  
   O fix `_safe_level_adjustment` deve permanecer para lixo residual.

5. **Special Attacks `-` → `""`**  
   Normalizar hífen isolado para string vazia para não renderizar linha vazia.

6. **Validação pós-import**  
   Critério de aceite: % de MM com skills/feats alinhado ao one (ou ≥ limiar por CR/tipo); zero LA abs>20; amostragem Filcher/Solar/Balor; **`page` = rodapé impresso** (Filcher = 104).

7. **Corrigir mapeamento de página no parse**  
   Usar número do rodapé (neste PDF Premium: `printed ≈ pdf_index`), **não** `pdf_index + 1`. Reaplicar só no sub-lote principal (~232–239). Não mexer no skip22 sem revalidar. **Não executar agora.**

8. **PT**  
   Depois do EN estruturado, localizar nomes de Skill/Feat já traduzidos no catálogo (não reimportar ranks no payload PT).

---

## 8) Artefatos consultados (somente leitura)

- Repo: `dndtools/dnd/models.py`, `dnd/monsters/views.py`, `templates/dnd/monsters/monster_detail.html`, `management/commands/audit_monster_manual_pt.py`
- Expansão: `_parse_mm_en.py`, `_import_mm_monsters_en.py`, `inventory/mm35-en-parsed.json`, `mm35-en-import-result.json`, `mm35-skip22-en-result.json`, `inventory/page-audit-2026-12-08.json`
- PDF: `DnD 3.5e - Monster Manual I (Premium Edition).pdf` (322 págs. de arquivo)
- Prod DB via shell Django (read-only): contagens M2M + Filcher detail

---

## 9) Checkpoint prod 2026-12-08 (noite) — digests PT + arte + gaps

### Digests PT

- **227** republicados na noite; após fill-gap Textile/links: **+224** digests realinhados → **265/265 fresh**.
- Mantícora `#371` `name=Manticora`, `digest_ok`; busca Manticora/Quimera **OK**.

### Página / Filcher / Textile-M2M (importados=256)

| Métrica | Manhã | Noite | **Final follow-up** |
|---|---:|---:|---:|
| page off-by-one (+1) | ~232–239 | **0** | **0** |
| sem `MonsterHasSkill` | 256 | 33 | **10** |
| sem `MonsterHasFeat` | 256 | 41 | **18** |
| sem Textile `*` | 194 | 16 | **0** |
| sem links `":/` | 256 | 235→31 | **24** |
| Filcher | ruim | **OK** | **OK** (page 104, 3 skills, 2 feats, star+links) |

**Skills/feats restantes = “—” da fonte** (não gap de import): Assassin Vine, Retriever, Lemure, Clay/Flesh/Iron Golem, Gelatinous Cube, Gray Ooze, Shield Guardian, Giant Bombardier Beetle; feats extras: Ochre Jelly, Locust/Spider Swarm, Giant Bee/Fire Beetle/Stag Beetle/Wasp/Praying Mantis.

**Sem links (24):** prosa sem âncoras spell/skill no linker (Solar, Azer, vários animais/vermin, Kraken, Fire Giant, etc.).

### Arte / lightbox

- 4 artes-chave em até 1600px no media (já OK).
- **Pipeline deployado:** PR [#55](https://github.com/lagame/dndtools-1/pull/55) (`ca6a0ba`); prod com `DISPLAY_IMAGE_MAX_SIZE=(1600,1600)` e sem downscale de `image_original` (deploy `48182782245`).

### Follow-up após 7f6f0086

1. Commit+PR+merge+deploy do cap 1600 — **feito**.
2. Scrape one + fill M2M/Textile + linker PHB — **feito** (Treant/Titan/Rakshasa/Beholder/etc. preenchidos).
3. Disco VPS: prune ~1.1 GB build cache; uso ~88–90%.

---

## Resumo executivo

- **Pipeline portrait:** **deployado** (1600; `image_original` intacto).
- **Digests PT / busca Manticora:** OK.
- **Filcher / páginas:** OK; off-by-one zerado.
- **Gaps finais (pré-fecho):** skills **10**, feats **18**, Textile `*` **0**, links **24**.
- Skills/feats restantes = “—” (construct/ooze/plant/vermin); links restantes = prosa sem nomes linkáveis.

---

## 10) Fecho dos gaps restantes (2026-12-08 noite → deploy)

### 1) editorial-pt-mm — **feito (prod)**

- Glossário Devir + métrica (`5 ft` → `1,5 m`) aplicado nos payloads PT do MM: **255** fichas (passe 1) + **97** (passe 2 CI) + **77** rótulos de links Textile.
- Marcadores EN residuais alvo (`Underground`, `standard goods`/`double items`, `detect magic`, `scent`, `immunity to`, etc.): **0**.
- Filcher: `environment=Subterrâneo`, `treasure=Sem moedas; bens padrão; dobro de itens`, SQ já Devir; digests republicados.

### 2) la-emdash-template — **feito (código)**

- Desktop + mobile: linha `Level adjustment` / `Ajuste de nível` sempre visível; valor `—` quando `_safe_level_adjustment` retorna `None`.

### 3) image-original-backfill — **feito (prod, disco cauteloso)**

- Ninfa `#5`: `image_original=monster/5_original.jpg` (scan livro); `image` melhorada intacta.
- Prefer original My D&D: Ninfa / Quimera / Manticora com URLs distintas (`urls_differ=true`).

### 4) list-display-pt — **feito (código)**

- `{% localized %}` usa nome PT publicado mesmo com `source_digest` stale.
- `_approved_names` (ordenação) alinhado ao filtro de busca PT.

### 5) polish-sa-skills-links — **feito (código + prod)**

- SA/SQ `"-"`/`"—"` ocultos no template.
- Skills/Feats sempre renderizam (lista ou `—`), paridade com LA.
- Linker residual: **+7** fichas / **90** âncoras; sem `":/` em EN+PT: **25** (prosa sem nomes linkáveis PHB — esperado).

### Evidências

| Item | URL / contagem |
|---|---|
| Filcher PT | https://dndtools.quest/pt-br/monsters/monster-manual-v35--5/ethereal-filcher--334/ |
| Filcher EN | https://dndtools.quest/monsters/monster-manual-v35--5/ethereal-filcher--334/ |
| Ninfa | https://dndtools.quest/monsters/monster-manual-v35--5/nymph--5/ |
| PT residual EN alvo | **0** |
| Linker sem âncora | **25** |
| Testes focados | `dnd.test_localization_variants` + `dnd.test_catalog_ordering` OK (15) |
