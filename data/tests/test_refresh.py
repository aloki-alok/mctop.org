import gzip
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import refresh

COLUMNS = ['name', 'url', 'score', 'tools']


def scan(scored=100, date='2026-12-24', extra=()):
    rows = [[f's{n}', f'https://s{n}.example/mcp', 90, 3] for n in range(scored)] + list(extra)
    return {
        'source': 'https://registry.modelcontextprotocol.io/v0/servers',
        'date': date,
        'checked': len(rows) + 5,
        'scored': sum(row[2] is not None for row in rows),
        'needs_sign_in': sum(row[2] is None for row in rows),
        'no_answer': 5,
        'columns': COLUMNS,
        'servers': rows,
    }


@pytest.mark.parametrize(
    'url',
    [
        'https://a.example/mcp?api_key=abc123def456ghi789jkl',
        'https://a.example/u/9f8e7d6c5b4a39281706fedc/mcp',
        'https://user:pw@a.example/mcp',
        'https://a.example/mcp?api_key=short',
        'https://a.example/mcp?code=Abc123Def456',
        'https://a.example/mcp?pat=ghp123abc',
        'https://9f8e7d6c5b4a39281706.a.example/mcp',
        'https://a.example/sk_live_9f8e7d6c5b4a39281706/mcp',
        'https://a.example/6b13fccc-8c4b-4f00-9a11-0123456789ab/mcp',
    ],
)
def test_an_address_that_may_hold_a_key_is_left_out_of_rows_and_totals(url):
    fresh = refresh.publishable(scan(extra=[['leak', url, 80, 1]]), scan(date='2026-12-23'))
    assert url not in json.dumps(fresh)
    assert fresh['scored'] == 100
    assert fresh['checked'] == 105


@pytest.mark.parametrize('url', ['https://a.example/mcp?pillar=hispano', 'https://a.example/web3-market-data-and-news-v2/mcp', 'https://a.example/?tools=apify/web-scraper,apify/rag-web-browser2'])
def test_an_ordinary_long_address_is_kept(url):
    row = ['ok', url, 100, 4]
    assert row in refresh.publishable(scan(extra=[row]), scan(date='2026-12-23'))['servers']


def test_a_scan_that_lost_many_servers_is_refused():
    with pytest.raises(refresh.Refused, match='scored'):
        refresh.publishable(scan(scored=70), scan(scored=100, date='2026-12-23'))


def test_an_older_scan_is_refused():
    with pytest.raises(refresh.Refused, match='older'):
        refresh.publishable(scan(date='2026-12-22'), scan(date='2026-12-23'))


@pytest.mark.parametrize('row', [['bad', 'https://b.example', 101, 1], ['bad', 'http://b.example', 90, 1], ['bad', 'https://b.example', 90, '1']])
def test_a_broken_row_is_refused(row):
    with pytest.raises(refresh.Refused, match='row'):
        refresh.publishable(scan(extra=[row]), scan(date='2026-12-23'))


@pytest.mark.parametrize('date', ['2026-12-24T02:00:00Z', 'zzz', '2099-01-01', None])
def test_a_date_the_page_cannot_show_is_refused(date):
    with pytest.raises(refresh.Refused, match='date'):
        refresh.publishable(scan(date=date), scan(date='2026-12-23'))


def test_a_negative_total_is_refused():
    with pytest.raises(refresh.Refused, match='no_answer'):
        refresh.publishable({**scan(), 'no_answer': -1}, scan(date='2026-12-23'))


def test_changed_columns_are_refused():
    with pytest.raises(refresh.Refused, match='columns'):
        refresh.publishable({**scan(), 'columns': ['url']}, scan(date='2026-12-23'))


def test_the_saved_files_agree(tmp_path):
    refresh.save(refresh.publishable(scan(), scan(date='2026-12-23')), tmp_path)
    servers = json.loads(gzip.decompress((tmp_path / 'registry-servers.json.gz').read_bytes()))
    scores = json.loads((tmp_path / 'registry-scores.json').read_text())
    assert servers['scored'] == scores['servers'] == sum(scores['counts']) == 100
    assert scores['counts'][90] == 100
    assert servers['date'] == scores['date'] == '2026-12-24'
