import json

import lintboard
import registry
from brands import logo
from docs import command_block
from shell import REPO, ROOT, esc

RESULTS = ROOT / 'leaderboard'
LB_TREE = f'{REPO}/blob/main/leaderboard'
SERVERS = [
    (
        'github',
        'GitHub',
        'https://github.com/github/github-mcp-server',
        'issues and pull requests in a throwaway repo, including writes',
    ),
    (
        'deepwiki',
        'DeepWiki',
        'https://docs.devin.ai/work-with-devin/deepwiki-mcp',
        'questions about public GitHub repositories',
    ),
    (
        'context7',
        'Context7',
        'https://github.com/upstash/context7',
        'current library documentation',
    ),
    (
        'mslearn',
        'Microsoft Learn',
        'https://learn.microsoft.com/en-us/training/support/mcp',
        'Microsoft and Azure documentation',
    ),
]
TARGETS = {
    'github': 'https://api.githubcopilot.com/mcp/',
    'deepwiki': 'https://mcp.deepwiki.com/mcp',
    'context7': 'https://mcp.context7.com/mcp',
    'mslearn': 'https://learn.microsoft.com/api/mcp',
}


def model_name(ref: str) -> str:
    return ref.removeprefix('openai:').split('/', 1)[-1]


def model_label(ref: str) -> str:
    name = model_name(ref)
    vendor, sep, rest = name.partition('-')
    if not sep:
        return esc(name)
    return (
        f'<span class="mn"><span class="mn-a">{esc(vendor)}</span>'
        f'<span class="mn-hy">-</span><span class="mn-b">{esc(rest)}</span></span>'
    )


def load():
    out = []
    for key, name, url, scope in SERVERS:
        f = RESULTS / f'{key}.json'
        if f.exists():
            out.append((key, name, url, scope, json.loads(f.read_text())))
    if not out:
        raise SystemExit(
            f'no leaderboard results in {RESULTS}: copy them from the mctop repo'
        )
    return out


def models(results):
    return list(dict.fromkeys(s['model'] for *_, r in results for s in r['stats']))


def totals(stats, model):
    rows = [s for s in stats if s['model'] == model]
    cost = sum((s.get('avg_cost_usd') or 0) * s['runs'] for s in rows)
    return sum(s['passes'] for s in rows), sum(s['runs'] for s in rows), cost


def level(passes, runs):
    rate = passes / runs
    if rate == 1:
        return 'p-full'
    if rate >= 0.9:
        return 'p-high'
    if rate >= 0.75:
        return 'p-mid'
    return 'p-low'


def heat(results: list[tuple], page: str = '') -> str:
    ms = models(results)
    cols = ''.join(f'<span role="columnheader">{model_label(m)}</span>' for m in ms)
    rows = []
    for key, name, _, _, r in results:
        label = f'{logo(TARGETS[key], 24)}<a href="{page}#{key}">{esc(name)}</a>'
        cells = ''.join(
            f'<span role="cell" class="{level(p, n)}">{p}/{n}</span>'
            for p, n, _ in (totals(r['stats'], m) for m in ms)
        )
        rows.append(
            f'      <div class="h-row" role="row"><span role="rowheader">{label}</span>{cells}</div>'
        )
    return (
        '    <div class="heat" role="table" aria-label="Runs passed by server and model">\n'
        f'      <div class="h-row h-cols" role="row"><span role="columnheader">server</span>{cols}</div>\n'
        + '\n'.join(rows)
        + '\n    </div>'
    )


def task_table(key: str, r: dict, ms: list[str]) -> str:
    by = {(s['task'], s['model']): s for s in r['stats']}
    head = ''.join(f'<th scope="col">{model_label(m)}</th>' for m in ms)
    body = []
    for task in dict.fromkeys(s['task'] for s in r['stats']):
        cells = []
        for m in ms:
            s = by.get((task, m))
            if not s:
                cells.append('<td>-</td>')
                continue
            cls = 'ok' if s['passes'] == s['runs'] else 'miss'
            cells.append(f'<td class="{cls}">{s["passes"]}/{s["runs"]}</td>')
        body.append(
            f'<tr><th scope="row"><a href="{LB_TREE}/{key}.yaml">{esc(task)}</a></th>{"".join(cells)}</tr>'
        )
    return (
        f'<div class="tasks-scroll"><table class="tasks"><thead><tr><th scope="col">task</th>{head}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>'
    )


def failures(r: dict) -> str:
    groups = {}
    for f in r['failures']:
        groups.setdefault((f['task'], f['model'], f['kind']), []).append(f)
    if not groups:
        return '<p class="all-pass">Every run passed.</p>'
    lines = []
    for (task, model, kind), fs in sorted(groups.items()):
        times = f' x{len(fs)}' if len(fs) > 1 else ''
        lines.append(
            f'<span class="ln"><span class="o-bad">FAIL</span> {esc(task)}  <span class="o-dim">{esc(model_name(model))}</span>  <span class="fail-kind">{esc(kind)}{times}</span></span>\n'
            f'<span class="ln">     {esc(fs[0]["detail"][:220])}</span>'
        )
    return f'<pre class="out fails" aria-label="Failed runs">{"\n".join(lines)}</pre>'


def server(key, name, url, scope, r, ms):
    p = sum(s['passes'] for s in r['stats'])
    n = sum(s['runs'] for s in r['stats'])
    return f'''  <section class="srv" id="{key}" aria-labelledby="{key}-title">
    <div class="srv-copy">
      <h2 id="{key}-title">{logo(TARGETS[key], 44)}{esc(name)}</h2>
      <p>Tasks: {esc(scope)}. {p} of {n} runs passed.</p>
      <a class="text-link" href="{url}">About this server</a>
    </div>
    <div class="srv-data">
      {task_table(key, r, ms)}
      {failures(r)}
    </div>
  </section>'''


def page(close):
    results = load()
    ms = models(results)
    first = results[0][4]
    runs = first['stats'][0]['runs']
    spent = sum(totals(r['stats'], m)[2] for *_, r in results for m in ms)
    return f'''  <section class="phero board-hero" aria-labelledby="hero-title">
    <h1 id="hero-title">How well do MCP servers work for agents?</h1>
    <p class="lede">{registry.intro()}</p>
  </section>

{registry.board(lintboard.section(), len(lintboard.NAMES))}

  <section class="phero board-hero board-agents" id="agents" aria-labelledby="agents-title">
    <h2 id="agents-title">Can an agent finish the job?</h2>
    <p class="lede">A score reads the tool list. This test goes further: a real model gets a real task and the server's tools, and we check what it did.</p>
{heat(results)}
    <p class="heat-note">A run passes only when the agent calls the right tools and gives the right answer. For a write, mctop then reads GitHub to check the change happened. {runs} runs per task and model, ${spent:.2f} in model cost.</p>
  </section>

{''.join(server(*res, ms) for res in results)}

  <section class="rerun" aria-labelledby="rerun-title">
    <div class="sec-head">
      <h2 id="rerun-title">Check your own server</h2>
      <p>Paste its address on <a href="/score/">the score page</a>, or run mctop yourself. A score is free and needs no key.</p>
    </div>
    {command_block('$ mctop lint https://your-server.com/mcp', 'Score a server')}
    <p class="rerun-note">To test it with a real model, <a href="/docs/#eval">write a task and run mctop eval</a>. That uses your own model key. The tasks behind the results above are <a href="{LB_TREE.replace('/blob/', '/tree/')}">on GitHub</a>.</p>
  </section>

{close}'''


def ran_on():
    days = sorted({r['ran_at'][:10] for *_, r in load()})
    if len(days) == 1:
        day = days[0]
        y, m, d = day.split('-')
        months = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
        return f'Agent runs on {int(d)} {months[int(m) - 1]} {y}.'
    return 'Agent run dates are in the leaderboard results. A run passes only when the agent calls the right tools and gives the right answer.'


def home_heat():
    return heat(load(), '/leaderboard/')
