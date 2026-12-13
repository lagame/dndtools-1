"""Read-only HTTPS smoke checks; never bootstrap Django or production SMTP."""

import argparse
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


ORIGIN = 'https://dndtools.quest'


def check_page(path):
    parsed = urlsplit(path)
    if not path.startswith('/') or path.startswith('//') or parsed.scheme or parsed.netloc:
        raise ValueError('Supply a site-relative path beginning with one slash.')
    request = Request(ORIGIN + path, headers={'User-Agent': 'dndtools-public-smoke/1.0'})
    with urlopen(request, timeout=30) as response:
        return response.status, response.read().decode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='+', help='Public page paths, including any query string.')
    args = parser.parse_args()
    for path in args.paths:
        status, _ = check_page(path)
        if status != 200:
            raise SystemExit('Unexpected HTTP status %s for %s' % (status, path))
        print('%s %s' % (status, path))


if __name__ == '__main__':
    main()
