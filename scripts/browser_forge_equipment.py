"""Equipment/illustration behavior and PT-BR regression on the local Forge lab."""
import hashlib
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get('DND_TEST_BASE_URL', 'http://127.0.0.1:8873')
OUT = Path('_artefatos-agentes/forge-visual-equipment')


def settle(page):
    page.wait_for_function("!document.querySelector('[data-forge-root]').matches('[aria-busy],.is-stale')")


def pixels(page):
    return hashlib.sha256(page.locator('#forge-visual-canvas').screenshot()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for language in ('en', 'pt-br'):
                for width in (390, 1440):
                    page = browser.new_page(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    prefix = '/pt-br' if language == 'pt-br' else ''
                    page.goto(BASE + prefix + '/tools/forge/?equipment=longsword&enhancement=1&mode=advanced', wait_until='networkidle')
                    dismiss = page.get_by_role('button', name='Entendi' if prefix else 'Got it', exact=True)
                    if dismiss.count() and dismiss.is_visible():
                        dismiss.click()
                    expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
                    expect(page.locator('#forge-visual-model')).to_have_value('auto')
                    if prefix:
                        expect(page.locator('label:has(input[value=light])')).to_contain_text('Luz')
                        expect(page.locator('.forge-requirements')).to_contain_text('Criar Armas e Armaduras Mágicas')
                    plain = pixels(page)
                    page.locator('#forge-visual-effects input[value=fire]').check()
                    assert pixels(page) != plain, 'Effect must change the actual canvas'
                    page.locator('#forge-visual-clear').click()
                    for equipment, model in [('shield_heavy_steel', 'shield'), ('breastplate', 'armor'), ('longsword', 'longsword')]:
                        page.locator('#forge-equipment').select_option(equipment)
                        settle(page)
                        expect(page.locator('#forge-visual-canvas')).to_be_visible()
                        expect(page.locator('#forge-form input[name=visual_model]')).to_have_value(model)
                    page.locator('#forge-visual-model').select_option('shield')
                    expect(page.locator('#forge-visual-unmatched')).to_be_visible()
                    if prefix:
                        expect(page.locator('#forge-visual-unmatched')).to_contain_text('ilustração escolhida')
                        expect(page.locator('#theme-select option:checked')).to_have_text('Padrão')
                    for equipment in ('dagger', 'sword_bastard'):
                        page.locator('#forge-equipment').select_option(equipment)
                        settle(page)
                        expect(page.locator('#forge-visual-model')).to_have_value('auto')
                        expect(page.locator('#forge-visual-canvas')).to_be_hidden()
                        expect(page.locator('#forge-visual-missing')).to_be_visible()
                        expect(page.locator('.forge-value strong')).to_be_visible()
                        expect(page.locator('[data-forge-media-format=png]')).to_be_disabled()
                        if prefix:
                            expect(page.locator('#forge-visual-missing')).to_contain_text('ainda não tem uma ilustração')
                        # Explicit sharing preserves automatic mode, including missing art.
                        url = page.url
                        page.goto(url, wait_until='networkidle')
                        expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
                        expect(page.locator('#forge-visual-canvas')).to_be_hidden()
                    page.screenshot(path=str(OUT / f'{language}-{width}-missing.png'), full_page=True)
                    page.locator('#forge-equipment').select_option('longsword')
                    settle(page)
                    expect(page.locator('#forge-visual-canvas')).to_be_visible()
                    expect(page.locator('[data-forge-media-format=png]')).to_be_enabled()
                    page.screenshot(path=str(OUT / f'{language}-{width}-matched.png'), full_page=True)
                    assert not errors, errors
                    results.append({'language': language, 'width': width, 'passed': True,
                                    'automatic_switch': True, 'missing_art_not_substituted': True,
                                    'effects_change_pixels': True})
                    page.close()
        finally:
            browser.close()
    (OUT / 'results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    print(json.dumps(results))


if __name__ == '__main__':
    main()
