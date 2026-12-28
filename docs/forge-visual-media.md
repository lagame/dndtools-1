# Forja Visual: motor e exportações locais

Registro inicial em 28/12/2026: implementação local. A consolidação e as revisões
posteriores estão em `workspace-continuity.md`. O motor de regras é independente
da aparência; este documento não constitui recibo de publicação em produção.

## Revisão dos líquidos: ácido e veneno

### Revisão seguinte: sônico

Retirados os círculos/elipses soltos e zigue-zagues. O sônico usa frentes de
pressão que se propagam a partir da superfície, com faixas claras/escuras e
ressonância visual localizada. A distância euclidiana é calculada uma vez por
peça, quando necessário, para evitar quinas artificiais nos arcos. Uma máscara
direcional interrompe as frentes, evitando contornos completos empilhados.
O contraste sugere compressão/refração; não distorce o fundo da página e não
é uma simulação física de som. Nenhum áudio foi acrescentado.

Intensidade altera alcance, espaçamento e força das ondas. As provas em
`_artefatos-agentes/forge-sonic/` incluem fundos claro/escuro, comparação
35/100/150 em espada/escudo e GIF/WebP de quatro segundos e 80 quadros.
O WebP tem 80 quadros distintos; zero, determinismo e PNG com/sem worker foram
verificados. Tempo médio local: aproximadamente 12,8 ms/quadro, sem representar
medição em celular físico. `live-check.json` registra PT/EN em 390/1440 px,
quatro temas, animação/pausa, preço e 26 quadros idênticos das outras famílias.

```powershell
python scripts/test_forge_liquids.py --effects sonic --output '_artefatos-agentes/forge-sonic'
python scripts/test_forge_effect_controls.py --effects sonic --output '_artefatos-agentes/forge-sonic/controls'
python scripts/test_forge_visual_media.py --fast --output '_artefatos-agentes/forge-sonic/regression'
```

### Revisão seguinte: luz e iluminação

Removidos os símbolos de cruz/estrela. Luz passa a nascer da superfície da peça:
halo dourado difuso, borda luminosa e reflexos claros que percorrem o metal.
A máscara própria mantém o efeito na lâmina; no escudo ele acompanha suas bordas.
É diferente da película de proteção, que envolve a silhueta completa à distância.
A intensidade altera alcance do halo, largura e atividade dos reflexos, sem
substituir a textura da arte. Não concede iluminação ou poderes nas regras.

Ajuste posterior ao retorno de que todos os níveis estavam discretos: curva de
emissão reforçada, halo ampliado e separação maior entre 35/100/150. A cobertura
de luz passa de 32 para 64 unidades da máscara; a contribuição sobre o metal é
limitada para conservar textura. Provas dessa revisão em
`_artefatos-agentes/forge-light-strength/`: comparativo em espada/escudo,
exportações GIF/WebP de 80 quadros, igualdade prévia/PNG, regressão e site local.
Tempo médio local nessa revisão: aproximadamente 8,7 ms por quadro. As provas
em `forge-light/`, abaixo, preservam a versão inicial mais discreta.

Evidências em `_artefatos-agentes/forge-light/`: `comparison.png` mostra fases em
fundos claro/escuro; `controls/intensity-comparison.png` compara 35/100/150 em
espada e escudo. `report.json` registra GIF/WebP de quatro segundos/80 quadros,
80 quadros distintos no WebP, zero, determinismo e aproximadamente 5,6 ms por
quadro no navegador local. `controls/report.json` verifica intensidade além de
opacidade, independência de camadas e igualdade de pixels entre prévia e PNG
com/sem worker. `regression/report-fast.json` cobre as guardas de mídia.
`live-check.json` registra PT/EN em 390/1440 px e quatro temas, animação, pausa,
zero, preço e igualdade dos arquivos servidos nas duas portas locais; também
compara os 26 quadros das outras 13 famílias, idênticos à revisão de proteção.

```powershell
python scripts/test_forge_liquids.py --effects light --output '_artefatos-agentes/forge-light'
python scripts/test_forge_effect_controls.py --effects light --output '_artefatos-agentes/forge-light/controls'
python scripts/test_forge_visual_media.py --fast --output '_artefatos-agentes/forge-light/regression'
```

### Revisão seguinte: campo de proteção

Proteção deixa de usar hexágonos pulsantes. O motor constrói um campo contínuo
ao redor da silhueta completa da peça, incluindo guarda/cabo ou bordas do escudo.
Uma distância suavizada arredonda as pequenas reentrâncias, evitando um traçado
rígido. A película azul-prateada recebe reflexos móveis e ondulações localizadas;
a textura da ilustração continua visível. É uma direção artística, sem alteração
de propriedades ou regras de proteção.

A intensidade individual controla extensão, largura dos reflexos e atividade das
ondulações, além da luminosidade. Zero continua removendo só essa camada.
O campo usa tempo periódico, sem partículas aleatórias acumuladas entre quadros.

Provas em `_artefatos-agentes/forge-protection/`:

- `comparison.png` e `protection.webp`: fases reais em fundo claro/escuro e loop
  animado; `protection.gif` também foi decodificado e verificado.
- `report.json`: GIF/WebP de quatro segundos e 80 quadros; WebP com 80 quadros
  distintos, transparência, determinismo e aproximadamente 8,1 ms por quadro
  medidos no navegador local. Não equivale a desempenho em aparelho físico.
- `controls/intensity-comparison.png`: espada/escudo em 35, 100 e 150.
  O relatório verifica diferença espacial além da opacidade e igualdade entre
  prévia e PNG em composição com intensidades individuais, com/sem worker.
- `regression/report-fast.json`: renderização e guardas de exportação;
  `unchanged-effects.json`: 26 comparações de pixels idênticas, cobrindo as
  outras 13 famílias em espada e escudo contra a revisão anterior.
- `live-check.json`: espada, escudo e armadura em PT/EN, 390/1440 px, quatro
  temas; animação, pausa, intensidade, zero e preço; arquivos servidos iguais
  aos do workspace nas portas 8765/18776.

```powershell
python scripts/test_forge_liquids.py --effects protection --output '_artefatos-agentes/forge-protection'
python scripts/test_forge_effect_controls.py --effects protection --output '_artefatos-agentes/forge-protection/controls'
python scripts/test_forge_visual_media.py --fast --output '_artefatos-agentes/forge-protection/regression'
```

### Revisão seguinte: fumaça e controles individuais

A energia negativa usa um campo contínuo de fumaça escura, deformado por ruído
periódico ao redor da silhueta, com filamentos violetas e pulsos no interior.
É uma direção artística solicitada pelo usuário, não uma aparência oficial
atribuída a um livro. A intensidade altera extensão, turbulência, densidade e
presença dos filamentos. Nos líquidos muda também a quantidade de escorrimentos,
o tamanho das gotas, o alongamento e a distância de queda; nas demais famílias,
geometria, alcance ou quantidade. Não é apenas uma multiplicação de opacidade.

Cada família selecionada tem controle independente de 0 a 150 e atalhos Suave
(35), Normal (100) e Intenso (150). Zero oculta só aquela camada. Valores seguem
para My D&D, transporte POST, JSON e renderização/exportação no navegador.
O contrato e a compatibilidade com definições antigas estão em
`forge-my-dnd-persistence.md`.

Evidências atuais em `_artefatos-agentes/forge-negative/`:

- `controls/intensity-comparison.png`: níveis 35/100/150 de fumaça, ácido e veneno.
- `controls/report.json`: 14 famílias em duas peças; residual após ajustar a
  melhor multiplicação de alfa comprova mudança espacial; camada zero não altera
  as demais; PNG com e sem worker coincide com os pixels da prévia.
- `report.json`: GIF/WebP reais dos três efeitos, 80 quadros distintos por WebP,
  transparência, determinismo e ciclo de quatro segundos. Tempo médio local da
  fumaça: aproximadamente 6,7 ms por quadro; não é medição de celular físico.
- `responsive/report.json`: PT-BR/EN em 360, 390 e 1440 px, quatro temas,
  interação por teclado, arraste por toque emulado, reabertura e ausência de
  rolagem horizontal. Controles em coluna, alvos de pelo menos 44 px.
- `mydnd-browser/result.json`: gravação com CSRF, reabertura e exportação JSON
  com valores distintos, inclusive zero, preservando regras e texto privado.
- `regression/report-fast.json`: renderização, transparência, cancelamento,
  alternativa sem worker e limites do contrato de mídia.

Comandos complementares:

```powershell
python scripts/test_forge_effect_controls.py
python scripts/test_forge_liquids.py --effects negative acid poison --output '_artefatos-agentes/forge-negative'
python scripts/browser_forge_effect_controls.py
python scripts/browser_forge_mydnd.py
```

As provas de navegador usam Chromium local; toque e telas pequenas são emulados,
sem alegação de teste em aparelho físico. Produção não foi alterada.

### Implementação anterior dos líquidos

A revisão solicitada pelo usuário substitui círculos e filamentos soltos por
líquido aderido à superfície da peça. A máscara alfa e o recorte da lâmina
definem a superfície molhada e os pontos de gotejamento na borda inferior.
As gotas acumulam volume, alongam a ligação com a superfície, se desprendem
e caem com aceleração. Gradientes e pequenos reflexos dão volume sem contornos
neon; a textura original do metal continua visível.

Ácido: película mais clara e translúcida, ciclos rápidos de escorrimento,
gotas menores e algumas microgotas. Veneno: película verde mais escura, gotas
maiores, ligação viscosa mais longa e desprendimento mais lento. O efeito não
altera propriedades, dano, preços, nomes ou a arte-base do equipamento.

Evidências locais em `_artefatos-agentes/forge-liquids/`:

- `comparison.png`: três momentos de cada efeito, capturados no renderizador.
- `acid.webp`, `poison.webp`, `acid.gif`, `poison.gif`: loops reais exportados.
  WebP tem 80 quadros distintos de 640×640 e alfa; GIF tem 80 quadros de 400×400,
  totalizando quatro segundos. A transparência de GIF continua sendo de um bit.
- `report.json`: hash do código, intensidade zero, determinismo, igualdade das
  extremidades do loop e tempo médio medido de renderização no navegador local.
- `regression/report-fast.json`: 14 famílias em duas peças, transparência,
  cancelamento, retomada de exportação, descarte e alternativa sem worker.
- `live-check.json`: animação, pausa e preço inalterado nas portas 8765 e 18776.
  O JavaScript servido foi comparado com o arquivo do workspace.

Reprodução no workspace atual, com Playwright/Chromium e Pillow instalados:

```powershell
python scripts/test_forge_liquids.py
python scripts/test_forge_visual_media.py --fast --output '_artefatos-agentes/forge-liquids/regression'
```

Os quadros `baseline.png` e `composite.png` da regressão foram comparados com as
evidências anteriores: fogo e a composição anterior mantiveram os mesmos pixels.
Esta rodada não executou CI remoto nem alterou produção.

## Implementação

`static/js/forge-visual-render.js` produz quadros RGBA de 640×640, sem fundo nem
sombra externa acrescentados. `static/images/forge-visual/registry.json` cadastra
recorte, destino, máscara, modelos e graus efetivamente disponíveis. O estado
aceita até três efeitos distintos, intensidade finita de 0 a 150 e duração de
quatro segundos. Pausa é estado da sessão; redução de movimento inicia pausada.

As 14 famílias têm tratamentos próprios: fogo, gelo, eletricidade, ácido, sônico,
proteção, abjuração, ocultação, força, luz, energia negativa, energia positiva,
cura e veneno. Não atribuem propriedades, preços ou tipos de dano às regras.

`static/js/forge-visual-export.js` codifica no navegador, com codecs locais
carregados sob demanda. Usa worker com OffscreenCanvas quando disponível e
alternativa no processo da página. Cancelamento termina o worker; descarte libera
bitmaps, encoder e canvas. O arquivo final tem limite de 64 MiB; isso não é uma
garantia de uso máximo de memória do navegador, que também mantém buffers e WASM.
Nenhum quadro é enviado para servidor ou terceiro.

| Formato | Arquivo efetivamente decodificado | Transparência |
| --- | --- | --- |
| PNG | 640×640, imagem estática | alfa completo |
| GIF | 400×400, 80 quadros, 20 fps, 4 s | um bit, níveis 0/255 |
| WebP animado | 640×640, 80 quadros, 20 fps, 4 s | alfa completo, 256 níveis observados |
| MP4/H.264 | 640×640, 96 quadros, 24 fps, 4 s, sem áudio | opaco, fundo #18222c declarado |

WebM e AVIF permanecem desativados: esta implementação não tem exportação real
validada desses formatos. Não se afirma que sejam impossíveis em todo navegador.

## Evidências reproduzíveis

`_artefatos-agentes/forja-visual-a/media-tests/report.json` vincula os hashes do
renderer, exportador, registro e codec adaptado. Contém oito arquivos reais:
os quatro formatos com espada base/fogo e com espada aprimorada/composição de
fogo, eletricidade e proteção. Além disso, `fallback.gif` comprova a alternativa
sem worker, com 80 quadros.

Pillow verificou os quadros, dimensões, durações e alfa de GIF/WebP/PNG. ffprobe
contou os 96 quadros H.264, duração, frequência e ausência de faixa de áudio.
O navegador testado foi Chromium via Playwright local. Não se declara cobertura
de Safari, Firefox ou dispositivos físicos nesta prova.

Também passaram: inicialização com movimento reduzido; carregamento tardio dos
codecs; quadro determinístico após troca de modelo; intensidade zero sem efeito;
rejeição de modelos/graus ausentes, efeitos repetidos ou excessivos e intensidade
fora do limite; cancelamento em andamento; nova exportação após cancelamento;
falha do callback de progresso liberando o worker; descarte; apenas requisições
GET à origem local, sem upload.

A grade `media-tests/contact-sheet.png`, produzida como captura do navegador,
mostra 14 famílias em duas peças a 35% de intensidade. Foi inspecionada, assim
como quadros em tamanho completo e a composição da espada aprimorada. O padrão
xadrez existe somente na página de inspeção, não nos arquivos exportados.

Para reproduzir a suíte final, com Python, Pillow, Playwright/Chromium e ffprobe:

```powershell
python scripts/test_forge_visual_media.py --ffprobe C:\caminho\ffprobe.exe
```

`--fast` executa a parte de renderização/guardas com exportações PNG, omitindo a
rodada completa de codecs. O script reutilizável foi extraído do harness que
executou a prova final; a variante `--fast` foi executada nas revisões locais
de líquidos e controles individuais, com relatórios próprios citados acima.
O servidor é temporário, somente localhost, sem Django, banco ou credenciais.

## CSP e licenças

Os arquivos passaram com política aplicada `script-src 'self' 'wasm-unsafe-eval'`,
sem `unsafe-eval`. A política de produção não foi alterada por esta frente.
O MP4 usa três adaptações restritas de wrappers Embind para closures. Reverter
os três fragmentos reproduz os bytes originais; o codec/WASM não foi modificado.
Prova: `h264-csp-adaptation.json` na pasta de evidências.

`static/vendor/forge-visual/NOTICE.md` preserva créditos, licenças MIT, MPL 1.1 e
minih264, além dos commits exatos de origem. O pacote original fica preservado.

## Limites de arte e revisão

Existem três artes do ZIP: espada, escudo e armadura. Existe ainda uma espada
aprimorada efetivamente diferente, gerada e inspecionada pela raiz, copiada sem
alterações. Graus ausentes são recusados, nunca simulados por cor ou opacidade.

O levantamento `equipment-art-coverage.json` cobre as 109 bases estruturadas e
registra a necessidade de novas artes. Adagas, machados, shurikens e demais
identidades não foram representados falsamente por uma espada. A geração das
artes restantes foi pausada pela raiz para respeitar a decisão de custo/cota.

Há resíduo colorido na borda das artes originais, especialmente escudo/armadura,
já presente no `items.webp` do ZIP. A evidência `atlas-preview.png` o mostra.
Não foi corrigido por edição não autorizada; substituição ou tratamento da arte
continua pendente. A nova espada aprimorada não apresenta esse mesmo resíduo.

A UI recebeu leitura estática independente nesta frente: os dados visuais ficam
fora do cálculo e a representação não correspondente é sinalizada. As suítes e
os cenários bilíngues da UI são evidências de B, não testes reproduzidos por A.
A revisão independente final do código de mídia e a consolidação do fluxo
My D&D permanecem na coordenação da raiz; não são declaradas concluídas aqui.
