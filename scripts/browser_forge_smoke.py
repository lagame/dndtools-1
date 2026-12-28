"""Real browser flows for the stateless forge; run against disposable local QA."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('DND_TEST_BASE_URL', 'http://127.0.0.1:8873')
OUTPUT = Path(os.environ.get('DND_QA_OUTPUT', '_artefatos-agentes/forja/browser'))


def settled(page):
    page.wait_for_function("!document.querySelector('[data-forge-root]').matches('[aria-busy],.is-stale')")
    expect(page.locator('.forge-value strong')).to_be_visible()


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    checks = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            languages = os.environ.get('DND_QA_LANGUAGES', 'en,pt-br').split(',')
            for language in ('' if value == 'en' else '/' + value for value in languages):
                for width in (390, 1440):
                    page = browser.new_page(viewport={'width': width, 'height': 950})
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    response = page.goto(BASE + language + '/tools/forge/?mode=advanced', wait_until='networkidle')
                    assert response.status == 200
                    dismiss = page.get_by_role('button', name='Entendi' if language else 'Got it', exact=True)
                    if dismiss.count() and dismiss.is_visible():
                        dismiss.click()
                    expect(page.locator('h1')).to_have_text('A Forja' if language else 'The Forge')
                    page.locator('#forge-equipment').select_option('longsword')
                    page.locator('#forge-enhancement').select_option('1')
                    settled(page)
                    expect(page.locator('.forge-value strong')).to_contain_text('2.315' if language else '2,315')
                    page.locator('#forge-ability-query').fill('Profana' if language else 'Unholy')
                    page.locator('[data-ability-id="3"] button').click()
                    settled(page)
                    expect(page.locator('.forge-value strong')).to_contain_text('18.315' if language else '18,315')
                    page.locator('details:has(#forge-books) > summary').click()
                    page.locator('#forge-books input[value="6"]').check()
                    expect(page.locator('.forge-problems')).to_be_visible()
                    expect(page.locator('.forge-value')).to_have_count(0)
                    page.locator('#forge-books input[value="6"]').uncheck()
                    settled(page)
                    page.locator('details:has(#forge-books) > summary').click()
                    page.locator('[data-ability-id="3"] button').click()
                    settled(page)
                    expect(page.locator('.forge-value strong')).to_contain_text('2.315' if language else '2,315')
                    page.locator('#forge-clear-search').click()
                    page.locator('#forge-name').fill('Aurora <script>')
                    page.locator('#forge-budget').fill('3000')
                    page.locator('#forge-budget').blur()
                    expect(page.locator('.forge-sheet h2')).to_have_text('Aurora <script>')
                    settled(page)
                    expect(page.locator('.forge-budget')).to_have_class('forge-budget is-within')
                    page.locator('#forge-pin').click()
                    expect(page.locator('.forge-comparison')).to_be_visible()
                    page.locator('#forge-enhancement').select_option('2')
                    settled(page)
                    expect(page.locator('.forge-budget')).to_have_class('forge-budget is-over')
                    assert page.locator('.forge-comparison').inner_text().find('Aurora <script>') >= 0
                    page.screenshot(path=str(OUTPUT / f'forge-{language.strip("/") or "en"}-{width}.png'), full_page=True)
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow'
                    # Server export preserves the configuration and safely renders custom text.
                    export_data = page.evaluate("Object.fromEntries(new URLSearchParams(window.DNDForge.getState().query))")
                    exported = page.request.post(BASE + language + '/tools/forge/', form={**export_data, 'export': 'json'})
                    assert exported.status == 200
                    assert exported.json()['configuration']['enhancement'] == 2
                    printed = page.request.post(BASE + language + '/tools/forge/', form={**export_data, 'export': 'html'})
                    assert printed.status == 200 and '&lt;script&gt;' in printed.text()
                    assert '<script>' not in printed.text()
                    # Sharing is explicit; the address bar keeps private state out.
                    assert '?' not in page.url
                    page.context.grant_permissions(['clipboard-read', 'clipboard-write'])
                    page.locator('#forge-copy').click()
                    shared = page.evaluate('navigator.clipboard.readText()')
                    if not language and width == 1440:
                        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw new Error('QA clipboard denied'); }; }")
                        page.locator('#forge-copy').click()
                        expect(page.locator('#forge-status input')).to_have_value(shared)
                    page.goto(shared, wait_until='networkidle')
                    expect(page.locator('#forge-name')).to_have_value('Aurora <script>')
                    expect(page.locator('.forge-comparison')).to_be_visible()
                    settled(page)
                    # Physical components expose only their own controls.
                    page.locator('#forge-equipment').select_option('quarterstaff')
                    settled(page)
                    expect(page.locator('[data-forge-double]')).to_be_visible()
                    page.locator('#forge-secondary-enhancement').select_option('1')
                    settled(page)
                    page.locator('#forge-equipment').select_option('shield_heavy_steel')
                    settled(page)
                    page.locator('[data-forge-shield] summary').click()
                    page.locator('[name=shield_attack]').check()
                    settled(page)
                    expect(page.locator('#forge-shield-equipment')).to_have_value('shield_heavy')
                    # No .tool-actions hiding regression: own live controls remain operable.
                    expect(page.locator('#forge-pin')).to_be_visible()
                    assert not errors, errors
                    checks.append({'language': language or 'en', 'width': width, 'status': 'passed'})
                    (OUTPUT / 'results.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
                    page.close()
            context = browser.new_context(java_script_enabled=False)
            page = context.new_page()
            response = page.goto(BASE + '/tools/forge/?equipment=longsword&enhancement=1')
            assert response.status == 200
            expect(page.locator('.forge-native-abilities').first).to_be_visible()
            expect(page.locator('#forge-form button[type=submit]')).to_be_visible()
            page.locator('#forge-name').fill('Private no-JS <script>')
            page.locator('#forge-description').fill('á' * 1800)
            # Native keyboard submission also covers accessibility without JS.
            page.locator('#forge-form button[type=submit]').press('Enter')
            page.wait_for_load_state('networkidle')
            assert '?' not in page.url
            expect(page.locator('#forge-description')).to_have_value('á' * 1800)
            with page.expect_popup() as printed_info:
                page.locator('[data-forge-export=html]').click()
            printed = printed_info.value
            printed.wait_for_load_state('networkidle')
            assert '?' not in printed.url and 'á' * 1800 in printed.locator('body').inner_text()
            checks.append({'javascript': False, 'status': 'passed'})
            context.close()
        finally:
            browser.close()
    (OUTPUT / 'results.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
    print(json.dumps(checks))


if __name__ == '__main__':
    main()
