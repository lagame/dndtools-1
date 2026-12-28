# Painel público do acervo

O painel substitui o destaque genérico da página inicial. Mostra registros nas sete categorias principais, registros com conteúdo PT-BR efetivamente disponível ao leitor, publicações catalogadas, barras por categoria e evolução datada. Publicações são uma contagem separada; não são somadas aos registros.

## Significado dos números

O escopo `primary-catalog-v2` conta Spell, Feat, CharacterClass, Race, Monster, Item e Skill. Spell inclui também técnicas, como manobras e infusões; por isso o rótulo público é “Magias e técnicas”. O total não representa toda tabela auxiliar do banco nem unidades de trabalho editorial.

O numerador exige PublishedTranslation PT-BR com texto aplicável e digest compatível com o original, seguindo a disponibilidade de `localize_record`. Traduções obsoletas, órfãs, vazias, somente metadados e rascunhos não entram. Conteúdo parcial pode entrar e essa limitação aparece na página. Nenhum indicador afirma que a revisão editorial está concluída.

## Histórico

`capture_catalog_metrics` coleta a situação real e salva uma observação por dia de São Paulo. Uma coleta mais nova no mesmo dia substitui a anterior; uma coleta atrasada não a sobrescreve. `observed_at` é persistido em UTC, inclusive no legado USE_TZ=False, evitando inversão cronológica na mudança de horário de verão. O JSON preserva o instante com fuso.

Abrir a home não grava observações. Há cache de cinco minutos. A interface combina o histórico gravado com a situação atual, mostra datas e valores numa tabela e permite filtros de 30 dias, 90 dias ou todo o histórico. Se só houver uma medição, mostra os pontos iniciais e explica que a evolução depende das próximas coletas.

Não reconstruir histórico usando `approved_at`: esse campo pode mudar com revisões e não comprova a cobertura passada. A exportação v1 da preparação local contava traduções cadastradas sem verificar sua disponibilidade; ela não pode ser importada como série v2. Os números atuais coincidiram, mas a definição é diferente.

## Instalação e operação

Após instalar o código validado, aplicar somente a migração do novo aplicativo e iniciar a série:

```text
python manage.py migrate catalog_metrics --noinput
python manage.py capture_catalog_metrics
```

Uma tarefa diária deve executar o segundo comando. Essa coleta só grava totais agregados: não traduz, aprova ou publica conteúdo e não altera o estado da automação de traduções, que permanece desativada.

`capture_catalog_metrics --export arquivo.json` exporta a observação sem gravar o histórico no banco. `scripts/export_public_catalog_metrics.py` permite conferir os mesmos cálculos por leitura no servidor antes da implantação.

Uma reversão de código pode preservar a tabela de histórico. Não remover a tabela para desfazer o visual. O nome do escopo distingue definições diferentes de contagem.

## Artigos longos

Notícias com pelo menos 800 palavras usam capa e coluna de leitura. Textos menores mantêm a apresentação anterior. O índice continua exibindo resumo e link para o artigo completo; o formato não muda o conteúdo publicado.

## Implantação de 25/12/2026

Painel e apresentação de artigos longos implantados na release `6d122a44712c`. Imagem ativa `sha256:84f3327972a69c752c611524727f49962cfba3aaacf60d4d680b6b4879ecc543`. A implantação usou uma sobreposição de 19 arquivos conferidos contra a aplicação em execução; não incluiu as mudanças locais da frente de Magias ou Notas dos Especialistas.

Primeira medição v2: 11.273 registros, 3.855 com conteúdo PT-BR disponível, 153 publicações. Histórico iniciado em 25/12/2026. `dndtools-catalog-metrics.timer` executa a coleta às 03:10 UTC (00:10 de São Paulo), com tolerância de até dois minutos. A automação de tradução `DndTools-Traducao-Diaria-PTBR` continua desativada.

Após a conferência inicial, foram recuperadas e importadas **21 observações anteriores**, de 16/11 a 22/12, a partir de backups completos do catálogo. Com a observação de hoje, a série tem **22 datas comprovadas**. O parser não executa o SQL nem restaura tabelas de catálogo; lê somente os campos necessários das sete categorias, publicações e traduções, confere digests e aplica o mesmo critério de disponibilidade do painel. A equivalência foi conferida contra um dump atual e a medição ao vivo, incluindo todas as categorias. Cada observação preserva nome/hash do backup, instante original com fuso e hash do contrato de contagem.

O backup de 15/11 não tinha a tabela de traduções e foi excluído, sem transformá-lo artificialmente em um ponto com zero. Agregados legados de 23/12 também não foram importados porque não permitem recomputação exata. Não há preenchimento de dias sem fonte. A importação usou criação estrita e uma única transação, preservando datas existentes; apenas a tabela de totais foi modificada. Como o cache é por processo, o aplicativo foi reiniciado após essa importação para mostrar os pontos imediatamente. Artefatos: `home/historical-recovered.json`, `historical-parser-independent-review.json` e `historical-import-receipt.json`.

Evidências em `_artefatos-agentes/magias/2026-12-25/home/`: recibos de preparação/implantação, verificação pública EN/PT em desktop e celular, 42 testes Django e ensaio do gráfico com dados fictícios isolados. A primeira checagem HTTP local seguiu um redirecionamento HTTPS e recebeu 403 do perímetro; a reversão automática preservou o código anterior e a tabela nova. Corrigido o cabeçalho de proxy da checagem, a segunda ativação e a conferência pública passaram.

O servidor conserva a imagem anterior com a etiqueta `dndtools-presentation-before:6d122a44712c` e os arquivos anteriores em `/var/lib/dndtools/presentation-20261225/6d122a44712c/before/`. A imagem antiga já havia sido removida do armazenamento de imagens, embora seu contêiner continuasse funcionando; a cópia reversível foi criada a partir do sistema de arquivos em execução, sem importar o ambiente de credenciais do contêiner. O histórico agregado deve ser preservado em eventual reversão visual.
