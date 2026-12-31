# Publicação e recuperação de itens

Esta rotina fecha falhas observadas no alinhamento dos 110 itens do Livro do
Mestre em 28/12/2026. Os itens são a base das ferramentas descritas em
`plano-ferramentas.md`; preços, bônus, vínculos e requisitos estruturados devem
ser preservados em correções de texto/apresentação.

## Código e dados preservados

- Trabalhar em branch própria a partir do `master` remoto conferido. Não limpar
  nem atualizar o checkout compartilhado com alterações de outras frentes.
- Antes de integrar, conservar um bundle Git verificado, uma cópia dos arquivos
  ainda não commitados e um manifesto com hashes e escopo da cópia. O bundle não
  inclui arquivos não commitados; o arquivo ZIP não substitui o backup do banco.
- Commits explícitos, sem `git add .`, force-push, reset destrutivo ou descarte
  de stash. Conflitos exigem comparação das duas versões e novos testes.
- Deploy apenas pelo workflow oficial, com backup verificado do MySQL. Conferir
  o SHA implantado e manter os backups enquanto existir trabalho pendente.
- Recuperação de código por commit corretivo/revert revisado. Não reduzir o
  campo de 255 para 64 caracteres se houver conteúdo maior. Recuperação de
  conteúdo deve comparar o estado atual ao recibo; não restaurar o banco inteiro
  sobre contribuições posteriores.

## Revisão do pacote final

`scripts/item_publication_review.py` confere identidade distinta, decisão,
evidência, cobertura de IDs e SHA-256 do pacote inteiro, incluindo notas,
estado esperado e hash do publicador. Isso verifica a integridade da aprovação;
não demonstra sozinho que alguém leu o livro. Não fabricar pareceres.

Use `scripts/run_item_publication.py pacote.json revisao.json publicador.py
--host USUARIO@HOST --identity CHAVE --receipt RECIBO.json`.
Sem `--commit`, o publicador transacional executa dry-run com rollback.
O template deve aceitar `__DRY_RUN__` e `__CHANGES__`, validar o estado esperado
sob bloqueio e emitir `JSON_START` seguido do recibo. O hash UTF-8 do template
fica em `publisher_sha256`; o parecer registra o hash de todo o pacote.

O transporte repete a conferência no processo remoto antes da transação, usa
stdin em vez de um `/tmp/align.py` compartilhado e não sobrescreve recibos.
Uma interrupção de conexão é resultado desconhecido, não rollback confirmado:
ler o banco e as propostas antes de repetir.

## Verificação

- `export_item_publication.py`, executado em `manage.py shell` com `IDS`, exporta
  somente os itens selecionados, traduções, notas e pré-requisitos estruturados.
- `verify_item_publication.py snapshot.json --output resultado.json` compara
  todo o texto das regras, contagens de blocos/tabelas, destinos dos links,
  campos textuais e conteúdo das notas no idioma correspondente. Não substitui
  conferência editorial contra os PDFs nem inspeção visual responsiva.
- `rerender_item_caches --ids ...` mostra as diferenças sem gravar. `--commit`
  grava somente HTML, sob bloqueio, preservando texto-fonte e traduções. Uma
  segunda execução deve apontar zero alterações.
- Conferir novamente preços, bônus, nível de conjurador, pré-requisitos, relações,
  notas e traduções antes/depois. Mudanças de apresentação não autorizam
  alterações nas regras consumidas pelas ferramentas.

Para correções completas de equipamentos existentes, o publicador
`publish_equipment_source_corrections.py` compara o estado bruto de cada item,
tradução, relações, árvore e notas ao pacote revisado. Somente os campos
expressamente listados podem mudar; identidade, URLs, imagens e créditos são
preservados. Publica texto EN, tradução e expressão de criação pelos serviços
editoriais canônicos em uma transação. O dry-run percorre as mesmas aprovações
e desfaz a transação inteira. Um erro no último item desfaz os anteriores.
Notas existentes exigem revisão explícita no pacote final. `note_rebindings`
deve listar todas, com ID, idioma, estado, conteúdo integral, revisão esperada e
UUID de operação exclusivo. Esse fluxo conserva texto, autoria, fontes e estado;
só renova a vinculação à fonte e incrementa a revisão pelo serviço canônico de
notas, na mesma transação. Texto ou revisão divergentes, nota ausente, duplicada
ou nova bloqueiam a publicação. Mudanças no conteúdo da nota continuam no
publicador próprio. Registros sem pré-requisitos de criação, como equipamentos
mundanos, podem omitir a árvore; uma árvore existente exige revisão explícita.
O HTML derivado pode ser renovado pelo salvamento canônico mesmo quando somente
relações mudam; deve corresponder exatamente à renderização do texto revisado.
Isso não autoriza modificar o texto-fonte.

A página da edição traduzida pode ser corrigida explicitamente em `pt_updates.page`.
Ela passa pelo formulário de tradução e pela mesma comparação integral do pacote.
A página do registro inglês continua protegida, e campos traduzidos não listados
permanecem inalterados. Conferir as páginas nativas das duas edições; a paginação
inglesa não deve ser usada como substituta da brasileira.

A exportação inclui a aparência, o custo explícito e o cartão completo de
estatísticas renderizado em cada idioma. A verificação compara o cartão dentro
do seu próprio elemento: um preço correto mencionado em outra parte da página
não pode encobrir um cartão com preço incorreto.

Os recibos históricos permanecem imutáveis. Uma revisão atual não deve ser
apresentada como prova de aprovação anterior à publicação original.

## Componentes pagos integralmente na criação

Na expressão revisada de pré-requisitos, a folha `component` contém `en`,
`pt_br` e `cost_gp` (string decimal positiva em PO, até duas casas). O valor é
o custo total dos materiais consumidos ou das peças-base incorporadas na criação
de uma unidade do item, **já incluído no preço de mercado**. Distinguir os dois
casos no texto: um diamante consumido na escrita de um pergaminho e uma arma
obra-prima que integra o resultado são pagos integralmente, mas têm funções
diferentes. Não cadastrar focos reutilizáveis como custos consumidos. Citar a
magia ou peça-base, qualidade, quantidade e páginas no texto da folha.

O formulário visual preserva esse tipo. A calculadora separa automaticamente
o componente integral da parte mágica antes de calcular PO, XP e dias; alterações
manuais posteriores continuam possíveis. Receitas alternativas com custos
diferentes são recusadas: precisam de variantes distintas ou curadoria adicional,
não de uma escolha silenciosa pela ferramenta. O total não pode exceder o preço
fixo conhecido. A expressão só é utilizada enquanto a revisão de fonte está atual.

## Itens criados por conjuração

Em `ItemCreationRequirements.source`, `creation_method` é opcional:
`craft` mantém a fabricação convencional; `spellcasting` identifica o resultado
permanente de uma magia. A fonte deve comprovar esse processo, identificar pelo
menos uma magia e registrar componentes e alvo necessários, sem inventar um
talento de criação, nível de conjurador fixo, XP ou dias de fabricação.

Formulários e arquivos antigos que omitem essa chave preservam o método já
publicado. A volta para `craft` exige uma escolha explícita. Itens legados sem a
chave mantêm o comportamento anterior e seus objetos JSON não são reescritos.

Para `spellcasting`, a calculadora mostra a conjuração e o custo descrito no livro,
sem aplicar as fórmulas convencionais de PO, XP e dias. Se a revisão de fonte
ficar obsoleta, continua bloqueando essa fórmula e orienta a consultar o registro;
uma alteração de texto não pode transformar uma exceção em receita convencional.
Conferir o registro, os requisitos e a calculadora em EN/PT-BR, inclusive com
parâmetros manuais de preço e componentes.

A mesma distinção vale na calculadora de melhoria: um item criado por conjuração,
como peça original ou efeito acrescentado, exige regras próprias. Não apresentar
uma estimativa convencional de ouro, XP e dias para essa operação. A orientação
leva ao processo de conjuração publicado e continua valendo com fonte obsoleta.
