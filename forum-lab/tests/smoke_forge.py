"""Private Forge CRUD in disposable phpBB lab. Never use a production base URL."""
import json
import re
import secrets
import subprocess
import time
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from playwright.sync_api import sync_playwright, expect

BASE = 'http://127.0.0.1:18776'
CONTAINER = 'dnd-forge-visual-forum'
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '_artefatos-agentes/forge-persistence'
INDEX = BASE + '/forum/app.php/my-dnd/forge'
REVIEW = INDEX + '/review'


def php(script, *args, stdin=None):
    r = subprocess.run(['docker', 'exec', '-i', '-u', 'www-data', CONTAINER,
                        'php', '/qa/' + script, *args], input=stdin, text=True,
                       capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    return r.stdout


def tokens(page):
    return {key: page.locator(f'input[name="{key}"]').first.input_value()
            for key in ('creation_time', 'form_token')}


def post(page, url, data):
    time.sleep(1.1)
    return page.request.post(url, form=data, max_redirects=0)


def login(page, user, password):
    page.goto(BASE + '/forum/ucp.php?mode=login')
    page.locator('[name="username"]').fill(user)
    page.locator('[name="password"]').fill(password)
    time.sleep(6)
    page.locator('input[name="login"]').click()
    expect(page.locator('body')).to_contain_text(user, timeout=15000)


def show_review(page, config, saved_id=0, saved_revision=1):
    # Real top-level browser POST: hidden form rather than fetch/document injection.
    page.goto(INDEX)
    page.evaluate('''([url, config, saved, revision]) => {
      const f=document.createElement('form');f.method='post';f.action=url;
      for (const [name,value] of [['configuration',config],['saved_id',String(saved)],['saved_revision',String(saved ? revision : 0)]]) {
        const i=document.createElement('input');i.name=name;i.value=value;i.type='hidden';f.append(i);
      } document.body.append(f);f.submit();
    }''', [REVIEW, json.dumps(config, ensure_ascii=False), saved_id, saved_revision])
    page.wait_for_url('**/my-dnd/forge/review')
    page.locator('main h1').wait_for()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    users = [('chatqa_' + secrets.token_hex(4), secrets.token_urlsafe(24)) for _ in range(2)]
    created = []
    checks = []
    def check(condition, label):
        assert condition, label
        checks.append(label)
    config = {'version': 1, 'name': 'Espada de João <img src=x onerror=alert(1)>',
              'forge_query': 'equipment=longsword&enhancement=1&abilities=145&abilities=147&mode=advanced&step=3&name=Jo%C3%A3o%26A&description=' + quote('🙂' * 1700),
              'visual': {'model': 'longsword', 'effects': ['fire', 'light', 'protection'],
                         'intensity': 123.5, 'duration': 4, 'art_tier': 'greater'}}
    try:
        for user, password in users:
            php('smoke-user.php', 'create', user, stdin=password)
            created.append(user)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={'width': 390, 'height': 844})
            page = ctx.new_page()
            r = page.goto(INDEX)
            check('no-store' in r.headers['cache-control'], 'private no-store index')
            check(r.headers['x-robots-tag'] == 'noindex, nofollow', 'private noindex')
            check(page.request.get(REVIEW).status == 405, 'review POST only')
            check(post(page, INDEX, {'action': 'create', 'configuration': json.dumps(config)}).status == 403, 'anonymous save rejected')
            show_review(page, config)
            check(page.locator('a[target="_blank"]').count() >= 1, 'explicit login tab')
            before = page.locator('[name="configuration"]').input_value()
            check(json.loads(before) == config, 'guest configuration intact and escaped')
            check(page.locator('img[onerror]').count() == 0, 'guest XSS escaped')
            login_tab = ctx.new_page()
            login(login_tab, *users[0])
            page.get_by_role('button', name='Continuar após entrar').click()
            expect(page.get_by_label('Nome da configuração')).to_be_visible()
            check(json.loads(page.locator('[name="configuration"]').input_value()) == config, 'login round trip preserves configuration')
            check(post(page, INDEX, {'action': 'create', 'configuration': before}).status == 400, 'CSRF missing rejected')
            for key, value in [('media', 'data:image/png;base64,AAAA'), ('price', '0')]:
                bad = dict(config, **{key: value})
                check(post(page, INDEX, dict(tokens(page), action='create', configuration=json.dumps(bad))).status == 400, 'schema rejects ' + key)
            check(post(page, INDEX, dict(tokens(page), action='create', configuration='x' * 33000)).status == 400, 'oversize rejected')
            time.sleep(2)
            page.get_by_role('button', name='Salvar configuração', exact=True).click()
            page.wait_for_url(re.compile(r'.*/my-dnd/forge/\d+$'))
            url = page.url
            saved = int(url.rsplit('/', 1)[1])
            row = json.loads(php('forge-fixtures.php', 'read', users[0][0]))['rows'][0]
            check(json.loads(row['configuration']) == config, 'real database configuration exact')
            check(len(config['forge_query']) > 11000, 'long POST configuration preserved without truncation')
            check(page.locator('img[onerror]').count() == 0, 'stored name XSS escaped')
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'mobile no overflow')
            page.screenshot(path=str(OUT / 'saved-mobile.png'), full_page=True)
            reopened = page.request.get(url + '/open', max_redirects=0)
            cache_directives = {part.strip().lower() for part in reopened.headers.get('cache-control', '').split(',')}
            check(reopened.status == 200 and {'private', 'no-store'} <= cache_directives,
                  'owner gets private POST handoff')
            open_page = ctx.new_page()
            open_page.goto(url + '/open')
            open_form = open_page.locator('form:has(input[name="forge_query"])')
            check(open_form.get_attribute('action') == '/pt-br/tools/forge/'
                  and open_form.get_attribute('method') == 'post', 'same-origin fixed PT Forge POST target')
            query = parse_qs(open_page.locator('input[name="forge_query"]').input_value())
            check(query['abilities'] == ['145', '147'], 'repeated choices preserved in POST payload')
            check(open_page.locator('input[name="visual_effects"]').count() == 3, 'repeated visual effects preserved in POST payload')
            check(open_page.locator('input[name="saved_id"]').input_value() == str(saved) and open_page.locator('input[name="visual_art_tier"]').input_value() == 'greater', 'saved identity and art tier returned')
            check(open_page.locator('input[name="saved_revision"]').input_value() == '1', 'POST carries optimistic revision')
            check(query['name'] == ['João&A'] and len(config['forge_query'].encode()) > 20000, 'large Unicode query preserved over POST')
            sent = []
            open_page.on('request', lambda request: sent.append((request.method, request.url, request.post_data or '')) if '/tools/forge/' in request.url else None)
            open_form.locator('button[type=submit]').click()
            open_page.wait_for_url('**/pt-br/tools/forge/')
            check(any(method == 'POST' and len(request_url.encode()) < 4094 and len(body.encode()) > 20000 for method, request_url, body in sent), 'actual long Unicode handoff uses small-URL POST')
            check(open_page.locator('#forge-name').input_value() == 'João&A' and open_page.locator('#forge-form input[name="saved_revision"]').input_value() == '1', 'POST reopens exact custom text and revision')
            # Owner scope includes read, reopen, review/update and delete.
            other_ctx = browser.new_context()
            other = other_ctx.new_page()
            login(other, *users[1])
            check(other.goto(url).status == 404, 'other owner cannot read')
            check(other.request.get(url + '/open', max_redirects=0).status == 404, 'other owner cannot reopen')
            show_review(other, config)
            other_tokens = tokens(other)
            for action in ('update', 'delete'):
                check(post(other, url, dict(other_tokens, action=action, revision='1', configuration=before)).status == 404, 'other owner cannot ' + action)
            check(post(other, REVIEW, {'configuration': before, 'saved_id': str(saved), 'saved_revision': '1'}).status == 404, 'other owner cannot review overwrite')
            check(post(page, url, dict(other_tokens, action='update', revision='1', configuration=before)).status == 400, 'cross-owner CSRF rejected')
            # GET mutation parameters do not change a record.
            page.goto(url + '?action=delete')
            check(len(json.loads(php('forge-fixtures.php', 'read', users[0][0]))['rows']) == 1, 'GET cannot delete')
            config['visual']['effects'] = ['ice']
            config['visual']['art_tier'] = 'enhanced'
            config['name'] = 'Atualizada'
            show_review(page, config, saved)
            update_tokens = tokens(page)
            time.sleep(2)
            page.get_by_role('button', name='Atualizar configuração', exact=True).click()
            row = json.loads(php('forge-fixtures.php', 'read', users[0][0]))['rows'][0]
            check(row['revision'] == 2 or row['revision'] == '2', 'update revision increased')
            check(json.loads(row['configuration']) == config, 'update changes real saved definition')
            check(post(page, url, dict(update_tokens, action='update', revision='1', configuration=before)).status == 409, 'stale update rejected')
            stale = post(page, REVIEW, {'configuration': before, 'saved_id': str(saved), 'saved_revision': '1'})
            check(stale.status == 409 and 'Salvar como cópia' in stale.text(), 'stale Forge reopening cannot acquire latest revision')
            stale_tab = ctx.new_page()
            show_review(stale_tab, json.loads(before), saved, 1)
            check(json.loads(stale_tab.locator('[name="configuration"]').input_value()) == json.loads(before), 'stale review preserves unsaved draft')
            expect(stale_tab.get_by_role('alert')).to_contain_text('mudou desde')
            check(stale_tab.locator('input[name="action"]').input_value() == 'create', 'conflict permits explicit copy only')
            check(post(page, REVIEW, {'configuration': before, 'saved_id': str(saved)}).status == 400, 'saved update requires opened revision')
            check(post(page, url, {'action': 'delete', 'revision': '2'}).status == 400, 'delete CSRF required')
            page.goto(url)
            time.sleep(2)
            page.get_by_role('checkbox').check()
            page.get_by_role('button', name='Excluir configuração').click()
            check(page.request.get(url).status == 404, 'delete persisted')
            # Existing My D&D collections remain fully functional.
            page.goto(BASE + '/forum/app.php/my-dnd?dnd_lang=pt-br')
            page.get_by_label('Nova coleção').fill('Forge regression collection')
            time.sleep(2)
            page.get_by_role('button', name='Criar coleção').click()
            expect(page.get_by_role('heading', name='Forge regression collection')).to_be_visible()
            checks.append('existing collection create/detail preserved')
            php('forge-fixtures.php', 'limit', users[0][0])
            show_review(page, config)
            check(post(page, INDEX, dict(tokens(page), action='create', configuration=json.dumps(config))).status == 409, '50 owner configurations maximum')
            check(json.loads(php('forge-fixtures.php', 'count', users[0][0]))['count'] == 50, 'limit rejection does not insert')
            page.goto(INDEX + '?dnd_lang=en-us')
            expect(page.get_by_role('heading', name='My Forge configurations')).to_be_visible()
            first_link = page.locator('main li a').first.get_attribute('href')
            page.goto(BASE + first_link)
            english_open = page.request.get(page.url + '/open', max_redirects=0)
            open_page.goto(page.url + '/open')
            open_form = open_page.locator('form:has(input[name="forge_query"])')
            check(english_open.status == 200 and 'location' not in english_open.headers
                  and open_form.get_attribute('action') == '/tools/forge/'
                  and open_form.get_attribute('method') == 'post', 'EN forge private POST reopen path')
            page.set_viewport_size({'width': 1440, 'height': 1000})
            page.screenshot(path=str(OUT / 'saved-desktop-en.png'), full_page=True)
            check(json.loads(php('forge-fixtures.php', 'delete_account', users[0][0]))['account_cleanup'], 'account deletion removes configurations and collections')
            created.remove(users[0][0])
            browser.close()
        (OUT / 'smoke.json').write_text(json.dumps({'passed': len(checks), 'checks': checks,
                                                   'environment': BASE, 'production_writes': False}, indent=2), encoding='utf-8')
        print(json.dumps({'passed': len(checks), 'evidence': str(OUT / 'smoke.json')}))
    finally:
        for user in created:
            php('smoke-user.php', 'delete', user)


if __name__ == '__main__':
    main()
