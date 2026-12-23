import datetime
import hashlib
import html
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / 'public'
REPO = 'https://github.com/aloki-alok/mctop'
CHANGELOG = f'{REPO}/blob/main/CHANGELOG.md'
SITE = 'https://mctop.org'
RELEASES = ROOT / 'releases.txt'

WIDTHS = {'riso': 1600, 'night': 1536, 'valley': 1536}
SIZES = '(min-width: 1280px) 1240px, 100vw'
PICTURE = re.compile(r'src="/img/([a-z0-9]+)\.jpg"')


def latest_release():
    if not RELEASES.exists():
        sys.exit(
            'releases.txt is missing. Write it with: gh api repos/aloki-alok/mctop/releases '
            '--jq \'.[0:6][] | "\\(.tag_name)|\\(.published_at[:10])|\\(.name)"\' > releases.txt'
        )
    tag, day = RELEASES.read_text().split('\n')[0].split('|')[:2]
    return tag, datetime.date.fromisoformat(day)


def versioned(path):
    digest = hashlib.sha256((OUT / path.lstrip('/')).read_bytes()).hexdigest()[:8]
    return f'{path}?v={digest}'


def srcset(name):
    return f'/img/{name}-800.jpg 800w, /img/{name}.jpg {WIDTHS.get(name, 1200)}w'


def responsive(doc):
    return PICTURE.sub(
        lambda m: f'src="/img/{m[1]}.jpg" srcset="{srcset(m[1])}" sizes="{SIZES}"', doc
    )


NAV = [('Score', '/score/'), ('Docs', '/docs/'), ('Leaderboard', '/leaderboard/')]

REDIRECTS = [
    ('/explore/', '/docs/#explore'),
    ('/script/', '/docs/#call'),
    ('/test/', '/docs/#test'),
    ('/download/', '/docs/#install'),
    ('/brand/og.png', '/brand/og.jpg'),
]


def icon(path, cls='ico'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{path}</svg>'


GH = icon(
    '<path fill="currentColor" d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.37-3.88-1.37-.53-1.33-1.3-1.69-1.3-1.69-1.04-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.56-.29-5.25-1.28-5.25-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.77 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.7 5.39-5.26 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5Z"/>'
)
COPY = icon(
    '<rect x="8" y="8" width="12" height="12" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M16 8V6.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 6.5 16H8" fill="none" stroke="currentColor" stroke-width="1.8"/>',
    'ico ico-copy',
)
REPLAY = icon(
    '<path d="M4 12a8 8 0 1 0 2.4-5.7M4 4v4.5h4.5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
)

INSTALLS = [
    ('curl', 'curl -fsSL https://mctop.org/install | sh'),
    ('brew', 'brew install aloki-alok/tap/mctop'),
    ('go', 'go install github.com/aloki-alok/mctop@latest'),
]


def esc(s):
    return html.escape(str(s))


def copy_button(cmd, label):
    return (
        f'<button class="inst-copy" type="button" data-copy="{esc(cmd)}" aria-label="{esc(label)}">'
        f'<span class="ps">$</span><code data-inst-code>{esc(cmd)}</code>{COPY}</button>'
    )


def copy_bar(cmd, label):
    return f'<div class="install" data-install><div class="inst-bar">{copy_button(cmd, label)}</div></div>'


def install(hero=False):
    tabs = ''.join(
        f'<button role="tab" type="button" aria-selected="{str(i == 0).lower()}" data-cmd="{esc(c)}">{n}</button>'
        for i, (n, c) in enumerate(INSTALLS)
    )
    tablist = f'<div class="inst-tabs" role="tablist" aria-label="Install with">{tabs}</div>'
    kind = 'install install-hero' if hero else 'install'
    return (
        f'<div class="{kind}" data-install><div class="inst-bar">{tablist}'
        f'{copy_button(INSTALLS[0][1], "Copy the install command")}</div></div>'
    )


def close(title):
    return (
        f'  <section class="close" id="install" aria-labelledby="close-title">\n'
        f'    <div class="close-in">\n'
        f'      <h2 id="close-title">{title}</h2>\n'
        f'      {install()}\n'
        f'    </div>\n'
        f'  </section>'
    )


def nav(current):
    items = ''.join(
        f'<li><a href="{p}"{" aria-current=page" if p == current else ""}>{label}</a></li>'
        for label, p in NAV
    )
    items += f'<li><a href="{REPO}">GitHub</a></li>'
    return (
        '<div class="spine" aria-hidden="true"><span>why agents skip your tools</span></div>\n'
        '<header class="nav" id="top">\n'
        '  <div class="nav-in">\n'
        '    <a class="brand" href="/" aria-label="mctop home">mctop</a>\n'
        f'    <nav aria-label="Main"><ul class="links">{items}</ul></nav>\n'
        '  </div>\n'
        '</header>'
    )


def foot_group(title, links):
    items = ''.join(
        f'<li><a href="{url}"{f' rel="{rel}"' if rel else ""}>{label}</a></li>' for label, url, rel in links
    )
    return f'<nav aria-label="{title}"><p class="f-h">{title}</p><ul>{items}</ul></nav>'


def foot():
    tag, day = latest_release()
    product = [(label, url, '') for label, url in NAV] + [
        ('Install', '/docs/#install', ''),
        ('Changelog', CHANGELOG, ''),
    ]
    project = [
        ('GitHub', REPO, ''),
        ('Contribute', f'{REPO}/blob/main/CONTRIBUTING.md', ''),
        ('Discussions', f'{REPO}/discussions', ''),
        ('Issues', f'{REPO}/issues', ''),
        ('Security', f'{REPO}/blob/main/SECURITY.md', ''),
    ]
    author = [
        ('Alok Ranjan', 'https://alokranjan.me/', 'me author'),
        ('X', 'https://x.com/aloki_alok', 'me'),
        ('GitHub', 'https://github.com/aloki-alok', 'me'),
        ('LinkedIn', 'https://linkedin.com/in/ryulore', 'me'),
    ]
    return f"""<footer class="foot">
  <div class="foot-in">
    <p class="foot-line">Find out why agents skip your tools. Then fix it.</p>
    {foot_group('Product', product)}
    {foot_group('Project', project)}
    {foot_group('Made by', author)}
  </div>
  <p class="foot-end"><a href="{REPO}/releases/tag/{tag}">{tag}, {day.day} {day:%b %Y}</a><a href="{REPO}/blob/main/LICENSE">MIT license</a></p>
  <p class="foot-word" aria-hidden="true" data-foot-word>mctop</p>
</footer>
<p class="sr-only" aria-live="polite" data-status></p>"""


def image_preload(src):
    if not src:
        return ''
    sizes = srcset(pathlib.Path(src).stem)
    return f'\n<link rel="preload" as="image" href="{src}" imagesrcset="{sizes}" imagesizes="{SIZES}" fetchpriority="high">'


UNLISTED = ('/404.html', '/score/signed-in/')


def page_script(js):
    name = '-'.join(j.removesuffix('.js') for j in js) or 'plain'
    dest = OUT / 'assets/pages' / f'{name}.js'
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(''.join(f'import "../{j}";\n' for j in ['page.js', *js, 'foot.js']))
    return f'/assets/pages/{name}.js'


def head(
    title,
    desc,
    canonical,
    css,
    js,
    preload_img,
    og_title=None,
    og_desc=None,
    og_image='og',
    extra='',
):
    links = '\n'.join(
        f'<link rel="stylesheet" href="{versioned(f'/assets/{c}')}">' for c in ['site.css', *css]
    )
    scripts = f'<script type="module" src="{page_script(js)}"></script>'
    preload = image_preload(preload_img)
    where = (
        '<meta name="robots" content="noindex">'
        if canonical is None
        else f'<link rel="canonical" href="{SITE}{canonical}">\n<meta property="og:url" content="{SITE}{canonical}">'
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{where}
<meta name="theme-color" content="#fbfaf7">
<meta property="og:type" content="website">
<meta property="og:site_name" content="mctop">
<meta property="og:title" content="{esc(og_title or title)}">
<meta property="og:description" content="{esc(og_desc or desc)}">
<meta property="og:image" content="{SITE}{versioned(f'/brand/{og_image}.jpg')}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_title or title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:creator" content="@aloki_alok">
<link rel="icon" href="{versioned('/favicon.ico')}" sizes="32x32">
<link rel="icon" href="{versioned('/brand/icon.svg')}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{versioned('/brand/icon-180.png')}">
<link rel="author" href="https://alokranjan.me/">
<link rel="preload" href="/fonts/HostGrotesk-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/PixelifySans-mctop.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/JetBrainsMono-Regular.woff2" as="font" type="font/woff2" crossorigin>{preload}
{links}
{scripts}{extra}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
"""


def write(path, title, desc, main, css=(), js=(), preload_img=None, **kw):
    doc = (
        head(
            title,
            desc,
            None if path in UNLISTED else path,
            list(css),
            list(js),
            preload_img,
            **kw,
        )
        + '\n'
        + nav(path)
        + f'\n\n<main id="main">\n{main}\n</main>\n\n'
        + foot()
        + '\n</body>\n</html>\n'
    )
    if path == '/':
        doc = doc.replace('<body>', '<body class="home">', 1)
    dest = (
        OUT / '404.html'
        if path == '/404.html'
        else OUT / path.strip('/') / 'index.html'
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    doc = responsive(doc)
    dest.write_text(doc)
    return dest, len(doc)
