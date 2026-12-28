# Evidências da implementação local

Actor: Codex. Escopo: frente de Magias do D&D Tools. **PARCIAL — integração de produção e publicação não executadas.**

## Resultados reproduzidos

| Verificação | Resultado | Comportamento observado |
|---|---|---|
| `test spell_workflow --noinput` no Compose isolado | 18 testes passaram, também com a imagem recém-construída | Serviço canônico, disputa entre duas conexões MySQL, invalidação por componentes/descritores/PT, exclusão de atuais e manobras, rollback depois da segunda aprovação real, repetição da publicação, recuperação com página e reserva expirada, restauração repetida, preservação de edição posterior e compatibilidade do operador com a API legada antes da ativação |
| `test_spell_translation_checks.py` | 4 testes passaram | Detecta exemplos de negação perdida, dano trocado, modificadores associados ao campo errado, ataque de toque substituído; aceita conversão métrica; rejeita manifesto de rascunho |
| `test_catalog_translation_worker.py` | 23 testes passaram | Regressões do validador compartilhado e do operador existente |
| `qa_probe.py` | Passou | Migration upgrade → downgrade → upgrade em MySQL descartável; teste canônico falhou quando a proteção foi removida artificialmente, conforme esperado |
| `makemigrations spell_workflow --check --dry-run` | Sem mudanças | Modelo e migration consistentes |
| QA com `DND_DB_NAME=rpg.db` | Recusa esperada, exit 1 | Aborto na configuração antes da conexão; não abriu banco real |
| Ruff dos novos módulos | Passou | Nenhum diagnóstico |
| Ruff nos quatro módulos legados tocados | 26 avisos preexistentes; zero novos | Comparação dos pares código/mensagem com HEAD: editorial 16, host 2, runtime 8, settings 0 |
| `git diff --check` e verificação dos arquivos novos | Passou | Sem erros de whitespace; avisos de conversão LF/CRLF de arquivos preexistentes não são falhas |
| Busca de padrões sensíveis no escopo | 41 arquivos, zero achados | Padrões de JID completo, chave privada e formatos comuns de tokens; verificação limitada a esses padrões, não certificação universal |
| Backup privado com dados fictícios | Passou | Arquivo existente, tamanho positivo, descompressão e igualdade SHA-256 confirmada; sem backup de dados de produção nesta rodada |
| Build local em tag exclusiva de QA | Passou | `docker build -t dndtools-spell-workflow-qa:codex-20261223 .`; validador embarcado carregado e executado em container somente leitura, sem rede ou banco |

Os dados dos testes são fictícios. A suíte não usa dump de produção. O Compose monta o código somente leitura e mantém MySQL em tmpfs, sem porta publicada. Nenhum teste enviou email ou acionou o tradutor diário.

O container de banco e a rede exclusivos `dnd-spell-qa` foram removidos ao final; os containers preexistentes do projeto não foram parados.

Uma inicialização do banco descartável expôs um falso positivo do healthcheck via socket durante o bootstrap do MySQL. O healthcheck foi corrigido para executar `SELECT 1` via TCP; a criação do ambiente e os 18 testes passaram depois dessa correção. Para repetir com a imagem construída, definir `DND_SPELL_QA_IMAGE=dndtools-spell-workflow-qa:codex-20261223` apenas no processo de QA.

O teste adversarial chama a mesma função `approve` utilizada pelo produto. A falha injetada acontece depois de gravações reais na transação, observando traduções, propostas e estados das reservas. O `FAILED` de uma execução em `qa_probe` é intencional; se o teste deixasse de detectar o bypass, o próprio probe terminaria com erro.

## Piloto e fontes

As páginas dos três PDFs foram extraídas e renderizadas; a leitura visual confirmou cabeçalhos, texto e numeração. A prévia `review-v3/pilot.html` passou pelos validadores de campos, números, dados, medidas, referências e alarmes semânticos. Isso não equivale a revisão independente.

O [suporte oficial da Wizards](https://dnd-support.wizards.com/hc/en-us/articles/360000962623-Dungeons-Dragons-3rd-3-5-and-4th-Edition-Rules-Questions) aponta para o [arquivo reunido de erratas 3.x](https://media.wizards.com/2014/downloads/dnd/3ECollectedErrata.ZIP). Seus nomes de arquivos foram inventariados e a errata do Compêndio foi lida; não há alteração de Electric Jolt naquele documento. Não foram encontrados documentos específicos de Monster Manual V ou Unearthed Arcana nesse arquivo. Esse resultado não comprova inexistência de erratas em outros canais.

## Limites que permanecem

- Não houve implantação da imagem, migration de produção, ativação, reserva real ou publicação. O build local não equivale a deploy.
- Revisão independente e aprovação do piloto ainda pendentes; não preencher recibos como `pass` por inferência.
- A outra conversa ainda precisa adotar o protocolo. As flags estão desligadas por padrão; as garantias novas ainda não protegem o ambiente publicado.
- Os alarmes semânticos são heurísticos. Os 4.000 registros pendentes não foram traduzidos nem auditados nesta rodada.
- Não foi feita auditoria das 722 traduções atuais. As três Magias de Assassino Luminoso foram preservadas.
- A regra de precedência do glossário foi diagnosticada, não alterada. Os 17 conflitos e 30 grupos repetidos exigem análise contextual, sem substituição automática.
- O teste do publicador em MySQL não equivale a execução do controlador SSH no VPS. Essa integração deve ser validada no gate de implantação, com backup e leitura posterior reais.

Comandos de repetição e próximos gates estão no [guia operacional](README.md). Não declarar a frente inteira concluída com base nestes testes.
