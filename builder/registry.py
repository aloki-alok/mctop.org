import datetime
import gzip
import hashlib
import json
from collections import defaultdict
from urllib.parse import urlsplit

from brands import SIGN_IN, logo
from shell import OUT, ROOT, esc

SCAN = json.loads(gzip.decompress((ROOT / 'data/registry-servers.json.gz').read_bytes()))
PATH = '/leaderboard/servers.json'


def day_of(text):
    date = datetime.date.fromisoformat(text)
    return f'{date.day} {date:%b %Y}'


def day():
    return day_of(SCAN['date'])


def intro():
    return (
        f'We checked {SCAN["checked"]:,} servers from the public MCP registry on {day()}. '
        f'{SCAN["scored"]:,} got a score, {SCAN["needs_sign_in"]:,} need a sign-in first, and {SCAN["no_answer"]:,} did not answer.'
    )


def tab(key, label, count, on=False):
    return (
        f'<button type="button" role="tab" id="lb-{key}" aria-controls="lb-panel-{key}" data-kind="{key}" '
        f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}">{label} <span>{count:,}</span></button>'
    )


def listing(key):
    return (
        f'<div class="lb-list" data-list="{key}"></div>'
        f'<p class="lb-note" role="status" data-note="{key}"></p>'
        f'<button class="btn btn-ghost" type="button" data-more="{key}" hidden>Show more</button>'
    )


def sign_in():
    chips = ''.join(f'<li>{logo(row["url"], 32)}<span>{esc(row["name"])}</span></li>' for row in SIGN_IN)
    return (
        '<p class="lb-why">These servers show their tools only after you sign in, so we cannot score them from outside. '
        'If you have an account, score one yourself:</p>'
        '<ol class="lb-steps"><li><code>mctop login https://mcp.notion.com/mcp</code></li><li><code>mctop lint https://mcp.notion.com/mcp</code></li></ol>'
        f'<ul class="lb-brands">{chips}</ul>{listing("signin")}'
    )


def board(known, count):
    tabs = tab('known', 'Well known', count, True) + tab('all', 'Every server', SCAN['scored']) + tab('signin', 'Needs sign-in', SCAN['needs_sign_in'])
    return f"""  <section class="lb" data-servers="{PATH}" aria-label="Scores">
    <label class="lb-find"><span class="sr-only">Find a server</span><input type="search" data-find autocomplete="off" spellcheck="false" enterkeyhint="search" placeholder="Find a server by name"></label>
    <div class="lb-tabs" role="tablist" aria-label="Which servers">{tabs}</div>
    <div role="tabpanel" id="lb-panel-known" aria-labelledby="lb-known">{known}</div>
    <div role="tabpanel" id="lb-panel-all" aria-labelledby="lb-all" hidden>{listing('all')}</div>
    <div role="tabpanel" id="lb-panel-signin" aria-labelledby="lb-signin" hidden>{sign_in()}</div>
  </section>"""


def key_of(url):
    parts = urlsplit(url)
    query = f'?{parts.query}' if parts.query else ''
    return f'{parts.netloc.lower().removesuffix(":443")}{parts.path or "/"}{query}'.rstrip('/')


def higher_than(score):
    counts = json.loads((ROOT / 'data/registry-scores.json').read_text())['counts']
    return 100 * sum(counts[:score]) // sum(counts)


def write_shards(known):
    shards = defaultdict(dict)
    for _, url, score, tools in SCAN['servers']:
        shards[hashlib.sha256(key_of(url).encode()).hexdigest()[:2]][key_of(url)] = [score, tools]
    for url, row in known.items():
        shards[hashlib.sha256(key_of(url).encode()).hexdigest()[:2]][key_of(url)] = row
    folder = OUT / 'leaderboard/scores'
    folder.mkdir(parents=True, exist_ok=True)
    for name in (f'{n:02x}' for n in range(256)):
        text = json.dumps(shards[name], separators=(',', ':'), ensure_ascii=False)
        dest = folder / f'{name}.json'
        dest.write_text(text)
        yield dest, len(text)


def write():
    dest = OUT / PATH.lstrip('/')
    text = json.dumps(SCAN, separators=(',', ':'), ensure_ascii=False)
    dest.write_text(text)
    return dest, len(text)
