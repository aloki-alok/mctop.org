import json
from urllib.parse import urlsplit

from shell import OUT, ROOT, esc

KNOWN = json.loads((ROOT / 'data/servers/known.json').read_text())
FILES = {host: logo['file'] for host, logo in json.loads((ROOT / 'data/logos.json').read_text()).items()}
NAMES = {row['key']: row['name'] for row in KNOWN if 'key' in row}
SIGN_IN = [row for row in KNOWN if row.get('sign_in')]


def logo(url, size=28):
    file = FILES.get(urlsplit(url).hostname or '')
    if not file:
        return ''
    return f'<img class="logo" src="/logos/{esc(file)}" alt="" width="{size}" height="{size}" loading="lazy" decoding="async">'


def write_logo_map():
    dest = OUT / 'assets/logo-files.js'
    text = f'export const FILES = {json.dumps(FILES, indent=2, sort_keys=True)};\n'
    dest.write_text(text)
    return dest, len(text)
