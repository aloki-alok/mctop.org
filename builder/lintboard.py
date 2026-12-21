import json
from collections import Counter

from docs import out
from shell import REPO, ROOT, SITE, esc

RUNS = ROOT / 'data/servers'
JSON_PATH = '/leaderboard/lint-scores.json'

NAMES = {
    'microsoft-learn': 'Microsoft Learn',
    'context7': 'Context7',
    'cloudflare-docs': 'Cloudflare Docs',
    'kiwi': 'Kiwi.com flight search',
    'exa': 'Exa search',
    'aws-knowledge': 'AWS Knowledge',
    'mcp-docs': 'Model Context Protocol docs',
    'langchain-docs': 'LangChain docs',
    'fastmcp-docs': 'FastMCP docs',
    'openai-docs': 'OpenAI docs',
    'deepwiki': 'DeepWiki',
    'huggingface': 'Hugging Face',
    'grep-app': 'Grep by Vercel',
    'gitmcp-mctop': 'GitMCP',
    'coingecko': 'CoinGecko',
    'manifold': 'Manifold Markets',
    'jina': 'Jina AI',
    'astro': 'Astro Docs',
    'svelte': 'Svelte',
}


def load():
    urls = json.loads((RUNS / 'urls.json').read_text())
    rows = []
    for key, name in NAMES.items():
        lint = json.loads((RUNS / f'{key}-lint.json').read_text())
        clients = json.loads((RUNS / f'{key}-clients.json').read_text())
        rows.append(
            {
                'key': key,
                'name': name,
                'url': urls[key],
                'score': lint['score'],
                'tokens': lint['tokens'],
                'findings': lint['findings'],
                'tools': clients['tools'],
                'text': (RUNS / f'{key}-lint.txt').read_text(),
                'limits': [c for c in clients['clients'] if c['status'] == 'limit'],
            }
        )
    return sorted(rows, key=lambda r: (-int(r['score']), str(r['name'])))


def summary(rows):
    rules = Counter(f['rule'] for r in rows for f in r['findings'])
    rule, n = rules.most_common(1)[0]
    on = sum(any(f['rule'] == rule for f in r['findings']) for r in rows)
    short = [
        r
        for r in rows
        if any(
            c['client'] == 'Codex'
            and any(b['message'].startswith('instructions are') for b in c['breaks'])
            for c in r['limits']
        )
    ]
    return (
        f'The most common finding is <code>{rule}</code>, on {n} tools across {on} of {len(rows)} servers. '
        f'{len(short)} of {len(rows)} servers send instructions longer than the 512 characters Codex and ChatGPT read.'
    )


def host(url):
    return url.removeprefix('https://').rstrip('/')


def score_level(score):
    n = int(score)
    if n >= 97:
        return 'p-full'
    if n >= 93:
        return 'p-high'
    if n >= 89:
        return 'p-mid'
    return 'p-low'


def row(r):
    sev = Counter(f['severity'] for f in r['findings'])
    found = ', '.join(
        f'{n} {s}' for s, n in sorted(sev.items(), key=lambda x: x[0] != 'medium')
    )
    cut = ', '.join(c['client'] for c in r['limits']) or 'none'
    limits = ''.join(
        f'<li><b>{esc(c["client"])}</b>: {esc(b["message"])}</li>'
        for c in r['limits']
        for b in c['breaks']
    )
    limit_list = f'<ul class="ls-limits">{limits}</ul>' if limits else ''
    heat = score_level(r['score'])
    return f"""      <details class="ls-row" id="ls-{r['key']}">
        <summary>
          <span class="ls-name"><b>{esc(r['name'])}</b><span>{esc(host(r['url']))}</span></span>
          <span class="ls-score {heat}" aria-label="score {r['score']}">{r['score']}</span>
          <span class="ls-num"><span class="ls-k">tools</span> {r['tools']}</span>
          <span class="ls-num"><span class="ls-k">tokens per turn</span> {r['tokens']:,}</span>
          <span class="ls-num"><span class="ls-k">findings</span> {found}</span>
          <span class="ls-cut"><span class="ls-k">cut short in</span> {cut}</span>
        </summary>
        <div class="ls-body">{out('$ mctop lint ' + r['url'] + chr(10) + r['text'], 'Lint output for ' + r['name'])}{limit_list}</div>
      </details>"""


def section():
    rows = load()
    head = (
        '<div class="ls-head" aria-hidden="true"><span>server</span><span>score</span><span>tools</span>'
        '<span>tokens per turn</span><span>findings</span><span>cut short in</span></div>'
    )
    return f"""  <section class="lint-scores" id="lint-scores" aria-labelledby="ls-title">
    <div class="sec-head">
      <h2 id="ls-title">How {len(rows)} public servers score on lint.</h2>
      <p>{summary(rows)} Open a row for every finding and its fix, or <a href="{JSON_PATH}">get the data as JSON</a>.</p>
    </div>
    <div class="ls-table">
      {head}
{chr(10).join(row(r) for r in rows)}
    </div>
  </section>"""


def json_export():
    servers = [
        {
            'name': r['name'],
            'url': r['url'],
            'score': r['score'],
            'tools': r['tools'],
            'tokens_per_turn': r['tokens'],
            'findings': r['findings'],
            'clients_cut_short': [
                {'client': c['client'], 'message': b['message']}
                for c in r['limits']
                for b in c['breaks']
            ],
        }
        for r in load()
    ]
    return json.dumps({'command': 'mctop lint', 'servers': servers}, indent=1) + '\n'


def dataset_jsonld():
    return {
        '@type': 'Dataset',
        '@id': f'{SITE}/leaderboard/#lint-scores',
        'name': 'Lint scores of public MCP servers',
        'description': f'mctop lint scores, tool counts, token cost per agent turn and findings for {len(NAMES)} public MCP servers, '
        'plus agent pass rates on the GitHub, DeepWiki and Microsoft Learn servers.',
        'url': f'{SITE}/leaderboard/',
        'creator': {'@id': 'https://alokranjan.me/#person'},
        'license': f'{REPO}/blob/main/LICENSE',
        'isAccessibleForFree': True,
        'keywords': [
            'MCP',
            'Model Context Protocol',
            'MCP server',
            'AI agents',
            'tool use',
        ],
        'variableMeasured': [
            'lint score',
            'tools',
            'tokens per agent turn',
            'findings',
            'agent pass rate',
        ],
        'distribution': {
            '@type': 'DataDownload',
            'encodingFormat': 'application/json',
            'contentUrl': f'{SITE}{JSON_PATH}',
        },
    }
