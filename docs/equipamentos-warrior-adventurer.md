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
Os 243 equipamentos novos e os dois complementos já foram publicados. As 48
associações de artes também foram publicadas. As 72 notas finais foram publicadas em 36 registros, com digests atuais EN/PT.
A conferência pública usa uma nova exportação, não somente os testes locais.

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

49 recortes originais separados, em escala comum de 72 dpi, sendo 47 identificados
para associação ao catálogo. São 48 vínculos: a figura das ferramentas de longo
alcance serve às variantes normal e obra-prima do mesmo objeto, sem inferir
qualidade pela imagem. Dois formatos genéricos de cápsula para arma não
identificam o reagente e permanecem sem associação a uma cápsula específica.
Figuras de comparação não substituem artes existentes de outros livros.

Os recortes preservam proporções e a escala da página inglesa. A cópia PT do
Frasco do Último Suspiro oferece raster 400×662, mais nítido que o inglês 174×288;
ela é reduzida aos limites equivalentes da figura EN, sem ampliar pixels. Recortes
poligonais excluem objetos vizinhos; não reconstituem partes encobertas.
Fontes, coordenadas, créditos, dimensões, hashes e DPI estão em `artes/recortes.json`.
Crédito individual desconhecido não é atribuído por suposição.

## Evidências técnicas

PR #89, commit integrado `f45c8f245c2eb044ccbe2ee88e7a88a2ef616109`, CI aprovado
e deploy oficial 52693850479 concluído. Backup verificado por restauração de 82
tabelas de conteúdo e 4.934 magias. A correção de texto preserva NULL/nomes de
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
confirmou que apenas esses dois registros eram afetados. Correção integrada na PR #91 como 1ceda086d17c9a12b031c77ccd0a6d45acb2029e,
com CI 52706214568 aprovado e deploy oficial 52707048983 concluído. O backup
foi verificado por restauração de 82 tabelas de conteúdo e 4.934 magias.

Os complementos de Maul/Scourge foram inicialmente rejeitados pela trava após
o salvamento canônico normalizar travessões novos para a representação Textile.
A transação foi revertida; leitura nova confirmou os registros integrais intactos
e zero propostas persistidas. Os pacotes v2 normalizam somente a nova tabela;
o parágrafo inglês anterior permanece idêntico. Ambos passaram por salvamento
local integral com rollback e foram publicados pelos serviços canônicos. O
publicador agora confere a normalização antes de qualquer proposta, inclusive
no dry-run, para impedir a repetição dessa falsa prontidão.

Um pacote final de 29 complementos foi preparado e passou por publicação canônica
local com rollback. Ele inclui a proficiência do cabeçalho das tabelas em cada
um dos 24 registros de armas/munição (dardos seguem a zarabatana, sem inventar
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
Este pacote substitui o rascunho anterior de três metadados e foi publicado
no recibo acabamentos-commit.json. As 72 notas finais, em 36 registros EN/PT,
foram vinculadas somente depois dessas 29 correções e publicadas no recibo
notas-commit-v3.json. Textos, hashes e fontes finais estão nas revisões v4 e
revisao-notas-v3-vinculadas.json; os pareceres anteriores permanecem históricos.


## Entrega e conferência final

A comparação integral de 490 páginas, 200 cenários de filtros, 96 verificações de
bytes de imagem e oito páginas de regras auxiliares passou sem falhas. A calculadora
passou nos oito cenários dos dois pergaminhos com componentes caros, nos dois
idiomas e tamanhos de tela, preservando as alterações manuais de preço.

Os resultados de navegador estão em `qa-browser.json` e `qa-notas-expandidas.json`
no diretório desta rodada. Incluem os cinco temas, abertura real das notas e a
adaga 312/arco curto 2133 dos prints. As amostras visuais confirmaram 145×54px e
65×292px, respectivamente, iguais às dimensões nativas dos arquivos. O relatório
consolidado fica em `RELATORIO-FINAL.md`, junto dos recibos e exportações finais.

Os filtros HTTP compararam os IDs completos: Livro do Jogador 3.5 com 73 armas e
21 armaduras/escudos/acessórios; Guerreiro com 22 armas e 3 armaduras/escudos;
Aventureiro com 12 armas. A página pública de armas do Guerreiro já retorna 22.

Entrega em `output/ilustracoes-equipamentos/complete-warrior/` e
`complete-adventurer/`, com manifestos completos e CSV de fontes/créditos. Os ZIPs
`complete-warrior-equipamentos-72dpi.zip` e `complete-adventurer-equipamentos-72dpi.zip`
contêm 20 e 29 PNG, respectivamente. Todos os 49 hashes, dimensões, 72 dpi e CRC dos
ZIPs foram conferidos. Dois diagramas genéricos permanecem sem associação.

Preservação final: 1.575 registros anteriores integralmente idênticos, 243 criações
comparadas aos pacotes exatos, 29 atualizações revisadas, 72 notas atuais, 70 alterações
somente de página, 172 árvores de criação ativas e 4.934 magias. `validacao-estado-final.json`
e `qa-metadados-finais.json` registram a comparação completa de dados e relações.
Uma oportunidade de leitura das tabelas no celular foi registrada no backlog;
ela não altera os filtros nem a resolução das imagens.
