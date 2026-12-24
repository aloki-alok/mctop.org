import concurrent.futures
import datetime
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent

SERVERS = {row['key']: row['url'] for row in json.loads((HERE / 'known.json').read_text()) if 'key' in row}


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
    text_code, text, _ = run(['mctop', 'lint', url])
    clients_code, clients, _ = run(['mctop', 'clients', url, '--report', 'json'])
    if text_code not in (0, 1) or 'score ' not in text or clients_code not in (0, 1) or not clients.strip().startswith('{'):
        return key, 'kept the saved result: one of the three reads failed'
    (HERE / f'{key}-lint.json').write_text(out)
    (HERE / f'{key}-lint.txt').write_text(text)
    (HERE / f'{key}-clients.json').write_text(clients)
    return key, 'ok'


today = datetime.datetime.now(datetime.UTC).date().isoformat()
scanned = json.loads((HERE / 'scanned.json').read_text())
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    for key, result in pool.map(collect, SERVERS.items()):
        print(key, result, flush=True)
        if result == 'ok':
            scanned[key] = today
(HERE / 'scanned.json').write_text(json.dumps(scanned, indent=1) + '\n')
(HERE / 'urls.json').write_text(json.dumps(SERVERS, indent=1) + '\n')
