import json
import pathlib

ICONS = json.loads(pathlib.Path(__file__).with_name('icons.json').read_text())


def dots(lit, total=20, tone=''):
    cells = ''.join(
        '<i class="on"></i>' if k < lit else '<i></i>' for k in range(total)
    )
    return f'<span class="dm {tone}">{cells}</span>'


STEPS = [
    (
        'lint',
        '/img/lint2.jpg',
        'See your tools the way an agent reads them.',
        'Scores names, descriptions and schemas, and counts the tokens each tool costs on every turn. No model, no key.',
        '<span class="o-dim">Svelte MCP, 4 tools</span>\nscore <b>87/100</b>, about 5662 tokens per turn\n'
        '<span class="o-warn">medium</span>  heavy-tool  svelte-autofixer\n        costs about 1513 tokens every turn',
    ),
    (
        'eval',
        '/img/eval2.jpg',
        'Watch real models pick the wrong tool.',
        'Each task runs several times per model, so a failure that happens 1 time in 5 shows up as a number.',
        '<span class="o-dim">Svelte MCP, gpt-5.4-mini, 5 runs</span>\nautofix-check  '
        + dots(0, 5)
        + '  <b>0/5</b>\n'
        '<span class="o-bad">FAIL</span> wrong tool at step 1: called\nlist-sections instead of svelte-autofixer',
    ),
    (
        'fix',
        '/img/fix2.jpg',
        'Rewrite the description, and prove it worked.',
        'mctop reruns every task on the rewrite and keeps it only when the pass rate rises clear of chance.',
        '<span class="o-dim">Svelte MCP, gpt-5.4-mini, 20 runs</span>\nbefore  '
        + dots(1)
        + '   1/20\n'
        'after   '
        + dots(20, 20, 'ok')
        + '  <b>20/20</b>\n<span class="o-ok">accepted</span>: saved to svelte-patch.json',
    ),
]

CLIENTS = [
    ('Claude Code', 'claudecode', 'works', 20, 'Reads all of it.'),
    ('Codex', 'codex', 'limit', 7, 'Reads the first 512 characters.'),
    ('ChatGPT', 'openai', 'limit', 7, 'Reads the first 512 characters.'),
    ('claude.ai', 'claude', 'unknown', 0, ''),
    ('Messages API', 'anthropic', 'unknown', 0, ''),
    ('VS Code', 'vscode', 'unknown', 0, ''),
    ('Cursor', 'cursor', 'unknown', 0, ''),
    ('Gemini CLI', 'geminicli', 'unknown', 0, ''),
    ('Windsurf', 'windsurf', 'unknown', 0, ''),
    ('Zed', 'zed', 'unknown', 0, ''),
    ('Goose', 'goose', 'unknown', 0, ''),
]


def on(flag):
    return ' class="is-on"' if flag else ''


def lines(out):
    return ''.join(f'<span class="ln">{line}</span>' for line in out.split('\n'))


def story():
    pics = ''.join(
        f'<img src="{s[1]}" alt="" width="1200" height="800" loading="lazy" data-pic="{i}"{on(i == 0)}>'
        for i, s in enumerate(STEPS)
    )
    tabs = ''.join(
        f'<button type="button" role="tab" id="st-{i}" aria-controls="sp-{i}" aria-selected="{str(i == 0).lower()}" '
        f'tabindex="{0 if i == 0 else -1}" data-tab="{i}"><span>mctop {n}</span><i class="bar"><b></b></i></button>'
        for i, (n, *_) in enumerate(STEPS)
    )
    panels = ''.join(
        f'<div class="s-step{" is-on" if i == 0 else ""}" role="tabpanel" id="sp-{i}" aria-labelledby="st-{i}" data-idx="{i}"{"" if i == 0 else " inert"}>'
        f'<h3>{h}</h3><p class="s-copy">{c}</p><pre class="out">{lines(o)}</pre></div>'
        for i, (n, src, h, c, o) in enumerate(STEPS)
    )
    return (
        f'    <div class="story"><div class="story-frame" aria-hidden="true">{pics}</div>'
        f'<div class="story-side"><div class="story-tabs" role="tablist" aria-label="Three commands">{tabs}</div>'
        f'<div class="story-panels">{panels}</div></div></div>'
    )


def logo(key):
    i = ICONS[key]
    return (
        f'<svg class="cl-logo" viewBox="{i["vb"]}" fill="currentColor" fill-rule="{i["rule"]}" aria-hidden="true">'
        f'{i["inner"]}</svg>'
    )


def client_row(name, key, status, read, note):
    dots = ''.join('<i class="r"></i>' if n < read else '<i></i>' for n in range(20))
    sub = f'<span>{note}</span>' if note else ''
    return (
        f'<li class="c-{status}">{logo(key)}<p class="cl-name"><b>{name}</b>{sub}</p>'
        f'<span class="cl-dots" aria-hidden="true">{dots}</span><span class="cl-st">{status}</span></li>'
    )


def clients():
    rows = ''.join(client_row(*c) for c in CLIENTS)
    return (
        '  <section class="clients" id="clients" aria-labelledby="clients-title">\n'
        '    <div class="sec-head">\n'
        '      <p class="cmd"><span>$</span> mctop clients</p>\n'
        '      <h2 id="clients-title" class="reveal">Know which clients will cut it short.</h2>\n'
        '      <p class="reveal">Some clients read only the start of what a server tells them. '
        'mctop checks each one against its published limit. Unknown means the client publishes none, and it is never a pass.</p>\n'
        '    </div>\n'
        '    <div class="cl-panel">\n'
        '      <p class="cl-head"><span>What Microsoft Learn tells every agent when it connects</span><span>1545 characters</span></p>\n'
        f'      <ul class="cl-list">{rows}</ul>\n'
        '    </div>\n'
        '  </section>'
    )
