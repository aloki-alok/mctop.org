from shell import REPO, esc

TARGET = 'uvx mcp-server-time'

TOOLS = [
    {
        'name': 'get_current_time',
        'desc': 'Get current time in a specific timezone',
        'args': [
            (
                'timezone',
                'string',
                False,
                'IANA timezone name, such as America/New_York or Europe/London.',
            )
        ],
        'result': [
            [
                ('Timezone', 'UTC'),
                ('Day of week', 'Saturday'),
                ('Datetime', 'Dec 12, 2026 00:29', 'just now'),
                ('Is dst', 'no'),
            ]
        ],
    },
    {
        'name': 'convert_time',
        'desc': 'Convert time between timezones',
        'args': [
            ('time', 'string', True, 'Time to convert in 24-hour format (HH:MM)'),
            (
                'source_timezone',
                'string',
                False,
                'Source IANA timezone name, such as America/New_York.',
            ),
            (
                'target_timezone',
                'string',
                False,
                'Target IANA timezone name, such as Asia/Tokyo.',
            ),
        ],
        'result': [
            [('Time difference', '-10.5h'), ('Later occurrence', '-')],
            (
                'Source',
                [
                    ('Timezone', 'Asia/Kolkata'),
                    ('Day of week', 'Saturday'),
                    ('Datetime', 'Dec 12, 2026 14:30', 'in 8h'),
                    ('Is dst', 'no'),
                ],
            ),
            (
                'Target',
                [
                    ('Timezone', 'America/New_York'),
                    ('Day of week', 'Saturday'),
                    ('Datetime', 'Dec 12, 2026 04:00', 'in 8h'),
                    ('Is dst', 'no'),
                ],
            ),
        ],
    },
    {
        'name': 'get_time_ago',
        'desc': 'Get the time a given number of days, hours, minutes and seconds ago in a specific timezone',
        'args': [
            ('days_ago', 'integer', False, 'Whole days before now'),
            ('hours_ago', 'integer', False, 'Whole hours before now'),
            ('minutes_ago', 'integer', False, 'Whole minutes before now'),
            ('seconds_ago', 'integer', False, 'Whole seconds before now'),
            ('timezone', 'string', False, 'IANA timezone name, such as Europe/London.'),
        ],
        'result': [
            [
                ('Timezone', 'UTC'),
                ('Day of week', 'Friday'),
                ('Datetime', 'Dec 11, 2026 21:30', '3h ago'),
                ('Is dst', 'no'),
            ]
        ],
    },
]

KEYS = [
    ('j k', 'Move up and down'),
    ('enter', 'Open an item, or expand a result row'),
    ('esc', 'Go back, or collapse a row'),
    ('tab', 'Next section'),
    ('/', 'Search the current list'),
    ('r', 'Run the call again'),
    ('e', "Edit a call's arguments"),
    ('t', 'Switch between the result and its JSON'),
    ('y', 'Copy the result'),
    ('T', 'Show the protocol trace'),
    ('?', 'Show every key'),
]


def frame(inner, cls=''):
    return f'  <div class="panel page-frame {cls}">\n{inner}\n  </div>'


def fields(rows):
    cells = []
    for row in rows:
        label, value, *rel = row
        note = f' <span class="o-dim">({esc(rel[0])})</span>' if rel else ''
        cells.append(f'<div><dt>{esc(label)}</dt><dd>{esc(value)}{note}</dd></div>')
    return f'<dl class="xp-fields">{"".join(cells)}</dl>'


def result(tool):
    parts = []
    for block in tool['result']:
        if isinstance(block, tuple):
            title, rows = block
            parts.append(f'<div class="xp-group"><p class="xp-h">{title}</p>{fields(rows)}</div>')
        else:
            parts.append(fields(block))
    return ''.join(parts)


def detail(tool):
    args = ''.join(
        f'<div><dt>{esc(name)}<span>{kind}{", required" if req else ""}</span></dt><dd>{esc(desc)}</dd></div>'
        for name, kind, req, desc in tool['args']
    )
    return (
        f'<p class="xp-name">{esc(tool["name"])}</p><p class="xp-desc">{esc(tool["desc"])}</p>'
        f'<p class="xp-h">Arguments</p><dl class="xp-args">{args}</dl>'
    )


SECTIONS = [('tools', len(TOOLS)), ('resources', 0), ('prompts', 0)]


def explorer():
    tabs = ''.join(
        f'<button type="button" role="tab" id="xp-tab-{name}" aria-controls="xp-{name}" '
        f'aria-selected="{str(i == 0).lower()}" tabindex="{0 if i == 0 else -1}">{name.capitalize()} <span>{n}</span></button>'
        for i, (name, n) in enumerate(SECTIONS)
    )
    empty = ''.join(
        f'<p class="xp-none" role="tabpanel" id="xp-{name}" aria-labelledby="xp-tab-{name}" hidden>This server has no {name}.</p>'
        for name, n in SECTIONS
        if n == 0
    )
    items = ''.join(
        f'<li role="option" id="xp-t{i}" data-tool="{i}" aria-selected="{str(i == 0).lower()}"'
        f'{" class=is-sel" if i == 0 else ""}>{t["name"]}</li>'
        for i, t in enumerate(TOOLS)
    )
    details = ''.join(
        f'<div class="xp-detail" data-detail="{i}"{"" if i == 0 else " hidden"}>{detail(t)}</div>'
        for i, t in enumerate(TOOLS)
    )
    results = ''.join(
        f'<div class="xp-result" data-result="{i}" hidden>{result(t)}</div>'
        for i, t in enumerate(TOOLS)
    )
    return f"""    <div class="xp" data-xp>
      <div class="xp-top"><b>mctop</b><span class="xp-url" data-xp-title>{TARGET}</span><span class="xp-st" data-xp-st>connected</span></div>
      <div data-xp-browse>
        <div class="xp-tabs" role="tablist" aria-label="What this server offers" data-xp-tabs>{tabs}</div>
        <div class="xp-body" role="tabpanel" id="xp-tools" aria-labelledby="xp-tab-tools">
          <ul class="xp-list" role="listbox" tabindex="0" aria-label="Tools" aria-activedescendant="xp-t0" data-xp-list>{items}</ul>
          <div class="xp-main">
            {details}
            <button class="xp-call" type="button" data-xp-call>Call this tool <kbd>enter</kbd></button>
          </div>
        </div>
        {empty}
      </div>
      <div class="xp-out" data-xp-out hidden>
        {results}
        <button class="xp-call" type="button" data-xp-back>Back to the tools <kbd>esc</kbd></button>
      </div>
    </div>"""


def not_found():
    links = [
        ('Home', '/'),
        ('Docs', '/docs/'),
        ('Leaderboard', '/leaderboard/'),
        ('GitHub', REPO),
    ]
    items = ''.join(
        f'<li><a class="btn btn-ghost" href="{u}">{n}</a></li>' for n, u in links
    )
    return (
        '  <section class="phero" aria-labelledby="hero-title">\n'
        '    <h1 id="hero-title">This page is not here.</h1>\n'
        '    <p class="lede">It moved, or it never existed. Pick up from one of these.</p>\n'
        f'    <ul class="nf-links">{items}</ul>\n'
        '  </section>'
    )
