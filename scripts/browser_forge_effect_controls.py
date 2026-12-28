"""Local responsive/touch/keyboard checks of independent Forge effects."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:18776'
OUT = Path('_artefatos-agentes/forge-negative/responsive')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for language in ('en', 'pt-br'):
            for width in (360, 390, 1440):
                context = browser.new_context(viewport={'width': width, 'height': 900},
                                              is_mobile=width < 600, has_touch=width < 600,
                                              device_scale_factor=1, reduced_motion='reduce')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                prefix = '/pt-br' if language == 'pt-br' else ''
                page.goto(BASE + prefix + '/tools/forge/?equipment=longsword&enhancement=1&mode=advanced&visual_effects=negative&visual_effects=acid&visual_effects=poison', wait_until='networkidle')
                dismiss = page.get_by_role('button', name='Entendi' if prefix else 'Got it', exact=True)
                if dismiss.count() and dismiss.is_visible():
                    dismiss.click()
                expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
                expect(page.locator('.forge-effect-control')).to_have_count(3)
                levels = {'negative': 150, 'acid': 0, 'poison': 35}
                for effect, value in levels.items():
                    page.locator(f'#forge-intensity-{effect}').fill(str(value))
                def state():
                    return json.loads(page.locator('#forge-form input[name=visual_effect_intensities]').input_value())
                assert state() == levels
                negative = page.locator('#forge-intensity-negative')
                negative.focus(); negative.press('ArrowLeft')
                assert state() == {**levels, 'negative': 149}
                if width < 600:
                    negative.scroll_into_view_if_needed()
                    box = negative.bounding_box()
                    session = context.new_cdp_session(page)
                    x, y = box['x'] + box['width'] * .75, box['y'] + box['height'] / 2
                    session.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
                    session.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': box['x'] + box['width'] * .30, 'y': y}]})
                    session.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                    assert 20 < state()['negative'] < 80, state()
                    assert state()['acid'] == 0 and state()['poison'] == 35
                card = page.locator('.forge-effect-control[data-effect=negative]')
                card.get_by_role('button', name=('Intenso' if prefix else 'Intense') + ':', exact=False).click()
                assert state() == levels
                # Reopening a shared configuration must keep all individual values.
                link = page.url
                page.goto(link, wait_until='networkidle')
                expect(page.locator('#forge-visual-loading')).to_be_hidden(timeout=30000)
                assert state() == levels
                for theme in ('standard', 'dark', 'oled', 'simple'):
                    page.locator('#theme-select').select_option(theme)
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (language, width, theme)
                    for effect in levels:
                        slider = page.locator('#forge-intensity-' + effect)
                        box = slider.bounding_box()
                        assert box['width'] >= 180 and box['height'] >= 44, box
                        assert 0 <= box['x'] < width and box['x'] + box['width'] <= width + 1, box
                    if prefix and theme in ('standard', 'dark'):
                        page.locator('#forge-effect-controls').screenshot(path=str(OUT / f'controls-{width}-{theme}.png'))
                if prefix:
                    expect(page.locator('#forge-effect-controls')).to_contain_text('filamentos roxos')
                    expect(page.locator('#forge-effect-controls')).not_to_contain_text('Changes')
                expect(page.locator('.forge-value strong')).to_contain_text('2.315' if prefix else '2,315')
                page.locator('#forge-visual-effects input[value=acid]').uncheck()
                assert state() == {'negative': 150, 'poison': 35}
                page.locator('#forge-visual-effects input[value=acid]').check()
                assert state() == {'negative': 150, 'poison': 35, 'acid': 100}
                page.locator('#forge-visual-clear').click()
                expect(page.locator('.forge-effect-control')).to_have_count(0)
                assert not errors, errors
                results.append({'language': language, 'width': width, 'themes': 4, 'keyboard': True,
                                'touch_drag': width < 600, 'independent_levels': True, 'reload': True, 'no_overflow': True})
                context.close()
        browser.close()
    report = {'cases': results, 'source_hashes': {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in
             ['dndtools/static/js/forge-visual-ui.js', 'dndtools/static/css/forge.css']}}
    (OUT / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
