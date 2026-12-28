# Plano: ferramentas de jogo do D&D Tools

Ideia trazida pela comunidade em 27/12/2026: calculadora de atributos, criação de
pergaminhos e itens mágicos, e uma forja de armas no estilo da
[Forja de Armas do Tormenta](https://trpg.orcnroll.com/forjadearmas/). As três
ferramentas seguem as regras do D&D 3.5 e aproveitam o catálogo: cada opção escolhida
leva à página do registro, em português e inglês, com o livro de origem.

## Situação

As etapas 0, 1 e 2 estão implementadas em `/tools/` (`/pt-br/tools/`): índice,
criação de itens (pergaminho, poção, varinha e item mágico pelo preço) e calculadora de
atributos. A ampliação inclui `/tools/item-upgrades/`: efeitos comuns, substituição
por versão mais forte e combinação de vários efeitos, conforme o Magic Item Compendium.
A etapa 3 agora está implementada localmente em `/tools/forge/`: motor, dados
auditados, configuração, comparação e exportação de ficha. A integração visual
e o salvamento autenticado estão em execução antes da publicação; veja
`forge-rules.md`, `forge-data-audit.md` e `forge-visual-integration.md`.

Decisões tomadas na implementação:

- **Ferramentas** fica no topo do menu, depois de **Itens**; a Forja tem rota própria.
- Classes fora da tabela do Livro do Mestre usam a progressão do mago para o nível de
  conjurador mínimo como estimativa, marcada para conferência, sem aprovação automática.
  Swordsage, warblade e crusader ficam de fora (manobras).
- Componentes materiais caros e custo em XP são informados pelo usuário; a ferramenta avisa
  quando a magia tem componente de XP ou cita preço em po na descrição.
- A rolagem 4d6 ficou para depois.
- Trocar o item selecionado carrega seu preço e limpa parcelas da seleção anterior;
  ajustes manuais posteriores permanecem na URL compartilhável.
- Poções verificam alcance e cabeçalho de alvo/área/efeito. Cabeçalhos incompletos ou
  mistos exigem conferência; óleos não fazem parte desta calculadora. A exceção explícita
  de *shield other* segue o Livro do Mestre, p. 286.
- Combinações inválidas ou não confirmadas não exibem preço, XP ou dias de criação.
  Compatibilidade do formato não equivale a validar a ficha do criador.
- Custos específicos publicados do item têm destaque próprio, usando a tradução
  atual quando disponível. Valores manuais em po aceitam centésimos.

## Melhorias do Magic Item Compendium

- Tabela 6–11 completa (45 incrementos): bônus de deflexão, armadura, melhoria na
  armadura natural, seis atributos, resistência a energia e testes de resistência.
- Restrições de espaço no corpo e a nota que proíbe acrescentar bônus de armadura a
  itens que já dão armadura/escudo não mágicos. Salvaguardas para itens sem espaço
  vestível confirmado e incompatibilidades entre as duas fichas selecionadas.
- Melhoria cobra a diferença; efeitos comuns não recebem acréscimo de 50%.
- Combinação de vários efeitos no mesmo item: lista explícita de componentes,
  classificação existente/novo e preço individual. O efeito ordinário mais caro
  não recebe acréscimo; os demais recebem 50%. Bônus MIC 6–11 ficam fora desse
  acréscimo. Comparar totais antes/depois e conferir o preço atual informado.
- Afinidade do espaço do corpo conferida segundo DMG 288. A mudança de espaço não
  implica automaticamente afinidade inadequada. Normalizar o multiplicador já
  incluído no preço de referência antes de aplicar o destino; não duplicar 50%.
  Afinidade não conferida impede o resultado. Anéis não usam essa tabela de
  afinidade de itens maravilhosos. A combinação personalizada é uma estimativa.
- Controles para adicionar/remover efeitos, até 20 por formulário (limite técnico,
  não de regra). Componentes extras podem ser informados com nome e referência.
  Duas buscas de catálogo preenchem as primeiras referências. Não reutilizar a
  fórmula para armas, armaduras, consumíveis, itens sem espaço ou custos extras.
- A [revisão da planilha Troll Wizard](tools-spreadsheet-review-2026-12-28.md)
  registra erros encontrados e ideias para cajados, usos por dia, materiais e
  talentos de Eberron. Esses módulos não estão habilitados nesta entrega.
- O usuário escolhe os registros do catálogo; suas fontes e URLs permanecem
  distintas. Campos não disponíveis podem ser informados a partir do livro.
- Explicação separada de preço para contratação, ouro do criador, XP e dias de
  oito horas. Talentos e magias têm links somente quando encontrados no catálogo 3.5.
- Divergência documentada no exemplo de Destreza da p. 234: 12.000 po / 1.000 po por
  dia dá 12 dias; o exemplo imprime oito. Seguir a regra e a tabela, com explicação
  expansível. Não foi localizada correção desse ponto na errata local consultada.

## O que já existia

Levantamento feito em produção em 27/12/2026.

| Dado | Situação |
| --- | --- |
| Itens mágicos | 971 registros; 943 com preço e 942 com nível de conjurador |
| Aprimoramentos de armas e armaduras | 263 registros; 200 com bônus equivalente e 62 com preço fixo |
| Itens mundanos | 89 registros, sem dano, crítico, CA ou penalidades em campos próprios |
| Magias por classe | `SpellClassLevel` informa o nível da magia para cada classe |
| Raças | 160 registros com ajustes de atributo em `Race.str` … `Race.cha` |
| Custo de criação | `item_detail` calcula metade do preço, 1/25 em XP e 1 dia por 1.000 po |

O cálculo de custo de criação está dentro da view e divide o preço inteiro, inclusive a
parte obra-prima e o material, que o criador paga integralmente.

## Princípios

- **Uma única fonte das regras.** As fórmulas ficam em um módulo Python puro, por exemplo
  `dnd/tools/pricing.py` e `dnd/tools/abilities.py`, coberto por testes. As páginas e um endpoint JSON usam esse
  módulo; o JavaScript apenas envia as escolhas e exibe a resposta. Nenhuma fórmula é
  duplicada no navegador.
- **Funciona sem JavaScript.** Cada ferramenta é um formulário GET renderizado pelo
  servidor. O JavaScript melhora a experiência, recalculando sem recarregar a página.
- **Sem armadilha para robôs.** As combinações de parâmetros são infinitas. A página base
  de cada ferramenta pode ser indexada; resultados com parâmetros recebem `noindex`,
  `canonical` para a página base e links internos com `rel="nofollow"`, como no caso de
  `/language/`.
- **Bilíngue desde o início.** Rotas em `/tools/…` e `/pt-br/tools/…`, textos com
  `gettext`, nomes vindos das traduções publicadas.
- **Fontes visíveis.** Cada resultado mostra a regra usada e a página do livro.

## Etapa 0: base comum

- Criar o módulo de regras e seus testes.
- Mover o custo de criação atual de `item_detail` para o módulo, separando a parte
  mágica da parte obra-prima e do material.
- Criar a entrada **Ferramentas** no menu e a página que lista as ferramentas.
- Aplicar a política de indexação descrita acima e testá-la.

Tamanho: pequeno.

## Etapa 1: criação de itens

**Pergaminhos, poções e varinhas.** Escolher a magia e a classe do criador. A ferramenta
usa o nível da magia daquela classe, o nível de conjurador mínimo da classe para esse
nível de magia e calcula:

- pergaminho: nível da magia × nível de conjurador × 25 po;
- poção: × 50 po; varinha: × 750 po;
- magias de nível 0 contam como ½;
- componentes materiais caros e custo em XP somados conforme o tipo de item;
- custo de criação: metade do preço, 1/25 em XP e dias de trabalho.

Avisar quando a magia não é elegível: poções até o 3º nível, varinhas até o 4º, e as
demais restrições do Livro do Mestre. A página de cada magia ganha o atalho
“Calcular pergaminho, poção ou varinha”, já preenchido.

**Itens mágicos.** A página de cada item mostra o custo de criação pelo módulo comum,
com a decomposição: ouro, XP, dias e a parte paga integralmente.

Tamanho: pequeno a médio.

## Etapa 2: calculadora de atributos

- Compra de pontos com a tabela do Livro do Mestre (8 = 0 … 18 = 16) e orçamentos
  15, 22, 25, 28 e 32, além de valor livre.
- Ajustes raciais das 160 raças do catálogo, com link para cada raça.
- Modificadores resultantes e aviso de valores fora da tabela.
- Opcional: rolagem 4d6 descartando o menor, com registro das rolagens.

Tamanho: pequeno.

## Etapa 3: forja de armas e armaduras

Curadoria realizada para o motor atual, com cobertura e limites nos relatórios:

1. **Tabela de armas** do Livro do Jogador: preço, dano por tamanho, crítico, incremento
   de distância, peso, tipo de dano e categoria (simples, comum, exótica; leve, uma mão,
   duas mãos; corpo a corpo ou distância; arma dupla; munição).
2. **Tabela de armaduras e escudos**: preço, bônus na CA, bônus máximo de Destreza,
   penalidade de armadura, falha de magia arcana, deslocamento e peso.
3. **Materiais especiais** do Livro do Mestre e suplementos: adamante, ferro frio, madeira
   negra, couro de dragão, mitral e prata alquímica, com as regras de preço por tipo de
   arma ou armadura.
4. **Auditoria dos 263 aprimoramentos**: bônus equivalente ou preço fixo, restrições
   (corpo a corpo, distância, tipo de dano), incompatibilidades e pré-requisitos
   (`synergy_prerequisite`).

Cada linha registra o livro e a página. Os nomes em português seguem o glossário.

Regras de preço que a forja aplica:

- obra-prima: +300 po em armas, +150 po em armaduras e escudos, 6 po por munição;
- bônus total (melhoria + aprimoramentos) ao quadrado × 2.000 po para armas e × 1.000 po
  para armaduras; melhoria entre +1 e +5; total até +10;
- aprimoramentos de preço fixo somados à parte;
- armas duplas com cada extremidade calculada separadamente;
- munição precificada por lote de 50;
- tamanho da arma ou armadura conforme o Livro do Jogador.

A interface segue a ordem da forja do Tormenta: item base, material, tamanho, bônus de
melhoria e aprimoramentos. Mostra o preço, o custo de criação, o nível de conjurador e
os links para cada registro.

Tamanho: médio a grande, principalmente pela curadoria dos dados.

## Testes de referência

| Caso | Resultado esperado |
| --- | --- |
| Espada longa +1 flamejante | 15 + 300 + 8.000 = **8.315 po** |
| Custo de criação da mesma espada | 315 + 4.000 = **4.315 po**, 320 XP, 8 dias |
| Pergaminho de bola de fogo, mago | 3 × 5 × 25 = **375 po** |
| Poção de curar ferimentos leves, clérigo | 1 × 1 × 50 = **50 po** |
| Varinha de curar ferimentos leves, clérigo | 1 × 1 × 750 = **750 po** |
| Atributos 15, 14, 13, 12, 10, 8 | **25 pontos** |

Os testes também cobrem as restrições, a política de indexação, os dois idiomas e a
página sem JavaScript.

## Decisões em aberto

- O menu já foi definido: **Ferramentas**, depois de **Itens**.
- Salvar criações em **Meu D&D** e compartilhar por link.
- Exportação para Roll20 ou para fichas, como na forja do Tormenta.
- Tratamento de itens de livros 3.0 nas ferramentas, que seguem as regras 3.5.
