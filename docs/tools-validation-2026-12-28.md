# Ferramentas: integração do PR #73 em 28/12/2026

## Escopo

Índice bilíngue, calculadoras de criação de pergaminhos/poções/varinhas e de itens
pelo preço, compra de atributos, ajustes raciais e melhorias de itens do Magic Item
Compendium (efeitos comuns, versões mais fortes, múltiplos efeitos e afinidade).
A forja continua planejada.
Esta entrega não publica traduções, não altera registros do catálogo e não ativa
o tradutor diário.

## Integração e preservação

Registro histórico: trabalho realizado em `dndtools-tools`, branch `feat/game-tools`.
Depois desta avaliação, código e artefatos foram consolidados no workspace
canônico `dndtools`; a continuidade atual está em `workspace-continuity.md`.
Snapshot inicial: `4c8e93aa1de059accbfbffba08e88ef3d7f0f69f`; master incorporado:
`c9da532d0381ede28468f4bfd2156aa0be79cd34`. Bundle conferido em
`C:\Users\Cris\source\backups\dndtools\tools-pr73-20261228\before-integration.bundle`.

Conflitos de CSS e mensagens foram combinados preservando ambos os recursos;
o catálogo `.mo` foi recompilado do `.po`, com verificação de chaves duplicadas.
O diff contra master conserva as Notas dos Especialistas, o painel e as proteções
de publicação. Nenhum stash nem alteração do checkout principal foi removido.

## Correções

- Selecionar item pelo autocomplete não reutiliza mais o preço 0 ou um preço
  anterior. O servidor identifica a troca pelo ID; edições posteriores e recarga
  da URL preservam o valor manual. Parcelas anteriores não são reaproveitadas.
- Magias exclusivamente de área/efeito, alcance pessoal e alvo apenas objeto não
  recebem aprovação para poção. Cabeçalhos ausentes ou mistos mostram conferência
  pendente. `shield other` é excluída pela regra explícita do livro.
- Uma manobra com níveis apenas nas classes marciais não cai mais no modo manual
  como se fosse magia. Registros sem níveis e classes de progressão desconhecida
  também não recebem aprovação automática.

## Evidência local

- Primeira integração: 22 testes específicos e 388 testes Django aprovados.
- Ampliação final: 405 testes Django aprovados, incluindo 39 testes de ferramentas.
  Conferem também reordenação de componentes, preço anterior, bônus repetidos,
  afinidade desconhecida, multiplicador já incluído e efeitos comuns sem acréscimo.
  O CI final executa 400 testes Django.
- Testes das regras conferem os 45 incrementos publicados da Tabela 6–11, os dois
  exemplos de combinação (3.300 e 9.750 po), a diferença de 96.000 po entre as
  versões do exemplo de arma, espaços inválidos e requisitos de NC.
- Poções inválidas não mostram valores financeiros ou XP; pergaminho de nível 0
  usa o mínimo de 1 XP mostrado na tabela do DMG p. 287.
- A primeira execução geral usou a configuração de QA das traduções, com reserva
  obrigatória de magias ativada: três testes editoriais antigos falharam por falta
  de reserva. A configuração foi ajustada somente no ambiente descartável para
  reproduzir o CI; nenhum controle da aplicação foi desabilitado.
- Navegador: inglês/português, 390/1440 px, temas standard/dark, autocomplete real,
  preços atualizados, override após recarga, seleção por teclado, atributos,
  bloqueio de poção de bola de fogo e formulários GET sem JavaScript.
- Sem JavaScript, os testes usam teclado: o aviso geral de privacidade existente
  depende de JavaScript para fechar e pode cobrir controles com o mouse.
- Fontes: DMG Premium, páginas impressas 169 e 282–288; consulta textual e inspeção
  visual das páginas 286 e 288 (PDF 287 e 289). As classes básicas usam as progressões das tabelas.

A planilha Troll Wizard v12 foi lida sem alterações. Há um
[relatório de fórmulas e oportunidades](tools-spreadsheet-review-2026-12-28.md).
Os exemplos de tempo e componentes com erro nela foram confrontados com os testes
da ferramenta. Não se declarou validada a planilha inteira.

Os testes de navegador agora integram o CI, usando fixtures apenas após verificar
que o catálogo de teste está vazio. Resultados locais não substituem CI nem deploy;
a publicação deve seguir `deploy-vps.yml`, com backup e verificação de código.

## Limites

Conferência adicional solicitada pelo proprietário: Magic Item Compendium Premium,
p. 4 e pp. 232–234 (p. 233 conferida também visualmente). O livro reitera os custos
básicos e acrescenta regras de melhoria/combinação, agora implementadas nas três
operações descritas em `plano-ferramentas.md`. O custo específico cadastrado do item é destacado
separadamente; a tradução é usada somente se seu digest estiver atual, pelo mesmo
método da página do item. Há teste com custo específico diferente da fórmula, nas
duas línguas e com tradução obsoleta. Nenhum preço ou custo do catálogo é reescrito.

Magic Item Compendium e Spell Compendium são livros distintos; a calculadora de
pergaminhos/poções/varinhas usa a edição da magia que o usuário selecionou.

O cálculo por preço precisa da separação correta entre parte mágica e parte paga
integralmente. Componentes caros e XP são informados pelo usuário. A classificação
do alvo não interpreta todo o texto da magia; a ferramenta não substitui a leitura
de exceções, talentos e demais pré-requisitos. Custos de combinações fora do escopo
explícito não são calculados por uma fórmula indevida. Óleos, forja, salvamento de criações,
rolagem 4d6 e exportação continuam fora desta entrega.
