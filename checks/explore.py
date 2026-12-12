import sys

from playwright.sync_api import sync_playwright

url, out = sys.argv[1:]


def visible(page, sel):
    return page.locator(sel).is_visible()


with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(url)
    page.wait_for_timeout(800)
    page.click('[data-tool="1"]')
    print(
        'click selects convert_time:',
        page.get_attribute('[data-tool="1"]', 'aria-selected'),
        visible(page, '[data-detail="1"]'),
        not visible(page, '[data-detail="0"]'),
    )
    page.click('[data-xp-call]')
    page.wait_for_timeout(500)
    print(
        'call shows its result:',
        visible(page, '[data-result="1"]'),
        page.inner_text('[data-xp-title]'),
    )
    page.locator('[data-xp]').screenshot(path=f'{out}-xp-result.png')
    page.keyboard.press('Escape')
    page.wait_for_timeout(300)
    print(
        'esc goes back:',
        visible(page, '[data-xp-browse]'),
        page.evaluate('document.activeElement.dataset.xpList !== undefined'),
    )
    page.keyboard.press('ArrowDown')
    page.keyboard.press('j')
    print(
        'keys wrap to get_current_time:',
        page.get_attribute('[data-tool="0"]', 'aria-selected'),
    )
    page.keyboard.press('Enter')
    page.wait_for_timeout(300)
    print(
        'enter calls it:',
        visible(page, '[data-result="0"]'),
        page.inner_text('[data-xp-st]'),
    )
    print('status:', page.inner_text('[data-status]'))
    print('errors', errs)
    browser.close()
