# Equipamentos de Complete Arcane e Complete Divine

Publicação concluída e conferida em produção em 30/12/2026. Os dois livros não
tinham registros de equipamentos. A leitura dos capítulos EN/PT e das erratas
fornecidas resultou em 137 descrições-base e 163 registros, incluindo variantes
com preços próprios.

| Entrega | Complete Arcane | Complete Divine | Total |
| --- | ---: | ---: | ---: |
| Equipamentos EN/PT | 94 | 69 | 163 |
| Ilustrações originais disponíveis | 3 | 29 | 32 |

Também foram publicados cinco registros de regras compartilhadas, duas propriedades
de catálogo, 162 expressões de pré-requisitos e 50 notas bilíngues. Dezoito páginas
ausentes de magias foram preenchidas sem alterar seus outros campos ou traduções.
Alternativas de criação continuam alternativas; as condições não foram achatadas
em listas que exigem todas as opções.

- [Complete Arcane](https://dndtools.quest/pt-br/items/?rulebook__slug=complete-arcane&_filter=1)
- [Complete Divine](https://dndtools.quest/pt-br/items/?rulebook__slug=complete-divine&_filter=1)
- [Armadura das Folhas Mortas](https://dndtools.quest/pt-br/items/complete-divine--56/armor-of-the-fallen-leaves--2425/)
- [Tapete de Boas-Vindas](https://dndtools.quest/pt-br/items/complete-arcane--55/rug-of-welcome--2417/)

## Decisão solicitada sobre o tapete

A cópia EN imprime `Spd 0 ft.`; a edição PT-BR imprime `Desl. 9 m`, ambas na
página 150. Após contestação do usuário, a substituição inicial dos 9 m por zero
foi retirada. O catálogo adota **9 m / 30 pés nos dois idiomas**, com a divergência
documentada no corpo e nas duas notas existentes. A distância para comandos
continua separadamente em 9 m / 30 pés. A escolha é editorial e não foi apresentada
como errata oficial confirmada.

A correção foi transacional, pelos serviços canônicos: texto, tradução, requisitos
inalterados religados ao novo digest e revisão das mesmas notas. Propostas 49974,
49975 e 49976. Não houve duplicação de notas nem alteração dos outros 162 registros
novos. Os pacotes e recibos da publicação anterior permanecem históricos.

## Arte e exibição

As ilustrações utilizadas dos PDFs EN têm cerca de 72 dpi efetivos. As 32 artes
usam essa escala comum, sem ampliar pixels ou reconstruir detalhes. Proporções e créditos foram preservados;
dimensões variam com o desenho original. As três artes do Arcano mostram o item em
uso e estão identificadas como tal. Não foram inventadas imagens para outros itens.

A exibição usa tamanho natural, limites responsivos e altura máxima de 24rem.
Legendas, crédito, página e texto alternativo receberam as mensagens gettext PT-BR
ausentes. O layout e os cinco temas foram preservados.

No workspace, as entregas estão em `output/ilustracoes-equipamentos/complete-arcane/`
e `complete-divine/`, cada uma com PNGs em português, manifesto e galeria. Os ZIPs
separados são `complete-arcane-equipamentos-72dpi.zip` e
`complete-divine-equipamentos-72dpi.zip`, no diretório pai. Arquivos PHB/DMG anteriores
não foram substituídos.

## Verificação e preservação

| Verificação real | Casos | Falhas |
| --- | ---: | ---: |
| Páginas completas de equipamentos EN/PT após a correção final | 326 | 0 |
| Páginas completas de regras EN/PT | 10 | 0 |
| Bytes, dimensões e créditos de arte EN/PT | 64 | 0 |
| Filtros HTTP, comparando IDs com o banco | 134 | 0 |
| Edge EN/PT, desktop 1440px e celular 390px | 184 | 0 |
| Medições de imagens nos cinco temas | 640 | 0 |
| Edge adicional após correção do tapete e legendas | 20 | 0 |
| Medições adicionais de imagens/temas | 80 | 0 |

As submissões de filtros e seleções de tema foram reais, sem interceptação de
respostas. A comparação pública cobre todo o texto, tabelas/blocos, links,
pré-requisitos e notas; não se limita ao título ou início da descrição.

Os mesmos 1.414 IDs anteriores foram relidos com todos os campos, traduções,
relações, requisitos e notas: estado idêntico ao baseline
`142113ce2f7d8d5ab258e715d73a069924dc2a4e281316d405c5394b608f072a`.
O catálogo passou a 1.577 itens. PHB 3.5 conserva 73 armas e 21 armaduras, escudos e
acessórios. A correção final do tapete preservou também os outros 162 registros
novos e todos os dados usados nos filtros.

## Código e publicação

- [PR86](https://github.com/lagame/dndtools-1/pull/86): preservação editorial,
  ferramentas de curadoria e classificação; CI 52669824495/52669832287 verdes.
  Deploy oficial 52671505802, revisão `177f65460073ae539b9d6cfbaa51352491ca8abe`.
- [PR87](https://github.com/lagame/dndtools-1/pull/87): legendas PT-BR, receita do
  tapete e publicador de correção; CI 52675005827/52675036206 verdes. Deploy oficial
  52675859943, revisão `aa211b1685c2505fb370431c480a2a81b6e5e7be`.
- Ambos os deploys restauraram o backup de teste: 82 tabelas de conteúdo e 4.934
  magias. Checkout e contêiner tiveram integridade verificada nos 682 arquivos.
- Dry-runs, pacotes exatos e recibos imutáveis precederam os commits editoriais.
  A correção completa do tapete foi exercitada localmente com rollback antes de
  ser publicada. Nenhuma cópia direta de código substituiu o workflow oficial.
- Curadoria por Codex autorizada pelo proprietário; não se alega revisão editorial
  independente. Stashes e worktrees anteriores foram preservados. A automação
  diária de tradução não foi reativada.

| Pacote | SHA256 |
| --- | --- |
| Sete registros de apoio | `c1be489400eb5bda971804ebad1de3774cd21495247d9e79bf42c2684cbb4af2` |
| Dezoito páginas de magias | `5772bca8933265e2af3c4026faf879ee71edc8f3b59135876ac1784d2fdbc3ae` |
| Criação dos 163 equipamentos | `d7d5ef173f2c5947003c3a97face770d3ef93d2c621b020c4a437b75e4bafbf2` |
| Manifesto das 32 artes | `31b787c78302b0fe82fecf0f2bed862020d6ef1b252bedbd644d440f09386d23` |
| Criação das 50 notas | `8128c58f164447eeceaf681fbbd9e0e3181d624cc8b315ee7a895b48d3cb1129` |
| Correção posterior do tapete | `c24ede216801ff80d15fde0eee811bfb10fa9a13569a3c9e48e78fe29f55069e` |

## Artefatos e limites

`output/curadoria-equipamentos-complete-arcane-divine/` contém `RELATORIO-FINAL.md`,
`fechamento.json`, `CONFERENCIA-EDITORIAL.md`, fontes, extratos comparados EN/PT,
pacotes, recibos, exportações recentes e QA. Os relatórios mostram antes/depois por
entrada e página: 109 registros de ajuste, incluindo leitura/OCR, terminologia,
omissões e regras; não são 109 erros distintos de regras. Pesos explícitos seguem
a convenção do catálogo de 0,45 kg/lb, com libras originais no corpo; pesos ausentes
não foram inventados.

Continuam explícitas as ambiguidades que as fontes fornecidas não resolvem:
três nomes de magia não definidos no Cajado da Encarnação, sobreposição de exatamente
6 DV no Aroma da Morte Coagulada e exemplo geral de Dawnstar incompatível com sua
entrada específica. A errata oficial de Hunting Spirits foi aplicada aos nomes
phantom bear/wolf e identificada como errata oficial. Não foram presumidas
equivalências com magias de outros livros nem disponibilidade garantida de relíquias
em loja. Perfis adicionais da Forja e navegação dedicada a cajados são oportunidades
fora deste lote, registradas no [roadmap](roadmap-ferramentas.md).
