# Ilustrações e registros de equipamentos — PHB e DMG 3.5

Entrega de 29/12/2026 no workspace canônico. Fontes são exclusivamente os PDFs
locais fornecidos pelo usuário. O pedido inicial de uma amostra foi ampliado
expressamente para o lote de ilustrações, seu cadastro e criação dos registros
ausentes. Não extrapolar esta autorização para outros livros ou automações.

## Resultado publicado

| Livro | Registros anteriores preservados | Novos EN/PT-BR | Total | Registros com arte original |
| --- | ---: | ---: | ---: | ---: |
| Livro do Jogador / PHB, ID 6 | 60 | 74 | 134 | 125 |
| Livro do Mestre / DMG, ID 4 | 110 | 17 | 127 | 17 novos |

A lista PHB passou a incluir 73 armas e 21 armaduras, escudos e acessórios. Parte
da ausência era cadastro incompleto; manoplas, sabre e cravos de escudo também
existiam mas ficavam fora das listas por seus campos de classificação. Comparação
com os backups de 15/11 e 22/12 não encontrou IDs históricos ausentes. Isso não
estabelece o estado anterior ao backup mais antigo.

Os 91 novos registros têm regras e nomes completos EN/PT-BR, com referências de
página próprias em cada idioma. Isso não traduz automaticamente os 170 registros
anteriores. Há 14 expressões estruturadas de criação no lote DMG, preservando
alternativas de magias. Cota de malha élfica é mundana; dois artefatos não receberam
preço ou requisitos de fabricação inventados.

## Critérios de imagem

127 PNGs PHB e 17 PNGs DMG, separados por categoria em galerias e ZIPs. Todos têm
150 DPI e escala gráfica de referência comum, respeitando proporções. Isso não
define dimensões físicas oficiais entre desenhos. A amostra histórica adaga.png
permanece intacta, separada da coleção padronizada. Não redesenhar nem reconstruir
áreas cobertas. Conjuntos sobrepostos ficam como publicados.

Na página do catálogo, imagens mantêm tamanho natural quando pequenas e reduzem
proporcionalmente para a largura disponível ou altura de 24rem. O clique permite
examinar a arte. Não forçar todas a um quadrado ou aumentar amostras raster para
simular detalhe. A mesma arte genérica pode representar variantes somente quando
a fonte confirma a identidade e a legenda explicita a limitação; cravos de escudo
usam um escudo de madeira com cravos como exemplo, sem inferir tamanho leve/pesado.

Não há desenho individual correspondente para seis novos registros PHB: sai,
boleadeira, escudo leve de madeira, escudo leve de aço, escudo pesado de madeira e
cravos de armadura. Permanecem sem arte substituta. Os 17 DMG cobrem as artes de
equipamentos identificadas nestes PDFs, incluindo famílias ilustrativas de poções
e pedras iônicas, não todos os itens mágicos sem ilustração do livro.

## Ferramentas reutilizáveis

- `scripts/extract_phb_equipment_illustrations.py` e
  `scripts/extract_dmg_equipment_illustrations.py`: extração local, manifestos,
  galerias, contatos de revisão e ZIP. `--record-visual-review` exige leitura real
  dos PNGs; hashes diferentes invalidam a revisão anterior.
- `scripts/build_equipment_catalog_package.py` e
  `scripts/build_dmg_catalog_package.py`: rascunhos com fonte, tabelas e comparação
  EN/PT. Ler contra o PDF antes de congelar o pacote. Não executar novamente sobre
  pacotes finais para substituir uma revisão já publicada.
- `scripts/publish_equipment_catalog.py`: criação pelo importador editorial
  canônico, tradução por propostas e aprovação do proprietário, requisitos pela
  API editorial estruturada. Não instala código na aplicação.
- `scripts/publish_item_original_art.py`: transporta somente JSON/PNGs para o
  comando oficial de importação de arte já implantado.
- `scripts/publish_item_translation_pages.py`: adiciona página PT sem modificar
  regras, campos EN ou relações. `scripts/publish_item_context_notes.py`: publica
  contexto bibliográfico pelo serviço canônico de notas.
- `scripts/export_item_publication.py`, `scripts/verify_item_publication.py`,
  `scripts/verify_item_art_publication.py` e
  `scripts/verify_equipment_catalog_browser.py`: leitura do banco e páginas
  públicas, texto integral, estrutura, links, notas, páginas, mídia e layout.

Os publicadores começam em dry-run. Escrita exige hash exato do pacote revisado,
prova de backup restaurado do mesmo destino e novo arquivo de recibo. Preservam
campos, relações e traduções anteriores por comparação integral antes/depois.
Recibos de falha são imutáveis. Não repetir criação dos 91 registros já publicados.
`publication_transport_receipt.py` grava a identidade antes de iniciar SSH. Timeout,
desconexão ou resposta inválida preservam saída parcial e estado não confirmado;
reconciliar banco/recibo remoto antes de qualquer nova tentativa. A extração PHB
também funciona em pasta vazia; a amostra histórica só entra no ZIP quando existe.
As notas são contexto bibliográfico da curadoria, sem atribuir revisão humana
independente ou errata oficial à editora.

## Evidências e continuidade

Artefatos locais ficam em `output/ilustracoes-equipamentos/`, fora do Git: galerias,
dois ZIPs, manifestos, fontes e os relatórios em `catalogo/novos-registros/`.
O pacote PHB final é `phb-publicacao-v2.json`; DMG é `dmg-publicacao.json`.
`novos-export-definitivo.json` permite comparar as 182 páginas públicas, incluindo
14 notas EN/PT. Os hashes dos pacotes, recibos e fontes estão nos relatórios finais.

Correções de apresentação e estrutura foram publicadas exclusivamente pelos PRs
#79–#82 e workflow oficial. Último código da aplicação implantado:
`020885c25c966c159a57ebea1d55cbe57af86654`, run `52448592920`, com backup restaurado
verificado. Ferramentas desta documentação não exigem cópia no contêiner.
