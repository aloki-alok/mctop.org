import sys

from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/')
OPEN = "[...document.querySelectorAll('.card')].findIndex(c => c.classList.contains('open'))"
failed = []


def check(name, ok):
    print('PASS' if ok else 'FAIL', name)
    if not ok:
        failed.append(name)


def cards(page):
    page.goto(base + '/')
    card = page.locator('.card-hit')
    card.nth(0).click()
    check('a click opens a card', page.evaluate(OPEN) == 0)
    page.wait_for_timeout(600)
    pane, cross = page.locator('.card.open').bounding_box(), page.locator('.card.open .plus').bounding_box()
    gap = pane['x'] + pane['width'] - cross['x'] - cross['width']
    check(f'the close button sits in the corner of the open card, {gap:.0f}px in', 0 < gap < 40)
    page.mouse.click(cross['x'] + cross['width'] / 2, cross['y'] + cross['height'] / 2)
    check('the close button closes it', page.evaluate(OPEN) == -1)
    card.nth(1).focus()
    page.keyboard.press('Enter')
    check('enter opens a card', page.evaluate(OPEN) == 1)
    page.wait_for_timeout(600)
    overlap = page.evaluate("""[...document.querySelectorAll('.card:not(.open)')].some(c => {
        const range = document.createRange(); range.selectNodeContents(c.querySelector('.tok b'));
        const n = range.getBoundingClientRect(), d = c.querySelector('.dots').getBoundingClientRect();
        return d.left < n.right && d.top < n.bottom && d.bottom > n.top })""")
    check('severity dots stay off the token count', not overlap)


def findings_fit(browser):
    page = browser.new_page()
    for width, height in ((1000, 800), (1280, 720), (1439, 780), (1440, 780), (1512, 860), (1920, 1080)):
        page.set_viewport_size({'width': width, 'height': height})
        page.goto(base + '/')
        page.locator('.card-hit').first.click()
        page.wait_for_timeout(600)
        check(
            f'the longest card shows all its findings at {width}px',
            page.evaluate("(f => f.scrollHeight <= f.clientHeight)(document.querySelector('#fx-0'))"),
        )
    page.close()


TAPPABLE = """selector => [...document.querySelectorAll(selector)].filter(e => e.getClientRects().length).every(e => {
  e.scrollIntoView({ block: 'center', behavior: 'instant' });
  const box = e.getBoundingClientRect();
  return [box.left + 4, box.right - 4].every(x => e.contains(document.elementFromPoint(x, box.top + box.height / 2)));
})"""


LATE_FOOTER = """new MutationObserver((_, seen) => {
  const foot = document.querySelector('.foot');
  if (!foot) return;
  foot.style.display = 'none';
  seen.disconnect();
}).observe(document, { childList: true, subtree: true })"""


def late_footer(browser):
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.add_init_script(LATE_FOOTER)
    page.goto(base + '/')
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('.foot').style.display = ''")
    page.wait_for_selector('[data-foot-word] canvas', timeout=3000)
    check(f'the footer word waits until it has a size {errors}', not errors)
    page.close()


def small_phones(browser):
    for width in (320, 360):
        page = browser.new_page(viewport={'width': width, 'height': 700})
        page.goto(base + '/')
        check(f'every install control is reachable at {width}px', page.evaluate(TAPPABLE, '.dock button'))
        check(f'home has no sideways scroll at {width}px', page.evaluate('document.documentElement.scrollWidth') == width)
        page.goto(base + '/leaderboard/')
        page.evaluate("document.querySelectorAll('details[id^=ls-]').forEach(d => d.open = true)")
        page.wait_for_timeout(600)
        check(
            f'no opened leaderboard row is cut off at {width}px',
            page.evaluate("[...document.querySelectorAll('.ls-body')].every(e => e.scrollWidth <= e.clientWidth)"),
        )
        check(f'leaderboard has no sideways scroll at {width}px', page.evaluate('document.documentElement.scrollWidth') == width)
        page.close()


def terminal(page):
    page.goto(base + '/')
    page.click('#demo-fix')
    check(
        'fix output fits its box',
        page.evaluate("(o => o.scrollWidth <= o.clientWidth)(document.querySelector('#panel-fix .out'))"),
    )
    page.click('a[href="#demo"]')
    check('the saved lint run link shows lint', page.is_visible('#panel-lint'))


def copying(page):
    page.goto(base + '/')
    names = page.evaluate("performance.getEntriesByType('resource').map(r => r.name).filter(n => n.includes('/assets/pages/'))")
    check('the page loads one script of its own', len(names) == 1)
    page.click('.dock .copy')
    page.wait_for_timeout(100)
    check('copy says Copied', page.inner_text('.dock .copy') == 'Copied')
    page.goto(base + '/')
    page.evaluate("void (navigator.clipboard.writeText = () => Promise.reject(new Error('blocked')))")
    page.click('.dock .copy')
    page.wait_for_timeout(100)
    check('a blocked copy never says Copied', page.inner_text('.dock .copy') != 'Copied')
    check(
        'a blocked copy selects the command',
        page.evaluate('getSelection().toString()') == page.get_attribute('.dock .copy', 'data-copy'),
    )
    page.locator('.dock [role=tab]').first.focus()
    page.keyboard.press('ArrowRight')
    check('arrow keys switch the installer', 'brew install' in page.inner_text('.dock code'))


def app_preview(page):
    page.goto(base + '/')
    row = page.locator('.job .xp-list li').nth(1)
    row.click()
    check('the app preview selects a tool', row.get_attribute('aria-selected') == 'true')
    call = page.locator('.job [data-xp-call]')
    check('the app preview has a call button', call.count() == 1)
    if call.count():
        call.click()
        check('calling the tool shows its result', page.is_visible('.job [data-result="1"]'))
        around = ('.job .xp-list', '.job [data-detail="1"]', '.job [data-xp-call]')
        check('the tool list, the tool and its button stay beside the result', all(page.is_visible(part) for part in around))
        if page.is_visible('.job .xp-list'):
            page.locator('.job .xp-list li').nth(2).click()
            check('picking another tool clears the old result', not page.is_visible('.job [data-result="1"]'))
            page.keyboard.press('Enter')
            check('enter runs the tool that is picked', page.is_visible('.job [data-result="2"]') and page.is_visible('.job .xp-list'))


def server_sections(page):
    page.goto(base + '/')
    page.click('#xp-tab-resources')
    check('the resources tab says there are none', page.get_by_text('This server has no resources.').is_visible())
    page.click('#xp-tab-tools')
    check('the tools tab comes back', page.is_visible('.job .xp-list'))


def terminal_copy(page):
    page.goto(base + '/')
    page.click('#panel-lint .code-copy')
    page.wait_for_timeout(100)
    check('a terminal block copies its command', page.evaluate('navigator.clipboard.readText()') == 'mctop lint https://mcp.svelte.dev/mcp')


def footer_word(page):
    page.goto(base + '/')
    word = page.locator('[data-foot-word]')
    word.scroll_into_view_if_needed()
    page.wait_for_timeout(3500)
    rest = word.screenshot()
    box = word.bounding_box()
    page.mouse.move(box['x'] + box['width'] * 0.3, box['y'] + box['height'] * 0.6)
    page.mouse.move(box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.6, steps=8)
    changed = any(word.screenshot() != rest for _ in range(5))
    check('the footer word breaks into characters under the pointer', changed)
    page.mouse.move(5, 5)
    page.wait_for_timeout(2500)
    check('the footer word settles again', word.screenshot() == rest)


def agent_tools(page):
    page.goto(base + '/')
    tool = page.locator('.mcp-tools').get_by_text('run_spec', exact=True)
    tool.click()
    check('a tool name shows what the tool does', page.locator('.mcp').get_by_text('Run a spec YAML contract').is_visible())


def leaderboard_links(page):
    page.goto(base + '/')
    page.click('.score-tile[href$="#ls-svelte"]')
    page.wait_for_timeout(1000)
    check('a score tile opens its row', page.evaluate("document.querySelector('#ls-svelte').open"))
    check('the opened row names its numbers', page.locator('#ls-svelte .ls-k').first.is_visible())
    page.goto(base + '/')
    cell = page.locator('.heat [role=cell]').nth(9)
    cell.scroll_into_view_if_needed()
    box = cell.bounding_box()
    page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.wait_for_url('**/leaderboard/#mslearn', wait_until='commit')
    check('a result cell opens that server', page.locator('#mslearn').count() == 1)


def every_server(page):
    page.goto(base + '/leaderboard/')
    check('every well-known server has its logo', page.evaluate("[...document.querySelectorAll('.ls-row')].every(r => r.querySelector('.logo'))"))
    page.fill('[data-find]', 'notion.com')
    page.wait_for_selector('#lb-panel-all .lb-row', timeout=9000)
    check('search finds a server that needs a sign-in', page.locator('#lb-panel-all .lb-row').first.inner_text().split() == ['notion', 'mcp.notion.com/mcp', 'Needs', 'sign-in'])
    page.fill('[data-find]', 'zzzz-no-such-server')
    page.wait_for_timeout(500)
    check('an unknown server offers a score', page.locator('#lb-panel-all').get_by_text('Score it now').is_visible())
    check('nothing more to show hides the button', not page.is_visible('[data-more="all"]'))
    page.fill('[data-find]', '')
    page.wait_for_timeout(500)
    total = page.inner_text('#lb-all span')
    check('the tab and the note give the same count', total in page.inner_text('[data-note="all"]'))
    before = page.locator('#lb-panel-all .lb-row').count()
    page.click('[data-more="all"]')
    check('show more adds servers', page.locator('#lb-panel-all .lb-row').count() == before * 2)
    page.click('#lb-signin')
    check('the sign-in tab says what to do', page.get_by_text('mctop login').is_visible())


def docs_output(page):
    page.goto(base + '/docs/')
    page.evaluate("document.querySelectorAll('.docs details').forEach(d => d.open = true)")
    page.wait_for_timeout(400)
    cut = "[...document.querySelectorAll('.out')].filter(o => !o.clientHeight || o.scrollHeight > o.clientHeight + 1 || o.scrollWidth > o.clientWidth + 1).length"
    check('no docs output is cut off', page.evaluate(cut) == 0)
    page.goto(base + '/docs/')
    page.locator('.whole summary').first.click()
    check('the full output opens', page.locator('.whole .out').first.is_visible())


def contrast(page):
    page.goto(base + '/leaderboard/')
    check('the top scores have white numbers', page.evaluate("getComputedStyle(document.querySelector('.ls-score.p-full')).color") == 'rgb(255, 255, 255)')
    page.goto(base + '/')
    check(
        'the top score tiles have white text',
        page.evaluate("getComputedStyle(document.querySelector('.score-tile.p-full span')).color") == 'rgb(255, 255, 255)',
    )


with sync_playwright() as p:
    browser = p.chromium.launch()
    for size in ({'width': 1440, 'height': 900}, {'width': 390, 'height': 844}):
        print(size['width'])
        ctx = browser.new_context(viewport=size, permissions=['clipboard-read', 'clipboard-write'])
        page = ctx.new_page()
        page.set_default_timeout(3000)
        page.on('pageerror', lambda e: check(f'no page error: {e}', False))
        for part in (cards, terminal, copying, app_preview, server_sections, terminal_copy, footer_word, agent_tools, leaderboard_links, every_server, docs_output, contrast):
            part(page)
        check('no sideways scroll', page.evaluate('document.documentElement.scrollWidth') == size['width'])
    findings_fit(browser)
    small_phones(browser)
    late_footer(browser)
    browser.close()
sys.exit(bool(failed))
