import pathlib
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'public'
LOGO = (pathlib.Path(__file__).with_name('dots-inline.svg')).read_text()

CARDS = [
    (
        'og',
        'riso',
        'Find the tool descriptions agents misread, and fix them.',
        'Lint, eval, fix and test any MCP server from your shell.',
    ),
    (
        'og-docs',
        'lint',
        'Every mctop command, with real output.',
        'Install, lint, clients, eval, fix, test, explore and call.',
    ),
    (
        'og-leaderboard',
        'night',
        'How well do MCP servers work for agents?',
        'Lint scores for public MCP servers, and agent pass rates on real tasks.',
    ),
]

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: "OgSerif"; src: url("{fonts}/instrument-serif-latin-400-normal.woff2"); }}
@font-face {{ font-family: "OgSans"; src: url("{fonts}/instrument-sans-latin-400-normal.woff2"); }}
* {{ margin: 0; box-sizing: border-box; }}
body {{ width: 1200px; height: 630px; position: relative; overflow: hidden; background: #eceef1; }}
.art {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.grain {{ position: absolute; inset: 0; background: url("{img}/grain.png"); background-size: 160px; mix-blend-mode: multiply; opacity: .2; }}
.card {{ position: absolute; left: 64px; top: 64px; bottom: 64px; width: 660px; padding: 52px 56px; border-radius: 28px; background: #f7f8fa; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 30px 60px -30px rgb(15 26 51 / .55); }}
.wm {{ width: 190px; height: auto; }}
.wm .d {{ fill: #1d3f7c; }}
.wm .d.o {{ fill: #df6a22; }}
h1 {{ font: 400 64px/1.02 "OgSerif"; letter-spacing: -.02em; color: #1d3f7c; text-wrap: balance; }}
p {{ margin-top: 20px; font: 400 25px/1.35 "OgSans"; color: rgb(29 63 124 / .82); }}
</style></head><body>
<img class="art" src="{img}/{art}.jpg"><div class="grain"></div>
<div class="card">{logo}<div><h1>{title}</h1><p>{sub}</p></div></div>
</body></html>"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome')
        page = browser.new_page(viewport={'width': 1200, 'height': 630})
        for name, art, title, sub in CARDS:
            html = PAGE.format(
                fonts=(PUBLIC / 'fonts').as_uri(),
                img=(PUBLIC / 'img').as_uri(),
                art=art,
                logo=LOGO,
                title=title,
                sub=sub,
            )
            with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False) as f:
                f.write(html)
            page.goto(pathlib.Path(f.name).as_uri(), wait_until='load')
            pathlib.Path(f.name).unlink()
            page.evaluate('document.fonts.ready')
            page.screenshot(
                path=str(PUBLIC / 'brand' / f'{name}.jpg'), type='jpeg', quality=85
            )
            print('ok', name)
        browser.close()


main()
