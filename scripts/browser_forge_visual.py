"""Real visual UI flows against disposable local browser; never production."""
import json
import os
from pathlib import Path
from urllib.parse import parse_qs
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get('DND_TEST_BASE_URL', 'http://127.0.0.1:8873')
OUT = Path('_artefatos-agentes/forja-visual/browser')


def settle(page):
    page.wait_for_function("!document.querySelector('[data-forge-root]').matches('[aria-busy],.is-stale')")
    expect(page.locator('.forge-value strong')).to_be_visible()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for lang in os.environ.get('DND_QA_LANGUAGES', 'en,pt-br').split(','):
                prefix = '' if lang == 'en' else '/pt-br'
                for width in (390, 1440):
                    page = browser.new_page(viewport={'width': width, 'height': 950}, reduced_motion='reduce')
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.goto(BASE + prefix + '/tools/forge/', wait_until='networkidle')
                    dismiss = page.get_by_role('button', name='Got it' if lang == 'en' else 'Entendi', exact=True)
                    if dismiss.count() and dismiss.is_visible():
                        dismiss.click()
                    expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
                    expect(page.locator('#forge-visual-pause')).to_have_attribute('aria-pressed', 'true')
                    expect(page.locator('[data-guide-step="2"]')).to_be_hidden()
                    page.locator('#forge-equipment').select_option('longsword')
                    settle(page)
                    page.locator('#forge-guide-next').click()
                    expect(page.locator('[data-guide-step="2"]')).to_be_visible()
                    page.locator('#forge-enhancement').select_option('1')
                    settle(page)
                    before = page.evaluate('JSON.stringify(window.DNDForge.getState().configuration)')
                    price = page.locator('.forge-value strong').inner_text()
                    for effect in ('fire', 'ice', 'lightning'):
                        page.locator(f'#forge-visual-effects input[value="{effect}"]').check()
                    page.locator('#forge-visual-effects input[value="acid"]').click()
                    expect(page.locator('#forge-visual-effects input[value="acid"]')).not_to_be_checked()
                    assert page.locator('#forge-visual-effects input:checked').count() == 3
                    for effect in ('fire', 'ice', 'lightning'):
                        page.locator('#forge-intensity-' + effect).fill('0')
                    assert page.evaluate('JSON.stringify(window.DNDForge.getState().configuration)') == before
                    assert page.locator('.forge-value strong').inner_text() == price
                    assert json.loads(parse_qs(page.url.split('?', 1)[1])['visual_effect_intensities'][0]) == {'fire': 0, 'ice': 0, 'lightning': 0}
                    page.locator('#forge-visual-art-tier').select_option('enhanced')
                    page.locator('#forge-visual-model').select_option('shield')
                    expect(page.locator('#forge-visual-art-tier')).to_have_value('base')
                    assert page.locator('#forge-visual-art-tier option[value="greater"]').is_disabled()
                    assert not errors, errors
                    page.locator('#forge-guide-next').click()
                    page.locator('#forge-name').fill('Aurora visual')
                    settle(page)
                    page.locator('[data-forge-mode="advanced"]').click()
                    expect(page.locator('#forge-enhancement')).to_have_value('1')
                    expect(page.locator('#forge-name')).to_have_value('Aurora visual')
                    page.locator('[data-forge-mode="guided"]').click()
                    expect(page.locator('#forge-name')).to_be_visible()
                    # Capture actual review POST, without touching any forum data.
                    posts = []
                    def intercept(route):
                        posts.append(parse_qs(route.request.post_data or ''))
                        route.fulfill(status=200, content_type='text/html', body='<h1>Review transport captured by local QA</h1>')
                    page.context.route('**/forum/app.php/my-dnd/forge/review', intercept)
                    with page.expect_popup() as popup_info:
                        page.locator('#forge-save').click()
                    popup_info.value.wait_for_load_state(); popup_info.value.close()
                    assert len(posts) == 1
                    definition = json.loads(posts[0]['configuration'][0])
                    assert definition['visual']['effects'] == ['fire', 'ice', 'lightning']
                    assert definition['visual']['effect_intensities'] == {'fire': 0, 'ice': 0, 'lightning': 0}
                    assert definition['name'] == 'Aurora visual'
                    assert 'prices' not in definition and 'result' not in definition
                    assert 'compare=' not in definition['forge_query']
                    assert 'visual_' not in definition['forge_query']
                    # Only the explicit sharing action includes private text.
                    assert '?' not in page.url
                    page.context.grant_permissions(['clipboard-read', 'clipboard-write'])
                    page.locator('#forge-copy').click()
                    share = page.evaluate('navigator.clipboard.readText()')
                    page.goto(share, wait_until='networkidle')
                    expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
                    expect(page.locator('#forge-name')).to_have_value('Aurora visual')
                    expect(page.locator('#forge-visual-model')).to_have_value('shield')
                    assert page.locator('#forge-visual-effects input:checked').count() == 3
                    for theme in ('standard', 'dark', 'oled', 'simple'):
                        page.locator('#theme-select').select_option(theme)
                        page.wait_for_timeout(150)
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), theme
                        expect(page.locator('#forge-visual-canvas')).to_be_visible()
                        page.locator('#forge-visual-panel').screenshot(path=str(OUT / f'{lang}-{width}-{theme}.png'))
                    # A real local still download, including actual encoder output.
                    page.locator('.forge-media-options > summary').click()
                    with page.expect_download(timeout=30000) as download:
                        page.locator('[data-forge-media-format="png"]').click()
                    destination = OUT / f'{lang}-{width}.png'
                    download.value.save_as(destination)
                    assert destination.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
                    assert not errors, errors
                    results.append({'language': lang, 'width': width, 'themes': 4, 'passed': True,
                                    'mydnd_transport': 'captured POST only; forum tested separately',
                                    'download': str(destination), 'errors': errors})
                    (OUT / 'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
                    page.close()
        finally:
            browser.close()
    print(json.dumps(results, ensure_ascii=False))


if __name__ == '__main__':
    main()
