import pathlib
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'public'

CARDS = [
    (
        'og',
        'Make AI agents actually pick your tools.',
        'See what confuses AI agents about your MCP server, and how to fix it.',
        '87/100  ·  mcp.svelte.dev/mcp',
    ),
    (
        'og-docs',
        'Every mctop command, with real output.',
        'Install, lint, clients, eval, fix, test, explore and call.',
        'docs  ·  mctop.org/docs',
    ),
    (
        'og-leaderboard',
        'How well do MCP servers work for agents?',
        'Lint scores for public MCP servers, and agent pass rates on real tasks.',
        'leaderboard  ·  mctop.org/leaderboard',
    ),
]

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: "Host Grotesk"; src: url("{fonts}/HostGrotesk-latin.woff2"); font-weight: 300 800; }}
@font-face {{ font-family: "JetBrains Mono"; src: url("{fonts}/JetBrainsMono-Regular.woff2"); }}
@font-face {{ font-family: "Pixelify Sans"; src: url("{fonts}/PixelifySans-mctop.woff2"); font-weight: 600; }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; position: relative; overflow: hidden; background: #fbfaf7; color: #111114; }}
.spine {{ position: absolute; left: 0; top: 0; bottom: 0; width: 56px; background: #1f34e0; }}
.spine span {{ position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%) rotate(180deg); writing-mode: vertical-rl; font: 500 13px/1 "JetBrains Mono"; letter-spacing: .04em; color: #fff; }}
.wrap {{ position: absolute; left: 56px; right: 0; top: 0; bottom: 0; padding: 56px 64px 48px; display: flex; flex-direction: column; justify-content: space-between; }}
.brand {{ display: flex; align-items: center; gap: 4px; font: 600 38px/1 "Pixelify Sans"; letter-spacing: -.02em; }}
h1 {{ max-width: 16ch; font: 500 64px/.94 "Host Grotesk"; letter-spacing: -.05em; }}
h1 .hl {{ background: #f6d64a; padding: 0 .08em; border-radius: 4px; }}
h1 .u {{ color: #1f34e0; }}
p {{ margin-top: 22px; max-width: 34ch; font: 400 24px/1.4 "Host Grotesk"; color: #3b3c43; }}
.foot {{ display: flex; justify-content: space-between; align-items: center; border-top: 1.5px solid #111114; padding-top: 22px; }}
.meta {{ font: 400 16px/1 "JetBrains Mono"; color: #5d5e66; }}
.pill {{ background: #f6d64a; color: #111114; font: 600 16px/1 "Host Grotesk"; padding: 12px 18px; border-radius: 999px; }}
</style></head><body>
<div class="spine"><span>why agents skip your tools</span></div>
<div class="wrap">
  <div class="brand">mctop</div>
  <div><h1>{title}</h1><p>{sub}</p></div>
  <div class="foot"><span class="meta">{meta}</span><span class="pill">mctop.org</span></div>
</div>
</body></html>"""


def headline(title):
    if title.startswith('Make AI agents'):
        return 'Make AI agents actually <span class="hl">pick</span> <span class="u">your tools.</span>'
    return title


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome')
        page = browser.new_page(viewport={'width': 1200, 'height': 630})
        for name, title, sub, meta in CARDS:
            html = PAGE.format(
                fonts=(PUBLIC / 'fonts').as_uri(),
                title=headline(title),
                sub=sub,
                meta=meta,
            )
            with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False) as f:
                f.write(html)
            page.goto(pathlib.Path(f.name).as_uri(), wait_until='load')
            pathlib.Path(f.name).unlink()
            page.evaluate('document.fonts.ready')
            page.screenshot(
                path=str(PUBLIC / 'brand' / f'{name}.jpg'), type='jpeg', quality=88
            )
            print('ok', name)
        browser.close()


main()
