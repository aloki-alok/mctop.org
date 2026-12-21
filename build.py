import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / 'builder'))

import board
import docs
import lintboard
import pages
import parts
import shell

HERE = pathlib.Path(__file__).resolve().parent / 'builder'
SITE = shell.SITE
PERSON = 'https://alokranjan.me/#person'
APP = f'{SITE}/#app'
LICENSE = f'{shell.REPO}/blob/main/LICENSE'

FAQ = [
    (
        'What is mctop?',
        'mctop is one free, open source Go binary. It lints an MCP server with no API key, checks clients and sign-in, tests the contract in CI, and evals how often a model picks the right tool.',
    ),
    (
        'Do I need an API key?',
        'Not for lint, clients or test. eval and fix call a model. Point them at OpenAI, OpenRouter, a local model on Ollama or llama.cpp, or anything else with an OpenAI-compatible API, using OPENAI_API_KEY and OPENAI_BASE_URL. Anthropic models use ANTHROPIC_API_KEY.',
    ),
    (
        'Which models can it test with?',
        'Any model behind an OpenAI-compatible API, including OpenRouter, Ollama and llama.cpp, plus Anthropic models. Pass --model more than once to compare them side by side.',
    ),
    (
        'Does mctop fix change my server?',
        "No. fix measures the rewrite against the original and keeps it only when the after range is wholly above the before range. It saves the patch to a file, and you apply it to your server's code.",
    ),
    (
        'Where does it run?',
        'macOS and Linux, on Intel and ARM. Install it with the curl script, Homebrew, or go install. Windows builds are on the releases page.',
    ),
    (
        'What can it not do yet?',
        'fix refuses tasks that use expect.check. Most clients publish no limits, so clients reports unknown for them, and unknown is never a pass.',
    ),
    ('Is it free?', 'Yes. mctop is open source under the MIT license.'),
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
            'description': 'One Go binary that lints, tests, and evals MCP servers. Lint needs no API key.',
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
        .replace('%DOCK%', parts.dock())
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
        + shell.close('Start with lint. It needs no API key.')
    )
    return shell.write(
        '/',
        'mctop: lint, test, and eval MCP servers',
        'One Go binary that lints, tests, and evals any MCP server. Lint needs no API key. '
        'Then check clients, fail CI on drift, and measure how often a model picks the right tool.',
        main,
        css=['home.css'],
        js=['home.js'],
        og_title='mctop: lint, test, and eval MCP servers',
        og_desc='One Go binary. Lint any MCP server with no API key, then test and eval it from your shell.',
        extra=ld(home_nodes()),
    )


def write_text(name, text):
    dest = shell.OUT / name
    dest.write_text(text)
    return dest, len(text)


def llms():
    return f"""# mctop

> mctop is one free, open source Go binary. It lints an MCP server's tools with no API key, checks which MCP clients will cut them short, runs real models against them, rewrites the tool descriptions they trip on, and tests the server in CI.

## Docs

- [Docs]({SITE}/docs/): every command with real output: install, lint, clients, eval, fix, test, explore, call and mcp.
- [README]({shell.REPO}#readme): the full reference.
- [Changelog]({shell.CHANGELOG})

## Data

- [Leaderboard]({SITE}/leaderboard/): agent pass rates on the GitHub, DeepWiki and Microsoft Learn MCP servers, and lint scores for {len(lintboard.NAMES)} public MCP servers.
- [Lint scores as JSON]({SITE}{lintboard.JSON_PATH})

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
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'; "
    "frame-ancestors 'none'; form-action 'none'; upgrade-insecure-requests"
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
  Cache-Control: public, max-age=3600

/install
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=300

/llms.txt
  Content-Type: text/plain; charset=utf-8
"""

PAGES = ['/', '/docs/', '/leaderboard/']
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
        og_image='og-leaderboard',
        extra=ld(board_nodes()),
    ),
    shell.write(
        '/404.html',
        'Page not found - mctop',
        'The page you are looking for does not exist.',
        pages.not_found(),
        css=['docs.css'],
    ),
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
