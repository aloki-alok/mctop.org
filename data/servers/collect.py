import concurrent.futures
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent

SERVERS = {
    'astro': 'https://mcp.docs.astro.build/mcp',
    'aws-knowledge': 'https://knowledge-mcp.global.api.aws',
    'cloudflare-docs': 'https://docs.mcp.cloudflare.com/mcp',
    'coingecko': 'https://mcp.api.coingecko.com/mcp',
    'context7': 'https://mcp.context7.com/mcp',
    'deepwiki': 'https://mcp.deepwiki.com/mcp',
    'exa': 'https://mcp.exa.ai/mcp',
    'fastmcp-docs': 'https://gofastmcp.com/mcp',
    'gitmcp-mctop': 'https://gitmcp.io/aloki-alok/mctop',
    'grep-app': 'https://mcp.grep.app',
    'huggingface': 'https://huggingface.co/mcp',
    'jina': 'https://mcp.jina.ai/sse',
    'kiwi': 'https://mcp.kiwi.com',
    'langchain-docs': 'https://docs.langchain.com/mcp',
    'manifold': 'https://api.manifold.markets/v0/mcp',
    'mcp-docs': 'https://modelcontextprotocol.io/mcp',
    'microsoft-learn': 'https://learn.microsoft.com/api/mcp',
    'openai-docs': 'https://developers.openai.com/mcp',
    'svelte': 'https://mcp.svelte.dev/mcp',
}


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, '', 'timeout'


def collect(item):
    key, url = item
    code, out, err = run(['mctop', 'lint', url, '--report', 'json'])
    if code not in (0, 1) or not out.strip().startswith('{'):
        return key, f'lint failed ({code}): {(err or out).strip()[:160]}'
    (HERE / f'{key}-lint.json').write_text(out)
    _, text, _ = run(['mctop', 'lint', url])
    (HERE / f'{key}-lint.txt').write_text(text)
    _, out, _ = run(['mctop', 'clients', url, '--report', 'json'])
    if out.strip().startswith('{'):
        (HERE / f'{key}-clients.json').write_text(out)
    return key, 'ok'


with concurrent.futures.ThreadPoolExecutor(8) as pool:
    for key, result in pool.map(collect, SERVERS.items()):
        print(key, result, flush=True)
(HERE / 'urls.json').write_text(json.dumps(SERVERS, indent=1))
