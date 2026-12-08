# Preferência por arte original do catálogo — 2026-12-08

## Comportamento
- Default do site: `image` (arte atual/melhorada).
- My D&D (`/forum/app.php/my-dnd`): checkbox **Usar imagens originais do livro** grava o cookie funcional `dnd_prefer_original_art=1`.
- Com o cookie ativo, Monster, Race e CharacterClass (e o lightbox compartilhado) usam `image_original` quando o arquivo existe; senão caem na arte atual.
- No primeiro replace de `image`, a arte anterior é arquivada automaticamente em `image_original` (`*_original.jpg`) se o original ainda estiver vazio.

## Escopo de modelos
- `Monster.image` / `Monster.image_original`
- `Race.image` / `Race.image_original`
- `CharacterClass.image` / `CharacterClass.image_original` (campo novo; classes passam a poder receber retrato)
- Capas de `Rulebook.image` não entram neste fluxo de “arte melhorada vs original”.

## Limitação de backfill (Nymph / Chimera / Manticore)
- No Desktop local existem apenas as versões melhoradas (`ninfa2.jpeg`, `quimera2.jpeg`, `manticora.jpeg`).
- Não há cópia recuperável de `mm-illustrations` / originais em `racas-150` neste ambiente.
- Se o replace em produção já sobrescreveu `monster/<id>.jpg` sem arquivar, a original **não** é reconstruível automaticamente a partir deste repositório.
- Próximo passo operacional: se o volume `dndtools_media_data` ou backup pré-replace ainda tiver o JPEG antigo, copiar para `monster/<id>_original.jpg` e preencher `image_original` no admin/editorial; senão, a preferência só terá efeito após futuros replaces (com arquivamento automático) ou upload manual do original.
