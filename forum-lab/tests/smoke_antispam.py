"""Local-only registration, forum and news anti-spam browser regression."""
import json
from pathlib import Path
import secrets
import subprocess
import time

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = 'http://127.0.0.1:18766'
FORUM = 'dndtools-forum_lab-1'
OUTPUT = ROOT / '_artefatos-agentes/26-12-13/antispam'


def run(*args, data=None):
    result = subprocess.run(args, input=data, text=True, encoding='utf-8', capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stderr + result.stdout)[-1200:])
    return result.stdout


def answer(page):
    if not page.locator('[name=qa_answer]').is_visible():
        return  # phpBB keeps a successful CAPTCHA answer after another field fails.
    text = page.locator('body').inner_text()
    value = ('dado' if 'palavra do meio' in text else 'espada') if 'Na sequência' in text else ('dice' if 'middle word' in text else 'sword')
    page.locator('[name=qa_answer]').fill(value)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    transport = run('docker', 'exec', '-i', FORUM, 'php', data="<?php define('IN_PHPBB',true);$phpbb_root_path='/var/www/html/';$phpEx='php';require $phpbb_root_path.'common.php';echo json_encode(['host'=>$config['smtp_host'],'production'=>getenv('DND_FORUM_PRODUCTION')]);")
    transport = json.loads(transport)
    if transport['production'] == '1' or transport['host'] not in ('forum_mail', 'mailpit'):
        raise RuntimeError('This test requires the local forum with a mail capture server.')
    name, registration = ['chatqa_' + secrets.token_hex(4) for _ in range(2)]
    password = secrets.token_urlsafe(24)
    key = 'chatqa-antispam-' + secrets.token_hex(8)
    news_id = None
    matrix = []
    for source, target in [('smoke-user.php', '/tmp/dndtools-smoke-user.php'), ('cleanup-discussion.php', '/tmp/dndtools-cleanup-discussion.php')]:
        run('docker', 'cp', str(ROOT / 'forum-lab/tests' / source), FORUM + ':' + target)
    try:
        run('docker', 'exec', '-i', '-e', 'DND_FORUM_LAB=1', '-u', 'www-data', FORUM,
            'php', '/tmp/dndtools-smoke-user.php', 'create', name, data=password)
        source = "import os;os.environ.setdefault('DJANGO_SETTINGS_MODULE','dndproject.settings');import django;django.setup();from dnd.models import NewsEntry;from dnd.news import news_today;print(NewsEntry.objects.create(publication_key=%r,published=news_today(),title='Anti-spam QA',body='Local verification.').pk)" % key
        news_id = int(run('docker', 'exec', '-i', 'dndtools-app-1', 'python', '-', data=source).strip())
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
            for lang in ('pt_br', 'en'):
                context = browser.new_context(viewport={'width': 390, 'height': 844})
                page = context.new_page()
                page.goto(BASE + '/forum/ucp.php?mode=register&lang=' + lang)
                time.sleep(6)
                page.locator('[name=agreed]').click()
                expect(page.locator('#username')).to_be_visible()
                expect(page.locator('[name=qa_answer]')).to_be_visible()
                expect(page.locator('[name=dnd_contact_website]')).to_have_count(1)
                expect(page.locator('[name=dnd_contact_website]')).to_be_hidden()
                for theme in ('standard', 'modern', 'simple', 'dark', 'oled'):
                    page.locator('#theme-select').select_option(theme)
                    for width in (390, 1440):
                        page.set_viewport_size({'width': width, 'height': 1000})
                        expect(page.locator('[name=qa_answer]')).to_be_visible()
                        expect(page.locator('[name=dnd_contact_website]')).to_be_hidden()
                        matrix.append({'surface': 'registration', 'language': lang, 'theme': theme, 'width': width, 'passed': True})
                if lang == 'pt_br':
                    page.locator('#username').fill(registration)
                    page.locator('[name=new_password]').fill(password)
                    page.locator('[name=password_confirm]').fill(password)
                    page.locator('#email').fill(registration + '@gmail.com')
                    answer(page)
                    page.locator('[name=dnd_contact_website]').evaluate("el=>el.value='https://spam.invalid'")
                    time.sleep(6)
                    page.locator('[name=submit]').click()
                    expect(page.locator('body')).to_contain_text('Não foi possível validar o cadastro')
                    expect(page.locator('#username')).to_have_value(registration)
                    page.locator('[name=dnd_contact_website]').evaluate("el=>el.value=''")
                    page.locator('[name=new_password]').fill(password)
                    page.locator('[name=password_confirm]').fill(password)
                    answer(page)
                    time.sleep(6)
                    page.locator('[name=submit]').click()
                    expect(page.locator('body')).to_contain_text('ativação')
                    expect(page.locator('#username')).to_have_count(0)
                context.close()

            context = browser.new_context(viewport={'width': 390, 'height': 844})
            page = context.new_page()
            page.goto(BASE + '/forum/ucp.php?mode=login')
            page.locator('[name=username]').fill(name)
            page.locator('[name=password]').fill(password)
            time.sleep(6)
            page.locator('[name=login]').click()
            expect(page.locator('body')).to_contain_text(name)
            page.goto(BASE + '/forum/posting.php?mode=post&f=4')
            page.locator('[name=subject]').fill('Catalog discussion QA anti-spam')
            links = 'https://one.test https://two.test https://three.test https://four.test'
            page.locator('[name=message]').fill(links)
            time.sleep(6)
            page.locator('[name=post]').click()
            expect(page.locator('body')).to_contain_text('até três links')
            expect(page.locator('[name=message]')).to_have_value(links)
            for theme in ('standard', 'modern', 'simple', 'dark', 'oled'):
                page.locator('#theme-select').select_option(theme)
                for width in (390, 1440):
                    page.set_viewport_size({'width': width, 'height': 1000})
                    expect(page.locator('[name=message]')).to_be_visible()
                    matrix.append({'surface': 'forum_error', 'language': 'pt_br', 'theme': theme, 'width': width, 'passed': True})
            page.locator('[name=message]').fill('Olá, pessoal! Uma apresentação normal sobre minhas aventuras de RPG.')
            time.sleep(6)
            page.locator('[name=post]').click()
            expect(page.locator('body')).to_contain_text('Uma apresentação normal')

            page.goto(BASE + '/forum/app.php/news/' + str(news_id) + '?dnd_lang=pt-br&comments=1')
            expect(page.locator('#news-comment-message')).to_be_visible()
            page.locator('#news-comment-message').fill(links)
            time.sleep(6)
            page.locator('.news-comment-compose button[type=submit]').click()
            expect(page.locator('body')).to_contain_text('até três links')
            expect(page.locator('#news-comment-message')).to_have_value(links)
            for language, label in [('pt-br', 'até três links'), ('en-us', 'up to three links')]:
                if language == 'en-us':
                    page.goto(BASE + '/forum/app.php/news/' + str(news_id) + '?dnd_lang=en-us&comments=1')
                    page.locator('#news-comment-message').fill(links)
                    time.sleep(6)
                    page.locator('.news-comment-compose button[type=submit]').click()
                expect(page.locator('.news-error-message')).to_contain_text(label)
                for theme in ('standard', 'modern', 'simple', 'dark', 'oled'):
                    page.evaluate("theme=>window.postMessage({type:'dnd-news-theme',theme},location.origin)", theme)
                    expect(page.locator('html')).to_have_attribute('data-theme', theme)
                    for width in (390, 1440):
                        page.set_viewport_size({'width': width, 'height': 1000})
                        expect(page.locator('.news-social-error')).to_be_visible()
                        expect(page.locator('#news-comment-message')).to_have_value(links)
                        assert page.locator('body').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
                        matrix.append({'surface': 'news_error', 'language': language, 'theme': theme, 'width': width, 'passed': True})
            page.goto(BASE + '/forum/app.php/news/' + str(news_id) + '?dnd_lang=pt-br&comments=1')
            page.locator('#news-comment-message').fill('Gostei da novidade! Vou acompanhar o catálogo.')
            time.sleep(6)
            page.locator('.news-comment-compose button[type=submit]').click()
            expect(page.locator('.news-comment-text')).to_have_text('Gostei da novidade! Vou acompanhar o catálogo.')
            context.close()
            browser.close()
        (OUTPUT / 'browser-matrix.json').write_text(json.dumps(matrix, indent=2), encoding='utf-8')
        print('50 theme/language/viewport checks; honeypot denial, real registration, forum/news denial and normal posts passed.')
    finally:
        for username in (name, registration):
            run('docker', 'exec', '-e', 'DND_FORUM_LAB=1', '-u', 'www-data', FORUM,
                'php', '/tmp/dndtools-smoke-user.php', 'delete', username)
        if news_id:
            source = "import os;os.environ.setdefault('DJANGO_SETTINGS_MODULE','dndproject.settings');import django;django.setup();from dnd.models import NewsEntry;NewsEntry.objects.filter(publication_key=%r).delete()" % key
            run('docker', 'exec', '-i', 'dndtools-app-1', 'python', '-', data=source)


if __name__ == '__main__':
    main()
