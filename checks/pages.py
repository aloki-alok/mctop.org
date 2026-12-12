import sys

from playwright.sync_api import sync_playwright

VIEWPORTS = ((1440, 900, 'desk'), (390, 844, 'phone'))


def scroll_through(page, height):
    total = page.evaluate('document.body.scrollHeight')
    for y in range(height // 2, total + height, height // 2):
        page.evaluate(f'window.scrollTo(0,{y})')
        page.wait_for_timeout(250)
    page.wait_for_timeout(1200)
    page.evaluate('window.scrollTo(0,0)')
    page.wait_for_timeout(400)


def shoot(browser, url, prefix, width, height, tag):
    page = browser.new_page(viewport={'width': width, 'height': height})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: m.type == 'error' and errs.append(m.text))
    page.goto(url)
    page.wait_for_timeout(1500)
    page.screenshot(path=f'{prefix}-{tag}-fold.png')
    scroll_through(page, height)
    page.screenshot(path=f'{prefix}-{tag}-full.png', full_page=True)
    wide = page.evaluate('document.documentElement.scrollWidth')
    page.close()
    return wide, errs


base, out, *paths = sys.argv[1:]
with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome')
    for path in paths:
        name = path.strip('/').replace('/', '-').replace('.html', '') or 'home'
        for width, height, tag in VIEWPORTS:
            wide, errs = shoot(
                browser, base + path, f'{out}-{name}', width, height, tag
            )
            print(name, tag, 'scrollWidth', wide, 'of', width, 'errors', errs)
    browser.close()
