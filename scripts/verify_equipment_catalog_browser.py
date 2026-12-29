"""Read-only public equipment layout checks with the installed Edge browser."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = json.loads(args.snapshot.read_text(encoding='utf-8'))['items']
    selected = ['Full plate', 'Elven chain', 'Potions and oils', 'Deck of many things', 'Ioun stones']
    cases = [(r['state']['item']['name'], r['url']) for r in rows if r['state']['item']['name'] in selected]
    assert len(cases) == len(selected)
    cases.append(('Shortbow', '/items/players-handbook-v35--6/shortbow--2133/'))
    results = []
    screens = args.output.parent / 'browser-final'
    screens.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        context = browser.new_context()
        page = context.new_page()
        for name, path in cases:
            for locale in ['en', 'pt-br']:
                for width in [1440, 390]:
                    page.set_viewport_size({'width': width, 'height': 1000})
                    url = 'https://dndtools.quest' + ('/pt-br' if locale == 'pt-br' else '') + path
                    response = page.goto(url, wait_until='networkidle', timeout=60000)
                    assert response.status == 200, (url, response.status)
                    consent = page.get_by_role('button', name='Entendi', exact=True)
                    if consent.is_visible(): consent.click()
                    consent = page.get_by_role('button', name='Got it', exact=True)
                    if consent.is_visible(): consent.click()
                    image = page.locator('.item-original-image img')
                    image.scroll_into_view_if_needed()
                    page.wait_for_function("document.querySelector('.item-original-image img').naturalWidth > 0")
                    for theme in ['standard', 'modern', 'simple', 'dark', 'oled']:
                        page.locator('#theme-select').select_option(theme)
                        page.wait_for_timeout(100)
                        metrics = image.evaluate('''img => {
                            const s = getComputedStyle(img), r = img.getBoundingClientRect();
                            return {naturalWidth:img.naturalWidth,naturalHeight:img.naturalHeight,
                              width:r.width-parseFloat(s.borderLeftWidth)-parseFloat(s.borderRightWidth),
                              height:r.height-parseFloat(s.borderTopWidth)-parseFloat(s.borderBottomWidth),
                              documentWidth:document.documentElement.scrollWidth,
                              viewport:innerWidth,theme:document.documentElement.dataset.theme};
                        }''')
                        failures = []
                        if metrics['theme'] != theme: failures.append('theme')
                        if metrics['width'] > metrics['naturalWidth'] + 1 or metrics['height'] > metrics['naturalHeight'] + 1:
                            failures.append('upscaled_pixels')
                        if metrics['height'] > 385: failures.append('image_height')
                        expected_height = metrics['width'] * metrics['naturalHeight'] / metrics['naturalWidth']
                        if abs(metrics['height'] - expected_height) > 1: failures.append('aspect_ratio')
                        if metrics['documentWidth'] > width + 1: failures.append('page_overflow')
                        results.append(dict(name=name,locale=locale,width=width,theme=theme,url=url,
                                            image=metrics,failures=failures))
                        if locale == 'pt-br' and ((theme == 'standard' and name in ['Full plate','Shortbow'])
                            or (theme == 'dark' and name in ['Potions and oils','Deck of many things'])):
                            page.evaluate('window.scrollTo(0,0)')
                            page.wait_for_timeout(100)
                            page.screenshot(path=str(screens / f'{name.lower().replace(" ","-")}-{width}-{theme}.png'),full_page=True)
        browser.close()
    report = dict(cases=len(results),failed=sum(bool(r['failures']) for r in results),
                  no_response_interception=True,results=results)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print({key:report[key] for key in ['cases','failed']})
    raise SystemExit(bool(report['failed']))


if __name__ == '__main__':
    main()
