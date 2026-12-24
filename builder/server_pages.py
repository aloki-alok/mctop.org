from collections import defaultdict
from dataclasses import dataclass
from urllib.parse import quote

import board
import lintboard
import registry
from brands import logo
from docs import command_block
from shell import SITE, esc

AGENT_RUNS = {'microsoft-learn': 'mslearn'}
SHOWN = 8
SEVERITIES = ['high', 'medium', 'low']


def count(n, word):
    return f'{n:,} {word}{"" if n == 1 else "s"}'


def sentence(text):
    return f'{text[0].upper()}{text[1:]}.'


def fixes(findings):
    by_rule = defaultdict(list)
    for finding in findings:
        by_rule[finding['rule']].append(finding)
    return sorted(by_rule.values(), key=lambda group: (SEVERITIES.index(group[0]['severity']), -len(group)))


@dataclass(frozen=True)
class Page:
    row: dict
    runs: tuple | None
    models: list

    @property
    def name(self):
        return self.row['name']

    @property
    def path(self):
        return f'/servers/{self.row["key"]}/'

    @property
    def tools(self):
        return count(self.row['tools'], 'tool')

    @property
    def title(self):
        return f'{self.name} MCP server: score {self.row["score"]}/100, {self.tools}'

    @property
    def description(self):
        found = count(len(self.row['findings']), 'finding')
        return f'How the {self.name} MCP server looks to an AI agent: {self.tools}, about {self.row["tokens"]:,} tokens on every turn, and {found} with the fix for each.'

    def main(self, close):
        return '\n\n'.join(part for part in [self.hero(), self.weight(), self.problems(), self.limits(), self.agents(), self.badge(), close] if part)

    def hero(self):
        r = self.row
        return f"""  <section class="phero sv-hero" aria-labelledby="hero-title">
    <p class="sv-back"><a href="/leaderboard/">Leaderboard</a></p>
    <div class="sv-top">
      <div>
        <h1 id="hero-title">{logo(r['url'], 56)}<span>{esc(self.name)} MCP server</span></h1>
        <p class="lede">An agent connected to {esc(self.name)} reads {self.tools} and about {r['tokens']:,} tokens before it does any work, on every turn.</p>
        <p class="sv-address"><code>{esc(r['url'])}</code></p>
        <p class="sv-when">Scanned on {registry.day_of(r['scanned'])}</p>
      </div>
      <p class="sv-score"><b>{r['score']}</b><span>out of 100, higher than {registry.higher_than(r['score'])}% of {registry.SCAN['scored']:,} public servers</span></p>
    </div>
  </section>"""

    def weight(self):
        tools = sorted(self.row['tool_tokens'].items(), key=lambda item: -item[1])
        if not tools:
            return ''
        top = tools[0][1]
        rows = ''.join(
            f'<li><code>{esc(name)}</code><meter min="0" max="{top}" value="{tokens}" aria-label="{esc(name)}">{tokens:,}</meter><span>{tokens:,}</span></li>'
            for name, tokens in tools
        )
        heading = 'What its one tool costs an agent' if len(tools) == 1 else f'<code>{esc(tools[0][0])}</code> takes the most room'
        return f"""  <section class="sv-part" aria-labelledby="weight-title">
    <h2 id="weight-title">{heading}</h2>
    <p>Tokens each tool adds to every turn, used or not.</p>
    <ol class="sv-weight">{rows}</ol>
  </section>"""

    def problems(self):
        groups = fixes(self.row['findings'])
        if not groups:
            return ''
        items = ''.join(self.problem(group) for group in groups)
        return f"""  <section class="sv-part" aria-labelledby="fix-title">
    <h2 id="fix-title">{count(len(groups), 'thing')} to fix</h2>
    <ul class="sv-fixes">{items}</ul>
  </section>"""

    def problem(self, group):
        first = group[0]
        if len({f['message'] for f in group}) > 1:
            return self.each(group)
        names = [f['tool'] for f in group if f.get('tool')]
        where = ''.join(f'<code>{esc(name)}</code>' for name in names[:SHOWN])
        more = f'<span>and {len(names) - SHOWN} more</span>' if len(names) > SHOWN else ''
        chips = f'<p class="sv-names">{where}{more}</p>' if names else ''
        return f'<li><p class="sv-said">{esc(sentence(first["message"]))}</p><p>Fix: {esc(first["fix"])}.</p>{chips}</li>'

    def each(self, group):
        tokens = self.row['tool_tokens']
        ordered = sorted(group, key=lambda f: -tokens.get(f.get('tool'), 0))
        lines = ''.join(f'<p class="sv-said"><code>{esc(f.get("tool", "server"))}</code> {esc(sentence(f["message"]))}</p>' for f in ordered[:SHOWN])
        more = f'<p>And {count(len(group) - SHOWN, "more tool")}.</p>' if len(group) > SHOWN else ''
        return f'<li>{lines}{more}<p>Fix: {esc(group[0]["fix"])}.</p></li>'

    def limits(self):
        lines = ''.join(f'<li><b>{esc(c["client"])}</b>: {esc(b["message"])}</li>' for c in self.row['limits'] for b in c['breaks'])
        if not lines:
            return ''
        apps = ' and '.join(esc(c['client']) for c in self.row['limits'])
        return f"""  <section class="sv-part" aria-labelledby="limit-title">
    <h2 id="limit-title">{apps} cut it short</h2>
    <ul class="ls-limits">{lines}</ul>
  </section>"""

    def agents(self):
        if not self.runs:
            return ''
        _, _, _, scope, results = self.runs
        passed = sum(s['passes'] for s in results['stats'])
        total = sum(s['runs'] for s in results['stats'])
        return f"""  <section class="sv-part" aria-labelledby="agents-title">
    <h2 id="agents-title">Agents passed {passed} of {total} runs</h2>
    <p>Real models got {esc(scope)}, several times each. A run passes only with the right tools and the right answer.</p>
    {board.task_table(self.runs[0], results, self.models)}
  </section>"""

    def badge(self):
        image = f'{SITE}/badge.svg?url={quote(self.row["url"], safe="")}'
        markdown = f'[![mctop score]({image})]({SITE}{self.path})'
        return f"""  <section class="sv-part" aria-labelledby="own-title">
    <h2 id="own-title">Is this your server?</h2>
    <p>Fix something, then <a href="/score/?url={quote(self.row['url'], safe='')}">score it again</a>. This badge shows the score from our latest scan.</p>
    <p class="sv-badge"><img src="/badge.svg?url={quote(self.row['url'], safe='')}" alt="mctop score {self.row['score']} out of 100" height="20"></p>
    <div class="code" data-install><div class="code-top"><code data-inst-code>{esc(markdown)}</code><button class="code-copy" type="button" data-copy="{esc(markdown)}" aria-label="Copy the badge for your README">Copy</button></div></div>
    <p>To fail your build when the score drops, run this in it:</p>
    {command_block(f'$ mctop lint {self.row["url"]} --min-score {self.row["score"]}', 'Check the score in a build')}
  </section>"""


def load():
    results = board.load()
    by_key = {result[0]: result for result in results}
    models = board.models(results)
    return [Page(row, by_key.get(AGENT_RUNS.get(row['key'], row['key'])), models) for row in lintboard.load()]


PAGES = load()
SCORES = {page.row['url']: [page.row['score'], page.row['tools']] for page in PAGES}
