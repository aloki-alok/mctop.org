import gzip
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

base, shots = sys.argv[1:3]
scan = json.loads(gzip.decompress((Path(__file__).parents[1] / 'data/registry-servers.json.gz').read_bytes()))
failed = []


def check(name, ok, detail=''):
    print('PASS' if ok else 'FAIL', name, '' if ok else detail)
    if not ok:
        failed.append(name)


def visit(browser, tag, size):
    page = browser.new_page(viewport=size)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(f'{base}/leaderboard/')
    words = page.inner_text('main')
    check(f'{tag}: the page gives the totals of the saved scan', all(f'{scan[key]:,}' in words for key in ('checked', 'scored', 'needs_sign_in', 'no_answer')))
    check(f'{tag}: the tabs count the servers behind them', f'{scan["scored"]:,}' in page.inner_text('#lb-all') and f'{scan["needs_sign_in"]:,}' in page.inner_text('#lb-signin'))
    page.click('#lb-all')
    rows = page.locator('[data-list="all"] .lb-name')
    rows.first.wait_for()
    before = rows.count()
    page.click('[data-more="all"]')
    check(f'{tag}: show more adds servers', rows.count() > before > 0, (before, rows.count()))
    page.fill('[data-find]', 'docs.omnidim.io')
    page.get_by_text('docs.omnidim.io/mcp').first.wait_for()
    check(f'{tag}: search finds a server by its address', rows.count() == 1, rows.count())
    page.screenshot(path=f'{shots}/lb-{tag}.png')
    check(f'{tag}: the page fits the screen and has no errors', page.evaluate('document.documentElement.scrollWidth <= innerWidth') and not errors, errors)


with sync_playwright() as p:
    browser = p.chromium.launch()
    visit(browser, 'desktop', {'width': 1440, 'height': 900})
    visit(browser, 'phone', {'width': 390, 'height': 844})
    browser.close()
sys.exit(bool(failed))
