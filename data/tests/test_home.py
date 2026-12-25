import json
import pathlib
import re
import shutil
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'builder'))
import parts


@pytest.fixture
def svelte(tmp_path, monkeypatch):
    shutil.copytree(parts.SERVERS, tmp_path / 'servers')
    monkeypatch.setattr(parts, 'SERVERS', tmp_path / 'servers')
    saved = tmp_path / 'servers/svelte-lint.json'

    def change(edit):
        report = json.loads(saved.read_text())
        edit(report)
        saved.write_text(json.dumps(report))

    return change


def test_a_tool_with_nothing_to_fix_still_gets_its_card(svelte):
    svelte(lambda report: report.update(findings=[], tool_tokens={'one': 1, 'two': 2, 'three': 3}))
    page = parts.cards()
    assert page.count('<article') == 3
    assert page.count('Nothing to fix') == 3


def test_the_lint_panel_shows_the_scan_token_count(svelte):
    svelte(lambda report: report.update(tokens=4321))
    assert 'about 4,321 tokens' in re.sub(r'<[^>]*>', '', parts.lint_panel())


def words(page):
    return re.sub(r'<[^>]*>', ' ', page)


def test_the_cards_follow_the_tools_the_server_lists_today(svelte):
    svelte(lambda report: report.update(tool_tokens={'read_docs': 11, 'fix': 22}, findings=[]))
    page = parts.cards()
    assert page.count('<article') == 2
    assert '01 / 02' in page and '02 / 02' in page
    assert page.count('class="card open"') == 1
    assert '<span>read_</span><span>docs</span>' in page


def test_the_cost_story_names_the_heaviest_server_in_the_scan(svelte):
    svelte(lambda report: report.update(tokens=987654, tool_tokens={'a': 1, 'b': 2, 'c': 3}))
    assert 'Svelte&#x27;s 3 tools add about 987,654 tokens' in words(parts.why())


def test_the_instructions_story_reads_the_length_from_the_scan(svelte):
    saved = parts.SERVERS / 'microsoft-learn-clients.json'
    saved.write_text(re.sub(r'instructions are \d+ chars', 'instructions are 7777 chars', saved.read_text()))
    assert 'Microsoft Learn sends 7,777 characters' in words(parts.why())


def test_the_lint_demo_shows_the_same_run_as_the_score(svelte):
    import docs

    report = json.loads((parts.SERVERS / 'svelte-lint.json').read_text())
    assert f'score {report["score"]}/100' in words(docs.lint_sample())


def test_a_finding_about_the_whole_server_does_not_stop_the_build(svelte):
    old = {'rule': 'old-protocol', 'severity': 'low', 'message': 'speaks an old version', 'fix': 'update the SDK'}
    svelte(lambda report: report['findings'].append(old))
    assert parts.cards().count('<article') == parts.MOST_CARDS


def test_the_cards_show_each_finding_of_their_tool(svelte):
    note = {'rule': 'short-description', 'severity': 'low', 'tool': 'one', 'message': 'too short', 'fix': 'say more'}
    svelte(lambda report: report.update(findings=[note], tool_tokens={'one': 1, 'two': 2}))
    page = words(parts.cards())
    assert '1 finding' in page and 'too short' in page and 'say more' in page


def test_only_the_first_few_tools_get_a_card(svelte):
    svelte(lambda report: report.update(findings=[], tool_tokens={f'tool_{n}': n for n in range(9)}))
    assert parts.cards().count('<article') == parts.MOST_CARDS


def test_a_common_finding_with_no_plain_words_shows_its_rule_name(svelte):
    new = {'rule': 'brand-new-rule', 'severity': 'low', 'tool': 'one', 'message': 'm', 'fix': 'f'}
    svelte(lambda report: report.update(findings=[new] * 999, tool_tokens={'one': 1}))
    assert 'Brand new rule' in words(parts.findings_board())
