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


## Amostra de recorte de equipamento - 28/12/2026

Produzida somente uma amostra local: `output/ilustracoes-equipamentos/adaga.png`
(Adaga / Dagger), do Player's Handbook (Premium Edition), página impressa 120,
página 121 do PDF local. Extração nativa do xref 435 (976 x 696 pixels), com
recorte [780, 40, 925, 94], limites finais exclusivos; PNG de 145 x 54 pixels.
`manifest.json` na mesma pasta registra fonte, método, coordenadas e hash.
PNG final aberto e conferido visualmente; pixels também comparados com o recorte
da fonte decodificada em RGB. Equipamento inteiro, sem armas vizinhas ou legendas.
Amostra aguardando avaliação do usuário. Parar antes de um segundo item; nenhum
lote, importação, publicação, deploy ou commit integra esta tarefa.


## Lote PHB e continuação DMG autorizados

Concluída a extração local das oito pranchas do Livro do Jogador: 127 PNGs
(69 armas/munições, 11 armaduras, 4 escudos, 41 objetos/acessórios e 2 detalhes
ampliados na própria fonte). Todos os equipamentos padronizados usam 150 DPI
e a mesma escala gráfica de página. Manifesto preserva a adaga histórica.
Galeria local, pacote ZIP e relatório em `output/ilustracoes-equipamentos/`.
Todos os PNGs finais foram conferidos visualmente, inclusive após correções
de máscaras; hashes, dimensões, metadados DPI e ZIP relidos. Galeria verificada
em Edge/Playwright: 127 imagens carregadas, zoom conjunto 100/200%, filtros,
busca PT/EN, links e ausência de overflow da página a 390 px.

Usuário autorizou cadastrar estas artes nos próprios equipamentos do catálogo
ao terminar e prosseguir para o Livro do Mestre/Dungeon Master's Guide 3.5,
comparando os PDFs PT-BR de Downloads e EN Premium da pasta da campanha.
Cadastro/publicação ainda NÃO executados neste registro. Usar o comando
versionado `import_item_original_art`, conferir identidade/estado atual,
fontes, créditos e recibos, preservando regras e artes existentes.
Não usar cópia de código em VPS/contêiner; deploy de código segue o workflow
oficial. Fontes DMG confirmadas acessíveis: PT-BR 328 páginas e EN 322 páginas.


### Cadastro PHB concluído nesta sessão

Importadas 56 artes originais em produção pelo comando versionado
`import_item_original_art`, após dry-run e backup MySQL validado por restauração
(82 tabelas de conteúdo; 4.934 magias). Recibo local:
`output/ilustracoes-equipamentos/catalogo/phb-import-commit.json`.
Manifesto de importação SHA-256:
`de17ea83a23e8464ba33bdf1414d4b92d52abf8ae545927c1ed08db965b25ac2`.
Leitura posterior confirmou todos os hashes das imagens e preservação integral
dos campos não artísticos, relações, pré-requisitos, traduções e notas publicadas.
Mace genérica, Spear, Shield Spikes e Unarmed Strike ficaram sem associação
por ausência de ilustração própria inequívoca. Vários recortes restantes não
têm registro individual equivalente na base atual, ou são variantes/detalhes;
o mapa completo está em `catalogo/phb-mapeamento-cobertura.json`.
Nenhuma mudança de código em produção nem deploy nesta etapa.

DMG: inspeção visual do capítulo mágico EN concluída. `get_image_info(xrefs=True)`
é necessário no PDF PT-BR: `get_images(full=True)` omite imagens dentro de Forms.
Identificados 21 recursos artísticos PT-BR e 15 EN na faixa do capítulo; fontes
e provas temporárias estão em `tmp/pdfs/dmg-equipamentos-lote/`. Resolver a
identidade visual e comparar resoluções reais antes de extrair/importar o DMG.


### Escopo ampliado e correção urgente da exibição

O usuário respondeu explicitamente: "Criar também os registros que faltam",
com regras e nomes em inglês/PT-BR, além de cadastrar as artes. Ainda há
curadoria/criação de registros e extração final do DMG a concluir.
O caminho canônico de produção é https://dndtools.quest (confirmado em
ALLOWED_HOSTS/CSRF_TRUSTED_ORIGINS). Foram verificadas 112 páginas PHB EN/PT
com arte/fonte/crédito e 56 mídias públicas com hash exato; a requisição de
mídia deve usar User-Agent e Referer de navegador. Relatório em
`catalogo/phb-verificacao-http-publica-com-referer.json`.

Usuário mostrou arco curto e adaga ampliados na página. Causa confirmada:
`.item-original-image img { width: 100%; }`, no CSS de itens. O arco de
65 x 292 px chegava a 512 x 2293 px. Correção local usa width/height auto,
max-width 100%, max-height 24rem e object-fit contain. Passou 60 estados
(3 itens, EN/PT, 390/1440 px, 5 temas), mais visualizador sem upscale.
Provas: `catalogo/exibicao/candidato-validacao.json` e screenshots.

Backup antes da troca de branch: pasta privada
`%LOCALAPPDATA%/dndtools-backups/workspace/20261229-item-art-display`,
bundle e ZIP de 586 arquivos conferidos por hash. Nenhum worktree/clones
criado, nenhum stash alterado. Branch atual: `fix/item-art-native-size`.
Commit CSS: `e4c8ae5e4eea8a9ec873c356c296f6921ba37840`. PR #79 em
lagame/dndtools-1, CI run `52435574015` em andamento no último check.
A correção ainda NÃO foi implantada neste registro. Priorizar concluir
CI, revisão, integração master e deploy-vps.yml, depois verificar as páginas
públicas SEM interceptar CSS e retomar os demais cadastros/DMG.

Ponto estrutural para os novos utensílios: Item.price_gp ainda é inteiro;
preços em pp/pc não podem ser arredondados/perdidos. Necessária evolução
cuidadosa para Decimal, formulário, ordenação e exibição EN/PT, pelo fluxo
oficial. `int_with_commas` rejeita Decimal; filtros usam esse helper.
O filtro catalog_weight_pounds também remove zeros finais inteiros no EN
(10 vira 1): conferir/corrigir ao validar as novas fichas. Nada disso foi
implementado ainda; manter separado do hotfix CSS urgente.

DMG: as 17 ilustrações únicas de equipamentos têm fonte melhor no PT-BR
(21 recursos detectados, dos quais 4 são ornamentos/headers). Duas ilustrações
de cajados estavam embutidas no fundo EN xref 720. Metadados, originais de
inspeção e alinhamento em `tmp/pdfs/dmg-equipamentos-lote/`. Legendas EN
confirmadas: Elven chain; Holy avenger; Flame tongue; Potions; Ring of three
wishes; Using multiple immovable rods; Staff of earth and stone; Staff of
frost; Cloak of arachnida; Crystal ball; Helm of brilliance; Ioun stones;
Periapt of health; Robe of eyes; Scarab of protection; Book of vile darkness;
Deck of many things. Não confundir pelos desenhos com outras identidades.
PT: Manto da Aranha, Cajado de Frio, Cajado da Terra e Pedras, Pedras Iônicas,
Elmo Brilhante, Baralho das Surpresas. A maior parte desses itens ainda não
existe como registro no catálogo; não usar outro item de nome semelhante.
O importador editorial canônico `dnd.editorial_import.validated_rows /
preview_digest / publish_rows` aceita criação pelo proprietário autorizado,
valida duplicatas e registra proposta aprovada de importação direta.
Tradução usa proposta editorial e approve; investigar sem inventar revisão
independente. Não disparar notificações manuais a terceiros.

### Exibição publicada e comparação histórica concluídas (29/12)

PR #79 revisado automaticamente sem pendências, CI 52435574015 aprovado,
merge master fa5cfdd417a676b5cc054d4b43fd2f280c7fafd4. Workflow oficial
52436633596 concluído com sucesso. Verificação pública sem interceptação
confirmou CSS exato do commit e 60 estados em EN/PT, 5 temas e 2 larguras.
Relatório: output/ilustracoes-equipamentos/catalogo/exibicao/producao-validacao.json.
Arco curto preservado em 65 x 292 px; sem ampliação nem distorção.

Backups reais de produção consultados em bancos temporários isolados:
15/11/2026 tinha 2 registros PHB e nenhuma armadura; 22/12 tinha 59 e apenas
Padded Armor. Nenhum desses IDs está ausente na base atual de 60 registros.
Não há evidência de exclusão entre essas cópias; o catálogo estava incompleto.
Relatório: catalogo/phb-historico-backups.json. Não confundir a cópia SQLite
legada com backup integral da produção.

DMG final: 17 PNGs a 150 DPI, conferidos visualmente e em manifesto/ZIP,
em output/ilustracoes-equipamentos/dmg. Ainda falta criar registros ausentes,
conferir regras EN/PT e cadastrar essas artes. Próxima alteração de código:
preços decimais sem arredondamento, com migração e verificações de preservação.

### Catálogo PHB criado e novas artes vinculadas (29/12, continuação)

PR #80 (preços decimais) integrado em a4d735ac028d5d560c946bc13165bef128c32fb6;
CI runs 52439472474 e 52439466062 aprovados. Deploy oficial 52440582763
concluído com backup restaurado e verificado (82 tabelas, 4.934 magias).
Prova privada: %LOCALAPPDATA%/dndtools-backups/item-art/catalog-backup-deploy-52440582763.json.

74 registros novos PHB criados pelo importador editorial canônico, com traduções
via propostas/approve do proprietário, conforme autorização expressa do usuário.
Não houve revisão independente de conteúdo; não afirmar isso. Pacote final exato:
output/ilustracoes-equipamentos/catalogo/novos-registros/phb-publicacao-v2.json,
SHA c428b8755a044329516a958afd1629e095bd7a30858c0821c96a7c252f1d5eab.
Recibo: phb-criacao-v2-commit.json. Os 60 registros anteriores tiveram o mesmo
hash completo antes/depois, 22175d30ed7c3cfbf74756c9a6d81610137ee15a30c27f516976da3acb941ff1.
Pacote anterior/primeiro commit rejeitado por diferença de normalização de
pontuação EN (Item.save normaliza aspas/traços); transação revertida. Dry-run v2
confirmou novamente os mesmos 60 e o hash anterior antes de publicar. Preservar
recibos falhos; não reexecutar o importador sobre os 74 já criados.
Novos IDs 2240 a 2313; exemplo full-plate--2266. Total PHB agora 134.

69 novas artes importadas (68 dos novos + Shield Spikes existente 2132), pelo
comando oficial já implantado. Manifesto import-manifest-phb-new-records.json,
SHA 6a1fc6ac77029f5b59b9d08257138b01faf19fc6cb78c9b5866720d7471f41dd.
Recibo phb-novas-artes-commit.json. Somadas às 56 anteriores: 125 registros PHB
com arte original. Seis novos não têm ilustração individual no livro: Sai, Bolas,
3 variantes de escudos de madeira/aço e cravos de armadura. Não atribuir arte
inventada ou incompatível. Há duplicações gráficas legítimas (mesma arte de couro
simples/batido, besta de repetição genérica); as variantes de shuriken e lança
Pequena continuam nos arquivos sem criar registros fictícios por desenho.

PR #81 em andamento, branch feat/equipment-catalog-completeness:
- Incluir armas mundanas com propriedade weapon/melee/ranged na classificação,
  pois manoplas (Mãos) e sabre (sem slot) existiam mas ficavam fora da lista.
- Resolver novos vínculos com a Forja por nome EN exato + livro verificado,
  rejeitando duplicatas e outras identidades, sem alterar motor puro.
- Preservar sinal negativo em 'de penalidade' PT na renderização Textile.
- EXCLUIR original_image_source/original_image_source_page/original_image_credit
  de translatable_fields: adicionar arte invalidava traduções aprovadas. Os 68
  novos com arte tiveram digest derivado stale; texto, relações e payloads
  continuaram idênticos. A correção restaura automaticamente o digest anterior,
  sem reescrever traduções. Teste importa arte e verifica PT público + invalidação
  de edição real das regras. Export pós-artes registra o problema; não afirmar
  que essa validação está concluída até o deploy #81 e novo export.
Último commit local enviado: 7671d44. CI pendente. Suite completa 581 passou
antes do último teste de tradução; 38 testes focados passaram com ele.
Falha CI anterior era SimpleTestCase de integração fazendo nova consulta ORM;
classe corrigida para TestCase com banco isolado.

Scripts locais novos ainda não commitados: build_equipment_catalog_package.py,
publish_equipment_catalog.py e extratores/transportador de arte. O publicador usa
funções canônicas por manage.py shell, sem instalar código no contêiner/VPS,
valida pacote/identidades/hash de backup e preservação de registros anteriores.
Ainda concluir: deploy #81, verificação integral das 148 páginas PHB EN/PT e das
69 novas mídias, revisão visual pública e galeria DMG; curadoria/criação das 17
famílias/itens DMG, requisitos estruturados e importação das 17 artes.
Fontes/seções DMG extraídas em catalogo/novos-registros/dmg-source-sections-en.json
/pt.json. Texto PT do PDF tem OCR com números errados (0 em vez de 9, preço do
anel, carta Estrela como perícia etc.). Conferir todo o conteúdo contra EN e
imagem; não publicar OCR cru. Cota de malha élfica é MUN, não mágica.
Referências reais de talentos estão em talentos-referencias.json; Craft Wondrous
Item tem ID 483 com espaço final no nome. Magias PHB (605) e nomes PT em
magias-referencias.json. Importações aceitam IDs para evitar ambiguidades.

### Atualização de equipamentos — 29/12/2026, publicação e conferência

PR #81 implantada pelo workflow 52443859119 (merge 502fedd). Os 74 novos
registros PHB mantêm integralmente regras EN, relações e traduções PT após as
artes; todos os digests de tradução estão atuais. Conferência pública integral:
148 páginas, zero falhas; 69 novas mídias com bytes e créditos conferidos.
Antes da última correção de filtros: PHB 134 registros, 73 armas, 20 armaduras e
escudos; Shield Spikes 2132 ainda faltava na categoria, embora existisse.

DMG: 17 novos registros publicados (2314–2330), com traduções completas e 14
expressões estruturadas de criação (alternativas preservadas). Pacote exato
dmg-publicacao.json SHA cde84a237ba3ca79124101a200ec9e6fef6e0d0aa51189f02600b12d6de3d379.
Os 110 registros anteriores foram preservados integralmente (hash antes/depois
61b8747bd2e9d181918813c1835cc08f57ea993362ed106f8238931fced78a46).
17 artes importadas, conferidas publicamente por SHA e créditos, zero falhas.
Não confundir a ilustração genérica de poções com itens de efeitos identificados.
Poções: tabela 85 linhas; baralho: 22 cartas; pedras iônicas: 16 variantes.
Arte em 150 dpi, sem aumento de resolução; todas as 17 recortadas e revisadas.

PR #82 merge 020885c25c966c159a57ebea1d55cbe57af86654, CI 52446980785 e
52446975775 aprovados. Deploy oficial 52448592920 em andamento. Inclui Shield
Spikes nas armaduras, preserva quantidade do pacote de munição no caminho da
Forja, estabiliza source_digest de preços inteiros após Decimal e permite página
PT na primeira tradução. Revisão automática sem achados no primeiro commit;
adição de página revisada localmente e coberta pela CI final.
Após o deploy, publicar pacote paginas-pt-publicacao.json pelo serviço editorial
canônico, SHA 3c041909dab5dfec33aedbe879fc2c1bdab93a3473ea27a5f9da03f62585c63c,
91 registros. Preserva campos EN/relações/regras, acrescentando só payload.page
PT. Ainda não executado nesta atualização. Depois reexportar e conferir as 182
páginas EN/PT, cabeçalhos, notas pertinentes e layout público desktop/celular.
Registrar ferramentas e documentação próprias sem adicionar scripts legados de
outras frentes. Preservar os recibos imutáveis de cada publicação.


### Fechamento da publicação e verificações — equipamentos PHB/DMG

Deploy #82 concluído com sucesso: run 52448592920, SHA
020885c25c966c159a57ebea1d55cbe57af86654, backup com restauração verificada.
PHB: 73 armas, 21 armaduras/escudos/acessórios, 134 registros totais. Export e
contagem final em phb-contagem-categorias-definitiva.json.
91 páginas PT publicadas pelo serviço editorial canônico, pacote exato SHA
3c041909dab5dfec33aedbe879fc2c1bdab93a3473ea27a5f9da03f62585c63c.
Recibo paginas-pt-commit.json: hash completo de Item/relações/requisitos igual
antes/depois (6dd00fcf676543d68df3639836884e5d4fc54535bdb8a54e783f9ba1d0d8d290).
Reexport confirmou somente payload.page acrescentado e os 91 digests PT atuais.

14 notas de contexto bibliográfico EN/PT publicadas em sete registros relevantes
(manopla de segurança, frasco, lanterna coberta, algemas obra-prima, cota élfica,
anel dos três desejos e baralho). Pacote notas-contexto-publicacao.json SHA
e094b7f64079c3d34c7432cf4a87ce707d25be3de59e57661ae1b6f2d93a78ab;
recibo notas-contexto-commit.json. Fonte vinculada por digest atual; nenhuma nota
anterior alterada. Contexto da curadoria, sem atribuição de errata oficial ou
revisão independente. Novos-export-definitivo.json contém regras, pré-requisitos,
notas e páginas EN/PT completos. Verificação pública integral definitiva passou
182 páginas, zero falhas, inclusive tabelas, links, notas e referência de página.

Browser público Edge: 120 casos, seis registros, EN/PT, 1440/390, cinco temas;
zero expansão de pixels, deformação ou overflow da página. Segunda rodada após
páginas/notas também passou 120. Quatro consultas públicas da Forja confirmam
pacote Bolts (5) com cinco unidades/1 PO e escolha explícita de duas/0,4 PO nos
dois idiomas. ZIPs sem falhas CRC; os 144 PNGs padronizados têm 150 DPI, dimensões,
SHA e revisão visual conferidos, iguais aos contidos nos ZIPs.

Ferramentas/documentação finais em branch chore/equipment-curation-tooling,
base 020885c. Backup privado curation-final-before-tooling-branch.zip,
14 arquivos próprios conferidos.
Quatro stashes e todos os worktrees preexistentes preservados. Não incluir outros
scripts não rastreados, .vscode ou artefatos locais no commit. Guia reutilizável:
docs/equipment-illustrations-curation.md. Ainda finalizar revisão/CI desse pacote
de ferramentas e relatório local da entrega; não exige novo deploy da aplicação.
Conferência HTTP final das 142 associações de arte passou sem falhas: arquivos
públicos idênticos aos recortes revisados e créditos/fontes presentes. Relatório
todas-artes-http-definitivo.json. ZIPs finais PHB/DMG: SHA c194612bdd8003e0723abfb003ba0eb599b979406d9ec20d5c96bfc1b9525eb1
e a97cc66de7320f0bcefbaf17893362f9ecb079d1cebb090577f3afb30e22db57.

PR #83 preserva as ferramentas e documentação. A revisão automática apontou dois
problemas de reuso, corrigidos: timeout agora deixa recibo JSON não confirmado com
identidade e saída parcial nos quatro transportadores; extração PHB em pasta vazia
não exige a amostra adaga.png histórica. Seis testes de recuperação (inclusive os
quatro CLIs em commit simulado) e nove de integridade passaram. Novo teste de
recuperação incluído na CI. Extração real em pasta vazia produziu os mesmos 127
hashes PNG da entrega, ZIP íntegro, sem amostra histórica fictícia. Nenhuma dessas
correções alterou código da aplicação nem conteúdo já publicado.
Relatório consolidado: output/ilustracoes-equipamentos/catalogo/novos-registros/RELATORIO-FINAL.md.
Estado final de CI/merge das ferramentas será registrado no fechamento.json desse
mesmo diretório. As quatro listagens públicas PHB EN/PT contêm todos os 73/21 links
esperados; oito verificações da ampliação por clique preservam tamanho/proporção
e fechamento por Escape. Prints finais de armadura élfica e arco foram abertos.


### Rechecagem solicitada do filtro em produção — 29/12/2026

Usuário relatou zero armas ao filtrar Livro do Jogador. Rechecagem real do
formulário Edge em produção retornou 73 armas e 21 armaduras/escudos/acessórios
em EN/PT. Celular 390 px também passou. Paginação para página 2 e alteração para
5000 itens preservam o filtro; os 73/21 links pertencem ao PHB 3.5, livro ID 6.
URL completa com campos opcionais vazios gerada pelo formulário também passou.
A opção Player's Handbook 3.0 retorna zero; não presumir que foi a escolhida pelo
usuário. Link exato do caso que zerou solicitado por pergunta assíncrona, ainda
sem resposta nesta checagem. Não declarar a falha do usuário corrigida ou sua
causa identificada: não reproduzida com PHB 3.5. Nenhuma alteração no código ou
conteúdo da produção foi feita nesta rechecagem.
Evidências: output/qa-filtro-equipamentos-20261229/RELATORIO-FILTROS-PRODUCAO.md,
JSONs e screenshots no mesmo diretório. Apenas este registro local de continuidade
foi acrescentado. PR #83 anterior já integrado: 887538fb70de6c9584335ee792bf29bd4560c1a5,
CI 52450995506 e 52450990590 aprovadas; detalhe no fechamento.json anterior.

### Ampliação da auditoria de filtros — 29/12/2026

Usuário pediu investigar outros casos. Snapshot somente de leitura: 1414 itens,
154 livros no seletor, 25 com equipamentos cadastrados. Conferência de IDs por
livro/categoria/nome/preço/tipo/edição/propriedade, em EN/PT, sem editar catálogo.
Fontes e evidências em output/qa-filtro-equipamentos-20261229/ampliacao/.
Falhas reais reproduzidas:
- Seleções múltiplas de edição e propriedade se perdiam ao mudar itens por página:
  146 resultados viraram 9. QueryDict.items() retinha só o último valor por nome.
- Preço PT com vírgula invalidava o formulário e mostrava os 1414 itens sem os
  filtros. Intervalo 0,01–0,10 PO no PHB deveria mostrar oito registros.
- Intervalo invertido (10 até 1) mostrava zero sem explicar o erro de intervalo.
- Filtro explícito de bônus zero era ignorado e retornava todos os 1414 itens.

Correção na branch fix/catalog-filter-interactions: preservar todos os valores
dos campos múltiplos; localizar os limites decimais do filtro de preço; validar
ordem dos limites; distinguir zero de valor vazio nos filtros numéricos. Seis
testes novos de interação e 22 existentes focados passaram (28 no total).
Sem migração ou mudança em regras/nomes/artes/traduções dos equipamentos.
Prosseguir por PR, revisão, CI e deploy-vps.yml; depois repetir matriz pública e
interações desktop/celular. Resultado final deve ficar no relatório desse diretório.
Lacunas dos livros sem dados registradas por prioridade em docs/backlog.md, sem
atribuir a elas a falha específica do usuário nem inferir conteúdo inexistente.


Atualização da correção: valores agrupados como 1.000,00 PT e 1,000.00 EN também
são aceitos, mantendo rejeição de agrupamentos malformados e suporte ao ponto
nas URLs numéricas. Sete testes novos + 22 existentes passaram (29 focados).
CI inicial detectou mensagem gettext duplicada adicionada nesta frente; removida
para reutilizar a tradução já existente, validada por msgfmt. PR #84, revisão
automática sem achados no primeiro commit. Aguardar CI do commit final, implantar
pelo workflow oficial e executar testar_matriz.py e testar_interacoes.py no
subdiretório ampliacao das evidências. Nenhum dado editorial deve ser alterado.


### Fechamento da auditoria ampliada de filtros — 29/12/2026

PR #84 integrada, SHA 5a78f812a4481722329cd2a9ea7b3a43d98b6bc1. CI final
52647809935 e 52647804068 aprovadas; 594 testes da aplicação. Deploy oficial
52648766254 concluído com sucesso, com backup restaurado e integridade de código
verificados. Repetição em produção: 120 casos de filtros e 16 interações reais
Edge EN/PT, 1440/390, zero falhas. Busca com duas edições e duas propriedades
mantém 146 ao trocar quantidade por página; faixa 0,01–0,10 PO PHB retorna oito.
Preço agrupado por idioma, intervalo invertido e bônus zero confirmados.

Identidades, nomes publicados e campos usados nos filtros dos 1414 itens ficaram
idênticos no snapshot antes/depois; nenhum registro editorial foi publicado ou
editado nesta correção. Todos os 25 livros com algum equipamento foram incluídos
na matriz, além do PHB 3.0 vazio. Livros sem dados continuam como lacunas de
curadoria registradas no backlog; não afirmar que a fonte não contém equipamentos.
Relatório: output/qa-filtro-equipamentos-20261229/ampliacao/RELATORIO-FINAL.md.
Provas estruturadas e versões no fechamento.json desse diretório. Capturas reais
após deploy abertas e conferidas. Somente este fechamento de continuidade local
permanece sem commit; código da aplicação coincide com o master implantado.


### Curadoria autorizada de Complete Arcane / Complete Divine — em andamento

Usuário disse “prossiga” após o relatório de lacunas. Iniciada curadoria dos dois
livros, com criação dos registros faltantes EN/PT e aproveitamento das artes
originais quando identificadas. Branch feat/complete-arcane-divine-equipment,
base master 5a78f81. Backup privado continuity-before-curation.zip e bundle de
todas as refs em dndtools-backups/workspace/complete-arcane-divine-curation.
Quatro stashes e worktrees preexistentes preservados. Nenhum dado publicado ainda.

Fontes locais encontradas EN/PT para ambos. IDs de livro 55 (Complete Arcane) e
56 (Complete Divine), ambos DnD 3.5; leitura atual confirmou zero Items e Rules.
Artefatos em output/curadoria-equipamentos-complete-arcane-divine/: fontes.json
registra caminhos, SHA e páginas; textos completos, capítulos, linhas e capturas.
CA EN 207 páginas SHA 416d5035b842f2c2beb9f96482f4ed3b713e84b0cfd201eb69890c3f5223a033;
CD EN 208 páginas SHA 181dae61c4caf5d0ca2a27814f4fb8dab93eb693a338ad339da0c554350e0267;
CA PT 198 páginas SHA 6d0360d2f82d3bdc1ecc8582d636416d57f28127aabb522f683cc8bd237e22cf;
CD PT 198 páginas SHA e3aa1f0f5344dc9887ab38077b6423fe0fbb4586791dc8e23cabfcdee2e393ee.
Páginas impressas EN = PDF-1; PT = PDF-4. Capítulos de equipamento:
CA 137–150; CD 91–106. A edição PT de CD reordena alfabeticamente os registros;
nunca cruzar por posição ou presumir a mesma página da edição EN.

Erratas locais encontradas dentro de 3ECollectedErrata.ZIP e extraídas para os
artefatos: CompArcaneErrata03162005.pdf (1 p., SHA 14aa2bbc2dc65f9e3adb326305f8bcbae628fcc17e3b0578215f1a63181f4eac)
e CompDiv_Errata09102004.pdf (2 p., SHA 25ec087f369a645250ad9b860210024343f4cd87281a0aee7cf6725d660c85b4).
A CD corrige staff of hunting spirits: spirit bear/wolf -> phantom bear/wolf.
Não foi encontrada alteração de equipamento na errata CA lida. Ler integralmente.

Novos scripts próprios ainda sem commit: complete_equipment_source.py e
build_complete_equipment_package.py. O primeiro remove espaços falsos após
ligaturas somente quando comprovados pela sobreposição das caixas de glifos;
separa colunas com os mesmos limites de página enfrentada verificados. O segundo
mapeia 137 descrições-base EN/PT (68 CA + 69 CD), 274 seções encontradas. JSON
secoes-rascunho.json ainda é rascunho: exige leitura integral, correções e expansão
de variantes. Tabela 5-2 EN tem rótulos Celestia: áreas superiores PDF143 y<360 e
PDF144 y<300 são excluídas do corpo e devem ser curadas separadamente. Contextos
gerais após cada item ficam preservados em following_context, para reutilizar.

Planejamento ainda não publicado: aproximadamente 163 registros Item após
variantes (94 CA, contando 7 formas alternativas e 12 bastões de substituição de
energia: 4 tipos x 3 graus; 69 CD = 46 relíquias + 23 cajados). Conferir contagem
na versão final, sem inventar registros por ilustração. Bow of the wintermoon é
descrito em CD p.93 (preço 36.300), mas não aparece na Tabela 4-1 p.92; incluir.
As relíquias precisam preservar uso por divindade + slot divino OU True Believer,
incluindo regra geral de nível equivalente a clérigo, e os custos explícitos que
não são sempre metade do preço de mercado. Não inferir mínimo do criador do CL
impresso. Bônus +1..+5 e graus de bastões devem ter preço inequívoco por variante.

Avaliar registros de regras auxiliares (formas alternativas, magias contingentes,
grimórios com Tabela 5-1, relíquias e cajados) e propriedade Spellbook pelo serviço
editorial canônico. Não criar magia contingente como objeto físico. Publicar
suportes primeiro somente após revisão; congelar/revalidar pacote Item depois de
resolver links para os IDs reais. Modelos existentes suportam Rule e ItemProperty
via propostas/approve; importador CSV genérico pressupõe rulebook e não serve
para ItemProperty. Reutilizar recorded_run nos transportes e recibos imutáveis.
Referências atuais de produção em referencias-producao-inicial.json; refs de Feat
/Spell precisam incluir page para pré-requisitos estruturados (a primeira coleta
traz só ID/nome/livro). Item cost_to_create tem 128 caracteres e required_extra 255;
regras completas ficam em description + árvores de criação, sem abreviar dados.

Ainda fazer: conferir integralmente as fontes e metadados dos 137 textos-base,
requisitos/variantes, tabelas e errata; revisar/cortar artes em 150 DPI comum;
criar suportes/itens/traduções pelo fluxo canônico, verificar páginas completas
EN/PT, bytes/créditos, categorias, filtros e layout real. Se houver mudança de
código de aplicação, PR/CI/master/deploy-vps.yml obrigatórios. Não alegar revisão
editorial independente: curadoria e aprovação direta autorizadas pelo proprietário.

### Curadoria CA/CD — conferência concluída e publicação preparada

Lidos os 137 textos-base EN/PT, tabelas funcionais e erratas. Scripts próprios
separam 163 Items (94 CA, 69 CD), com nomes/valores por variante, requisitos ALL/ANY,
7 proteções de grimório, 46 relíquias e 33 cajados de cargas. A magia contingente
é Rule, não Item físico. Correções pontuais e seu antes/depois estão em
build_complete_equipment_package.py e conferencia-integral-rascunho.md (nome do
artefato ainda é rascunho; a leitura integral já ocorreu). As árvores preservam
rajada mística OU martelo do caos, desejo restrito OU milagre e requisitos de nível
por bônus; não inferem um mínimo do criador a partir do NC impresso.

Seis suportes bilíngues preparados: cinco Rules e ItemProperty Spellbook/Grimório.
Dry-run de produção validado, SHA 6eda667c999fcf58dce3a49b6c3c34ce7f95fb925351d55edb6b7f86f5a00635.
Dezoito magias do CD sem página possuem metadado confirmado pelos títulos e
níveis no PDF, sem mudar regras/traduções; pacote e dry-run em magias-paginas-*.json,
SHA 5772bca8933265e2af3c4026faf879ee71edc8f3b59135876ac1784d2fdbc3ae.
Nada disso foi publicado até este checkpoint. Transportes usam propostas/approve
do serviço existente, transação, conferência do estado, SHA, backup restaurado e
recibos imutáveis. Os primeiros erros de leitura das magias ficaram nos recibos
consulta-paginas-magias*.json; foram operações somente de leitura. A segunda
coleta foi concluída e exportou 18 snapshots completos.

Validação canônica local dos 6 suportes e 163 Items passou com rollback confirmado;
três referências CA tinham página apenas em produção, sendo preenchidas como
fixtures temporárias locais dentro do rollback. Não eram referências inválidas em
produção. Seis testes unitários novos de ligaturas, frações e alternativas passaram.

Arte: a hipótese inicial de 150 DPI foi descartada após medir as imagens internas.
Os PDFs EN têm arte nativa de aproximadamente 72 DPI; as versões PT variam e não
oferecem resolução uniforme maior para o conjunto. Há 32 recortes identificados
(3 CA em uso por personagem, 29 CD), todos na escala original comum de 72 DPI,
sem ampliação. extract_complete_item_art.py recompõe apenas os tiles originais,
preserva a proporção e separa trechos de ilustrações vizinhas. Não desenha partes
ausentes. Provas e ZIPs separados estão no diretório de artefatos. Conferência
visual final dos últimos retoques de Pain/espada ainda pendente neste checkpoint.

PR #85 integrado e implantado: b41db9e307c19a5388685d078f6d357f51bd7902,
CI 52662792355 e 52662816787 verdes, revisão automática sem achados, workflow
deploy-vps.yml 52664092956 concluído. Backup restaurado: 82 tabelas e 4934 magias;
log privado SHA 62c52f9be4904a56cfdfd72782a7c4eaff3de2143d8557389cc4ef0a545b3f85.
Classificação distingue Starmetal, Warlock's Scepter e Chromatic Rod pelos livros
verificados. O repositório usado para PR/CI/deploy é lagame/dndtools-1 (remote fork),
nunca o upstream dndtools/dndtools. Um push ao upstream falhou sem alterar nada.

Checkout segue feat/complete-arcane-divine-equipment, agora em b41db9e, com esta
continuidade modificada e os novos scripts próprios ainda a versionar. ZIP privado
pending-before-pr85-merge.zip confere 432 arquivos pendentes por SHA; bundle
pr85-reviewed.bundle preserva todas as refs. Stashes/worktrees antigos intactos.
Próximas etapas executáveis: versionar/revisar os transportes de suporte/páginas,
publicar os dois pacotes após prova de backup; resolver IDs reais de Rule/propriedade,
reler referências de magias após atualizar páginas, congelar pacote Item final e
publicar pelo importador canônico. Depois artes, notas/errata vinculadas ao digest
final, exportação nova, conferência integral EN/PT, filtros, bytes e layout real.
Incarnation conserva os três nomes de magia não definidos no original, com dúvida
explícita; não associar a Visage of the Deity por suposição. Aroma of Curdled Death
explica a sobreposição de 6 DV do original; não inventar uma errata oficial.

### PR #86 — preservação editorial necessária antes dos dados

PR de tooling aberto sobre 1f5d1c8, CI inicial verde. A revisão automática encontrou
action='edit' no publicador de páginas; o correto é 'correct', que respeita claims
de tradução. Corrigido, com guard_approval também no dry-run e teste de claim ativa.
Nenhum commit de dados foi executado com a ação incorreta.

O dry-run estrito v2 mostrou que ModelForm converteria campos vazios '' em NULL e
removeria espaços/quebras externos de description em Stormrage. Não aceitar essas
mudanças como efeito lateral da página. A correção em dnd/editorial.py restaura
campos de texto cujo valor submetido é equivalente ao original pela conversão do
próprio campo; edições reais e remoções intencionais continuam funcionando. O
publicador passa o payload original e confere o estado completo após aprovação.
Quatro regressões específicas passaram, incluindo preservação de texto/vazios/
relações/digest PT, alteração real, limpeza real e proteção de claim. Essa mudança
de aplicação requer novo CI/revisão/master/deploy-vps.yml antes de usar o publicador.

Baseline adicional de TODOS os 1414 Items/traduções/relações/requisitos/notas foi
capturado privadamente em catalog-guard-before.json. Digest
142113ce2f7d8d5ab258e715d73a069924dc2a4e281316d405c5394b608f072a,
IDs e hash em preservacao-inicial.json. Conferir os mesmos IDs depois da publicação.
Prova de backup pr85 já salva privadamente, mas o deploy desta correção terá prova
nova. PR86 ainda deve ser atualizado/integrado/implantado. Fontes e pacotes seguem
os mesmos; nenhum Item/Rule/ItemProperty nem metadado das 18 magias foi publicado.

### Pacote final antes da publicação — sete suportes

A lista Outros itens maravilhosos reconhecia apenas as páginas do DMG. Foi
acrescentada classificação por ItemProperty wondrous-item, com regressão que
preserva prioridade de itens vestidos e não absorve cajados de outra origem. O
pacote de suporte agora tem 5 Rules + 2 propriedades (Spellbook, Wondrous item),
total 7, e o conjunto local tem 170 novos registros com os 163 Items. O validador
local desse conjunto passou e confirmou rollback. Navegação: seis testes verdes;
editorial/preservação: 68 testes verdes. Sete testes de extração/requisitos verdes.

Na revisão expandida dos 163 nomes corrigiram-se artigos de anéis/cajados e Cítara.
Pesos explícitos preservam libras do EN e usam 0,45 kg/lb no PT, em concordância
com o cabeçalho do catálogo. Dawnstar recupera a unidade gp omitida no custo EN,
confirmada como PO no PT. Os três pré-requisitos não definidos de Incarnation
viraram condições bilíngues explícitas que exigem decisão do Mestre, sem referências
a magias fabricadas. Armas de Haste foi preservado no Casaco Escarlate: confirmado
no LdJ PT PDF114 que é o termo oficial para reach weapons, inclusive corrente e
chicote; a mudança especulativa para armas de alcance foi retirada antes de publicar.

O publicador de notas aceita contexto e errata oficial já aplicada, validada pelo
serviço canônico; usar official_erratum no Cajado dos Espíritos Caçadores depois
das artes, sempre com o digest final. As fontes podem ter URL vazia quando são
PDFs locais fornecidos, evitando inventar um link público para a errata.

ATENÇÃO: suportes-final.json / SHA6eda e o dry-run de 6 suportes são históricos e
ficaram obsoletos. Congelar novamente o pacote atual de 7 entradas, revisar e rodar
dry-run antes de commit. O pacote de 18 páginas permanece magias-paginas-final.json,
SHA5772bca8933265e2af3c4026faf879ee71edc8f3b59135876ac1784d2fdbc3ae, sem aceitar
normalização de texto/vazios como efeito lateral. Exige a função restore_unchanged_text
implantada oficialmente. Nenhuma nova escrita editorial em produção até aqui.
Depois de publicar páginas e suportes, coletar referencias-producao-v3.json novo;
assemble_complete_equipment.py aceita --references para não sobrescrever o v2.
Revisar/congelar o pacote com IDs reais e 18 links confirmados; então Items, artes,
notas, exportações novas e QA público. Não substituir o objetivo por apenas relatório.

### Publicação CA/CD e correção solicitada do tapete — 30/12/2026

PR86 integrado em 177f65460073ae539b9d6cfbaa51352491ca8abe; CI da revisão final
52669824495/52669832287 verdes. Deploy oficial 52671505802: sucesso, restauração
82 tabelas/4934 magias e integridade dos 682 arquivos. Foram publicados 5 Rules,
2 ItemProperties, 18 páginas de Spell, 163 Items EN/PT (94 CA + 69 CD), 162 conjuntos
de requisitos, 32 artes originais e 50 notas. Recibos em
output/curadoria-equipamentos-complete-arcane-divine/. Todos os 1414 Items anteriores
permaneceram idênticos ao baseline; total atual 1577. Pacote de criação exato
equipamentos-aprovados-v1.json SHA d7d5ef173f2c5947003c3a97face770d3ef93d2c621b020c4a437b75e4bafbf2.
QA publicado: 326 páginas integrais, 10 regras, 64 verificações de arte e 134 filtros
HTTP sem falhas. Edge real: 184 casos, 640 medições de imagens nos cinco temas,
EN/PT, 1440/390px, sem falhas. ZIPs e galerias separados por livro em
output/ilustracoes-equipamentos/complete-arcane e complete-divine, com escala
nativa comum de 72 dpi, sem ampliar pixels. As 3 artes CA mostram os itens em uso.

Após essa verificação, o usuário contestou a troca de 9m para 0m no Tapete de
Boas-Vindas (Item2417), afirmando que o zero é erro do arquivo original. A imagem
EN p150 de fato imprime Spd0ft e a PT p150 imprime Desl9m. Decisão editorial
solicitada: adotar 9m/30ft, documentar a divergência e não alegar errata oficial.
Pacote tapete-correcao-aprovada.json preparado; ainda não publicado nesta entrada.
Inclui EN/PT, mesmas expressões de requisitos religadas ao novo digest e revisão
das mesmas duas notas existentes. Publicador canônico novo validado localmente
com aprovação real em transação externa e rollback confirmado. Nenhum outro campo
é autorizado por esse pacote. Leitura inicial e provas visuais foram preservadas.

Branch fix/item-art-portuguese-labels contém também 4 mensagens gettext ausentes
nas legendas de arte em PT. Catálogo compilado localmente, 7 testes de arte e 7 de
extração/requisitos passaram. A base local tinha migration0032 pendente; foi aplicada
para ficar em paridade com produção, sem outras migrations pendentes. PR/deploy
seguintes devem concluir legendas e então publicar o pacote do tapete; depois
exportação nova e QA das páginas afetadas, preservação dos outros 162 novos e dos
1414 anteriores. Não tratar os pacotes originais/recibos como se já contivessem a
correção posterior do usuário. O fechamento final ainda deve registrar essa etapa.

### Fechamento confirmado — CA/CD, legendas e tapete

As pendências acima foram concluídas. PR #87 integrado em
aa211b1685c2505fb370431c480a2a81b6e5e7be; CI 52675005827/52675036206 verdes.
Deploy oficial 52675859943 concluído com restauração de 82 tabelas e 4.934 magias e integridade
de checkout/contêiner conferida. As quatro mensagens de legenda/alt de arte estão
traduzidas em PT-BR. Aplicação publicada permanece nesse SHA; documentação posterior
não requer novo deploy de aplicação.

Item 2417 foi corrigido em transação canônica: 9 m / 30 pés nos dois idiomas, mesmos
requisitos religados ao digest novo, mesmas duas notas com revisão 2. Propostas
49974(correção),49975(tradução),49976(requisitos). Pacote exato posterior
tapete-correcao-aprovada-v2.json SHA
c24ede216801ff80d15fde0eee811bfb10fa9a13569a3c9e48e78fe29f55069e;
recibo tapete-correcao-commit.json. O zero da cópia EN e os 9m da PT foram conferidos
visualmente; a escolha editorial segue o pedido do usuário e não é chamada de
errata oficial. O v1 preparado ficou histórico sem publicação. Não repetir commits.

Leitura nova após correção: equipamentos-verificacao-final-v2.json. Os outros 162
novos registros foram comparados integralmente ao estado anterior e permaneceram
idênticos. Os 1.414 anteriores também conservaram todos os campos/relações/traduções/
requisitos/notas, mesmo hash 142113ce2f7d8d5ab258e715d73a069924dc2a4e281316d405c5394b608f072a.
Todos os 1.577 IDs/nomes/preços/classificações usados nos filtros permaneceram iguais.
163 traduções frescas, 162 conjuntos de requisitos ativos, 50 notas e 32 artes. Quantidade de
notas não cresceu com a revisão do tapete.

QA final v2:326 páginas integrais EN/PT, 10 regras, 64 imagens e 134 filtros HTTP: zero falhas.
Edge inicial:184 casos e 640 medições de imagem/tema; Edge após correção:20 casos e 80
medições adicionais: zero falhas, 1440/390px, EN/PT e 5 temas. Capturas finais usam prefixo
final-item-. Os 134 filtros incluem PHB 3.5: 73 armas e 21 armaduras/escudos/acessórios.
Relatório completo: output/curadoria-equipamentos-complete-arcane-divine/RELATORIO-FINAL.md;
fechamento.json registra status published_and_verified, pacotes, fontes e provas.
CONFERENCIA-EDITORIAL.md foi atualizada para a decisão final; a anterior foi guardada
em CONFERENCIA-EDITORIAL-v1.md. Pacotes e recibos de criação anteriores são imutáveis.

Entrega de artes separada em output/ilustracoes-equipamentos/complete-arcane/ (3) e
complete-divine/ (29), com galerias, manifestos e dois ZIPs complete-*-equipamentos-72dpi.zip.
Arquivos PHB/DMG anteriores preservados. As artes utilizadas dos PDFs EN têm resolução efetiva de cerca de
72 dpi: sem ampliação artificial, proporções preservadas; três ilustrações CA mostram
uso em personagem, conforme manifesto. Sem reconstruir artes ausentes dos demais itens.

Ver docs/equipamentos-complete-arcane-divine.md para resumo permanente. Continuam
explicitamente abertas apenas as ambiguidades das fontes (Incarnation, 6 DV do aroma,
exemplo geral de Dawnstar) e oportunidades de ferramentas fora deste lote. Não
reativar a automação diária; quatro stashes e worktrees anteriores preservados.

### Continuação ativa — notas e próximos livros (não encerrar em inventário)

O usuário pediu a divergência do tapete nas Notas dos Especialistas e mandou
prosseguir sem parar de novo, seguindo o método acordado. A explicação saiu do
corpo de regras do Item 2417 e ficou nas mesmas notas 783/784, revisão 3, EN/PT.
Deslocamento 9 m / 30 pés mantido; mesmos requisitos ativos. Pacote
output/curadoria-equipamentos-proxima-etapa-20261230/nota-tapete/pacote-revisado.json,
SHA 0d9a854d7cba4014c3a24a9aaa6290f2f7faea08f3f8c6dfe19ffbaa98e9280d.
Recibo commit.json: propostas 49977/49978/49979; digest final
9881c31d913f9da3b7ebb3b9c160f8f214cd5aa44f2b23632b1509dd2e0c859d.
Exportação nova, comparação completa EN/PT e quatro casos de navegador reais
passaram: nota única por idioma, detalhes/fontes acessíveis, nenhum aviso de digest
obsoleto, sem explicação editorial duplicada em item-rules. Essa publicação usou o
publicador canônico já revisado/integrado no PR87 e a prova de backup restaurado do
deploy87; nenhuma troca de código de aplicação ou deploy por cópia.

Próximo lote anunciado e em execução: Complete Adventurer (Rulebook54, zero Items)
e Complete Warrior (Rulebook61, apenas Maul2118 e Scourge2130). Branch canônica
feat/adventurer-warrior-equipment sobre 1e205f3; nenhum novo projeto/worktree.
Quatro stashes e worktrees antigos preservados; backup privado da nova rodada em
LOCALAPPDATA/dndtools-backups/workspace/adventurer-warrior-curation: bundle --all
verificado e ZIP dos 420 arquivos pendentes, com hashes/CRC verificados.

Fontes EN/PT encontradas na biblioteca local, hash em
output/curadoria-equipamentos-proxima-etapa-20261230/fontes.json. EN impressa=PDF-1;
PT=PDF-4, mas o conteúdo PT se redistribui e reordena alfabeticamente: não casar
entradas só pela página/posição. Guerreiro: magia/materiais EN133–137, exóticas
EN154–158; PT magia começa134 e materiais137. Estender leitura PT até160 para fim
das armas/regras improvisadas. Aventureiro: capítulo de equipamento115–136.
Linhas limpas por colunas e capítulos EN/PT já extraídos. CW magia EN/PT e armas EN
foram lidos; CAdv EN118–124 foi lido com pequena truncagem em p120, que deve ser
conferida antes do fechamento. Não declarar os demais trechos revisados ainda.

Erratas oficiais locais extraídas do 3ECollectedErrata.ZIP: Warrior08012005 sem
correção de equipamento; Adventurer08022005 exige bônus de esquiva +1 (não +2) na
Broadblade Short Sword p117. Aplicar como official_erratum com antes/depois e fonte.
Há 19 entradas na tabela de armas CW (inclui dardos em lote10) e 26 descrições-base
de magia/material; Explosive precisa variantes corpo a corpo +2 e distância +3.
Confirmar todos os totais antes de publicar. Tabelas de material precisam ir no
corpo dos respectivos registros; preço de acréscimo não é preço de peça inteira.

Referências atuais estão em referencias-producao-iniciais.json e recibo v2; a
primeira leitura falhou somente por supor slug em RuleCondition (não tem esse
campo), sem qualquer escrita. Referências incluem 78 magias originais dos dois
livros, 1577 identidades, duas traduções/estados existentes, condições e taxonomias.
Maul/Scourge EN estão corretos e sem arte; PT usa traduções curtas. Preservar IDs,
preços, pesos e vínculos. Se acrescentar tabela de estatísticas/tradução conforme
livro, revisar os estados completos e corrigir pelos serviços canônicos.

Pendências concretas: inventário completo CAdv (inclui 8 poções/óleos, 52 pergaminhos
arcanos, 32 divinos e 13 varinhas, além das descrições individuais). Catalogar esses
itens exige conferir as magias originais e componentes antes de derivar NC/preços.
O catálogo aponta componente de 1000PO para Hindsight e poção de cat's grace para
Nightstalker's Transformation; tabela131 lista só3825 e1125. Conferir nos PDFs e
nas regras de criação do DMG antes de decidir preços finais/notas. Tabela CW136 de
prata do Pandemônio imprime furacão75–154mph e tornado175–300: conferir DMG95 antes
de resolver a lacuna. Não inventar errata oficial. Cowering existe como condição7,
PT “Encolhido de medo”, diferente de frightened; aplicar na prata com nota de fonte.

Tooling a generalizar: Requirements.make ainda escolhe55/56 pelo nome do livro;
usar rulebook_id explícito para54/61, mantendo compatibilidade. Publicador de apoios
e de páginas de magia têm escopos55/56 e56 fixos: precisam pacote com escopo explícito
e conferido contra as identidades dos livros, testes e CI. Materiais novos CW não
entram na categoria atual por slug; criar propriedade Material especial e ampliar
o predicado tipado sem mudar os registros antigos, com teste de navegação e deploy
oficial. Publish_item_source_correction pressupõe requisitos existentes; para os
dois MUN antigos, suportar ausência de requisitos/notas explicitamente e validar
o fluxo local completo com rollback. Não criar requisitos de criação a partir de
talentos de uso/proficiência de arma.

Continuar até curadoria, revisão, CI/master/deploy necessário, registros completos
EN/PT, artes nativas separadas, notas, exportação nova e QA público. Intercalar
novos rascunhos e fechamento das pendências anteriores; não parar em plano/contagem.

Avanço 30/12: tooling generalizado para escopo explícito54/61, materiais tipados,
ativações por conclusão/gatilho e correção de MUN sem requisitos/notas. Teste real
com rollback revelou NULL de FileField sendo convertido em string vazia pelo
salvamento canônico: corrigido preservando campos de mídia excluídos do formulário.
609 testes Django e8 de extração/requisitos passaram. Componente consumido agora
tem folha `component` com custo integral validado; calculadora separa a base antes
de XP/dias. Conferido no DMG238/287: componente fornecido ao criar o pergaminho,
não novamente ao usá-lo. Hindsight custa4825 (base3825+1000) e Nightstalker1425
(base1125+poção300). Fontes nativas confirmadas; publicar com nota de cálculo,
sem afirmar errata oficial específica. Código ainda precisa CI/master/deploy.

135 bases EN/PT identificadas nos dois livros,270 seções extraídas em
secoes-extraidas.json. Inventário ainda em curadoria, não publicado. Leitura
CAdv EN/PT115–136 concluída; tabelas e correções individuais em preparação.
PHBPT161PDF confirma que Imobilização é o nome oficial da manobra trip: preservar,
não confundir com pinned. CAdvPT incorpora+1 do Gládio, mas omite tipo esquiva;
adaga dentada omite condição ataque furtivo, dente troca ingerido por ferimento,
Pele da Fera troca penalidade de armadura por falha arcana, Amigo dos Gatunos
converte1oz em0,5kg, e Musa troca15 graduações de uso por10 (criação continua10).
Registrar correções nas notas, não duplicar discussão editorial no corpo das regras.

Rodada Guerreiro/Aventureiro: PR89 integrado f45c8f245c2eb044ccbe2ee88e7a88a2ef616109,
CI52692064613/52692070608 e master52692934618 aprovados; deploy52693850479 concluído,
backup restaurado82 tabelas/4934 magias. Prova privada em
LOCALAPPDATA/dndtools-backups/workspace/adventurer-warrior-curation/backup-proof-pr89.json.
Publicados apoios7: Rules61–64, ItemProperty11, ItemActivationType18–19. Páginas70
magias do livro54 preenchidas sem mudar textos, relações/traduções. Recibos
suportes-commit.json e paginas-commit.json no OUT canônico desta rodada.

Branch atual feat/warrior-adventurer-catalog-curation sobre f45c8f2. Os quatro
stashes/worktrees antigos foram reconferidos e preservados. Backup adicional206
arquivos próprios antes da troca em curation-draft-before-content-branch.zip,
SHA3b174495b1910a329d13d63332a55e2664ddae2f61460e32e89848217e4f6871.
Builders versionáveis preparados:135 bases EN/PT,245 variantes,243 novas44CW+199CAv,
2 complementos para IDs2118/2130. Canonical local243 passou com rollback; Combat
Casting fica na AST, não no campo legado filtrado required_feats. Onze testes fonte
passaram. Equipamentos novos ainda NÃO publicados neste ponto.

Artes:49 PNG separados72dpi,47 associações identificadas e2 cápsulas genéricas
sem reagente confirmado. Não vincular as genéricas a tipos específicos. Vial/Frasco
usa raster PT400×662 reduzido à escala EN, conferido visualmente; o raster inglês
174×288 é inferior e sua extração crua inverte a aparência por Decode do PDF.
Recortes incluem polígonos para excluir vizinhos, sem reconstrução. Revisão das
49 prévias concluída; arte de Beastskin é a ilustração de uso completo da p128.
Manifesto/ZIP por livro no OUT/artes, ainda sem associação em produção.

Continuar execução: revisão congelada dos pacotes, CI/integração dos builders,
publicar243 itens pelos serviços canônicos, complementar2 antigos preservando IDs,
associar47 artes, publicar notas EN/PT (inclui errata do Gládio e custos calculados),
exportação nova e QA integral HTTP/filtros/browser desktop/mobile/temas. Não encerrar
em inventário. Baseline1575 itens fora de2118/2130 no catalogo-preservacao-inicial.json:
de5e5157a4866f00dc827ad8659ce67edf3459a0a8ecfa3004345fc96174bee9.

Avanço posterior: PR90 integrado e0c192c (CI52697433940/52697439097 verdes;
head5e88eca41ba808904c0c1297a133dceed4a905ae). Sem mudança na árvore app frente a
f45c8f2, então sem deploy desnecessário dessa rodada de scripts/docs. Itens44CW e
199CAv publicados (recibos equipamentos-*-commit.json), requisitos172 ativos.
Maul2118/Scourge2130 complementados por pacotes v2, propostas50554–50557. Tentativas
v1 falharam na assertiva após a normalização canônica dos travessões: leitura nova
complementos-reconciliacao.json provou rollback integral e0 propostas persistidas.
Pacotes v2 e revisão próprios, sem sobrescrever recibos antigos. Não repetir v1.
48 vínculos de47 artes identificadas publicados;2 cápsulas genéricas continuam
somente na entrega, sem identidade de reagente. Manifesto/hash
bdcca69dbbd1f136588b7b9a98bb0f931bc713d0e858e159bb8ffb0994c72772.

Falha nova reproduzida em produção: filtro armas/CW20, correto22. Só IDs2524/2536
faltam: armas que também são escudos, excluídas pela categoria principal. Alteração
category_items para predicates diretos apenas armas/armaduras, preservando breadcrumb.
14 testes Django focados e11 fonte passaram. Branch atual fix/hybrid-equipment-filters
sobre e0c192c; bundle --all refs-before-hybrid-filter-fix.bundle privado verificado,
4 stashes/worktrees antigos preservados. CI/master/deploy ainda a executar.

Publicador de complementos ganhou preflight da normalização, para dry-run pegar a
divergência antes de propor/salvar. Novo publish_equipment_metadata.py permite só
body_slot EN e name PT, guarda estado integral, relações/requisitos e traduções.
Pacote metadados-revisados.json3 entradas:2130 nomePTFlagelo(açoite);2604/2616 slot14
throat por DMG214. Local real3 passou com rollback; NÃO publicar antes do código
ser integrado/implantado. As66 notas EN/PT estão em notas-conteudo-revisado.json,
ainda precisam bind ao export novo e publicação. Seguir até exportação/QA completo,
filtros22CW12CAv73PHB e21armadurasPHB; arquivos 49PNG72dpi e2ZIP já no OUT.

Acabamentos de fonte: pacote acabamentos-revisados.json29 registros substitui o
rascunho metadados-revisados.json3. Acrescenta Proficiência por registro nas24
armas/munições (cabeçalho da tabela original; dardos seguem a zarabatana), corrige
PTDerrubada “disparo”→“ataque à distância” e duas variantes Explosiva “será”→“possa”
afetar usuário conforme área/distância, mais slots dos2 broches e nomePTFlagelo.
Produtores/normalização não regeneraram os pacotes históricos já publicados.
Local29 REAL passou, com rollback, regras completas, mídia, relações e rawAST
preservados. Publicador agora permite description controlado, só ENsemAST; sehá
AST exige publicador completo de correção/revinculação. Fonte coletiva pública
continua intacta; nada desses29 foi publicado neste ponto. O primeiro teste local
falhou apenas por fixture sem propriedade10; o segundo pegou coerção FKstr→int,
corrigida antes de qualquer escrita em produção. Teste final29 passou.

Notas agora72/36registros: notas-conteudo-revisado-v3.json é o texto final, incluindo
Derrubada/Explosiva. Não usar os rascunhos66/v1 ou72/v2 anteriores. Fazer bind SÓ
APÓS acabamentos29 ao export novo para os digests corretos. Tudo ainda pendente
do CI/master/deploy91 e da publicação/QA; continuar sem encerrar em status parcial.


### Publicação final Guerreiro/Aventureiro — 30/12/2026

PR91 integrada em1ceda086d17c9a12b031c77ccd0a6d45acb2029e. CI52706214568
verde,611 testes Django e navegador; deploy oficial52707048983 concluído.
Integridade de código e backup restaurado de82 tabelas/4934 magias verificados;
prova privada backup-proof-pr91.json e log preservados.

Acabamentos29 publicados com preservação integral (acabamentos-commit.json).
O hash pré-transporte detectou somente LF→CRLF após checkout do master; código
normalizado idêntico ao blob revisado0166d60, sem pedido de commit enviado.
Revisão v4 congela os bytes atuais. O export pos-acabamentos foi lido antes
dessa publicação; usar pos-acabamentos-v2 ou final. As72 notas finais v3 foram
vinculadas ao export posterior correto e publicadas em36 registros, recibo
notas-commit-v3.json. Não reaplicar pacotes antigos66/v1/72v2/metadados3.

Export final:245 registros do lote,245 traduções atuais,172 árvores ativas,72
notas,4 regras auxiliares e catálogo1820. Verificação exata das243 criações com
os pacotes +29 atualizações passou;72 notas e70 alterações somente de página
das magias conferidas. Preservação integral dos1575 registros anteriores fora
das duas armas planejadas passou, com o mesmo SHAde5e5157a4866f00dc827ad8659ce67edf3459a0a8ecfa3004345fc96174bee9.

Entrega em output/ilustracoes-equipamentos/complete-warrior e complete-adventurer,
com49 PNG72dpi, manifestos, CSV de fontes/créditos e ZIPs por livro. Dois diagramas
genéricos continuam sem vínculo de substância. Artes públicas:96 verificações
EN/PT de bytes/proveniência passaram. Regras:8 páginas completas passaram.
Calculadora:8 cenários reais EN/PT desktop/mobile e ajustes manuais passaram.
QA HTTP integral 490 páginas e 200 filtros passou sem falhas. Relatórios de Edge
em qa-browser.json e qa-notas-expandidas.json, com os cinco temas, notas abertas
e os dois exemplos originais do usuário. Consolidação em RELATORIO-FINAL.md no OUT.
Preservar essa rodada e consultar os arquivos finais, em vez de reabrir rascunhos.


### Continuação autorizada: artes complementares e cadastros/traduções

Usuário pediu “gera no mesmo padrão do livro do jogador e do MIC” e confirmou
“Os dois” à distinção imagens versus cadastros/traduções. Não produzir novos ZIPs.
Branch feat/equipment-complementary-art no checkout canônico; refs-before-complementary-art.bundle
privado verificado, nove worktrees e quatro stashes anteriores preservados.

OUT: output/curadoria-equipamentos-complementos-20261230. Inventário inicial real
1192 registros: PHB134, DMG127, MIC931. Todos têm PT publicado, mas não presumir
integralidade/correção sem fonte. PHB tem125 imagens originais e nove registros
sem imagem:2115 Maça,2139 Lança,2144 Ataque Desarmado,2250 Sai,2255 Boleadeira,
2269 Escudo leve madeira,2270 Escudo leve aço,2271 Escudo pesado madeira,2274
Cravos de armadura. Oito PNG gerados, separados em artes-geradas, todos1254×1254
RGB sem reamostragem. Revisão visual feita nas respostas do image_gen. Sai foi
bloqueada na saída pelo gerador: request68c66c7a-6152-4400-82f9-b59a51c26946,
moderation_blocked/illicit; tentativa única, falha registrada. Não contornar
a moderação. Fonte local Arms and Equipment Guide PDF10/impresso9 tem sai
explicitamente legendada e sem sobreposição; referência renderizada no OUT.
Pode-se extrair a arte original, com crédito da fonte real e regras PHB preservadas.

Código local em andamento: image_provenance/image_credit não editáveis, excluídos
do digest de tradução, migração0033; template/CSS mostra arte complementar com
rótulo IA, mantém originais. Novo importador strict/atômico de PNG e publicador
complementar. Onze testes focados passaram, incluindo rollback de arquivos,
preservação de regras/digests/tradução/original e rótulo EN/PT. makemigrations
--check sem diferenças. MO compilado pelo msgfmt via stdin/stdout Docker e escrito
no host, pois o bind do código local é somente leitura. Nada disso foi ainda
commitado/implantado, nem artes importadas em produção. Não encerrar nesta etapa.

Comparação preliminar de comprimento marcou12 MIC:729,793,888,940,941,1057,1164,
1333,1343,1348,1372,1379. Não concluir erro apenas pelo tamanho. Leitura revelou
erros reais no inglês: Scourge of Pain729 tem descrição de Ruby Blade e metadados
ausentes; Vest of Free Movement1348 tem descrição de Bracers of Blinding Strike.
Alguns PT estão corretos porém sem descrição física/lore. Todos esses12 sem AST
e sem notas. Conferir PDF por três colunas; get_text(sort=True) mistura colunas
e NÃO serve como fonte linear. MIC usa Pterra13.86 para títulos e Celestia para
texto. P59 segue da coluna esquerda para o topo da coluna central. P75 segue o
mesmo fluxo. Dados brutos em mic-paginas-conferencia-v2.json, mas o texto aí é
sort=True e precisa reorganização. mic-traducoes-para-conferencia.md mostra
EN/PT anteriores. Corrigir só após leitura, preservar IDs/nomes/URLs, revisar
metadados e requisitos e publicar pelos serviços canônicos com pacote exato.

Ainda executar: extrair sai original; manifesto de prompts/imagens geradas;
validação local dos oito PNG reais; CI/revisão/master/deploy oficial do novo
código antes de importar; completar cadastros que faltam (PHB loja/DMG sem
ilustração) e correções EN/PT verificadas, usando o padrão PHB/MIC. Novos dados
não devem duplicar os1192 registros nem outros livros já publicados. Conferir
source digests e cobertura real, guardar antes/depois, notas e teste público
integral/desktop/celular/cinco temas. O pacote anterior da PR92 continua concluído.


Avanço da continuação (31/12/2026): PR93 integrada em
fd38018200f41822de6be0e8aee660db14974234, após c56deed+d47ec67. O primeiro CI
falhou porque o teste da migração0032 consultava Item atual com colunas0033;
d47ec67 passou a consultar o modelo histórico correto e restaurar leaf_nodes.
19 testes locais e615 Django no CI passaram; CI master52893533904 verde.
Deploy oficial52894699110 concluído; prova backup-proof-pr93.json privada,
82 tabelas e4934 magias restauradas/verificadas. Backup de466 arquivos de
trabalho/artefatos em tar.gz privado e refs-before-merge-pr93.bundle verificados.

AS NOVE ARTES JÁ FORAM PUBLICADAS: artes-complementares-commit.json8 e
artes-sai-original-commit.json1. Sai final ORIGINAL de OA73/PDF75 é a v3,236×94
PNG150dpi, com máscaras só fora da figura; v1 cortava o cabo e v2 tinha fragmento
de vizinha no canto, ambas descartadas da publicação. Sai NÃO gerada por IA.
Oito geradas1254×1254 em image, com crédito e image_provenance=generated,
originais preservados. Prompts exatos públicos em prompts-artes-geradas.json.
Validação local das oito reais passou em composerun com bind de dados ro e
rollback total: validacao-artes-reais-local-v2.json. A primeira falha local foi
apenas caminho /app/output não montado; nada foi alterado.

QA público das artes:18 páginas integrais,18 bytes/créditos e36 Edge/180 medições
nos cinco temas, EN/PT desktop/celular, tudo0falhas. Exportador serializa FieldFile
None como string vazia: comparar .values() RAW antes/depois, não confundir isso
com alteração no banco. QA inicialmente esbarrou nessa diferença e depois num
status inexistente; corrigido verificador, raw real confirmou preservação integral
de regras/traduções/notas. Arquivos qa-artes-*.json e artes-estado-final-raw.json.

MIC: fonte12 em mic-doze-fontes-ordenadas-v3.md / mic-doze-secoes-conferencia-v3.json,
extraídas pelo novo scripts/extract_mic_equipment_sections.py (ainda não commitado).
Nativo3col, Celestia e Pterra13.86; printed index=PDF-1. Corrigidos preço com
'Pr ice' e título recuado x369.59998; delimitar por QUALQUER título Pterra, pois
coleção Garb of the Hunting Cat não pode entrar na descrição do Vest. Os v1/v2
intermediários são históricos e não devem publicar conteúdo. Script termina745
títulos, mas isso NÃO comprova auditoria de745 itens. Três regressões novas em
test_complete_equipment_source.py;14 testes de fonte passaram sem dependênciafitz
no CI. Referências completas em referencias-curadoria-v2.json e nomes-pt-referencias.json.
Q iexact/lower do primeiro snapshot não encontrou nomes com caixa/apóstrofo/
espaço final; usar normalização Python e IDs reais. Todos os spells/feat/power
necessários existem: Dragonsight4418/SC86p73; Grip of Iron SupplementalEntry88/
XPH65p111; Craft Wondrous Item483 com espaço final; CraftArms462; TinyHut2628
(o link PT antigo de Daern apontava2678ERRADO).

Nova branch atual fix/mic-equipment-source-classification sobre fd380182.
Código local ainda NÃO commitado: categoriasMIC por seções verificadas
(armaduras16–23+WrappedTower/ZombieHideArmor24; armasMAG46–63+GauntletsDestruction
p192). Gauntlets também permanece em worn. ZombieHide não é augmentcrystal.
Baseline real mic-categorias-antes.json:Armor1,Weapons10,Worn401,Augments28.
Esperado na revisão de IDs:Armor26,Weapons67,Worn384,Augments27. Sem alterar
body_slot, regras ou IDs. Dez testes de navegação passaram.

Também local: rótulo do editor de component neutro 'Componente pago integralmente',
docstring/docs incluem partes-base incorporadas além de materiais consumidos.
Não houve mudança no formato AST nem na matemática. Teste de peças-base fonte
MIC:Scourge26320/320=>13320GP1040XP26dias; Gauntlets6610/610=>3610GP240XP6dias.
44 testes navegação/tools/requirements passaram. PO/MO compilados no host via
msgfmt stdin/out. Esses componentes-base precisam entrar na AST revisada dos
doís itens, para a calculadora separar o valor integral sem confundi-lo com magia.

AINDA FALTA: completar/publicar curadoria12MIC, criar registros faltantes PHBloja/
DMGitens sem ilustração conforme escopo autorizado, validar capítulos e campos
inteiros em EN/PT, dar fontes/notas quando pertinentes e verificar produção.
Não declarar traduções inexistentes:1192 referências já têm PT, mas vários textos
estão incompletos ou incorretos. Casos MIC graves:729 EnglishRubyBlade e preço/
CL ausentes (correto26320CL9);888 DragonEye preço correto55000 (antes2000);940
TitanGrip14000CL9(antes3000CL3);941 Uldra3100CL5(antes3000CL3);1348 Vest12000CL7
(antes5000CL12, descrição deBracers).1379PTomitia regra smite;1164PTcots='cotas'
e link errado;1057PTReflex é resistência, não perícia. Preservar nomes/IDs/URLs.
Todos12 sem AST/notas antes; criar árvores completas com feat/spell/power e
condições de posse de peça do conjunto. Corpo visual/lore ainda precisa PTintegral.
Source slots/auras/activations em referencias-curadoria.json. Novo publicador
canônico de correções de metadados/textos/AST ainda precisa ser preparado,
validado localmente e versionado; não copiar código para contêiner de produção.


### 31/12/2026 — MIC corrigido e primeiro complemento da loja publicado

PR #94 integrado como 8ff51ed15cc193bf99879b03d3fecb758b316266 (commits
7cbb546/cdedcfe). CI de ambos os eventos 52900077730/52900083797 e master
52901043515 aprovados. Deploy OFICIAL 52901828977 concluído; integridade e
backup restaurado 82 tabelas/4934 magias comprovados em backup-proof-pr94.json
privado. Branch local agora master nesse SHA. Não limpar 9 worktrees, 4 stashes,
.vscode ou scripts antigos. Antes da integração: bundle refs-before-merge-pr94 e
workspace-before-merge-pr94.tar.gz privados com 520 arquivos/hashes conferidos.
Não são arquivos de entrega; nenhum ZIP novo foi gerado para o usuário.

Código publicado: categorias MIC por seções nativas verificadas, gauntlets também
em vestíveis; rótulo de componentes pagos integralmente; extrator por 3 colunas;
publicador canônico de correções completas com dry-run pela mesma aprovação e
rollback; exportação/verificação pública inclui aparência, custo e cartão inteiro
de estatísticas. Testes locais: 44 Django +14 fontes +10 verificador; o CI completo
aprovou. Ensaio local REAL das 12 correções passou com rollback integral no estado
obsoleto/referência errada do último item e aplicação integral, sem persistir
fixtures. Recibos mic-doze-validacao-local-*.json. Falhas iniciais do laboratório
foram somente falta de activation16 no banco local e aura_dc obrigatório na
tradução; corrigidas antes da publicação, relatórios históricos preservados.

Dados MIC12 JÁ PUBLICADOS: mic-doze-pacote-v4.json,
SHA a9defe181d34ab72958b3f51e773202288fc18dfba0d76f3e72da7525b7212a8;
mic-doze-commit.json. Fonte, aparência, lore, metadados, EN/PT e 12 árvores ativas.
5 condições agora identificam o conjunto pelo nome. Scourge26320CL9, DragonEye
55000, Titan14000CL9, Uldra3100CL5, Vest12000CL7/Torso; corrigidos custos/pesos/
magias, cots, Reflex saves, regra smite, e descrições de itens vizinhos. Componentes
base320/610 para Scourge/Gauntlets já entram na calculadora. V4 é o pacote final;
v1/v2/v3 são históricos. Nenhum parecer independente foi alegado.
Nota de contexto bilíngue sobre os dois nomes da fonte para Vest1348 publicada:
mic-nota-nome-vest-commit.json2. Não é errata oficial; o texto do livro usa
'Vest of Free Movement' no título e 'vest of freedom' no corpo. As notas antigas
sobre o zero do tapete continuam preservadas.

Loja PHB: 9 NOVOS registros bilíngues publicados com 9 artes nativas geradas
1254×1254 separadas:2737Mochila,2738Barril,2739Cesto,2740Saco de dormir,2741Sino,
2742Cobertor,2743Garrafa,2744Balde,2745Vela. phb-loja-lote01-commit.json e
phb-loja-artes-lote01-commit.json. Pacote source5d196ea66eb396a7b53928699726c9da43a37150911afe271b18c9fd8b9be3b6;
art manifest4e25d3ca094403b04c89ca24ec1d58dd18edb2b3e57f1a49d335263c5da7b185.
Importação local REAL dos9 passou com rollback e preservação dos existentes.
Preço/peso lidos também visualmente em referencias/phb-128-tabela.png; vela usa
iluminação precária; mochila/cobertor/bedroll incluem peso1/4 para Pequenos,
mochila também capacidade1/4. Pesos com travessão continuam None. Créditos IA
explícitos; artes originais intactas. Publicador fica em scripts, dados enviados
somente aos serviços canônicos, sem cópia de código para contêiner.

QA confirmado:156 páginas de filtros EN/PT,13 categorias,3 livros, com/sem faixa
1000–5000PO:0falhas. MIC Armor26/Weapons67/Worn384/Augments27, IDs exatos da
revisão; PHB Weapons73/Armor21. qa-filtros-publicos-pr94.json. O primeiro recibo
read-only retornou ARRAY válido rc0 e o decodificador espera objeto: recuperação
explícita do stdout imutável em filtros-referencias-pr94-reconciliacao.json, sem
repetir a operação; código novo envolve queries num objeto.
42 páginas completas +9 arquivos de arte:0falhas (qa-mic-loja-integral.json).
Exportação final fresca21, todas traduções atuais/12ASTs ativas em mic-loja-final.json.
Preservação bruta:1820=>1829;1808 registros intactos, somente12 correções revisadas
e9 criações; itens, todas traduções, árvores, notas e todas relações M2M. Prova
qa-preservacao-apos-lote01.json. Edge/84páginas/5temas está em execução: sessão63437;
coletar resultado antes de declarar concluído. Script qa_mic_loja_browser.py.

AINDA NÃO TERMINOU O PEDIDO: seguir criando os equipamentos restantes e as artes,
e completar DMG sem ilustração. Levantamento PHB da loja em
preparar_inventario_loja_phb.py / phb-loja-inventario-rascunho-v2.json contém96linhas,
inclui Tindertwig2163 já existente;9 acima também já existem agora. Acrescentados
Block and tackle e Pick, miner's após revisão VISUAL da tabela; não constavam do
primeiro rascunho94. Ainda faltam considerar2 variantes de barding (preço/peso
por multiplicador, nunca zero inventado). Atualizar identidades antes do próximo
pacote para não recriar os9 novos. Corrigidos aliases de transporte:Cart=Charrete,
Wagon=Carroça,Keelboat=Barco de quilha,Longship=Navio longo,SailingShip=Veleiro.
PTkeys com NBSP normalizadas. Chain não tem heading PT extraído: traduzir a fonte
EN verificada. Warship EN absorve introdução dos serviços; Veleiro PT idem; cortar
só esse parágrafo alheio no derivado, preservando fontes brutas. Sela exótica deve
incluir as regras do estilo normal correspondente. Barding requer tabela de
velocidades e regras gerais completas. Everburning Torch é magia aplicada por
conjuração (Continual Flame), não receita de Craft Wondrous: resolver calculadora
sem sugerir fórmula inadequada; não improvisar pré-requisito de talento.

Artes loja totais15 geradas/salvas individualmente, mesma resolução nativa, sem
resampling. Lotes01–03 (9) já publicados; lote04Lona/Giz/Baú e lote05Lenha/Anzol/
Rede de pesca (6) só locais, ainda precisam CADASTROS e publicação. Todos15
foram vistos individualmente e estão coerentes. Prompts completos públicos
prompts-loja-loteNN.json, recibos geracao-loja-loteNN-recibo.json (lote01 só prompt
+manifest porque foi a primeira execução). PNGs artes-geradas-loja/. Helper
salvar_artes_loja.py NN copia bytes nativos e recusa overwrite/dimensões distintas.
Não usar CLI/modelos alternativos; geração built-in image_gen, um objeto por chamada.
Não parar arbitrariamente nem encerrar só com plano; usuário pediu OS DOIS.


Atualização posterior de31/12: Edge do conjunto MIC12+loja9 CONCLUÍDO:84páginas,
420medições/5temas,0falhas; qa-mic-loja-browser.json. Screenshots reais abertos
(mochila390 e Vest1348desktop): imagens proporcionais, dados/árvore/notas corretos.
Spear2139 PT conhecido também foi corrigido e publicado pelo publicador canônico:
firmar a lança com ação preparada contra investida, sem confundir com arremesso.
EN/arte/ID/metadata intactos; spear-correcao-pt-commit.json,2páginas públicas0falhas.
Propostas50701/50702. SHA27002bddf40ad0b5a98e9d70c638de0c37151e0f8a4b94a2d429d8ebfa55cb8f.
O próximo guard global deve permitir13correções antigas (MIC12+Spear), não só12.

Loja lote02 PUBLICADO+ARTES+QA:6novos2746Lona,2747Giz,2748Baú,2749Lenha,
2750Anzol,2751Rede de pesca. Pacote809e1ef6f3217f4d3433308e9c6c4b4187eb9db8bc9f20e8569bbb8e51a37173;
artmanifestc3bf321b277b18f8d36904c84a5b907e649e8368b31d333ff50f1cb27a9fe0aa.
12páginas/12bytes+créditos e24Edge/120temas,0falhas.
Lote03 PUBLICADO+ARTES+QA:3novos Corrente(3m),Pederneira e isqueiro,Martelo.
Pacote470222407739831c203cbcf69b42eb9df8221892dd715da553a804246506af18;
artmanifest209fe03b7b97acd8c002cc1852fb63260c0e92ab0958a48a61b6c4bee9e8d0c0.
6páginas/6bytes+créditos e12Edge/60temas,0falhas.
Lote04 PUBLICADO+ARTES+QA:4fechaduras(VerySimple/Average/Good/Amazing) com
CD20/25/30/40 e20/40/80/150PO, caneca/2PC1lb ejarra/2PC5lb. Pacotebfe71ce887b983f19e68754cd96f5a261db2ba75308a1e01324f264bd2e4e46a;
artmanifeste120c7415d52f6c71cf169f8130ccc63199760d83d58c3e4820e9a6d3832f21c.
12páginas/12bytes+créditos e24Edge/120temas,0falhas. Todos os recibos têm loteNN.
TOTAL de NOVOS CADASTROS/artes da loja já publicados nesta etapa:24 (lotes01–04).
PHB atual158 registros (134+24); totalgeral esperado1844. Conferir em produção
antes de dar como contagem final. Novas imagensLoja27geradas:24publicadas;
lote09Óleo/Papel/Pergaminho só local, todos vistos/salvos nativos1254×1254.
Lotes01–08geraçãojá vinculados; lote09ainda exige cadastros/publicação.

Helpers reutilizáveis locais: montar_lote_loja.py lê JSONloja-loteNN-textos-revisados,
fonte/identidades e cria pacote; publicar_lote_revisado.py EXIGE revisão prévia e
dry-run exato, congela hashes, importa dados, exportaestado, montaartmanifest,
dry-run/commitartes,exportafinal,QAHTTP+Edge. Recusa recibos existentes; não repetir
se resultado desconhecido. exportar_lote_loja.py NN antes-artes --manifest ou
NN final; verificar_lote_loja_publico.py NN; qa_mic_loja_browser.py --batch NN.
O transporteArt faz tarstream só de dados, sem código instalado/copiasSCP.
Novas regras de fonte em montar_lote_loja:None monetário preserva travessão (Holly),
tabela.p128 ou129 conforme linha; estatísticas explícitas de variante; texto fonte
EN completo e tradução revisada. Cuidado fallbackparaobjetoapenasTabela é generic
'Listed in Table7-8', não deve classificar todo objeto comoAdventuringGear.
Inventário V3:96linhas(umaTindertwigpréexistente) +2barding ainda a acrescentar.
135objetos físicos da loja =40préexistentes+95a criar; com2barding,97novos no total.
Jácriamos24; faltam71objetos+2barding no PHB se não surgir discrepância na fonte.
Os serviços e as criaturas não são objetos físicos dessa tabela. InventárioV3
mergeia recibos jápublicados para não tratar novascriações comoausentes, mas suas
contagens refletem o instante da geração. montador SEMPRE concatena identidades
atuais dos recibos; proteção do publicador também compara banco em transação.
Ainda falta DMG sem ilustração e registros ausentes conforme escopo, sem declarar
MIC931inteiramenteauditado. Continuar sem parar ou inventar conclusão completa.

Atualização de31/12, posterior: loja lotes05 e06 também PUBLICADOS, com EN/PT,
artes nativas1254×1254, verificação integral HTTP e Edge nos5temas/desktop/celular.
Lote05:Óleo,Papel,Pergaminho,Panela de ferro,Corda de cânhamo,Corda de seda.
Lote06:Rações,Saco,Cera de lacre,Agulha,Apito,Marreta. Recibos e QA individuais
em output/curadoria-equipamentos-complementos-20261230. São36novos já publicados,
59objetos e2barding ainda pendentes no PHB; Tindertwig2163 é preexistente.
Total previsto1856/PHB170 nesta fase, conferir novamente antes da entrega final.

Branch fix/item-creation-spellcasting-source, base8ff51ed15cc193bf99879b03d3fecb758b316266:
método opcional source.creation_method=craft/spellcasting. Necessário para a Tocha
da chama infinita: efeito de Continual Flame2598, PHB213,50PO em pó de rubi;
não inventar CraftWondrous, CL fixo ou receita de55PO/XP/dias. Omissões em arquivos
ou formulários antigos preservam o método publicado. Fonte vencida continua
bloqueando cálculo convencional.47testes Django focados e6transporte passaram;
catálogo PT-BR compilado. Código ainda exige revisão/CI/master/deploy oficial
antes de usar o novo publicador em produção. Nenhum registro de tocha criado.
Backups privados refs-before-spellcasting-method.bundle e
workspace-before-spellcasting-method.tar.gz(747arquivos conferidos) preservados;
9worktrees/4stashes e arquivos de outras frentes mantidos. Sem ZIP de entrega.

Artes de geração lote13:Sabão,Pá,Cantil, vistas individualmente e aprovadas;
salvar pelo helper e criar cadastros. Artes/lotes14+ ainda não gerados.

Atualização posterior31/12:PR95 integrado em3b12b1b2bc7c0fae72d6cf62ec72b9fba82fba1c;
CI52911513235/52911519080 e master52912323142 verdes. Deploy oficial52913255813
concluído,82tabelas/4934magias restauradas e integridade posterior conferida.
Prova privada backup-proof-pr95.json; operacoes.py já a prefere. Loja lotes07–11
PUBLICADOS+artes+QA,64novos ao todo,PHB198/geral1884 previstos nesta fase.
07:Roldana/Picareta/Sabão/Pá/Cantil/Pedra de amolar(6).
08:Laboratório/Ferramentas comuns eobra-prima/Azevinho/Símbolos sagrados2(6).
09:Ampulheta/Instrumentos2/Balança/Instrumentos ladrão obra-prima/Ferramentaobra-prima(6).
10:Tocha chama infinita2791/Clepsidra/Símbolos profanos madeira/prata(4).
11:Trajes artesão/clérigo/frio/corte/entretenimento/explorador(6).
Todos QA HTTP integrais/bytes eEdge desktop/celular EN/PT5temas,0falhas.
Tocha:teste de importação real de4registros com rollback total e teste de navegador
da calculadora4casos/20temas,retorno ao catálogo e troca de item,0falhas.
AST50801ativo,magia2598,sem talento/CL/aura inferidos; preço110PO/componente50PO.

InventárioV4 preservaV3 e acrescenta2símbolos profanos físicos, por equivalência
explícita com sagrados no PHB130. Plano agora99novos(95originais+2profanos+2barding),
PHB233 ao final se não houver outra divergência.64já publicados,35pendentes.
ArtesLoja69geradas/salvas:64publicadas e5trajes locais. Geração23concluída e vista:
plebeu/real/sábio; também já vistos monge/nobre do22. Falta viajante(geração24)
para fechar lote12 de6trajes. Depois alimentos/montarias/transportes/barding.
Nenhum ZIP de entrega. Os2barding ainda exigem tabela de velocidades íntegra.

Pendência encontrada com evidência real:qa-tocha-melhoria-antes.json demonstra
que a rota improve ainda oferecia445PO/36XP/1dia para preço manual1000daTocha.
Branch fix/spellcasting-upgrade-calculation preservada a partir de3b12b1b;
guard de método também na melhoria/combinação como item original ou acrescentado,
inclusive fonte obsoleta, com link ao processo de conjuração.53testesfocados verdes;
PTcompilado. Ainda precisaPR/CI/master/deploy oficial antes de declarar corrigido.
Backup privado refs-before-spellcasting-upgrades.bundle e
workspace-before-spellcasting-upgrades.tar.gz913arquivos conferidos.

Notas dos Especialistas ainda a publicar para diferenças substantivas das fontes:
Tocha/ChamaContínua:PT213'Efeito:Chama mágica ilusória',EN213'magical,heatlessflame';
escolaEvocação[Luz],sem regras de ilusão, componente50POcontinuaPT214.
Trajeexplorador:PT131'camisa' versusEN131'clothskirt' sobsobretúnicadecouro.
Ferramentasartesão:EN129excetoalquimia omitidoPT; Ferramentaobra-prima:PTacrescenta
'obra-prima' a kits na lista de exemplos. Cadastros novos seguemENcomparado,
notas devem sercontexto editorial,semalegarerrataoficial. Fontes brutas preservadas.


Atualização de 31/12, conclusão do Livro do Jogador nesta frente:
99 novos registros físicos e 99 artes individuais publicados (lotes de dados 01–18,
geração 01–33). Livro do Jogador: 233 registros, todos com tradução PT-BR atual;
catálogo geral: 1.919 itens. Incluídos alimentos/bebidas físicos, 12 trajes,
selas comuns e exóticas, veículos/navios, dois símbolos profanos e duas armaduras
de montaria. Serviços e criaturas não foram tratados como objetos da loja.
Manifesto final: output/curadoria-equipamentos-complementos-20261230/
manifesto-loja-phb-concluida.json. Todas as 99 artes novas são PNG RGB nativo
1254×1254, sem redimensionamento, com identificação de geração complementar.
Os recortes originais anteriores conservaram suas dimensões nativas.

PR96 integrado em a2869f1f1d40d9062ee2c7776236a5ce1f1ee0e3; CI52916018729,
52916090679 e master52917075575 aprovados. Deploy oficial52918056063 concluído;
restauração de82 tabelas e4934 magias e integridade posterior verificadas.
Correção da melhoria/combinação da Tocha testada em20 casos reais de navegador,
100 medições de temas, zero falhas; criação4 casos/20 temas também passou.
Notas dos Especialistas:16 novas notas contextuais EN/PT sobre oito registros
(ferramentas de artesão, ferramenta obra-prima, tocha, traje de explorador,
galera, veleiro e navio de guerra). Diferenças das fontes, sem alegar errata oficial.
Notas em navegador:20 casos/100 temas +12 casos/60 temas, zero falhas; texto
completo expandido e comparado. Rug2417 e a decisão do proprietário9m preservados.

Preservação global:1820→1919;1807 antigos sem alteração;13 alterações antigas
exatamente autorizadas (12 MIC e Spear2139);99 novos;nenhum desaparecido.
qa-preservacao-pos-phb.json e capturas imutáveis guardados na pasta da frente.
Filtros em produção:186 consultas HTTP com limites Decimal independentes e
8 fluxos reais de formulário/paginação desktop/celular EN/PT,40 medições de temas,
zero falhas. PHB3.5:73 registros de armas,23 de armaduras/escudos (inclui2montarias).
Barding: importação real local com rollback e velocidade completa conferida na
página, preço/peso variáveis preservados como ausentes, nunca zero.

Continuação autorizada: Livro do Mestre, também registros/traduções e artes
faltantes, mantendo preferência por arte original e geração complementar explícita.
Inventário inicial atual em dmg-inventario-continuacao.json:127 registros,
30 propriedades ENH,92 MAG,5 MUN,127 traduções,18 requisitos estruturados,
17 imagens originais. Os526 títulos extraídos EN e531 PT incluem subtítulos,
tabelas e propriedades; não representam automaticamente objetos distintos.
Ainda falta confronto completo com tabelas/passagens e criação dos ausentes.
Não declarar MIC931 integralmente auditado. Sem ZIP de entrega, sem reativar
tradutor diário, sem novos clones/worktrees. Checkout atual fix/spellcasting-upgrade-calculation;
9worktrees e4stashes preservados. Novos artefatos após backup PR96 ainda exigem
preservação incremental antes de futura troca/merge de branch.


Continuação DMG31/12:11 armaduras específicas ausentes PUBLICADAS, lotes01(3MUN)
e02(7MAG+1MUN). Book4 agora138 registros; geral1930 nesta fase. Todas11 com
artes complementares1254×1254 individuais, semresampling; ElvenChain2314 original
conservada. QAHTTP6+16páginas e Edge12+32casos/60+160temas,zero falhas.
Importação local8armaduras/7árvores/16páginas comrollback passou. FontesV2 EN577
/PT573 títulos extraídos cobrem216–288, mas misturam subtítulos/tabelas e ainda
não constituem inventário físico completo. GeraçãoDMG01–04:12artes salvas/vistas;
11armaduras publicadas,AbsorbingShield ainda local. Prompts05(3escudos) preparados,
ainda NÃO gerados. Demais equipamentos, variantes, propriedades e tabelas do DMG
continuam pendentes; não declarar fechamento do livro.

Escudos96–103: leitura completa mostrou três relações erradas com talento épico457
em vez de CraftMagicArmsAndArmor462 e Disintegrate ausente no96. WingedShield103
sem slot/propriedade. Textos e12notas antigas completos, a preservar integralmente.
Pacote dmg-escudos-relacoes-pacote.json:8registros,5árvores mágicas,12notas
inalteradas a revincular;3mundanos semárvore. NÃO publicado ainda. Novo publicador
aceita plano explícito de todas as notas, mesmo conteúdo/autoria/fontes/estado/revisão,
regrava pelo serviço canônico, incrementa revisão e atualiza digest atomicamente.
Somente HTML derivado pode atualizar sem mudar o texto, conferido contra render
canônico exato. Árvores existentes exigem revisão explícita; mundanos podemomitir.
Código em fix/equipment-source-note-bindings, basea2869f1.29testes Django e10testes
publicação passaram; teste local real8escudos/5árvores/notas emMAGeMUN e rollback
integral passou (dmg-escudos-validacao-local.json). Primeiras tentativas locais
preservadas; faltavam traduções na base local e cache antigo era renovado no save.
Snapshotsestado antes de mudar dados: dmg-estados-completos-escudos.json(138),
catalogo-base-dmg.json(1919baseline inicial). Nenhuma nota antiga apagada.
Backup privado refs-before-dmg-note-bindings.bundle e delta281arquivos,manifesto
1232arquivos,ambos verificados,baseincrementalPR96 referenciada.9worktrees/4stashes
mantidos. Próximo:PR/CI/master/deploy oficial dohelper,então dry-run/commit pacote
escudos exato,notas armaduras divergências,geração e vínculo artesescudos,seguirdemaisDMG.


Atualização posterior31/12: PR97 integrado em56d54064bd2f78446cb82025ba26bb5df4c4a030.
CI52929425881/52929464715 e master52930580159 aprovados. Deploy oficial52931426797
concluído, restauração82tabelas/4934magias e integridade antes/depois conferidas
(687→688arquivos,sem divergências). Prova privada backup-proof-pr97.json,preferida
por operacoes.py. Checkout fix/equipment-source-note-bindings avançado porFF ao
merge56d5406; sem outro checkout ou limpeza de stashes.

DMG escudos96–103: pacote1f0c9af70e9c0511478e28628b52958dee6890e0ed1d27050588b6545999cbbb
PUBLICADO,8registros/5árvores;12notas antigas preservadas por ID/conteúdo/autoria/
fontes/estado e nova revisão/digest.3relações épicas457 corrigidas para462,Disintegrate
2801relacionado,slot103=3epropriedadeShield5nos8. Textos e traduções integrais
inalterados.8artes geradas publicadas(native1254),manifesto import-manifest-dmg-escudos.json;
16páginas/bytes HTTP e32casos Edge/160temas,zero falhas. A primeira conferência
local do export comparava notas por ordem; corrigida para IDs,sem repetir escrita.

10novas Notas dos Especialistas contextuais nas armaduras:2839BandedpreçoPT,
2314Elven0m,2844MithralShirt0m,2842Demon2090XP/ambasgarras,2846RhinoNC9vs0.
Pacote997af64f847e17dba147df601086bcf9f48789d337f02bd553135971bf8b40db publicado;
Elven2notas anteriores mantidas. QA10páginas e20casos Edge/100temas,zero falhas.

Loja DMG lote03:4novas armas MUN publicadas,IDs2847AdamantineBattleaxe,
2848AdamantineDagger,2849MasterworkColdIronLongsword,2850SilverDaggerMasterwork.
Regras e nomes EN/PT,estatísticas base PHB116,durezaadamante,extra2000POferrofrio,
penalidade-1dano prata e bônusobra-prima somenteataque. Pacote
1ff78721c609995725d0f1c1dd1de6957349674fa1e0804a1dc7970aded4199b.
3artes geradas1254 publicadas(lote03 artmanifest),mais referência ORIGINAL da
arma-base espada longa PHB120/PDF121,xref435,338×65pixels. CópiaRGB nativa exata
verificada,semresampling,creditada LarsGrant-West/WotC. Origem explicitamentePHB,
não fingir ilustração específica do material noDMG nem resolução1254. Contexto
bilíngue2notas publicadoapós arte: notas-dmg-espada-ferro-frio-pacote-v2.json,
SHAa2ca36ebf798b1315829d29e81d34a0acf6f4433b342d53901dae4bbf0aaa5fa.
DryrunV1falhou porque metadados bibliográficos da arte original mudam digest
editorial completo(tradução/AST não dependem deles). Recibo imutável preservado;
reconciliação confirmou0operações/0notas gravadas,novo pacoteV2comdigestatual eUUIDs
novosfoi validado/publicado. Nunca repetirV1. snapshot finalatual:
dmg-lote03-final-notas.json. QA HTTP8páginas/8bytes eEdge16casos/80temas,zero falhas;
prints2849desktop e2850celular abertos e vistos,sem expansão de pixels/deformação.

DMG agora142registros(127+15novos),geral1934nesta fase.22artes geradasnovas+1referência
originalnovanesta frente;17originais anteriores conservadas. GeraçãoDMG01–07todas
21artes aprovadas/salvas;08somenteSilverDaggergerada. A ferramenta BLOQUEOU ColdIron
Longsword(violence) eAssassinDagger(illicit);recibos/promptserro preservados,
semrepetir nemreformularparaevadir. ColdIronresolvida com referênciaoriginal
fornecida daarma-base,identificadacomolimite. AssassinDagger aindaSEM ARTE eSEM
REGISTRO;nãoassociar kukri/adaga reta auma adaga curvada. BuscaA&E/MagicFaerun
nãoencontrou identificaçãoexata; nãofoi auditoria visualdesseslivros inteiros.

CoberturaDMG: dmg-cobertura-rascunho-v1.json tem402FAMÍLIAS preliminares,inclui
subtipos/pais,205wondrous,24rod,34ring,21staff,29cursed,artefatos,6materiais,
5cerco,3famíliasmagias. Nãoé contagemfinal de objetos nem auditoria concluída.
Faltamconfronto integral das tabelas/variantes egrandepartedos cadastros/artes.
Armas específicas:30famíliasfonte;2originaisexistentes(Holy/Flame),4MUNnovasconcluídas,
24MAGfamílias ainda a criar. LuckBlade requer4variantespor desejos eSlayingArrow2:
28novosMAGseparados,sem tratar0desejos como erro. ENdos24textos foi lido; PTtambém
precisa confronto integral porlote. TridentWarningextração inclui introduçãopoções:
cortar sóderivado apartir de'A potion is a magic liquid',preservar brutoV2.
FrostBrand0°F precisa converter/cotejarPT;JavelinLightningfonteextraída750GP+30XP
vsfórmulageral60XP:verpágina nativa/erratasantesdecorrigir;preservarreceitaliteral
esepararnotaeditorial,nãoinventarcomponente. Outroscustosexplícitos podemdivergir.
Próximo:validar preservação1934contra baseline1919,filtrarDMG20armaduras/escudos e
7armas atuais(6específicas+NetSnaring95),regressãoPHB73/23;seguir24MAG e restanteDMG.


QAfechamento desta fase: qa-preservacao-dmg-fase01.json passou,1919→1934,15novos,
nenhum antigo ausente; alterações antigas exatamente96–103e2314.
qa-filtros-dmg-fase01.json:46consultas públicas EN/PT,0falhas,20armaduras/escudos
específicos,7armas atuais,limites Decimal independentes ePHB73/23mantidos.
Próximo loteMAG6 ainda não preparado:AssassinDagger,DaggerVenom,DwarvenThrower,
FrostBrand,JavelinLightning,LifeDrinker. PTfull6lido epáginas nativasEN226–227/PT226,228
vistas. Novasnotas necessárias:AssassinNC0/custo0.032vs9/9302;Dwarvenalcance0mvs30ft9m;
FrostBrandPT2170XPvsEN2179XP,áreaameaçada precisa explícita. PT-18°Cé arredondamento
correto deEN0°F,não chamar erro. Javelin30XPtambém está naPT;ENp227nativaa conferir.
Não há prompts09 ainda;08falhos não devem ser repetidos.

Continuação DMG em 31/12/2026: escolas/ações publicadas para101,2839,2840,2841,
2842,2843,2845,2846 pelo pacoteV2 SHA958b60efcf0335f778bf1964deb6bf4294610359f5c9a3bc364d5946acb65b32.
8árvores e7notas existentes preservadas/revinculadas, sem mudar seus conteúdos.
Suportes20Freeaction/21Freecommand/22Standardaction/23Useactivatedthrown já publicados.
QA16páginas/bytes e32cenários Edge/160temas,0falhas; labelsPTconfirmados.

Lote04 publicado:2851AssassinDagger,2852DaggerVenom,2853DwarvenThrower,
2854FrostBrand,2855JavelinLightning,2856LifeDrinker. Pacote
74cc8c1f9caa6032c440487ff8455f429d387f87e6ecb3bc534eb0be0a6ed66a;
6árvores de criação, fontesEN/PT completas e custos específicos preservados.
Teste local real6registros/6árvores/12páginas com rollbackintegral passou.
3artes novas nativas1254 publicadas(Thrower/Javelin/LifeDrinker),manifesto
47df9756192e28e9a62c6e5bbbe0b3c9179ddc0bda8ca85c0608f9ca6d7e7fd2.
8notas contextuais EN/PT publicadas:Assassinpreço18302texto vs10302tabela,
NC9vs0/custo9302vs0.032;Throweralcance9mvs0m;Frost2179XPvs2170/áreaameaçada;
Javelin30XP literal nas duas edições vs fórmula geral60XP. PacoteNotas
cdc36c6e1083f588059ee46c5a96a2e4824e27a9f806120b0194e412953aae90.
Snapshot dmg-lote04-final.json; QA12páginas integrais/6conferências de bytes,
24cenários Edge/120temas,0falhas.2851/2852/2854 ainda SEM ARTE, explicitamente
contados como pendência, não tratados como arte aprovada. O verificador agora
exige --allow-no-art com IDs exatos e confirma ausência real da mídia nesses casos.

Errata oficial obtida da coleção indicada pelo suporteWizards, lida integralmente:
DMG_Errata032004.pdf(3.5,2páginas,SHA76debbfdc014343052a8c6087222941f692994910c85cac9124c731feb3dd33c).
Confirma precedência geral texto/tabela; não contém correção específica Assassin/Javelin.
DMGErrata.pdf(6páginas) é da edição3.0, NÃO aplicar à3.5. ArquivoZIPoficial foi lido
em memória, não salvo nem criado como entrega; somente PDFs/textos/fontes preservados.
Novaserratas relevantes ao restante:StaffLifeResurrection/CL13,NecklaceFireballsV5850/
VII8700,ClayGolemManualsemPrayer; conferir nativoPremium antes de aplicar, pode já conter.

Geração09:Throweraprovada,Venom/Frostbloqueadas;10:Javelin/LifeDrinker aprovadas,
LuckBladebloqueada;11:MaceSmiting/RapierPuncturing aprovadas e salvas1254,
MaceTerrorbloqueada. Não repetir/reformular itens bloqueados nem trocar provedor.
6falhas registradas desde08;ColdIron resolvida só com referência original identificada.
Lote11duasartes ainda NÃO vinculadas, pois cadastros lote05 aguardam correção estrutural.

DMGagora148registros,catálogogeral1940. Lote05 preparado com12novos(4LuckBlade0–3,
MaceSmiting/MaceTerror/NineLives/Oathbow/Rapier/ScreamingBolt/Shatterspike/Shifter).
Não publicado. SHA952643192b6756a27e13fd428f09634c7e6b5a09e888b01343fc23bb1026baa1.
Dryrun/local falharam porque Item.required_feats limita escolhas àcategoriaitem-creation,
mas Shatterspike exige tambémPowerAttack2208/ImprovedSunder1577. Recibos imutáveis
preservados; nenhuma tentativa de commitlote05. Corrigir modelo/formulário/migração,
testar preservação de vínculos e publicar código por PR/CI/master/workflowoficial.
Não omitir esses talentos nem reduzir as regras para contornar a limitação.

Investigação de nomes: ORMMySQLicontains usa collation binária e não acha'Shortsword'
por'short'. Não é falha pública: ItemNameFilter/TranslatedCatalogNameFilter e
CatalogCharFilter já aplicam Collate. qa-busca-maiusculas-publica.json6GETEN/PT
comshort/SHORT/ShOrT retornaram as mesmas4armas2133,2134,2135,2153;0falhas.
Para curadoria usar nomes exatos, collation explícita ou filtroPython sobre inventário
congelado. ReferênciaSpeakWithAnimals=2515,p281,Miracle2633p254,Shortsword2135,
TwoBladedSword2143,CrossbowBolts10=2245. PTnão possui descrições das duas maças
na sequência de armas226–228 apesar de constarem daTabela7-16p227; traduzir oEN
integral e explicar em notas, sem chamar tradução literal daDevir.

Correção em fix/item-general-feat-prerequisites: removido limit_choices_to
item-creation deItem.required_feats. Migração0034 é no-opSQL, somenteestado de
formulário; relação/tabela/dados existentes preservados.18testes focados passaram
(novos2deimportação canônica+AST/preservação em correção; testes AST/editorial/fonte).
makemigrations--check sem mudanças. Importação local real lote05v2 passou:
12registros/12árvores/24páginas, rollbackintegral. Logv1falhou antes dacorreção e
foipreservado; não houve importação emprodução do lote05.

PR98 integrado/publicado: head1ec2fa0f7cebcb28c38b9cc935616c0e4b9084d8,
merge d3a63b00dfa69068e1ffce9e2b1f6ed1714a65ca, CI52941385124/52941393405
eCI master52942513134 todos verdes. Workflow oficial52943257309 concluído.
backup-proof-pr98.json e deploy-pr98.log privados: restauração82tabelas/4934magias;
integridadeantes56d5406/688arquivos,depoisd3a63b0/690arquivos,semalterados/faltantes/
inesperadoscheckoutoucontêiner. operacoes.py agora prefere provaPR98.
Backupsprivadosincrementais verificados:before-general-feat-prerequisites(170arquivos,
manifest1424),before-merge-pr98(6,1428),before-merge-pr98-final(21,1447);bundlesallrefs.
Não criar ZIPsentrega nem novosclones/worktrees, nem limparuntracked/stashes.

Lote05V2 PUBLICADO:12registros2857–2868,12árvores; SHA
cf78c6dcb02e9a7151bf1822a1d1be1386150a0b925e7efdd0005d35a1cb1178.
2857–2860LuckBlade0–3Wishes,2861MaceSmiting,2862MaceTerror,2863NineLives,
2864Oathbow,2865RapierPuncturing,2866ScreamingBolt,2867Shatterspike,2868ShifterSorrow.
V1dryrun falhou antes da correção do formulário; reconciliação confirmou0novositens/
0propostascriação,148DMG. V1pacote/recibo preservados. V2apenas limpa exceçõesx4
da linha de estatísticaBASE,conservadas na regra específica. TestelocalV3doV2:
12registros/12árvores/24páginas,rollbackintegral.6artes publicadas:
manifestoa9e653b0356929925cf5ef6c1b020042abd57f62f1fcfc5f06c8cb356009d67d.
22notasEN/PT em11registros, SHA14bf81c2903efa893c38dc4062c1ba46ab1e685f2b9a056a28c00a7deddc21d7.
Snapshotdmg-lote05-final.json; QA24páginas integrais/12conferênciasbytes,
48cenáriosEdge/240temas,0falhas. Prints2864desktop/2868celular abertos/vistos,
objetoscompletos,proporções preservadas/semupscale;contextobibliográfico visível.

Lote06 PUBLICADO:10registros2869–2878,10árvores,SHA
6fb0d55d0295a5d1cf559a5a40d9774d58b886871aa43165f0e1abba2e30f452.
2869SlayingArrow,2870GreaterSlayingArrow,2871SleepArrow,2872SunBlade,
2873SwordLifeStealing,2874SwordPlanes,2875SwordSubtlety,2876SylvanScimitar,
2877TridentFishCommand,2878TridentWarning. Tabela31tipos/subtipos1–100 completa,
verificadasemlacunas/duplicações; normal/maiorseparadas,magiaelevadasemnívelinventado.
Sunpesoespadacurta2lb/danoespadaBastarda;SylvanCraftAND(DivinePowerORdruid7),
Warning680ft204m conversãodojogo(PT200méarredondamento,nãodeclararerrata).
9associaçõesarte/8desenhos:flechasnormal/maior compartilham mesmo desenhoexplicitamente,
sem alegar duasartesdistintas. Manifesto66e9c9276a17d0d36878d13c41dce5c9df425916c32f7c73b65c0c7b910b318d.
20notasEN/PT,SHA6da5327813d163c12bd7b64cbe56cbb3a2639cfb96f04a48ff0e8e012d2732ec.
Teste local10registros/10árvores/20páginasrollbackintegral passou.
Snapshotdmg-lote06-final.json;QA20páginas/18bytes e40cenáriosEdge/200temas,0falhas.

OriginaisDMGHolyAvenger2315/FlameTongue2316 conferidos integralmenteEN226/PT228;
regras,preços,créditos e árvores existentes corretos preservados. Holyativação22
Standardaction preenchida via pacotes e325e2086d3f04e1bdb53340ca0e624c68d3de1c57050f3a2fe113783c12a2b8.
Flame2notasnovas30ft/9mvsPT0m,SHA d66a665932a38a2faa1bb281eb369208eefb346b93ddc5175f9090d5c4b4aa3e.
OriginalPNG255×715/164×905 preservados, foram padronizados150dpi no trabalhoantigo;
não afirmar ausência histórica de resampling nesses2. QA4páginas/bytes e8cenários/
40temas,0falhas. Snapshotdmg-armas-originais-final.json.

Geracao12:NineLives/Oathbowaprovadas,ScreamingBoltbloqueada;13Shatter/Shifter/
Slayingtodas3aprovadas;14Sleep/LifeStealingaprovadas,SunBladebloqueada;
15Planes/Subtlety/Sylvantodas3;16TridentFish/Warningambas2. Nativas1254semresampling.
Agora39desenhosgeradosdistintosDMG/40associaçõesnovas(inclui1reusoflechavariantes),
mais1novareferênciaoriginalColdIron,17originaisantigas preservadas.
8pedidosgeração bloqueados(ColdIron,Assassin,Venom,Frost,Luck,MaceTerror,ScreamingBolt,Sun).
ColdIron resolvido com referênciaoriginal da arma-base identificada;10registrosainda
SEM ARTE:2851,2852,2854,2857–2860,2862,2866,2872. Não repetir/reformular nem usar
outroprover paraevadirbloqueios; nãoatribuirumdesenho de outraarma ao item.

Fechamentoparcial:DMG170registros(127+43novos),catálogogeral1962,170traduçõesPT
frescas(dmg-inventario-fase02.json). qa-preservacao-dmg-fase02.json1919→1962:
43novosexatos2836–2878,0antigosfaltantes,antigosalteradossomente96–103,2314–2316.
qa-filtros-dmg-fase02.json68GETpúblicosEN/PT,0falhas:20armaduras/escudos,
34armasespecíficas+NetSnaring95=35armas;tipos,preçosDecimaisindependentes,nomes,
variantesLuck0/Slayingnormal-maior;PHB73armas/23armaduras-escudosmantidos.
dmg-cobertura-fase02.json:50FAMÍLIAS manualmenteconferidas=54registrosfísicos;
restantedas402famíliaspreliminares AINDA NÃO auditado,não écontagemfinal deitens.
Próximogrupo:Rings34famílias,32registrosnormaisexistentes(61–90,310,2317),
RingClumsiness94éamaldiçoado(outrogrupo). Proteçãoexisteapenas+4(id310).
ElementalCommand68–71quatroexistentes,EnergyResistance72–74trêsgraduaçõesexistentes,
Ram84nomeRingofTHEram. Faltam14registrosnominais/compreçosdiferentes,seconfirmados
nasfontes:Proteção+1/+2/+3/+5,Sustenance,Swimming,ImprovedSwimming,Telekinesis,
WaterWalking,WizardryI–IV,XRay. Critério:variantesnominais/precificadas separadas;
escolhas de energia/tipo de criatura descritascomo escolhasdefinidasna criação,
não significam receber todos os tipos nem geram dezenasderegistros sem preço distinto.
Ler íntegraEN/PT/tabelas antes de preparar lote07; validar todos os32antigos.

Observaçãofora da mídia:capturas após troca de temas mostram fórum embutido ainda
OLED enquanto página voltouaStandard. Códigotheme.js nãoescutaeventoStorage para
atualizardocumentosirmãos;discussions.js sótrataaltura. Não éupscaledaarte.
Capturaspreservadas,sem retocar/ocultar. Investigar sincronização de tema em frente
pertinente; não alegar que o visual completo do fórum foi validado nos5temas.
QAatualcobre integralmentedados,arte/proporções,notas eoverflow do catálogo.

Início anéis: dmg-aneis-estados-referencias.json congelou32estados completos com66notas
existentes,605referências PHBSpells e110Feats. ForjarAnel=1182p94,slotRing5,propertyNone.
Todos61–90já têmForgeRing correto; nenhuma árvoreASTnesses30.310Protection+4e2317ThreeWishes
játêmAST. Não refazer correções antigas nem duplicar66notas; ler conteúdo integral antes
de revincular. Lidos íntegros ENdos34grupos ePTdos14faltantes,primeiros7antigos61–67;
notasantigas593/594/678/679 lidasintegralmente;68Airtextoe3notas637/638/680 tambémlidos.
NativoPT229/230/233 visto: WaterWalking constaTabela7-18p233, mas a descrição está
ausente da sequência anéis229–233; nãoalegar transcrição oficialPT. EN233traduzidointegral.

4rótulosativação publicados canonicamente:24Continuous/Contínua,
25Automatic(noaction)/Automática(nenhumaação),26Variesbypower/Varia conformeopoder,
27Storedspell(minimumstandard)/Magiaarmazenada(mínimo:padrão). PacoteV2
79251bff230184b5ad6d3d6fe2de89e907f18c09ce4033ae3c416583538f19fc.
V1dry rejeitoucampoENslug(nãoeditável);0gravações confirmadoemreconciliação23rótulos
anterioresinalterados/0propostasnovas. V2usaapenasname eexpected_slug separado; rótulos
completos preservados,semabreviar. Recibos imutáveis preservados.

Lote07 PUBLICADO:6anéisnovos,IDs2879Sustenance,2880Swimming,2881ImprovedSwimming,
2882Telekinesis,2883WaterWalking,2884XRayVision. Pacote
faf490ca4ccf689332865c8cf3dde07bec41464dae72bf8447aacf30976a5ee4,
6árvores;Natação5/10GRADUAÇÕES,sem feitiço inventado. Pesos sem valor, não0; sem
receitas não impressas inferidas.8notasEN/PT(Sustenance8hrecentcasting,TelekinNC9vs0,
WaterWalkingdescriçãoausentePT,XRay3ft90cmvsPT00cm/espessura) publicadas,
SHA11d4ad14dbd2d6390026af1774b64cbaf51f13d7928970c0833b38b27e2ce45b.
PHB178–179 lido: conjurações últimas8h contam limite diário mago/feiticeiro/bardo;
nota não inventa concessão de novasmagias a cada2h nem alega errata oficial.
Gerações17/18:6artes todas1254 nativas aprovadas/salvas/publicadas,sem falhas,
manifesto3a8b95a58a6419f5bf4a8a9eb4d9275259631ac9e317fb92efb5489825e077d7.
Snapshotdmg-lote07-final.json;QA12páginas/bytes e24cenáriosEdge/120temas,0falhas.
Teste localV1dohelperfalhouapenasporpresumircost_to_create emtodasasentradas;
valoresdecriação nãoforam inventados. Helpercorrigido.get(defaultblank),V2passou
6registros/6árvores/12páginas,rollbackintegral(incluindo7rótulostemporários20,22–27).
AgoraDMG176/catalogogeral1968,45desenhosgeradosdistintosDMG/46novasassociações;
10registrossemarteanteriorescontinuam. Ainda faltam8anéisnovos:
Protection+1/+2/+3/+5(lote08) eWizardryI–IV(lote09),além da revisão dos32antigos.

Próxima correção estrutural identificada: publicadorSourceCorrections whitelistPT
não aceita page, embora o formulário/modelo traduzido já o suportem. Vários anéis
antigos não têm page noPTpayload e exibem páginaEN errada ao leitor doLivroMestre.
Primeiros7:PTpages61=230,62=232,63=232,64=231,65=231,66=231,67=231(ENtodos230).
Corrigir whitelistapenasPTpage,sem permitir alterarItem.pageEN; testar pacote real
comsource/translation/notes preservados,versionar/CI/master/workflowoficial antesdeusar.
Planejadoprimeirogrupo61–67:7árvoresnovas;ações63=26,64/65=24,66=10(esfregar,
nãocomando),67=25(nãoaçãoimediata);61/62já1corretos. TextosEN/PTcorretos,aura/feats/
spells/preçosdevemserpreservados.65játemvisual_descriptionENcordão,campoPTtambém,
nãoé preciso preencher. 64/65ARTES devemserCORDÃODECOURO,sãoobjetosnãoaneismetálicos.

68Airnotaantiga637/638dizGustofWindausente,masregistroGustofWind2618,p238EXISTE
e já está naM2M. Não criar magia duplicada por ausência de buscaMySQLcase-sensitive.
BodyaindasemlinkparaGust;vincularregistrocorreto eexplicar situaçãoatual emnova nota
contextual, preservandohistórico/autoria/conteúdoantigo ou usarrevisãoversionada apropriada,
sem fingir revisãoindependente nova. Esse grupo ainda não revisado/publicado nesta fase.
Outra frentepertinente a avaliar: receitas específicas literais(Frost/Javelin/ThreeWishes)
divergem do cálculo genérico; hoje literal exibido+estimativa identificada, nenhum
creation_methodbook_recipe ou custoGP/XP estruturado especial implementado. Não inventar
componentes paraforçar equivalência com fórmulageral; avaliar solução reutilizável ao avançar.

Emfix/translated-item-source-pages:whitelistPTdoSourceCorrections passouaaceitarpage,
semalterar ENpage. Pacotedmg-aneis-grupo01-pacote.json preparado61–67:
7árvores,7pagesPT explícitas,4notaspreservadas/rebind,5açõescorrigidas. NÃO publicar
antes deCI/master/workflowoficial. TestelocalrealV2passou7registros/7árvores/7pages
renderizadasEN/PT,fonte/preços/vínculos/notasinalterados e rollbackcompletodeestado/
operações. V1dohelperfalhouantesdegravarporcapturarstateexigindoPTrowlocalausente;
preserved() trocadoparasnapshotbruto,sem ignorartraduçãoouperderdados.10testesde
integridade depublicação passaram;nenhumamigração/appcodealterado.
