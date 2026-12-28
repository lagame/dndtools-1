# Continuidade no workspace canônico

Decisão do proprietário em 28/12/2026: continuar nesta conversa e somente em
`C:\Users\Cris\source\repos\dndtools`. Não abrir outro projeto, clone ou
worktree por tarefa. A branch local de consolidação é
`chore/consolidate-canonical-workspace`; `master` não foi alterado por esta operação.

## O que foi recuperado

A conversa anterior havia continuado em `dndtools-tools` mesmo depois do pedido
para usar o fluxo normal do Git. Esse diretório era um worktree legítimo da branch
`feat/game-tools`, mas acumulou implementação sem commit e serviços locais
dependentes do caminho. O checkout canônico ainda estava no commit `40c8dba`.

- Histórico e quatro stashes foram preservados em bundle verificado.
- Arquivos modificados/novos tiveram ZIP próprio e conferência SHA-256; um bundle
  sozinho não os preservaria. Configurações privadas permanecem nos backups locais.
- `fdb0d6a`: checkpoint da frente ferramentas/Forja, 120 arquivos.
- `8cbdbbf`: checkpoint dos trabalhos do checkout canônico, 117 arquivos.
- `edd6580`: integração dos dois históricos no workspace canônico. A árvore
  resultante era idêntica ao checkpoint completo de ferramentas, demonstrando
  que ele já continha a evolução das outras frentes. Nenhum conflito foi
  resolvido por substituição indiscriminada de uma árvore inteira.
- Doze trechos conflitantes foram examinados. Acrescentaram funções, estilos,
  mensagens e decisões de produto. O nome atualizado do anel seguiu a correção
  de glossário já aprovada no master (`78605fe`). O `.mo` foi recompilado do `.po`
  com verificação de chaves duplicadas.
- 337 artefatos da frente foram copiados e conferidos por hash. Os mais de
  32 mil artefatos já existentes aqui foram preservados no lugar.
- O worktree `dndtools-tools` foi retirado pelo Git após conferir os 988 arquivos
  versionados, o ancestral de integração e o backup dos 338 arquivos novos/privados.
  A branch de preservação continua existindo. Nenhum stash foi descartado.

Provas privadas: `_artefatos-agentes/reconciliacao-workspace-20261228/`.
Consulte `merge-resolution.json`, `artifact-transfer.json`, os manifestos de
preservação e os logs. Não publicar essa pasta: contém backups e configuração.

## Como trabalhar daqui em diante

1. Abrir este workspace e ler `AGENTS.md`, este arquivo e o documento da frente.
2. Conferir `git status`, branch e trabalhos em curso antes de editar ou trocar
   de branch. Usar branches no mesmo diretório; combinar serialização quando
   duas tarefas precisarem de estados incompatíveis do checkout.
3. Preparar commits por escopo com caminhos explícitos. Não usar `git add .`
   para incorporar scripts antigos, bancos, credenciais ou evidências.
4. Rodar os testes adequados; registrar falhas e limites. Commit de checkpoint
   serve para preservação, não significa revisão ou aprovação para produção.
5. Revisão e CI antecedem integração ao master. Produção usa `deploy-vps.yml`
   e a verificação de integridade documentada; sem SCP ou cópia para contêiner.

O PR #73 continua aberto no estado remoto `f7d31b5`, com escopo menor que a Forja
completa preservada aqui. Esta consolidação é local e não altera esse PR nem
publica código. A próxima revisão deve usar o conteúdo final, sem reaproveitar
aprovação de uma versão anterior. Outras worktrees históricas não fazem parte
da atividade atual e não foram limpas.

## Serviços locais reutilizados

Os mesmos volumes e bancos foram mantidos. Somente os serviços que montavam
`dndtools-tools` tiveram a origem de código corrigida. Os arquivos Compose abaixo
são locais; não entram no fluxo de produção.

```powershell
Set-Location -LiteralPath 'C:\Users\Cris\source\repos\dndtools'
# Aplicação local com o código do workspace; banco e worker existentes.
docker compose -p dndtools -f compose.yaml -f compose.workspace.local.yaml up -d --no-deps app
# Laboratório já existente da Forja; depende das redes e do volume indicados.
docker compose -p dnd-forge-visual-qa -f scripts/compose.forge-lab.yaml up -d
```

- Catálogo local: `http://127.0.0.1:8765/pt-br/`.
- Django descartável para navegador: `http://127.0.0.1:8873/pt-br/tools/forge/`.
- Laboratório integrado: `http://127.0.0.1:18776/forum/` e
  `http://127.0.0.1:18776/pt-br/tools/forge/`.

O banco persistente local estava nas migrações anteriores à 0026. Antes de
atualizá-lo, o dump foi restaurado em banco temporário e os checksums de **96
tabelas** foram comparados. Depois foram aplicadas nove migrações versionadas;
o banco temporário de restauração foi removido. Nenhum banco remoto foi acessado.

## Validação após consolidar

```powershell
# Mesma infraestrutura descartável; não executar suítes simultâneas neste banco.
docker compose -p dnd-tools-pr73-qa -f scripts/compose.spell-qa.yaml run --rm -e DJANGO_SETTINGS_MODULE=workspace_ci_settings spell-tests test dnd catalog_metrics expert_notes --noinput -v 1
docker compose -p dnd-tools-pr73-qa -f scripts/compose.spell-qa.yaml run --rm spell-tests test spell_workflow --noinput -v 1
```

- 566 testes da aplicação/catálogo/notas e 44 do fluxo de magias: aprovados.
  A primeira seleção usa a política padrão do CI; a segunda habilita e testa
  a reserva obrigatória do fluxo de magias no banco protegido de QA.
- 33 testes de dados da Forja e 21 do motor integrado: aprovados. Para o segundo,
  usar `.venv\Scripts\python.exe`; o Python global não tem Django instalado.
- 2 testes de contrato, incluindo 144 viagens PHP/Django, e 54 asserções PHP:
  aprovados. Manifesto de modelos visuais conferido.
- 5 testes de integridade de deploy e 8 de publicação editorial: aprovados.
- Navegador da Forja: EN/PT-BR em 390/1440 px e fluxo sem JavaScript aprovados.
- Interface visual: quatro temas em EN/PT-BR e 390/1440 px aprovados, sem erros
  JavaScript. O fluxo integrado de salvar/reabrir no My D&D foi executado e
  **falhou** na asserção de URL curta: 11.110 bytes, limite esperado inferior a
  4.094. A mesma condição constava da evidência anterior; o código funcional
  não foi alterado nesta consolidação para mascarar o resultado.
- Cinco rotas locais verificadas com HTTP 200; migrações sem alterações pendentes.

Os logs adicionais de navegador e o recibo final de preservação ficam na pasta
de evidências. Não apresentar teste local como aprovação do CI remoto ou deploy.

## Frentes e pendências preservadas

- Produto e regras: `diretrizes-produto.md`, `plano-ferramentas.md`,
  `roadmap-ferramentas.md`, `forge-rules.md` e `forge-data-audit.md`.
- Forja visual/exportação: `forge-visual-integration.md` e `forge-visual-media.md`.
- Contas privadas: `forge-my-dnd-persistence.md`.
- Magias e publicação editorial: `spell-translations/README.md`,
  `item-publication-verification.md` e `deployment-integrity.md`.
- A avaliação de segurança original registrou dois alertas locais: texto privado
  aparecendo na URL após reabrir a Forja e identificador excessivamente longo
  causando 500. São pendências preexistentes; consolidar arquivos não as corrige.
- Scripts legados `_tmp*` e evidências editoriais anteriores continuam preservados
  localmente. Sua existência não autoriza executá-los ou usá-los para publicar.
- A automação diária de traduções permanece pausada.

A apostila em `output/pdf/` foi atualizada para usar este workspace. Os registros
históricos continuam identificados como históricos, sem reescrever seus resultados.
