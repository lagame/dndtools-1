# Correções após o parecer e prévia integrada

Actor: Codex. **PARCIAL: alterações locais verificadas; produção não alterada.**

## Parecer atendido

- Reserva, revisão e aprovação da frente recusam registros com qualquer tradução PT existente, inclusive parcial, obsoleta ou vazia. Os IDs 2930, 2931 e 4363 têm exclusão persistente. O gerador de manifesto e o preparador também respeitam essa política.
- O teste de recuperação com página PT e reserva expirada continua ativo: usa um recibo histórico publicado pelo caminho legado no banco fictício, sem liberar a admissão de traduções existentes na nova frente. A restauração, a repetição e a preservação de edição posterior continuam verificadas.
- Snapshots e locks incluem SpellClassLevel e SpellDomainLevel e suas traduções. Há testes para payload, digest, criação, remoção e exclusão/recriação com texto idêntico, para ambos os recursos. A identidade da linha PT faz parte do snapshot.
- A preparação usa `pending` por padrão. Evidências explícitas são verificadas contra original, candidato, PDF e páginas. O parecer recebido foi reconciliado apenas com campos que permanecem idênticos; o contexto novo de Bell Curve Rolls tem autoria de conferência distinta.
- Probabilidades Favoráveis exibe a variante na descrição publicada, preservando as regras. Notas dos Especialistas foram implementadas após a autorização adicional do usuário e aparecem na mesma prévia.
- A coordenação registra Catálogo nas demais categorias, Magias em Spell e obrigação de reconferir mudanças compartilhadas. Não houve deploy nem alteração das flags de produção.

## Evidências desta rodada

- 30 testes Django passaram: 21 do workflow, 3 fornecidos pelo revisor, 6 das notas. Os testes fornecidos foram executados sem alterar seu arquivo.
- 6 testes locais de preparação/validação passaram; 23 testes do validador e operador compartilhado passaram. Total: **59**.
- Migration das notas: upgrade, downgrade e upgrade em MySQL descartável; verificação de modelos/migrations sem alterações pendentes.
- Build local `dndtools-spell-workflow-qa:codex-review-notes` concluído; nenhum serviço de produção foi recriado.
- Prévia inspecionada em Edge headless, desktop 1440 px e celular 390 px: quatro notas, ausência do bloco em Choque Elétrico, contexto da variante visível, imagem carregada e ausência de rolagem horizontal. Capturas em `final-review/`.
- Ruff dos módulos novos/alterados desta frente e `git diff --check` passaram. As alterações preexistentes do catálogo foram preservadas.
- A automação `DndTools-Traducao-Diaria-PTBR` foi consultada e permanece `Disabled`.

Log reproduzível: `../../_artefatos-agentes/magias/2026-12-23/final-review/validation-final.log`. O projeto Compose desta rodada é `dnd-spell-fix`, com dados fictícios, rede interna e código montado somente leitura. Não foram usados backups de produção nos testes.

## Próximos lotes

Cinco conjuntos pequenos foram preparados com inventário e snapshots atualizados em `next-lots.json`: Chalkboard 4920, Corrupt Weapon 3775, Negative Energy Wave* 1133, Genesis 1134 e Beget Bogun 2005. Não estão reservados nem aprovados.

Há um rascunho adicional de Corromper Arma, aprovado apenas pelos validadores determinísticos. A remissão do DMG para Bless Weapon precisa ser confrontada com a expansão do texto no cadastro. O PDF de Dragon #324 não foi localizado na biblioteca consultada; os livros 3.0 e o caso Monster Manual II precisam de conferência da identidade da edição. Essas pendências são locais aos respectivos lotes e não bloqueiam as correções de infraestrutura ou o piloto.

## Aprovação pendente

A única prévia vigente é `final-review/index.html`: três sublotes e quatro notas propostas. A revisão recebida não foi registrada como aprovação de nomes ou autorização de publicação. A aprovação do usuário e a ativação coordenada continuam pendentes. A confirmação de uma nota como correção já aplicada refere-se ao estado anterior do cadastro, não à publicação desta nota.
