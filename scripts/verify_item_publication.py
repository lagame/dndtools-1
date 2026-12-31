"""Compare complete public item rules, structure and links with a rendered snapshot."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

BLOCKS = {'p', 'table', 'tr', 'th', 'td', 'ul', 'ol', 'li'}


def text_key(value):
    # Keep minus/dash distinctions: a displayed em dash must not pass as minus.
    value = unicodedata.normalize('NFKC', value)
    value = value.translate(str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"', '\u00ad': ''}))
    return ' '.join(value.split())


def link_key(value):
    parsed = urlsplit(value)
    if parsed.netloc and parsed.netloc != 'dndtools.quest':
        return value
    path = '/' + parsed.path.lstrip('/')
    path = re.sub(r'^/pt-br/', '/', path)
    return path + ('?' + parsed.query if parsed.query else '') + ('#' + parsed.fragment if parsed.fragment else '')


class Content(HTMLParser):
    def __init__(self, rules_only=False):
        super().__init__(convert_charrefs=True)
        self.rules_only = rules_only
        self.depth = 0
        self.found = not rules_only
        self.words, self.links = [], []
        self.blocks = Counter()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'div':
            if self.depth:
                self.depth += 1
            elif 'item-rules' in attrs.get('class', '').split():
                self.depth, self.found = 1, True
        if self.rules_only and not self.depth:
            return
        if tag in BLOCKS or tag in {'br', 'div', 'h1', 'h2', 'h3'}:
            self.words.append(' ')
        if tag in BLOCKS:
            self.blocks[tag] += 1
        if tag == 'a':
            self.links.append(link_key(attrs.get('href', '')))

    def handle_endtag(self, tag):
        if (not self.rules_only or self.depth) and tag in BLOCKS | {'div', 'h1', 'h2', 'h3'}:
            self.words.append(' ')
        if tag == 'div' and self.depth:
            self.depth -= 1

    def handle_data(self, value):
        if not self.rules_only or self.depth:
            self.words.append(value)

    @property
    def text(self):
        return text_key(''.join(self.words))


def parse(value, rules_only=False):
    parsed = Content(rules_only)
    parsed.feed(value)
    return parsed


def compare(page, expected):
    actual, wanted, whole = parse(page, True), parse(expected['description_html']), parse(page)
    failures = []
    if not actual.found or actual.text != wanted.text:
        failures.append('full_description')
    if actual.blocks != wanted.blocks:
        failures.append('structure')
    if Counter(actual.links) != Counter(wanted.links):
        failures.append('links')
    if text_key(expected['name']) not in whole.text:
        failures.append('name')
    if expected.get('source_page'):
        header = re.search(r'<p\b[^>]*class="item-source"[^>]*>(.*?)</p>', page, re.S)
        source_text = parse(header.group(1)).text if header else ''
        if not re.search(r'\bp\.\s*' + str(expected['source_page']) + r'\b', source_text):
            failures.append('source_page')
    for key, value in expected.get('text_fields', {}).items():
        if value and text_key(value) not in whole.text:
            failures.append('field:' + key)
    if expected.get('statistics_html'):
        match = re.search(r'<dl\b[^>]*class="item-statistics"[^>]*>(.*?)</dl>', page, re.S)
        actual_statistics = parse(match.group(1) if match else '')
        wanted_statistics = parse(expected['statistics_html'])
        if not match or actual_statistics.text != wanted_statistics.text:
            failures.append('statistics')
        if Counter(actual_statistics.links) != Counter(wanted_statistics.links):
            failures.append('statistics_links')
    if expected.get('prerequisites_html'):
        requirements = parse(expected['prerequisites_html'])
        if requirements.text not in whole.text:
            failures.append('structured_prerequisites')
        if Counter(requirements.links) - Counter(whole.links):
            failures.append('prerequisite_links')
    for note in expected.get('notes', []):
        for key, value in note.items():
            if value and text_key(value) not in whole.text:
                failures.append('note:' + key)
    if re.search(r'(?<![\w/])[—–]\d+\s+(?:penalty|competence penalty|de penalidade|tamanho|size)', actual.text):
        failures.append('legacy_negative_penalty')
    if re.search(r'":/?(?:items|spells|feats|classes|races|skills)/', actual.text):
        failures.append('exposed_textile_link')
    return failures


def check(row, locale, base):
    url = base.rstrip('/') + ('/pt-br' if locale == 'pt-br' else '') + row['url']
    try:
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0 dndtools-publication-verification'}), timeout=30) as response:
            page = response.read().decode('utf-8')
        return {'id': row['id'], 'locale': locale, 'url': url,
                'failures': compare(page, row['locales'][locale])}
    except Exception as exc:
        return {'id': row['id'], 'locale': locale, 'url': url, 'failures': [str(exc)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base', default='https://dndtools.quest')
    args = parser.parse_args()
    rows = json.loads(args.snapshot.read_text(encoding='utf-8'))['items']
    jobs = [(row, locale) for row in rows for locale in row['locales']]
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(lambda job: check(*job, args.base), jobs))
    report = {'pages': len(results), 'failed': sum(bool(r['failures']) for r in results), 'results': results}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('pages', 'failed')}))
    raise SystemExit(bool(report['failed']))


if __name__ == '__main__':
    main()
