import json
import pathlib
import re

from docs import out
from shell import esc

RUNS = pathlib.Path(__file__).resolve().parent.parent / 'data'
SERVERS = RUNS / 'servers'

DEMOS = [
    (
        'lint',
        'lint',
        'mctop lint https://mcp.svelte.dev/mcp',
        'lint-svelte.txt',
        'No API key. Scores names, descriptions, schemas, and the tokens each tool costs on every turn.',
    ),
    (
        'clients',
        'clients',
        'mctop clients https://learn.microsoft.com/api/mcp',
        'clients-mslearn.txt',
        'Checks the server against the limits each client publishes. Unknown is never a pass.',
    ),
    (
        'auth',
        'auth',
        'mctop auth https://api.githubcopilot.com/mcp/',
        'auth-github.txt',
        'Reads sign-in metadata the way a client does. It never registers a client or signs in.',
    ),
    (
        'test',
        'test',
        'mctop test time.yaml',
        'test-time.txt',
        'A YAML contract. Exit 0 on pass, 1 on fail, so a renamed tool fails the build.',
    ),
    (
        'eval',
        'eval',
        'mctop eval svelte.yaml --model openai:openai/gpt-5.4-mini',
        'eval-svelte.txt',
        'Runs a real model several times per task and reports the pass rate with a 95% range. Needs a model key.',
    ),
    (
        'fix',
        'fix',
        'mctop fix svelte.yaml --model openai:openai/gpt-5.4-mini --runs 20',
        'fix-svelte.txt',
        'Proposes a rewrite, reruns the tasks, and keeps the patch only when the after range sits above the before range.',
    ),
]


def clip(name, keep):
    lines = (RUNS / 'runs' / name).read_text().rstrip('\n').split('\n')
    if name == 'eval-svelte.txt':
        start = next(i for i, line in enumerate(lines) if line.startswith('task '))
        lines = lines[start:]
    if name == 'fix-svelte.txt':
        start = next(i for i, line in enumerate(lines) if line.startswith('before '))
        lines = lines[start:]
    lines = [re.sub(r' {2,}', '  ', line).rstrip() for line in lines]
    if len(lines) <= keep:
        return '\n'.join(lines)
    return '\n'.join(lines[:keep] + ['...'])


CARD_BREAK = {
    'get-documentation': ('get-', 'documentation'),
    'list-sections': ('list-', 'sections'),
    'playground-link': ('playground-', 'link'),
    'svelte-autofixer': ('svelte-', 'autofixer'),
}


def cards():
    lint = json.loads((SERVERS / 'svelte-lint.json').read_text())
    by_tool = {}
    for finding in lint['findings']:
        by_tool.setdefault(finding['tool'], []).append(finding)
    articles = []
    names = list(CARD_BREAK)
    for i, name in enumerate(names):
        findings = by_tool[name]
        open_ = i == len(names) - 1
        left, right = CARD_BREAK[name]
        dots = ''.join(
            f'<i class="{esc(f["severity"])}"></i>' for f in findings
        )
        items = ''.join(
            '<div class="f">'
            f'<div class="r"><span class="sev {esc(f["severity"])}">{esc(f["severity"])}</span>'
            f'<span class="nm">{esc(f["rule"])}</span></div>'
            f'<p>{esc(f["message"])}</p>'
            f'<p class="fix"><b>Fix:</b> {esc(f["fix"])}</p>'
            '</div>'
            for f in findings
        )
        n = len(findings)
        articles.append(
            f'<article class="card{" open" if open_ else ""}" data-card="{i}" tabindex="0" '
            f'aria-expanded="{str(open_).lower()}">'
            f'<div class="top"><span class="num">0{i + 1} / 04</span><span class="plus" aria-hidden="true">+</span></div>'
            f'<h2><span>{esc(left)}</span><span>{esc(right)}</span></h2>'
            f'<div class="tok"><b>{lint["tool_tokens"][name]:,}</b><span>tokens/turn</span></div>'
            f'<div class="dots" aria-hidden="true">{dots}</div>'
            f'<div class="fx"><h3>{n} finding{"s" if n != 1 else ""}</h3>{items}</div>'
            f'</article>'
        )
    return '\n        '.join(articles)


def dock():
    first = 'curl -fsSL https://mctop.org/install | sh'
    tabs = ''.join(
        f'<button type="button" role="tab" aria-selected="{str(i == 0).lower()}" data-cmd="{esc(cmd)}">{esc(name)}</button>'
        for i, (name, cmd) in enumerate(
            [
                ('curl', first),
                ('brew', 'brew install aloki-alok/tap/mctop'),
                ('go', 'go install github.com/aloki-alok/mctop@latest'),
            ]
        )
    )
    return (
        f'<div class="dock" data-install>'
        f'<span class="lbl">Install</span>'
        f'<div class="seg" role="tablist" aria-label="Install with">{tabs}</div>'
        f'<code><span class="p">$</span> <span data-inst-code>{esc(first)}</span></code>'
        f'<span class="note">mcp.svelte.dev/mcp scores 87/100</span>'
        f'<button class="copy" type="button" data-copy="{esc(first)}" aria-label="Copy the install command">Copy</button>'
        f'</div>'
    )


def demo():
    tabs = []
    panels = []
    for i, (key, label, cmd, src, note) in enumerate(DEMOS):
        on = i == 0
        tabs.append(
            f'<button type="button" role="tab" id="demo-{key}" aria-controls="panel-{key}" '
            f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}" data-demo="{key}">{label}</button>'
        )
        body = clip(src, 16 if key != 'fix' else 22)
        panels.append(
            f'<div class="demo-panel{" is-on" if on else ""}" role="tabpanel" id="panel-{key}" '
            f'aria-labelledby="demo-{key}" data-panel="{key}"{"" if on else " hidden"}>'
            f'<p class="demo-cmd">{esc(note)}</p>'
            f'{out("$ " + cmd + chr(10) + body, label + " output")}'
            f'</div>'
        )
    return '\n        '.join(tabs), '\n        '.join(panels)


def proof():
    urls = json.loads((SERVERS / 'urls.json').read_text())
    no_schema_servers = 0
    no_schema_tools = 0
    heavy_servers = 0
    heavy_tools = 0
    for key in urls:
        findings = json.loads((SERVERS / f'{key}-lint.json').read_text())['findings']
        schema = [f for f in findings if f['rule'] == 'no-output-schema']
        heavy = [f for f in findings if f['rule'] == 'heavy-tool']
        if schema:
            no_schema_servers += 1
            no_schema_tools += len(schema)
        if heavy:
            heavy_servers += 1
            heavy_tools += len(heavy)
    n = len(urls)
    return (
        f'{no_schema_servers} of {n} servers have at least one tool with no outputSchema, '
        f'{no_schema_tools} tools in total. {heavy_servers} servers have a tool that costs '
        f'over 1,000 tokens on every agent turn, {heavy_tools} tools in total.'
    )


JOBS = [
    (
        'mctop lint',
        'See the tool list the way an agent reads it.',
        'lint scores the server out of 100 and names a fix for each finding. The Svelte server scores 87/100, and svelte-autofixer costs about 1513 tokens on every turn.',
        '/docs/#lint',
    ),
    (
        'mctop clients and mctop auth',
        'Find the client that will cut the server short.',
        'Microsoft Learn sends 1545 characters of instructions. Codex and ChatGPT read the first 512. auth checks whether a new client can register, including claude.ai.',
        '/docs/#clients',
    ),
    (
        'mctop test',
        'Fail the build when the contract drifts.',
        'Write the tools a server must have and how its calls must behave. test exits 0 on pass and 1 on fail.',
        '/docs/#test',
    ),
    (
        'mctop eval and mctop fix',
        'Measure the miss, then keep a rewrite only if it wins.',
        'On the saved Svelte run, gpt-5.4-mini called list-sections instead of svelte-autofixer on 5 of 5 tries. fix took that task from 1/20 to 20/20 and saved svelte-patch.json. The server itself is unchanged.',
        '/docs/#eval',
    ),
]


def jobs():
    rows = []
    for i, (cmd, title, copy, href) in enumerate(JOBS):
        flip = ' job-flip' if i % 2 else ''
        rows.append(
            f'    <article class="job{flip}">\n'
            f'      <div class="job-copy">\n'
            f'        <p class="cmd"><span>$</span> {esc(cmd)}</p>\n'
            f'        <h3>{esc(title)}</h3>\n'
            f'        <p>{esc(copy)} <a href="{href}">Docs</a>.</p>\n'
            f'      </div>\n'
            f'    </article>'
        )
    return '\n'.join(rows)


COMPARE = [
    ('How you run it', 'One Go binary. curl, Homebrew, or go install', 'npx, and a Node runtime', 'Hosted app, desktop app, or npx'),
    ('Inspect and call tools', 'TUI, ls, and call', 'Web UI, CLI, and TUI', 'Playground, and CLI tools list and call'),
    ('Score tool descriptions for agents', 'lint, no API key', 'CLI --strict reports schema portability', 'server doctor checks connectivity'),
    ('Published client limits', 'clients', 'Not in the Inspector README', 'compat checks hosts'),
    ('OAuth metadata, no sign-in required', 'auth', 'OAuth login and debug', 'OAuth debugger and conformance'),
    ('CI contract', 'test exits 0 or 1', 'CLI smoke tests and exit codes', 'CI for conformance, E2E tests, and evals'),
    ('Agent evals', 'eval, with a 95% range', 'Not the job the Inspector README describes', 'Evals across models'),
    ('Rewrite a description and remeasure', 'fix writes a patch file', 'Not in the Inspector README', 'Not in the MCPJam README'),
]


def compare():
    head = '<tr><th scope="col">Check</th><th scope="col">mctop</th><th scope="col">MCP Inspector v2</th><th scope="col">MCPJam</th></tr>'
    body = ''.join(
        '<tr>'
        f'<th scope="row">{esc(name)}</th>'
        f'<td data-label="mctop">{esc(a)}</td>'
        f'<td data-label="MCP Inspector v2">{esc(b)}</td>'
        f'<td data-label="MCPJam">{esc(c)}</td>'
        '</tr>'
        for name, a, b, c in COMPARE
    )
    return (
        '    <div class="cmp-scroll">\n'
        f'      <table class="cmp"><thead>{head}</thead><tbody>{body}</tbody></table>\n'
        '    </div>'
    )
