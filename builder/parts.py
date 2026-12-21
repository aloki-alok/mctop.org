import json
import pathlib
from collections import Counter

from docs import out
from lintboard import NAMES, score_level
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

SEEN = [
    ('svelte', 'Svelte'),
    ('huggingface', 'Hugging Face'),
    ('astro', 'Astro Docs'),
    ('gitmcp-mctop', 'GitMCP'),
    ('cloudflare-docs', 'Cloudflare Docs'),
]


def run_text(name):
    lines = (RUNS / 'runs' / name).read_text().rstrip('\n').split('\n')
    return '\n'.join(line.rstrip() for line in lines)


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
            f'<article class="card{" open" if open_ else ""}">'
            f'<button type="button" class="card-hit" data-card="{i}" id="card-{i}" '
            f'aria-expanded="{str(open_).lower()}" aria-controls="fx-{i}">'
            f'<span class="top"><span class="num">0{i + 1} / 04</span>'
            f'<span class="plus" aria-hidden="true">+</span></span>'
            f'<span class="name"><span>{esc(left)}</span><span>{esc(right)}</span></span>'
            f'<span class="tok"><b>{lint["tool_tokens"][name]:,}</b><span>tokens/turn</span></span>'
            f'<span class="dots" aria-hidden="true">{dots}</span>'
            f'</button>'
            f'<div class="fx" id="fx-{i}" role="region" aria-labelledby="card-{i}">'
            f'<h3>{n} finding{"s" if n != 1 else ""}</h3>{items}</div>'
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
        body = run_text(src)
        panels.append(
            f'<div class="demo-panel{" is-on" if on else ""}" role="tabpanel" id="panel-{key}" '
            f'aria-labelledby="demo-{key}" data-panel="{key}"{"" if on else " hidden"}>'
            f'<p class="demo-cmd">{esc(note)}</p>'
            f'{out("$ " + cmd + chr(10) + body, label + " output")}'
            f'</div>'
        )
    return '\n        '.join(tabs), '\n        '.join(panels)


def lint_rows():
    urls = json.loads((SERVERS / 'urls.json').read_text())
    rows = []
    for key, name in NAMES.items():
        lint = json.loads((SERVERS / f'{key}-lint.json').read_text())
        text = (SERVERS / f'{key}-lint.txt').read_text()
        title = text.split('\n', 1)[0]
        rows.append(
            {
                'key': key,
                'name': name,
                'url': urls[key],
                'score': lint['score'],
                'tokens': lint['tokens'],
                'findings': lint['findings'],
                'title': title,
                'tools': len(lint.get('tool_tokens') or {}),
            }
        )
    return rows


def proof():
    rows = lint_rows()
    no_schema_servers = 0
    no_schema_tools = 0
    heavy_servers = 0
    heavy_tools = 0
    for row in rows:
        schema = [f for f in row['findings'] if f['rule'] == 'no-output-schema']
        heavy = [f for f in row['findings'] if f['rule'] == 'heavy-tool']
        if schema:
            no_schema_servers += 1
            no_schema_tools += len(schema)
        if heavy:
            heavy_servers += 1
            heavy_tools += len(heavy)
    n = len(rows)
    return (
        f'{no_schema_servers} of {n} servers have at least one tool with no outputSchema, '
        f'{no_schema_tools} tools in total. {heavy_servers} servers have a tool that costs '
        f'over 1,000 tokens on every agent turn, {heavy_tools} tools in total.'
    )


def findings_board():
    rows = sorted(lint_rows(), key=lambda r: (-int(r['score']), r['name']))
    tiles = ''.join(
        f'<a class="score-tile {score_level(r["score"])}" href="/leaderboard/#ls-{r["key"]}">'
        f'<b>{r["score"]}</b><span>{esc(r["name"])}</span>'
        f'<i>{len(r["findings"])} finding{"s" if len(r["findings"]) != 1 else ""}</i></a>'
        for r in rows
    )
    rules = Counter(f['rule'] for r in rows for f in r['findings'])
    bars = ''.join(
        f'<li><span class="rb-name">{esc(rule)}</span>'
        f'<span class="rb-n">{n} tools</span></li>'
        for rule, n in rules.most_common(5)
    )
    return (
        f'    <p>{proof()}</p>\n'
        f'    <div class="score-grid">{tiles}</div>\n'
        f'    <ol class="rule-bars">{bars}</ol>\n'
        f'    <p class="src">From the lint runs saved in this site\'s <code>data/servers</code> files, '
        f'committed 12 Dec 2026. <a href="/leaderboard/#lint-scores">Open the scores</a>.</p>'
    )


def seen():
    rows = {r['key']: r for r in lint_rows()}
    tabs = []
    panels = []
    for i, (key, label) in enumerate(SEEN):
        row = rows[key]
        on = i == 0
        tabs.append(
            f'<button type="button" role="tab" id="seen-{key}" aria-controls="seen-panel-{key}" '
            f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}" data-seen="{key}">{esc(label)}</button>'
        )
        findings = ''.join(
            f'<li><span class="sev {esc(f["severity"])}">{esc(f["severity"])}</span>'
            f'<b>{esc(f["rule"])}</b>'
            f'<span>{esc(f.get("tool") or "server")}: {esc(f["message"])}</span></li>'
            for f in row['findings'][:6]
        )
        extra = len(row['findings']) - 6
        more = f'<p class="s-more">{extra} more in the saved lint output.</p>' if extra > 0 else ''
        host = row['url'].removeprefix('https://').rstrip('/')
        panels.append(
            f'<div class="seen-panel{" is-on" if on else ""}" role="tabpanel" id="seen-panel-{key}" '
            f'aria-labelledby="seen-{key}" data-seen-panel="{key}"{"" if on else " hidden"}>'
            f'<div class="seen-term">'
            f'<p class="s-top"><span>{esc(row["title"])}</span><span>{esc(host)}</span></p>'
            f'<p class="s-score"><b class="{score_level(row["score"])}">{row["score"]}</b>'
            f'<span>/100 · {row["tools"]} tool{"s" if row["tools"] != 1 else ""} · '
            f'about {row["tokens"]:,} tokens per agent turn</span></p>'
            f'<ul class="s-list">{findings}</ul>{more}'
            f'</div></div>'
        )
    return '\n        '.join(tabs), '\n        '.join(panels)


def explore_panel():
    lines = (RUNS / 'runs' / 'ls-time.txt').read_text().rstrip('\n').split('\n')
    tools = [line.strip() for line in lines if line.startswith('  ') and not line.startswith('tools')]
    items = ''.join(
        f'<li{" class=is-sel" if i == 0 else ""}><i class="mod"></i><span>{esc(t.split()[0])}</span></li>'
        for i, t in enumerate(tools)
    )
    first = tools[0].split(None, 1)
    return (
        '<div class="tui job-tui">'
        '<div class="tui-top"><span class="tui-app">mctop</span>'
        '<span class="tui-url">uvx mcp-server-time</span></div>'
        '<div class="tui-body">'
        f'<div class="tui-tools"><p class="t-head">tools {len(tools)}</p><ul>{items}</ul></div>'
        f'<div class="tui-main"><p class="xp-name">{esc(first[0])}</p>'
        f'<p class="xp-desc">{esc(first[1] if len(first) > 1 else "")}</p>'
        '<p class="t-line t-ok">connected · enter to call</p></div>'
        '</div></div>'
    )


def lint_panel():
    lint = json.loads((SERVERS / 'svelte-lint.json').read_text())
    rows = ''.join(
        f'<li><span class="sev {esc(f["severity"])}">{esc(f["severity"])}</span>'
        f'<b>{esc(f["tool"])}</b><span>{esc(f["rule"])}: {esc(f["message"])}</span></li>'
        for f in lint['findings']
        if f['tool'] == 'svelte-autofixer' or f['rule'] == 'heavy-tool'
    )
    return (
        '<div class="job-panel">'
        f'<p class="s-score"><b class="{score_level(lint["score"])}">{lint["score"]}</b>'
        f'<span>/100 · 4 tools · about {lint["tokens"]:,} tokens per agent turn</span></p>'
        f'<ul class="s-list">{rows}</ul></div>'
    )


def fix_panel():
    return (
        '<div class="job-panel">'
        '<p class="fix-row"><span>before</span><b>1/20</b><span>5% · 95% range 1-24%</span></p>'
        '<p class="fix-row is-after"><span>after</span><b>20/20</b><span>100% · 95% range 84-100%</span></p>'
        '<p class="t-line t-ok">accepted: saved to svelte-patch.json. The server is unchanged.</p>'
        '</div>'
    )


def test_eval_panel():
    test = run_text('test-time.txt')
    eval_lines = [
        line
        for line in run_text('eval-svelte.txt').split('\n')
        if line.startswith(('playground-share', 'autofix-check'))
        and 'openai:' in line
        and 'run ' not in line
    ]
    summary = []
    for line in eval_lines:
        parts = line.split()
        summary.append(f'{parts[0]}  {parts[2]}  {parts[3]}  95% range {parts[4]}')
    return (
        '<div class="job-split">'
        f'{out("$ mctop test time.yaml" + chr(10) + test, "Test output")}'
        f'{out("$ mctop eval svelte.yaml --model openai:openai/gpt-5.4-mini" + chr(10) + chr(10).join(summary), "Eval summary")}'
        '</div>'
    )


JOBS = [
    (
        'mctop <url>',
        'Open any server and try its tools.',
        'mctop without a subcommand opens the TUI. Browse tools, fill arguments, and read the result as fields.',
        '/docs/#explore',
        explore_panel,
    ),
    (
        'mctop lint',
        'See the tool list the way an agent reads it.',
        'lint scores the server out of 100 and names a fix for each finding. The Svelte server scores 87/100, and svelte-autofixer costs about 1513 tokens on every turn.',
        '/docs/#lint',
        lint_panel,
    ),
    (
        'mctop fix',
        'Rewrite the description, then prove it worked.',
        'On the saved Svelte run, gpt-5.4-mini called list-sections instead of svelte-autofixer. fix took that task from 1/20 to 20/20 and saved svelte-patch.json.',
        '/docs/#fix',
        fix_panel,
    ),
    (
        'mctop test and mctop eval',
        'Fail the build, then measure the miss.',
        'test exits 0 on pass and 1 on fail. eval runs a real model several times per task and reports the pass rate with a 95% range.',
        '/docs/#test',
        test_eval_panel,
    ),
]


def jobs():
    rows = []
    for i, (cmd, title, copy, href, panel) in enumerate(JOBS):
        flip = ' job-flip' if i % 2 else ''
        rows.append(
            f'    <article class="job{flip}">\n'
            f'      <div class="job-copy">\n'
            f'        <p class="cmd"><span>$</span> {esc(cmd)}</p>\n'
            f'        <h3>{esc(title)}</h3>\n'
            f'        <p>{esc(copy)} <a href="{href}">Docs</a>.</p>\n'
            f'      </div>\n'
            f'      <div class="job-visual">{panel()}</div>\n'
            f'    </article>'
        )
    return '\n'.join(rows)


def mcp():
    lines = (RUNS / 'runs' / 'ls-mctop-mcp.txt').read_text().split('\n')
    tools = [x.split()[0] for x in lines if x.startswith('  ')]
    chips = ''.join(f'<li>{esc(name)}</li>' for name in tools)
    body = '$ claude mcp add mctop -- mctop mcp\n\ntools  ' + '  '.join(tools)
    return (
        '    <ul class="mcp-tools">' + chips + '</ul>\n'
        f'    {out(body, "mctop mcp tools")}'
    )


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
