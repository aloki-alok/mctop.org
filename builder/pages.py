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


def frame(art, inner, cls=''):
    return (
        f'  <div class="frame page-frame drift {cls}">\n'
        f'    <img class="frame-art" src="{art}" alt="" width="1536" height="1024" fetchpriority="high">\n'
        f'{inner}\n'
        f'  </div>'
    )


def fields(rows):
    cells = []
    for row in rows:
        label, value, *rel = row
        val = esc(value)
        if value == 'no':
            val = '<span class="o-bad">✗</span> no'
        if rel:
            val += f' <span class="o-dim">({esc(rel[0])})</span>'
        cells.append(f'<dt>{esc(label)}</dt><dd>{val}</dd>')
    return f'<dl class="xp-fields">{"".join(cells)}</dl>'


def result(tool):
    parts = []
    for block in tool['result']:
        if isinstance(block, tuple):
            title, rows = block
            parts.append(
                f'<div class="xp-group"><p class="xp-gh">{title}</p>{fields(rows)}</div>'
            )
        else:
            parts.append(fields(block))
    return ''.join(parts)


def detail(tool):
    args = ''.join(
        f'<div class="xp-arg"><p><b>{esc(n)}{"*" if req else ""}</b>  <span class="o-dim">{t}</span></p><p>{esc(d)}</p></div>'
        for n, t, req, d in tool['args']
    )
    return (
        f'<p class="xp-name">{tool["name"]}</p><p class="xp-desc">{esc(tool["desc"])}</p>'
        f'<p class="xp-gh">arguments</p>{args}'
    )


def explorer():
    items = ''.join(
        f'<li role="option" id="xp-t{i}" data-tool="{i}" aria-selected="{str(i == 0).lower()}"'
        f'{" class=is-sel" if i == 0 else ""}><i class="mod"></i><span>{t["name"]}</span></li>'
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
    return f"""    <div class="tui xp" data-xp>
      <div class="tui-top"><span class="tui-app">mctop</span><span class="tui-url" data-xp-title>{TARGET}</span><span class="xp-st" data-xp-st><span class="o-ok">connected</span></span></div>
      <div class="tui-body" data-xp-browse>
        <div class="tui-tools">
          <p class="t-head">tools 3</p>
          <ul role="listbox" tabindex="0" aria-label="Tools" aria-activedescendant="xp-t0" data-xp-list>{items}</ul>
          <p class="t-head">resources 0</p>
          <p class="t-head">prompts 0</p>
        </div>
        <div class="tui-main">
          {details}
          <button class="xp-call" type="button" data-xp-call>enter to call</button>
        </div>
      </div>
      <div class="xp-out" data-xp-out hidden>
        {results}
        <button class="xp-call" type="button" data-xp-back>esc to go back</button>
      </div>
      <div class="tui-keys" aria-hidden="true" data-xp-keys><span><kbd>enter</kbd>open</span><span><kbd>/</kbd>search</span><span><kbd>tab</kbd>section</span><span class="wide"><kbd>T</kbd>trace</span><span class="end"><kbd>?</kbd>keys</span></div>
    </div>"""


def not_found():
    links = [
        ('Home', '/'),
        ('Docs', '/docs/'),
        ('Leaderboard', '/leaderboard/'),
        ('GitHub', REPO),
    ]
    items = ''.join(
        f'<li><a class="btn btn-paper" href="{u}">{n}</a></li>' for n, u in links
    )
    return '\n'.join(
        [
            '  <section class="phero" aria-labelledby="hero-title">\n'
            '    <h1 id="hero-title">This page is not here.</h1>\n'
            '    <p class="lede">It moved, or it never existed. Pick up from one of these.</p>\n'
            '  </section>',
            frame('/img/fix.jpg', f'    <ul class="nf-links">{items}</ul>', 'frame-nf'),
        ]
    )
