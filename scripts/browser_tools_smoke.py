"""Exercise real GET/AJAX calculator flows against the disposable ToolPagesTest fixtures."""
import os
import re
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('DND_TEST_BASE_URL', 'http://127.0.0.1:8765')
OUTPUT = os.environ.get('DND_QA_OUTPUT')


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for language in ('', '/pt-br'):
                for width in (390, 1440):
                    page = browser.new_page(viewport={'width': width, 'height': 900})
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    response = page.goto(BASE + language + '/tools/', wait_until='networkidle')
                    assert response.status == 200
                    dismiss = page.get_by_role('button', name='Got it' if not language else 'Entendi', exact=True)
                    if dismiss.count() and dismiss.is_visible():
                        dismiss.click()
                    expect(page.locator('h1')).to_contain_text('Ferramentas' if language else 'tools', ignore_case=True)
                    assert page.locator('a[href="' + language + '/tools/ability-scores/"]').count()
                    page.goto(BASE + language + '/tools/ability-scores/', wait_until='networkidle')
                    page.locator('[name=preset][value=elite]').click()
                    expect(page.locator('[name=str]')).to_have_value('15')
                    expect(page.locator('#ability-meter')).to_contain_text('25')
                    page.locator('[name=preset][value=reset]').click()
                    expect(page.locator('[name=str]')).to_have_value('8')
                    expect(page.locator('#ability-summary')).to_contain_text('requisito' if language else 'requirement')
                    page.goto(BASE + language + '/tools/discover/?kind=potion', wait_until='networkidle')
                    expect(page.locator('.tool-output h2')).to_contain_text('0')
                    page.locator('#discover-kind').select_option('wand')
                    page.locator('#discover-q').fill('Bola de Fogo' if language else 'Fireball')
                    page.locator('#discover-budget').fill('6000')
                    page.locator('#discover-basis').select_option('create')
                    page.locator('.tool-submit').click()
                    expect(page.locator('.tool-output h2')).to_contain_text('1')
                    expect(page.locator('.tool-output')).to_contain_text('5.625' if language else '5,625')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    if OUTPUT:
                        page.screenshot(path=str(Path(OUTPUT) / f'discovery-{language.strip("/") or "en"}-{width}.png'), full_page=True)
                    page.goto(BASE + language + '/tools/item-creation/?mode=item', wait_until='networkidle')
                    page.locator('#tool-price').fill('8000')
                    page.locator('#tool-full').fill('315')
                    expect(page.locator('.tool-price-value')).to_have_text('8.315' if language else '8,315')
                    search = page.locator('#tool-search-item')
                    search.fill('Ring of Testing')
                    page.locator('#tool-options-item [role=option]').first.click()
                    expect(page.locator('#tool-price')).to_have_value(re.compile(r'^2000(?:\.00)?$'))
                    expect(page.locator('#tool-full')).to_have_value('0')
                    expect(page.locator('.tool-price-value')).to_have_text('2.000' if language else '2,000')
                    page.locator('#tool-price').fill('3000')
                    expect(page.locator('.tool-price-value')).to_have_text('3.000' if language else '3,000')
                    page.reload(wait_until='networkidle')
                    expect(page.locator('#tool-price')).to_have_value('3000')
                    page.goto(BASE + language + '/tools/item-creation/', wait_until='networkidle')
                    search = page.locator('#tool-search-spell')
                    search.fill('Bola de Fogo' if language else 'Fireball')
                    expect(page.locator('#tool-options-spell [role=option]').first).to_be_visible()
                    search.press('ArrowDown')
                    search.press('Enter')
                    expect(page.locator('.tool-picked-name')).to_contain_text('Bola de Fogo' if language else 'Fireball')
                    expect(page.locator('[data-kind=potion] .tool-status')).to_contain_text('Não permitido' if language else 'Not allowed')
                    expect(page.locator('[data-kind=potion] .tool-price-value')).to_have_count(0)
                    expect(page.locator('[data-kind=potion] .tool-facts')).to_have_count(0)
                    expect(page.locator('[data-kind=scroll] .tool-price-value')).to_have_text('375')
                    for theme in ('standard', 'dark'):
                        page.locator('#theme-select').select_option(theme)
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (language, width)
                    if OUTPUT:
                        path = Path(OUTPUT)
                        path.mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(path / f'tools-{language.strip("/") or "en"}-{width}.png'), full_page=True)
                    page.goto(BASE + language + '/tools/item-upgrades/', wait_until='networkidle')
                    page.locator('#upgrade-slot').select_option('feet')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('4.000' if language else '4,000')
                    page.locator('#upgrade-old').select_option('2')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_count(0)
                    page.locator('#upgrade-new').select_option('4')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('12.000' if language else '12,000')
                    expect(page.locator('#upgrade-output .tool-facts')).to_contain_text('480')
                    page.reload(wait_until='networkidle')
                    expect(page.locator('#upgrade-new')).to_have_value('4')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    if OUTPUT:
                        page.screenshot(path=str(Path(OUTPUT) / f'upgrades-{language.strip("/") or "en"}-{width}.png'), full_page=True)
                    page.goto(BASE + language + '/tools/item-upgrades/?method=combine&old_price=2500&new_price=8500&slot=ring', wait_until='networkidle')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_count(0)
                    for effect in (0, 1):
                        page.locator(f'#e{effect}_source_affinity').select_option('matching')
                        page.locator(f'#e{effect}_affinity').select_option('matching')
                    page.locator('[name=confirmed]').check()
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('9.750' if language else '9,750')
                    page.locator('[name=effects_action][value=add]').click()
                    expect(page.locator('[name=effect_count]')).to_have_value('3')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_count(0)
                    page.locator('#e2_common').select_option('deflection')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('11.750' if language else '11,750')
                    page.reload(wait_until='networkidle')
                    expect(page.locator('[name=effect_count]')).to_have_value('3')
                    page.locator('[name=effects_action][value=remove]').click()
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('9.750' if language else '9,750')
                    # A relocated effect has an explicit affinity decision, not a guessed one.
                    page.locator('#upgrade-slot').select_option('feet')
                    page.locator('#upgrade-kind').select_option('wondrous')
                    page.locator('#e1_affinity').select_option('unusual')
                    expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('14.000' if language else '14,000')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    if OUTPUT:
                        page.screenshot(path=str(Path(OUTPUT) / f'combination-{language.strip("/") or "en"}-{width}.png'), full_page=True)
                    assert not errors, errors
                    page.close()
                context = browser.new_context(java_script_enabled=False)
                page = context.new_page()
                page.goto(BASE + language + '/tools/item-creation/?q=Fireball', wait_until='networkidle')
                page.locator('.tool-candidates a').first.press('Enter')
                expect(page.locator('[data-kind=potion] .tool-status')).to_contain_text('Não permitido' if language else 'Not allowed')
                page.goto(BASE + language + '/tools/item-creation/?mode=item&q=Ring', wait_until='networkidle')
                page.locator('.tool-candidates a').first.press('Enter')
                expect(page.locator('#tool-price')).to_have_value(re.compile(r'^2000(?:\.00)?$'))
                page.locator('#tool-price').fill('3000')
                page.locator('.tool-submit').press('Enter')
                expect(page.locator('#tool-price')).to_have_value('3000')
                page.goto(BASE + language + '/tools/item-upgrades/?effect=dex&old=2&new=4&slot=feet', wait_until='networkidle')
                expect(page.locator('#upgrade-output .tool-price-value')).to_have_text('12.000' if language else '12,000')
                context.close()
        finally:
            browser.close()
    print('Tools browser checks passed: EN/PT, 390/1440px, GET without JS and real AJAX autocomplete.')


if __name__ == '__main__':
    main()
