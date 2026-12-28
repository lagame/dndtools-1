# Frente de Magias — operação e retomada

Responsável por esta implementação: Codex. Repositório canônico: `C:\Users\Cris\source\repos\dndtools`. Não trabalhar no HeroForge nesta frente.

## Estado atual

Atualização após revisão do Catálogo: os três testes adicionais foram corrigidos, o serviço aceita somente `missing` sem qualquer linha PT existente e os IDs protegidos são recusados mesmo sem tradução. Os complementos traduzidos de classe/nível e domínio/nível integram o snapshot e os locks; exclusão e recriação com o mesmo texto também invalidam a revisão pela identidade da tradução. A recuperação de recibos históricos continua separada da admissão de novos lotes.

**Pacote vigente:** `../../_artefatos-agentes/magias/2026-12-25/orquestracao/preparacao/`. Contém os 341 candidatos e as 90 notas desta publicação. As prévias de 23 e 24/12 são evidências históricas. A execução atual está em `../../_artefatos-agentes/magias/2026-12-25/publicacao/`, com manifestos, recibos e leituras posteriores por lote. Ver também [operação das notas](../expert-notes.md).

**Concluído em 25/12/2026: 341 Magias e 90 notas publicadas e conferidas.** Código e migrations implantados; protocolo ativo nos dois fluxos; as 722 traduções anteriores foram preservadas integralmente. Revisão independente e 342 páginas públicas aprovadas, incluindo computador e celular. As 481 questões do histórico foram encerradas com evidência. Ver [relatório geral](../../_artefatos-agentes/magias/2026-12-25/RELATORIO-GERAL.md) e os recibos antes de retomar: não republicar este conjunto.

O painel registra 1.063 Magias e técnicas com conteúdo PT-BR, dentro de 4.196 registros em português no acervo de 11.274. A frente estrita de Magias ainda tem 3.659 registros sem tradução; 211 manobras/infusões permanecem fora de seu escopo. As versões inglesas das 90 notas ainda não foram publicadas.

O usuário autorizou expressamente publicar as 341 Magias e 90 notas após testes e conferência do piloto, sem nova aprovação por lote. Esses controles prévios foram cumpridos. A publicação usa o serviço canônico, com reserva, revisão vinculada ao candidato e leitura posterior. A tarefa diária não faz parte dessa autorização e permanece desativada.

- Linha de base consultada em produção, em transação SQL somente leitura: 23/12/2026, 22:57 UTC.
- 4.933 registros técnicos `Spell`: 4.000 Magias pendentes, 722 atuais preservadas, 207 manobras e 4 infusões fora desta frente.
- 84 publicações com Magias pendentes. Ordenação por pendências, preservando livro, edição e sistema.
- Piloto: 2007 / Monster Manual V; 3523 / Unearthed Arcana; 3535 / Spell Compendium. Cada registro é um sublote.
- A linha de base acima é histórica. Reservas, migrations, correções de fonte e publicações foram executadas na finalização de 25/12; os recibos atuais prevalecem sobre contagens antigas.
- A tarefa `DndTools-Traducao-Diaria-PTBR` permanece `Disabled`; não reativá-la como consequência deste trabalho.

## Fontes de estado

1. Código, Git, banco e PDFs reais prevalecem sobre este documento.
2. `../../_artefatos-agentes/magias/2026-12-23/live-baseline.json`: inventário e snapshots completos do piloto.
3. `../../_artefatos-agentes/magias/2026-12-25/publicacao/`: execução concluída. `completion.json`, `RELATORIO-FINAL.md`, `final-spell-readback.json` e `revisao/final-backend-review.json` registram a reconciliação integral. Os recibos individuais e os arquivos do piloto permanecem como histórico.
4. No mesmo diretório final-review: `pilot.json`, `inventory.csv`, `compendium-crosswalk.json`, `glossary-conflicts.json`.
5. `errata-research.json` no diretório superior registra a busca no arquivo oficial de erratas. `bibliography-preliminary.json` preserva disponibilidade bibliográfica preliminar do planejamento; não comprova a identidade de cada PDF.
6. `coordination.json`, nesta pasta: adesões e gates, incluindo o parecer recebido da frente Catálogo. É registro operacional, não um bloqueio distribuído. O bloqueio real é a tabela `spell_workflow_translationworkitem`.

Os artefatos locais podem estar ignorados pelo Git. Não depender de commit implícito: preservar a pasta de evidências em backup local autorizado antes de trocar de máquina ou limpar o checkout. Não copiar PDFs completos nem configurações privadas para o repositório remoto.

## Escopo e autoridade

Traduzir sempre Spell como Magia. Não converter manobras, infusões ou poderes em Magias por compartilharem uma tabela. O classificador atual exclui as nove escolas marciais e registros exclusivamente ligados a Artificer; registros futuros ou ambíguos precisam de classificação editorial.

Autoridade mecânica: a publicação identificada pelo registro, com errata aplicável, preservando diferenças entre 3.0, 3.5, revisões, Premium e cenários. Uma reimpressão não substitui automaticamente todas as versões anteriores. Divergência livro/cadastro gera ocorrência separada com antes/depois e evidência; não corrigir a mecânica dentro da tradução.

Autoridade terminológica: decisões contextuais expressamente aprovadas pelo usuário; glossário aprovado do projeto; livros brasileiros oficiais confrontados com o original; tradução própria revisada. Traduções não oficiais servem apenas como auxílio. Buga Prime não é autoridade editorial desta frente.

Distinguir conteúdo original, tradução, correção bibliográfica, errata e futura implementação computacional. Não há integração com HeroForge nesta etapa.

## O que foi implementado

- App Django separado `spell_workflow`, com migration própria. Evita disputar a numeração das migrations de `dnd` em andamento.
- Reserva única por recurso/ID/idioma, prazo de 24 horas e geração crescente. Uma identidade de reserva antiga não autoriza uma nova geração.
- Snapshot dos campos EN, componentes, escola/subescola, descritores, classes/níveis, domínios/níveis, identidade bibliográfica, termos relevantes e tradução anterior.
- Integração no serviço canônico `dnd.editorial.approve`, preservando permissão de proprietário e transação. Rejeita ausência de reserva, revisão incompleta, candidato diferente e alteração concorrente de fonte/PT/dependências.
- Locks nas linhas existentes das dependências durante revisão/publicação. Escritas diretas fora do serviço permanecem fora da garantia; as duas frentes precisam aderir ao protocolo.
- Reuso do publicador, validação numérica, backup privado, verificação da projeção localizada e idempotência existentes.
- Recuperação com comparação do estado publicado, preservação de alterações posteriores, renovação especial do recibo expirado e repetição segura da restauração.
- Alarmes conservadores adicionais para negações, tipos de dano, ataque de toque à distância e associação de modificadores. Não constituem prova completa de equivalência semântica.
- Exportador somente leitura, cruzamento do Compêndio, comparação dos três glossários na ordem efetiva, prévia e gerador de manifesto que recusa rascunhos.

Os campos opcionais preservados por `TranslationForm` já eram trabalho presente no checkout. Esta frente acrescentou os hooks em `approve` e ajustou o publicador para verificar corretamente textos com página PT preservada; não reivindica a autoria da alteração anterior do formulário.

## Coordenação entre conversas

Antes de ativar, ambas as frentes devem confirmar os seguintes compromissos no estado operacional:

1. Magias assume somente registros ausentes elegíveis. Os 722 atuais e as Magias 2930, 2931 e 4363 ficam preservados.
2. A outra frente continua com descritores, relações de classe/nível e demais categorias. Qualquer alteração que afete lote reservado exige liberá-lo ou invalidar sua revisão e refazer o snapshot.
3. Não publicar traduções de Magias por scripts antigos, SQL direto ou ORM avulso. Usar o serviço canônico com reserva válida.
4. Não editar o glossário principal nesta frente. Propostas e conflitos ficam no relatório separado; reexportar termos relevantes antes de publicar.
5. Não fazer deploy concorrente do checkout compartilhado. Preservar staged/untracked e revisar exclusivamente a fatia autorizada.

As adesões foram registradas e `DND_SPELL_WORKFLOW_ENABLED=1` e `DND_SPELL_COORDINATION_ACK=magias,catalogo` estão configuradas em produção desde a finalização de 25/12. Uma lista em Markdown/JSON, sozinha, não reserva registros. A flag desligada mantém o comportamento legado e, portanto, **não fornece proteção de produção**.

A ativação bloqueia traduções novas de Magias no caminho canônico sem reserva, inclusive chamadas antigas da interface. Não ativar antes de atualizar os operadores. A auditoria/retradução das atuais requer fase posterior; não contornar a exclusão de `current`. Manobras/infusões continuam fora deste protocolo.

## Processo por lote

Começar com 1 registro por sublote no piloto; depois 3–5 Magias curtas, até 10 por exportação. Reduzir para 1–2 quando houver tabelas, herança, componentes caros, múltiplas versões ou exceções. Priorizar livros menores; preparar o Compêndio em paralelo sem transformá-lo em publicação antecipada em massa.

1. Reconsultar inventário; escolher IDs elegíveis do mesmo livro/edição. Confirmar PDF, página impressa/PDF e identidade da versão.
2. Reservar pelo comando privado; guardar `claim` e `snapshot`. Renovar a cada 15 minutos durante atividade. O timer não foi automatizado: `renew` é explícito; se expirar, a publicação falha fechada.
3. Traduzir todos os campos textuais presentes. Não alterar relações ou preencher campos mecânicos ausentes por dedução. Registrar referências cruzadas, componentes, custos, ações, alvos, escalas, limites, condições, exceções e cumulatividade.
4. Converter distâncias conforme convenção editorial já utilizada: 5 pés → 1,5 m. Não aplicar conversão linear a áreas/volumes. Preservar dados, sinais, números, limites e links; mudança de link exige proposta separada.
5. Fazer revisão linguística e mecânica por confronto com o original e a página renderizada. OCR auxilia localização; não prevalece sobre o PDF.
6. Executar revisão independente em outra execução identificada, sem transformar a justificativa do tradutor em evidência. Conferir os sete eixos: identidade, fonte, terminologia, mecânica, linguagem, links e formatação. Não basta trocar o nome da execução no JSON.
7. Resolver conflitos e conferir erratas. Anexar evidência por campo e amarrar revisão ao candidato e ao snapshot. A declaração de revisão é evidência editorial de um operador confiável; o software verifica integridade e completude, não consegue provar que uma pessoa realmente leu o livro.
8. Registrar `review` no servidor. O piloto depende de aprovação expressa do usuário; depois dele, o recibo editorial de lotes sem conflito pode ser produzido pelos controles autorizados. Nunca fabricar aprovação do usuário.
9. Gerar manifesto imutável, fazer backup pelo controlador existente, publicar e verificar projeção PT e IDs. Em resposta perdida, repetir o mesmo manifesto; não gerar novo lote para a mesma tentativa.
10. Guardar recibo, resultados e ocorrências. Se falhar a transação, não avançar contadores. Se houver edição posterior, a restauração é recusada e precisa de reconciliação.

Estados editoriais: traduzida = todos os campos preparados; revisada = segunda passagem registrada; validada contra a fonte = evidência bibliográfica e comparação completas; aprovada = decisão editorial vinculada ao candidato; publicada = serviço canônico confirmou gravação e leitura posterior. `current` no D&D Tools indica atualidade do digest, não essas cinco etapas.

## Comandos e contratos

Executar os comandos locais a partir da raiz do D&D Tools, com `python -B`. Nunca usar bancos do HeroForge.

```powershell
python -B -m scripts.spell_translations.read_live --output CAMINHO_NOVO.json
python -B -m scripts.spell_translations.prepare --help
python -B -m scripts.spell_translations.publication --help
```

O exportador reutiliza a configuração privada existente em `%LOCALAPPDATA%\dndtools-catalog-translations\config.json`, sem imprimi-la. A consulta remota impõe transação MySQL somente leitura. Nunca colocar o conteúdo dessa configuração em relatório.

Depois da implantação e ativação, `python manage.py spell_translation_work OPERACAO` recebe um objeto JSON em stdin. Não interpolar textos de tradução em comandos de shell.

| Operação | Entrada |
|---|---|
| inventory | `{}` |
| export | `{"ids":[2007]}`; 1–10 IDs únicos |
| reserve | `{"id":2007}` |
| renew / release / recover | `{"id":2007,"claim":{"id":ID_DA_RESERVA,"generation":GERACAO,"lane":"magias"}}` |
| review | ID, claim, payload e evidence completos |

`recover` só renova o recibo de uma publicação cujo resultado ainda coincide exatamente com o banco. O comando não publica nem restaura por si só.

`evidence.review` precisa de `verdict=pass`, checks `identity/source/terminology/mechanics/language/links/format`, IDs distintos de execução do tradutor/revisor, fingerprints do candidato e fonte. `evidence.fields` precisa conter todos os campos traduzidos, fingerprint do PDF, página impressa/PDF e comparação `match`. `unresolved` deve estar vazio. Os fingerprints usam JSON canônico dos helpers; não confundir `source_digest` textual do catálogo com fingerprint do snapshot completo.

O preparador agora usa `comparison=pending` por padrão. `--comparisons` aceita evidência explícita por campo, vinculada ao original, candidato, PDF e páginas, com responsável e referência. O arquivo `field-comparisons.json` desta rodada distingue a conferência independente recebida da conferência do parágrafo contextual acrescentado por Codex. Não se infere aprovação de nomes, publicação ou recibo integral de revisão a partir do parecer.

O gerador `publication` recebe um registro individual revisado, uma reserva e um recibo editorial com `approved=true`, `approved_by`, `approval_reference`, `candidate_digest`. Produz apenas arquivo local. O publicador existente continua responsável pelo backup e pela publicação. Nunca enviar o `pilot.json` completo como manifesto: ele é deliberadamente não publicável.

## Aproveitamento do Compêndio e glossário

Projeto fonte: `C:\Users\Cris\Desktop\impressao grafica\_arquivo-projetos\validacao-glossario\catalogo-spell-compendium`.

999 registros locais, 4.544 blocos com tradução de rascunho: não são 999 Magias concluídas. O cruzamento reproduzível desta rodada encontrou 997 candidatos por título: 976 concordam na página; 21 exigem conferência; 973 correspondem a ausentes e 24 a traduções atuais, que não serão sobrescritas. IDs sem correspondência automática: site 3565, 3798, 4190, 4837; projeto SC-0791 e SC-0818. Corrigir grafia/identidade só com evidência e proposta separada.

O piloto 3535 reaproveita SC-0292, com fonte Premium página impressa 78 / PDF 79. O cabeçalho técnico não é copiado como descrição: campos textuais e relações são tratados separadamente. Os campos ainda não capturados no projeto próprio não são convertidos em valores vazios definitivos.

O relatório de glossário segue a precedência efetiva `flat_footed_pt.json`, `phb_feats_pt.json`, `catalog_terms_pt.json` e confronta `controle.tsv`: 17 pares divergentes e 30 grupos repetidos. Duplicidade não implica erro; grafias normalizadas só geram candidatos de análise. Decisões aprovadas não são substituídas silenciosamente. Aprovação contextual precisa considerar homônimos, classe gramatical e uso mecânico.

## Validação isolada

```powershell
docker compose -p dnd-spell-qa -f scripts/compose.spell-qa.yaml run --rm spell-tests test spell_workflow --noinput --verbosity 1
docker compose -p dnd-spell-qa -f scripts/compose.spell-qa.yaml run --rm --entrypoint python spell-tests -B /workspace/scripts/spell_translations/qa_probe.py
docker compose -p dnd-spell-qa -f scripts/compose.spell-qa.yaml run --rm spell-tests makemigrations spell_workflow --check --dry-run
python -B -m unittest discover -s scripts -p test_spell_translation_checks.py -v
python -B -m unittest discover -s scripts -p test_catalog_translation_worker.py -v
python -m ruff check dndtools/spell_workflow scripts/spell_translations scripts/spell_translation_qa_settings.py scripts/test_spell_translation_checks.py
git diff --check
docker compose -p dnd-spell-qa -f scripts/compose.spell-qa.yaml down
```

O Compose usa MySQL 8.4 com dados fictícios em tmpfs, rede interna, sem portas publicadas e código montado somente leitura. Não reaproveitar containers do projeto principal. `qa_probe` verifica migration upgrade → downgrade → upgrade e exige que o teste canônico falhe ao remover artificialmente a proteção; esse `FAILED` deliberado é a evidência adversarial esperada, não falha da suíte normal.

O Ruff dos arquivos novos deve passar. Os arquivos legados concatenados dinamicamente do publicador têm nomes injetados e avisos preexistentes; `editorial.py` também possui duplicidades anteriores. Registrar a comparação com HEAD e não corrigir toda a base incidentalmente.

## Gates iniciais — cumpridos na finalização de 25/12

1. Revisão independente do piloto, decisão dos nomes propostos e aprovação expressa dos três sublotes.
2. Adesão efetiva da outra conversa; atualizar operadores e revisar o diff conjunto antes de um deploy coordenado.
3. Implantar código e migration com backup/recuperação verificados, ainda sem ativação. A imagem local `dndtools-spell-workflow-qa:codex-20261223` foi construída e o validador embarcado executado sem rede/banco. Ela contém o checkout compartilhado e não autoriza deploy indiscriminado das mudanças de outras frentes; revisar a release de produção separadamente.
4. Ativar protocolo, reservar novamente, conferir diferenças desde a linha de base e publicar o piloto pelo controlador com backup. Verificar páginas reais e contadores.
5. Só então ampliar lotes. A execução atual publica até dez registros por manifesto, preservando revisão individual. Ao terminar, reconciliar as 341 traduções, as 90 notas e as 722 traduções anteriores; conferir páginas públicas, atualizar métricas e registrar pendências fora do conjunto.

Retomada: ler este arquivo e `coordination.json`, inspecionar Git e processos ativos, reconsultar produção somente leitura, verificar reservas pelo comando privado e continuar do último recibo confirmado. Não reexecutar automaticamente um lote apenas porque a conversa anterior terminou.
