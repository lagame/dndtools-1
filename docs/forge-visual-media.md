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
| MP4/H.264 | 640×640, 96 quadros, 24 fps, 4 s; AAC opcional quando suportado | opaco, fundo #18222c declarado |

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


## Refinamento restante e som opcional — 28/12/2026

Revisados Fogo (brasas curvas), Frio (veios e fragmentos facetados), Eletricidade
(descargas ligadas ao metal), Abjuração (fluxos interrompidos), Ocultação (névoa
com silhueta deslocada), Força (campo com filamentos), Energia positiva (emissão
ascendente) e Cura (filamentos convergentes). Os seis efeitos já revisados
mantêm seus renderizadores. A intensidade continua modificando geometria e
alcance; não se limita à transparência. Até três camadas, com ajustes próprios.

O módulo `forge-visual-audio.js` combina duas bases não musicais originais do
Sound (fogo e sônico) e síntese local para as demais 12 famílias. As duas bases
são servidas pelo próprio site, com cerca de 735 KB no total, buscadas apenas
ao ativar o som. Só cria AudioContext após clicar em Ativar som.
Volume inicial 25%; a intensidade individual altera ganho e filtragem de cada
voz. O envelope acompanha a fase da prévia, sem sincronizar cada gota ou faísca.
Pausa, aba oculta, ausência de arte, volume zero e efeitos zerados suspendem o
áudio. Saída da página fecha o contexto. Habilitação/volume não são persistidos
nem enviados ao My D&D; reabrir a página continua silencioso. PNG, GIF e WebP
permanecem sem áudio. O MP4 ganhou som opcional na revisão descrita abaixo.

Correções da interface: ranges não herdam padding/borda dos campos de texto;
a trilha termina nos centros do marcador, com percurso completo em 0–150% e
área de toque de 44 px. O volume usa o mesmo controle. O indicador guiado mostra
“1 de 3” em 0,75rem e mantém “Etapa 1 de 3” como nome acessível. Intensidades
continuam imediatamente acima de Arte e efeitos visuais.

Evidências locais: `_artefatos-agentes/forge-refinement/`. `controls/report.json`
verifica as 14 famílias em espada/escudo, alteração estrutural, independência
em zero e PNG idêntico na prévia/worker/fallback. `regression/report-fast.json`
contém a regressão do motor. `loops/` contém os oito GIF/WebP de quatro segundos;
`final-fields/` repete Abjuração, Força e Cura após o ajuste final de filamentos.
Os demais cinco não foram alterados nessa última revisão. `audio/report.json`
mede 14 sinais em 0/35/100/150%, mistura, silêncio e volume; os WAV permitem
escuta manual. Testes de sinal não substituem avaliação auditiva subjetiva. A ferramenta de
audição desta sessão não aceitou áudio de entrada; a sonoridade das novas bases
não foi avaliada por audição aqui.
Também cobre o ciclo real de ativação/pausa/retomada/fechamento, os extremos dos
sliders e etapas guiadas em Chromium, PT-BR/EN, 360/1440 px, quatro temas. Não
houve teste em telefone físico nem auditoria auditiva por ouvintes externos.

Comandos de reprodução (PowerShell, na raiz):

```powershell
python scripts/test_forge_audio.py
python scripts/test_forge_effect_controls.py --effects fire ice lightning abjuration concealment force positive healing --output _artefatos-agentes/forge-refinement/controls
python scripts/test_forge_liquids.py --effects fire ice lightning abjuration concealment force positive healing --output _artefatos-agentes/forge-refinement/loops
python scripts/test_forge_visual_media.py --fast --output _artefatos-agentes/forge-refinement/regression
docker exec dnd-tools-pr73-browser python manage.py test dnd.test_tools_forge_visual_ui dnd.test_forge_visual_catalog --noinput
```

Os 70 testes Django passaram. Os assets servidos em 8765/8873 foram comparados
byte a byte com o workspace em `served-assets.json`. Trabalho local, sem deploy.


### Correção após feedback auditivo do usuário

O usuário identificou que o primeiro sônico estava abafado e o fogo não parecia
fogo. Substituídas essas duas sínteses por tomadas originais do Sound: crepitação
com combustão para fogo; ataques de pressão com ressonância para sônico. Removido
o corte forte de agudos dessas famílias. Bases de 7,65 s, mono/24 kHz, junção de
350 ms e contenção suave de picos; originais WAV e continuação DAT preservados
privadamente em `_artefatos-agentes/forge-refinement/sound-originals/`. As bases
públicas ficam em `static/audio/forge/`, com hashes e processamento em
`provenance.json`. `scripts/build_forge_sound_loops.py` reproduz a preparação
usando os originais existentes, sem nova geração. Nenhuma melodia ou música.


Validação final adicional: `responsive-report.json` confirma teclado/arraste de
toque, independência e reabertura em PT-BR/EN, 360/390/1440 px, quatro temas.
`preserved-effects.json` confirma 12 quadros idênticos dos seis efeitos anteriores
em espada/escudo. `audio/load-recovery.json` comprova erro visível ao faltar WAV
e recuperação após nova ativação. As 14 famílias tiveram RMS crescente nas três
intensidades; pico da mistura testada de três efeitos a 150% foi 0,470, abaixo
da saturação digital. Estes são testes técnicos, não aprovação auditiva.


## Sônico com os dois arquivos fornecidos pelo usuário

O usuário rejeitou o sônico gerado e indicou duas referências locais. A prévia
agora oferece “Estilo do som” no controle individual de Sônico:

- Crescente cinematográfico: `sdanezis-heavy-trailer-tension-riser-2-597120.mp3`,
  6,024 s, estéreo, ativo por padrão.
- Transição tecnológica: `sdanezis-cinematic-high-tech-error-sound-transition-4-602385.mp3`,
  3,504 s, estéreo.

São cópias byte a byte dos arquivos fornecidos, não novas gerações ou arquivos
obtidos externamente. Hashes/origem em `static/audio/forge/provenance.json`.
O sônico ignora o filtro e a modulação periódica anteriores. Mantém o envelope,
o estéreo, a introdução, a cauda e o ciclo completo do arquivo escolhido; o áudio
não é acelerado para caber nos quatro segundos da animação. Ajustes fixos de
nível de 1,2/0,478 ajustam as bases, além da intensidade e volume geral.
Trocar a opção faz uma transição curta e reinicia apenas a voz sônica, mantendo
as demais vozes. Escolha sonora permanece nesta visita, não no contrato My D&D.
Os arquivos originais em Downloads e o sônico antigo versionado foram preservados.
O helper de reconstrução de WAVs conserva os registros das referências MP3.

Validação em `_artefatos-agentes/forge-sonic-reference/report.json`: dois ciclos
completos de cada referência, preservação de forma de onda (apenas ganho), estéreo,
introdução independente da fase visual, silêncio em zero e volume proporcional.
Mistura sônico/fogo/eletricidade a 150% verificada sem saturação; picos no relatório.
Prévia real em 390/1440 px, quatro temas, troca de opção sem reiniciar o fogo;
texto PT-BR e opções EN conferidos. A regressão geral de áudio também passou.
`served-assets.json` verifica os assets reais em 8765 e 8873. Esses são testes
funcionais/de sinal; não representam nova avaliação auditiva do assistente.

Reproduzir com os dois MP3s fornecidos:

```powershell
python scripts/test_forge_sonic_reference.py --reference "$env:USERPROFILE\Downloads\sdanezis-heavy-trailer-tension-riser-2-597120.mp3" --tech-reference "$env:USERPROFILE\Downloads\sdanezis-cinematic-high-tech-error-sound-transition-4-602385.mp3"
python scripts/test_forge_audio.py
```

Implementação local no checkout canônico, sem publicação em produção.


Ajuste após feedback: o crescente estava baixo. Seu ganho fixo passou de 0,267
para 1,2 (+13,05 dB), conservando o envelope original e os controles individuais.
A alternativa tecnológica mantém 0,478. Não foi aplicado nivelamento automático
que achatasse o crescendo. Mistura em volume/intensidade máximos revalidada.

## MP4 com som, veneno e interface — entrega de 28/12/2026

O MP4 pode incluir a mistura atual em AAC estéreo de 48 kHz, junto de H.264
640×640, 24 fps e quatro segundos. A opção explícita “Incluir som no MP4” usa
volume, intensidades e estilo sônico atuais, mesmo com a prévia pausada. Volume
zero gera uma faixa silenciosa; desmarcar a opção gera MP4 sem faixa de áudio.
PNG, GIF e WebP continuam sem som. A duração da animação permanece quatro
segundos: referências sonoras mais longas são recortadas, com saída suavizada.

`forge-visual-mp4-audio.js` usa WebCodecs e Mediabunny 1.66.8, distribuído
localmente com licença e procedência. Sem upload, microfone ou CDN. Navegador
sem codificador AAC/H.264 recebe indicação explícita e apenas a opção silenciosa;
não há queda silenciosa para um download sem som. Cancelamento libera a operação
para nova tentativa. O encoder anterior continua atendendo o MP4 silencioso.

Veneno usa agora uma base original de gotas viscosas, com pausas entre os
impactos, em `poison-drips-v1.mp3`. Procedência, processamento e hash constam no
manifesto de áudio. A intensidade controla o ganho; não há sincronização exata
entre cada gota visual e sonora. Não foi possível fazer audição pelo agente.

Rodapé do formulário agrupado em duas linhas: Voltar / posição / Continuar e
Atualizar item / Recomeçar. Tipografia herda o tema do site. Foram verificados
24 casos: PT/EN, 360/390/1440 px e quatro temas, com navegação entre etapas,
modo avançado, envio, alvos de toque e ausência de transbordamento.

Validação final local:

- `python scripts/test_forge_audio.py`: 14 famílias, isolamento, pausa, zero,
  volume, ativação explícita, dois idiomas, quatro temas e celular/desktop.
- `python scripts/test_forge_mp4_audio.py`: downloads reais inspecionados por
  ffprobe/ffmpeg; H.264 com 96 quadros e AAC estéreo. Correlação de 0,99996 entre
  a faixa decodificada e o som esperado. Mistura de três efeitos, volume zero,
  download sem áudio, cancelamento/repetição e indisponibilidade do codec.
- 70 testes Django de interface/catálogo visual passaram; regressão visual rápida
  aprovada. Evidências em `_artefatos-agentes/forge-mp4-audio/`,
  `_artefatos-agentes/forge-footer/` e `_artefatos-agentes/forge-sonic-reference/`.
- O usuário baixou o MP4 e confirmou que o som funcionou.

A confirmação local não certifica publicação. Produção exige revisão do commit,
CI aprovado, integração no master e execução do workflow oficial.
