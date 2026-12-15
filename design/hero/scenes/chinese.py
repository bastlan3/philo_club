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
KEYFRAMES = """@keyframes hx-chinese-reach{0%,55%{transform:translate(0,0)}62%,66%{transform:translate(20px,-26px)}73%,100%{transform:translate(0,0)}}@keyframes hx-chinese-flat{0%,56%{opacity:1}58%,75%{opacity:0}79%,100%{opacity:1}}@keyframes hx-chinese-held{0%,56%{opacity:0}59%,65.8%{opacity:1}66%,100%{opacity:0}}
@keyframes hx-chinese-out{0%,65.8%{opacity:0;transform:translateY(0)}66%{opacity:1;transform:translateY(0)}71%{opacity:1;transform:translateY(-30px)}71.2%,100%{opacity:0;transform:translateY(-30px)}}@keyframes hx-chinese-in{0%,77%{transform:translateY(-30px)}83%,100%{transform:translateY(0)}}@keyframes hx-chinese-inf{0%,77%{opacity:0}77.3%,96%{opacity:1}100%{opacity:0}}
@keyframes hx-chinese-land{0%,86%{transform:scaleY(1)}88.5%,100%{transform:scaleY(.25)}}@keyframes hx-chinese-feet{0%,28%{transform:translateX(-260px)}36%,64%{transform:translateX(0)}68%,72%{transform:translateX(12px)}76%,88%{transform:translateX(-4px)}97%,100%{transform:translateX(300px)}}
@keyframes hx-chinese-slot{0%,65%,72%,77%,87%,100%{opacity:0}67%,70%,79%,85%{opacity:1}}@keyframes hx-chinese-write{0%,100%{transform:translate(0,0)}20%{transform:translate(1.6px,-.8px)}40%{transform:translate(3px,.4px)}55%{transform:translate(1.2px,1px)}75%{transform:translate(4px,-.6px)}90%{transform:translate(2px,.6px)}}
@keyframes hx-chinese-trace{0%,100%{transform:translate(0,0)}58%,62%{transform:translate(9px,-1px)}70%{transform:translate(-1px,5px)}84%{transform:translate(0,0)}}@keyframes hx-chinese-lift{0%,78.5%,89%,100%{transform:rotate(0);opacity:0}79%{transform:rotate(0);opacity:1}81%{transform:rotate(16deg)}83.5%{transform:rotate(5deg)}85.5%{transform:rotate(9deg)}88%{transform:rotate(0);opacity:1}}
@keyframes hx-chinese-flick{0%,100%{opacity:.86}4%{opacity:.7}6%{opacity:.92}31%{opacity:.84}33%{opacity:.62}34%{opacity:.9}61%{opacity:.88}74%{opacity:.8}76%{opacity:.95}}"""

# ------------------------------------------------------------------ geometry
VPX, VPY = 1000, 300        # vanishing point (eye level, 1.15 m)
FL = 590                    # back wall meets the floor
K = 252                     # px per metre on the back wall
LX, LY = 996, 296           # the bulb, under the lamp shade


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


def slip_row(x, y, w, h, glyphs, paper, ink=0.8):
    """A wide slip with characters written in a row."""
    gs = min(h * 0.7, (w - 6) / (len(glyphs) * 1.08))
    x0 = x + (w - gs * 1.08 * len(glyphs) + gs * 0.08) / 2
    o = f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{paper}"></rect>'
    o += f'<rect x="{f(x)}" y="{f(y + h - 1.4)}" width="{f(w)}" height="1.4" fill="#000" opacity="0.18"></rect>'
    return o + ''.join(use(g, x0 + i * gs * 1.08, y + (h - gs) / 2, gs / 100, fill='#1d140e', op=ink) for i, g in enumerate(glyphs))


def slip(x, y, w, h, rot, glyphs=None, ink=0.75, paper='#e4d6b8'):
    """A paper slip (top-left x,y) with an optional list of (glyph id) in a column."""
    o = f'<g transform="rotate({f(rot)} {f(x + w / 2)} {f(y + h / 2)})">'
    o += f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{paper}"></rect>'
    if glyphs:
        gs = min(w * 0.62, (h - 4) / (len(glyphs) * 1.12))
        o += column(dict(enumerate(glyphs)), range(len(glyphs)), x + (w - gs) / 2, y + 2.5, gs, fill='#1d140e', op=ink)
    return o + '</g>'


# ------------------------------------------------------------------ the scene
DOX0, DOX1 = 1190, 1390                     # door (wall plane)
SLX0, SLX1, SLY = 1250, 1330, 356           # letter slot (opening top edge)
MX, MY = 1140, 532                          # the man's seat
TX, TY = 20, -26                            # the reach: hand from the desk to the slot
SW, SH = 50, 26                             # answer slip size at the slot
SLIP_C, SLIP_C2 = '#c68c4c', '#b98044'     # slip paper as the lamp lights it there
OSX = (SLX0 + SLX1) / 2 - SW / 2


def scene(rnd):
    sB = sd(0.34)       # bookcase front
    sD = sd(0.62)       # desk front
    DX0, DX1 = 900, 1380
    DY = wy(0.76)
    DOY = wy(2.05)

    gdefs, G = glyph_defs(rnd, 'cb', 18)
    d = '<defs>' + GRAIN + gdefs
    d += ('<filter id="cb-plaster" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.011 0.017" numOctaves="5" seed="11"></feTurbulence>'
          '<feDiffuseLighting surfaceScale="2.6" lighting-color="#fff"><feDistantLight azimuth="200" elevation="52"></feDistantLight></feDiffuseLighting>'
          '<feComponentTransfer><feFuncR type="linear" slope="0.42" intercept="0.62"></feFuncR><feFuncG type="linear" slope="0.42" intercept="0.62"></feFuncG><feFuncB type="linear" slope="0.42" intercept="0.62"></feFuncB></feComponentTransfer></filter>'
          '<filter id="cb-grainv" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.25 0.006" numOctaves="3" seed="4"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.05  0 0 0 0 0.02  0 0 -2.4 0 1.25"></feColorMatrix></filter>'
          '<filter id="cb-grainh" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.3" numOctaves="3" seed="9"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.05  0 0 0 0 0.02  0 0 -2.4 0 1.25"></feColorMatrix></filter>'
          '<filter id="cb-cloth" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="2" seed="2"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.2 0.75"></feColorMatrix></filter>'
          '<filter id="cb-hair" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9 0.12" numOctaves="2" seed="5"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.75  0 0 0 0 0.6  0 0 0 0 0.45  0 0 0 -2 1.1"></feColorMatrix></filter>'
          '<filter id="cb-b1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>'
          '<filter id="cb-b2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2"></feGaussianBlur></filter>'
          '<filter id="cb-b5" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="5"></feGaussianBlur></filter>'
          '<filter id="cb-b12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"></feGaussianBlur></filter>'
          '<filter id="cb-b30" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="30"></feGaussianBlur></filter>'
          '<linearGradient id="cb-spine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity="0.5"></stop><stop offset="0.22" stop-color="#fff" stop-opacity="0.12"></stop>'
          '<stop offset="0.5" stop-color="#fff" stop-opacity="0.04"></stop><stop offset="0.8" stop-color="#000" stop-opacity="0.12"></stop><stop offset="1" stop-color="#000" stop-opacity="0.55"></stop></linearGradient>'
          '<linearGradient id="cb-sv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.12"></stop><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.45"></stop></linearGradient>'
          # light: multiply map, falls off from the lamp
          f'<radialGradient id="cb-lmap" cx="{LX + 110}" cy="{LY + 70}" r="1050" fx="{LX + 40}" fy="{LY + 50}" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#fff4e0"></stop><stop offset="0.1" stop-color="#f6d29c"></stop><stop offset="0.24" stop-color="#c08a54"></stop>'
          '<stop offset="0.42" stop-color="#62412a"></stop><stop offset="0.66" stop-color="#311f13"></stop><stop offset="1" stop-color="#170e09"></stop></radialGradient>'
          f'<radialGradient id="cb-glow" cx="{LX + 20}" cy="{LY + 40}" r="300" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#ffcf8a" stop-opacity="0.5"></stop><stop offset="0.35" stop-color="#ff9e48" stop-opacity="0.14"></stop><stop offset="1" stop-color="#ff8a30" stop-opacity="0"></stop></radialGradient>'
          '<radialGradient id="cb-vig" cx="1120" cy="360" r="1000" gradientUnits="userSpaceOnUse"><stop offset="0.42" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.6"></stop></radialGradient>'
          '<linearGradient id="cb-wall" x1="0" y1="0" x2="0" y2="590" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5e4838"></stop><stop offset="1" stop-color="#86684c"></stop></linearGradient>'
          '<linearGradient id="cb-floor" x1="0" y1="590" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5a3e28"></stop><stop offset="1" stop-color="#3a271a"></stop></linearGradient>'
          '<linearGradient id="cb-brass" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5a3c16"></stop><stop offset="0.35" stop-color="#e2b766"></stop><stop offset="0.55" stop-color="#a07a3a"></stop><stop offset="1" stop-color="#3a260e"></stop></linearGradient>'
          '</defs>')
    b = d

    # ---------------- wall
    b += f'<rect width="1600" height="{FL}" fill="url(#cb-wall)"></rect>'
    b += f'<rect width="1600" height="{FL}" fill="#fff" filter="url(#cb-plaster)" style="mix-blend-mode: multiply"></rect>'
    # old stains and a patched crack in the plaster
    b += ('<ellipse cx="1150" cy="150" rx="60" ry="90" fill="#3a2818" opacity="0.18" filter="url(#cb-b30)"></ellipse>'
          '<path d="M 1150,40 C 1146,70 1156,92 1150,120 C 1146,140 1152,160 1147,180" fill="none" stroke="#2a1c12" stroke-width="1" stroke-opacity="0.35"></path>')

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
        bc += poly([P(x + 11, -40, sB), P(x + 14, -40, sB), P(x + 14, FL, sB), P(x + 11, FL, sB)], '#c89060', ' opacity="0.22"')
    bc += f'<rect x="0" y="0" width="1000" height="700" fill="#fff" filter="url(#cb-grainv)" opacity="0.35" clip-path="url(#cb-bcclip)"></rect>'
    # a library ladder leaning on the bookcase
    la, lb = P(700, -40, sB + 0.05), P(760, FL, sB + 0.16)
    bc += (f'<path d="M {f(la[0])},{f(la[1])} L {f(lb[0])},{f(lb[1] + 40)} M {f(la[0] + 52)},{f(la[1])} L {f(lb[0] + 60)},{f(lb[1] + 40)}" stroke="#4a2e18" stroke-width="7"></path>'
           f'<path d="M {f(la[0] + 3)},{f(la[1])} L {f(lb[0] + 3)},{f(lb[1] + 40)} M {f(la[0] + 55)},{f(la[1])} L {f(lb[0] + 63)},{f(lb[1] + 40)}" stroke="#c08850" stroke-width="1.2" stroke-opacity="0.35"></path>')
    for k in range(12):
        t = k / 11
        x = la[0] + (lb[0] - la[0]) * t; y = la[1] + (lb[1] + 40 - la[1]) * t
        bc += f'<rect x="{f(x)}" y="{f(y)}" width="{f(52 + 8 * t)}" height="4.5" fill="#3e2614"></rect><rect x="{f(x)}" y="{f(y)}" width="{f(52 + 8 * t)}" height="1" fill="#c08850" opacity="0.3"></rect>'
    b += f'<defs><filter id="cb-soft" x="-2%" y="-2%" width="104%" height="104%"><feGaussianBlur stdDeviation="0.7"></feGaussianBlur></filter><clipPath id="cb-bcclip"><polygon points="{pts([P(BX0, -40, sB), P(BX1, -40, sB), P(BX1, FL, sB), P(BX0, FL, sB)])}"></polygon></clipPath></defs>' + f'<g filter="url(#cb-soft)">{bc}</g>'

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
    rc += poly([P(RX0, -40, 1), P(RX0, FL, 1), P(RX0, FL, sB), P(RX0, -40, sB)], '#3a2416')   # its outer left side
    rc += poly([P(RX0 - 14, -40, sB), P(RX0, -40, sB), P(RX0, FL, sB), P(RX0 - 14, FL, sB)], '#5a3a24')
    b += rc

    # ---------------- pigeonhole rack for sorted slips, on the wall above the desk
    pr = ''
    PX0, PX1, PY0, PY1, sP = 906, 1122, 116, 236, sd(0.22)
    pr += f'<rect x="{PX0 - 4}" y="{PY0 + 4}" width="{PX1 - PX0 + 16}" height="{PY1 - PY0 + 10}" fill="#000" opacity="0.45" filter="url(#cb-b5)"></rect>'
    pr += poly([P(PX0, PY0, sP), P(PX1, PY0, sP), P(PX1, PY1, sP), P(PX0, PY1, sP)], '#4e321c')
    cols, rows = 6, 3
    cw = (PX1 - PX0 - 8) / cols; ch = (PY1 - PY0 - 8) / rows
    for r in range(rows):
        for c in range(cols):
            x0 = PX0 + 4 + c * cw + 2; y0 = PY0 + 4 + r * ch + 2
            a, e = P(x0, y0, sP), P(x0 + cw - 4, y0 + ch - 4, sP)
            pr += f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(e[0] - a[0])}" height="{f(e[1] - a[1])}" fill="#140c07"></rect>'
            pr += f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(e[0] - a[0])}" height="5" fill="#000" opacity="0.5"></rect>'
            n = rnd.choice([0, 3, 5, 8, 10, 12])
            xx = a[0] + rnd.uniform(2, 6); lean = rnd.uniform(-10, 10)
            for k in range(n):
                hh = rnd.uniform(14, 26)
                if xx > e[0] - 4:
                    break
                pr += (f'<rect x="{f(xx)}" y="{f(e[1] - hh)}" width="1.6" height="{f(hh)}" fill="{rnd.choice(["#b8a684", "#cdbd9c", "#a8987a", "#d6c6a4"])}" '
                       f'transform="rotate({f(lean + rnd.uniform(-3, 3))} {f(xx)} {f(e[1])})"></rect>')
                xx += rnd.uniform(1.8, 3.6)
            if n and rnd.random() < 0.5:     # one slip lying flat on top, its characters showing
                pr += (f'<rect x="{f(a[0] + 4)}" y="{f(e[1] - 30)}" width="{f(e[0] - a[0] - 10)}" height="9" fill="#cdbd9c" transform="rotate({f(rnd.uniform(-8, 8))} {f(a[0] + 10)} {f(e[1] - 26)})"></rect>')
            # little brass label holder under each hole
            pr += f'<rect x="{f((a[0] + e[0]) / 2 - 7)}" y="{f(e[1] + 1)}" width="14" height="4" fill="#a8844a" opacity="0.7"></rect>'
    pr += f'<rect x="{f(P(PX0, PY0, sP)[0])}" y="{f(P(PX0, PY0, sP)[1])}" width="{f(P(PX1, 0, sP)[0] - P(PX0, 0, sP)[0])}" height="2" fill="#d8a870" opacity="0.4"></rect>'
    b += pr

    # ---------------- door with letter slot
    dr = ''
    dr += f'<rect x="{DOX0 - 22}" y="{DOY - 22}" width="{DOX1 - DOX0 + 44}" height="{FL - DOY + 22}" fill="#4a301e"></rect>'   # architrave
    dr += f'<rect x="{DOX0 - 22}" y="{DOY - 22}" width="{DOX1 - DOX0 + 44}" height="3" fill="#d6a874" opacity="0.3"></rect>'
    dr += f'<rect x="{DOX0 - 22}" y="{DOY - 22}" width="3" height="{FL - DOY + 22}" fill="#d6a874" opacity="0.25"></rect>'
    dr += f'<rect x="{DOX0 - 6}" y="{DOY - 6}" width="{DOX1 - DOX0 + 12}" height="{FL - DOY + 6}" fill="#1c120b"></rect>'
    dr += f'<rect x="{DOX0}" y="{DOY}" width="{DOX1 - DOX0}" height="{FL - DOY}" fill="#5c3a22"></rect>'
    dr += f'<rect x="{DOX0}" y="{DOY}" width="{DOX1 - DOX0}" height="{FL - DOY}" fill="#fff" filter="url(#cb-grainv)" opacity="0.55"></rect>'
    for (px0, py0, px1, py1) in [(DOX0 + 22, DOY + 24, DOX1 - 22, DOY + 200), (DOX0 + 22, SLY + 40, DOX1 - 22, FL - 30)]:
        dr += (f'<rect x="{px0}" y="{f(py0)}" width="{px1 - px0}" height="{f(py1 - py0)}" fill="#4b2f1b"></rect>'
               f'<rect x="{px0}" y="{f(py0)}" width="{px1 - px0}" height="{f(py1 - py0)}" fill="#fff" filter="url(#cb-grainv)" opacity="0.4"></rect>'
               f'<path d="M {px1},{f(py0)} L {px0},{f(py0)} L {px0},{f(py1)}" fill="none" stroke="#e0b07a" stroke-width="1.6" stroke-opacity="0.3"></path>'
               f'<path d="M {px0},{f(py1)} L {px1},{f(py1)} L {px1},{f(py0)}" fill="none" stroke="#1a0f08" stroke-width="3" stroke-opacity="0.7"></path>')
    # notice pinned to the door: the house rules, in tiny print
    dr += ('<g transform="rotate(-2 1300 180)"><rect x="1262" y="138" width="78" height="96" fill="#000" opacity="0.4" filter="url(#cb-b2)" transform="translate(3 4)"></rect>'
           '<rect x="1262" y="138" width="78" height="96" fill="#d9c9a6"></rect>')
    for ln in range(12):
        x = 1269
        while x < 1332:
            ww = rnd.uniform(3, 10)
            dr += f'<rect x="{f(x)}" y="{150 + ln * 6.6}" width="{f(min(ww, 1333 - x))}" height="1.3" fill="#3a2a1c" opacity="0.55"></rect>'
            x += ww + 2
    dr += '<circle cx="1301" cy="142" r="2" fill="#7a2a1a"></circle></g>'
    # letter plate and slot
    dr += (f'<rect x="{SLX0 - 14}" y="{SLY - 13}" width="{SLX1 - SLX0 + 28}" height="34" rx="3" fill="url(#cb-brass)"></rect>'
           f'<rect x="{SLX0 - 14}" y="{SLY - 13}" width="{SLX1 - SLX0 + 28}" height="1.6" fill="#ffe0a0" opacity="0.6"></rect>'
           f'<rect x="{SLX0}" y="{SLY}" width="{SLX1 - SLX0}" height="8" rx="1.5" fill="#0c0705"></rect>'
           f'<rect x="{SLX0}" y="{SLY + 7}" width="{SLX1 - SLX0}" height="1.4" fill="#ffd690" opacity="0.7"></rect>'
           f'<circle cx="{SLX0 - 8}" cy="{SLY + 4}" r="1.8" fill="#3a2610"></circle><circle cx="{SLX1 + 8}" cy="{SLY + 4}" r="1.8" fill="#3a2610"></circle>'
           f'<rect x="{SLX0 - 14}" y="{SLY + 21}" width="{SLX1 - SLX0 + 28}" height="5" fill="#000" opacity="0.4" filter="url(#cb-b2)"></rect>')
    # cold light from outside: the gap under the door
    dr += (f'<rect x="{DOX0 + 4}" y="{FL - 3.5}" width="{DOX1 - DOX0 - 8}" height="3.5" fill="#bcd0dc" opacity="0.9"></rect>'
           f'<rect x="{DOX0 - 10}" y="{FL - 10}" width="{DOX1 - DOX0 + 20}" height="22" fill="#8fb0c6" opacity="0.28" filter="url(#cb-b5)"></rect>')
    b += dr

    # ---------------- skirting and floor
    b += f'<rect x="0" y="{FL - 16}" width="{DOX0 - 22}" height="16" fill="#3e2918"></rect><rect x="{DOX1 + 22}" y="{FL - 16}" width="400" height="16" fill="#3e2918"></rect>'
    b += f'<rect y="{FL}" width="1600" height="{700 - FL}" fill="url(#cb-floor)"></rect>'
    fl = ''
    for i in range(-40, 70):
        x = -600 + i * 34 + rnd.uniform(-2, 2)
        x2 = VPX + (x - VPX) * (700 - VPY) / (FL - VPY)
        fl += f'<line x1="{f(x)}" y1="{FL}" x2="{f(x2)}" y2="700" stroke="#1a0f08" stroke-opacity="0.55" stroke-width="1.2"></line>'
    b += fl + f'<rect y="{FL}" width="1600" height="110" fill="#fff" filter="url(#cb-grainv)" opacity="0.3"></rect>'
    b += f'<rect x="0" y="{FL - 2}" width="1600" height="8" fill="#000" opacity="0.4" filter="url(#cb-b2)"></rect>'
    # the cold light spilling a little onto the floor boards under the door
    b += f'<ellipse cx="{(DOX0 + DOX1) / 2}" cy="{FL + 6}" rx="110" ry="7" fill="#9ab8cc" opacity="0.16" filter="url(#cb-b5)"></ellipse>'
    # dropped slips on the floor
    for (x, y, r) in [(1300, 664, 12), (1230, 690, -20), (980, 650, 30), (1470, 640, 4)]:
        b += f'<g transform="translate({x} {y}) rotate({r}) scale(1 0.32)"><rect x="-16" y="-26" width="32" height="48" fill="#8a7458"></rect>' \
             f'{column(G, [rnd.randrange(18) for _ in range(3)], -6, -20, 12, fill="#1d140e", op=0.5)}</g>'
    b += f'<ellipse cx="{MX + 60}" cy="690" rx="170" ry="26" fill="#000" opacity="0.5" filter="url(#cb-b12)"></ellipse>'
    # waste basket of discarded slips
    b += ('<path d="M 1440,642 L 1500,642 L 1494,700 L 1446,700 Z" fill="#3a2a1a"></path>'
          '<ellipse cx="1470" cy="642" rx="30" ry="6" fill="#1a110a"></ellipse>')
    for k in range(6):
        b += f'<ellipse cx="{1452 + k * 7}" cy="{639 - (k % 2) * 3}" rx="7" ry="4" fill="#cbbb98" transform="rotate({k * 23} {1452 + k * 7} 639)"></ellipse>'
    b += ''.join(f'<path d="M {1442 + k * 6},{642} L {1448 + k * 5.4},700" stroke="#1a110a" stroke-width="1.2" stroke-opacity="0.6"></path>' for k in range(10))

    # ---------------- desk (against the door)
    dk = ''
    tl, tr, fr, fl_ = P(DX0, DY, 1), P(DX1, DY, 1), P(DX1, DY, sD), P(DX0, DY, sD)
    dk += poly([P(DX0, DY, 1), P(DX1, DY, 1), P(DX1, FL, 1), P(DX0, FL, 1)], '#000', ' opacity="0.42"')
    for x in (DX0, DX1 - 14):
        dk += poly([P(x, DY, 1), P(x + 14, DY, 1), P(x + 14, FL, 1), P(x, FL, 1)], '#2a1a10')
    for x in (DX0 + 4, DX1 - 22):
        a, c = P(x, DY + 20, sD - 0.01), P(x + 18, FL, sD - 0.01)
        dk += f'<rect x="{f(a[0])}" y="{f(a[1])}" width="{f(c[0] - a[0])}" height="{f(c[1] - a[1])}" fill="#3c2616"></rect>'
        dk += f'<rect x="{f(a[0] + 1)}" y="{f(a[1])}" width="3" height="{f(c[1] - a[1])}" fill="#d29a62" opacity="0.25"></rect>'
    a1, a2 = P(DX0, DY + 4, sD), P(DX1, DY + 26, sD)
    dk += f'<rect x="{f(a1[0])}" y="{f(a1[1])}" width="{f(a2[0] - a1[0])}" height="{f(a2[1] - a1[1])}" fill="#4a2e1b"></rect>'
    dk += f'<rect x="{f(a1[0])}" y="{f(a1[1])}" width="{f(a2[0] - a1[0])}" height="{f(a2[1] - a1[1])}" fill="#fff" filter="url(#cb-grainh)" opacity="0.5"></rect>'
    for (u0, u1) in [(DX0 + 20, DX0 + 150), (DX1 - 150, DX1 - 20)]:
        dr0, dr1 = P(u0, DY + 8, sD), P(u1, DY + 23, sD)
        dk += (f'<rect x="{f(dr0[0])}" y="{f(dr0[1])}" width="{f(dr1[0] - dr0[0])}" height="{f(dr1[1] - dr0[1])}" fill="none" stroke="#1a0f08" stroke-width="1.2" stroke-opacity="0.7"></rect>'
               f'<circle cx="{f((dr0[0] + dr1[0]) / 2)}" cy="{f((dr0[1] + dr1[1]) / 2)}" r="2.6" fill="#a7783c"></circle>')
    dk += poly([tl, tr, fr, fl_], '#6a4226')
    dk += f'<g clip-path="url(#cb-top)"><rect x="800" y="380" width="800" height="60" fill="#fff" filter="url(#cb-grainh)" opacity="0.5"></rect>' \
          f'<rect x="1150" y="396" width="140" height="20" fill="#2a1a10" opacity="0.25" filter="url(#cb-b5)"></rect></g>'  # worn, ink-stained patch
    dk += poly([fl_, fr, P(DX1, DY + 4, sD), P(DX0, DY + 4, sD)], '#7a4e2c')
    dk += f'<line x1="{f(fl_[0])}" y1="{f(fl_[1])}" x2="{f(fr[0])}" y2="{f(fr[1])}" stroke="#f0c088" stroke-opacity="0.45" stroke-width="1.2"></line>'
    b += f'<defs><clipPath id="cb-top"><polygon points="{pts([tl, tr, fr, fl_])}"></polygon></clipPath></defs>' + dk

    # ---------------- things on the desk
    it = ''
    # stack of rulebooks at the left end, behind the lamp
    yy = DY + 14
    for k, (bw, bh, dx) in enumerate([(74, 20, 0), (70, 17, 4), (76, 22, -3), (66, 15, 6), (72, 19, 2)]):
        x0 = 888 + dx
        col = BOOK_COLS[[0, 2, 4, 6, 9][k]]
        it += (f'<rect x="{x0}" y="{f(yy - bh)}" width="{bw}" height="{bh}" rx="2" fill="{col}"></rect>'
               f'<rect x="{x0}" y="{f(yy - bh)}" width="{bw}" height="{bh}" rx="2" fill="url(#cb-sv)"></rect>'
               f'<rect x="{x0 + bw - 7}" y="{f(yy - bh + 2)}" width="5" height="{bh - 4}" fill="#e8d8b4" opacity="0.5"></rect>'
               f'<rect x="{x0 + 10}" y="{f(yy - bh * 0.62)}" width="22" height="{f(bh * 0.3)}" fill="#cdb98e" opacity="0.7"></rect>')
        yy -= bh
    # book stand with the open rulebook
    bx0, bx1, by0, by1 = 980, 1104, 322, 398
    mid = (bx0 + bx1) / 2
    it += (f'<polygon points="{bx0 + 6},{by1 + 6} {bx1 + 30},{by1 + 6} {bx1 + 40},{by1 + 14} {bx0 + 14},{by1 + 14}" fill="#000" opacity="0.4" filter="url(#cb-b2)"></polygon>'
           f'<polygon points="{bx0 + 8},{by1 + 2} {bx1 - 8},{by1 + 2} {bx1 - 12},{by1 + 10} {bx0 + 12},{by1 + 10}" fill="#3a2414"></polygon>'
           f'<path d="M {bx0},{by0 + 8} Q {mid - 30},{by0 - 6} {mid},{by0 + 4} Q {mid + 30},{by0 - 6} {bx1},{by0 + 8} L {bx1 + 2},{by1} '
           f'Q {mid + 30},{by1 - 8} {mid},{by1 + 2} Q {mid - 30},{by1 - 8} {bx0 - 2},{by1} Z" fill="#2c1a10"></path>')
    # page edges (a thick book), then the pages
    for k in range(4):
        it += (f'<path d="M {bx0 + 3 + k * 0.6},{by1 - 2 - k * 1.4} Q {mid - 30},{by1 - 9 - k * 1.4} {mid},{by1 - k * 1.4} Q {mid + 30},{by1 - 9 - k * 1.4} {bx1 - 3 - k * 0.6},{by1 - 2 - k * 1.4}" '
               f'fill="none" stroke="{["#cbb994", "#e0d0ae"][k % 2]}" stroke-width="1.2"></path>')
    it += (f'<path d="M {bx0 + 3},{by0 + 8} Q {mid - 30},{by0 - 3} {mid},{by0 + 6} Q {mid + 30},{by0 - 3} {bx1 - 3},{by0 + 8} L {bx1 - 2},{by1 - 7} '
           f'Q {mid + 30},{by1 - 14} {mid},{by1 - 5} Q {mid - 30},{by1 - 14} {bx0 + 2},{by1 - 7} Z" fill="#eadcbc"></path>'
           f'<path d="M {mid},{by0 + 6} L {mid},{by1 - 5}" stroke="#5a4630" stroke-width="3" stroke-opacity="0.45" filter="url(#cb-b1)"></path>'
           f'<path d="M {mid + 2},{by0 + 8} Q {mid + 30},{by0 + 2} {bx1 - 4},{by0 + 10} L {bx1 - 3},{by1 - 8} Q {mid + 30},{by1 - 15} {mid + 2},{by1 - 6} Z" fill="#000" opacity="0.06"></path>')
    for side in (0, 1):
        px0 = bx0 + 9 if side == 0 else mid + 6
        for ln in range(11):
            ly = by0 + 11 + ln * 6.2 + (2 if side else 0) * math.sin(ln / 3)
            x = px0
            xe = px0 + 45
            if ln in (0, 6):        # rule headings: a character pair, an arrow, a character
                it += use(G[rnd.randrange(18)], x, ly - 3, 0.055, fill='#1d140e', op=0.9) + use(G[rnd.randrange(18)], x + 6, ly - 3, 0.055, fill='#1d140e', op=0.9)
                it += f'<path d="M {f(x + 14)},{f(ly)} L {f(x + 24)},{f(ly)} M {f(x + 21)},{f(ly - 2)} L {f(x + 24)},{f(ly)} L {f(x + 21)},{f(ly + 2)}" stroke="#5a1a10" stroke-width="0.8" fill="none"></path>'
                it += use(G[rnd.randrange(18)], x + 27, ly - 3, 0.055, fill='#5a1a10', op=0.9)
                continue
            while x < xe:
                if rnd.random() < 0.16:
                    it += use(G[rnd.randrange(18)], x, ly - 2.4, 0.045, fill='#1d140e', op=0.85)
                    x += 5.6
                else:
                    ww = rnd.uniform(3, 9)
                    it += f'<rect x="{f(x)}" y="{f(ly)}" width="{f(min(ww, xe - x))}" height="1.1" fill="#4a3a2a" opacity="0.6"></rect>'
                    x += ww + 1.8
    # pencil ticks in the margin
    it += f'<path d="M {bx1 - 8},{by0 + 20} l 2,2 l 3,-5 M {bx1 - 8},{by0 + 40} l 2,2 l 3,-5" stroke="#4a4a50" stroke-width="0.7" fill="none"></path>'
    # in-tray under the slot, with a pile of question slips
    it += '<polygon points="1238,404 1344,404 1350,394 1232,394" fill="#3a2414"></polygon>'
    for k in range(7):
        it += (f'<polygon points="{1242 + k * 0.6},{396.5 - k * 0.9} {1340 - k * 0.4},{396.8 - k * 0.9} {1336 - k * 0.6},{392 - k * 0.9} {1246 + k * 0.4},{392 - k * 0.9}" '
               f'fill="{["#dccdae", "#e4d6b8", "#d6c6a4"][k % 3]}"></polygon>')
    it += ('<polygon points="1232,394 1350,394 1352,404 1230,404" fill="#5c3a20"></polygon>'
           '<rect x="1230" y="394" width="122" height="1.4" fill="#f0c080" opacity="0.5"></rect>')
    # card index box, right end
    it += ('<rect x="1362" y="408" width="70" height="4" fill="#000" opacity="0.4" filter="url(#cb-b2)"></rect>'
           '<polygon points="1362,408 1428,408 1428,376 1362,376" fill="#5e3a20"></polygon>'
           '<polygon points="1362,376 1428,376 1424,370 1366,370" fill="#7a4e2a"></polygon>'
           '<rect x="1388" y="388" width="16" height="7" fill="#b08a4c" opacity="0.8"></rect><rect x="1391" y="390" width="10" height="3" fill="#e2d3b2"></rect>')
    for k in range(10):
        it += f'<rect x="{1366 + k * 6}" y="{360 + (k * 7 % 4)}" width="5" height="16" fill="{["#e2d3b2", "#d4c39e"][k % 2]}"></rect>'
    it += '<rect x="1398" y="354" width="6" height="22" fill="#9a4a30"></rect>'     # a coloured index tab
    # answer slips spiked, ink pot, pencils
    it += '<rect x="1438" y="408" width="20" height="4" rx="2" fill="#2a1a10"></rect><rect x="1447" y="370" width="1.6" height="40" fill="#a08050"></rect>'
    for k in range(7):     # spent question slips on the spike, flat paper seen nearly edge-on
        yk = 403 - k * 3.2
        it += (f'<path d="M {f(1436 + k % 2 * 2)},{f(yk + 1.2)} L {f(1460 - k % 3)},{f(yk - 0.8)} L {f(1461 - k % 3)},{f(yk + 0.8)} L {f(1437 + k % 2 * 2)},{f(yk + 2.6)} Z" '
               f'fill="{["#b8a27c", "#c8b28a", "#a89270"][k % 3]}" transform="rotate({f(rnd.uniform(-9, 9))} 1448 {f(yk)})"></path>')
    it += ('<path d="M 1186,414 L 1192,400 L 1206,400 L 1212,414 Z" fill="#1b1410"></path>'
           '<ellipse cx="1199" cy="400" rx="7" ry="2" fill="#0a0705"></ellipse><rect x="1194" y="393" width="10" height="7" fill="#241a12"></rect>'
           '<path d="M 1189,412 L 1194,402" stroke="#ffd8a0" stroke-opacity="0.35" stroke-width="1.2"></path>'
           '<path d="M 1108,414 L 1166,408" stroke="#2a3a2a" stroke-width="2.4" stroke-linecap="round"></path><path d="M 1108,413 L 1166,407" stroke="#e8c080" stroke-width="0.6" stroke-opacity="0.5"></path>')
    # loose slips under the lamp, a crumpled one, ink stains
    for (x, y, r, keys) in [(918, 417, -6, 3), (956, 421, 9, 2), (1404, 420, -14, 3)]:
        it += (f'<g transform="translate({x} {y}) rotate({r}) scale(1 0.34)"><rect x="-17" y="-24" width="34" height="48" fill="#b89c72"></rect>'
               f'{column(G, [rnd.randrange(18) for _ in range(keys)], -6, -20, 12, fill="#1d140e", op=0.75)}</g>')
    it += ('<path d="M 1418,404 C 1414,398 1420,392 1428,394 C 1436,392 1438,400 1434,404 C 1430,408 1420,408 1418,404 Z" fill="#b8a07a"></path>'
           '<path d="M 1420,400 L 1428,398 M 1424,404 L 1432,398" stroke="#5a4630" stroke-width="0.8"></path>'
           '<ellipse cx="1176" cy="416" rx="7" ry="1.6" fill="#0e0806" opacity="0.6"></ellipse><ellipse cx="1214" cy="419" rx="4" ry="1" fill="#0e0806" opacity="0.5"></ellipse>')
    b += it
    # tally marks scratched into the plaster beside the door: he has been here a long time
    tl_ = ''
    for row in range(4):
        for grp in range(3 if row < 3 else 1):
            x0 = 1136 + grp * 11; y0 = 196 + row * 17
            for k in range(4):
                xx = x0 + k * 2.4 + rnd.uniform(-0.4, 0.4)
                tl_ += f'<path d="M {f(xx)},{f(y0 + rnd.uniform(-1, 1))} l {f(rnd.uniform(-0.8, 0.8))},{f(11 + rnd.uniform(-1.5, 1.5))}"></path>'
            tl_ += f'<path d="M {f(x0 - 2)},{f(y0 + 9)} l 11,-6"></path>'
    b += (f'<g stroke="#1a0e06" stroke-width="1" stroke-opacity="0.35" fill="none" transform="translate(0.7 0.7)">{tl_}</g>'
          f'<g stroke="#d8b088" stroke-width="0.7" stroke-opacity="0.22" fill="none">{tl_}</g>')

    # ---------------- lamp: brass stand, green enamel shade over the book
    A, O = (962, 254), (992, 291.5)
    lp = (f'<ellipse cx="946" cy="414" rx="34" ry="7" fill="#000" opacity="0.5" filter="url(#cb-b2)"></ellipse>'
          '<ellipse cx="944" cy="410" rx="28" ry="6.5" fill="#4a3012"></ellipse><ellipse cx="944" cy="408" rx="26" ry="5.5" fill="#a07a3a"></ellipse>'
          '<ellipse cx="952" cy="406.5" rx="12" ry="2" fill="#ffe0a0" opacity="0.6"></ellipse>'
          '<path d="M 944,406 C 944,370 946,310 960,262" fill="none" stroke="#5a3c16" stroke-width="5" stroke-linecap="round"></path>'
          '<path d="M 946,406 C 946,370 948,310 962,262" fill="none" stroke="#ffd890" stroke-width="1.4" stroke-opacity="0.7"></path>'
          '<path d="M 955.8,259 L 968.2,249 L 1012.1,275.3 L 971.5,307.5 Z" fill="#1d3226"></path>'
          '<path d="M 968.2,249 L 1012.1,275.3 L 1000,284 L 962,256 Z" fill="#5a8a68" opacity="0.45"></path>'
          '<ellipse cx="992" cy="291.5" rx="26" ry="7" transform="rotate(-38.5 992 291.5)" fill="#3a2a14"></ellipse>'
          '<ellipse cx="993" cy="292.5" rx="24" ry="5" transform="rotate(-38.5 993 292.5)" fill="#fff4d8"></ellipse>'
          '<ellipse cx="995" cy="294" rx="12" ry="7" transform="rotate(-38.5 995 294)" fill="#fff" filter="url(#cb-b2)"></ellipse>'
          '<circle cx="962" cy="254" r="5" fill="#a07a3a"></circle><circle cx="961" cy="253" r="2" fill="#ffe0a0" opacity="0.6"></circle>'
          '<path d="M 944,404 C 936,420 928,430 918,440" stroke="#1a120c" stroke-width="1.6" fill="none"></path>')    # flex
    b += lp

    # ---------------- the man (seen from behind), chair
    b += man(rnd)

    # ---------------- light
    b += '<rect width="1600" height="700" fill="url(#cb-lmap)" style="mix-blend-mode: multiply"></rect>'
    # the shade stops light going up: a soft shadow over the rack and wall above the lamp
    b += '<path d="M 950,262 L 1016,270 L 1180,-40 L 800,-40 Z" fill="#000" opacity="0.38" filter="url(#cb-b30)"></path>'
    b += '<rect width="1600" height="700" fill="url(#cb-glow)" style="mix-blend-mode: screen"></rect>'
    # the beam from the shade onto the book
    b += '<path d="M 972,306 L 1012,276 L 1130,380 L 1000,412 Z" fill="#ffd9a0" opacity="0.12" filter="url(#cb-b12)"></path>'
    b += ('<filter id="cb-mottle" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.007 0.011" numOctaves="4" seed="21"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.5  0 0 0 0 0.42  0 0 0 0 0.34  1.6 0 0 0 -0.55"></feColorMatrix></filter>'
          '<rect width="1600" height="700" fill="#fff" filter="url(#cb-mottle)" opacity="0.5" style="mix-blend-mode: soft-light"></rect>')
    b += ('<ellipse cx="1040" cy="356" rx="70" ry="36" fill="#ffe2b0" opacity="0.22" filter="url(#cb-b12)" style="mix-blend-mode: screen"></ellipse>'
          '<ellipse cx="996" cy="296" rx="22" ry="14" fill="#fff0d0" opacity="0.5" filter="url(#cb-b5)" style="mix-blend-mode: screen"></ellipse>')
    b += '<rect width="1600" height="700" fill="url(#cb-vig)"></rect>' + grain_rect() + grain_rect()

    # ================= animated layers
    lg, LG = glyph_defs(rnd, 'cl', 4, 11)
    light = (f'<defs>{lg}<radialGradient id="cl-glow" cx="{LX + 20}" cy="{LY + 40}" r="230" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#ffd8a0" stop-opacity="0.26"></stop><stop offset="0.5" stop-color="#ffb060" stop-opacity="0.07"></stop><stop offset="1" stop-color="#ff9a40" stop-opacity="0"></stop></radialGradient>'
             f'<radialGradient id="cl-wall" cx="{LX + 80}" cy="{LY + 20}" r="560" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#ffb870" stop-opacity="0.11"></stop><stop offset="1" stop-color="#ffb870" stop-opacity="0"></stop></radialGradient></defs>'
             f'<rect x="{LX - 480}" y="0" width="1100" height="700" fill="url(#cl-wall)" style="animation: hx-breathe 11s ease-in-out infinite"></rect>'
             f'<ellipse cx="{LX + 20}" cy="{LY + 40}" rx="230" ry="230" fill="url(#cl-glow)" style="animation: hx-chinese-flick 6.7s linear infinite"></ellipse>')
    dust = ''
    for _ in range(22):
        t = rnd.uniform(0.05, 0.95)
        x = 995 * (1 - t) + rnd.uniform(1000, 1120) * t + rnd.uniform(-18, 18)
        y = 296 * (1 - t) + rnd.uniform(380, 410) * t
        dur = rnd.uniform(14, 26)
        dust += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(0.6, 1.3))}" fill="#ffe8c0" fill-opacity="{rnd.uniform(0.35, 0.8):.2f}" '
                 f'style="animation: hx-float {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></circle>')

    # the visitor outside: two feet darkening the light under the door
    feet = (f'<defs><clipPath id="cl-gap"><rect x="{DOX0 + 4}" y="{FL - 14}" width="{DOX1 - DOX0 - 8}" height="20"></rect></clipPath></defs>'
            f'<g clip-path="url(#cl-gap)"><g style="animation: hx-chinese-feet 24s ease-in-out infinite">'
            f'<rect x="{(DOX0 + DOX1) / 2 - 46}" y="{FL - 5}" width="34" height="7" rx="3" fill="#0d0907" opacity="0.85"></rect>'
            f'<rect x="{(DOX0 + DOX1) / 2 + 6}" y="{FL - 5}" width="34" height="7" rx="3" fill="#0d0907" opacity="0.85"></rect></g></g>')
    slotl = (f'<g style="animation: hx-chinese-slot 24s linear infinite"><rect x="{SLX0 + 2}" y="{SLY + 1}" width="{SLX1 - SLX0 - 4}" height="5" fill="#c8dbe6"></rect>'
             f'<rect x="{SLX0 - 6}" y="{SLY - 4}" width="{SLX1 - SLX0 + 12}" height="16" fill="#9fc0d6" opacity="0.25"></rect></g>')
    ans = [LG['ming'], LG['bai']]
    q = [LG['ni'], LG['ming'], LG['bai'], LG['ma']]
    out = (f'<defs><clipPath id="cl-below"><rect x="{SLX0 - 20}" y="{SLY + 6}" width="{SLX1 - SLX0 + 40}" height="80"></rect></clipPath></defs>'
           f'<g clip-path="url(#cl-below)"><g style="animation: hx-chinese-out 24s linear infinite">'
           + slip_row(OSX, SLY + 7, SW, SH, ans, SLIP_C) + '</g></g>')
    inc = (f'<g clip-path="url(#cl-below)"><g style="animation: hx-chinese-in 24s ease-in-out infinite">'
           f'<g style="transform-box: fill-box; transform-origin: 50% 100%; animation: hx-chinese-land 24s ease-in infinite">'
           f'<g style="animation: hx-chinese-inf 24s linear infinite">' + slip_row((SLX0 + SLX1) / 2 - 35, SLY + 7, 70, 27, q, SLIP_C2) + '</g></g></g></g>')
    arm = right_arm(ans)
    return dict(base=b, layers=[light + dust, feet + slotl + out + inc + page_lift() + left_hand() + arm], holes={}, bg=META['bg'])


# ------------------------------------------------------------------ the man, from behind (relative to MX, MY)
HEAD = [(-31, -232), (-24, -254), (-2, -264), (20, -258), (32, -240), (33, -216), (27, -196), (14, -186), (-8, -185), (-24, -194), (-31, -212)]
FACE = [(-27, -228), (-36, -218), (-39, -204), (-36, -192), (-26, -184), (-14, -182), (-20, -200), (-25, -216)]
TORSO = [(-22, -180), (-54, -174), (-72, -160), (-74, -132), (-64, -98), (-58, -60), (-58, -20), (-64, 4), (66, 4), (60, -20), (60, -60), (64, -98),
         (74, -132), (74, -160), (58, -176), (24, -181)]
L_SLEEVE = [(-52, -176), (-80, -168), (-96, -146), (-98, -120), (-86, -106), (-70, -118), (-62, -150)]
L_FORE = [(-102, -136), (-96, -158), (-88, -174), (-78, -180), (-72, -172), (-82, -156), (-90, -130)]


def man(rnd):
    o = f'<g transform="translate({MX} {MY})">'
    o += ('<defs><linearGradient id="cb-fig" x1="-100" y1="0" x2="100" y2="0" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#fff" stop-opacity="0.1"></stop><stop offset="0.4" stop-color="#000" stop-opacity="0.05"></stop><stop offset="1" stop-color="#000" stop-opacity="0.55"></stop></linearGradient>'
          f'<clipPath id="cb-torso"><path d="{smooth(TORSO)}"></path></clipPath>'
          f'<clipPath id="cb-head"><path d="{smooth(HEAD)}"></path></clipPath>'
          f'<clipPath id="cb-face"><path d="{smooth(FACE)}"></path></clipPath>'
          f'<clipPath id="cb-ls"><path d="{smooth(L_SLEEVE)}"></path></clipPath></defs>')
    # left forearm reaching forward to the book, finger on a line of the rules
    o += f'<path d="{smooth(L_FORE)}" fill="#a88e70"></path>'
    o += '<path d="M -100,-140 C -96,-156 -90,-170 -84,-178" stroke="#ffe2b0" stroke-width="2" stroke-opacity="0.55" fill="none"></path>'
    # torso: dark waistcoat with a satin back, lit from the left
    o += f'<path d="{smooth(TORSO)}" fill="#2e2822"></path>'
    o += (f'<g clip-path="url(#cb-torso)"><rect x="-100" y="-200" width="200" height="220" fill="url(#cb-fig)"></rect>'
          '<path d="M -70,-168 C -80,-140 -70,-80 -64,0" fill="none" stroke="#f0b070" stroke-width="12" stroke-opacity="0.3" filter="url(#cb-b5)"></path>'
          '<path d="M -40,-170 C -50,-150 -46,-120 -30,-104" fill="none" stroke="#c89060" stroke-width="16" stroke-opacity="0.16" filter="url(#cb-b5)"></path>'   # shoulder blade
          '<path d="M 40,-170 C 50,-150 46,-120 30,-104" fill="none" stroke="#000" stroke-width="16" stroke-opacity="0.25" filter="url(#cb-b5)"></path>'
          '<path d="M 2,-180 C 4,-120 2,-60 2,4" fill="none" stroke="#120d0a" stroke-width="1.6" stroke-opacity="0.8"></path>'
          '<path d="M -20,-130 C -10,-118 -12,-96 -16,-80 M 26,-136 C 16,-120 18,-100 20,-84" fill="none" stroke="#000" stroke-width="3" stroke-opacity="0.35" filter="url(#cb-b2)"></path>'
          '<path d="M -56,-58 L -4,-62 M 8,-62 L 58,-58" stroke="#3a322a" stroke-width="5"></path><path d="M -56,-60 L -4,-64" stroke="#d8a070" stroke-width="1" stroke-opacity="0.35"></path>'
          '<rect x="-6" y="-66" width="12" height="9" fill="none" stroke="#a88a58" stroke-width="1.4"></rect>'
          '<rect x="-100" y="-200" width="200" height="220" fill="#fff" filter="url(#cb-cloth)" opacity="0.3"></rect></g>')
    # left sleeve (upper arm), white shirt in lamp light
    o += f'<path d="{smooth(L_SLEEVE)}" fill="#c8b394"></path>'
    o += (f'<g clip-path="url(#cb-ls)"><path d="M -64,-170 C -78,-150 -78,-128 -70,-110" stroke="#3a2c20" stroke-width="12" stroke-opacity="0.55" fill="none" filter="url(#cb-b5)"></path>'
          '<path d="M -86,-160 C -98,-144 -98,-124 -92,-110" stroke="#fff0d4" stroke-width="5" stroke-opacity="0.55" fill="none" filter="url(#cb-b2)"></path>'
          '<path d="M -88,-140 C -82,-136 -78,-130 -76,-122 M -92,-126 C -86,-124 -82,-118 -80,-112" stroke="#6a5038" stroke-width="1.6" stroke-opacity="0.6" fill="none" filter="url(#cb-b1)"></path></g>')
    o += '<path d="M -98,-124 C -94,-114 -88,-108 -84,-106 L -90,-118 Z" fill="#8a7458"></path>'     # rolled cuff edge
    # collar, nape, the lit edge of the cheek (he looks down at the book, to his left)
    o += '<path d="M -20,-190 C -6,-194 14,-194 26,-190 L 28,-178 C 14,-182 -6,-182 -22,-178 Z" fill="#d8cbb0"></path>'
    o += '<path d="M -20,-190 C -6,-194 14,-194 26,-190" stroke="#fff" stroke-opacity="0.3" stroke-width="1" fill="none"></path>'
    o += '<path d="M -16,-200 C -4,-203 12,-203 22,-198 L 24,-190 C 12,-193 -4,-193 -18,-190 Z" fill="#7a5038"></path>'
    o += f'<path d="{smooth(FACE)}" fill="#b07a54"></path>'
    o += f'<g clip-path="url(#cb-face)"><path d="M -36,-222 C -42,-206 -40,-192 -30,-184" stroke="#ffd0a0" stroke-width="5" stroke-opacity="0.65" fill="none" filter="url(#cb-b2)"></path></g>'
    # head, hair (dark, grey at the side)
    o += f'<path d="{smooth(HEAD)}" fill="#2c2018"></path>'
    o += (f'<g clip-path="url(#cb-head)"><rect x="-40" y="-270" width="80" height="90" fill="#fff" filter="url(#cb-hair)" opacity="0.16"></rect>'
          '<ellipse cx="-24" cy="-236" rx="18" ry="30" fill="#c89060" opacity="0.55" filter="url(#cb-b5)"></ellipse>'
          '<ellipse cx="-10" cy="-258" rx="24" ry="8" fill="#e0a870" opacity="0.35" filter="url(#cb-b2)"></ellipse>'
          '<ellipse cx="26" cy="-214" rx="20" ry="36" fill="#000" opacity="0.45" filter="url(#cb-b5)"></ellipse>'
          '<path d="M -28,-214 C -26,-204 -22,-196 -16,-190" stroke="#8a8070" stroke-width="5" stroke-opacity="0.45" fill="none" filter="url(#cb-b1)"></path></g>')
    for k in range(16):      # hair strands at the edges
        a = math.radians(rnd.uniform(200, 340))
        x0, y0 = 31 * math.cos(a), -224 + 38 * math.sin(a)
        o += f'<path d="M {f(x0)},{f(y0)} q {f(rnd.uniform(-3, 3))},{f(rnd.uniform(-5, 5))} {f(rnd.uniform(-6, 6))},{f(rnd.uniform(4, 10))}" stroke="{rnd.choice(["#4a3828", "#6a5644", "#2a1e16"])}" stroke-width="1" fill="none" opacity="0.7"></path>'
    o += ('<path d="M -29,-222 C -36,-224 -38,-212 -35,-203 C -33,-199 -30,-200 -29,-204 Z" fill="#c08458"></path>'     # ear
          '<path d="M -32,-218 C -35,-214 -34,-208 -32,-206" stroke="#6a3a22" stroke-width="1.2" fill="none"></path>'
          '<path d="M -35,-221 C -38,-214 -38,-206 -35,-202" stroke="#ffd8a8" stroke-width="1.2" stroke-opacity="0.7" fill="none"></path>')
    # chair back: rail and spindles in front of the lower back
    o += '<path d="M -80,-122 C -30,-132 40,-132 86,-120 L 86,-110 C 40,-121 -30,-121 -80,-112 Z" fill="#3a2414"></path>'
    o += '<path d="M -80,-122 C -30,-132 40,-132 86,-120" stroke="#e0a868" stroke-width="1.4" stroke-opacity="0.55" fill="none"></path>'
    for x in (-72, -36, 4, 44, 80):
        o += f'<path d="M {x},-116 L {x + (1 if x > 0 else -1)},12" stroke="#3a2414" stroke-width="{8 if abs(x) > 60 else 5}"></path>'
        o += f'<path d="M {x - 2},-116 L {x - 1},12" stroke="#e0a868" stroke-width="1" stroke-opacity="0.35"></path>'
    o += '<path d="M -86,10 L 92,10 L 96,22 L -90,22 Z" fill="#2e1c10"></path><path d="M -86,10 L 92,10" stroke="#c08a58" stroke-opacity="0.4" stroke-width="1.2"></path>'
    for x in (-82, 88):
        o += f'<path d="M {x},22 L {x + (-3 if x < 0 else 3)},170" stroke="#2a190e" stroke-width="8"></path>'
    o += '<path d="M -40,150 C -36,140 -20,138 -14,146 L -16,156 L -42,156 Z M 20,150 C 24,140 40,138 46,146 L 44,156 L 18,156 Z" fill="#120c08"></path>'   # heels under the chair
    o += '</g>'
    return o


R_SLEEVE = [(54, -177), (80, -170), (96, -150), (98, -124), (90, -108), (76, -114), (66, -150)]
R_FORE = [(70, -96), (82, -118), (90, -132), (100, -136), (104, -128), (96, -112), (88, -90)]


def left_hand():
    """The left hand on the rulebook, a finger following the line it is matching."""
    return (f'<g transform="translate({MX} {MY})"><g style="animation: hx-chinese-trace 7.4s ease-in-out infinite">'
            # curled fingers, back of the hand, then the index finger laid along the line
            '<path d="M -80,-186 C -78,-191 -70,-193 -64,-190 C -61,-187 -62,-183 -66,-182 Z" fill="#94603a"></path>'
            '<path d="M -90,-172 C -90,-180 -84,-186 -74,-187 C -67,-187 -63,-184 -63,-179 C -64,-174 -70,-171 -78,-170 C -84,-169 -89,-169 -90,-172 Z" fill="#b8804e"></path>'
            '<path d="M -66,-184 C -62,-187 -57,-190 -52,-191 C -50,-191 -49,-189 -51,-188 C -55,-186 -60,-183 -64,-180 Z" fill="#be8654"></path>'
            '<path d="M -89,-175 C -87,-182 -81,-186 -73,-187 M -66,-185 C -61,-188 -56,-190 -52,-191" stroke="#ffe0b8" stroke-width="1.1" stroke-opacity="0.75" fill="none"></path>'
            '<path d="M -80,-179 L -70,-181 M -78,-175 L -69,-177" stroke="#7a4a2a" stroke-width="0.7" stroke-opacity="0.45" fill="none"></path>'
            '<path d="M -88,-170 C -80,-168 -70,-170 -64,-176" stroke="#3a2010" stroke-width="1.3" stroke-opacity="0.5" fill="none"></path></g></g>')


def page_lift():
    """A corner of the rulebook's page lifts in the draught when the slot is pushed open."""
    return ('<g style="transform-box: fill-box; transform-origin: 100% 100%; animation: hx-chinese-lift 24s ease-out infinite">'
            '<path d="M 1006,388 Q 994,386 983,391 L 984,368 Q 994,378 1006,388 Z" fill="#e6c894"></path>'
            '<path d="M 984,370 Q 994,379 1005,388" stroke="#7a5a36" stroke-width="0.8" stroke-opacity="0.6" fill="none"></path></g>')


def right_arm(ans):
    """The writing arm: forearm, hand, pen and the answer slip (moving), under the upper sleeve (static)."""
    o = ('<defs><linearGradient id="cl-sl" x1="50" y1="0" x2="100" y2="0" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#b27a46"></stop><stop offset="0.5" stop-color="#7a4e2c"></stop><stop offset="1" stop-color="#3c2412"></stop></linearGradient>'
         '<linearGradient id="cl-fa" x1="70" y1="0" x2="104" y2="0" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#9a6040"></stop><stop offset="1" stop-color="#4a2a16"></stop></linearGradient></defs>')
    o += f'<g transform="translate({MX} {MY})"><g style="animation: hx-chinese-reach 24s ease-in-out infinite">'
    # slip lying under the hand (being written)
    o += ('<g style="animation: hx-chinese-flat 24s linear infinite"><polygon points="80,-114 122,-114 118,-122 84,-122" fill="#b88a58"></polygon>'
          + ''.join(f'<rect x="{f(92 + k * 7.5)}" y="-119" width="5" height="1.6" fill="#1d140e" opacity="0.7"></rect>' for k in range(2)) + '</g>')
    # slip held up to the slot (lands exactly where the slot's slip starts)
    o += ('<g style="animation: hx-chinese-held 24s linear infinite">'
          + slip_row(OSX - TX - MX, SLY + 7 - TY - MY, SW, SH, ans, SLIP_C) + '</g>')
    o += f'<path d="{smooth(R_FORE)}" fill="url(#cl-fa)"></path>'
    o += ('<g style="animation: hx-chinese-write 1.7s ease-in-out infinite">'
          '<path d="M 88,-130 C 92,-140 104,-142 110,-136 C 114,-128 108,-120 100,-120 C 92,-120 86,-124 88,-130 Z" fill="#94603c"></path>'
          '<path d="M 90,-134 C 94,-140 102,-142 106,-140" stroke="#ffd8a8" stroke-width="1.2" stroke-opacity="0.5" fill="none"></path>'
          '<path d="M 104,-124 L 116,-154" stroke="#1a120c" stroke-width="2.2" stroke-linecap="round"></path>'
          '<path d="M 103,-126 L 115,-154" stroke="#e8c080" stroke-width="0.7" stroke-opacity="0.5"></path></g>')
    o += '</g>'
    # upper sleeve, static, over the forearm's root
    o += f'<path d="{smooth(R_SLEEVE)}" fill="url(#cl-sl)"></path>'
    o += '<path d="M 60,-174 C 70,-160 72,-140 70,-118" stroke="#f0c088" stroke-width="2" stroke-opacity="0.4" fill="none"></path>'
    o += '<path d="M 80,-160 C 88,-144 90,-128 86,-112 M 72,-150 C 78,-140 80,-128 78,-118" stroke="#2a2018" stroke-width="1.6" stroke-opacity="0.5" fill="none"></path>'
    o += '<path d="M 76,-114 C 82,-108 88,-106 92,-108 L 90,-116 Z" fill="#5a3a20"></path>'
    o += '</g>'
    return o
