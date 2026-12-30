# Equipamentos do Guerreiro e do Aventureiro

Esta rodada mantém o workspace canônico e usa os PDFs EN/PT da biblioteca local,
com hashes em `output/curadoria-equipamentos-proxima-etapa-20261230/fontes.json`.
As fontes portuguesas reordenam entradas e mudam a paginação: a correspondência
foi feita pelos títulos e pelo conteúdo, não pela posição da entrada.

## Cobertura e publicação

O inventário contém 245 variantes: 46 de Complete Warrior, incluindo Maul e
Scourge já existentes, e 199 de Complete Adventurer. São 243 registros novos;
as duas armas antigas conservam seus IDs e recebem complemento das estatísticas
da tabela. O Aventureiro inclui 8 poções/óleos, 52 pergaminhos arcanos,
32 divinos e 13 varinhas. Não foram inventadas variantes de classe/NC ausentes
das tabelas. Instrumentos são as versões obras-primas descritas pelo capítulo.

As sete entradas de apoio já foram publicadas pelos serviços canônicos:
regras61–64, propriedade11 e ativações18–19. As páginas de 70 magias também foram
conferidas e preenchidas, conservando textos, relações e traduções existentes.
Os243 equipamentos novos e os dois complementos já foram publicados. As48
associações de artes também foram publicadas. Notas e QA público final continuam
em execução nesta revisão; validação local não substitui a conferência pública.

## Critérios de curadoria

- Separar propriedades, materiais, equipamento mundano, peças mágicas e
  variantes com preços diferentes. O acréscimo de um material não é preço de
  uma peça completa. Pré-requisitos de uso não viram talentos de criação.
- Preservar os dois sentidos de Imobilização da tradução oficial, distinguindo
  a manobra trip de pinned pelo contexto. Não substituir toda ocorrência.
- Aplicar a errata oficial do Gládio: +1 de esquiva. Para cálculos e diferenças
  entre edições, usar notas de contexto, sem inventar uma errata oficial.
- Hindsight: 3.825 PO de base + diamante de1.000 PO =4.825 PO; criação2.912,50 PO,
  153 XP e4 dias. Nightstalker’s Transformation:1.125+poção300=1.425 PO;
  criação862,50 PO,45 XP e2 dias. O componente é fornecido ao escrever, não ao ler.
- A faixa de furacão da prata segue o DMG95 (75–174mph); o Guerreiro imprime
  75–154mph. A condição é cowering, não frightened. Registrar a comparação na nota.
- A Lança Guerrilheira imprime custo16.302 PO. A fórmula do DMG e a lança curta
  obra-prima de301 PO resultam em16.301 PO; registrar como cálculo, não errata oficial.

Os pré-requisitos completos incluem condições de raça/classe/perícia e talentos
adicionais na expressão revisada. O campo legado `required_feats` continua
reservado aos talentos de criação; Combat Casting permanece na expressão completa.

## Artes

49 recortes originais separados, em escala comum de72dpi, sendo47 identificados
para associação ao catálogo. São48 vínculos: a figura das ferramentas de longo
alcance serve às variantes normal e obra-prima do mesmo objeto, sem inferir
qualidade pela imagem. Dois formatos genéricos de cápsula para arma não
identificam o reagente e permanecem sem associação a uma cápsula específica.
Figuras de comparação não substituem artes existentes de outros livros.

Os recortes preservam proporções e a escala da página inglesa. A cópia PT do
Frasco do Último Suspiro oferece raster400×662, mais nítido que o inglês174×288;
ela é reduzida aos limites equivalentes da figura EN, sem ampliar pixels. Recortes
poligonais excluem objetos vizinhos; não reconstituem partes encobertas.
Fontes, coordenadas, créditos, dimensões, hashes e DPI estão em `artes/recortes.json`.
Crédito individual desconhecido não é atribuído por suposição.

## Evidências técnicas

PR89, commit integrado `f45c8f245c2eb044ccbe2ee88e7a88a2ef616109`, CI aprovado
e deploy oficial52693850479 concluído. Backup verificado por restauração de82
tabelas de conteúdo e4.934 magias. A correção de texto preserva NULL/nomes de
arquivo de mídia. Componentes consumidos são estruturados e separados do preço
base pela calculadora antes dos custos de PO/XP/dias.

609 testes Django passaram. Onze testes de extração/requisitos incluem os preços
dos dois pergaminhos, variantes explosivas e semântica dos traços na munição.
O fluxo editorial real publicou os243 itens, suas traduções e árvores em uma
transação local revertida, com contagens restauradas. Apoios e70 páginas também
passaram por publicação canônica local com rollback. A linha de base de1575 itens
fora das duas correções planejadas tem SHA-256
`de5e5157a4866f00dc827ad8659ce67edf3459a0a8ecfa3004345fc96174bee9`.

A revisão de fonte e do pacote foi realizada nesta sessão sob autorização direta
do proprietário. Isso não representa um parecer independente. Recibos de produção
são imutáveis; divergência de estado exige nova leitura/revisão antes de repetir.

## Conferências adicionais encontradas durante a publicação

O filtro público de armas do Guerreiro retornou20 resultados, embora22 registros
satisfaçam a definição de arma. Os IDs2524 (Buckler-Axe) e2536 (Tortoise Blade)
também são escudos e ficaram fora por causa da prioridade da categoria usada
no breadcrumb. A correção permite que armas/escudos apareçam nas duas listas,
mantendo uma categoria principal no detalhe. A comparação em todo o catálogo
confirmou que apenas esses dois registros eram afetados. Mudança ainda depende
do CI/master/deploy oficial na revisão atual.

Os complementos de Maul/Scourge foram inicialmente rejeitados pela trava após
o salvamento canônico normalizar travessões novos para a representação Textile.
A transação foi revertida; leitura nova confirmou os registros integrais intactos
e zero propostas persistidas. Os pacotes v2 normalizam somente a nova tabela;
o parágrafo inglês anterior permanece idêntico. Ambos passaram por salvamento
local integral com rollback e foram publicados pelos serviços canônicos. O
publicador agora confere a normalização antes de qualquer proposta, inclusive
no dry-run, para impedir a repetição dessa falsa prontidão.

Um pacote final de29 complementos foi preparado e passou por publicação canônica
local com rollback. Ele inclui a proficiência do cabeçalho das tabelas em cada
um dos24 registros de armas/munição (dardos seguem a zarabatana, sem inventar
uma proficiência separada). Também corrige duas qualificações PT: Derrubada
permite armas de ataque à distância, sem a restrição adicional a disparo;
Explosiva pode afetar o usuário conforme a área/distância, sem atingi-lo
automaticamente em todo golpe corpo a corpo. As duas variantes mantêm seus preços.

Os broches Badge of Valor e Medal of Gallantry ocupam o
pescoço pela regra explícita do DMG214; o título PT de Scourge passa a
“Flagelo (açoite)”, mantendo o termo do PDF e o alias anterior pesquisáveis.
Textos completos, valores, mídia, relações e árvores de criação permanecem
preservados. O publicador recusa alterações EN de descrição com árvore de criação:
nesses casos é necessário o publicador completo que revincula a expressão revisada.
Este pacote substitui o rascunho anterior de três metadados e ainda aguarda
publicação nesta revisão. As notas finais agora são72, em36 registros EN/PT.
