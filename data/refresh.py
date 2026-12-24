import datetime
import gzip
import json
import pathlib
import re
import sys
from collections import Counter
from urllib.parse import parse_qsl, urlsplit

HERE = pathlib.Path(__file__).resolve().parent
COLUMNS = ['name', 'url', 'score', 'tools']
SOURCE = 'registry.modelcontextprotocol.io'
SMALLEST_SHARE = 0.8
SHORTEST_KEY = 16
UUID = re.compile(r'[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}', re.I)
SECRET_NAME = re.compile(r'key|token|secret|auth|password|credential|session|signature|^(code|pat|sig)$', re.I)


class Refused(Exception):
    pass


def looks_secret(text):
    return bool(UUID.search(text)) or any(
        len(word) >= SHORTEST_KEY and re.search(r'\d', word) and re.search(r'[a-z]', word, re.I)
        for word in re.split(r'[^A-Za-z0-9]', text)
    )


def may_hold_a_key(url):
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    return bool(
        parts.username
        or parts.password
        or parts.fragment
        or looks_secret(parts.hostname or '')
        or any(looks_secret(part) for part in parts.path.split('/'))
        or any(SECRET_NAME.search(name) or looks_secret(value) for name, value in query)
    )


def valid(row):
    if not (isinstance(row, list) and len(row) == len(COLUMNS)):
        return False
    name, url, score, tools = row
    return (
        isinstance(name, str)
        and isinstance(url, str)
        and url.startswith('https://')
        and (score is None or (type(score) is int and 0 <= score <= 100))
        and (tools is None or (type(tools) is int and tools >= 0))
    )


def shown_as_a_day(date):
    try:
        day = datetime.date.fromisoformat(date)
    except (TypeError, ValueError):
        return False
    return day.isoformat() == date and day <= datetime.date.today() + datetime.timedelta(days=1)


def publishable(fresh, current):
    if not shown_as_a_day(fresh['date']):
        raise Refused(f'the date is not a day up to now: {fresh["date"]!r}')
    if type(fresh['no_answer']) is not int or fresh['no_answer'] < 0:
        raise Refused(f'no_answer is {fresh["no_answer"]!r}')
    if fresh['columns'] != COLUMNS:
        raise Refused(f'the columns changed: {fresh["columns"]}')
    broken = [row for row in fresh['servers'] if not valid(row)]
    if broken:
        raise Refused(f'{len(broken)} broken rows')
    if fresh['date'] < current['date']:
        raise Refused(f'the scan is older ({fresh["date"]}) than the site ({current["date"]})')
    rows = [row for row in fresh['servers'] if not may_hold_a_key(row[1])]
    scored = sum(row[2] is not None for row in rows)
    if scored < SMALLEST_SHARE * current['scored']:
        raise Refused(f'only {scored} scored, the site has {current["scored"]}')
    return {
        'source': SOURCE,
        'date': fresh['date'],
        'checked': len(rows) + fresh['no_answer'],
        'scored': scored,
        'needs_sign_in': len(rows) - scored,
        'no_answer': fresh['no_answer'],
        'columns': COLUMNS,
        'servers': sorted(rows),
    }


def save(scan, folder):
    text = json.dumps(scan, separators=(',', ':'), ensure_ascii=False)
    (folder / 'registry-servers.json.gz').write_bytes(gzip.compress(text.encode(), mtime=0))
    seen = Counter(row[2] for row in scan['servers'] if row[2] is not None)
    scores = {
        'command': 'mctop lint',
        'source': SOURCE,
        'date': scan['date'],
        'servers': scan['scored'],
        'counts': [seen[score] for score in range(101)],
    }
    (folder / 'registry-scores.json').write_text(json.dumps(scores) + '\n')


def main(path, folder=HERE):
    fresh = json.loads(gzip.decompress(pathlib.Path(path).read_bytes()))
    current = json.loads(gzip.decompress((folder / 'registry-servers.json.gz').read_bytes()))
    scan = publishable(fresh, current)
    save(scan, folder)
    print(f'{scan["date"]}: {scan["scored"]:,} scored, {len(fresh["servers"]) - len(scan["servers"])} left out because the address may hold a key')


if __name__ == '__main__':
    try:
        main(sys.argv[1], *map(pathlib.Path, sys.argv[2:]))
    except Refused as reason:
        sys.exit(f'refused: {reason}')
