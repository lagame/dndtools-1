# Forja Visual: motor e exportações locais

Estado em 28/12/2026: implementação local, sem commit, merge ou implantação
executados por esta frente. O motor de regras é independente da aparência.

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
executou a prova final; a variante `--fast` ainda não foi executada separadamente.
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
