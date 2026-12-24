import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'builder'))

import board
import brands
import docs
import lintboard
import pages
import parts
import registry
import score
import server_pages
import shell

HERE = pathlib.Path(__file__).resolve().parent / 'builder'
SITE = shell.SITE
PERSON = 'https://alokranjan.me/#person'
APP = f'{SITE}/#app'
LICENSE = f'{shell.REPO}/blob/main/LICENSE'

FAQ = [
    (
        'What is mctop?',
        'A free, open source tool that shows why AI agents skip or misuse the tools on an MCP server, and how to fix each one.',
    ),
    (
        'Do I need an API key?',
        'Not for lint, clients, or test. eval and fix need a model key: OPENAI_API_KEY and OPENAI_BASE_URL for OpenAI-compatible APIs, or ANTHROPIC_API_KEY for Anthropic.',
    ),
    (
        'Which models can it test with?',
        'Any model behind an OpenAI-compatible API, including OpenRouter, Ollama and llama.cpp, plus Anthropic models. Pass --model more than once to compare them side by side.',
    ),
    (
        'Does mctop fix change my server?',
        "No. It saves a patch file. You apply it to your server's code.",
    ),
    (
        'Where does it run?',
        'macOS and Linux, on Intel and ARM. Install it with the curl script, Homebrew, or go install. Windows builds are on the releases page.',
    ),
    (
        'What can it not do yet?',
        'fix refuses tasks that use expect.check. Most clients publish no limits, so clients reports unknown for them, and unknown is never a pass.',
    ),
    ('Is it free?', 'Yes. MIT license.'),
]


def node_site():
    return [
        {
            '@type': 'WebSite',
            '@id': f'{SITE}/#website',
            'url': f'{SITE}/',
            'name': 'mctop',
            'publisher': {'@id': PERSON},
        },
        {
            '@type': 'Person',
            '@id': PERSON,
            'name': 'Alok Ranjan',
            'url': 'https://alokranjan.me/',
            'sameAs': [
                'https://github.com/aloki-alok',
                'https://x.com/aloki_alok',
                'https://linkedin.com/in/ryulore',
            ],
        },
    ]


def crumbs(path, name):
    return {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'mctop', 'item': f'{SITE}/'},
            {'@type': 'ListItem', 'position': 2, 'name': name, 'item': f'{SITE}{path}'},
        ],
    }


def ld(nodes):
    data = json.dumps(
        {'@context': 'https://schema.org', '@graph': node_site() + nodes},
        separators=(',', ':'),
    ).replace('</', '<\\/')
    return f'\n<script type="application/ld+json">{data}</script>'


def home_nodes():
    tag, _ = shell.latest_release()
    return [
        {
            '@type': 'SoftwareApplication',
            '@id': APP,
            'name': 'mctop',
            'url': f'{SITE}/',
            'applicationCategory': 'DeveloperApplication',
            'operatingSystem': 'macOS, Linux, Windows',
            'softwareVersion': tag.removeprefix('v'),
            'description': 'mctop shows why AI agents skip or misuse the tools on an MCP server, and how to fix each one.',
            'downloadUrl': f'{SITE}/install',
            'license': LICENSE,
            'isAccessibleForFree': True,
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
            'author': {'@id': PERSON},
            'sameAs': [shell.REPO],
        },
        {
            '@type': 'SoftwareSourceCode',
            '@id': f'{SITE}/#source',
            'name': 'mctop',
            'codeRepository': shell.REPO,
            'programmingLanguage': 'Go',
            'license': LICENSE,
            'author': {'@id': PERSON},
            'targetProduct': {'@id': APP},
        },
        {
            '@type': 'FAQPage',
            '@id': f'{SITE}/#faq',
            'mainEntity': [
                {
                    '@type': 'Question',
                    'name': q,
                    'acceptedAnswer': {'@type': 'Answer', 'text': a},
                }
                for q, a in FAQ
            ],
        },
    ]


def docs_nodes():
    return [
        {
            '@type': 'TechArticle',
            '@id': f'{SITE}/docs/#article',
            'headline': 'Every mctop command, with real output',
            'url': f'{SITE}/docs/',
            'about': {
                '@type': 'SoftwareApplication',
                'name': 'mctop',
                'url': f'{SITE}/',
                'applicationCategory': 'DeveloperApplication',
                'operatingSystem': 'macOS, Linux, Windows',
            },
            'author': {'@id': PERSON},
            'publisher': {'@id': PERSON},
            'isPartOf': {'@id': f'{SITE}/#website'},
            'proficiencyLevel': 'Beginner',
        },
        crumbs('/docs/', 'Docs'),
    ]


def trail(page):
    return {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'mctop', 'item': f'{SITE}/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Leaderboard', 'item': f'{SITE}/leaderboard/'},
            {'@type': 'ListItem', 'position': 3, 'name': page.name, 'item': f'{SITE}{page.path}'},
        ],
    }


def board_nodes():
    return [lintboard.dataset_jsonld(), crumbs('/leaderboard/', 'Leaderboard')]


def faq_html():
    return '\n'.join(
        f'      <details class="qa"><summary>{shell.esc(q)}</summary><p>{shell.esc(a)}</p></details>'
        for q, a in FAQ
    )


def home():
    tabs, panels = parts.demo()
    seen_tabs, seen_panels = parts.seen()
    main = (
        (HERE / 'home.html')
        .read_text()
        .replace('%CARDS%', parts.cards())
        .replace('%SAMPLE_LOGO%', brands.logo('https://mcp.svelte.dev/mcp', 48))
        .replace('%SAMPLE%', f'{parts.sample_score()} out of 100')
        .replace('%DOCK%', parts.dock())
        .replace('%WHY%', parts.why())
        .replace('%DEMO_TABS%', tabs)
        .replace('%DEMO_PANELS%', panels)
        .replace('%SEEN_TABS%', seen_tabs)
        .replace('%SEEN_PANELS%', seen_panels)
        .replace('%PROOF%', parts.findings_board())
        .replace('%JOBS%', parts.jobs())
        .replace('%COMPARE%', parts.compare())
        .replace('%MCP%', parts.mcp())
        .replace('%BOARD_DATE%', board.ran_on())
        .replace('%HEAT%', board.home_heat())
        .replace('%FAQ%', faq_html())
        + '\n'
        + shell.close('Install mctop.')
    )
    return shell.write(
        '/',
        'mctop: lint, test, and eval MCP servers',
        'See why AI agents skip or misuse the tools on your MCP server, and how to fix each one. '
        'Free and open source. The first check needs no API key.',
        main,
        css=['home.css'],
        js=['home.js', 'explore.js'],
        og_title='mctop: lint, test, and eval MCP servers',
        og_desc='See why AI agents skip or misuse your tools, and how to fix each one. No API key to start.',
        extra=ld(home_nodes()),
    )


def write_text(name, text):
    dest = shell.OUT / name
    dest.write_text(text)
    return dest, len(text)


def llms():
    return f"""# mctop

> mctop is a free, open source tool that shows why AI agents skip or misuse the tools on an MCP server, and how to fix each one. It lints the tools with no API key, checks which MCP clients will cut them short, runs real models against them, rewrites the tool descriptions they trip on, and tests the server in CI.

## Docs

- [Docs]({SITE}/docs/): every command with real output: install, lint, clients, eval, fix, test, explore, call and mcp.
- [README]({shell.REPO}#readme): the full reference.
- [Changelog]({shell.CHANGELOG})

## Data

- [Leaderboard]({SITE}/leaderboard/): agent pass rates on the GitHub, DeepWiki and Microsoft Learn MCP servers, and lint scores for {len(lintboard.NAMES)} public MCP servers.
- [Lint scores as JSON]({SITE}{lintboard.JSON_PATH}): every finding for the {len(lintboard.NAMES)} well-known servers.
- [Every server as JSON]({SITE}{registry.PATH}): name, address, score and tool count for {len(registry.SCAN['servers']):,} public servers. {registry.SCAN['scored']:,} have a score. A null score means the server needs a sign-in.
- Pages for well-known servers: {', '.join(f'[{page.name}]({SITE}{page.path})' for page in server_pages.PAGES)}.
- Live README badge: `{SITE}/badge.svg?url=<server address, URL-encoded>`.
- [Score any server]({SITE}/score/): open `{SITE}/score/?url=<server address>` in a browser.

## Install

- `curl -fsSL https://mctop.org/install | sh`
- `brew install aloki-alok/tap/mctop`
- `go install github.com/aloki-alok/mctop@latest`
"""


def sitemap():
    urls = ''.join(f'<url><loc>{SITE}{p}</loc></url>' for p in PAGES)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'
    )


def redirects():
    lines = []
    for old, new in shell.REDIRECTS:
        lines += [f'{form} {new} 301' for form in dict.fromkeys([old, old.rstrip('/')])]
    return '\n'.join(lines) + '\n'


CSP = (
    "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' https://static.cloudflareinsights.com; style-src 'self'; img-src 'self' data: https:; "
    "font-src 'self'; connect-src 'self' https:; base-uri 'none'; object-src 'none'; "
    "frame-ancestors 'none'; form-action 'self'; upgrade-insecure-requests"
)

HEADERS = f"""/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Permissions-Policy: geolocation=(), microphone=(), camera=()
  Strict-Transport-Security: max-age=31536000; includeSubDomains
  Content-Security-Policy: {CSP}

/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/img/*
  Cache-Control: public, max-age=604800

/brand/*
  Cache-Control: public, max-age=604800

/assets/*
  Cache-Control: no-cache

/install
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=300

/llms.txt
  Content-Type: text/plain; charset=utf-8
"""

PAGES = ['/', '/score/', '/docs/', '/leaderboard/', *(page.path for page in server_pages.PAGES)]
CLOSE = shell.close('Try it on your own server.')

built = [
    home(),
    shell.write(
        '/docs/',
        'mctop docs: lint, eval, fix and test MCP servers',
        'Every mctop command with real output: lint an MCP server, check client limits, '
        'measure agent pass rates, fix tool descriptions and test in CI.',
        docs.docs(''),
        css=['docs.css'],
        js=['explore.js', 'toc.js'],
        og_image='og-docs',
        extra=ld(docs_nodes()),
    ),
    shell.write(
        '/leaderboard/',
        'MCP server leaderboard: lint scores and agent pass rates',
        f'Lint scores, token cost and client limits for {len(lintboard.NAMES)} public MCP servers, '
        'plus how often AI agents finish real tasks on GitHub, DeepWiki and Microsoft Learn.',
        board.page(CLOSE),
        css=['docs.css'],
        js=['leaderboard.js'],
        og_image='og-leaderboard',
        extra=ld(board_nodes()),
    ),
    shell.write(
        '/score/',
        'Score your MCP server for AI agents - mctop',
        'Paste an MCP server address. See its score, what confuses AI agents, and the fix for each one. Free, no account.',
        score.page(),
        css=['docs.css', 'score.css'],
        js=['score.js'],
    ),
    shell.write(
        '/score/signed-in/',
        'Signed in - mctop',
        'Go back to the mctop tab to see the score.',
        score.signed_in(),
        css=['docs.css', 'score.css'],
        js=['signed-in.js'],
    ),
    shell.write(
        '/404.html',
        'Page not found - mctop',
        'The page you are looking for does not exist.',
        pages.not_found(),
        css=['docs.css'],
    ),
    *(
        shell.write(
            page.path,
            page.title,
            page.description,
            page.main(CLOSE),
            css=['docs.css', 'server.css'],
            og_image='og-leaderboard',
            extra=ld([trail(page)]),
        )
        for page in server_pages.PAGES
    ),
    *registry.write_shards(server_pages.SCORES),
    brands.write_logo_map(),
    registry.write(),
    write_text(lintboard.JSON_PATH.lstrip('/'), lintboard.json_export()),
    write_text('llms.txt', llms()),
    write_text(
        'robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n'
    ),
    write_text('sitemap.xml', sitemap()),
    write_text('_redirects', redirects()),
    write_text('_headers', HEADERS),
]
for dest, size in built:
    print('ok', dest.relative_to(shell.ROOT), size)
