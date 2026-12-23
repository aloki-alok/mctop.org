import base64
import hashlib
import json
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

base, shots, only, *wanted = sys.argv[1:]
assert only in ('d', 'p')
failed = []
SERVER = 'https://mcp.fake.example.com/mcp'
AUTH = 'https://login.fake.example.com'
ALLOW = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*, authorization', 'access-control-allow-methods': '*'}
TOOLS = [{'name': 'list_orders', 'description': 'List the orders of one customer, newest first.', 'inputSchema': {'type': 'object', 'properties': {}}}]


def check(name, ok, detail=''):
    print('PASS' if ok else 'FAIL', name, '' if ok else detail)
    if not ok:
        failed.append(name)


class Provider:
    def __init__(self, ctx, browsers=True, login='tok-123', about=None, server=None, answer=None):
        self.browsers, self.login, self.answer = browsers, login, answer or {}
        self.about = {'resource': SERVER, 'authorization_servers': [AUTH], 'scopes_supported': ['orders:read', 'orders:write']} | (about or {})
        self.server = {
            'issuer': AUTH, 'authorization_endpoint': f'{AUTH}/authorize', 'token_endpoint': f'{AUTH}/token', 'registration_endpoint': f'{AUTH}/register',
            'code_challenge_methods_supported': ['S256'], 'token_endpoint_auth_methods_supported': ['none'], 'authorization_response_iss_parameter_supported': True,
        } | (server or {})
        self.open, self.browser_status, self.check_fails = False, None, False
        self.refuses = None
        self.asked, self.direct, self.relayed, self.steps, self.exchanged = None, [], [], [], []
        ctx.route('https://*.fake.example.com/**', self.outside)
        ctx.route('**/relay', self.relay)
        ctx.route('**/relay/sign-in', self.sign_in)

    def mcp(self, route, seen, headers):
        login = route.request.headers.get('authorization')
        seen.append(login)
        if not self.open and login != f'Bearer {self.login}':
            challenge = {'x-mctop-challenge': f'Bearer resource_metadata="https://mcp.fake.example.com/.well-known/oauth-protected-resource/mcp"'}
            return route.fulfill(status=401, headers=headers | challenge, body='no')
        asked = json.loads(route.request.post_data)
        if 'id' not in asked:
            return route.fulfill(status=202, headers=headers)
        hello = {'protocolVersion': '2025-11-25', 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'Fake shop', 'version': '1'}}
        result = {'initialize': hello, 'tools/call': {'content': [{'type': 'text', 'text': 'Two orders'}]}}.get(asked['method'], {'tools': TOOLS})
        return route.fulfill(status=200, headers=headers, json={'jsonrpc': '2.0', 'id': asked['id'], 'result': result})

    def outside(self, route):
        request = route.request
        at = urlsplit(request.url)
        if at.path == '/authorize':
            self.asked = {name: values[0] for name, values in parse_qs(at.query).items()}
            fields = {'code': 'code-1', 'state': self.asked['state'], 'iss': AUTH} | self.answer
            back = self.asked['redirect_uri'] + '?' + '&'.join(f'{k}={v}' for k, v in fields.items() if v is not None)
            return route.fulfill(status=200, content_type='text/html', body=f'<title>Fake login</title><script>window.opened = String(window.opener)</script><a id="yes" href="{back}">Approve</a>')
        if not self.browsers:
            return route.abort()
        if request.method == 'OPTIONS':
            return route.fulfill(status=204, headers=ALLOW)
        if request.method == 'DELETE':
            return route.fulfill(status=204, headers=ALLOW)
        if at.path == '/token':
            self.exchanged.append(('direct', {name: values[0] for name, values in parse_qs(request.post_data).items()}))
            return route.fulfill(status=200, headers=ALLOW, json={'access_token': self.login, 'token_type': 'Bearer'})
        if at.path == '/mcp':
            if request.method != 'POST':
                return route.fulfill(status=405, headers=ALLOW)
            if self.check_fails and 'initialize' in request.post_data:
                self.check_fails = False
            if self.check_fails:
                return route.abort()
            if self.browser_status:
                return route.fulfill(status=self.browser_status, headers=ALLOW, body='no')
            return self.mcp(route, self.direct, ALLOW)
        return route.fulfill(status=404, headers=ALLOW)

    def relay(self, route):
        if self.refuses:
            return route.fulfill(status=self.refuses[0], headers=self.refuses[1], body='no')
        if route.request.method != 'POST':
            return route.fulfill(status=204 if route.request.method == 'DELETE' else 405)
        return self.mcp(route, self.relayed, {})

    def sign_in(self, route):
        step = json.loads(route.request.post_data)
        self.steps.append(step)
        if step['step'] == 'register':
            return route.fulfill(json={'client_id': 'client-1'})
        if step['step'] == 'token':
            self.exchanged.append(('relay', step))
            return route.fulfill(json={'access_token': self.login, 'token_type': 'Bearer'})
        found = {'/.well-known/oauth-protected-resource/mcp': self.about, '/.well-known/oauth-authorization-server': self.server}.get(urlsplit(step['url']).path)
        return route.fulfill(json=found) if found else route.fulfill(status=404, body='none')


WATCH = """window.sent = [];
const real = window.fetch;
window.fetch = (input, init) => { window.sent.push({ url: String(input?.url ?? input), method: init?.method, redirect: init?.redirect, credentials: init?.credentials }); return real(input, init); };
addEventListener('DOMContentLoaded', () => {
  window.scans = 0;
  const result = document.querySelector('[data-result]');
  if (result) new MutationObserver(() => { if (!result.hidden) window.scans += 1; }).observe(result, { attributes: true, attributeFilter: ['hidden'] });
})"""


def arrive(ctx, server=SERVER, size=None):
    page = ctx.new_page()
    if size:
        page.set_viewport_size(size)
    page.add_init_script(WATCH)
    page.set_default_timeout(20000)
    page.on('pageerror', lambda error: check(f'no page error: {error}', False))
    page.goto(f'{base}/score/?url={server}')
    page.locator('.sc-login h2').wait_for()
    check('the sign-in comes before any scan', page.evaluate('window.scans') == 0)
    return page


STRAY = """() => {
  const walk = document.createTreeWalker(document.querySelector('main'), NodeFilter.SHOW_TEXT);
  const found = [];
  while (walk.nextNode()) if (['false', 'null', 'undefined', 'NaN'].includes(walk.currentNode.data.trim())) found.push(walk.currentNode.data);
  return found;
}"""


def approve(page):
    with page.expect_popup() as opened:
        page.get_by_role('button', name='Sign in and score').click()
    popup = opened.value
    popup.locator('#yes').wait_for()
    return popup


def kept(page):
    return page.evaluate('JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }) + document.cookie + location.href')


def good_path(ctx, name):
    fake = Provider(ctx)
    page = arrive(ctx)
    page.get_by_role('button', name='Sign in and score').wait_for()
    check('the page says who you sign in to and for what', 'mcp.fake.example.com' in page.inner_text('.sc-login h2') and 'This server will receive your login.fake.example.com login' in page.inner_text('.si-warn'))
    check('the page says when a login passes through mctop.org', 'may pass through mctop.org' in page.inner_text('.si-body'))
    check('the page says to check whose sign-in page opens', 'same company as login.fake.example.com' in page.inner_text('.si-body'))
    order = page.evaluate("[...document.querySelectorAll('.si-body .si-warn, .si-body .si-promise, .si-body .main')].map((node) => node.className)")
    check('everything to know comes before the button', order == ['si-warn', 'si-promise', 'si-promise', 'main'], order)
    check('the button is on the first screen', page.evaluate("document.querySelector('.si-body .main').getBoundingClientRect().bottom < innerHeight"))
    check('the sign-in box fits the screen', page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    page.screenshot(path=f'{shots}/si-{name}-ask.png')
    check('no stray words in the box', not page.evaluate(STRAY))
    popup = approve(page)
    page.screenshot(path=f'{shots}/si-{name}-wait.png')
    check('the sign-in page cannot reach back into mctop', popup.evaluate('window.opened') == 'null')
    popup.click('#yes')
    page.wait_for_selector('.sc-say')
    asked, (way, form) = fake.asked, fake.exchanged[0]
    proof = base64.urlsafe_b64encode(hashlib.sha256(form['code_verifier'].encode()).digest()).decode().rstrip('=')
    check('the code is tied to this tab with PKCE', asked['code_challenge_method'] == 'S256' and asked['code_challenge'] == proof)
    check('only reading is asked for', asked['scope'] == 'orders:read', asked.get('scope'))
    check('the login is asked for this server only', asked['resource'] == form['resource'] == SERVER)
    check('the login never touches the relay when the server allows browsers', way == 'direct' and not any(fake.relayed) and f'Bearer {fake.login}' in fake.direct)
    check('a signed-in server gets a score', page.inner_text('.sc-num')[0].isdigit() and page.get_by_text('Scored with your login').is_visible())
    check('no stray words on the result', not page.evaluate(STRAY))
    page.screenshot(path=f'{shots}/si-{name}-scored.png')
    page.get_by_role('button', name='Call this tool').click()
    check('a tool can be called with the login', 'Two orders' in page.locator('.an').inner_text())
    outside = [sent for sent in page.evaluate('window.sent') if '.example.com' in sent['url']]
    check('calls with a login follow no redirect and carry no cookies', len(outside) > 3 and all(sent['redirect'] == 'error' and sent['credentials'] == 'omit' for sent in outside[1:]), outside)
    check('a pasted or used login box is emptied', page.locator('.sc-login').inner_html() == '')
    saved = kept(page)
    check('the login and the code are saved nowhere', all(secret not in saved for secret in (fake.login, 'code-1', form['code_verifier'])))
    page.get_by_role('button', name='Forget it').click()
    page.wait_for_url('**/score/')
    page.fill('#sc-url', SERVER)
    page.press('#sc-url', 'Enter')
    page.locator('.sc-login h2').wait_for()
    check('a forgotten login is gone', 'needs you to sign in' in page.inner_text('.sc-login h2'))


def long_name(ctx, name):
    server = 'https://mcp.customer-engagement-platform.fake.example.com/mcp'
    Provider(ctx, about={'resource': server})
    page = arrive(ctx, server, {'width': 375, 'height': 667} if name == 'p' else None)
    page.get_by_role('button', name='Sign in and score').wait_for()
    low, high = page.evaluate("[document.querySelector('.si-body .main').getBoundingClientRect().bottom, innerHeight]")
    check('with a long server name, the button is on the first screen of a small phone', low < high, (low, high))
    check('with a long server name, the box fits the screen', page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
    page.screenshot(path=f'{shots}/si-{name}-long.png')


def through_relay(ctx, name):
    fake = Provider(ctx, browsers=False)
    page = arrive(ctx)
    approve(page).click('#yes')
    page.wait_for_selector('.sc-say')
    check('a server that refuses browsers works through the relay', fake.exchanged[0][0] == 'relay' and f'Bearer {fake.login}' in fake.relayed)
    check('the relay is never sent a return address to use', 'redirect_uri' not in fake.exchanged[0][1])


def refused_answers(ctx, name):
    fake = Provider(ctx)
    page = arrive(ctx)
    for answer, words in (({'error': 'access_denied', 'code': None}, 'You did not approve'), ({'iss': 'https://evil.example.com'}, 'did not come from the sign-in server'), ({'iss': None}, 'did not come from the sign-in server'), ({'iss': f'{AUTH}&iss=https://evil.example.com'}, 'did not come from the sign-in server')):
        fake.answer = answer
        approve(page).click('#yes')
        page.locator('.si-wrong').wait_for()
        check(f'a bad answer is refused: {words}, {answer}', words in page.inner_text('.si-wrong') and not fake.exchanged)
    fake.answer = {'state': 'someone-else'}
    popup = approve(page)
    popup.click('#yes')
    page.wait_for_timeout(600)
    check('an answer for another sign-in is ignored', not fake.exchanged and page.get_by_role('button', name='Cancel').is_visible())
    page.get_by_role('button', name='Cancel').click()
    check('cancel brings the choice back', page.get_by_role('button', name='Sign in and score').is_visible())


def hostile(ctx, name):
    for what, changes in (
        ('sign-in details for another address stop the sign-in', {'about': {'resource': 'https://mcp.victim.example.com/mcp'}}),
        ('a script address is never opened', {'server': {'authorization_endpoint': 'javascript:alert(1)'}}),
        ('a sign-in server that names itself differently is not used', {'server': {'issuer': 'https://other.example.com'}}),
        ('a sign-in that cannot prove who answers is not used', {'server': {'authorization_response_iss_parameter_supported': False}}),
        ('a plain http token address is not used', {'server': {'token_endpoint': 'http://login.fake.example.com/token'}}),
        ('a server without PKCE is not used', {'server': {'code_challenge_methods_supported': ['plain']}}),
    ):
        ctx.unroute_all()
        Provider(ctx, **changes)
        page = arrive(ctx)
        page.locator('#si-key').wait_for()
        check(what, page.get_by_role('button', name='Sign in and score').count() == 0 and len(ctx.pages) == 1)
        page.close()


def with_key(ctx, name):
    fake = Provider(ctx, server={'registration_endpoint': None}, login='key-9')
    page = arrive(ctx)
    page.locator('#si-key').wait_for()
    check('the key form says where the login goes before its button', page.evaluate("document.querySelector('.si-promise').compareDocumentPosition(document.querySelector('.si-key button')) === Node.DOCUMENT_POSITION_FOLLOWING"))
    check('the key button is on the first screen', page.evaluate("document.querySelector('.si-key button').getBoundingClientRect().bottom < innerHeight"))
    page.fill('#si-key', 'Bearer key-9')
    page.press('#si-key', 'Enter')
    page.locator('.si-key .si-wrong').wait_for()
    check('a key with a space is caught before it is sent', page.locator('.si-key .si-wrong').count() == 1 and not any(fake.direct))
    page.screenshot(path=f'{shots}/si-{name}-key.png')
    page.fill('#si-key', 'wrong')
    page.press('#si-key', 'Enter')
    page.locator('.sc-login h2', has_text='did not accept').wait_for()
    check('a refused key starts no scan', page.evaluate('window.scans') == 0)
    check('a refused key is not tried again through the relay', 'Bearer wrong' not in fake.relayed)
    page.fill('#si-key', 'key-9')
    page.press('#si-key', 'Enter')
    page.wait_for_selector('.sc-say')
    check('a key works and is saved nowhere', 'key-9' not in kept(page))


def open_server(ctx, name):
    fake = Provider(ctx, login=None)
    fake.open = True
    page = ctx.new_page()
    page.goto(f'{base}/score/?url={SERVER}')
    page.wait_for_selector('.sc-say')
    check('a server that is open to all never shows a sign-in', page.locator('.sc-login').is_hidden())


def picky_server(ctx, name):
    fake = Provider(ctx, login=None)
    fake.open, fake.browser_status = True, 403
    page = ctx.new_page()
    page.goto(f'{base}/score/?url={SERVER}')
    page.wait_for_selector('.sc-say')
    check('a server that forbids only browsers is scored, with no sign-in', page.locator('.sc-login').is_hidden())


RELAY_ANSWERS = (('refuses the address', 400, {'x-mctop-refused': '1'}), ('refuses a redirect', 502, {'x-mctop-refused': '1'}), ('gets a server error', 503, {}), ('is rate limited', 429, {}))


def relay_is_no_use(ctx, name):
    for what, status, headers in (*RELAY_ANSWERS, ('gets a plain 404', 404, {})):
        ctx.unroute_all()
        fake = Provider(ctx, login=None)
        fake.open, fake.check_fails, fake.refuses = True, True, (status, headers)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        page.goto(f'{base}/score/?url={SERVER}')
        page.wait_for_selector('.sc-say')
        check(f'no login needed, relay {what} ({status}): the browser gets the score', page.locator('.sc-login').is_hidden() and page.inner_text('.sc-num')[0].isdigit())
        page.close()


def relay_is_no_use_with_key(ctx, name):
    for what, status, headers in RELAY_ANSWERS:
        ctx.unroute_all()
        fake = Provider(ctx, server={'registration_endpoint': None}, login='key-9')
        page = arrive(ctx)
        page.set_default_timeout(12000)
        fake.check_fails, fake.refuses = True, (status, headers)
        page.fill('#si-key', 'key-9')
        page.press('#si-key', 'Enter')
        page.wait_for_selector('.sc-say')
        check(f'with a key, relay {what} ({status}): the browser gets the score', 'Bearer key-9' in fake.direct and page.inner_text('.sc-num')[0].isdigit())
        page.close()


def busy_relay(ctx, name):
    for status, headers in ((429, {'x-mctop-refused': '1'}), (502, {'x-mctop-refused': '1'}), (503, {})):
        ctx.unroute_all()
        fake = Provider(ctx, server={'registration_endpoint': None}, login='key-9')
        page = arrive(ctx)
        fake.browser_status, fake.refuses = 403, (status, headers)
        page.fill('#si-key', 'key-9')
        page.press('#si-key', 'Enter')
        page.get_by_role('button', name='Try again').wait_for()
        words = page.inner_text('.sc-login')
        check(f'with a good key and a busy relay ({status}), the page says "Try again in a minute" and does not call the key refused', 'Try again in a minute' in words and 'did not accept' not in words, words)
        page.screenshot(path=f'{shots}/si-{name}-busy.png')
        words = page.evaluate("document.querySelector('.si-body .main').click(), document.querySelector('.si-body').innerText")
        check(f'"Try again" says at once that it is trying ({status})', words == 'Trying again.', words)
        page.get_by_role('button', name='Try again').wait_for()
        page.get_by_role('button', name='Use another login').click()
        page.locator('#si-key').wait_for()
        lead = page.inner_text('.si-body > p')
        check(f'a busy relay ({status}) does not say the server takes only keys', 'could not read how this server signs people in' in lead, lead)
        check(f'a busy relay ({status}) still leaves a way to change the key', page.locator('#si-key').is_editable())
        fake.refuses = None
        page.press('#sc-url', 'Enter')
        page.wait_for_selector('.sc-say')
        check(f'trying again after {status} uses the same key', 'Bearer key-9' in fake.relayed)
        page.close()


def picky_with_key(ctx, name):
    fake = Provider(ctx, server={'registration_endpoint': None}, login='key|9')
    fake.browser_status = 403
    page = arrive(ctx)
    page.fill('#si-key', 'key|9')
    page.press('#si-key', 'Enter')
    page.wait_for_selector('.sc-say')
    check('a key works on a server that forbids browsers', 'Bearer key|9' in fake.relayed)


def return_page(ctx, name):
    page = ctx.new_page()
    page.goto(f'{base}/score/signed-in/?code=secret&state=one')
    check('the return page clears the code from its address', page.url == f'{base}/score/signed-in/', page.url)


def says_access(ctx, name):
    Provider(ctx, about={'scopes_supported': ['orders:all'], 'resource': 'https://mcp.fake.example.com'})
    page = arrive(ctx)
    page.get_by_text('What this login allows').click()
    words = page.inner_text('.si-body')
    check('the box says who receives the login and what it can do', all(part in words for part in ('mcp.fake.example.com will receive your login.fake.example.com login', 'no read-only login', 'orders:all', 'It works for all of mcp.fake.example.com')), words)
    page.screenshot(path=f'{shots}/si-{name}-access.png')


def says_unknown_access(ctx, name):
    Provider(ctx, about={'scopes_supported': []})
    page = arrive(ctx)
    page.get_by_role('button', name='Sign in and score').wait_for()
    words = page.inner_text('.si-body')
    check('a server that lists no access is not called one without a read-only login', 'does not say what the login allows' in words and 'no read-only' not in words, words)


def blocked_window(ctx, name):
    Provider(ctx)
    page = arrive(ctx)
    page.get_by_role('button', name='Sign in and score').wait_for()
    page.evaluate('window.open = () => null')
    page.get_by_role('button', name='Sign in and score').click()
    with page.expect_popup() as opened:
        page.get_by_role('link', name='Open the sign-in page').click()
    opened.value.click('#yes')
    page.wait_for_selector('.sc-say')
    check('a blocked window still has a way through', True)


with sync_playwright() as p:
    browser = p.chromium.launch()
    width, height = (1440, 900) if only == 'd' else (390, 844)
    parts = (good_path, long_name, through_relay, refused_answers, hostile, with_key, open_server, picky_server, relay_is_no_use, relay_is_no_use_with_key, busy_relay, picky_with_key, return_page, says_access, says_unknown_access, blocked_window)
    for part in [part for part in parts if not wanted or part.__name__ in wanted]:
        ctx = browser.new_context(viewport={'width': width, 'height': height})
        try:
            part(ctx, only)
        except Exception as error:
            check(f'{part.__name__} finished', False, str(error)[:700])
        ctx.close()
    browser.close()
sys.exit(bool(failed))
