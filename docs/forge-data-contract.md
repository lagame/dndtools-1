# Contrato dos dados da Forja

`dnd.tools.forge_data.ABILITIES` é um dicionário por ID textual, sem consulta ao banco. `get_abilities()` devolve uma cópia independente. Valores monetários são strings decimais em po; bônus equivalentes são inteiros e nunca substituem o bônus real.

Cada entrada possui identidade, nome inglês/português, URL pública, categorias (`weapon`, `armor`, `shield`), preço, restrições, requisitos, fontes, estado de revisão e evidência por página. `selectable: false` identifica pais que exigem variante; não significa preço zero. `catalog_id: null` identifica um suplemento de fonte, sem fingir registro no banco.

Campos usados pelo motor:

- `bonus_equivalent`, `fixed_gp`, `price_mode`: custo próprio da propriedade. O requisito de sinergia conserva seu custo separado.
- `requires_abilities`: todos os IDs necessários; `requires_any_abilities`: pelo menos um.
- `synergy_replaces`: suprime os efeitos dos requisitos, conservando o custo e a qualificação da cadeia. `synergy_replaces_any` indica a escolha correspondente.
- `included_abilities`: efeito já incorporado no preço total (ex.: Flaming Burst do DMG); não cobrar novamente a propriedade básica.
- `excludes`: duplicatas de versões ou incompatibilidades explícitas.
- `restrictions`: filtros objetivos de categoria, dano, modo de ataque, famílias, empunhadura, peso de armadura e material. Chave não suportada deve recusar validação automática.
- `creation_requirements`: texto conferido, talentos da fonte, condições específicas e nível mínimo explícito, separado de `caster_level` nominal. FKs legadas estão identificadas como inventário, não expressão booleana.
- `usage_conditions`: condições do usuário para obter o efeito; não são automaticamente pré-requisitos do criador.
- `effects`: somente efeitos numéricos explicitamente modelados; ausência não significa que a habilidade não tenha efeito.

`description` e `description_pt` são descrições públicas existentes e podem conter Textile. `description_plain` e `description_pt_plain` removem marcação de link/tags para apresentação escapada. Nenhum campo desse JSON deve ser inserido como HTML não confiável. O texto dos requisitos fica em inglês quando não existe uma versão brasileira conferida; a interface deve deixar isso explícito.

As famílias de armas usadas são `bow`, `crossbow`, `spear`, `shortspear`, `longspear`. Restrições compostas incluem `melee_or_thrown`, `melee_thrown_or_ammunition`, `projectile_only`, `thrown_only`. `damage_types` é uma lista de alternativas; `armor_weights` usa `light`, `medium`, `heavy`; `handedness` usa `light`, `one_handed`, `two_handed`.

## Reprodução e atualização

1. `python scripts/forge_export_catalog.py` captura somente campos públicos em uma transação somente leitura. Uma nova captura não recebe aprovação automática.
2. `python scripts/forge_extract_sources.py` prepara texto e páginas visuais. Extração não equivale a revisão.
3. Conferir fontes/novos registros e revisar explicitamente as decisões vinculadas aos hashes. O builder recusa snapshot ou versão de PDF diferentes da auditoria vigente.
4. `python scripts/forge_build_data.py` reconstrói a camada sem alterar o catálogo.
5. `python scripts/forge_validate_data.py` valida cobertura/contrato. `python scripts/forge_data_tests.py` executa regressões de regras e negativos.
6. `python scripts/forge_report_data.py` atualiza o manifesto legível. Revisão independente e testes do motor/UI precedem implantação.

`review_status: verified` refere-se ao escopo indicado em `review_scope`, não a uma certificação genérica de toda a tradução pré-existente ou de cada efeito possível em combate. `validation_is_independent_editorial_review` é deliberadamente falso no recibo técnico.
