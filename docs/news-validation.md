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


## Approved follow-up

The local publisher stages input inside a private one-off app container and retrieves
backups as the host operator before removal. Four transport regressions cover
preview, recovery order, failed publication and retained recovery on copy failure.
Native Linux validation used operator UID 12345 and app UID 10001 with private
0700/0600 files; preview, apply and idempotent repetition passed.

News cards now show an image beside a plain-text preview, up to 48 complete words
and four visible lines. The compact footer retains seven interactive reactions
and counts, while full comments stay on the article. On phones, the image uses
16:9/170px, categories use two columns, and the RSS control stays beside the
section heading. The same existing image is cropped through CSS on article pages;
no additional media file is created.

Local browser checks cover five themes, EN/PT-BR, 320/390/394/639/640/1440px,
word-boundary fitting, single-row desktop footers, compact mobile footers and
reaction persistence/removal. All source updates are scoped; no catalog data or
migration package is reapplied.

The Simple theme keeps its established text-only contract: news images use the
shared deferred loader and collapse their column in Simple. Other themes retain
the approved thumbnail layout, and no-script pages still show the same image.


## UTC publication boundary regression

News publication uses `America/Sao_Paulo`, independently of the host timezone.
All news and publisher test fixtures must use `news_today()` for publication
and scheduling dates, rather than `date.today()`. Between 00:00 and 02:59 UTC,
a UTC runner is one calendar day ahead of the publication timezone. This used
to hide fixtures as future posts (13 failures and 3 errors in CI run 303).
The focused date regression also checks 00:30 and 03:30 UTC.

Run the news tests with `TZ=UTC` as well as the full suite. Keep the assertions
for public/private visibility, translated content, query counts and ETags.

## Production verification without diagnostic email floods

Run the standalone checker from the operator's machine; it uses only HTTPS GET,
never imports Django and never opens a production database or SMTP connection:

```sh
python scripts/check_public_pages.py /pt-br/ /pt-br/news/35/
```

It rejects absolute and protocol-relative input URLs before network access.
Failed HTTP requests fail the command rather than reporting a successful check.

Prefer ordinary public HTTP GETs for live smoke checks. Do not run the complete
test suite against production data. Django's `Client()` defaults to the synthetic
host `testserver`; using it from a production shell does not automatically enable
the test runner's in-memory email backend. Repeated invalid hosts can therefore
send real `DisallowedHost` emails through the production SMTP configuration.

Do not add `testserver` or `*` to the production host allowlist, disable host
validation, or silence real production error notifications to fix such probes.
If a read-only in-process probe is necessary, scope its email backend override
and provide the actual configured host explicitly:

```python
from django.conf import settings
from django.test import Client, override_settings

with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
    response = Client(enforce_csrf_checks=True).get(
        '/pt-br/', HTTP_HOST=settings.PUBLIC_HOST, secure=True)
    assert response.status_code == 200
```

This changes settings only in that diagnostic process and only for the duration
of the context. Do not persist these diagnostic overrides in the running site's
configuration. Never save production error email bodies or SMTP settings in
repository artifacts; retain only a sanitized diagnosis.
