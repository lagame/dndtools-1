"""Produce the reviewable coverage manifest from the immutable source audit."""
import json
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'dndtools/dnd/tools/forge_data'
doc=json.loads((DATA/'abilities.json').read_text(encoding='utf8'))
audit=json.loads((DATA/'audit.json').read_text(encoding='utf8'))
abilities=doc['abilities']
originals=[a for k,a in abilities.items() if k==str(a.get('catalog_id'))]
out=['# Dados da Forja: cobertura e conferência', '',
 'Inventário público capturado em 28/12/2026: **263 aprimoramentos**, mais 89 itens mundanos exportados para a frente de equipamentos e materiais. Nenhuma escrita no catálogo ou em produção foi feita por esta frente.', '',
 'Os 263 registros foram confrontados visualmente com os PDFs locais para identidade, preço, compatibilidade, requisitos de criação e sinergias. A revisão não certifica a tradução integral das descrições já publicadas; essas descrições são reutilizadas com o vínculo original. O texto inglês de requisitos provém da fonte conferida.', '',
 'O conjunto possui 291 entradas de seleção: 263 identidades originais, 13 variantes explícitas e 15 resistências do DMG necessárias para completar Energy Defense. Os três pais de variantes não são selecionáveis; restam 288 opções concretas. Os 15 suplementos não recebem IDs fictícios de banco.', '',
 '## Fontes', '', '| Livro | Registros do catálogo | Páginas visuais relevantes |', '|---|---:|---|']
counts=Counter(a['sources'][0]['source_key'] for a in originals)
for key,source in audit['sources'].items():
 out.append(f"| {source['filename']} | {counts[key]} | {', '.join(map(str,source['visual_reviewed_pages']))} |")
out += ['', 'Hashes dos PDFs, páginas impressas/PDF e hashes das imagens por registro constam em `sources.json`, `abilities.json` e `audit.json`. O deslocamento desta edição é +1 página em todos os cinco PDFs; não foi presumido para outras edições.', '',
 '## Diferenças documentadas', '', '| Campo | Ocorrências |', '|---|---:|']
for field,n in Counter(x['field'] for x in audit['catalog_deltas']).items():out.append(f'| {field} | {n} |')
out += ['', 'Essas contagens são ocorrências de campo, não quantidades de aprimoramentos distintos. Muitas páginas do MIC estavam uma página adiante. As correções da camada Forja preservam o registro e URL existentes; a manutenção do catálogo fica documentada em `audit.json`.', '',
 '## Decisões de regras', '',
 '- MIC p. 225: o custo da sinergia soma o custo do pré-requisito; os efeitos substituem os anteriores. A propriedade continua qualificando para a cadeia de sinergias. Não aplicar a variante opcional do MIC retroativamente às versões de rajada do DMG.',
 '- As versões homônimas MIC/XPH/BoED permanecem separadas, com exclusão de combinações duplicadas. Preço e efeito podem diferir substancialmente.',
 '- O nível de conjurador nominal não é automaticamente requisito de fabricação. Requisitos explícitos permanecem separados. O XPH p. 161 exige o nível de manifestador para sua criação e é tratado distintamente.',
 '- O preço de Power Resistance varia conforme a resistência escolhida; nenhum valor padrão foi inventado. Energy Surge e Energy Defense também exigem escolha explícita.',
 '- Magebane isenta a adição dessa propriedade do adicional do ferro frio; não isenta todo o item ou outras melhorias.',
 '- O exemplo numérico do MIC p. 225 indica 9.170 po para uma armadura completa +1 com Greater Anchoring. A fórmula da própria página e o custo da armadura completa produzem 10.650 po (1.650 + 9.000). A Forja conserva a fórmula, sem reproduzir esse total inconsistente do exemplo.',
 '- Os vínculos antigos de talentos/magias não formam uma expressão lógica. A fonte distingue alternativas, condições de criação e condições de uso. O texto conferido é a autoridade; não foi fabricada uma regra AND a partir de todas as FKs.', '',
 '## Cobertura por registro', '',
 '| ID | Aprimoramento | Fonte/página | Categoria | Preço próprio | Pré-requisito de sinergia | Restrições |',
 '|---|---|---|---|---|---|---|']
for a in sorted(originals,key=lambda x:(x['sources'][0]['book_id'],x['name'].casefold())):
 source=a['sources'][0];price='Escolher variante' if not a['selectable'] else f"+{a['bonus_equivalent']} equivalente" if a['bonus_equivalent'] else a['fixed_gp']+' po'
 req=', '.join(a.get('requires_abilities',[])+a.get('requires_any_abilities',[])) or '—'
 restrictions=json.dumps(a['restrictions'],ensure_ascii=False,sort_keys=True).replace('|','/')
 out.append(f"| {a['id']} | [{a['name']}]({a['url']}) | {source['book']} {source['page']} | {', '.join(a['category'])} | {price} | {req} | {restrictions} |")
out += ['', '## Limites e próxima ação', '',
 'A validação automática comprova integridade, cobertura e casos mecânicos testados; ela não substitui a conferência visual nem a revisão independente. O cálculo e a interface são de frentes separadas e precisam passar seus testes integrados antes do deploy. A aprovação independente final dos dados e a implantação são conduzidas pela raiz.', '',
 'As propriedades mágicas não são um simulador integral de combate. Efeitos condicionais continuam descritos e vinculados à fonte; apenas efeitos estatísticos explicitamente estruturados são aplicados pelo motor. A Forja não transforma nível nominal em requisito nem confirma automaticamente que um personagem conhece todas as magias de fabricação.', '',
 'Créditos: regras e livros de Wizards of the Coast; suplemento de referência pública consultado: [SRD 3.5 — Magic Armor](https://www.d20srd.org/srd/magicItems/magicArmor.htm). Estruturação, comparação e rastreabilidade editorial: Codex, frente de dados da Forja.', '']
(ROOT/'docs/forge-data-audit.md').write_text('\n'.join(out),encoding='utf8')
print('docs/forge-data-audit.md')
