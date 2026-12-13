# News, feeds and deity browsing validation — 2026-12-13

This release consolidates the already published news/social feature and deity
catalog integration, then adds compact article layouts and complete deity,
pantheon and portfolio filters. It is based on the existing PR #57 branch.

## Source ownership and migration prerequisites

- News ownership: `news*.py`, publisher command/wrapper, news templates/assets,
  phpBB news controller/store/migration/translations, tests and publishing guide.
- Previously published deity delivery: catalog models, routes/templates,
  navigation/search/breadcrumb integration, domain spell references, Textile link
  punctuation and optional JSON defaults. Its source bundle and publication
  receipt were reviewed before integration.
- Migrations 0020/0021 and the corresponding SkillVariant fields/admin labels
  are prerequisites of both published migration branches. Migration 0023 belongs
  to the deity delivery; 0022/0025 belong to news; 0024 merges their histories.
  These migrations are already applied in production and must not be replayed
  as a data-import package.
- Unrelated skill browsing, item categories, rule source policy, legal copy,
  glossary imports, editor settings, temporary scripts and uploaded media are
  excluded. Shared files contain selected changes only. The shared checkout,
  its existing branch and real index are preserved.

## Regression corrections

- `test_search_filters_by_edition_and_names_only`: its synthetic edition omitted
  required `core`. The fixture now supplies `False`. Assertions additionally
  verify combined editions and full-text matching before names-only exclusion.
- `test_item_language_switch_localizes_content_values_and_list`: the old
  assertion contradicted the documented bilingual search contract. An English
  page may match the Portuguese name, while displaying English names, slots and
  currency. Both source-name and translated-name searches remain covered.
- A monster name test had the same obsolete bilingual-search expectation.
- Editorial forms now label the new deity/source/skill fields, plus the existing
  rule section fields. No glossary or catalog translations were changed.
- Sitemap/feed query-count tests explicitly control the Sites fixture/cache.
  News embed tests explicitly enable or disable the forum instead of depending
  on the machine environment.

## Validation

- Shared checkout: all **262 Django tests passed**; broad news/catalog selection:
  **110 passed**.
- Exact selected Git tree, streamed into a Docker build without another
  checkout: **245 tests passed**, migration drift reported **No changes detected**,
  and deployment checks reported no issues. The smaller count excludes unrelated
  tests/features left in the shared working directory.
- Compact news layout: 60 checks locally and 60 in production, covering five
  themes, EN/PT-BR, 320/390/1440-pixel widths, RSS controls and seven reactions.
- Catalog browsing: 60 scenarios locally and 60 in production, covering all
  three indexes, five themes, both languages, mobile/desktop, empty results,
  invalid ranges, clear actions and horizontal overflow. Twelve new filter tests
  cover same-deity/source matching, exact neutral alignment, sorting, pagination
  and query batching.
- Selûne thumbnail on existing post 35: 20 production theme/language/viewport
  checks. WebP **26,420 bytes**, 400×545; the superseded thumbnail was deleted
  automatically. No uploaded image is committed to Git.

Production follow-ups use guarded host/container source comparisons and private
backups. Existing news text and deity counts (670/56/883) were preserved. A
compilemessages permission failure was recovered using the container maintenance
user before rebuilding the persistent image. No follow-up schema/data migration
was required.

## Limits

Browser QA uses Chrome. Real-user authenticated interaction, load testing and
other browser engines are not claimed. The VPS root partition remains low on
space; retention and unrelated-service cleanup require a separate operations task.
