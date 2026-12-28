"""Forge -> private phpBB review/save/reopen on the disposable integrated lab."""
import json
import secrets
import subprocess
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:18776'
OUT = Path('_artefatos-agentes/forge-negative/mydnd-browser')


def helper(script, action, username, password=None):
    args = ['docker', 'exec', '-i', '-u', 'www-data', 'dnd-forge-visual-forum',
            'php', '/qa/' + script, action, username]
    result = subprocess.run(args, input=(password + '\n' if password else ''), text=True,
                            capture_output=True, check=True, encoding='utf-8')
    return result.stdout


def main():
    username, password = 'chatqa_' + secrets.token_hex(4), secrets.token_urlsafe(24)
    OUT.mkdir(parents=True, exist_ok=True)
    result = {'environment': 'disposable phpBB clone18776 + Django8873; no production'}
    helper('smoke-user.php', 'create', username, password)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
            leaks = []
            def check_private_request(request):
                for field, value in [('url', request.url), ('referer', request.headers.get('referer', ''))]:
                    if any(marker in unquote(value) for marker in ('Aurora privada', 'á' * 20)):
                        leaks.append({'field': field, 'method': request.method})
            context.on('request', check_private_request)
            page = context.new_page(); errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(BASE + '/pt-br/tools/forge/?equipment=longsword&enhancement=1&mode=advanced', wait_until='networkidle')
            dismiss = page.get_by_role('button', name='Entendi', exact=True)
            if dismiss.count() and dismiss.is_visible():
                dismiss.click()
            expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
            levels = {'negative': 150, 'acid': 0, 'poison': 35}
            for effect, level in levels.items():
                page.locator(f'#forge-visual-effects input[value={effect}]').check()
                page.locator(f'#forge-intensity-{effect}').fill(str(level))
            page.locator('#forge-name').fill('Aurora privada de teste')
            # UTF-8 percent encoding produces a genuinely long URL, within form limits.
            description = 'Descrição ' + 'á' * 1800
            page.locator('#forge-description').fill(description)
            page.wait_for_function("!document.querySelector('[data-forge-root]').matches('[aria-busy],.is-stale')")
            expect(page.locator('#forge-save')).to_be_enabled()
            with page.expect_popup() as info:
                page.locator('#forge-save').click()
            review = info.value; review.wait_for_load_state('networkidle')
            assert json.loads(helper('forge-fixtures.php', 'read', username))['count'] == 0
            expect(review.locator('input[name=configuration]')).to_have_count(1)
            with review.expect_popup() as login_info:
                review.locator('a[target="_blank"]').filter(has_text='Entrar').click()
            login = login_info.value; login.wait_for_load_state('networkidle')
            login.locator('#username').fill(username); login.locator('#password').fill(password)
            login.wait_for_timeout(6100)
            login.locator('input[name=login]').click()
            login.wait_for_load_state('networkidle')
            review.locator('form:has(input[name=configuration]) button[type=submit]').click(); review.wait_for_load_state('networkidle')
            expect(review.locator('#forge-save-name')).to_have_value('Aurora privada de teste')
            assert json.loads(helper('forge-fixtures.php', 'read', username))['count'] == 0
            review.wait_for_timeout(6100)
            review.locator('form:has(input[name=action][value=create]) button[type=submit]').click()
            review.wait_for_load_state('networkidle')
            stored = json.loads(helper('forge-fixtures.php', 'read', username))
            assert stored['count'] == 1
            definition = json.loads(stored['rows'][0]['configuration'])
            assert 'prices' not in definition and 'media' not in definition
            assert definition['visual']['follow_equipment'] is True
            assert definition['visual']['effect_intensities'] == levels
            handoffs = []
            open_responses = []
            review.on('request', lambda request: handoffs.append({
                'method': request.method,
                'url_bytes': len(request.url.encode('utf-8')),
                'body_bytes': len((request.post_data or '').encode('utf-8')),
            }) if request.method == 'POST' and '/tools/forge/' in request.url else None)
            review.on('response', lambda response: open_responses.append({
                'status': response.status, 'url': response.url,
                'location': response.headers.get('location', ''),
            }) if '/open' in response.url else None)
            review.locator('a[href$="/open"]').click(); review.wait_for_load_state('networkidle')
            if len(review.url.encode('utf-8')) >= 4094:
                raise AssertionError({'open_url_bytes': len(review.url.encode('utf-8')),
                                      'open_responses': open_responses[-4:]})
            review.locator('form[action*="/tools/forge/"] button[type=submit]').click()
            review.wait_for_load_state('networkidle')
            assert handoffs and handoffs[-1]['url_bytes'] < 4094, handoffs
            assert 4094 < handoffs[-1]['body_bytes'] < 24_000, handoffs
            assert len(review.url.encode('utf-8')) < 4094, len(review.url.encode('utf-8'))
            expect(review.locator('#forge-name')).to_have_value('Aurora privada de teste')
            expect(review.locator('#forge-description')).to_have_value(description)
            expect(review.locator('#forge-form input[name=saved_id]')).to_have_value(str(stored['rows'][0]['forge_id']))
            expect(review.locator('#forge-form input[name=saved_revision]')).to_have_value('1')
            expect(review.locator('#forge-form input[name=visual_follow_equipment]')).to_have_value('yes')
            expect(review.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
            for effect, level in levels.items():
                expect(review.locator(f'#forge-intensity-{effect}')).to_have_value(str(level))
            expect(review.locator('.forge-value strong')).to_be_visible()
            # Recalculation, visual controls, comparison and exports stay private too.
            review.locator('#forge-enhancement').select_option('2')
            review.wait_for_function("!document.querySelector('[data-forge-root]').matches('[aria-busy],.is-stale')")
            expect(review.locator('.forge-value strong')).to_contain_text('8.315')
            review.locator('#forge-intensity-negative').fill('123')
            review.locator('#forge-pin').click()
            expect(review.locator('.forge-comparison')).to_be_visible()
            review.wait_for_function("!document.querySelector('[data-forge-root]').matches('[aria-busy],.is-stale')")
            assert '?' not in review.url
            with review.expect_popup() as printed_info:
                review.locator('[data-forge-export=html]').click()
            printed = printed_info.value
            printed.wait_for_load_state('networkidle')
            assert '?' not in printed.url
            assert description in printed.locator('body').inner_text()
            printed.close()
            with review.expect_download() as download_info:
                review.locator('[data-forge-export=json]').click()
            exported = json.loads(Path(download_info.value.path()).read_text(encoding='utf-8'))
            assert exported['custom']['description'] == description
            assert exported['configuration']['enhancement'] == 2
            assert exported['visual']['effect_intensities'] == {**levels, 'negative': 123}
            review.locator('#forge-copy').click()
            expect(review.locator('#forge-status')).to_contain_text('Salve-a no My D&D')
            assert '?' not in review.url
            assert not leaks, leaks
            result.update({'guest_draft_preserved': True, 'login_in_separate_tab': True,
                           'review_did_not_save': True, 'explicit_csrf_save': True,
                           'reopened_private_definition': True, 'individual_effects_save_reopen_export': True,
                           'reopened_url_bytes': len(review.url.encode('utf-8')),
                           'reopen_transport': handoffs[0],
                           'revision_roundtrip': True, 'rules_recalculated': True,
                           'game_name_description_exact': True, 'errors': errors,
                           'no_private_url_or_referer': True, 'private_recalculation_and_exports': True,
                           'limit': 'Reopen uses bounded same-site POST body; URL stays under default Gunicorn request-line limit.'})
            assert not errors, errors
            review.screenshot(path=str(OUT / 'reopened.png'), full_page=True)
            browser.close()
        (OUT / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(result, ensure_ascii=False))
    finally:
        helper('smoke-user.php', 'delete', username)


if __name__ == '__main__':
    main()
