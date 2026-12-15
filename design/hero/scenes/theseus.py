"""The ship of Theseus (Plutarch): hero scene. `scene(rnd)` returns the dict that gen.py renders.

A thirty-oared galley hauled out on a stone slipway at golden hour, half weathered and tarred, half fresh
pale timber. A shipwright adzes a new plank; another plank hangs from a sheerlegs hoist over a gap in the hull."""
import math

from common import *


META = {
    'title': 'The ship of Theseus',
    'source': 'Plutarch, c. 100',
    'line': 'If every plank of a ship is replaced, one by one, is it still the same ship?',
    'alt': ('A Greek thirty-oared galley on a stone slipway at golden hour, its hull a patchwork of dark weathered '
            'planks and fresh pale ones. A new plank sways on a rope hoist over a gap in the hull, a shipwright '
            'swings an adze beside a pile of old timbers, gulls glide and the harbour water glints.'),
    'bg': '#2a2026',
    'phone_x': (858, 1494),
}

# @keyframes used only by this scene, named hx-theseus-*.
KEYFRAMES = """@keyframes hx-theseus-adze{0%{transform:rotate(4deg)}48%{transform:rotate(-62deg)}58%{transform:rotate(-66deg)}68%{transform:rotate(6deg)}72%,100%{transform:rotate(4deg)}}@keyframes hx-theseus-chip{0%,66%{transform:translate(0,0) rotate(0);opacity:0}69%{opacity:1}92%{transform:translate(-14px,-10px) rotate(160deg);opacity:.9}100%{transform:translate(-18px,4px) rotate(220deg);opacity:0}}
@keyframes hx-theseus-swing{0%,100%{transform:rotate(-2.2deg)}50%{transform:rotate(2.4deg)}}@keyframes hx-theseus-lower{0%,100%{transform:translateY(0)}45%,60%{transform:translateY(9px)}}@keyframes hx-theseus-rope{0%,100%{transform:scaleY(1)}45%,60%{transform:scaleY(1.16)}}
@keyframes hx-theseus-glide{0%,100%{transform:translate(0,0) rotate(0)}25%{transform:translate(70px,-16px) rotate(-4deg)}50%{transform:translate(130px,6px) rotate(2deg)}75%{transform:translate(60px,18px) rotate(5deg)}}@keyframes hx-theseus-flex{0%,62%,100%{transform:scaleY(1)}70%{transform:scaleY(-.55)}78%{transform:scaleY(1)}86%{transform:scaleY(-.5)}94%{transform:scaleY(1)}}
@keyframes hx-theseus-flag{0%,100%{transform:skewY(-5deg) scaleX(1)}30%{transform:skewY(4deg) scaleX(.94)}65%{transform:skewY(-2deg) scaleX(1.04)}}@keyframes hx-theseus-lap{0%,100%{transform:translate(0,0);opacity:.15}50%{transform:translate(-6px,2px);opacity:.75}}"""


# ------------------------------------------------------------------ geometry helpers
def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
            u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1])


def sample(segs, n=24):
    """Points along a chain of cubic segments [(p0, p1, p2, p3), ...]."""
    pts = []
    for i, s in enumerate(segs):
        for k in range(0 if i == 0 else 1, n + 1):
            pts.append(bez(*s, k / n))
    return pts


def ribbon(pts, w0, w1, taper=1.0):
    """Filled band along a polyline, width from w0 to w1."""
    n = len(pts)
    L, R = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        t = (i / (n - 1)) ** taper
        w = (w0 + (w1 - w0) * t) / 2
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    pp = L + R[::-1]
    return 'M ' + ' L '.join(f'{f(x)},{f(y)}' for x, y in pp) + ' Z'


def poly(pts, close=True):
    return 'M ' + ' L '.join(f'{f(x)},{f(y)}' for x, y in pts) + (' Z' if close else '')


def interp(table, x):
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
    return table[0][1] if x < table[0][0] else table[-1][1]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the ship (bow to the left)
K = 440                                     # keel line
BOW_G = (892, 372)                          # bow gunwale
STERN_G = (1456, 360)                       # stern gunwale
SHEER = (BOW_G, (1020, 387), (1300, 389), STERN_G)
SHEER_T = sorted(sample([SHEER], 60))
HULL = (f'M {BOW_G[0]},{BOW_G[1]} C 1020,387 1300,389 {STERN_G[0]},{STERN_G[1]} L 1474,358 '
        f'C 1470,398 1434,432 1372,{K} L 934,{K} C 914,438 906,424 904,408 C 902,394 897,382 {BOW_G[0]},{BOW_G[1]} Z')
# stern post: rises from the keel, sweeps up and curls forward over the stern (the aphlaston)
POST = sample([((1372, K - 1), (1442, 432), (1478, 396), (1484, 352)),
               ((1484, 352), (1489, 318), (1492, 290), (1484, 270)),
               ((1484, 270), (1477, 252), (1460, 246), (1450, 256)),
               ((1450, 256), (1443, 263), (1448, 274), (1457, 272))], 18)
NSTRAKE = 8


def sheer_y(x):
    return interp(SHEER_T, x)


def bottom_y(x):
    """Lower guide for the strake lines: the keel, sweeping up into the stem and the stern post."""
    y = K - 0.5
    y -= 26 * smooth((952 - x) / 56)
    y -= 78 * smooth((x - 1352) / 128) ** 1.5
    return y


def strake_y(k, x):
    s = sheer_y(x) + 6           # below the wale
    b = bottom_y(x)
    return b + (s - b) * k / NSTRAKE


def strake_poly(k, x0, x1, step=8):
    xs = [x0 + (x1 - x0) * i / max(1, int((x1 - x0) / step)) for i in range(int((x1 - x0) / step) + 1)]
    top = [(x, strake_y(k + 1, x)) for x in xs]
    bot = [(x, strake_y(k, x)) for x in xs[::-1]]
    return poly(top + bot)


OLD = ['#4a3a2e', '#3f3229', '#54412f', '#382d27', '#4d3c32', '#2f2723']
NEW = ['#d8a764', '#e1b373', '#cc9654', '#dcae6e', '#c99252']


def ship(rnd):
    """Returns (hull svg, list of old-plank paths) for the baked base."""
    o = ''
    segs_old, segs_new = [], []
    gap = None
    for k in range(NSTRAKE):
        x = 900 - rnd.uniform(0, 60)
        while x < 1480:
            ln = rnd.uniform(70, 150)
            x1 = min(1480, x + ln)
            mid = (x + x1) / 2
            pnew = 0.62 - 0.38 * (mid - 900) / 580          # more new timber toward the bow, where the work began
            if k == 5 and 1190 < mid < 1310 and gap is None:
                gap = (x, x1)
            elif rnd.random() < pnew:
                segs_new.append((k, x, x1, rnd.choice(NEW)))
            else:
                segs_old.append((k, x, x1, rnd.choice(OLD)))
            x = x1
    return segs_old, segs_new, gap


def figure_body():
    """The shipwright, local coords: feet on y=0, facing left (toward the bow), bent over the plank.
    Body without the arms (they swing the adze in an animated layer)."""
    legs_tunic = [(-12.5, 0), (-9.5, -1), (-8.6, -9), (-9.8, -16.5), (-8.2, -20.5),   # front shin, knee
                  (-6.6, -22.5), (-9, -23.5), (-13.5, -30), (-15.6, -36), (-17, -42),   # tunic hem front, chest
                  (-17.4, -45.5), (-15.4, -47.6), (-10.6, -48.2), (-6, -46.8), (-1, -44), (3.4, -40),  # shoulders, back
                  (6.6, -35), (8.4, -30), (9.6, -24.4), (10.4, -21.4),                  # back of tunic
                  (9.2, -20.6), (9.8, -14), (11.4, -6), (12.6, -1), (15.6, 0), (9.8, 0.4), (8, -6),   # rear leg
                  (6.6, -12.4), (2.6, -18), (-2.6, -15), (-5.4, -9), (-5.8, -1), (-5, 0.4)]
    return catmull(legs_tunic)


FIG = figure_body()
HEAD = (-18.6, -51.6)
SHOULDER = (-12.6, -44.4)
# arms + adze, drawn at the shoulder (0,0) in the strike pose: both hands on the haft, blade on the plank
ARMS = ('M -1.6,-2.6 C -5,-1 -8.6,3.6 -10.6,8.4 C -11.6,11 -12.2,13.6 -12.6,15.4 L -9.6,16.4 C -8.6,13.4 -7.2,10.8 -5.4,8 '
        'C -3.6,5 -0.6,1.6 2.2,0.4 Z '
        'M 1.6,-1.6 C -0.4,2.6 -2.6,7 -4.6,11.6 C -5.4,13.4 -6.4,16.4 -7,18 L -4.2,18.6 C -3.2,16.4 -2.4,14 -1.2,11.6 '
        'C 0.6,7.6 2.8,3.6 4.6,0.6 Z')
HAFT = 'M -14.4,12 L -3.6,22.6 L -2.4,21.4 L -13.2,10.8 Z'
BLADE = 'M -15.6,10.6 C -18.4,13 -20.4,16.6 -21.2,21.4 L -19.6,21.6 C -18.8,18.2 -17.2,15.2 -14.4,12.6 Z'


def scene(rnd):
    H = 364                    # sea horizon
    PT, PF, PB = 446, 470, 508  # slipway: back edge, front edge, foot of the front face
    WX, WY = 1006, PF - 1      # shipwright's feet
    AX, AY = 1250, 270         # apex of the sheerlegs
    d = '<defs>' + GRAIN + f'''
<linearGradient id="ts-sky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#2a2a40"></stop><stop offset="0.3" stop-color="#5b4b5c"></stop><stop offset="0.58" stop-color="#b07d66"></stop><stop offset="0.82" stop-color="#e8ad72"></stop><stop offset="1" stop-color="#f7d79c"></stop></linearGradient>
<radialGradient id="ts-sun" cx="-60" cy="300" r="900" gradientUnits="userSpaceOnUse" gradientTransform="translate(-60 300) scale(1.3 0.62) translate(60 -300)">
<stop offset="0" stop-color="#fff0c8" stop-opacity="0.95"></stop><stop offset="0.16" stop-color="#ffcf88" stop-opacity="0.6"></stop><stop offset="0.5" stop-color="#f09a5c" stop-opacity="0.2"></stop><stop offset="1" stop-color="#f09a5c" stop-opacity="0"></stop></radialGradient>
<linearGradient id="ts-sea" x1="0" y1="{H}" x2="0" y2="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#efc58e"></stop><stop offset="0.08" stop-color="#c79a7c"></stop><stop offset="0.35" stop-color="#6f6c78"></stop><stop offset="1" stop-color="#1f2631"></stop></linearGradient>
<linearGradient id="ts-seaL" x1="0" y1="0" x2="1600" y2="0" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#ffd9a0" stop-opacity="0.55"></stop><stop offset="0.45" stop-color="#ffd9a0" stop-opacity="0.1"></stop><stop offset="1" stop-color="#ffd9a0" stop-opacity="0"></stop></linearGradient>
<linearGradient id="ts-fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.4" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>
<filter id="ts-cl1" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0014 0.011" numOctaves="5" seed="12"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.42  0 0 0 0 0.33  0 0 0 0 0.40  2.5 0 0 0 -1.1"></feColorMatrix></filter>
<filter id="ts-cl2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0018 0.02" numOctaves="5" seed="4"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.8  0 0 0 0 0.56  2.7 0 0 0 -1.28"></feColorMatrix></filter>
<mask id="ts-m1" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="10" width="1600" height="260" fill="url(#ts-fade)"></rect></mask>
<mask id="ts-m2" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="200" width="1600" height="160" fill="url(#ts-fade)"></rect></mask>
<filter id="ts-wv1" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.28" numOctaves="3" seed="31"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.11  0 0 0 0 0.16  1.9 0 0 0 -0.9"></feColorMatrix></filter>
<filter id="ts-wv2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.003 0.09" numOctaves="3" seed="32"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.08  0 0 0 0 0.09  0 0 0 0 0.13  1.8 0 0 0 -0.86"></feColorMatrix></filter>
<filter id="ts-wv3" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.005 0.16" numOctaves="2" seed="34"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.86  0 0 0 0 0.62  1.7 0 0 0 -0.9"></feColorMatrix></filter>
<mask id="ts-w1" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="{H}" width="1600" height="90" fill="url(#ts-fade)"></rect></mask>
<mask id="ts-w2" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="{H + 40}" width="1600" height="300" fill="url(#ts-fade)"></rect></mask>
<filter id="ts-grainw" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.016 0.42" numOctaves="3" seed="8"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.12  0 0 0 0 0.08  0 0 0 0 0.05  2.2 0 0 0 -0.95"></feColorMatrix></filter>
<filter id="ts-salt" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.03 0.09" numOctaves="4" seed="17"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.86  0 0 0 0 0.84  0 0 0 0 0.78  3.2 0 0 0 -1.55"></feColorMatrix></filter>
<filter id="ts-stone" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.06 0.09" numOctaves="4" seed="23"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.16  0 0 0 0 0.11  0 0 0 0 0.08  2 0 0 0 -0.82"></feColorMatrix></filter>
<linearGradient id="ts-hullsh" x1="0" y1="352" x2="0" y2="{K}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#fff0d0" stop-opacity="0.16"></stop><stop offset="0.35" stop-color="#1a0f0a" stop-opacity="0"></stop><stop offset="1" stop-color="#120a08" stop-opacity="0.62"></stop></linearGradient>
<linearGradient id="ts-hullx" x1="880" y1="0" x2="1490" y2="0" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#ffb86a" stop-opacity="0.22"></stop><stop offset="0.4" stop-color="#ffb86a" stop-opacity="0"></stop><stop offset="0.82" stop-color="#1c1014" stop-opacity="0.12"></stop><stop offset="1" stop-color="#1c1014" stop-opacity="0.42"></stop></linearGradient>
<linearGradient id="ts-face" x1="0" y1="{PF}" x2="0" y2="{PB}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#b38a62"></stop><stop offset="1" stop-color="#6f5442"></stop></linearGradient>
<linearGradient id="ts-top" x1="0" y1="{PT}" x2="0" y2="{PF}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#8e7461"></stop><stop offset="1" stop-color="#c49b70"></stop></linearGradient>
<linearGradient id="ts-lightx" x1="0" y1="0" x2="1600" y2="0" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#ffc47a" stop-opacity="0.3"></stop><stop offset="0.6" stop-color="#ffc47a" stop-opacity="0"></stop><stop offset="1" stop-color="#2a1a24" stop-opacity="0.25"></stop></linearGradient>
<filter id="ts-b1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>
<filter id="ts-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2"></feGaussianBlur></filter>
<filter id="ts-b4" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4"></feGaussianBlur></filter>
<filter id="ts-b12" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="12"></feGaussianBlur></filter>
<filter id="ts-refl" x="-5%" y="-10%" width="110%" height="130%"><feTurbulence type="fractalNoise" baseFrequency="0.01 0.22" numOctaves="2" seed="5" result="t"></feTurbulence>
<feDisplacementMap in="SourceGraphic" in2="t" scale="14" xChannelSelector="R" yChannelSelector="G"></feDisplacementMap><feGaussianBlur stdDeviation="0.8"></feGaussianBlur></filter>
<radialGradient id="ts-vig" cx="980" cy="330" r="1000" gradientUnits="userSpaceOnUse"><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.55"></stop></radialGradient>
<clipPath id="ts-hull"><path d="{HULL}"></path></clipPath>
</defs>'''
    b = d
    # ---- sky
    b += f'<rect width="1600" height="{H + 2}" fill="url(#ts-sky)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#ts-cl1)" mask="url(#ts-m1)"></rect>'
    b += f'<rect width="1600" height="{H + 2}" fill="url(#ts-sun)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#ts-cl2)" mask="url(#ts-m2)" opacity="0.75"></rect>'
    # ---- far shore: hazy hills with the Acropolis rock, a low headland on the left
    hills = [(-20, H), (60, H - 14), (180, H - 22), (300, H - 12), (380, H - 4), (470, H - 2), (540, H - 18), (590, H - 34),
             (660, H - 38), (740, H - 36), (790, H - 20), (860, H - 12), (980, H - 26), (1120, H - 40), (1260, H - 30),
             (1380, H - 46), (1500, H - 34), (1620, H - 20), (1620, H + 2), (-20, H + 2)]
    b += f'<path d="{catmull(hills[:-2], closed=False)} L 1620,{H + 2} L -20,{H + 2} Z" fill="#b58d8a" opacity="0.75" filter="url(#ts-b2)"></path>'
    # the temple on the rock, hazy
    tx, ty = 690, H - 38
    temple = f'<rect x="{tx - 34}" y="{ty - 3}" width="68" height="3" fill="#a5807f"></rect>'
    for i in range(9):
        cx = tx - 30 + i * 7.5
        temple += f'<rect x="{f(cx - 1.2)}" y="{ty - 15}" width="2.4" height="12" fill="#a5807f"></rect>'
    temple += f'<path d="M {tx - 35},{ty - 15} L {tx + 35},{ty - 15} L {tx + 35},{ty - 18} L {tx},{ty - 25} L {tx - 35},{ty - 18} Z" fill="#a5807f"></path>'
    b += f'<g opacity="0.9" filter="url(#ts-b1)">{temple}</g>'
    near = [(-20, H + 1), (40, H - 6), (120, H - 10), (210, H - 6), (290, H)]
    b += f'<path d="{catmull(near, closed=False)} L 290,{H + 2} L -20,{H + 2} Z" fill="#8a6670" filter="url(#ts-b1)"></path>'
    # ---- sea
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#ts-sea)"></rect>'
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#ts-seaL)"></rect>'
    b += (f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#ts-wv1)" mask="url(#ts-w1)" opacity="0.6"></rect>'
          f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#ts-wv2)" mask="url(#ts-w2)" opacity="0.8"></rect>'
          f'<rect y="{H}" width="900" height="{700 - H}" fill="#fff" filter="url(#ts-wv3)" mask="url(#ts-w1)" opacity="0.5"></rect>')
    b += f'<rect x="0" y="{H - 1.5}" width="1600" height="3" fill="#ffe3b0" opacity="0.45" filter="url(#ts-b1)"></rect>'

    # ---- the slipway: top surface, front face of ashlar blocks, a ramp into the sea at the left
    b += f'<path d="M 812,{PT} L 1620,{PT} L 1620,{PF} L 790,{PF} Z" fill="url(#ts-top)"></path>'
    b += f'<path d="M 790,{PF} L 1620,{PF} L 1620,{PB} L 748,{PB} L 760,{PF + 14} Z" fill="url(#ts-face)"></path>'
    b += f'<path d="M 812,{PT} L 790,{PF} L 760,{PF + 14} L 748,{PB} L 700,{PB + 4} L 760,{PT + 12} Z" fill="#6d5444"></path>'
    joints = ''
    for row in range(3):
        y0 = PF + row * 12.7
        x = 770 + row * 9 - rnd.uniform(0, 30)
        joints += f'M 760,{f(y0)} L 1620,{f(y0)} '
        while x < 1620:
            x += rnd.uniform(34, 68)
            joints += f'M {f(x)},{f(y0)} L {f(x + 0.6)},{f(y0 + 12.7)} '
    b += f'<path d="{joints}" stroke="#3e2c22" stroke-width="1.1" stroke-opacity="0.65" fill="none"></path>'
    b += f'<rect x="740" y="{PT}" width="880" height="{PB - PT}" fill="#fff" filter="url(#ts-stone)" opacity="0.7"></rect>'
    b += f'<rect x="760" y="{PF - 0.6}" width="860" height="1.6" fill="#ffd9a2" opacity="0.6"></rect>'
    # wet foot of the wall
    b += f'<rect x="740" y="{PB - 8}" width="880" height="9" fill="#2a2420" opacity="0.5" filter="url(#ts-b2)"></rect>'

    # ---- the ship's shadow and keel blocks
    b += f'<ellipse cx="1190" cy="{K + 10}" rx="320" ry="9" fill="#2a1a14" opacity="0.6" filter="url(#ts-b4)"></ellipse>'
    for kx in (960, 1056, 1152, 1248, 1344):
        b += (f'<rect x="{kx - 11}" y="{K - 1}" width="22" height="11" fill="#7a5c44"></rect>'
              f'<rect x="{kx - 11}" y="{K - 1}" width="22" height="2" fill="#d9ad78" opacity="0.6"></rect>'
              f'<rect x="{kx + 6}" y="{K - 1}" width="5" height="11" fill="#2a1d16" opacity="0.5"></rect>')

    # ---- hull planking: weathered tarred strakes and fresh pale ones
    segs_old, segs_new, gap = ship(rnd)
    hull = ''
    for (k, x0, x1, col) in segs_old + segs_new:
        hull += f'<path d="{strake_poly(k, x0, x1)}" fill="{col}"></path>'
    if gap:
        g0, g1 = gap
        hull += f'<path d="{strake_poly(5, g0, g1)}" fill="#140d0a"></path>'
        for fx in range(int(g0) + 8, int(g1) - 4, 15):           # frames seen through the gap
            hull += (f'<rect x="{fx}" y="{f(strake_y(5, fx) - 14)}" width="4.6" height="16" fill="#3a2a1f"></rect>'
                     f'<rect x="{fx}" y="{f(strake_y(5, fx) - 14)}" width="1.2" height="16" fill="#b8865a" opacity="0.5"></rect>')
    # wood grain + salt crust on old timber
    oldclip = ''.join(f'<path d="{strake_poly(k, x0, x1)}"></path>' for (k, x0, x1, _) in segs_old)
    hull += f'<clipPath id="ts-old">{oldclip}</clipPath>'
    hull += f'<rect x="880" y="240" width="620" height="210" fill="#fff" filter="url(#ts-grainw)" opacity="0.55"></rect>'
    hull += (f'<g clip-path="url(#ts-old)"><rect x="880" y="380" width="620" height="70" fill="#fff" filter="url(#ts-salt)" opacity="0.55"></rect>'
             f'<rect x="880" y="400" width="620" height="44" fill="#d8d2c4" opacity="0.12"></rect></g>')
    # seams and butt joints
    seams = ''
    for k in range(1, NSTRAKE + 1):
        pts = [(x, strake_y(k, x)) for x in range(884, 1486, 8)]
        seams += poly(pts, False) + ' '
    hull += f'<path d="{seams}" fill="none" stroke="#1a110d" stroke-width="0.9" stroke-opacity="0.75"></path>'
    lit = ''
    for k in range(1, NSTRAKE + 1):
        pts = [(x, strake_y(k, x) + 0.9) for x in range(884, 1486, 8)]
        lit += poly(pts, False) + ' '
    hull += f'<path d="{lit}" fill="none" stroke="#ffd7a0" stroke-width="0.6" stroke-opacity="0.22"></path>'
    butts = ''
    for (k, x0, x1, _) in segs_old + segs_new:
        for xx in (x0, x1):
            if 890 < xx < 1470:
                butts += f'M {f(xx)},{f(strake_y(k, xx))} L {f(xx)},{f(strake_y(k + 1, xx))} '
    hull += f'<path d="{butts}" stroke="#160e0b" stroke-width="1" fill="none" stroke-opacity="0.8"></path>'
    # wale and gunwale
    wale = [(x, sheer_y(x) + 3) for x in range(888, 1470, 6)]
    hull += f'<path d="{poly(wale, False)}" stroke="#2b211c" stroke-width="7" fill="none"></path>'
    hull += f'<path d="{poly([(x, y - 2.6) for x, y in wale], False)}" stroke="#e7b680" stroke-width="1.1" stroke-opacity="0.65" fill="none"></path>'
    # oar ports
    ports = ''
    for i in range(15):
        px = 982 + i * 28
        py = sheer_y(px) + 15
        ports += (f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="3.6" ry="2.8" fill="#0e0806"></ellipse>'
                  f'<path d="M {f(px - 3.4)},{f(py + 1.6)} Q {f(px)},{f(py + 4.4)} {f(px + 3.4)},{f(py + 1.6)}" stroke="#f0c290" stroke-opacity="0.5" stroke-width="0.8" fill="none"></path>')
    hull += ports
    # light and shade across the hull
    hull += f'<rect x="870" y="340" width="640" height="110" fill="url(#ts-hullsh)"></rect>'
    hull += f'<rect x="870" y="340" width="640" height="110" fill="url(#ts-hullx)"></rect>'
    b += f'<g clip-path="url(#ts-hull)">{hull}</g>'
    # stern post and aphlaston
    b += f'<path d="{ribbon(POST, 12, 4.5, 0.8)}" fill="#3a2d25"></path>'
    b += f'<path d="{poly([(x - 2.2, y) for x, y in POST[8:40]], False)}" fill="none" stroke="#e2ad74" stroke-opacity="0.55" stroke-width="1.2"></path>'
    for i, (dx, dy) in enumerate([(5, 6), (9, 13), (12, 21)]):
        fan = [(x + dx * (1 - abs(t - 0.5)), y + dy * 0.2) for t, (x, y) in ((j / 30, POST[j + 26]) for j in range(31))]
    # rail stanchions over the gunwale
    rail = ''
    for i in range(18):
        sx = 936 + i * 28
        sy = sheer_y(sx)
        rail += f'M {f(sx)},{f(sy)} L {f(sx)},{f(sy - 11)} '
    rpts = [(x, sheer_y(x) - 11) for x in range(930, 1432, 8)]
    b += f'<path d="{rail}" stroke="#2f241e" stroke-width="2" fill="none"></path>'
    b += f'<path d="{poly(rpts, False)}" stroke="#3a2c24" stroke-width="2.4" fill="none"></path>'
    b += f'<path d="{poly([(x, y - 1) for x, y in rpts], False)}" stroke="#f0c088" stroke-width="0.8" stroke-opacity="0.5" fill="none"></path>'
    # bow: stem head, eye, bronze ram
    b += f'<path d="M 892,374 C 888,364 888,356 894,348 C 897,345 901,346 900,350 C 897,356 897,364 899,372 Z" fill="#3a2d25"></path>'
    b += ('<path d="M 911,394 C 914,389 922,388 927,393 C 922,397 915,397 911,394 Z" fill="#e9dcc4"></path>'
          '<circle cx="919.5" cy="393" r="2.4" fill="#1a1210"></circle>'
          '<path d="M 909,394 C 913,386 924,385 930,393" fill="none" stroke="#8c2e1e" stroke-width="1.4"></path>')
    ram = 'M 908,422 C 896,423 880,425 868,428 L 852,433 L 868,438 C 880,441 896,443 908,444 Z'
    b += f'<path d="{ram}" fill="#6e5a34"></path>'
    b += ('<path d="M 906,427 L 862,431 M 906,438 L 862,435" stroke="#2d2414" stroke-width="1.2" fill="none"></path>'
          '<path d="M 908,423 C 894,424 878,426 866,429 L 853,432.6" stroke="#f2cf88" stroke-width="1.2" fill="none" stroke-opacity="0.8"></path>'
          '<path d="M 904,440 C 890,440 878,438 870,437" stroke="#5f8a70" stroke-width="2" fill="none" stroke-opacity="0.45"></path>')
    # steering oar lashed at the stern quarter
    b += ('<path d="M 1418,344 L 1450,430" stroke="#2d221c" stroke-width="3.2" stroke-linecap="round"></path>'
          '<path d="M 1441,404 C 1444,410 1452,432 1455,446 L 1460,444 C 1458,432 1452,412 1447,402 Z" fill="#3a2c23"></path>'
          '<path d="M 1416,345 L 1447,428" stroke="#e8b47c" stroke-width="0.8" stroke-opacity="0.5"></path>')
    # mast, yard lowered along the deck with the furled sail, stays
    MX = 1124
    b += (f'<path d="M {MX - 2.6},384 L {MX - 1.4},172 L {MX + 1.4},172 L {MX + 2.6},384 Z" fill="#33271f"></path>'
          f'<path d="M {MX - 2.2},382 L {MX - 1.2},174" stroke="#f0c08a" stroke-opacity="0.55" stroke-width="0.9"></path>'
          f'<path d="M {MX},176 Q 1010,268 896,348 M {MX},176 Q 1300,262 1470,300" stroke="#2a1f1a" stroke-width="1" fill="none" stroke-opacity="0.8"></path>')
    b += ('<path d="M 990,368 C 1060,362 1200,360 1280,364 L 1280,370 C 1200,368 1060,370 990,375 Z" fill="#cdb894"></path>'
          '<path d="M 990,368 C 1060,362 1200,360 1280,364" stroke="#fff0d4" stroke-width="1" stroke-opacity="0.6" fill="none"></path>'
          '<path d="M 980,367 L 1292,362" stroke="#3a2c22" stroke-width="2.2"></path>')

    # ---- sheerlegs hoist (legs, block, guy and hauling rope; the hanging plank is animated)
    b += (f'<path d="M 1196,{PF - 2} L {AX - 2},{AY}" stroke="#4a3626" stroke-width="4.4" stroke-linecap="round"></path>'
          f'<path d="M 1194,{PF - 2} L {AX - 4},{AY}" stroke="#f2c48c" stroke-width="1" stroke-opacity="0.55"></path>'
          f'<path d="M 1300,{PT + 6} L {AX + 2},{AY}" stroke="#3a2a1e" stroke-width="4" stroke-linecap="round"></path>'
          f'<path d="M {AX},{AY} Q 1340,330 1388,{PT + 2}" stroke="#2a1f19" stroke-width="1" fill="none"></path>'
          f'<path d="M {AX + 3},{AY + 6} L 1290,{PT}" stroke="#4a3a2c" stroke-width="1.1"></path>'
          f'<circle cx="{AX}" cy="{AY + 3}" r="4" fill="#2a1f18"></circle><circle cx="{AX - 1}" cy="{AY + 2}" r="1.4" fill="#e2b078" opacity="0.6"></circle>')

    # ---- shipwright's work: trestles and the plank he is adzing
    b += (f'<path d="M 944,{PF} L 950,{PF - 20} L 956,{PF} M 1040,{PF} L 1046,{PF - 20} L 1052,{PF}" stroke="#3b2b20" stroke-width="2.2" fill="none"></path>'
          f'<path d="M 930,{PF - 23} L 1060,{PF - 21} L 1060,{PF - 16} L 930,{PF - 18} Z" fill="#dcae6e"></path>'
          f'<path d="M 930,{PF - 23} L 1060,{PF - 21}" stroke="#fff0cf" stroke-width="1" stroke-opacity="0.8"></path>'
          f'<path d="M 930,{PF - 18} L 1060,{PF - 16}" stroke="#7a5432" stroke-width="1"></path>')
    for i in range(14):
        sx = rnd.uniform(940, 1050); sy = PF - rnd.uniform(0, 4)
        b += f'<path d="M {f(sx)},{f(sy)} q 2,-2.4 4,0" stroke="#f3cf97" stroke-width="1" fill="none" opacity="0.8"></path>'
    # the shipwright (arms are animated)
    b += f'<ellipse cx="{WX + 26}" cy="{WY - 1}" rx="34" ry="2.6" fill="#2a1a14" opacity="0.5" filter="url(#ts-b2)"></ellipse>'
    b += (f'<g transform="translate({WX} {WY})">'
          f'<path d="{FIG}" fill="#d6c3a2"></path>'
          f'<path d="{FIG}" fill="#3a2a22" opacity="0.35" transform="translate(1.4 0.4)"></path>'
          f'<circle cx="{HEAD[0]}" cy="{HEAD[1]}" r="4.8" fill="#6d4330"></circle>'
          f'<path d="M {HEAD[0] - 4.6},{HEAD[1] - 0.6} C {HEAD[0] - 4},{HEAD[1] - 5.6} {HEAD[0] + 3},{HEAD[1] - 6.2} {HEAD[0] + 4.6},{HEAD[1] - 1.2}" fill="#2b1d16"></path>'
          '</g>')

    # ---- old timbers on the slipway
    pile = ''
    for i in range(7):
        y = PF - 4 - i * 4.2
        x0 = 1340 + rnd.uniform(-10, 14); x1 = 1490 + rnd.uniform(-14, 10)
        col = rnd.choice(OLD)
        pile += (f'<path d="M {f(x0)},{f(y)} L {f(x1)},{f(y - 1)} L {f(x1 + 1)},{f(y - 4.6)} L {f(x0 + 1)},{f(y - 4)} Z" fill="{col}"></path>'
                 f'<path d="M {f(x0 + 1)},{f(y - 4)} L {f(x1 + 1)},{f(y - 4.6)}" stroke="#e3b47c" stroke-width="0.7" stroke-opacity="0.4"></path>')
    b += pile

    # ---- foreground water below the slipway, with a broken reflection of the lit wall
    b += (f'<g filter="url(#ts-refl)" opacity="0.55"><path d="M 760,{PB} L 1620,{PB} L 1620,{PB + 30} L 740,{PB + 26} Z" fill="#8a6a4e"></path></g>')
    b += f'<rect x="0" y="0" width="1600" height="700" fill="url(#ts-lightx)"></rect>'
    b += '<rect width="1600" height="700" fill="url(#ts-vig)"></rect>' + grain_rect()

    # ================================================================== animated layers
    # gulls
    gull = ('<path d="M -15,-1 C -10,-6 -5,-6 -1.4,-0.6 C -0.4,-1.6 0.4,-1.6 1.4,-0.6 C 5,-6 10,-6 15,-1 '
            'C 10,-3.4 5,-2.8 1.2,1.4 L -1.2,1.4 C -5,-2.8 -10,-3.4 -15,-1 Z" fill="#f4e6d0"></path>'
            '<path d="M -15,-1 C -10,-3.4 -5,-2.8 -1.2,1.4 L 1.2,1.4 C 5,-2.8 10,-3.4 15,-1" fill="none" stroke="#5a4848" stroke-width="0.9" stroke-opacity="0.7"></path>')
    birds = ''
    for (x, y, sc, dur, dl) in [(780, 150, 1.0, 26, 0), (880, 196, 0.75, 31, -9), (600, 120, 0.6, 37, -20), (1340, 130, 0.8, 29, -14)]:
        birds += (f'<g style="animation: hx-theseus-glide {dur}s ease-in-out {dl}s infinite"><g transform="translate({x} {y}) scale({sc})">'
                  f'<g style="animation: hx-theseus-flex {f(dur / 3.3)}s ease-in-out {f(dl * 0.7)}s infinite">{gull}</g></g></g>')
    # glints on the water
    glint = ''
    for _ in range(46):
        y = H + 2 + (rnd.random() ** 1.6) * 150
        x = rnd.uniform(0, 1000) * (rnd.random() ** 0.5)
        if x > 760 and y > PT - 6:
            continue
        dep = (y - H) / 336
        w = 3 + dep * 26 * rnd.uniform(0.5, 1.2)
        dur = rnd.uniform(1.8, 3.6)
        glint += (f'<rect x="{f(x - w / 2)}" y="{f(y)}" width="{f(w)}" height="{f(0.8 + dep * 1.6)}" rx="0.8" fill="#fff2d2" fill-opacity="0.8" '
                  f'style="animation: hx-tw {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></rect>')
    for _ in range(26):
        y = PB + 6 + (rnd.random() ** 1.3) * 170
        x = rnd.uniform(800, 1600)
        w = 8 + (y - PB) * 0.3 * rnd.uniform(0.5, 1.2)
        dur = rnd.uniform(2.4, 4.6)
        glint += (f'<rect x="{f(x - w / 2)}" y="{f(y)}" width="{f(w)}" height="1.3" rx="0.6" fill="#ffd9a0" fill-opacity="0.45" '
                  f'style="animation: hx-tw {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></rect>')
    lap = ''
    for i, (x0, x1) in enumerate([(770, 960), (1000, 1210), (1240, 1420), (1440, 1620)]):
        lap += (f'<path d="M {x0},{PB + 2} Q {(x0 + x1) / 2},{PB + 5} {x1},{PB + 2}" stroke="#ffe2b4" stroke-width="1.4" fill="none" '
                f'style="animation: hx-theseus-lap {f(3.6 + i * 0.5)}s ease-in-out {f(-i * 1.3)}s infinite"></path>')
    # the hanging plank on the hoist: swings from the block, lowers a little and rises again
    hang = (f'<g transform="translate({AX} {AY + 4})"><g style="animation: hx-theseus-swing 7s ease-in-out infinite">'
            '<g style="transform-box: fill-box; transform-origin: 50% 0; animation: hx-theseus-rope 22s ease-in-out infinite">'
            '<path d="M 0,0 L 0,52" stroke="#2a1f19" stroke-width="1.1"></path></g>'
            '<g style="animation: hx-theseus-lower 22s ease-in-out infinite">'
            '<path d="M 0,52 L -44,62 M 0,52 L 46,61" stroke="#2a1f19" stroke-width="0.9" fill="none"></path>'
            '<circle cx="0" cy="52" r="1.6" fill="#2a1f19"></circle>'
            '<path d="M -54,61 L 56,59.6 L 56.4,66 L -53.6,67.6 Z" fill="#dcae6e"></path>'
            '<path d="M -54,61 L 56,59.6" stroke="#fff2d4" stroke-width="1" stroke-opacity="0.85"></path>'
            '<path d="M -53.6,67.6 L 56.4,66" stroke="#6a4a2e" stroke-width="1"></path>'
            '</g></g></g>')
    # the adze: arms and tool swing from the shoulder
    sx, sy = WX + SHOULDER[0], WY + SHOULDER[1]
    adze = (f'<g transform="translate({f(sx)} {f(sy)})"><g style="animation: hx-theseus-adze 2.6s ease-in-out infinite">'
            f'<path d="{HAFT}" fill="#5a3e28"></path><path d="{BLADE}" fill="#3c3a38"></path>'
            f'<path d="M -21.2,21.4 L -19.6,21.6" stroke="#ffe0b0" stroke-width="0.8"></path>'
            f'<path d="{ARMS}" fill="#6d4330"></path>'
            f'<path d="M -1.6,-2.6 C -5,-1 -8.6,3.6 -10.6,8.4" stroke="#f2b682" stroke-width="0.8" stroke-opacity="0.7" fill="none"></path>'
            '</g></g>')
    chips = ''
    for i in range(4):
        chips += (f'<g transform="translate({f(sx - 22 + i * 2)} {f(PF - 23)})"><g style="animation: hx-theseus-chip 2.6s ease-out {f(-i * 0.06)}s infinite">'
                  f'<path d="M 0,0 q 1.6,-2 3.2,0" stroke="#ffe0a8" stroke-width="1" fill="none"></path></g></g>')
    # pennant at the masthead
    flag = (f'<g transform="translate({MX + 1} 178)"><g style="animation: hx-theseus-flag 3.1s ease-in-out infinite">'
            '<path d="M 0,-3 C 12,-4 24,-1 40,1 C 30,1 18,2 0,3 Z" fill="#a33a22"></path>'
            '<path d="M 0,-3 C 12,-4 24,-1 40,1" stroke="#ffb27a" stroke-width="0.8" stroke-opacity="0.7" fill="none"></path></g></g>')
    layers = [birds, glint + lap, hang + flag + adze + chips]
    return dict(base=b, layers=layers, holes={}, bg=META['bg'])
