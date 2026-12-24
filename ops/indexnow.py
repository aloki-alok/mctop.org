import json
import re
import sys
import urllib.request
from pathlib import Path

ENDPOINT = 'https://api.indexnow.org/indexnow'
KEY_NAME = re.compile(r'[0-9a-f]{32}')


def payload(public: Path) -> dict[str, object]:
    keys = [f.stem for f in public.glob('*.txt') if KEY_NAME.fullmatch(f.stem)]
    if len(keys) != 1 or (public / f'{keys[0]}.txt').read_text() != keys[0]:
        raise SystemExit('expected one key file that holds its own name')
    pages = re.findall(r'<loc>([^<]+)</loc>', (public / 'sitemap.xml').read_text())
    if not pages:
        raise SystemExit('the sitemap has no pages')
    return {'host': pages[0].split('/')[2], 'key': keys[0], 'urlList': pages}


def main() -> None:
    body = payload(Path('public'))
    request = urllib.request.Request(
        ENDPOINT, json.dumps(body).encode(), {'content-type': 'application/json; charset=utf-8'}
    )
    with urllib.request.urlopen(request, timeout=20) as answer:
        print(f'{answer.status}: told search engines about {len(body["urlList"])} pages')


if __name__ == '__main__':
    sys.exit(main())
