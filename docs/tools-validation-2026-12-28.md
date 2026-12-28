# Ferramentas: integração do PR #73 em 28/12/2026

## Escopo

Índice bilíngue, calculadoras de criação de pergaminhos/poções/varinhas e de itens
pelo preço, compra de atributos e ajustes raciais. A forja continua planejada.
Esta entrega não publica traduções, não altera registros do catálogo e não ativa
o tradutor diário.

## Integração e preservação

Trabalho realizado no worktree existente `dndtools-tools`, branch `feat/game-tools`.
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

- 22 testes específicos das ferramentas passaram.
- 388 testes Django passaram com configuração equivalente ao CI.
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
  visual da página 286 (PDF 287). As classes básicas usam as progressões das tabelas.

Os testes de navegador agora integram o CI, usando fixtures apenas após verificar
que o catálogo de teste está vazio. Resultados locais não substituem CI nem deploy;
a publicação deve seguir `deploy-vps.yml`, com backup e verificação de código.

## Limites

O cálculo por preço precisa da separação correta entre parte mágica e parte paga
integralmente. Componentes caros e XP são informados pelo usuário. A classificação
do alvo não interpreta todo o texto da magia; a ferramenta não substitui a leitura
de exceções, talentos e demais pré-requisitos. Óleos, forja, salvamento de criações,
rolagem 4d6 e exportação continuam fora desta entrega.
