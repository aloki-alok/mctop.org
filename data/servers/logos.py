import concurrent.futures
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / 'public/logos'
REGISTRY = 'https://registry.modelcontextprotocol.io/v0/servers'
GITHUB = 'https://github.com/'
BROWSER = 'Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/131 Safari/537.36'
HELLO = {
    'jsonrpc': '2.0',
    'id': 1,
    'method': 'initialize',
    'params': {'protocolVersion': '2025-11-25', 'capabilities': {}, 'clientInfo': {'name': 'mctop', 'version': '0'}},
}
FAILED = (OSError, ValueError, KeyError, urllib.error.URLError)


def fetch(url, data=None, headers=None):
    request = urllib.request.Request(url, data=data, headers={'user-agent': BROWSER, **(headers or {})})
    return urllib.request.urlopen(request, timeout=12)


def server_info(url):
    headers = {'content-type': 'application/json', 'accept': 'application/json, text/event-stream'}
    with fetch(url, json.dumps(HELLO).encode(), headers) as reply:
        for raw in reply:
            line = raw.decode('utf8', 'ignore').strip().removeprefix('data:').strip()
            if 'serverInfo' in line:
                return json.loads(line)['result']['serverInfo']
    return {}


def registry_entry(name):
    query = urllib.parse.urlencode({'version': 'latest', 'search': name})
    with fetch(f'{REGISTRY}?{query}') as reply:
        for row in json.load(reply)['servers']:
            if row['server']['name'] == name:
                return row['server']
    return {}


def attempt(call, *args):
    try:
        return call(*args)
    except FAILED:
        return {}


def by_size(icon):
    size = re.match(r'\d+', ''.join(icon.get('sizes') or ['0']))
    return '.svg' in icon['src'], int(size[0]) if size else 0


def listed(entry):
    icons = [icon for icon in entry.get('icons') or [] if icon.get('src', '').startswith('https://')]
    return [icon['src'] for icon in sorted(icons, key=by_size, reverse=True)]


def site_icons(site):
    with fetch(site) as reply:
        base, text = reply.geturl(), reply.read(3_000_000).decode('utf8', 'ignore')
    if base.startswith(GITHUB):
        return [f'{GITHUB}{base.split("/")[3]}.png?size=96']
    found = []
    for tag in re.findall(r'<link\b[^>]*>', text):
        rel = re.search(r'rel=["\']?([^"\'>]+)', tag)
        href = re.search(r'href=["\']?([^"\'\s>]+)', tag)
        size = re.search(r'sizes=["\']?(\d+)', tag)
        if rel and href and 'icon' in rel[1] and 'mask' not in rel[1]:
            rank = int(size[1]) if size else 180 if 'apple' in rel[1] else 16
            found.append((rank + 1000 * ('.svg' in href[1]), urllib.parse.urljoin(base, href[1].replace('&amp;', '&'))))
    return [src for _, src in sorted(found, reverse=True)] + [urllib.parse.urljoin(base, '/apple-touch-icon.png'), urllib.parse.urljoin(base, '/favicon.ico')]


def sites(url, entry):
    labels = urllib.parse.urlsplit(url).hostname.split('.')
    hosts = ['.'.join(labels[i:]) for i in range(len(labels) - 1) if labels[i] not in ('mcp', 'api')]
    website = entry.get('websiteUrl') or ''
    named = website.startswith('https://') and not website.startswith(GITHUB)
    return ([website] if named else []) + [f'https://{host}/' for host in hosts]


def is_picture(data):
    return data.startswith((b'\x89PNG', b'\xff\xd8\xff', b'\x00\x00\x01\x00', b'GIF8')) or data[8:12] == b'WEBP' or b'<svg' in data[:3000]


def draw(src, dest):
    if not src.startswith('https://'):
        return False
    with fetch(src) as reply:
        data = reply.read(3_000_000)
    if not is_picture(data):
        return False
    with tempfile.TemporaryDirectory() as tmp:
        raw, flat = pathlib.Path(tmp) / 'raw', pathlib.Path(tmp) / 'flat.png'
        if b'<svg' in data[:3000]:
            raw.write_bytes(re.sub(rb'@media \(prefers-color-scheme: ?dark\) ?\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}', b'', data))
            made = subprocess.run(['rsvg-convert', '-w', '96', '-h', '96', '-a', raw, '-o', flat], capture_output=True, timeout=20)
        else:
            raw.write_bytes(data)
            pages = subprocess.run(['magick', 'identify', '-format', '%w %p\n', raw], capture_output=True, text=True, timeout=20)
            sizes = [tuple(map(int, line.split())) for line in pages.stdout.splitlines()]
            if not sizes or (max(sizes)[0] < 32 and 'google.com' not in src):
                return False
            made = subprocess.run(['magick', '-background', 'none', f'{raw}[{max(sizes)[1]}]', '-resize', '96x96', flat], capture_output=True, timeout=20)
        if made.returncode or not flat.exists():
            return False
        subprocess.run(['magick', flat, '-strip', dest], check=True, timeout=20)
    return True


def choices(url, name):
    info = attempt(server_info, url)
    yield from (('server', src) for src in listed(info))
    entry = attempt(registry_entry, name) if name else {}
    yield from (('registry', src) for src in listed(entry))
    for site in sites(url, {**entry, **{k: v for k, v in info.items() if k == 'websiteUrl'}}):
        yield from (('website', src) for src in attempt(site_icons, site) or [urllib.parse.urljoin(site, '/favicon.ico')])
    for page in (entry.get('websiteUrl') or '', (entry.get('repository') or {}).get('url') or ''):
        if page.startswith(GITHUB):
            yield 'repository', f'{GITHUB}{page.split("/")[3]}.png?size=96'
    host = urllib.parse.urlsplit(sites(url, entry)[-1]).hostname
    yield 'favicon service', f'https://www.google.com/s2/favicons?domain={host}&sz=128'


def collect(item):
    url, name = item
    host = urllib.parse.urlsplit(url).hostname
    file = host.replace('.', '-') + '.png'
    for source, src in choices(url, name):
        if attempt(draw, src, OUT / file):
            return host, {'file': file, 'source': source, 'from': src}
    return host, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    known = json.loads((HERE / 'known.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        found = dict(pool.map(collect, [(row['url'], row.get('registry')) for row in known]))
    for host, logo in found.items():
        print(host, logo['source'] if logo else 'none', file=sys.stderr)
    logos = {host: logo for host, logo in found.items() if logo}
    (ROOT / 'data/logos.json').write_text(json.dumps(logos, indent=1, sort_keys=True) + '\n')


main()
