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
  causando 500. A consolidação preservou esses alertas; a correção posterior está
  descrita abaixo, com evidências separadas da execução original.
- Scripts legados `_tmp*` e evidências editoriais anteriores continuam preservados
  localmente. Sua existência não autoriza executá-los ou usá-los para publicar.
- A automação diária de traduções permanece pausada.

A apostila em `output/pdf/` foi atualizada para usar este workspace. Os registros
históricos continuam identificados como históricos, sem reescrever seus resultados.

## Correção posterior: transporte privado da Forja

Ainda em 28/12/2026, neste mesmo workspace e branch, foi corrigido o JavaScript
que recolocava a definição privada na URL depois do POST do fórum. Reabrir,
recalcular, comparar e exportar agora transporta os dados no corpo do POST.
O formulário nativo também usa POST, conservando efeitos, revisão e filtros de
livros sem JavaScript. Respostas usam `private, no-store` e `no-referrer`.

Compartilhamento continua explícito no botão Copiar link. Links acima de 3.500
caracteres não são copiados: a interface orienta salvar no My D&D ou exportar JSON.
O limite de linha do Gunicorn permanece o padrão de 4.094 bytes.

Identificadores e revisões recebidos por POST são limitados a dez dígitos ASCII
e ao intervalo positivo de inteiro de 32 bits antes da conversão. Valores enormes,
Unicode numérico e metadados duplicados no envelope são rejeitados com 400.
O Django continua sem gravar configurações; alterações de conta continuam no
phpBB, com autenticação, verificação de proprietário e CSRF.

Evidências locais em `reconciliacao-workspace-20261228/forge-private-*.log`:

- 572 testes Django da aplicação/catálogo/notas aprovados, incluindo regressões
  de POST, limites e exportações; não somar novamente os 62 da seleção preliminar.
- Reabertura integrada do My D&D: URL de 41 bytes, preservação de descrição Unicode,
  recálculo, comparação e exportações sem texto privado em URL ou Referer.
- Navegador EN/PT-BR em 390/1440 px, quatro temas e envio/exportação nativos sem
  JavaScript. O envio sem JavaScript também cobre acionamento por teclado.
- Gunicorn real no contêiner descartável existente: POST com mais de 10 KB aceito,
  GET longo recusado pelo limite padrão e identificadores gigantes respondendo 400.
- Fórum: 46 verificações aprovadas, incluindo CSRF, isolamento entre contas,
  concorrência, HTML escapado, limites e reabertura PT/EN. O teste confere as
  diretivas de cache sem depender da ordem e o destino do formulário pelo DOM,
  preservando a validação mesmo com escape HTML dos atributos.
- Aplicação local em 8765 reiniciada; rotas retornam 200 e o JavaScript servido
  foi comparado byte a byte com o arquivo deste workspace.

Esses resultados são locais; não representam revisão independente, CI remoto ou
publicação. A produção e a automação diária permanecem sem alterações.

## Revisão seguinte: equipamento e português

Veja `forge-visual-equipment-review.md`. A troca automática de ilustração e os
textos foram corrigidos; a preferência acompanha a definição privada no My D&D.
Adaga e espada bastarda ainda não têm arte validada: a indicação de ausência
substitui a espada incorreta. Os rascunhos genéricos da conversa não foram usados.
A referência visual posterior foi a prancha da página 120 do PHB 3.5 local;
não apresentar as artes existentes como reproduções ou medidas oficiais do livro.

## Revisão seguinte: ácido e veneno

Os dois efeitos passaram a usar película sobre a superfície, gotas na borda
inferior, alongamento e desprendimento. Ácido escorre mais rápido; veneno é mais
viscoso. Ver `forge-visual-media.md` e `_artefatos-agentes/forge-liquids/` para
provas animadas, testes e limites. As ilustrações originais e regras foram
preservadas; os dois ambientes locais servem o renderizador atualizado.

## Revisão seguinte: energia negativa e intensidade por efeito

Fumaça escura com filamentos roxos substitui o efeito anterior de drenagem.
Intensidade muda comportamento/forma nas 14 famílias. Cada efeito selecionado
tem controle próprio e atalhos Suave/Normal/Intenso, preservados em My D&D e nas
exportações. Contrato opcional `effect_intensities`, compatível com definições
antigas; não exige migração do banco. Ver `forge-my-dnd-persistence.md`.

Evidências em `_artefatos-agentes/forge-negative/`: comparações 35/100/150,
GIF/WebP, equivalência da prévia/PNG, My D&D real no laboratório e controles em
360/390/1440 px, dois idiomas e quatro temas. As telas pequenas e o toque foram
emulados no Chromium. Detalhes em `forge-visual-media.md`. Alterações locais,
sem publicação em produção.

Validação desta revisão: 63 testes Django da seleção visual/regras; 72 verificações
do contrato PHP; 146 round-trips PHP → Django; fluxo guiado/avançado e download PNG
em PT/EN, 390/1440 px; 24 combinações de idioma/largura/tema nos controles novos.
As portas 8765 e 18776 servem os quatro assets alterados exatamente como no
workspace, com animação e pausa verificadas. Esses resultados são locais,
sem equivaler a CI remoto, revisão independente ou publicação.

## Ajuste de apresentação: famílias e intensidade juntas

A seleção de famílias visuais agora vem imediatamente antes dos controles de
intensidade. Ilustração e grau da arte ficam antes desse grupo, e as explicações
gerais depois dele. Dentro de cada efeito, o texto explicativo vem após a barra
e os botões Suave/Normal/Intenso. Nenhuma explicação foi removida ou ocultada.
Evidências locais em `_artefatos-agentes/forge-controls-grouping/`: antes/depois
e conferência PT/EN em 360/390/1440 px nos quatro temas. Somente apresentação;
contrato salvo, regras, renderização e publicação permanecem como na revisão anterior.

## Revisão seguinte: aura de proteção

Substituídos os hexágonos por um campo contínuo azul-prateado, com borda suave,
reflexos móveis e ondulações. O campo envolve a peça completa. Intensidade altera
extensão e atividade; a organização dos controles continua junto das famílias.
Registro visual e manifesto do fórum sincronizados, sem alterar artes ou modelos.
Provas e comandos em `forge-visual-media.md`, pasta `_artefatos-agentes/forge-protection/`.
Exportações GIF/WebP e PNG verificadas; as outras 13 famílias mantiveram pixels
idênticos nas duas peças da regressão. Apenas implementação/validação local,
sem publicação em produção.

## Revisão seguinte: luz e iluminação

As cruzes/estrelas foram substituídas por emissão sobre o metal, halo dourado
suave e reflexos claros móveis. O ajuste individual altera extensão e largura
dos reflexos. Organização dos controles e contrato privado preservados.
Registro visual e manifesto do fórum sincronizados; provas em
`_artefatos-agentes/forge-light/` e comandos em `forge-visual-media.md`.
GIF/WebP, prévia/PNG, intensidade, pausa, zero e regressão das demais famílias
conferidos localmente. Sem publicação em produção.

### Ajuste de presença da luz

Após o usuário considerar todos os níveis discretos demais, o brilho foi
reforçado desde 35, com maior separação de alcance entre 35/100/150. A área de
emissão passa a comportar um halo mais amplo; núcleo e reflexos ficam mais
luminosos, preservando parte da textura mesmo no máximo. Evidências em
`_artefatos-agentes/forge-light-strength/`, incluindo comparação dos três níveis
em espada/escudo, PNG com/sem worker e GIF/WebP. Mudança local apenas na luz.

### Posição final dos controles de intensidade

Por indicação explícita do usuário, o bloco dos efeitos selecionados agora fica
imediatamente acima de “Arte e efeitos visuais”, fora da seção recolhível.
Permanece acessível quando essa seção está fechada. Sem efeitos selecionados,
o bloco não aparece. Esta disposição substitui a posição anterior abaixo das
famílias; os valores, a renderização e a persistência não foram alterados.

## Revisão seguinte: sônico

Substituídos os círculos por frentes de pressão curvas/descontínuas, pares de
contraste claro/escuro e ressonância visual sobre a peça. O ajuste individual
modifica alcance, espaçamento e força; permanece junto da prévia. Nenhum áudio.
Registro/manifesto sincronizados e ajuda específica traduzida. Evidências em
`_artefatos-agentes/forge-sonic/`, comandos e limites em `forge-visual-media.md`.
GIF/WebP, prévia/PNG, intensidade, zero, determinismo e regressão verificados
localmente. Sem publicação em produção.


## Refinamento restante, áudio e controles — 28/12/2026

No mesmo checkout/branch, refinados os oito efeitos ainda baseados em motivos
simples: fogo, frio, eletricidade, abjuração, ocultação, força, positiva e cura.
Som opcional local para as 14 famílias: Ativar som/Silenciar, volume geral e
resposta à intensidade individual. Não inicia sozinho; pausa/aba oculta/zero
suspendem a reprodução. Downloads continuam silenciosos. Nenhum estado sonoro
entra no contrato My D&D, nas URLs ou nos cálculos.

Corrigidos os extremos visuais dos sliders (padding herdado de modern.css) e
reduzida a indicação das etapas para “1 de 3”, com nome acessível completo.
Preservado o limite de três efeitos e a posição dos ajustes junto da prévia.
Evidências e comandos em `docs/forge-visual-media.md`, seção de refinamento;
artefatos em `_artefatos-agentes/forge-refinement/`. Não publicado em produção.


Feedback auditivo seguinte: primeira síntese de sônico abafada e fogo genérico.
Fogo e sônico passaram a usar bases originais do Sound, com carregamento local
somente ao ativar, sem filtro grave excessivo. Outras 12 famílias mantêm síntese.
Originais WAV/DAT privados preservados; assets públicos e procedência em
`dndtools/static/audio/forge/`. Validação auditiva direta indisponível nesta
sessão; medidas e ciclo funcional testados, escuta subjetiva permanece com o
usuário. Não declarar aprovação auditiva ou publicação a partir desses testes.


## Sônico: referências locais escolhidas pelo usuário

A base gerada foi substituída pelos dois MP3s fornecidos em Downloads:
`sdanezis-heavy-trailer-tension-riser-2-597120.mp3` e
`sdanezis-cinematic-high-tech-error-sound-transition-4-602385.mp3`.
Cópias intactas em `static/audio/forge/sonic-reference-v2.mp3` e
`sonic-tech-v1.mp3`; originais preservados. Escolha no próprio cartão de Sônico,
“Estilo do som”: Crescente cinematográfico / Transição tecnológica. O primeiro
é padrão; seleção vale durante a visita. Sem filtro, mudança de pitch, compressão
ou pulsação artificial nesses dois arquivos; apenas ajuste de ganho e controles.
Transição troca somente a voz sônica. Fogo e demais efeitos permanecem iguais.

Teste específico: `scripts/test_forge_sonic_reference.py`, duas referências via
argumentos, valida forma de onda/estéreo/ciclos, interface e independência da
outra voz. Regressão de áudio passou. Relatórios em
`_artefatos-agentes/forge-sonic-reference/`; detalhes em `forge-visual-media.md`.
Nenhuma publicação em produção nem nova geração de áudio nesta revisão.

Feedback seguinte: crescente muito baixo. Ganho dessa opção elevado de 0,267
para 1,2 (+13,05 dB); transição tecnológica permanece em 0,478. Dinâmica original
preservada; mistura máxima revalidada pelo teste específico.

## Fechamento local e autorização de produção — 28/12/2026

MP4 agora inclui áudio opcional AAC, validado em arquivos reais e confirmado pelo
usuário. Veneno passou a usar gotejamento original. Rodapé reorganizado e fonte
unificada por herança do tema. Esta revisão substitui as descrições históricas
acima sobre downloads silenciosos e síntese de veneno. Detalhes, comandos,
limites de quatro segundos e evidências em `docs/forge-visual-media.md`.

Usuário autorizou explicitamente a publicação após as correções. Próximos passos
obrigatórios: revisar o conjunto consolidado, CI, integração no master do remoto
`fork` (lagame/dndtools-1) e `deploy-vps.yml`. Não publicar por cópia direta.
No início deste fechamento, a branch local estava 18 commits à frente do
fork/master, sem commits atrás. Há scripts antigos não rastreados e worktrees/
stashes de outras frentes preservados; não incluir nem limpar esses arquivos.

Verificação ampliada antes da publicação: 563 testes Django executados; um teste
histórico esperava nomes de temas sem tradução. Corrigida a expectativa EN e
adicionada conferência PT-BR, sem alterar a interface. O teste corrigido passou.
My D&D: fluxo integrado de salvar/reabrir passou, com URL de 41 bytes e conteúdo
exato; a suíte PHP/browser passou em 46 verificações, incluindo isolamento e CSRF.
Dados: 33 testes do pacote e 21 testes no motor real passaram. O motor deve ser
executado no contêiner com Django; o Python global não tem essa dependência.

A revisão automática do PR #73 apontou perda do modificador de Força no dano de
shuriken. Corrigido o ramo de munição dependente de lançador, preservando os custos
por unidade das shuriken. Testes cobrem Força positiva/zero/negativa, ataque,
preço, munição de lançador e JSON exportado: 103 testes de regras/interface passaram.

O CI também revelou que os scripts de navegador da Forja usavam a porta padrão
do laboratório (8873), enquanto o Compose do runner usa 8765. O workflow agora
informa DND_TEST_BASE_URL explicitamente para toda a etapa de ferramentas.

Segunda revisão automática: upload de arte ao criar item novo falhava por formatar
PK ausente como inteiro. Nomes de arquivos de itens ainda não salvos agora usam
UUID; itens existentes mantêm seus caminhos por ID. Seis testes de arte passaram,
incluindo criação de dois itens com ambos os uploads, leitura dos bytes gravados,
nomes distintos e preservação dos caminhos ao editar. Nenhuma migração adicional.
