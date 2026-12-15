"""Searle's Chinese room (1980): hero scene. `scene(rnd)` returns the dict that gen.py renders.

A closed room lit by one desk lamp. A man works through rulebooks at a desk pushed against the
door; question slips in Chinese come in through the letter slot, he matches the symbols against
the books and pushes answer slips back out. From outside the room seems to understand.
"""
import math

from common import *

META = {
    'title': 'The Chinese room',
    'source': 'Searle, 1980',
    'line': 'Following rules for symbols can produce the right answers without understanding a word of them.',
    'alt': ('A man alone in a closed, book-lined room works under a desk lamp, matching slips of Chinese '
            'writing against thick rulebooks. A slip comes in through the slot in the door, he pushes an '
            'answer back out, and a shadow passes in the light under the door.'),
    'bg': '#170f0a',
    'phone_x': (860, 1496),
}

# @keyframes used only by this scene (hx-chinese-*). One story loop of 24 s drives the slips, the
# reach and the visitor outside; the lamp and the pen run on their own shorter loops.
KEYFRAMES = """@keyframes hx-chinese-reach{0%,55%{transform:translate(0,0)}62%,66%{transform:translate(86px,-40px)}73%,100%{transform:translate(0,0)}}@keyframes hx-chinese-flat{0%,56%{opacity:1}58%,75%{opacity:0}79%,100%{opacity:1}}@keyframes hx-chinese-held{0%,56%{opacity:0}59%,65.8%{opacity:1}66%,100%{opacity:0}}
@keyframes hx-chinese-out{0%,65.8%{opacity:0;transform:translateY(0)}66%{opacity:1;transform:translateY(0)}71%{opacity:1;transform:translateY(-58px)}71.2%,100%{opacity:0;transform:translateY(-58px)}}@keyframes hx-chinese-in{0%,77%{transform:translateY(-62px)}83%,86%{transform:translateY(0)}89%,100%{transform:translateY(30px)}}@keyframes hx-chinese-inf{0%,77%{opacity:0}77.3%,96%{opacity:1}100%{opacity:0}}
@keyframes hx-chinese-land{0%,86%{transform:scaleY(1)}89%,100%{transform:scaleY(.22)}}@keyframes hx-chinese-feet{0%,28%{transform:translateX(-260px)}36%,64%{transform:translateX(0)}68%,72%{transform:translateX(12px)}76%,88%{transform:translateX(-4px)}97%,100%{transform:translateX(300px)}}
@keyframes hx-chinese-slot{0%,65%,72%,77%,87%,100%{opacity:0}67%,70%,79%,85%{opacity:1}}@keyframes hx-chinese-write{0%,100%{transform:translate(0,0)}20%{transform:translate(1.6px,-.8px)}40%{transform:translate(3px,.4px)}55%{transform:translate(1.2px,1px)}75%{transform:translate(4px,-.6px)}90%{transform:translate(2px,.6px)}}
@keyframes hx-chinese-flick{0%,100%{opacity:.86}4%{opacity:.7}6%{opacity:.92}31%{opacity:.84}33%{opacity:.62}34%{opacity:.9}61%{opacity:.88}74%{opacity:.8}76%{opacity:.95}}"""

# ------------------------------------------------------------------ geometry
VPX, VPY = 1000, 300        # vanishing point (eye level, 1.15 m)
FL = 590                    # back wall meets the floor
K = 252                     # px per metre on the back wall
LX, LY = 1316, 312          # the bulb, under the lamp shade


def wy(h):
    return FL - h * K


def sd(d):
    """Perspective scale for a point d metres in front of the back wall."""
    return 4.0 / (4.0 - d)


def P(x, y, s):
    return (VPX + (x - VPX) * s, VPY + (y - VPY) * s)


def pts(ps):
    return ' '.join(f'{f(x)},{f(y)}' for x, y in ps)


def poly(ps, fill, extra=''):
    return f'<polygon points="{pts(ps)}" fill="{fill}"{extra}></polygon>'


def smooth(ps, closed=True):
    return catmull(ps, closed)


# ------------------------------------------------------------------ brush-written characters
# Strokes in a 0..100 box: (kind, points...). Kinds: s plain stroke, p left-falling (tapers),
# n right-falling (swells), d dot, t rising, k ends in a hook.
REAL = {
    'ni': [('p', (30, 4), (8, 44)), ('s', (21, 30), (21, 97)), ('p', (56, 6), (42, 32)), ('k', (48, 26), (92, 26), (84, 42)),
           ('k', (68, 30), (68, 92), (58, 86)), ('p', (52, 56), (42, 74)), ('d', (82, 56), (92, 72))],
    'ming': [('s', (10, 24), (10, 80)), ('s', (10, 24), (38, 24), (38, 80)), ('s', (12, 51), (36, 51)), ('s', (12, 78), (36, 78)),
             ('p', (54, 12), (54, 62), (44, 94)), ('k', (54, 12), (88, 12), (88, 88), (80, 82)), ('s', (56, 38), (86, 38)), ('s', (56, 62), (86, 62))],
    'bai': [('p', (54, 4), (44, 20)), ('s', (22, 24), (22, 94)), ('s', (22, 24), (80, 24), (80, 94)), ('s', (24, 58), (78, 58)), ('s', (24, 92), (78, 92))],
    'ma': [('s', (6, 38), (6, 74)), ('s', (6, 38), (32, 38), (32, 74)), ('s', (8, 72), (30, 72)), ('s', (46, 12), (82, 12), (78, 44)),
           ('k', (56, 12), (54, 46), (92, 46), (88, 90), (76, 84)), ('t', (44, 72), (80, 64))],
}
COMP = {
    'kou': [('s', (12, 18), (12, 84)), ('s', (12, 18), (88, 18), (88, 84)), ('s', (14, 82), (86, 82))],
    'ri': [('s', (14, 8), (14, 92)), ('s', (14, 8), (86, 8), (86, 92)), ('s', (16, 50), (84, 50)), ('s', (16, 90), (84, 90))],
    'ren': [('p', (60, 4), (14, 48)), ('s', (42, 30), (42, 98))],
    'shui': [('d', (28, 10), (44, 24)), ('d', (16, 40), (34, 54)), ('t', (10, 94), (44, 62))],
    'mu': [('s', (6, 32), (94, 32)), ('s', (50, 4), (50, 98)), ('p', (48, 36), (8, 80)), ('n', (54, 36), (94, 78))],
    'shi': [('s', (6, 46), (94, 46)), ('s', (50, 6), (50, 96))],
    'tu': [('s', (18, 38), (82, 38)), ('s', (50, 8), (50, 86)), ('s', (4, 88), (96, 88))],
    'da': [('s', (8, 36), (92, 36)), ('p', (50, 4), (50, 42), (8, 94)), ('n', (54, 44), (94, 92))],
    'cao': [('s', (4, 40), (96, 40)), ('s', (30, 10), (34, 70)), ('s', (70, 10), (66, 70))],
    'mian': [('d', (48, 2), (54, 20)), ('s', (10, 26), (10, 52)), ('k', (10, 26), (90, 26), (84, 48))],
    'cun': [('s', (4, 32), (96, 32)), ('k', (66, 4), (66, 94), (52, 86)), ('d', (28, 52), (40, 68))],
    'you': [('s', (14, 14), (80, 14), (30, 86)), ('n', (26, 36), (94, 94))],
    'wang': [('s', (12, 12), (88, 12)), ('s', (18, 50), (82, 50)), ('s', (50, 12), (50, 90)), ('s', (6, 90), (94, 90))],
    'xin': [('d', (10, 40), (22, 64)), ('k', (30, 30), (36, 86), (86, 86), (80, 70)), ('d', (50, 24), (60, 40)), ('d', (80, 34), (92, 54))],
    'er': [('s', (16, 28), (84, 28)), ('s', (6, 76), (94, 76))],
}
LEFTS = ['ren', 'shui', 'kou', 'mu', 'tu', 'ri', 'wang']
RIGHTS = ['mu', 'cun', 'you', 'da', 'ri', 'kou', 'shi', 'wang', 'tu', 'xin']
TOPS = ['cao', 'mian', 'shi', 'tu', 'ri', 'er']
BOTS = ['xin', 'kou', 'mu', 'da', 'you', 'wang', 'ri']


def _width(kind, first, last, t, w, horiz):
    if horiz:
        w *= 0.82
    if kind == 'd':
        return w * (0.55 + 0.95 * math.sin(math.pi * min(1, t * 0.9 + 0.1)))
    if kind == 't':
        return w * (1.35 - 1.15 * t)
    if kind == 'n' and last:
        return w * (0.45 + 1.0 * t / 0.85) if t < 0.85 else w * (1.3 - 6.5 * (t - 0.85))
    if kind == 'p' and last:
        return w * (1.15 - 0.95 * t ** 0.8)
    if kind == 'k' and last and not first:
        return w * (1.1 - 0.9 * t)
    v = w
    if first and t < 0.3:
        v *= 1.25 - 0.35 * (t / 0.3) + 0.1 * (t / 0.3)
    elif first:
        v *= 1.0
    if not first and t < 0.2:
        v *= 1.15
    if t > 0.82:
        v *= 1.12 if not last else 1.12 - (t - 0.82) * 1.2
    return v


def brush(strokes, w=10.0):
    """Brush-stroke outlines for a list of strokes, as one compact path string (0..100 units)."""
    d = ''
    for st in strokes:
        kind, ps = st[0], st[1:]
        segs = list(zip(ps[:-1], ps[1:]))
        n = len(segs)
        for i, (a, b) in enumerate(segs):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1
            tx, ty = dx / L, dy / L
            nx, ny = -ty, tx
            horiz = abs(dx) > abs(dy) * 1.5
            N = 2 if L < 22 else 4
            left, right = [], []
            for j in range(N + 1):
                t = j / N
                wv = _width(kind, i == 0, i == n - 1, t, w, horiz) / 2
                x, y = a[0] + dx * t, a[1] + dy * t
                left.append((x + nx * wv, y + ny * wv))
                right.append((x - nx * wv, y - ny * wv))
            w0 = _width(kind, i == 0, i == n - 1, 0, w, horiz)
            w1 = _width(kind, i == 0, i == n - 1, 1, w, horiz)
            ring = [(a[0] - tx * w0 * 0.4, a[1] - ty * w0 * 0.4)] + left + [(b[0] + tx * w1 * 0.4, b[1] + ty * w1 * 0.4)] + right[::-1]
            d += 'M' + 'L'.join(f'{round(x)} {round(y)}' for x, y in ring) + 'Z'
    return d


def _place(strokes, x0, y0, x1, y1):
    sx, sy = (x1 - x0) / 100, (y1 - y0) / 100
    return [(st[0],) + tuple((x0 + p[0] * sx, y0 + p[1] * sy) for p in st[1:]) for st in strokes]


def pseudo_glyph(rnd):
    """A plausible (not necessarily real) character composed from common components."""
    r = rnd.random()
    if r < 0.45:
        return _place(COMP[rnd.choice(LEFTS)], 2, 6, 40, 96) + _place(COMP[rnd.choice(RIGHTS)], 46, 2, 98, 98)
    if r < 0.75:
        return _place(COMP[rnd.choice(TOPS)], 6, 0, 94, 40) + _place(COMP[rnd.choice(BOTS)], 4, 46, 96, 100)
    if r < 0.9:
        return (_place(COMP[rnd.choice(LEFTS)], 2, 8, 38, 96) + _place(COMP[rnd.choice(TOPS)], 46, 0, 98, 42)
                + _place(COMP[rnd.choice(BOTS)], 46, 48, 98, 100))
    return _place(COMP[rnd.choice(list(COMP))], 8, 6, 92, 94)


def glyph_defs(rnd, prefix, n, w=10.0):
    """<path> defs for the four real characters and n pseudo characters; returns (defs, ids)."""
    out, ids = '', {}
    for k, v in REAL.items():
        out += f'<path id="{prefix}{k}" d="{brush(v, w)}"></path>'
        ids[k] = f'{prefix}{k}'
    for i in range(n):
        out += f'<path id="{prefix}g{i}" d="{brush(pseudo_glyph(rnd), w)}"></path>'
        ids[i] = f'{prefix}g{i}'
    return out, ids


def use(gid, x, y, s, fill=None, op=None):
    a = f' fill="{fill}"' if fill else ''
    a += f' opacity="{op}"' if op is not None else ''
    return f'<use href="#{gid}" transform="translate({f(x)} {f(y)}) scale({s:.3f})"{a}></use>'


def column(ids, keys, x, y, size, gap=1.12, **kw):
    return ''.join(use(ids[k], x, y + i * size * gap, size / 100, **kw) for i, k in enumerate(keys))


# ------------------------------------------------------------------ props
BOOK_COLS = ['#5b2a1f', '#4a1e19', '#2f3a2b', '#263027', '#4b3622', '#3a2a1c', '#27303a', '#6e5226', '#1f1a16', '#5a3b22', '#3d1f1a']


def book_row(rnd, x0, x1, ybase, hmax, s, lean_ok=True):
    """Thick rulebooks standing on a shelf (wall-plane coords, projected with scale s)."""
    o = ''
    x = x0 + rnd.uniform(0, 6)
    while x < x1 - 8:
        if rnd.random() < 0.07 and x < x1 - 70:     # a gap with a lying stack
            k = rnd.randint(2, 4)
            yy = ybase
            for _ in range(k):
                bw = rnd.uniform(52, 66); bh = rnd.uniform(9, 14)
                a = P(x, yy - bh, s); b = P(x + bw, yy, s)
                col = rnd.choice(BOOK_COLS)
                o += (f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(b[0] - a[0])}" height="{f(b[1] - a[1])}" fill="{col}"></rect>'
                      f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(b[0] - a[0])}" height="{f(b[1] - a[1])}" fill="url(#cb-sv)"></rect>')
                yy -= bh
            x += 72
            continue
        bw = rnd.uniform(15, 27)
        bh = hmax * rnd.uniform(0.72, 0.97)
        col = rnd.choice(BOOK_COLS)
        a = P(x, ybase - bh, s); b = P(x + bw, ybase, s)
        w, h = b[0] - a[0], b[1] - a[1]
        lean = rnd.uniform(4, 9) if (lean_ok and rnd.random() < 0.05) else 0
        g = f'<g transform="rotate({f(lean)} {f(a[0] + w)} {f(b[1])})">' if lean else '<g>'
        g += (f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(w)}" height="{f(h)}" rx="1.5" fill="{col}"></rect>'
              f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(w)}" height="{f(h)}" rx="1.5" fill="url(#cb-spine)"></rect>')
        # raised bands and gilt rules
        for yb in (0.1, 0.16, 0.84, 0.9):
            g += f'<rect x="{f(a[0] + 0.8)}" y="{f(a[1] + h * yb)}" width="{f(w - 1.6)}" height="1.3" fill="#c9a061" opacity="{rnd.uniform(0.25, 0.5):.2f}"></rect>'
        if rnd.random() < 0.8:      # paper label with a volume mark
            ly = a[1] + h * rnd.uniform(0.24, 0.36)
            g += (f'<rect x="{f(a[0] + w * 0.18)}" y="{f(ly)}" width="{f(w * 0.64)}" height="{f(h * 0.14)}" fill="#cdb98e" opacity="0.8"></rect>'
                  f'<rect x="{f(a[0] + w * 0.32)}" y="{f(ly + h * 0.04)}" width="{f(w * 0.36)}" height="{f(max(1.2, h * 0.025))}" fill="#2a1d12" opacity="0.7"></rect>'
                  f'<rect x="{f(a[0] + w * 0.4)}" y="{f(ly + h * 0.085)}" width="{f(w * 0.2)}" height="{f(max(1, h * 0.02))}" fill="#2a1d12" opacity="0.6"></rect>')
        g += f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(w)}" height="1.6" fill="#e8c99a" opacity="0.12"></rect></g>'
        o += g
        x += bw + (5 if lean else rnd.uniform(0.3, 1.6))
    return o


def slip(x, y, w, h, rot, glyphs=None, ink=0.75, paper='#e4d6b8'):
    """A paper slip (top-left x,y) with an optional list of (glyph id) in a column."""
    o = f'<g transform="rotate({f(rot)} {f(x + w / 2)} {f(y + h / 2)})">'
    o += f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{paper}"></rect>'
    if glyphs:
        gs = min(w * 0.62, (h - 4) / (len(glyphs) * 1.12))
        o += column(dict(enumerate(glyphs)), range(len(glyphs)), x + (w - gs) / 2, y + 2.5, gs, fill='#1d140e', op=ink)
    return o + '</g>'


# ------------------------------------------------------------------ the scene
def scene(rnd):
    sB = sd(0.34)       # bookcase front
    sD = sd(0.62)       # desk front
    DX0, DX1 = 900, 1380
    DY = wy(0.76)
    DOX0, DOX1, DOY = 1190, 1390, wy(2.05)      # door
    SLX0, SLX1, SLY = 1246, 1334, 356           # letter slot (opening top edge)
    MX, MY = 1040, 532                          # the man's seat

    gdefs, G = glyph_defs(rnd, 'cb', 18)
    d = '<defs>' + GRAIN + gdefs
    d += ('<filter id="cb-plaster" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.011 0.017" numOctaves="5" seed="11"></feTurbulence>'
          '<feDiffuseLighting surfaceScale="2.6" lighting-color="#fff"><feDistantLight azimuth="20" elevation="52"></feDistantLight></feDiffuseLighting>'
          '<feComponentTransfer><feFuncR type="linear" slope="0.42" intercept="0.62"></feFuncR><feFuncG type="linear" slope="0.42" intercept="0.62"></feFuncG><feFuncB type="linear" slope="0.42" intercept="0.62"></feFuncB></feComponentTransfer></filter>'
          '<filter id="cb-grainv" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.25 0.006" numOctaves="3" seed="4"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.05  0 0 0 0 0.02  0 0 -2.4 0 1.25"></feColorMatrix></filter>'
          '<filter id="cb-grainh" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.3" numOctaves="3" seed="9"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.05  0 0 0 0 0.02  0 0 -2.4 0 1.25"></feColorMatrix></filter>'
          '<filter id="cb-cloth" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="2" seed="2"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.2 0.75"></feColorMatrix></filter>'
          '<filter id="cb-b1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>'
          '<filter id="cb-b2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2"></feGaussianBlur></filter>'
          '<filter id="cb-b5" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="5"></feGaussianBlur></filter>'
          '<filter id="cb-b12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"></feGaussianBlur></filter>'
          '<filter id="cb-b30" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="30"></feGaussianBlur></filter>'
          '<linearGradient id="cb-spine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity="0.55"></stop><stop offset="0.28" stop-color="#000" stop-opacity="0.1"></stop>'
          '<stop offset="0.62" stop-color="#fff" stop-opacity="0.13"></stop><stop offset="0.85" stop-color="#fff" stop-opacity="0.05"></stop><stop offset="1" stop-color="#000" stop-opacity="0.5"></stop></linearGradient>'
          '<linearGradient id="cb-sv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.12"></stop><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.45"></stop></linearGradient>'
          # light: multiply map, falls off from the lamp
          f'<radialGradient id="cb-lmap" cx="{LX - 70}" cy="{LY + 70}" r="1150" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#fff6e6"></stop><stop offset="0.12" stop-color="#f6d2a0"></stop><stop offset="0.3" stop-color="#a8774a"></stop>'
          '<stop offset="0.52" stop-color="#4d3320"></stop><stop offset="0.75" stop-color="#26180f"></stop><stop offset="1" stop-color="#140c08"></stop></radialGradient>'
          f'<radialGradient id="cb-glow" cx="{LX - 40}" cy="{LY + 40}" r="330" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#ffcf8a" stop-opacity="0.55"></stop><stop offset="0.35" stop-color="#ff9e48" stop-opacity="0.16"></stop><stop offset="1" stop-color="#ff8a30" stop-opacity="0"></stop></radialGradient>'
          '<radialGradient id="cb-vig" cx="1150" cy="360" r="1050" gradientUnits="userSpaceOnUse"><stop offset="0.4" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.6"></stop></radialGradient>'
          '<linearGradient id="cb-wall" x1="0" y1="0" x2="0" y2="590" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#6a5240"></stop><stop offset="1" stop-color="#8b6c50"></stop></linearGradient>'
          '<linearGradient id="cb-floor" x1="0" y1="590" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5a3e28"></stop><stop offset="1" stop-color="#3a271a"></stop></linearGradient>'
          '</defs>')
    b = d

    # ---------------- wall
    b += f'<rect width="1600" height="{FL}" fill="url(#cb-wall)"></rect>'
    b += f'<rect width="1600" height="{FL}" fill="#fff" filter="url(#cb-plaster)" style="mix-blend-mode: multiply"></rect>'

    # ---------------- bookcase, left (wall x 20..880)
    bc = ''
    BX0, BX1 = 20, 880
    shelves = [wy(h) for h in (0.1, 0.5, 0.9, 1.3, 1.7, 2.1, 2.5)]
    bc += poly([P(BX0, -40, 1), P(BX1, -40, 1), P(BX1, FL, 1), P(BX0, FL, 1)], '#22160e')   # back panel
    uprights = [BX0, 300, 590, BX1 - 14]
    for i in range(len(shelves) - 1):
        yb, yt = shelves[i], shelves[i + 1]
        for j in range(len(uprights) - 1):
            x0, x1 = uprights[j] + 14, uprights[j + 1]
            bc += book_row(rnd, x0, x1, yb - 4, (yb - yt) - 14, sd(0.3))
    for y in shelves:          # shelf boards: top or underside, then front edge
        a, c = P(BX0, y, 1), P(BX1, y, 1)
        a2, c2 = P(BX0, y, sB), P(BX1, y, sB)
        bc += poly([a, c, c2, a2], '#4a3020' if y > VPY else '#1a100a')
        bc += poly([a2, c2, P(BX1, y + 7, sB), P(BX0, y + 7, sB)], '#5e3d26')
        bc += f'<line x1="{f(a2[0])}" y1="{f(a2[1])}" x2="{f(c2[0])}" y2="{f(c2[1])}" stroke="#c89a66" stroke-opacity="0.35" stroke-width="1"></line>'
        bc += poly([P(BX0, y + 7, sB), P(BX1, y + 7, sB), P(BX1, y + 7, 1), P(BX0, y + 7, 1)], '#000', ' opacity="0.25"')
    for x in uprights:
        bc += poly([P(x + 14, -40, 1), P(x + 14, FL, 1), P(x + 14, FL, sB), P(x + 14, -40, sB)], '#3a2618')   # inner side face
        bc += poly([P(x, -40, sB), P(x + 14, -40, sB), P(x + 14, FL, sB), P(x, FL, sB)], '#5a3a24')            # front edge
        bc += poly([P(x, -40, sB), P(x + 2.5, -40, sB), P(x + 2.5, FL, sB), P(x, FL, sB)], '#b08058', ' opacity="0.25"')
    bc += f'<rect x="0" y="0" width="1000" height="700" fill="#fff" filter="url(#cb-grainv)" opacity="0.35" clip-path="url(#cb-bcclip)"></rect>'
    b += f'<defs><clipPath id="cb-bcclip"><polygon points="{pts([P(BX0, -40, sB), P(BX1, -40, sB), P(BX1, FL, sB), P(BX0, FL, sB)])}"></polygon></clipPath></defs>' + bc

    # ---------------- narrow bookcase right of the door
    rc = ''
    RX0, RX1 = 1440, 1640
    rc += poly([P(RX0, -40, 1), P(RX1, -40, 1), P(RX1, FL, 1), P(RX0, FL, 1)], '#22160e')
    rsh = [wy(h) for h in (0.1, 0.55, 1.0, 1.45, 1.9, 2.35)]
    for i in range(len(rsh) - 1):
        rc += book_row(rnd, RX0 + 4, RX1, rsh[i] - 4, rsh[i] - rsh[i + 1] - 14, sd(0.3))
    for y in rsh:
        a, c = P(RX0, y, 1), P(RX1, y, 1); a2, c2 = P(RX0, y, sB), P(RX1, y, sB)
        rc += poly([a, c, c2, a2], '#4a3020' if y > VPY else '#1a100a')
        rc += poly([a2, c2, P(RX1, y + 7, sB), P(RX0, y + 7, sB)], '#5e3d26')
    rc += poly([P(RX0 - 14, -40, sB), P(RX0, -40, sB), P(RX0, FL, sB), P(RX0 - 14, FL, sB)], '#5a3a24')
    rc += poly([P(RX0, -40, 1), P(RX0, FL, 1), P(RX0, FL, sB), P(RX0, -40, sB)], '#2a1a10')   # its outer left side (seen)
    b += rc

    # ---------------- door with letter slot
    dr = ''
    dr += f'<rect x="{DOX0 - 22}" y="{DOY - 22}" width="{DOX1 - DOX0 + 44}" height="{FL - DOY + 22}" fill="#4a301e"></rect>'   # architrave
    dr += f'<rect x="{DOX0 - 22}" y="{DOY - 22}" width="{DOX1 - DOX0 + 44}" height="3" fill="#d6a874" opacity="0.3"></rect>'
    dr += f'<rect x="{DOX0 - 6}" y="{DOY - 6}" width="{DOX1 - DOX0 + 12}" height="{FL - DOY + 6}" fill="#1c120b"></rect>'
    dr += f'<rect x="{DOX0}" y="{DOY}" width="{DOX1 - DOX0}" height="{FL - DOY}" fill="#5c3a22"></rect>'
    dr += f'<rect x="{DOX0}" y="{DOY}" width="{DOX1 - DOX0}" height="{FL - DOY}" fill="#fff" filter="url(#cb-grainv)" opacity="0.55"></rect>'
    for (px0, py0, px1, py1) in [(DOX0 + 22, DOY + 24, DOX1 - 22, DOY + 200), (DOX0 + 22, SLY + 40, DOX1 - 22, FL - 30)]:
        dr += (f'<rect x="{px0}" y="{f(py0)}" width="{px1 - px0}" height="{f(py1 - py0)}" fill="#4b2f1b"></rect>'
               f'<rect x="{px0}" y="{f(py0)}" width="{px1 - px0}" height="{f(py1 - py0)}" fill="#fff" filter="url(#cb-grainv)" opacity="0.4"></rect>'
               f'<path d="M {px0},{f(py1)} L {px0},{f(py0)} L {px1},{f(py0)}" fill="none" stroke="#1a0f08" stroke-width="3" stroke-opacity="0.7"></path>'
               f'<path d="M {px1},{f(py0)} L {px1},{f(py1)} L {px0},{f(py1)}" fill="none" stroke="#e0b07a" stroke-width="1.6" stroke-opacity="0.35"></path>')
    # letter plate and slot
    dr += (f'<rect x="{SLX0 - 14}" y="{SLY - 13}" width="{SLX1 - SLX0 + 28}" height="34" rx="3" fill="#7a5a2c"></rect>'
           f'<rect x="{SLX0 - 14}" y="{SLY - 13}" width="{SLX1 - SLX0 + 28}" height="34" rx="3" fill="url(#cb-spine)" opacity="0.5"></rect>'
           f'<rect x="{SLX0 - 14}" y="{SLY - 13}" width="{SLX1 - SLX0 + 28}" height="1.6" fill="#ffe0a0" opacity="0.6"></rect>'
           f'<rect x="{SLX0}" y="{SLY}" width="{SLX1 - SLX0}" height="8" rx="1.5" fill="#0c0705"></rect>'
           f'<rect x="{SLX0}" y="{SLY + 7}" width="{SLX1 - SLX0}" height="1.4" fill="#ffd690" opacity="0.7"></rect>'
           f'<circle cx="{SLX0 - 8}" cy="{SLY + 4}" r="1.8" fill="#3a2610"></circle><circle cx="{SLX1 + 8}" cy="{SLY + 4}" r="1.8" fill="#3a2610"></circle>')
    # cold light from outside: the gap under the door
    dr += (f'<rect x="{DOX0 + 4}" y="{FL - 3.5}" width="{DOX1 - DOX0 - 8}" height="3.5" fill="#bcd0dc" opacity="0.9"></rect>'
           f'<rect x="{DOX0 - 10}" y="{FL - 10}" width="{DOX1 - DOX0 + 20}" height="22" fill="#8fb0c6" opacity="0.28" filter="url(#cb-b5)"></rect>')
    b += dr

    # ---------------- skirting and floor
    b += f'<rect x="0" y="{FL - 16}" width="1600" height="16" fill="#3e2918"></rect>'
    b += f'<rect y="{FL}" width="1600" height="{700 - FL}" fill="url(#cb-floor)"></rect>'
    fl = ''
    for i in range(-40, 70):
        x = -600 + i * 34
        x2 = VPX + (x - VPX) * (700 - VPY) / (FL - VPY)
        fl += f'<line x1="{f(x)}" y1="{FL}" x2="{f(x2)}" y2="700" stroke="#1a0f08" stroke-opacity="0.55" stroke-width="1.2"></line>'
    b += fl + f'<rect y="{FL}" width="1600" height="110" fill="#fff" filter="url(#cb-grainv)" opacity="0.3"></rect>'
    b += f'<rect x="0" y="{FL - 2}" width="1600" height="8" fill="#000" opacity="0.4" filter="url(#cb-b2)"></rect>'
    # the man's chair shadow, desk shadow on the floor
    b += f'<ellipse cx="{MX - 40}" cy="690" rx="170" ry="26" fill="#000" opacity="0.5" filter="url(#cb-b12)"></ellipse>'

    # ---------------- desk (against the door)
    dk = ''
    tl, tr, fr, fl_ = P(DX0, DY, 1), P(DX1, DY, 1), P(DX1, DY, sD), P(DX0, DY, sD)
    # back legs, under-desk shadow
    dk += poly([P(DX0, DY, 1), P(DX1, DY, 1), P(DX1, FL, 1), P(DX0, FL, 1)], '#000', ' opacity="0.45"')
    for x in (DX0, DX1 - 14):
        dk += poly([P(x, DY, 1), P(x + 14, DY, 1), P(x + 14, FL, 1), P(x, FL, 1)], '#2a1a10')
    for x in (DX0 + 4, DX1 - 22):
        a, c = P(x, DY + 20, sD - 0.01), P(x + 18, FL, sD - 0.01)
        dk += f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(c[0] - a[0])}" height="{f(c[1] - a[1])}" fill="#3c2616"></rect>'
        dk += f'<rect x="{f(c[0] - 4)}" y="{f(a[1])}" width="3" height="{f(c[1] - a[1])}" fill="#d29a62" opacity="0.25"></rect>'
    # apron with a drawer, top
    a1, a2 = P(DX0, DY + 4, sD), P(DX1, DY + 26, sD)
    dk += f'<rect x="{f(a1[0])}" y="{f(a1[1])}" width="{f(a2[0] - a1[0])}" height="{f(a2[1] - a1[1])}" fill="#4a2e1b"></rect>'
    dk += f'<rect x="{f(a1[0])}" y="{f(a1[1])}" width="{f(a2[0] - a1[0])}" height="{f(a2[1] - a1[1])}" fill="#fff" filter="url(#cb-grainh)" opacity="0.5"></rect>'
    dr0, dr1 = P(DX0 + 300, DY + 8, sD), P(DX0 + 440, DY + 23, sD)
    dk += (f'<rect x="{f(dr0[0])}" y="{f(dr0[1])}" width="{f(dr1[0] - dr0[0])}" height="{f(dr1[1] - dr0[1])}" fill="none" stroke="#1a0f08" stroke-width="1.2" stroke-opacity="0.7"></rect>'
           f'<circle cx="{f((dr0[0] + dr1[0]) / 2)}" cy="{f((dr0[1] + dr1[1]) / 2)}" r="2.6" fill="#a7783c"></circle>')
    dk += poly([tl, tr, fr, fl_], '#6a4226')
    dk += f'<g clip-path="url(#cb-top)"><rect x="800" y="380" width="800" height="60" fill="#fff" filter="url(#cb-grainh)" opacity="0.5"></rect></g>'
    dk += poly([fl_, fr, P(DX1, DY + 4, sD), P(DX0, DY + 4, sD)], '#7a4e2c')
    dk += f'<line x1="{f(fl_[0])}" y1="{f(fl_[1])}" x2="{f(fr[0])}" y2="{f(fr[1])}" stroke="#f0c088" stroke-opacity="0.45" stroke-width="1.2"></line>'
    b += f'<defs><clipPath id="cb-top"><polygon points="{pts([tl, tr, fr, fl_])}"></polygon></clipPath></defs>' + dk

    # ---------------- things on the desk
    it = ''
    # a stack of rulebooks at the left end
    yy = DY + 12
    for k, (bw, bh, dx) in enumerate([(120, 20, 0), (112, 17, 6), (118, 22, -4), (104, 15, 8)]):
        x0 = 900 + dx
        col = BOOK_COLS[[0, 2, 4, 6][k]]
        it += (f'<rect x="{x0}" y="{f(yy - bh)}" width="{bw}" height="{bh}" rx="2" fill="{col}"></rect>'
               f'<rect x="{x0}" y="{f(yy - bh)}" width="{bw}" height="{bh}" rx="2" fill="url(#cb-sv)"></rect>'
               f'<rect x="{x0 + bw - 8}" y="{f(yy - bh + 2)}" width="6" height="{bh - 4}" fill="#e8d8b4" opacity="0.5"></rect>'
               f'<rect x="{x0 + 14}" y="{f(yy - bh * 0.62)}" width="26" height="{f(bh * 0.3)}" fill="#cdb98e" opacity="0.7"></rect>')
        yy -= bh
    # card index box
    it += ('<polygon points="1022,404 1084,404 1084,372 1022,372" fill="#5e3a20"></polygon>'
           '<polygon points="1022,372 1084,372 1080,366 1026,366" fill="#7a4e2a"></polygon>')
    for k in range(9):
        it += f'<rect x="{1027 + k * 6}" y="{358 + (k % 3)}" width="5" height="16" fill="#e2d3b2" opacity="0.9"></rect>'
    # book stand with the open rulebook
    BK = (1080, 1206, 322, 398)
    bx0, bx1, by0, by1 = BK
    mid = (bx0 + bx1) / 2
    it += (f'<polygon points="{bx0 + 8},{by1 + 4} {bx1 - 8},{by1 + 4} {bx1 - 12},{by1 + 10} {bx0 + 12},{by1 + 10}" fill="#3a2414"></polygon>'
           f'<path d="M {bx0},{by0 + 8} Q {mid - 30},{by0 - 6} {mid},{by0 + 4} Q {mid + 30},{by0 - 6} {bx1},{by0 + 8} L {bx1 + 2},{by1} '
           f'Q {mid + 30},{by1 - 8} {mid},{by1 + 2} Q {mid - 30},{by1 - 8} {bx0 - 2},{by1} Z" fill="#2c1a10"></path>'
           f'<path d="M {bx0 + 3},{by0 + 8} Q {mid - 30},{by0 - 3} {mid},{by0 + 6} Q {mid + 30},{by0 - 3} {bx1 - 3},{by0 + 8} L {bx1 - 2},{by1 - 3} '
           f'Q {mid + 30},{by1 - 10} {mid},{by1 - 1} Q {mid - 30},{by1 - 10} {bx0 + 2},{by1 - 3} Z" fill="#eadcbc"></path>'
           f'<path d="M {mid},{by0 + 6} L {mid},{by1 - 1}" stroke="#5a4630" stroke-width="2" stroke-opacity="0.5" filter="url(#cb-b1)"></path>')
    # page contents: printed rule lines with characters in them
    for side in (0, 1):
        px0 = bx0 + 10 if side == 0 else mid + 7
        for ln in range(11):
            ly = by0 + 12 + ln * 6.4
            x = px0
            xe = px0 + 46
            while x < xe:
                if rnd.random() < 0.22:
                    it += use(G[rnd.randrange(18)], x, ly - 2.4, 0.045, fill='#1d140e', op=0.85)
                    x += 5.6
                else:
                    ww = rnd.uniform(3, 9)
                    it += f'<rect x="{f(x)}" y="{f(ly)}" width="{f(min(ww, xe - x))}" height="1.1" fill="#4a3a2a" opacity="0.6"></rect>'
                    x += ww + 1.8
    # in-tray under the slot, with a pile of question slips
    it += ('<polygon points="1238,404 1344,404 1350,394 1232,394" fill="#3a2414"></polygon>')
    for k in range(7):
        it += (f'<polygon points="{1242 + k * 0.6},{396.5 - k * 0.9} {1340 - k * 0.4},{396.8 - k * 0.9} {1336 - k * 0.6},{392 - k * 0.9} {1246 + k * 0.4},{392 - k * 0.9}" '
               f'fill="{["#dccdae", "#e4d6b8", "#d6c6a4"][k % 3]}"></polygon>')
    it += ('<polygon points="1232,394 1350,394 1352,404 1230,404" fill="#5c3a20"></polygon>'
           '<rect x="1230" y="394" width="122" height="1.4" fill="#f0c080" opacity="0.6"></rect>')
    # answer slips spiked, ink pot, pencil
    it += ('<rect x="1370" y="404" width="20" height="4" rx="2" fill="#2a1a10"></rect><rect x="1379" y="366" width="1.6" height="40" fill="#a08050"></rect>')
    for k in range(5):
        it += f'<ellipse cx="1380" cy="{396 - k * 4.5}" rx="{11 - k * 0.4}" ry="2.2" fill="{["#ddcfb0", "#e6d8ba", "#d2c3a2"][k % 3]}" transform="rotate({(-8 + k * 5)} 1380 {396 - k * 4.5})"></ellipse>'
    it += ('<path d="M 1200,412 L 1208,396 L 1222,396 L 1230,412 Z" fill="#1b1410"></path>'
           '<ellipse cx="1215" cy="396" rx="7" ry="2" fill="#0a0705"></ellipse><rect x="1210" y="388" width="10" height="8" fill="#241a12"></rect>'
           '<path d="M 1203,410 L 1209,398" stroke="#fff" stroke-opacity="0.35" stroke-width="1.4"></path>')
    b += it

    # ---------------- lamp
    lp = ''
    lp += (f'<ellipse cx="1372" cy="412" rx="34" ry="7" fill="#000" opacity="0.5" filter="url(#cb-b2)"></ellipse>'
           '<ellipse cx="1370" cy="408" rx="30" ry="6.5" fill="#5a3e18"></ellipse><ellipse cx="1370" cy="406" rx="28" ry="5.5" fill="#a07a3a"></ellipse>'
           '<ellipse cx="1364" cy="404.5" rx="14" ry="2" fill="#ffe0a0" opacity="0.5"></ellipse>'
           '<path d="M 1368,404 C 1366,370 1364,330 1356,300" fill="none" stroke="#6a4a1e" stroke-width="5" stroke-linecap="round"></path>'
           '<path d="M 1366,404 C 1364,370 1362,330 1354,300" fill="none" stroke="#e0b060" stroke-width="1.4" stroke-opacity="0.7"></path>')
    # shade: cone opening down-left, dark green enamel outside, white inside
    lp += ('<path d="M 1356,262 C 1374,268 1384,280 1378,290 L 1334,330 C 1316,334 1290,320 1286,300 Z" fill="#1f3326"></path>'
           '<path d="M 1356,262 C 1374,268 1384,280 1378,290 L 1366,300 C 1360,290 1350,276 1338,270 Z" fill="#4c7a5a" opacity="0.5"></path>'
           '<path d="M 1286,300 C 1290,320 1316,334 1334,330 C 1326,316 1300,300 1286,300 Z" fill="#fff6dc"></path>'
           '<ellipse cx="1314" cy="318" rx="14" ry="7" transform="rotate(35 1314 318)" fill="#fff" filter="url(#cb-b2)"></ellipse>'
           '<circle cx="1358" cy="266" r="5" fill="#a07a3a"></circle>')
    b += lp

    # ---------------- the man (seen from behind), chair
    b += man(MX, MY)

    # ---------------- light
    b += '<rect width="1600" height="700" fill="url(#cb-lmap)" style="mix-blend-mode: multiply"></rect>'
    # the shade blocks the light above it: a soft shadow on the door and wall above the lamp
    b += '<path d="M 1280,290 L 1380,250 L 1480,-40 L 1150,-40 Z" fill="#000" opacity="0.35" filter="url(#cb-b30)"></path>'
    b += '<rect width="1600" height="700" fill="url(#cb-glow)" style="mix-blend-mode: screen"></rect>'
    # beam haze from the shade towards the book
    b += (f'<path d="M 1288,302 L 1334,332 L 1250,420 L 1080,420 Z" fill="#ffd9a0" opacity="0.10" filter="url(#cb-b12)"></path>')
    b += '<rect width="1600" height="700" fill="url(#cb-vig)"></rect>' + grain_rect() + grain_rect()

    # ================= animated layers
    lg, LG = glyph_defs(rnd, 'cl', 4, 11)
    light = (f'<defs>{lg}<radialGradient id="cl-glow" cx="{LX - 20}" cy="{LY + 40}" r="240" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#ffd8a0" stop-opacity="0.3"></stop><stop offset="0.5" stop-color="#ffb060" stop-opacity="0.08"></stop><stop offset="1" stop-color="#ff9a40" stop-opacity="0"></stop></radialGradient>'
             f'<radialGradient id="cl-wall" cx="{LX - 120}" cy="{LY + 20}" r="560" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#ffb870" stop-opacity="0.12"></stop><stop offset="1" stop-color="#ffb870" stop-opacity="0"></stop></radialGradient></defs>'
             f'<rect x="{LX - 700}" y="0" width="1100" height="700" fill="url(#cl-wall)" style="animation: hx-breathe 11s ease-in-out infinite"></rect>'
             f'<ellipse cx="{LX - 20}" cy="{LY + 40}" rx="240" ry="240" fill="url(#cl-glow)" style="animation: hx-chinese-flick 6.7s linear infinite"></ellipse>')
    dust = ''
    for _ in range(22):
        t = rnd.uniform(0.05, 0.95)
        x = 1300 * (1 - t) + rnd.uniform(1090, 1250) * t + rnd.uniform(-20, 20)
        y = 318 * (1 - t) + rnd.uniform(390, 420) * t
        dur = rnd.uniform(14, 26)
        dust += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(0.6, 1.3))}" fill="#ffe8c0" fill-opacity="{rnd.uniform(0.35, 0.8):.2f}" '
                 f'style="animation: hx-float {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></circle>')

    # the visitor outside: two feet darkening the light under the door
    feet = (f'<defs><clipPath id="cl-gap"><rect x="{DOX0 + 4}" y="{FL - 14}" width="{DOX1 - DOX0 - 8}" height="20"></rect></clipPath></defs>'
            f'<g clip-path="url(#cl-gap)"><g style="animation: hx-chinese-feet 24s ease-in-out infinite">'
            f'<rect x="{(DOX0 + DOX1) / 2 - 46}" y="{FL - 5}" width="34" height="7" rx="3" fill="#0d0907" opacity="0.85"></rect>'
            f'<rect x="{(DOX0 + DOX1) / 2 + 6}" y="{FL - 5}" width="34" height="7" rx="3" fill="#0d0907" opacity="0.85"></rect></g></g>')
    # cold light through the slot while it is pushed open
    slotl = (f'<g style="animation: hx-chinese-slot 24s linear infinite"><rect x="{SLX0 + 2}" y="{SLY + 1}" width="{SLX1 - SLX0 - 4}" height="5" fill="#c8dbe6"></rect>'
             f'<rect x="{SLX0 - 6}" y="{SLY - 4}" width="{SLX1 - SLX0 + 12}" height="16" fill="#9fc0d6" opacity="0.25"></rect></g>')
    # outgoing answer, sliding into the slot; incoming question, sliding out of it and dropping
    sw, sh = 40, 58
    sx = (SLX0 + SLX1) / 2 - sw / 2
    ans = [LG['ming'], LG['bai']]
    q = [LG['ni'], LG['ming'], LG['bai'], LG['ma']]
    out = (f'<defs><clipPath id="cl-below"><rect x="{SLX0 - 20}" y="{SLY + 6}" width="{SLX1 - SLX0 + 40}" height="120"></rect></clipPath></defs>'
           f'<g clip-path="url(#cl-below)"><g style="animation: hx-chinese-out 24s linear infinite">'
           + slip(sx, SLY + 4, sw, sh, 0, ans, paper='#efe2c4') + '</g></g>')
    inc = (f'<g clip-path="url(#cl-below)"><g style="animation: hx-chinese-in 24s ease-in infinite">'
           f'<g style="transform-box: fill-box; transform-origin: 50% 100%; animation: hx-chinese-land 24s ease-in infinite">'
           f'<g style="animation: hx-chinese-inf 24s linear infinite">' + slip(sx - 2, SLY + 4, sw + 4, sh + 6, 0, q, paper='#e9dcbd') + '</g></g></g></g>'
           # the tray's front lip, over the landing slip
           '<polygon points="1232,394 1350,394 1352,404 1230,404" fill="#4a2e18"></polygon>'
           '<rect x="1230" y="394" width="122" height="1.4" fill="#f0c080" opacity="0.6"></rect>')
    arm = right_arm(MX, MY, LG, ans)
    return dict(base=b, layers=[light + dust, feet + slotl + out + inc + arm], holes={}, bg=META['bg'])


# ------------------------------------------------------------------ the man
HEAD = [(-28, -228), (-22, -250), (0, -260), (24, -254), (36, -236), (38, -212), (32, -192), (18, -182), (-6, -182), (-24, -192), (-32, -210)]
TORSO = [(-24, -176), (-58, -170), (-74, -156), (-74, -128), (-64, -96), (-58, -60), (-58, -20), (-64, 4), (66, 4), (60, -20), (60, -60), (64, -96),
         (76, -130), (78, -156), (62, -172), (30, -178)]
L_SLEEVE = [(-58, -172), (-84, -164), (-96, -142), (-94, -118), (-80, -108), (-66, -122), (-62, -150)]
L_FORE = [(-86, -128), (-72, -170), (-50, -214), (-36, -232), (-24, -220), (-44, -180), (-62, -124)]


def man(MX, MY):
    o = f'<g transform="translate({MX} {MY})">'
    o += ('<defs><linearGradient id="cb-fig" x1="-100" y1="0" x2="100" y2="0" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#000" stop-opacity="0.55"></stop><stop offset="0.6" stop-color="#000" stop-opacity="0.1"></stop><stop offset="1" stop-color="#fff" stop-opacity="0.12"></stop></linearGradient>'
          f'<clipPath id="cb-torso"><path d="{smooth(TORSO)}"></path></clipPath>'
          f'<clipPath id="cb-head"><path d="{smooth(HEAD)}"></path></clipPath>'
          f'<clipPath id="cb-ls"><path d="{smooth(L_SLEEVE)}"></path></clipPath></defs>')
    # left forearm raised to the temple (behind the head), shirt sleeve rolled
    o += f'<path d="{smooth(L_FORE)}" fill="#7c6a54"></path>'
    o += f'<path d="M -40,-206 C -36,-222 -30,-232 -22,-236 C -14,-232 -16,-216 -26,-204 Z" fill="#8a5a3c"></path>'
    # torso: dark waistcoat back
    o += f'<path d="{smooth(TORSO)}" fill="#2a2420"></path>'
    o += (f'<g clip-path="url(#cb-torso)"><rect x="-100" y="-200" width="200" height="220" fill="url(#cb-fig)"></rect>'
          '<path d="M 70,-170 C 82,-140 72,-80 66,0" fill="none" stroke="#e0a060" stroke-width="10" stroke-opacity="0.35" filter="url(#cb-b5)"></path>'
          '<path d="M 2,-176 C 4,-120 2,-60 2,4" fill="none" stroke="#120d0a" stroke-width="1.6" stroke-opacity="0.8"></path>'
          '<path d="M -56,-58 L -4,-62 M 8,-62 L 58,-58" stroke="#3c342c" stroke-width="5"></path><rect x="-6" y="-66" width="12" height="9" fill="none" stroke="#8a7550" stroke-width="1.4"></rect>'
          '<rect x="-100" y="-200" width="200" height="220" fill="#fff" filter="url(#cb-cloth)" opacity="0.35"></rect></g>')
    # left sleeve (upper arm)
    o += f'<path d="{smooth(L_SLEEVE)}" fill="#6e5e4c"></path>'
    o += f'<g clip-path="url(#cb-ls)"><path d="M -60,-168 C -80,-150 -86,-128 -78,-110" stroke="#2a221a" stroke-width="7" stroke-opacity="0.6" fill="none" filter="url(#cb-b2)"></path></g>'
    # collar and nape
    o += '<path d="M -18,-186 C -6,-190 14,-190 26,-186 L 28,-174 C 14,-178 -6,-178 -20,-174 Z" fill="#d8cbb0"></path>'
    o += '<path d="M -14,-196 C -4,-198 12,-198 22,-194 L 24,-186 C 12,-189 -4,-189 -16,-186 Z" fill="#8a5a3c"></path>'
    # head (back), hair
    o += f'<path d="{smooth(HEAD)}" fill="#2a1d14"></path>'
    o += (f'<g clip-path="url(#cb-head)"><ellipse cx="30" cy="-226" rx="22" ry="34" fill="#a0602e" opacity="0.5" filter="url(#cb-b5)"></ellipse>'
          '<ellipse cx="-20" cy="-210" rx="24" ry="40" fill="#000" opacity="0.35" filter="url(#cb-b5)"></ellipse></g>')
    o += '<path d="M 34,-222 C 42,-224 44,-212 40,-202 C 37,-198 34,-200 33,-204 Z" fill="#b06a40"></path>'   # ear
    # fingers of the left hand in the hair
    o += '<path d="M -36,-232 C -32,-244 -24,-250 -16,-248 M -34,-224 C -28,-236 -20,-242 -12,-240" stroke="#9a6a48" stroke-width="5" stroke-linecap="round" fill="none"></path>'
    # chair back: rail and spindles in front of the lower back
    o += '<path d="M -78,-122 C -30,-132 40,-132 86,-120 L 86,-110 C 40,-121 -30,-121 -78,-112 Z" fill="#3a2414"></path>'
    o += '<path d="M -78,-122 C -30,-132 40,-132 86,-120" stroke="#d29a62" stroke-width="1.4" stroke-opacity="0.6" fill="none"></path>'
    for x in (-70, -36, 4, 44, 78):
        o += f'<path d="M {x},-116 L {x + (1 if x > 0 else -1)},12" stroke="#3a2414" stroke-width="{8 if abs(x) > 60 else 5}"></path>'
        o += f'<path d="M {x + 2},-116 L {x + 3},12" stroke="#d29a62" stroke-width="1" stroke-opacity="0.35"></path>'
    o += '<path d="M -84,10 L 92,10 L 96,22 L -88,22 Z" fill="#2e1c10"></path><path d="M -84,10 L 92,10" stroke="#c08a58" stroke-opacity="0.4" stroke-width="1.2"></path>'
    for x in (-80, 86):
        o += f'<path d="M {x},22 L {x + (-3 if x < 0 else 3)},170" stroke="#2a190e" stroke-width="8"></path>'
    o += '</g>'
    return o


R_SLEEVE = [(58, -172), (84, -166), (98, -146), (100, -122), (90, -106), (74, -112), (66, -150)]
R_FORE = [(60, -116), (92, -122), (126, -130), (134, -122), (124, -112), (92, -104), (60, -100)]


def right_arm(MX, MY, LG, ans):
    """The writing arm: forearm, hand, pen and the answer slip (moving), under the upper sleeve (static)."""
    o = ('<defs><linearGradient id="cl-sl" x1="50" y1="0" x2="104" y2="0" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#5e4e3e"></stop><stop offset="0.6" stop-color="#b49a78"></stop><stop offset="1" stop-color="#f0d0a0"></stop></linearGradient>'
         '<linearGradient id="cl-fa" x1="0" y1="-100" x2="0" y2="-132" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#6a4a32"></stop><stop offset="1" stop-color="#d89a66"></stop></linearGradient></defs>')
    o += f'<g transform="translate({MX} {MY})"><g style="animation: hx-chinese-reach 24s ease-in-out infinite">'
    # slip lying under the hand (being written)
    o += (f'<g style="animation: hx-chinese-flat 24s linear infinite"><polygon points="108,-112 150,-112 146,-120 112,-120" fill="#e9dcbe"></polygon>'
          + ''.join(f'<rect x="{f(118 + k * 7.5)}" y="-117" width="5" height="1.6" fill="#1d140e" opacity="0.7"></rect>' for k in range(2)) + '</g>')
    # slip held up to the slot
    o += (f'<g style="animation: hx-chinese-held 24s linear infinite">'
          + slip(116, -176, 40, 58, -4, ans, paper='#efe2c4') + '</g>')
    o += f'<path d="{smooth(R_FORE)}" fill="url(#cl-fa)"></path>'
    o += '<path d="M 60,-114 C 80,-120 104,-126 126,-130" stroke="#ffd29a" stroke-width="1.6" stroke-opacity="0.6" fill="none"></path>'
    o += ('<g style="animation: hx-chinese-write 1.7s ease-in-out infinite">'
          '<path d="M 118,-128 C 128,-136 142,-134 146,-126 C 148,-118 140,-112 130,-112 C 122,-112 116,-118 118,-128 Z" fill="#c88a5a"></path>'
          '<path d="M 128,-134 C 138,-138 146,-132 146,-126" stroke="#ffd8a8" stroke-width="1.6" stroke-opacity="0.7" fill="none"></path>'
          '<path d="M 134,-118 L 150,-150" stroke="#1a120c" stroke-width="2.4" stroke-linecap="round"></path>'
          '<path d="M 135,-121 L 149,-148" stroke="#e8c080" stroke-width="0.8" stroke-opacity="0.6"></path></g>')
    o += '</g>'
    # upper sleeve, static, over the forearm's root
    o += f'<path d="{smooth(R_SLEEVE)}" fill="url(#cl-sl)"></path>'
    o += '<path d="M 84,-166 C 98,-150 102,-130 92,-108" stroke="#fff0d0" stroke-width="2" stroke-opacity="0.5" fill="none"></path>'
    o += '<path d="M 70,-160 C 76,-140 78,-124 72,-112" stroke="#3a2c20" stroke-width="2" stroke-opacity="0.5" fill="none"></path>'
    o += '</g>'
    return o
