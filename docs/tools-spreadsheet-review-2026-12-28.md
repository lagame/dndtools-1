# Conferência da planilha Troll Wizard v12

Arquivo fornecido por Ronassic: `Troll Wizard's Magic Item Creation Spreadsheet_v12.xls`.
SHA-256: `b8ec1ceb5129eacdd0a71061d0ae3a851acc65a98ee2f11ed7921e70808324ca`.
Leitura das 13 abas por xlrd e das fórmulas pelo Excel em instância separada,
somente leitura, macros/eventos e atualização de links desativados. Fechada sem
salvar. Hash original reconferido. Não se trata de certificação integral de todas
as combinações ou controles; não foram executados cenários de recálculo no arquivo.

## Erros confirmados nas fórmulas

| Local | Observação | Regra conferida |
| --- | --- | --- |
| Scrolls!H27 | Arredonda H24/1000; H24 é metade do preço-base mais componentes. Um pergaminho de 1.125 po, sem componentes, daria 1 dia. | Usa preço-base: 2 dias. DMG 282, 287. |
| Wands!H28 | Divide o custo pela metade em H25 por 1000. Uma varinha de 11.250 po daria 6 dias. | Usa preço-base: 12 dias. DMG 282, 288. |
| Potion!I27 | Calcula dias a partir do custo de fabricação. Componentes caros podem aumentar os dias. | Poção leva 1 dia pela regra normal. DMG 286. |
| Wands!H25, H22, H31 | H25 omite os componentes materiais; H22 acrescenta o XP da magia só uma vez. H31 considera 50 usos no preço de venda. | Fabricação também paga componentes materiais e XP para 50 cargas. DMG 288. |
| Staves!P50, Y50 | P50 divide o preço total, incluindo suporte e componentes, por dois; Y50 calcula XP sobre o total incluindo o suporte. | Separar base mágica, suporte e componentes pagos integralmente. DMG 287. |
| Staves!AH50; Wondrous!S43 | A primeira deixa dias fracionários; a segunda usa arredondamento comum e pode retornar zero. | Arredondar para cima, mínimo de 1 dia. DMG 282. |

Exemplos acima são avaliações das fórmulas inspecionadas, não resultados de edição
ou recálculo de uma cópia da planilha. A aba D20 Modern não pertence ao escopo D&D 3.5.

## Ideias aproveitáveis e cobertura

- Lista de vários efeitos e escolha de afinidade: incorporadas à combinação de
  itens vestidos, com componentes explícitos, antes/depois, exceções MIC 6–11 e
  proteção contra cobrar duas vezes um acréscimo já incluído no preço de referência.
- Separação de criação, compra, XP e dias: já presente; as falhas de tempo e
  componentes da planilha foram incluídas na revisão das regras da ferramenta.
- Cajados com várias magias e cargas por uso: oportunidade futura. Exige fórmula
  própria, NC mínimo, componentes por uso, custos de suporte e referências reais.
- Forja com materiais especiais, propriedades de bônus equivalente e preço fixo:
  já prevista; incorporar sinergias e pré-requisitos do MIC antes de habilitar.
- Efeitos por palavra de comando, contínuos, duração e usos por dia: oportunidade
  futura de estimativa para o mestre; fórmulas não garantem o preço de qualquer item.
- Reserva de criação e descontos de Eberron: oportunidade futura, dependente de
  conferir classe/talentos nas fontes; não aplicar descontos genéricos escondidos.

Fontes: Dungeon Master's Guide Premium, pp. 282–288; Magic Item Compendium Premium,
pp. 232–234; [SRD 3.5: Creating Magic Items](https://www.d20srd.org/srd/magicItems/creatingMagicItems.htm).
A planilha inspira recursos; não substitui os livros e suas regras específicas.
