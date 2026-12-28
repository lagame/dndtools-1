# Configurações privadas da Forja no My D&D

A extensão `dndtools/discussions` mantém definições privadas da Forja na conta phpBB existente. Não recebe nem armazena imagens, vídeos, quadros, base64, URLs externas ou preços calculados. A definição é reaberta na Forja e o motor Django recalcula as regras. Salvar uma definição não certifica compatibilidade mecânica nem concede poderes pela aparência.

## Contrato

`POST /forum/app.php/my-dnd/forge/review`, formulário normal (não JSON HTTP), campos:

- `configuration`: JSON abaixo, até 32.768 bytes.
- `saved_id` e `saved_revision`: ambos necessários ao atualizar uma definição já aberta. Na criação, omitidos ou zero.

```json
{
  "version": 1,
  "name": "Espada da campanha",
  "forge_query": "equipment=longsword&enhancement=1&abilities=145&mode=guided&step=3",
  "visual": {
    "model": "longsword",
    "effects": ["fire", "protection"],
    "intensity": 100,
    "duration": 4,
    "art_tier": "enhanced"
  }
}
```

Nome: 1–120 caracteres. Query: até 24.000 bytes depois da normalização, no máximo 300 pares; somente parâmetros efetivamente aceitos pelo formulário de regras. Seleções de propriedades repetidas: até 30 por componente; filtros de livros: até 100. Parâmetros simples duplicados, caminhos, redirecionamentos, preços, comandos de exportação e campos desconhecidos são rejeitados, não silenciosamente descartados. `budget` é o orçamento informado pelo usuário, não um preço calculado. Texto personalizado continua sujeito aos limites de 120/2.000 caracteres e escape de HTML.

O servidor não aceita `saved_id`, `saved_revision` ou `visual_*` dentro de `forge_query`; são campos separados e controlados pelo fluxo. O estado `paused` não é persistido.

`visual.effects`: lista sem duplicatas, máximo três IDs entre `fire`, `ice`, `lightning`, `acid`, `sonic`, `protection`, `abjuration`, `concealment`, `force`, `light`, `negative`, `positive`, `healing`, `poison`. Lista vazia representa ausência de efeito. O limite é de composição visual, não de poderes de jogo. Para compatibilidade, `visual.effect` antigo aceita `none|fire|ice|lightning` e é convertido para `effects`; os dois campos simultâneos são rejeitados. Intensidade numérica finita de 0 a 150; duração inteira fixa em 4; `art_tier` opcional `base|enhanced|greater`, padrão `base`. Graduação artística não significa raridade ou poder de regras.

Modelos vêm de `ext/dndtools/discussions/config/forge_models.json`, uma cópia versionada de IDs, rótulos e hashes de artes do registro estático. Não há caminho de imagem fornecido pelo usuário. `python forum-lab/tests/sync_forge_models.py --write` regenera esse manifesto após uma alteração revisada do catálogo; sem `--write`, verifica paridade. Só novos modelos com arte existente e `available=true` entram. IDs anteriormente conhecidos são preservados quando uma arte fica indisponível; nenhuma configuração é apagada. A renderização decide se uma arte/graduação está disponível.

## Login, CRUD e concorrência

O primeiro POST de revisão não grava no banco ou na sessão. Um visitante recebe um link explícito de login em outra aba e um formulário que conserva a definição em campos ocultos. Depois do login, `Continuar` repete o POST e recebe a confirmação com token CSRF da conta atual. Não há localStorage, rascunho anônimo persistido ou definição nos parâmetros do login.

- `GET /my-dnd/forge`: lista privada da conta, ou convite para login.
- `POST /my-dnd/forge`: `action=create`, `configuration`, `name` opcional e token phpBB. Limite de 50 definições por conta.
- `GET /my-dnd/forge/{id}`: revisão da definição, somente proprietário.
- `POST /my-dnd/forge/{id}`: `action=update|delete`, `revision` e token phpBB. Update inclui `configuration` e nome opcional.
- `GET /my-dnd/forge/{id}/open`: somente proprietário; devolve uma página privada `no-store` com formulário POST para o caminho fixo `/tools/forge/` ou `/pt-br/tools/`, nunca para um destino fornecido pelo cliente. O corpo leva `forge_query`, `saved_id`, `saved_revision`, `visual_model`, `visual_intensity`, `visual_duration`, `visual_art_tier` e `visual_effects` repetidos. Sem efeitos, leva `visual_effect=none`. A abertura só recalcula e apresenta a definição; não grava estado no Django. Por isso esse POST de transporte não usa o token CSRF do phpBB nem faz alteração protegida; os POSTs de criação, atualização e exclusão continuam exigindo o token phpBB.

O envelope de transporte POST é limitado a 73.024 bytes: até três vezes os 24.000 bytes da query mais 1.024 bytes para os campos de revisão e estado visual, cobrindo a codificação de uma query percent-encoded dentro de formulário. A query normalizada continua limitada a 24.000 bytes no validador phpBB e no parser Django. O transporte não aumenta o limite de linha do Gunicorn nem depende de limites maiores do proxy; nome, descrição Unicode e seleções repetidas viajam no corpo, não na URL. Os dados da definição ficam fora de logs de URL, histórico, cabeçalho `Referer` e caches públicos.

Todas essas rotas usam o prefixo real `/forum/app.php`. Somente POST autenticado com CSRF altera registros. A consulta/alteração inclui o proprietário no SQL; outro proprietário recebe 404. A revisão vista na Forja é transportada até o formulário de confirmação. Uma edição concorrente gera 409 e preserva as escolhas no formulário, permitindo salvá-las explicitamente como cópia; não promove silenciosamente uma versão antiga à revisão atual. A atualização final também usa comparação atômica da revisão.

Respostas próprias são `private, no-store`, `noindex, nofollow`, com política de referência da mesma origem. PT/EN segue o idioma da sessão phpBB. Templates escapam nomes e JSON, incluindo conteúdo que se pareça com HTML.

## Migração e operação

`add_forge_configurations` cria exclusivamente `dnd_forge_configs`, com proprietário, nome, JSON, revisão e datas. Depende de `add_collections`, sem modificar tabelas de coleções. O listener `core.delete_user_after` remove as definições quando a conta é excluída. Não há cron novo nem expiração implícita de definições.

`forum-lab/enable-extensions.php` detecta a nova migração e reabilita a extensão de forma idempotente, seguindo o mecanismo existente. **Não executar purge da extensão**, pois isso remove também tabelas históricas. A migração deve seguir o fluxo de implantação e backup existente; esta entrega não executa produção.

## Evidência local

Laboratório descartável em `127.0.0.1:18776`, com cópia privada do volume local antigo. O volume original e produção não são alterados. `forge-lab-config.php` apenas ajusta a URL canônica da cópia e desativa e-mails; exige `DND_FORUM_LAB=1` e `FORGE_DISPOSABLE_QA=1`.

- `forge-schema.php`: testes PHP reais de schema, limites, tipos, referências e mídia rejeitada.
- `forge-migration.php`: aplicação/idempotência e, com `cycle` e guarda descartável, reversão/reaplicação só da migração nova, recusando apagar configurações existentes; comparação integral das coleções e referências antes/depois.
- `smoke_forge.py`: navegador Chromium real, duas contas temporárias, login entre abas, CRUD, CSRF, proprietário, conflito de revisão, limite de 50, PT/EN, mobile, XSS e exclusão de conta. Também reabre uma definição com mais de 20 KB de query Unicode por POST e verifica URL abaixo do limite padrão de linha do Gunicorn. Os usuários temporários são removidos ao final.
- Artefatos em `_artefatos-agentes/forge-persistence/`: resultados e screenshots. A integração adicional de B, em `_artefatos-agentes/forja-visual/mydnd-browser/result.json`, confirmou Forja real → login → revisão sem gravação → confirmação CSRF → reabertura com nome/descrição exatos e preço recalculado. A URL reaberta tinha 11.110 bytes; nenhum erro JavaScript. A conta temporária foi removida.

Os arquivos PHP novos e os controladores existentes passam por `php -l`. Resultados: 54 asserções de schema PHP, 43 verificações do navegador e dois testes de contrato com 144 viagens completas PHP → parser Django. A paridade inclui as 14 famílias e intensidades fracionárias.

**Verificação de transporte:** o `Dockerfile` continua iniciando Gunicorn com limite padrão de 4.094 bytes para a linha HTTP. A reabertura agora faz POST para o caminho curto da Forja, mantendo query e revisão no corpo; o CI executa `browser_forge_smoke.py` e `browser_forge_visual.py` junto dos testes de navegador existentes. A comprovação local adicional precisa usar uma instância Gunicorn real, além do laboratório integrado. Este módulo não publica conteúdo nem se conecta à produção.
