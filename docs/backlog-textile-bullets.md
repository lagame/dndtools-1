# Pendência: listas com "•" no renderizador Textile

Levantamento em produção (28/12/2026): cerca de 49 registros têm, no texto-fonte, listas escritas como linhas iniciadas por "•". Entre eles estão magias, variantes de classe, raças, perícias, entradas suplementares, um talento, um monstro e os anéis 68–71 e 86 do DMG. Cerca de 19 traduções publicadas fazem o mesmo.

O HTML antigo de 34 desses registros traz `<ul><li>`, gerado por uma versão anterior do Textile. O renderizador atual (`dnd.utilities.update_html_cache_attributes`) transforma essas linhas em texto com `<br />`. Isso já acontece em todas as traduções, que são renderizadas na hora, e passa a acontecer em qualquer registro regravado.

Proposta: normalizar, só na renderização, blocos de linhas iniciadas por "•" para listas Textile ("* ", com separação de bloco), no mesmo estilo de `normalize_markdown_table_headers`. Exige testes, PR e deploy com aprovação do proprietário. Os anéis do DMG serão corrigidos nos dados durante o alinhamento com a Devir.

Arquivos de apoio: `_artefatos-agentes/itens/2026-12-28/auditoria-dmg/textile/survey-bullets.json`.
