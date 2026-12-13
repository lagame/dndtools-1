"""Exercise news reactions, comments, permissions and all five theme palettes locally."""
import json
from itertools import product
import os
from pathlib import Path
import secrets
import subprocess
import time

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = 'http://127.0.0.1:18766'
CONTAINER = 'dndtools-forum_lab-1'
OUTPUT = ROOT / '_artefatos-agentes/26-12-13/noticias-social'


def run(args, content=None):
    result = subprocess.run(args, input=content, text=True, encoding='utf-8', capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stderr + result.stdout)[-1600:])
    return result.stdout


def fixture(action, news_id, username, **kwargs):
    output = run(['docker', 'exec', '-i', '-e', 'DND_FORUM_LAB=1', '-u', 'www-data', CONTAINER,
                  'php', '/tmp/dndtools-news-fixture.php'], json.dumps(dict(action=action, news_id=news_id, username=username, **kwargs)))
    return json.loads(output) if output.strip() else None


def make_user(name, password, new=False):
    run(['docker', 'exec', '-i', '-e', 'DND_FORUM_LAB=1', '-u', 'www-data', CONTAINER,
         'php', '/tmp/dndtools-smoke-user.php', 'create_new' if new else 'create', name], password)


def login(browser, username, password, news_id=None):
    context = browser.new_context(locale='pt-BR', viewport={'width': 390, 'height': 844})
    page = context.new_page()
    if news_id is None:
        page.goto(BASE + '/forum/ucp.php?mode=login')
    else:
        frame = load(page, news_id)
        frame.locator('.news-comments-toggle').click()
        frame.get_by_role('link', name='Entrar', exact=True).click()
    page.locator('input[name="username"]').fill(username)
    page.locator('input[name="password"]').fill(password)
    time.sleep(6)
    page.locator('input[name="login"]').click()
    if news_id is None:
        expect(page.locator('body')).to_contain_text(username)
    else:
        page.wait_for_function('(path)=>location.pathname===path && !new URL(location.href).searchParams.has("sid")', arg=f'/pt-br/news/{news_id}/')
    return context, page


def load(page, news_id, language='pt-br'):
    page.goto(BASE + ('/pt-br' if language == 'pt-br' else '') + f'/news/{news_id}/')
    dismiss = page.get_by_role('button', name='Entendi' if language == 'pt-br' else 'Got it', exact=True)
    if dismiss.is_visible(): dismiss.click()
    frame = page.frame_locator('[data-news-frame]')
    expect(frame.locator('#news-social')).to_be_visible(timeout=15000)
    return frame


def post(frame, label, message):
    frame.get_by_role('button', name='Comentários', exact=False).click()
    frame.locator('#news-comment-message').fill(message)
    frame.get_by_role('button', name=label, exact=True).click()
    expect(frame.locator('.news-comment-text').first).to_have_text(message)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name in ('smoke-user.php', 'news-fixture.php'):
        run(['docker', 'cp', str(ROOT / 'forum-lab/tests' / name), f'{CONTAINER}:/tmp/dndtools-{name}'])
    data = json.loads((OUTPUT / 'fixture.json').read_text())
    news_id = data['id']
    usernames = ['chatqa_' + secrets.token_hex(4) for _ in range(3)]
    password = secrets.token_urlsafe(24)
    created = []
    owner_sid = None
    results = []
    try:
        for index, username in enumerate(usernames):
            make_user(username, password, new=index == 2)
            created.append(username)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=os.environ.get('DND_BROWSER_EXECUTABLE', r'C:\Program Files\Google\Chrome\Application\chrome.exe'))
            guest = browser.new_context(locale='pt-BR')
            guest_page = guest.new_page()
            frame = load(guest_page, news_id)
            frame.get_by_role('button', name='Comentários', exact=False).click()
            expect(frame.get_by_role('link', name='Entrar', exact=True)).to_be_visible()
            url = BASE + f'/forum/app.php/news/{news_id}?dnd_lang=pt-br'
            response = guest.request.post(url, form={'action': 'react', 'reaction': 'love'})
            assert response.status == 403
            assert 'no-store' in response.headers['cache-control']
            first, page = login(browser, usernames[0], password, news_id)
            frame = load(page, news_id)
            time.sleep(2)
            # CSRF cannot be bypassed by an authenticated member.
            assert first.request.post(url, form={'action': 'react', 'reaction': 'love'}).status == 400
            for label in ['Curtir', 'Amei', 'Força', 'Haha', 'Uau', 'Triste', 'Grr']:
                frame.locator('.news-reaction-picker summary').click()
                with page.expect_response(lambda response: response.request.method == 'POST' and '/app.php/news/' in response.url) as saved:
                    frame.get_by_role('button', name=label, exact=True).click()
                if saved.value.status != 200:
                    expect(frame.locator('.news-social-error')).to_be_visible()
                    raise RuntimeError(frame.locator('.news-error-message').inner_text())
                expect(frame.locator('.news-reaction-picker summary')).to_contain_text(label)
                expect(frame.locator('.news-total')).to_have_text('1 reação')
            frame.locator('.news-reaction-picker summary').click()
            frame.get_by_role('button', name='Grr', exact=True).click()
            expect(frame.locator('.news-empty-reactions')).to_be_visible()
            # A draft survives a reaction change and a network failure.
            frame.locator('.news-comments-toggle').click()
            frame.locator('#news-comment-message').fill('Draft preserved ❤')
            frame.locator('.news-reaction-picker summary').click()
            frame.get_by_role('button', name='Amei', exact=True).click()
            expect(frame.locator('.news-reaction-picker summary')).to_contain_text('Amei')
            expect(frame.locator('#news-comment-message')).to_have_value('Draft preserved ❤')
            page.route('**/forum/app.php/news/*', lambda route: route.abort() if route.request.method == 'POST' else route.continue_())
            frame.get_by_role('button', name='Publicar comentário', exact=True).click()
            expect(frame.locator('.news-social-error')).to_be_visible()
            expect(frame.locator('#news-comment-message')).to_have_value('Draft preserved ❤')
            expect(frame.get_by_role('button', name='Publicar comentário', exact=True)).to_be_enabled()
            page.unroute('**/forum/app.php/news/*')
            message = '<script>alert("xss")</script> Comentário com coração ❤'
            frame.locator('#news-comment-message').fill(message)
            submitted = frame.locator('.news-comment-compose').evaluate('(form)=>Object.fromEntries(new FormData(form))')
            frame.get_by_role('button', name='Publicar comentário', exact=True).click()
            expect(frame.locator('.news-comment-text').first).to_have_text(message)
            assert frame.locator('.news-comment-text script').count() == 0
            # Repeated submissions with the same key create only one comment.
            assert first.request.post(url, form=submitted).status == 200
            assert fixture('counts', news_id, usernames[0])['comments'] == 1
            frame.locator('#news-comment-message').fill('Too soon')
            frame.get_by_role('button', name='Publicar comentário', exact=True).click()
            expect(frame.locator('.news-error-message')).to_contain_text('15 segundos')
            fixture('age', news_id, usernames[0])
            frame.locator('#news-comment-message').fill('Delete own comment')
            frame.get_by_role('button', name='Publicar comentário', exact=True).click()
            own = frame.locator('.news-comment').filter(has_text='Delete own comment')
            expect(own).to_be_visible()
            page.once('dialog', lambda dialog: dialog.accept())
            own.get_by_role('button', name='Excluir', exact=True).click()
            expect(frame.locator('.news-comment')).to_have_count(1)
            frame.locator('.news-comment-edit summary').click()
            frame.locator('.news-comment-edit textarea').fill('Edited comment with heart ❤')
            frame.get_by_role('button', name='Salvar alterações', exact=True).click()
            expect(frame.locator('.news-comment-text')).to_have_text('Edited comment with heart ❤')
            second, other_page = login(browser, usernames[1], password)
            other = load(other_page, news_id)
            other.locator('.news-comments-toggle').click()
            expect(other.locator('.news-comment-text')).to_have_count(1)
            assert other.get_by_role('button', name='Excluir', exact=True).count() == 0
            assert other.get_by_role('button', name='Aprovar', exact=True).count() == 0
            token = other.locator('input[name="form_token"]').first.input_value()
            creation = other.locator('input[name="creation_time"]').first.input_value()
            comment_id = int(other.locator('.news-comment').first.get_attribute('id').split('-')[-1])
            time.sleep(1.1)  # Respect phpBB's creation-second CSRF check for direct HTTP probes.
            for action in ('delete', 'edit', 'approve', 'hide'):
                response = second.request.post(url, form={'action': action, 'comment_id': str(comment_id), 'message': 'Unauthorized', 'form_token': token, 'creation_time': creation})
                assert response.status == 403, (action, response.status)
            new_context, new_page = login(browser, usernames[2], password)
            new = load(new_page, news_id)
            post(new, 'Publicar comentário', 'New account pending moderation')
            expect(new.locator('.news-comment-moderation').first).to_contain_text('Aguardando moderação')
            other_page.reload()
            other = other_page.frame_locator('[data-news-frame]')
            other.locator('.news-comments-toggle').click()
            expect(other.locator('.news-comment-text')).to_have_count(1)
            # Native local owner session; credentials and production are never touched.
            owner_context = browser.new_context(locale='pt-BR')
            owner_page = owner_context.new_page()
            load(owner_page, news_id)
            cookies = owner_context.cookies(BASE)
            sid_cookie = next(c for c in cookies if c['name'].endswith('_sid'))
            owner_sid = sid_cookie['value']
            owner = fixture('owner_session', news_id, usernames[0], sid=owner_sid)
            user_cookie = next(c for c in cookies if c['name'].endswith('_u'))
            user_cookie['value'] = str(owner['owner_id'])
            owner_context.add_cookies([user_cookie])
            owner_frame = load(owner_page, news_id)
            owner_frame.locator('.news-comments-toggle').click()
            expect(owner_frame.locator('.news-pending-count')).to_contain_text('1')
            pending = owner_frame.locator('.news-comment').filter(has_text='New account pending moderation')
            pending.get_by_role('button', name='Aprovar', exact=True).click()
            expect(owner_frame.locator('.news-comment-moderation')).to_have_count(0)
            pending = owner_frame.locator('.news-comment').filter(has_text='New account pending moderation')
            pending.get_by_role('button', name='Ocultar', exact=True).click()
            expect(owner_frame.locator('.news-comment-moderation')).to_contain_text('Ocultado')
            fixture('seed', news_id, usernames[0])
            # All supported themes, both languages and both viewport classes.
            for theme, authenticated in product(['standard', 'modern', 'simple', 'dark', 'oled'], [False, True]):
                for lang in ['pt-br', 'en-us']:
                    for width in [390, 1440]:
                        context = browser.new_context(locale='pt-BR' if lang == 'pt-br' else 'en-US', viewport={'width': width, 'height': 1000}, storage_state=first.storage_state() if authenticated else None)
                        context.add_init_script(f"localStorage.setItem('dnd_theme_v2', {json.dumps(theme)});localStorage.setItem('dnd_privacy_notice_v1','1');")
                        visual = context.new_page()
                        social = load(visual, news_id, lang)
                        follow = visual.locator('.news-follow')
                        follow.locator('summary').click()
                        advertised = visual.locator('link[type="application/rss+xml"]').get_attribute('href')
                        expect(follow.locator('[data-news-feed-url]')).to_have_value(advertised)
                        assert advertised.endswith(('/pt-br' if lang == 'pt-br' else '') + '/feed/')
                        # Clipboard success and denied/unavailable fallback both remain usable.
                        visual.evaluate("window.__copiedFeed = ''; Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText:async value=>{window.__copiedFeed=value;}}})")
                        follow.locator('[data-copy-feed]').click()
                        expect(follow.locator('[role="status"]')).to_have_text('Link do feed copiado.' if lang == 'pt-br' else 'Feed link copied.')
                        assert visual.evaluate('window.__copiedFeed') == follow.locator('input').input_value()
                        visual.evaluate("Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText:async ()=>{throw new Error('denied');}}})")
                        follow.locator('[data-copy-feed]').click()
                        expect(follow.locator('[role="status"]')).to_have_text('Selecione e copie o endereço acima.' if lang == 'pt-br' else 'Select and copy the address above.')
                        panel = follow.locator('.news-follow-panel').bounding_box()
                        assert panel['x'] >= 0 and panel['x'] + panel['width'] <= width
                        feed_link = follow.get_by_role('link', name='Atom', exact=True).get_attribute('href')
                        atom = context.request.get(BASE + feed_link)
                        assert atom.status == 200 and 'application/atom+xml' in atom.headers['content-type']
                        visual.locator('.news-section-heading').screenshot(path=str(OUTPUT / f'feed-{theme}-{lang}-{width}-{authenticated}.png'), style='.site-header { visibility: hidden !important; }')
                        follow.locator('summary').click()
                        social.locator('.news-comments-toggle').click()
                        social.locator('.news-reaction-picker summary').click()
                        expect(social.locator('.news-reaction-choice')).to_have_count(7)
                        if authenticated:
                            expect(social.locator('.news-comment-compose')).to_be_visible()
                            expect(social.locator('.news-reaction-options button')).to_have_count(7)
                        expect(social.locator('.news-comment')).to_have_count(10)
                        assert not visual.evaluate('document.documentElement.scrollWidth>innerWidth+1')
                        assert not social.locator('body').evaluate('x=>x.scrollWidth>x.clientWidth+1')
                        expect(social.locator('html')).to_have_attribute('data-theme', theme)
                        expect(visual.locator('.news-thumbnail img')).to_be_visible()
                        role = 'member' if authenticated else 'guest'
                        visual.locator('.news-card').screenshot(path=str(OUTPUT / f'news-{theme}-{lang}-{width}-{role}.png'), style='.site-header { visibility: hidden !important; }')
                        with visual.expect_response(lambda response: '/app.php/news/' in response.url and response.request.method == 'GET') as next_page:
                            social.get_by_role('link', name='Comentários anteriores' if lang == 'pt-br' else 'Older comments').click()
                        assert next_page.value.status == 200, next_page.value.status
                        expect(social.locator('.news-comment')).to_have_count(3)
                        results.append({'theme':theme, 'language':lang, 'width':width, 'signed_in':authenticated, 'passed':True})
                        context.close()
            browser.close()
        (OUTPUT / 'browser-matrix.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        print('Reactions, drafts, errors, XSS, CSRF, authorization, moderation, pagination and 40 theme/language/viewport/account scenarios passed.')
    finally:
        if created:
            fixture('clear', news_id, created[0])
        if owner_sid:
            fixture('delete_session', news_id, created[0], sid=owner_sid)
        for username in created:
            run(['docker','exec','-e','DND_FORUM_LAB=1','-u','www-data',CONTAINER,'php','/tmp/dndtools-smoke-user.php','delete',username])


if __name__ == '__main__':
    main()
