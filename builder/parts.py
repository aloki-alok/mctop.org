import json
import pathlib
import re
from collections import Counter

from brands import NAMES, logo
from docs import auth_sample, clients_sample, eval_sample, lint_sample, out
from lintboard import score_level
from pages import explorer
from shell import copy_bar, esc

RUNS = pathlib.Path(__file__).resolve().parent.parent / 'data'
SERVERS = RUNS / 'servers'

DEMOS = [
    (
        'lint',
        'lint',
        'mctop lint https://mcp.svelte.dev/mcp',
        '../servers/svelte-lint.txt',
        'Scores names, descriptions, schemas, and token cost.',
    ),
    (
        'clients',
        'clients',
        'mctop clients https://learn.microsoft.com/api/mcp',
        'clients-mslearn.txt',
        'Unknown is never a pass.',
    ),
    (
        'auth',
        'auth',
        'mctop auth https://api.githubcopilot.com/mcp/',
        'auth-github.txt',
        'Reads sign-in metadata. Does not sign in.',
    ),
    (
        'test',
        'test',
        'mctop test time.yaml',
        'test-time.txt',
        'Exit 0 on pass, 1 on fail.',
    ),
    (
        'eval',
        'eval',
        'mctop eval svelte.yaml --model openai:openai/gpt-5.4-mini',
        'eval-svelte.txt',
        'Needs a model key.',
    ),
    (
        'fix',
        'fix',
        'mctop fix svelte.yaml --model openai:openai/gpt-5.4-mini --runs 20',
        'fix-svelte.txt',
        'Keeps the patch only when the after range sits above the before range.',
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


MOST_CARDS = 4


def scan(name):
    return json.loads((SERVERS / f'{name}.json').read_text())


def first_word(tool):
    return re.match(r'[^-_]*[-_]?', tool).group()


def sample_score():
    return scan('svelte-lint')['score']


def cards():
    lint = scan('svelte-lint')
    by_tool = {}
    for finding in lint['findings']:
        by_tool.setdefault(finding.get('tool'), []).append(finding)
    articles = []
    names = list(lint['tool_tokens'])[:MOST_CARDS]
    for i, name in enumerate(names):
        findings = by_tool.get(name, [])
        open_ = i == len(names) - 1
        left = first_word(name)
        right = name[len(left):]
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
            f'<span class="top"><span class="num">{i + 1:02} / {len(names):02}</span>'
            f'<span class="plus" aria-hidden="true">+</span></span>'
            f'<span class="name"><span>{esc(left)}</span><span>{esc(right)}</span></span>'
            f'<span class="tok"><b>{lint["tool_tokens"][name]:,}</b><span>tokens/turn</span></span>'
            f'<span class="dots" aria-hidden="true">{dots}</span>'
            f'</button>'
            f'<div class="fx" id="fx-{i}" role="region" aria-labelledby="card-{i}">'
            f'<h3>{f"{n} finding" + "s" * (n > 1) if n else "Nothing to fix"}</h3>{items}</div>'
            f'</article>'
        )
    return '\n        '.join(articles)


def cost_story():
    servers = json.loads((SERVERS / 'known.json').read_text())
    scans = [(scan(f'{s["key"]}-lint'), s['name']) for s in servers if 'key' in s]
    lint, name = max(scans, key=lambda pair: pair[0]['tokens'])
    tools = len(lint['tool_tokens'])
    return (
        f"{name}'s {tools} tool{'s' if tools != 1 else ''} add{'' if tools != 1 else 's'} "
        f'about {lint["tokens"]:,} tokens to every turn. mctop shows which tool costs the most.'
    )


def instructions_story():
    found = re.search(r'instructions are (\d+) chars', json.dumps(scan('microsoft-learn-clients')))
    if not found:
        return 'ChatGPT and Codex ask for what matters in the first 512 characters. mctop names each limit.'
    return (
        f'Microsoft Learn sends {int(found.group(1)):,} characters of instructions. '
        'ChatGPT and Codex ask for what matters in the first 512. mctop names each limit.'
    )


def problems():
    return [
        (
            'It calls the wrong tool',
            'gpt-5.4-mini got one Svelte task right 1 time in 20. mctop rewrote the description of svelte-autofixer, the tool it should have called. Then it got 20 in 20.',
            'mctop fix',
            '/docs/#fix',
        ),
        ('Your tools use up its memory', cost_story(), 'mctop lint', '/docs/#lint'),
        ('Your key instructions come too late', instructions_story(), 'mctop clients', '/docs/#clients'),
    ]


def why():
    rows = ''.join(
        f'<li><h3>{esc(title)}</h3><p>{esc(text)}</p><a href="{url}">{esc(cmd)}</a></li>'
        for title, text, cmd, url in problems()
    )
    return f'<ol class="why-list">{rows}</ol>'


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
        f'<div class="seg" role="tablist" aria-label="Install with">{tabs}</div>'
        f'<code><span class="p">$</span> <span data-inst-code>{esc(first)}</span></code>'
        f'<button class="copy" type="button" data-copy="{esc(first)}" aria-label="Copy the install command">Copy</button>'
        f'</div>'
    )


SAMPLES = {'lint': lint_sample, 'clients': clients_sample, 'auth': auth_sample, 'eval': eval_sample}


def demo():
    tabs = []
    panels = []
    for i, (key, label, cmd, src, note) in enumerate(DEMOS):
        on = i == 0
        tabs.append(
            f'<button type="button" role="tab" id="demo-{key}" aria-controls="panel-{key}" '
            f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}">{label}</button>'
        )
        body = run_text(src)
        panels.append(
            f'<div class="demo-panel" role="tabpanel" id="panel-{key}" '
            f'aria-labelledby="demo-{key}"{"" if on else " hidden"}>'
            f'<p class="demo-cmd">{esc(note)}</p>'
            f'{SAMPLES[key]() if key in SAMPLES else out("$ " + cmd + chr(10) + body, label + " output")}'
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


PLAIN = {
    'no-output-schema': ('Never say what comes back', 'The agent has to guess the shape of the answer from plain text.'),
    'no-annotations': ('Never say if they change things', 'The agent cannot tell a safe read from a write, so an app may ask you to approve both.'),
    'undocumented-params': ('Leave an input unexplained', 'The agent fills it in with a guess.'),
    'open-url': ('Accept any web address', 'A hidden instruction on a page could point the tool somewhere private.'),
    'no-size-control': ('Cannot limit how much comes back', 'One big answer can fill what the agent is able to hold.'),
    'heavy-tool': ('Take up too much room', 'Each one adds over 1,000 tokens to every turn, used or not.'),
}


def plain(rule):
    return PLAIN.get(rule, (rule.replace('-', ' ').capitalize(), ''))


def findings_board():
    rows = sorted(lint_rows(), key=lambda r: (-int(r['score']), r['name']))
    tiles = ''.join(
        f'<a class="score-tile {score_level(r["score"])}" href="/leaderboard/#ls-{r["key"]}">'
        f'{logo(r["url"], 32)}<b>{r["score"]}</b><span>{esc(r["name"])}</span>'
        f'<i>{len(r["findings"])} finding{"s" if len(r["findings"]) != 1 else ""}</i></a>'
        for r in rows
    )
    tools = sum(r['tools'] for r in rows)
    rules = Counter(f['rule'] for r in rows for f in r['findings'] if f.get('tool'))
    habits = ''.join(
        f'<li><b>{n}</b><h3>{esc(plain(rule)[0])}</h3><p>{plain(rule)[1]}</p><code>{esc(rule)}</code></li>'
        for rule, n in rules.most_common(4)
    )
    return (
        f'    <div class="score-grid">{tiles}</div>\n'
        f'    <h3 class="habits-h">What their {tools} tools get wrong most</h3>\n'
        f'    <ol class="habits">{habits}</ol>\n'
        f'    <a class="btn btn-ghost" href="/leaderboard/">See every server we scored</a>'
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
            f'aria-selected="{str(on).lower()}" tabindex="{0 if on else -1}">{logo(row["url"], 22)}{esc(label)}</button>'
        )
        findings = ''.join(
            f'<li><span class="sev {esc(f["severity"])}">{esc(f["severity"])}</span>'
            f'<b>{esc(f["rule"])}</b>'
            f'<span>{esc(f.get("tool") or "server")}: {esc(f["message"])}</span></li>'
            for f in row['findings'][:6]
        )
        extra = len(row['findings']) - 6
        total = len(row['findings'])
        more = f'<p class="s-more"><a href="/leaderboard/#ls-{key}">See all {total} findings</a></p>' if extra > 0 else ''
        host = row['url'].removeprefix('https://').rstrip('/')
        panels.append(
            f'<div class="seen-panel" role="tabpanel" id="seen-panel-{key}" '
            f'aria-labelledby="seen-{key}"{"" if on else " hidden"}>'
            f'<div class="seen-term">'
            f'<p class="s-top"><span>{esc(row["title"])}</span><span>{esc(host)}</span></p>'
            f'<p class="s-score"><b class="{score_level(row["score"])}">{row["score"]}</b>'
            f'<span>/100 · {row["tools"]} tool{"s" if row["tools"] != 1 else ""} · '
            f'about {row["tokens"]:,} tokens per agent turn</span></p>'
            f'<ul class="s-list">{findings}</ul>{more}'
            f'</div></div>'
        )
    return '\n        '.join(tabs), '\n        '.join(panels)


def lint_panel():
    url = 'https://mcp.svelte.dev/mcp'
    lint = scan('svelte-lint')
    return (
        f'<div class="job-panel job-score">{logo(url, 48)}<p><b>{lint["score"]}</b><span>out of 100</span></p>'
        f'<p>Its {len(lint["tool_tokens"])} tools add about {lint["tokens"]:,} tokens to every turn.</p>'
        '<a class="btn btn-ghost" href="#demo" data-show-tab="demo-lint">See the lint run</a></div>'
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
        'Opens the TUI.',
        '/docs/#explore',
        explorer,
    ),
    (
        'mctop lint',
        'See the tool list the way an agent reads it.',
        'Scores the tool list out of 100 and names a fix for each finding.',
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
        'test fails the build. eval reports the pass rate.',
        '/docs/#test',
        test_eval_panel,
    ),
]


def jobs():
    rows = []
    for i, (cmd, title, copy, href, panel) in enumerate(JOBS):
        flip = ' job-wide' if panel is explorer else ' job-flip' if i % 2 else ''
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
    tools = [x.split(None, 1) for x in lines if x.startswith('  ')]
    tabs = ''.join(
        f'<button type="button" role="tab" id="mcp-{name}" aria-controls="mcp-panel-{name}" '
        f'aria-selected="{str(i == 0).lower()}" tabindex="{0 if i == 0 else -1}">{esc(name)}</button>'
        for i, (name, _) in enumerate(tools)
    )
    panels = ''.join(
        f'<p class="mcp-does" role="tabpanel" id="mcp-panel-{name}" aria-labelledby="mcp-{name}"'
        f'{"" if i == 0 else " hidden"}>{esc(does)}</p>'
        for i, (name, does) in enumerate(tools)
    )
    return (
        f'    {copy_bar("claude mcp add mctop -- mctop mcp", "Copy the command that adds mctop to Claude Code")}\n'
        f'    <div class="mcp-tools" role="tablist" aria-label="mctop mcp tools">{tabs}</div>\n'
        f'    <div class="mcp-stage">{panels}</div>'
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
