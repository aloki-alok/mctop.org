import html
import re

from pages import KEYS, TARGET, explorer, frame
from shell import REPO, ROOT, esc, install

RUNS = ROOT / 'data/runs'
README = f'{REPO}#readme'

TONES = [
    (re.compile(r'^(\s*)(medium|high)(\s)'), r'\1<span class="o-warn">\2</span>\3'),
    (re.compile(r'^(\s*)(low)(\s)'), r'\1<span class="o-dim">\2</span>\3'),
    (re.compile(r'^(\s*)(works)(\s)'), r'\1<span class="o-ok">\2</span>\3'),
    (re.compile(r'^(\s*)(limit)(\s)'), r'\1<span class="o-bad">\2</span>\3'),
    (re.compile(r'^(\s*)(unknown)(\s)'), r'\1<span class="o-dim">\2</span>\3'),
    (re.compile(r'^(\s*)(FAIL)(\s)'), r'\1<span class="o-bad">\2</span>\3'),
    (re.compile(r'^(\s*)(PASS)(\s)'), r'\1<span class="o-ok">\2</span>\3'),
    (re.compile(r'^(accepted)(:)'), r'<span class="o-ok">\1</span>\2'),
    (re.compile(r'^(\s+)(fix: .*)$'), r'\1<span class="o-dim">\2</span>'),
    (re.compile(r'^(\$ )(.*)$'), r'<span class="o-dim">\1</span><b>\2</b>'),
    (re.compile(r'^(#.*)$'), r'<span class="o-dim">\1</span>'),
    (re.compile(r'^(\s*-?\s*)([a-z_]+)(:)'), r'\1<span class="o-key">\2</span>\3'),
]


def tone(line):
    line = html.escape(line, quote=False)
    for pattern, repl in TONES:
        line, n = pattern.subn(repl, line)
        if n:
            break
    return line


def out(text, label=None):
    lines = ''.join(
        f'<span class="ln">{tone(x)}</span>' for x in text.strip('\n').split('\n')
    )
    aria = f' aria-label="{esc(label)}"' if label else ''
    return f'<pre class="out"{aria}>{lines}</pre>'


def run(name, start=0, stop=None):
    return '\n'.join((RUNS / name).read_text().rstrip('\n').split('\n')[start:stop])


def facts(items):
    return '<ul class="facts">' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>'


def terms(items):
    rows = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in items)
    return f'<dl class="terms">{rows}</dl>'


def section(key, cmd, title, intro, *body):
    line = f'<p class="cmd"><span>$</span> {cmd}</p>' if cmd else ''
    return (
        f'  <section class="doc" id="{key}" aria-labelledby="{key}-title">\n'
        f'    {line}<h2 id="{key}-title">{title}</h2>\n'
        f'    <p class="intro">{intro}</p>\n'
        + ''.join(f'    {b}\n' for b in body)
        + '  </section>'
    )


SECTIONS = [
    ('install', 'Install'),
    ('lint', 'Lint'),
    ('clients', 'Clients'),
    ('auth', 'Auth'),
    ('eval', 'Eval'),
    ('fix', 'Fix'),
    ('test', 'Test'),
    ('explore', 'Explore'),
    ('call', 'Call'),
    ('agents', 'For agents'),
    ('more', 'More commands'),
]


def lint_out():
    lines = (RUNS / 'lint-svelte.txt').read_text().split('\n')
    keep = lines[0:3] + lines[lines.index('svelte-autofixer') :]
    return '$ mctop lint https://mcp.svelte.dev/mcp\n' + '\n'.join(keep)


def clients_out():
    lines = (RUNS / 'clients-mslearn.txt').read_text().split('\n')
    return '$ mctop clients https://learn.microsoft.com/api/mcp\n' + '\n'.join(
        lines[0:5] + ['  ...'] + lines[8:14] + ['  ...']
    )


def auth_out():
    lines = (RUNS / 'auth-github.txt').read_text().rstrip('\n').split('\n')
    keep = [x for i, x in enumerate(lines) if i < 3 or ' fail ' in x or (i and ' fail ' in lines[i - 1])]
    return '$ mctop auth https://api.githubcopilot.com/mcp/\n' + '\n'.join(keep[:3] + ['  ...'] + keep[3:])


def eval_out():
    lines = (RUNS / 'eval-svelte.txt').read_text().split('\n')
    table = [
        x
        for x in lines
        if x.startswith(('task ', 'playground-share  openai', 'autofix-check  openai'))
        and 'run ' not in x
    ]
    fails = [x for x in lines if x.strip().startswith('FAIL')]
    return (
        '$ mctop eval svelte.yaml --model openai:openai/gpt-5.4-mini\n'
        + '\n'.join(table)
        + '\n'
        + '\n'.join([fails[0], fails[2], '  ...'])
    )


def fix_out():
    lines = (RUNS / 'fix-svelte.txt').read_text().split('\n')
    start = next(i for i, x in enumerate(lines) if x.startswith('before'))
    return (
        '$ mctop fix svelte.yaml --model openai:openai/gpt-5.4-mini --runs 20\n'
        + '\n'.join(x for x in lines[start:] if x != 'exit 0')
    )


TASKS_YAML = """server:
  url: "https://mcp.svelte.dev/mcp"
runs: 5
tasks:
  - name: autofix-check
    prompt: "Check this Svelte 5 component for problems before I ship it"
    expect:
      tools: [svelte-autofixer]"""

CI_YAML = """- run: curl -fsSL https://mctop.org/install | MCTOP_INSTALL_DIR="$HOME/.local/bin" sh
- run: echo "$HOME/.local/bin" >> "$GITHUB_PATH"
- run: mctop test spec.yaml --report json"""

MORE = [
    (
        'mctop login &lt;url&gt;',
        'Log in to an OAuth server once. The token is cached per host. <code>mctop logout</code> forgets it.',
    ),
    (
        'mctop record &lt;target&gt;',
        'Browse a server and save each call you make as a spec step (<code>-o spec.yaml</code>).',
    ),
    (
        'mctop tasks &lt;session.jsonl&gt;',
        'Turn a Claude Code session into eval tasks.',
    ),
    (
        'mctop guard &lt;target&gt;',
        'Put a proxy in front of a server, with a spend budget, dry runs and once-only writes.',
    ),
    ('mctop gen &lt;openapi.yaml&gt;', 'Serve an OpenAPI spec as an MCP server.'),
    (
        'mctop wait &lt;target&gt;',
        'Add a <code>wait_for_event</code> tool that wakes on a webhook or a server change.',
    ),
    ('mctop upgrade', 'Update mctop to the latest release, however you installed it.'),
]


def spec_and_run():
    spec = '# time.yaml\n' + (RUNS / 'test-spec-time.yaml').read_text().strip('\n')
    result = (
        '$ mctop test time.yaml\n'
        + (RUNS / 'test-time.txt').read_text().rstrip('\n')
        + '\nexit 0'
    )
    return f'<div class="pair">{out(spec, "Spec file")}{out(result, "Test run")}</div>'


def call_out():
    ls = (RUNS / 'ls-time.txt').read_text().rstrip('\n')
    call = (RUNS / 'call-time.txt').read_text().rstrip('\n')
    return (
        f'$ mctop ls "{TARGET}"\n{ls}\n\n'
        f'$ mctop call "{TARGET}" get_current_time timezone=UTC\n{call}\n\n'
        f'$ mctop call "{TARGET}" get_current_time timezone=UTC | jq -r .datetime\n'
        '2026-12-12T00:31:26+00:00'
    )


def agents_out():
    lines = (RUNS / 'ls-mctop-mcp.txt').read_text().split('\n')
    tools = [x.split()[0] for x in lines if x.startswith('  ')]
    return '$ claude mcp add mctop -- mctop mcp\n\ntools  ' + '  '.join(tools)


def keys_inline():
    return (
        '<dl class="keys-inline">'
        + ''.join(
            f'<div><dt><kbd>{esc(k)}</kbd></dt><dd>{esc(d)}</dd></div>' for k, d in KEYS
        )
        + '</dl>'
    )


def toc():
    items = ''.join(f'<li><a href="#{k}">{n}</a></li>' for k, n in SECTIONS)
    return f'<nav class="toc" aria-label="On this page"><ul>{items}</ul></nav>'


def install_section():
    return section(
        'install',
        None,
        'Install it in one line.',
        'One static binary for macOS and Linux, on Intel and ARM. Windows builds are on '
        f'<a href="{REPO}/releases/latest">the releases page</a>.',
        install(),
        facts(
            [
                'The installer checks the archive against the published SHA-256 checksums, and stops on a mismatch. '
                'Read it first at <a href="/install">mctop.org/install</a>.',
                'It installs to <code>/usr/local/bin</code>, or <code>~/.local/bin</code> when that is not writable. '
                'Set <code>MCTOP_INSTALL_DIR</code> to choose.',
                '<code>mctop upgrade</code> updates it in place, however you installed it.',
            ]
        ),
    )


def lint_section():
    return section(
        'lint',
        'mctop lint &lt;target&gt;',
        'Score the tools the way an agent reads them.',
        'lint reads the tool list and scores it out of 100. Each finding names its tool and a fix. '
        'It needs no model and no API key.',
        out(lint_out(), 'Lint output'),
        facts(
            [
                'It flags short or missing descriptions, undocumented parameters, a missing <code>outputSchema</code> or annotations, '
                'and tools that cost over 1,000 tokens on every agent turn.',
                'It flags read tools with no way to choose how much comes back, duplicate or overlapping tools, '
                'and a tool list over 10,000 tokens.',
                'It flags an old protocol version, invalid JSON Schema, injection phrases, hidden Unicode, leaked keys, '
                'and free-form command, code and URL parameters.',
                '<code>--min-score N</code> exits 1 below N, so lint can gate CI. '
                '<code>--report json</code> prints the report as JSON.',
                '<a href="/leaderboard/#lint-scores">See how 19 public servers score</a>.',
            ]
        ),
    )


def clients_section():
    return section(
        'clients',
        'mctop clients &lt;target&gt;',
        'See which clients will cut it short.',
        'Each MCP client has its own limits on tool counts, names, descriptions, instructions and transports. '
        'clients checks a server against the limits each client publishes.',
        out(clients_out(), 'Clients output'),
        terms(
            [
                (
                    'works',
                    'Every limit the client publishes is known, and the server passes all of them.',
                ),
                (
                    'limit',
                    'The server breaks a published limit. The line names the limit and the fix.',
                ),
                (
                    'unknown',
                    'The client publishes no limit for that area. Unknown is never a pass.',
                ),
            ]
        ),
    )


def auth_section():
    return section(
        'auth',
        'mctop auth &lt;url&gt;',
        'See whether clients can sign in.',
        'auth reads a server\'s sign-in metadata the way a client does: '
        'registration, PKCE, HTTPS, refresh tokens and the issuer check. '
        'It ends with whether claude.ai can sign in on its own. It never registers a client or signs in.',
        out(auth_out(), 'Auth output'),
        terms(
            [
                ('pass', 'A client finds what it needs.'),
                ('warn', 'Sign-in works, but a client loses something, such as refresh tokens or the issuer check.'),
                ('fail', 'A client cannot sign in on its own. auth exits 1, so it can gate CI.'),
            ]
        ),
    )


def eval_section():
    return section(
        'eval',
        'mctop eval &lt;tasks.yaml&gt;',
        'Measure how often an agent gets it right.',
        'Write tasks in plain language and say what success looks like. eval runs a real model against your server '
        'several times per task, and reports the pass rate with a 95% range.',
        out(TASKS_YAML, 'Tasks file'),
        out(eval_out(), 'Eval output'),
        facts(
            [
                'Each failed run names the step it broke at and why: wrong tool, tool error, gave up, wrong answer, '
                'claimed success or step limit.',
                'Use <code>openai:&lt;model&gt;</code> with any OpenAI-compatible API, such as OpenRouter, Ollama or llama.cpp, '
                'or <code>anthropic:&lt;model&gt;</code>. Pass <code>--model</code> more than once to compare.',
                'Save a baseline with <code>--save-baseline</code>, and <code>--baseline</code> exits 1 when a task gets worse.',
                '<code>--chaos</code> reruns each task with timeouts, rate limits, duplicate calls, and partial or slow results.',
            ]
        ),
    )


def fix_section():
    return section(
        'fix',
        'mctop fix &lt;tasks.yaml&gt;',
        'Rewrite the descriptions agents trip on.',
        'fix proposes new tool names and descriptions from the failures, reruns the same tasks with them, '
        'and keeps the change only when the pass rate rises clear of the run-to-run spread.',
        out(fix_out(), 'Fix output'),
        facts(
            [
                '<code>--proposer</code> picks the model that writes the patch. <code>--patch</code> measures a patch you wrote.',
                "A patch is rejected when any task gets worse, or when a description gives away a task's answer.",
                "fix never changes the server. Apply an accepted patch to your server's code.",
            ]
        ),
    )


def test_section():
    return section(
        'test',
        'mctop test &lt;spec.yaml&gt;',
        'Fail the build when the server drifts.',
        'Write down the tools a server must have and how its calls must behave. '
        'test exits 0 on pass and 1 on fail, so a renamed tool fails the build instead of an agent.',
        spec_and_run(),
        terms(
            [
                (
                    'bad arguments',
                    'A read-only tool called with a required argument missing must return a tool error.',
                ),
                (
                    'stable list',
                    'A second connection must list the same tools, in the same order.',
                ),
                (
                    'resource links',
                    'Every <code>resource_link</code> in a reply must open with <code>resources/read</code>.',
                ),
                (
                    'origin',
                    'A local HTTP server must refuse a request from a foreign origin.',
                ),
            ]
        ),
        facts(
            [
                'Unknown keys are errors, so a typo never passes in silence. Pin a schema, and the report names the field that changed.',
                'A reply that cuts text short, or runs past 10,000 tokens, fails the call.',
                '<code>mctop record &lt;target&gt; -o spec.yaml</code> writes a spec from the calls you make in the client.',
            ]
        ),
        '<p class="sub">In GitHub Actions</p>' + out(CI_YAML, 'GitHub Actions steps'),
    )


def explore_section():
    return section(
        'explore',
        'mctop &lt;target&gt;',
        'Open any server and try its tools.',
        "Browse a server's tools, resources and prompts, fill in a tool's arguments, run it, "
        'and read the result as fields and tables. Try it here: pick a tool and call it.',
        frame('/img/lint.jpg', explorer(), 'frame-xp').strip(),
        keys_inline(),
    )


def call_section():
    return section(
        'call',
        'mctop call &lt;target&gt; &lt;tool&gt;',
        'Get the answer without opening the client.',
        'ls lists what a server offers. call runs one tool and prints the result on stdout, ready to pipe into jq.',
        out(call_out(), 'ls and call output'),
        facts(
            [
                'Arguments are <code>key=value</code> pairs. Values that look like JSON keep their type. '
                "Pass a whole object with <code>--json '{...}'</code>.",
                'call exits 1 when the tool returns an error, so <code>set -e</code> and <code>&amp;&amp;</code> work.',
                'Pass headers with <code>-H "Name: value"</code>. For OAuth servers, run <code>mctop login &lt;url&gt;</code> once.',
            ]
        ),
    )


def agents_section():
    return section(
        'agents',
        'mctop mcp',
        'Let your agent run the checks.',
        'mctop mcp serves its checks as MCP tools, so a coding agent can inspect, lint, call, test, '
        'eval and fix the server it is building.',
        out(agents_out(), 'Adding mctop to Claude Code'),
        facts(
            [
                'eval and fix call a model, so they need its API key in the environment of <code>mctop mcp</code>.',
                'The tools run whatever target the agent names. Approve each call in your client.',
            ]
        ),
    )


def more_section():
    return section(
        'more',
        None,
        'More commands.',
        f'Each one has its own section in <a href="{README}">the README</a>.',
        terms(MORE),
    )


BUILDERS = [
    install_section,
    lint_section,
    clients_section,
    auth_section,
    eval_section,
    fix_section,
    test_section,
    explore_section,
    call_section,
    agents_section,
    more_section,
]


def docs(close):
    hero = (
        '  <section class="phero docs-hero" aria-labelledby="hero-title">\n'
        '    <h1 id="hero-title" class="reveal">Every mctop command, with real output.</h1>\n'
        '    <p class="lede reveal">Install it, then lint, check, measure, fix and test any MCP server from your shell.</p>\n'
        '  </section>'
    )
    body = '\n'.join(build() for build in BUILDERS)
    return '\n'.join(
        [
            hero,
            f'  <div class="docs">{toc()}<div class="docs-body">\n{body}\n  </div></div>',
            close,
        ]
    )
