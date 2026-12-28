# Notas dos Especialistas

**Implantada e ativa em produção desde 25/12/2026.** As 90 notas em PT-BR autorizadas pelo usuário foram publicadas junto das 341 Magias, preservando as três operações do piloto sem duplicação. Consultar os recibos e a conferência final em `_artefatos-agentes/magias/2026-12-25/publicacao/`. A ativação usa `DND_EXPERT_NOTES_ENABLED=1`, desligada por padrão e independente da automação diária, que permanece desativada.

## Apresentação

O componente se integra às páginas de detalhe já identificadas pelo catálogo. Exibe apenas notas `published` do registro e idioma consultados. Sem notas válidas publicadas, não há título, bloco nem espaço reservado. No desktop amplo, fica à direita do conteúdo, abaixo das ações e acima da discussão; em telas estreitas, vem depois da descrição. O layout móvel legado também inclui o bloco.

O recurso suporta `pt-br` e `en`. As 90 notas desta leva têm conteúdo em PT-BR; suas versões inglesas ainda não fazem parte da publicação. Uma nota portuguesa não aparece automaticamente na página inglesa. Painel, navegação e demais recursos compartilhados não têm essa limitação de conteúdo.

### Critério editorial de idioma

Decisão de Ronassic em 25/12/2026: manter a separação por idioma e apresentar também em inglês as notas importantes para leitores dos dois idiomas.

- **Nos dois idiomas:** erratas oficiais, correções independentes do original, esclarecimentos de mecânica, contexto de variantes e informações relevantes sobre a intenção dos autores. Exemplos: o contexto de Bell Curve Rolls e as correções do Assassino Luminoso.
- **Somente em PT-BR, quando o assunto for exclusivo da tradução:** escolhas de terminologia, comparação entre traduções brasileiras e correção de um erro que não existe no original inglês.
- Cada leitor recebe o texto no idioma da página. Preparar e revisar a versão inglesa das notas de interesse comum, preservando autoria, fontes, natureza da correção e estado de aplicação. Não exibir automaticamente o texto português na página inglesa.
- Ao criar ou revisar notas, registrar a abrangência e verificar as páginas dos idiomas pertinentes. Aplicar também esse critério à revisão das notas já publicadas; não presumir que todas as 90 precisem de tradução inglesa.

Esta decisão define o tratamento editorial das próximas publicações e revisões. As versões inglesas das notas existentes ainda precisam ser preparadas, revisadas e publicadas pelo fluxo canônico.

Cada nota mostra título, natureza editorial, assinatura e fontes. Correções têm antes/depois, motivo e indicação de aplicada ou proposta. Uma errata oficial não se confunde com interpretação ou revisão independente. Se o original do registro mudar depois da revisão da nota, aparece aviso de reconferência. A comparação usa o registro canônico, não sua projeção traduzida.

## Conteúdo e mídia

- Texto é escapado; HTML arbitrário e iframes não são executados.
- Resumo editorial opcional (`summary`, até 320 caracteres), autoria e tipo ficam visíveis. Detalhes, mudanças, mídia e fontes ficam em um bloco expansível, fechado inicialmente. Notas antigas sem resumo usam os primeiros 25 termos como apresentação; o texto integral permanece disponível.
- Fontes podem ter referência bibliográfica textual e links HTTPS ou internos.
- Imagens locais em `/media/` ou `/static/`: PNG, JPEG, WebP ou GIF; descrição alternativa e fonte obrigatórias.
- A imagem e o link abaixo dela abrem o arquivo original em nova aba, permitindo leitura e ampliação pelo navegador.
- Vídeos locais: MP4, WebM ou OGV, com controles e `preload=none`, sem autoplay. Vídeos externos são links identificados; não há incorporação arbitrária de players.
- Esta etapa permite referenciar ativos já servidos pelo site. Não implementa upload, transcodificação, geração de mídia ou mudança na CSP.

A captura da errata foi instalada em `/media/expert-notes/phb2-errata-en.png` e conferida no piloto público, incluindo abertura em tamanho original. A marcação de vídeo foi validada com URL fictícia nos testes; não se afirma teste de reprodução de um arquivo real.

## Persistência e operação

App separado `expert_notes`, migration `0001_initial`, sem disputar as migrations de `dnd` da outra frente. `ExpertNote` guarda o registro, idioma, conteúdo, estado e revisão. `ExpertNoteOperation` guarda operador, antes/depois e identidade idempotente da operação. A assinatura pública da nota é distinta do operador que fez a gravação.

O único caminho implementado de escrita é o serviço `expert_notes.service.save_note`, exposto pelo comando privado `python manage.py expert_note`, recebendo JSON em stdin. Reutiliza a verificação de proprietário de `dnd.editorial.owner`. Não há endpoint público de escrita nem edição direta por admin nesta etapa.

Uma requisição contém `operation_id` (UUID novo), `actor`, `resource`, `target_pk`, `locale`, `status`, `source_digest` do original completo, `expected_revision` e `content`. Para criar: revisão esperada zero. Para editar/retirar: incluir `id` e revisão atual. Estados: `draft`, `published`, `withdrawn`. O conteúdo exige `title`, `body`, `byline`, `kind`, `applied`, `change`, `sources`, `media`; os rascunhos locais exemplificam o formato.

O serviço bloqueia o registro canônico, verifica autorização, origem e revisão esperadas, grava nota e auditoria na mesma transação. Repetir a mesma operação retorna o recibo original sem duplicar a nota; reutilizar sua identidade para outro conteúdo é recusado. Falha depois da gravação da auditoria reverte também a criação/edição da nota. Não atualizar o conteúdo das regras por esse caminho.

As 90 notas desta leva têm autorização de publicação após os controles do piloto, já cumpridos. Novas notas fora desse conjunto seguem o processo editorial. Para retirada, criar uma nova operação `withdrawn`; preservar o histórico. A retomada deve reutilizar a identidade das operações já executadas e conferir o estado atual no banco antes de declarar conclusão.

## Primeiros casos

1. Probabilidades Favoráveis, Spell 3523: identificação breve de Bell Curve Rolls na descrição; explicação contextual na nota, sem repetir as instruções mecânicas da Magia.
2. Assassino Luminoso, Monster 22: retirada das poções por errata oficial, já observada no cadastro.
3. Mesmo Monster 22: dano do arco como revisão independente de Ronassic, separado da errata oficial.

Prender à Terra, Spell 2007: a identificação da página 26 pertence à manutenção bibliográfica interna, sem nota pública. As correções de fonte desta finalização estão documentadas em `publicacao/source-execution-receipt.json` e nos snapshots posteriores.

As duas notas sobre Monster 22 foram publicadas no piloto; não alteram o monstro nem as três Magias protegidas. Choque Elétrico não tem nota, demonstrando o bloco ausente.

## Validação e implantação

Os testes entram pelo comando privado e pelas páginas HTTP reais, incluindo o redirecionamento móvel. Cobrem ocultação sem notas, rascunho/idioma diferente, retirada da última nota, atribuição, fontes, escape de HTML, URLs perigosas, imagem/vídeo, permissão, mudança de fonte, revisão concorrente, idempotência e rollback depois de escrita real da auditoria.

O ciclo `upgrade → downgrade → upgrade` foi exercitado em MySQL descartável por `scripts/spell_translations/qa_notes_probe.py`. A implantação seletiva, a mídia e as notas públicas foram verificadas em computador e celular. A leitura independente integral confirmou as 90 notas, operações e revisões, sem duplicatas. As evidências finais estão em `publicacao/revisao/final-backend-review.json` e `orquestracao/publicacao/qa/public-final-qa.json`, sob a pasta de 25/12/2026. Não basta contar requisições enviadas. Não usar a imagem local do checkout compartilhado como autorização para publicar mudanças de outras frentes.
