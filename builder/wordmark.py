import os
import sys

P = 10
R = 3.9
G = {
    'm': ['XXXX.', 'X.X.X', 'X.X.X', 'X.X.X', 'X.X.X'],
    'c': ['.XXX', 'X...', 'X...', 'X...', '.XXX'],
    't': ['.X..', '.X..', 'XXXX', '.X..', '.X..', '.X..', '..XX'],
    'o': ['.XX.', 'X..X', 'X..X', 'X..X', '.XX.'],
    'p': ['XXX.', 'X..X', 'X..X', 'X..X', 'XXX.', 'X...', 'X...'],
}
TOP = {'m': 2, 'c': 2, 't': 0, 'o': 2, 'p': 2}


def cells():
    x, lit = 0, []
    for ch in 'mctop':
        rows = G[ch]
        lit += [
            (x + rx, TOP[ch] + ry, ch)
            for ry, row in enumerate(rows)
            for rx, c in enumerate(row)
            if c == 'X'
        ]
        x += len(rows[0]) + 1
    return lit, x - 1


def svg(unlit):
    lit, cols = cells()
    on = {(a, b) for a, b, _ in lit}
    parts = []
    if unlit:
        parts += [
            f'<circle class="u" cx="{cx * P + P / 2}" cy="{cy * P + P / 2}" r="{R}"/>'
            for cy in range(9)
            for cx in range(cols)
            if (cx, cy) not in on
        ]
    for cx, cy, ch in lit:
        cls = 'd o' if ch == 'o' else 'd'
        parts.append(
            f'<circle class="{cls}" data-c="{cx}" cx="{cx * P + P / 2}" cy="{cy * P + P / 2}" r="{R}"/>'
        )
    return f'<svg class="wm" viewBox="0 0 {cols * P} {9 * P}" role="img" aria-label="mctop">{"".join(parts)}</svg>'


out = sys.argv[1]
open(os.path.join(out, 'dots-inline.svg'), 'w').write(svg(False))
open(os.path.join(out, 'dots-grid-inline.svg'), 'w').write(svg(True))
print(cells()[1], 'cols')
