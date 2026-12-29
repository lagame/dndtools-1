"""Read-only HTTP verification of original-art bytes and visible provenance."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html import unescape
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from PIL import Image


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        value = dict(attrs).get('src', '')
        if tag == 'img' and 'item_original/' in value:
            self.sources.append(value)


def read(url, referer=None):
    headers = {'User-Agent': 'Mozilla/5.0 dndtools-original-art-verification'}
    if referer:
        headers['Referer'] = referer
    with urlopen(Request(url, headers=headers), timeout=40) as response:
        return response.read()


def check(entry, page_url):
    result = {'id': entry['item_id'], 'url': page_url, 'status': 'passed'}
    try:
        page = read(page_url).decode('utf-8')
        parser = Images()
        parser.feed(page)
        assert len(parser.sources) == 1, 'Expected one original illustration'
        visible = unescape(page)
        assert entry['source_book'] in visible and entry['source_credit'] in visible, 'Missing source or credit'
        data = read(urljoin(page_url, parser.sources[0]), referer=page_url)
        sha = hashlib.sha256(data).hexdigest()
        assert sha == entry['sha256'], 'Public image differs from the reviewed crop'
        with Image.open(BytesIO(data)) as image:
            image.load()
            result.update(width=image.width, height=image.height)
        result.update(image_url=urljoin(page_url, parser.sources[0]), sha256=sha)
    except Exception as error:
        result.update(status='failed', error=str(error))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('identities', type=Path, help='Array of item_id/url pairs')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base', default='https://dndtools.quest')
    args = parser.parse_args()
    entries = json.loads(args.manifest.read_text(encoding='utf-8'))['entries']
    paths = {row['item_id']: row['url'] for row in json.loads(args.identities.read_text(encoding='utf-8'))}
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(lambda e: check(e, args.base.rstrip('/') + paths[e['item_id']]), entries))
    report = dict(count=len(rows), failed=sum(row['status'] != 'passed' for row in rows), results=rows)
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
    print(json.dumps(dict(count=report['count'], failed=report['failed'])))
    raise SystemExit(bool(report['failed']))


if __name__ == '__main__':
    main()
