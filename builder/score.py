import html
import json
import pathlib

import lintboard
from brands import logo

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC = ROOT / 'public'
EXAMPLES = ['Cloudflare Docs', 'DeepWiki', 'Hugging Face', 'Svelte']


def page():
    by_name = {server['name']: server for server in lintboard.load()}
    cards = ''.join(card(by_name[name]) for name in EXAMPLES)
    scan = html.escape(json.dumps(json.loads((ROOT / 'data/registry-scores.json').read_text())))
    size = (PUBLIC / 'assets/engine.wasm').stat().st_size
    return f"""  <section class="sc-ask" data-ask data-scan="{scan}" data-engine="{size}">
    <h1>Would an agent pick your tools?</h1>
    <p class="sc-sub">Paste an MCP server address. You get a score, what confuses agents, and the fix for each one.</p>
    <form class="sc-form" data-form novalidate>
      <label class="sr-only" for="sc-url">MCP server address</label>
      <input id="sc-url" name="url" type="url" inputmode="url" autocomplete="url" enterkeyhint="go" spellcheck="false" placeholder="https://your-server.com/mcp">
      <button type="submit" data-go>Score it</button>
    </form>
    <p class="sc-error" role="alert" data-error hidden></p>
    <div class="sc-login" data-login hidden></div>
    <p class="sc-promise">Free, no account, no AI model. Scoring reads your tool list and never calls a tool. If your server refuses browsers, the request passes through mctop.org, which does not store it.</p>
    <div data-mine hidden></div>
    <h2 class="sc-or">Or watch one get scored</h2>
    <div class="sc-cards">{cards}</div>
  </section>
  <p class="sr-only" aria-live="polite" data-step></p>
  <section class="sc-result" data-result hidden tabindex="-1" aria-label="Score"></section>"""



def signed_in():
    return """  <section class="sc-ask sc-back">
    <h1>You can go back now</h1>
    <p class="sc-sub">The mctop tab has your answer from the sign-in page. You can close this one.</p>
  </section>"""


def card(server):
    name, url = html.escape(server['name']), html.escape(server['url'])
    return f'<button type="button" data-example="{url}">{logo(server["url"], 44)}<b>{name}</b><span>{server["score"]}</span><small>{server["tools"]} tools</small></button>'
