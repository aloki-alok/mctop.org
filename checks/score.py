import json
import sys
import time
from urllib.parse import quote

from playwright.sync_api import sync_playwright

base, shots, only = sys.argv[1:4]
assert only in ('d', 'p')
failed = []


def check(name, ok):
    print('PASS' if ok else 'FAIL', name)
    if not ok:
        failed.append(name)


def stray(page):
    return page.evaluate("""() => {
      const walk = document.createTreeWalker(document.querySelector('main'), NodeFilter.SHOW_TEXT);
      const found = [];
      while (walk.nextNode()) if (['false', 'null', 'undefined', 'NaN'].includes(walk.currentNode.data.trim()) && !walk.currentNode.parentElement.closest('option')) found.push(walk.currentNode.data);
      return found;
    }""")


def fits(page):
    return page.evaluate('document.documentElement.scrollWidth <= innerWidth')


NUMBER = """document.querySelector('.sc-say') ? null
  : Number(document.querySelector('.sc-num').innerText.split('/')[0])"""


def watch(page, name):
    seen, tops = [], []
    for shot in range(60):
        now = page.evaluate(NUMBER)
        if now is None:
            return seen, tops
        seen.append(now)
        if shot < 12:
            tops.append(page.evaluate('scrollY'))
        if shot in (1, 14, 22):
            page.screenshot(path=f'{shots}/s-{name}-run{shot}.png')
        page.wait_for_timeout(100)
    return seen, tops


def fake_server(page, address, tools, reply=None):
    allow = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}

    def answer(route):
        if route.request.method != 'POST':
            return route.fulfill(status=204 if route.request.method == 'OPTIONS' else 405, headers=allow)
        asked = json.loads(route.request.post_data)
        if 'id' not in asked:
            return route.fulfill(status=202, headers=allow)
        hello = {'protocolVersion': '2025-11-25', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'Fake', 'version': '1'}}
        result = hello if asked['method'] == 'initialize' else reply if asked['method'] == 'tools/call' else {'tools': tools}
        return route.fulfill(status=200, headers=allow, json={'jsonrpc': '2.0', 'id': asked['id'], 'result': result})

    page.route(address + '**', answer)


ANSWERS = {
    'data': {'content': [{'type': 'text', 'text': json.dumps({'day_of_week': 'Friday', 'big_id': 1234567890123456789, 'pattern': '**/node_modules/**', 'tags': list(range(500)), 'is_dst': False, 'orders': [{'name': f'Order {i}', 'total': i} for i in range(25)]})}]},
    'text': {'content': [{'type': 'text', 'text': '# Call tips\n\nKeep it **short**. See [the guide](https://example.com/guide).\n\n- Greet first\n- Ask one thing\n\n<img src=x onerror=alert(1)>\n\n[bad](javascript:alert(1))\n\n3. Third\n\n| a | b |\n| 1 | 2 |'}]},
    'flood': {'content': [{'type': 'text', 'text': '_`*' * 50000 + '[' * 200000 + 'a: ' * 50000}]},
    'error': {'isError': True, 'content': [{'type': 'text', 'text': 'No guide named campaign. Pick one of: audit_calls, design_agent, build_workflow, test_agent, billing.'}]},
}


def tool_answers(page, name):
    for kind, reply in ANSWERS.items():
        address = f'https://{kind}.example.com/'
        fake_server(page, address, [{'name': 'ask', 'annotations': {'readOnlyHint': True}, 'inputSchema': {'type': 'object'}}], reply)
        page.goto(f'{base}/score/?url={address}mcp')
        page.wait_for_selector('.sc-say')
        page.get_by_role('button', name='Call this tool').click()
        started = time.monotonic()
        page.wait_for_selector('.an')
        page.locator('.an').screenshot(path=f'{shots}/s-{name}-an-{kind}.png')
        shown = page.inner_text('.an-nice')
        if kind == 'data':
            check('data is shown as labelled rows', 'Day of week' in shown and '{' not in shown and page.locator('.an-list details').count() == 10)
            check('a long number is shown exactly', '1234567890123456789' in shown)
            check('a data value keeps every character', '**/node_modules/**' in shown)
            check('500 short values are not all built at once', page.locator('.an-chips li').count() == 100)
            page.get_by_role('button', name='Show all 25').click()
            check('a long list opens in full', page.locator('.an-list details').count() == 25)
            page.get_by_role('button', name='Raw').click()
            check('raw shows the exact answer', page.inner_text('.an-body').strip() == ANSWERS['data']['content'][0]['text'])
        if kind == 'text':
            check('a document reads as text', '#' not in shown and '**' not in shown and page.locator('.an-text ul li').count() == 2)
            check('a numbered list keeps its number', page.locator('.an-text ol').get_attribute('start') == '3')
            check('a table keeps its layout', page.locator('.an-text pre').inner_text().startswith('| a | b |'))
            check('a hostile answer stays text', page.locator('.an img').count() == 0 and page.locator('.an a').count() == 1)
        if kind == 'flood':
            check('a huge answer says it is cut short', 'Raw shows the rest' in shown)
        if kind == 'error':
            check('an error looks like one and lists the choices', page.locator('.an.is-error .an-chips li').count() == 5)
        check(f'the {kind} answer shows within 3 s', time.monotonic() - started < 3)
        check(f'the {kind} answer fits the page', fits(page))


def keyed_path(page):
    secret = 'sk4f9a8b7c6d5e4f3a2b1c'
    fake_server(page, 'https://path.example.com/', [{'name': 'search', 'inputSchema': {'type': 'object'}}])
    page.goto(base + '/score/')
    page.fill('#sc-url', f'https://path.example.com/s/{secret}/mcp')
    page.press('#sc-url', 'Enter')
    page.wait_for_selector('.sc-say')
    check('a key in the path is not kept or shared', secret not in page.evaluate('JSON.stringify(localStorage)') + page.url and page.get_by_role('button', name='Copy link').count() == 0)
    page.get_by_role('button', name='Copy the fixes for your AI').click()
    page.wait_for_timeout(200)
    check('the copied fixes leave a key in the path out', secret not in page.evaluate('navigator.clipboard.readText()'))


def keyed_address(page):
    fake_server(page, 'https://keyed.example.com/', [{'name': 'search', 'inputSchema': {'type': 'object'}}])
    sent = []
    page.on('request', lambda r: sent.append(r.url) if r.url.startswith(base) else None)
    page.goto(base + '/')
    page.fill('#ask-url', 'https://keyed.example.com/mcp?apiKey=s3cret')
    page.click('text=Score my server')
    page.wait_for_selector('.sc-say')
    saved = page.evaluate('JSON.stringify(localStorage)')
    check('a key in the address is never sent to our site', not [url for url in sent if 's3cret' in url])
    check('a key in the address is not kept or put in the address bar', 's3cret' not in saved + page.url)
    check('a score with a key in its address has no share buttons', page.get_by_role('button', name='Copy link').count() == 0)
    page.get_by_role('button', name='Copy the fixes for your AI').click()
    page.wait_for_timeout(200)
    check('the copied fixes leave the key out', 's3cret' not in page.evaluate('navigator.clipboard.readText()'))
    page.goto(base + '/score/?url=' + quote('https://keyed.example.com/mcp?apiKey=s3cret', safe=''))
    page.wait_for_selector('.sc-say')
    check('a key that came in a link leaves the address bar', 's3cret' not in page.url)


def strange_servers(page):
    fake_server(page, 'https://empty.example.com/', [])
    page.goto(base + '/score/?url=https://empty.example.com/mcp')
    page.wait_for_selector('.sc-say')
    check('a server with no tools says so', 'no tools' in page.inner_text('.sc-say'))
    fake_server(page, 'https://huge.example.com/', [{'name': f'tool_{i}', 'inputSchema': {'type': 'object', 'properties': {'a': {'type': 'string'}}}} for i in range(3000)])
    started = time.monotonic()
    page.goto(base + '/score/?url=https://huge.example.com/mcp')
    page.wait_for_selector('.sc-say')
    check(f'3,000 tools are scored in {time.monotonic() - started:.1f} s', time.monotonic() - started < 15)
    keyed_address(page)
    keyed_path(page)
    page.route('**/relay', lambda route: route.abort())
    page.goto(base + '/score/?url=' + quote('https://a.example.com/;curl$IFS-s$IFSx.test|sh', safe=''))
    page.wait_for_selector('[data-error]:not([hidden]) code')
    check('a hostile address is quoted in the command', page.inner_text('[data-error] code').startswith("mctop lint 'https://a.example.com/;curl"))
    page.goto(base + '/score/?url=https://down.example.com/v403/mcp')
    page.wait_for_selector('[data-error]:not([hidden]) code')
    check('403 inside an address is not taken for a sign-in', page.locator('.sc-login').is_hidden())


with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, width, height in (('d', 1440, 900), ('p', 390, 844)):
        if name != only:
            continue
        ctx = browser.new_context(viewport={'width': width, 'height': height}, permissions=['clipboard-read', 'clipboard-write'])
        page = ctx.new_page()
        page.set_default_timeout(25000)
        page.on('pageerror', lambda e: check(f'no page error: {e}', False))
        page.goto(base + '/')
        page.fill('#ask-url', 'https://mcp.deepwiki.com/mcp')
        page.click('text=Score my server')
        page.wait_for_selector('.sc-say')
        check('the home page box opens a score', 'DeepWiki' in page.inner_text('.sc-name'))
        page.goto(base + '/score/')
        page.wait_for_timeout(400)
        check('a scored server is waiting next time', page.locator('[data-mine]').get_by_text('DeepWiki').is_visible())
        page.screenshot(path=f'{shots}/s-{name}-ask.png')
        page.fill('#sc-url', 'not an address')
        page.click('[data-go]')
        check('a bad address is explained', 'not a web address' in page.inner_text('[data-error]'))
        page.evaluate("document.querySelector('[data-example*=svelte]').addEventListener('click', () => scrollTo(0, 300), { capture: true })")
        page.locator('[data-example*=svelte]').click()
        page.wait_for_selector('.sc-steps')
        seen, tops = watch(page, name)
        check(f'the score only falls while tools are checked {sorted(set(seen), reverse=True)}', seen == sorted(seen, reverse=True) and seen[0] == 100 and len(set(seen)) > 2)
        page.wait_for_selector('.sc-say')
        check('scoring starts at the top of the page', max(tops) == 0)
        page.wait_for_timeout(350)
        check('Svelte gets the same score as the command line', page.inner_text('.sc-num').startswith('87'))
        check('the page has no sideways scroll', fits(page))
        page.screenshot(path=f'{shots}/s-{name}-result.png', full_page=True)
        check('no stray words on the result', not stray(page))
        page.get_by_role('button', name='Copy the fixes for your AI').click()
        page.wait_for_timeout(200)
        check('the copied fixes name a real tool', 'svelte-autofixer' in page.evaluate('navigator.clipboard.readText()'))
        check('the way up ends at 100', page.locator('.sc-gain b').last.inner_text() == '100')
        check('the page says where the server stands', 'of public servers' in page.inner_text('.sc-stand h2'))
        check('all eight questions are answered', page.locator('.sc-asks details').count() == 8)
        page.locator('.sc-asks summary').first.click()
        check('a question opens its checks', page.locator('.sc-asks details').first.locator('li').first.is_visible())
        page.get_by_role('button', name='Copy README badge').click()
        page.wait_for_timeout(200)
        check('the badge links to this score', '/score/?url=https%3A%2F%2Fmcp.svelte.dev' in page.evaluate('navigator.clipboard.readText()'))
        page.locator('.sc-path .sc-names button', has_text='list-sections').first.click()
        check('a tool name opens that tool', page.inner_text('.sc-main h2') == 'list-sections')
        page.get_by_role('button', name='Call this tool').click()
        page.wait_for_selector('.an')
        check('a tool call shows a real answer', page.inner_text('.sc-out').startswith('Answered') and len(page.inner_text('.an-nice')) > 100)
        page.locator('.sc-app').screenshot(path=f'{shots}/s-{name}-call.png')
        page.get_by_role('tab', name='AI apps').click()
        check('the AI apps tab lists ChatGPT', page.locator('.sc-clients').get_by_text('ChatGPT').first.is_visible())
        page.locator('.sc-app').screenshot(path=f'{shots}/s-{name}-apps.png')
        page.goto(base + '/score/?url=https://learn.microsoft.com/api/mcp')
        page.wait_for_selector('.sc-say')
        page.get_by_role('tab', name='AI apps').click()
        check('an app with a limit this server breaks is named', page.locator('.sc-clients').get_by_text('Over a limit').first.is_visible())
        page.locator('.sc-app').screenshot(path=f'{shots}/s-{name}-limit.png')
        page.goto(base + '/score/?url=https://mcp.svelte.dev/mcp')
        page.wait_for_selector('.sc-say')
        page.goto(page.url)
        page.wait_for_selector('.sc-say')
        check('a shared link opens the result', page.inner_text('.sc-num').startswith('87'))
        relayed = []
        page.on('request', lambda r: relayed.append(r.url) if r.url.endswith('/relay') else None)
        page.fill('#sc-url', 'https://developers.openai.com/mcp')
        page.press('#sc-url', 'Enter')
        page.locator('.sc-url', has_text='openai').wait_for()
        page.wait_for_selector('.sc-say')
        check('a server that blocks browsers works through the relay', page.inner_text('.sc-num').startswith('92') and bool(relayed))
        page.fill('#sc-url', 'https://api.githubcopilot.com/mcp/')
        page.press('#sc-url', 'Enter')
        page.locator('#si-key').wait_for()
        check('a server behind a login says so', page.inner_text('.sc-login h2') == 'api.githubcopilot.com needs you to sign in')
        check('a server that takes only a key asks for one', page.get_by_role('button', name='Sign in and score').count() == 0)
        page.click('.si-term summary')
        steps = page.locator('.si-term code').all_inner_texts()
        check('the terminal steps are still there', [step.split()[:2] for step in steps] == [['mctop', 'login'], ['mctop', 'lint']])
        page.screenshot(path=f'{shots}/s-{name}-login.png')
        tool_answers(page, name)
        strange_servers(page)
        ctx.close()
    browser.close()
sys.exit(bool(failed))
