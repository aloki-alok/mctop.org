import html
import re

from brands import logo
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
    (re.compile(r'^([a-z][a-z0-9]*[-_][\w-]*)$'), r'<span class="o-tool">\1</span>'),
    (re.compile(r'^(#.*)$'), r'<span class="o-dim">\1</span>'),
    (re.compile(r'^(\s*-?\s*)([a-z_]+)(:)(?!//)'), r'\1<span class="o-key">\2</span>\3'),
]


def tone(line: str) -> str:
    line = html.escape(line, quote=False)
    for pattern, repl in TONES:
        line, n = pattern.subn(repl, line)
        if n:
            break
    return line


def tidy_lint(text: str) -> str:
    if not re.search(r'^\s+(low|medium|high)\s', text, re.M):
        return text
    return re.sub(r'^(\s+(?:low|medium|high)\s.*|\s+fix:.*)$', lambda m: re.sub(r' {3,}', '  ', m[1]), text, flags=re.M)


def pre(text: str, label: str) -> str:
    lines = '\n'.join(
        f'<span class="ln">{tone(x)}</span>' for x in tidy_lint(text.strip('\n')).split('\n')
    )
    aria = f' aria-label="{esc(label)}"' if label else ''
    return f'<pre class="out" tabindex="0" role="region"{aria}>{lines}</pre>'


def command_logo(cmd: str) -> str:
    target = re.search(r'https://\S+', cmd)
    if target:
        return logo(target[0], 24)
    return logo('https://mcp.svelte.dev', 24) if 'svelte.yaml' in cmd else ''


def command_block(chunk: str, label: str, short: str = '') -> str:
    cmd, _, body = chunk.removeprefix('$ ').partition('\n')
    output = pre(short or body, label) if body.strip() else ''
    if short:
        count = len(body.strip('\n').split('\n'))
        output += f'<details class="whole"><summary>Show all {count} lines</summary>{pre(body, label + ", in full")}</details>'
    return (
        '<div class="code" data-install>'
        f'<div class="code-top">{command_logo(cmd)}<span class="ps" aria-hidden="true">$</span>'
        f'<code data-inst-code>{esc(cmd)}</code>'
        f'<button class="code-copy" type="button" data-copy="{esc(cmd)}" aria-label="Copy this command">Copy</button></div>'
        f'{output}</div>'
    )


def out(text: str, label: str = '') -> str:
    text = text.strip('\n')
    if not text.startswith('$ '):
        return f'<div class="code">{pre(text, label)}</div>'
    blocks = [command_block(c, label) for c in re.split(r'\n(?=\$ )', text)]
    return blocks[0] if len(blocks) == 1 else f'<div class="code-set">{"".join(blocks)}</div>'


def groups(body: str) -> list[list[str]]:
    found = []
    for line in body.strip('\n').split('\n'):
        if found and re.match(r'^\s+(fix:|transcript:)|^ {10,}', line):
            found[-1].append(line)
        else:
            found.append([line])
    return found


def sample(text: str, label: str, keep) -> str:
    chunk = text.strip('\n')
    body = chunk.partition('\n')[2]
    short = '\n'.join(line for group in groups(body) if keep(group[0]) for line in group if 'transcript:' not in line)
    return command_block(chunk, label, short)


def lint_sample():
    whole = '$ mctop lint https://mcp.svelte.dev/mcp\n' + (RUNS.parent / 'servers/svelte-lint.txt').read_text().strip('\n')
    return command_block(whole, 'Lint output', lint_out().partition('\n')[2])


def clients_sample():
    return sample(clients_out(), 'Clients output', lambda line: re.match(r'^\S|\s+(works|limit)\s', line))


def auth_sample():
    return sample(auth_out(), 'Auth output', lambda line: re.match(r'^\S|\s+(fail)\s|\s+pass\s+(resource-match|pkce|https)\s', line))


def eval_sample():
    failed = iter([True])
    return sample(eval_out(), 'Eval output', lambda line: next(failed, False) if 'FAIL' in line else not re.search(r'run \d+/\d+$', line))


def more(title, *body):
    return f'<details class="extra"><summary>{title}</summary><div>{"".join(body)}</div></details>'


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
    lines = (RUNS.parent / 'servers/svelte-lint.txt').read_text().split('\n')
    last_tool = max((i for i, line in enumerate(lines) if re.match(r'[\w.-]+$', line)), default=len(lines))
    keep = lines[0:3] + lines[last_tool:]
    return '$ mctop lint https://mcp.svelte.dev/mcp\n' + '\n'.join(keep)


def clients_out():
    return (
        '$ mctop clients https://learn.microsoft.com/api/mcp\n'
        + (RUNS / 'clients-mslearn.txt').read_text().rstrip('\n')
    )


def auth_out():
    return (
        '$ mctop auth https://api.githubcopilot.com/mcp/\n'
        + (RUNS / 'auth-github.txt').read_text().rstrip('\n')
    )


def eval_out():
    return (
        '$ mctop eval svelte.yaml --model openai:openai/gpt-5.4-mini\n'
        + (RUNS / 'eval-svelte.txt').read_text().rstrip('\n')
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
        'macOS and Linux, Intel and ARM. Windows builds are on '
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
        'Scores the tool list out of 100. Each finding names a fix. No API key.',
        lint_sample(),
        more(
            'What lint checks, and how to use it in CI',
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
                    '<a href="/leaderboard/#lint-scores">See how public servers score</a>.',
                ]
            ),
        ),
    )


def clients_section():
    return section(
        'clients',
        'mctop clients &lt;target&gt;',
        'See which clients will cut it short.',
        'Checks a server against the limits each client publishes.',
        clients_sample(),
        more(
            'What each result means',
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
        ),
    )


def auth_section():
    return section(
        'auth',
        'mctop auth &lt;url&gt;',
        'See whether clients can sign in.',
        'Reads sign-in metadata. Does not register a client or sign in.',
        auth_sample(),
        more(
            'What each result means',
            terms(
                [
                    ('pass', 'A client finds what it needs.'),
                    ('warn', 'Sign-in works, but a client loses something, such as refresh tokens or the issuer check.'),
                    ('fail', 'A client cannot sign in on its own. auth exits 1, so it can gate CI.'),
                ]
            ),
        ),
    )


def eval_section():
    return section(
        'eval',
        'mctop eval &lt;tasks.yaml&gt;',
        'Measure how often an agent gets it right.',
        'Runs a model several times per task and reports the pass rate with a 95% range.',
        '<p class="sub">Write what you want an agent to do</p>' + out(TASKS_YAML, 'Tasks file'),
        '<p class="sub">Run it against a real model</p>' + eval_sample(),
        more(
            'Models, baselines and stress runs',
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
        ),
    )


def fix_section():
    return section(
        'fix',
        'mctop fix &lt;tasks.yaml&gt;',
        'Rewrite the descriptions agents trip on.',
        'Rewrites descriptions, reruns the tasks, and keeps the change only when the pass rate rises.',
        out(fix_out(), 'Fix output'),
        more(
            'Choose the model, or bring your own patch',
            facts(
                [
                    '<code>--proposer</code> picks the model that writes the patch. <code>--patch</code> measures a patch you wrote.',
                    "A patch is rejected when any task gets worse, or when a description gives away a task's answer.",
                    "fix never changes the server. Apply an accepted patch to your server's code.",
                ]
            ),
        ),
    )


def test_section():
    return section(
        'test',
        'mctop test &lt;spec.yaml&gt;',
        'Fail the build when the server drifts.',
        'Exits 0 on pass and 1 on fail.',
        spec_and_run(),
        more(
            'What test checks',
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
        ),
        '<p class="sub">In GitHub Actions</p>' + out(CI_YAML, 'GitHub Actions steps'),
    )


def explore_section():
    return section(
        'explore',
        'mctop &lt;target&gt;',
        'Open any server and try its tools.',
        'Pick a tool and call it.',
        frame(explorer(), 'frame-xp').strip(),
        keys_inline(),
    )


def call_section():
    return section(
        'call',
        'mctop call &lt;target&gt; &lt;tool&gt;',
        'Get the answer without opening the client.',
        'ls lists what a server offers. call runs one tool and prints the result on stdout, ready to pipe into jq.',
        out(call_out(), 'ls and call output'),
        more(
            'Arguments, errors and headers',
            facts(
                [
                    'Arguments are <code>key=value</code> pairs. Values that look like JSON keep their type. '
                    "Pass a whole object with <code>--json '{...}'</code>.",
                    'call exits 1 when the tool returns an error, so <code>set -e</code> and <code>&amp;&amp;</code> work.',
                    'Pass headers with <code>-H "Name: value"</code>. For OAuth servers, run <code>mctop login &lt;url&gt;</code> once.',
                ]
            ),
        ),
    )


def agents_section():
    return section(
        'agents',
        'mctop mcp',
        'Let your agent run the checks.',
        'Serves the checks as MCP tools.',
        out(agents_out(), 'Adding mctop to Claude Code'),
        more(
            'Before you connect it',
            facts(
                [
                    'eval and fix call a model, so they need its API key in the environment of <code>mctop mcp</code>.',
                    'The tools run whatever target the agent names. Approve each call in your client.',
                ]
            ),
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
        '    <h1 id="hero-title">Every mctop command, with real output.</h1>\n'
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
