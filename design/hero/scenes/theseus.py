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
    'phone_x': (837, 1473),
}

# @keyframes used only by this scene, named hx-theseus-*.
KEYFRAMES = """@keyframes hx-theseus-adze{0%{transform:rotate(1deg)}12%{transform:rotate(-3deg)}50%{transform:rotate(96deg)}58%{transform:rotate(101deg)}66%{transform:rotate(-2deg)}72%,100%{transform:rotate(1deg)}}@keyframes hx-theseus-chip{0%,66%{transform:translate(0,0) rotate(0);opacity:0}69%{opacity:1}92%{transform:translate(-14px,-10px) rotate(160deg);opacity:.9}100%{transform:translate(-18px,4px) rotate(220deg);opacity:0}}
@keyframes hx-theseus-swing{0%,100%{transform:rotate(-2.2deg)}50%{transform:rotate(2.4deg)}}@keyframes hx-theseus-lower{0%,100%{transform:translateY(0)}45%,60%{transform:translateY(9px)}}@keyframes hx-theseus-rope{0%,100%{transform:scaleY(1)}45%,60%{transform:scaleY(1.16)}}
@keyframes hx-theseus-glide{0%,100%{transform:translate(0,0) rotate(0)}25%{transform:translate(70px,-16px) rotate(-4deg)}50%{transform:translate(130px,6px) rotate(2deg)}75%{transform:translate(60px,18px) rotate(5deg)}}@keyframes hx-theseus-flex{0%,62%,100%{transform:scaleY(1)}70%{transform:scaleY(-.55)}78%{transform:scaleY(1)}86%{transform:scaleY(-.5)}94%{transform:scaleY(1)}}
@keyframes hx-theseus-sail{0%{transform:translateX(0);opacity:0}6%,94%{opacity:1}100%{transform:translateX(230px);opacity:0}}@keyframes hx-theseus-smoke{0%{transform:translate(0,0) scale(.5);opacity:0}15%{opacity:.8}100%{transform:translate(34px,-96px) scale(2.6);opacity:0}}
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
POST = sample([((1372, K - 1), (1442, 432), (1476, 396), (1481, 352)),
               ((1481, 352), (1485, 318), (1487, 290), (1480, 270)),
               ((1480, 270), (1474, 252), (1460, 246), (1450, 256)),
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


OLD = ['#33291f', '#2b231d', '#3b3026', '#262019', '#40352c', '#4f4741', '#5b524a']   # tarred, and sun-silvered
NEW = ['#e0ad68', '#e8bb78', '#d39e5a', '#ecc485', '#d8a662']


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


def figure():
    """The shipwright, local coords: feet on y=0, facing left (toward the bow), bent over the plank.
    Returns the body without the arms (they swing the adze in an animated layer)."""
    skin, skin_d, cloth, cloth_d = '#8a5638', '#5e3826', '#d9c7a4', '#9c8a6c'
    rear_leg = ribbon([(10.4, -1.2), (9, -7), (6.4, -14), (3.6, -19.6), (1, -24)], 3.2, 5.6, 1.4)
    front_leg = ribbon([(-11, -1.2), (-12, -7.4), (-13.2, -14), (-9.4, -19.6), (-4.4, -24)], 3.2, 5.6, 1.4)
    tunic = catmull([(-12.6, -18.2), (-6, -16.4), (2, -16.8), (8.6, -18.4), (7.8, -24), (5, -31), (0.8, -38.2), (-4.4, -44.6),
                     (-9, -47.4), (-13.6, -46.8), (-16.6, -43.2), (-15.6, -37), (-13.8, -30), (-13.8, -24)])
    o = (f'<path d="{rear_leg}" fill="{skin_d}"></path>'
         '<path d="M 6.4,-0.2 C 7,-2.4 10,-2.8 12,-2 L 15.6,-0.8 C 16.4,-0.4 16.2,0.6 15.2,0.6 L 7,0.6 Z" fill="#3a2418"></path>'
         f'<path d="{front_leg}" fill="{skin}"></path>'
         '<path d="M -9.4,-0.2 C -9.6,-2.4 -12.4,-3 -14,-2 L -16.8,-0.8 C -17.6,-0.3 -17.2,0.6 -16.2,0.6 L -9,0.6 Z" fill="#3a2418"></path>'
         f'<path d="M -12.6,-14.6 C -14,-10 -12.8,-5 -12.2,-1.6" stroke="#ffc08a" stroke-width="0.9" stroke-opacity="0.75" fill="none"></path>'
         f'<path d="{tunic}" fill="{cloth}"></path>'
         # folds and the shadowed back of the tunic
         f'<path d="M 0.8,-38.2 C 4,-33 6.6,-28 7.8,-24 L 8.6,-18.4 C 5,-17.6 3,-17 1,-17 C 2,-24 1,-31 -2.6,-40 Z" fill="{cloth_d}" opacity="0.75"></path>'
         '<path d="M -10,-18 C -9,-22 -8.8,-25 -9.6,-27.6 M -3,-17 C -2.6,-21 -3,-25 -4.4,-27.8" stroke="#8a7658" stroke-width="0.8" fill="none" opacity="0.8"></path>'
         '<path d="M -14,-27.6 C -8,-28.6 0,-28.8 6.2,-28" stroke="#5a3a22" stroke-width="1.6" fill="none"></path>'
         '<path d="M -16.4,-42.8 C -15.6,-37 -13.8,-31 -13.4,-24" stroke="#fff0d2" stroke-width="1" stroke-opacity="0.8" fill="none"></path>'
         # neck, head, hair and beard
         f'<path d="M -14.6,-46.6 L -12,-49.6 L -16.6,-51 L -17.4,-47 Z" fill="{skin}"></path>'
         f'<ellipse cx="-17.6" cy="-51.2" rx="3.9" ry="4.4" fill="{skin}"></ellipse>'
         '<path d="M -21,-52.6 C -20.6,-56.6 -15.6,-57.6 -13.4,-54.4 C -12.6,-52.4 -13,-50 -14.4,-48.4 C -15,-50.6 -15.6,-52.4 -17,-53 C -18.6,-53.6 -20,-53.4 -21,-52.6 Z" fill="#241710"></path>'
         '<path d="M -21.2,-50 C -21.6,-47.6 -20.4,-45.6 -18,-45.2 C -16.6,-45.4 -15.8,-46.6 -15.8,-48 C -17.4,-48.4 -19.4,-49 -21.2,-50 Z" fill="#2c1c14"></path>'
         '<path d="M -21.4,-52 C -21.8,-50.6 -21.6,-49.4 -21.2,-48.6" stroke="#ffc48c" stroke-width="0.8" stroke-opacity="0.8" fill="none"></path>')
    return o


FIG = figure()
FS = 1.3                                   # figure scale
SHOULDER = (-11.6, -44.6)
# arms + adze, drawn from the shoulder (0,0) in the strike pose: both hands on the haft, blade on the plank
_far_arm = (ribbon([(1.2, -0.6), (-1, 4), (-2.4, 8.2)], 3.4, 3, 1) + ' ' + ribbon([(-2.4, 8.2), (-5.4, 11.4), (-8.6, 13.8)], 3, 2.5, 1))
_near_arm = (ribbon([(0, 0), (-2, 4.6), (-3.6, 8.6)], 3.8, 3.2, 1) + ' ' + ribbon([(-3.6, 8.6), (-6.6, 11.8), (-9.6, 14.4)], 3.2, 2.6, 1))
ADZE = ('<path d="M -5.6,11.6 L -15.8,18.8 L -16.8,17.4 L -6.6,10.2 Z" fill="#6a4a2c"></path>'
        '<path d="M -16.8,16.6 C -18.6,18.2 -19,20.6 -18.4,23.6 L -16.6,23.6 C -16.8,21.4 -16.4,19.6 -15.2,18.6 Z" fill="#45423e"></path>'
        '<path d="M -18.6,23.4 L -16.4,23.4" stroke="#ffe6bc" stroke-width="0.9"></path>'
        f'<path d="{_far_arm}" fill="#5e3826"></path><circle cx="-8.8" cy="13.9" r="1.7" fill="#5e3826"></circle>'
        f'<path d="{_near_arm}" fill="#8a5638"></path><circle cx="-9.8" cy="14.6" r="1.8" fill="#8a5638"></circle>'
        '<path d="M -0.4,0.4 C -2.2,4.4 -3.4,7 -3.8,8.4 C -6,10.6 -7.6,12.2 -9.4,13.2" stroke="#ffc08a" stroke-width="0.8" stroke-opacity="0.75" fill="none"></path>')


def scene(rnd):
    H = 364                    # sea horizon
    PT, PF, PB = 446, 470, 508  # slipway: back edge, front edge, foot of the front face
    WX, WY = 1062, PF - 1      # shipwright's feet
    AX, AY = 1250, 270         # apex of the sheerlegs
    DX = -18                   # the whole slipway group is nudged left by this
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
<feDisplacementMap in="SourceGraphic" in2="t" scale="16" xChannelSelector="R" yChannelSelector="G"></feDisplacementMap><feGaussianBlur stdDeviation="1.1"></feGaussianBlur>
<feColorMatrix values="0.55 0 0 0 0.03  0 0.55 0 0 0.04  0 0 0.6 0 0.07  0 0 0 1 0"></feColorMatrix></filter>
<linearGradient id="ts-pl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff4dc" stop-opacity="0.2"></stop><stop offset="0.3" stop-color="#fff4dc" stop-opacity="0"></stop><stop offset="1" stop-color="#140a06" stop-opacity="0.32"></stop></linearGradient>
<linearGradient id="ts-plx" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#140a06" stop-opacity="0.18"></stop><stop offset="0.5" stop-color="#140a06" stop-opacity="0"></stop><stop offset="1" stop-color="#140a06" stop-opacity="0.22"></stop></linearGradient>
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
    town = ''
    for i in range(18):
        x = 1360 + rnd.gauss(0, 50) + (90 if i % 3 == 0 else 0); y = H - 24 - (x - 1300) * 0.05 + rnd.uniform(-4, 4)
        w = rnd.uniform(6, 13); h = rnd.uniform(3.5, 6)
        town += (f'<rect x="{f(x)}" y="{f(y - h)}" width="{f(w)}" height="{f(h)}" fill="#bb948a"></rect>'
                 f'<path d="M {f(x - 0.6)},{f(y - h)} L {f(x + w * 0.5)},{f(y - h - 2)} L {f(x + w + 0.6)},{f(y - h)} Z" fill="#9c7270"></path>'
                 f'<rect x="{f(x)}" y="{f(y - h)}" width="{f(w * 0.4)}" height="{f(h)}" fill="#e2b994" opacity="0.7"></rect>')
    for x in (1330, 1342, 1420, 1512, 1524):
        y = H - 24 - (x - 1300) * 0.05
        town += f'<path d="M {x},{f(y)} C {x - 3},{f(y - 6)} {x - 1.4},{f(y - 13)} {x + 0.4},{f(y - 16)} C {x + 2},{f(y - 12)} {x + 3},{f(y - 6)} {x},{f(y)} Z" fill="#8d6c72"></path>'
    b += f'<g opacity="0.5" filter="url(#ts-b2)">{town}</g>'
    for (x, sc) in [(452, 0.5), (520, 0.38), (800, 0.45)]:
        b += (f'<g transform="translate({x} {H + 6}) scale({sc})" opacity="0.75"><path d="M -30,-4 C -20,2 20,2 32,-6 L 28,-8 C 16,-4 -16,-4 -28,-8 Z" fill="#4a3a40"></path>'
              f'<path d="M 0,-8 L 0,-44" stroke="#4a3a40" stroke-width="2"></path></g>')
    near = [(-20, H + 1), (40, H - 6), (120, H - 10), (210, H - 6), (290, H)]
    b += (f'<ellipse cx="150" cy="{H - 10}" rx="190" ry="70" fill="#ffd590" opacity="0.4" filter="url(#ts-b12)"></ellipse>')
    b += f'<path d="{catmull(near, closed=False)} L 290,{H + 2} L -20,{H + 2} Z" fill="#8a6670" filter="url(#ts-b1)"></path>'
    # ---- sea
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#ts-sea)"></rect>'
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#ts-seaL)"></rect>'
    b += (f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#ts-wv1)" mask="url(#ts-w1)" opacity="0.6"></rect>'
          f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#ts-wv2)" mask="url(#ts-w2)" opacity="0.8"></rect>'
          f'<rect y="{H}" width="900" height="{700 - H}" fill="#fff" filter="url(#ts-wv3)" mask="url(#ts-w1)" opacity="0.5"></rect>')
    b += f'<rect x="0" y="{H - 1.5}" width="1600" height="3" fill="#ffe3b0" opacity="0.45" filter="url(#ts-b1)"></rect>'
    b += f'<polygon points="140,{H} 160,{H} 290,700 10,700" fill="#ffdca0" opacity="0.28" filter="url(#ts-b12)"></polygon>'

    b += f'<ellipse cx="1170" cy="{H - 4}" rx="420" ry="40" fill="#ffd9a0" opacity="0.32" filter="url(#ts-b12)"></ellipse>'
    q0 = len(b)
    # ---- the slipway: top surface, front face of ashlar blocks, a ramp into the sea at the left
    b += f'<path d="M 812,{PT} L 1620,{PT} L 1620,{PF} L 790,{PF} Z" fill="url(#ts-top)"></path>'
    b += f'<path d="M 790,{PF} L 1620,{PF} L 1620,{PB} L 748,{PB} L 760,{PF + 14} Z" fill="url(#ts-face)"></path>'
    b += f'<path d="M 812,{PT} L 790,{PF} L 760,{PF + 14} L 748,{PB} L 700,{PB + 4} L 760,{PT + 12} Z" fill="#6d5444"></path>'
    blocks = ''
    for row in range(3):
        y0 = PF + row * 12.7
        x = 760 + row * 9 - rnd.uniform(0, 30)
        while x < 1620:
            w = rnd.uniform(34, 70)
            tone = rnd.choice(['#b48c64', '#a27c58', '#bf9870', '#97735a', '#aa8460'])
            blocks += (f'<rect x="{f(x + 0.6)}" y="{f(y0 + 0.6)}" width="{f(w - 1.2)}" height="11.5" rx="1.2" fill="{tone}" opacity="{rnd.uniform(0.55, 0.95):.2f}"></rect>'
                       f'<rect x="{f(x + 1)}" y="{f(y0 + 0.6)}" width="{f(w - 2)}" height="1.1" fill="#ffe0b0" opacity="{rnd.uniform(0.2, 0.5):.2f}"></rect>')
            x += w
    b += f'<rect x="760" y="{PF}" width="860" height="{PB - PF}" fill="#3e2c22" opacity="0.8"></rect>' + blocks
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
        pp = strake_poly(k, x0, x1)
        hull += f'<path d="{pp}" fill="{col}"></path><path d="{pp}" fill="url(#ts-pl)"></path><path d="{pp}" fill="url(#ts-plx)"></path>'
        L = x1 - x0
        ym = lambda xx, t: strake_y(k, xx) + (strake_y(k + 1, xx) - strake_y(k, xx)) * t
        if col in OLD:                      # streaks of tar, salt and sun-bleach along the grain
            for _ in range(rnd.randint(1, 3)):
                a_ = x0 + rnd.uniform(0, L * 0.6); b_ = min(x1 - 2, a_ + rnd.uniform(14, L * 0.7)); t = rnd.uniform(0.25, 0.75)
                c = rnd.choice(['#8d8478', '#17110e', '#a59c8c', '#6a5a48'])
                hull += f'<path d="M {f(a_)},{f(ym(a_, t))} L {f(b_)},{f(ym(b_, t))}" stroke="{c}" stroke-width="{f(rnd.uniform(0.6, 1.6))}" stroke-opacity="{rnd.uniform(0.2, 0.5):.2f}" stroke-linecap="round"></path>'
        else:                               # fresh timber: a sheen along the top, the odd knot, treenails at the frames
            a_, b_ = x0 + 3, x1 - 3
            hull += f'<path d="M {f(a_)},{f(ym(a_, 0.3))} L {f(b_)},{f(ym(b_, 0.3))}" stroke="#fff1cf" stroke-width="1" stroke-opacity="0.3" stroke-linecap="round"></path>'
            if rnd.random() < 0.35:
                kx = rnd.uniform(x0 + 10, x1 - 10)
                hull += f'<ellipse cx="{f(kx)}" cy="{f(ym(kx, 0.55))}" rx="2.4" ry="1" fill="#8a5a30" opacity="0.6"></ellipse>'
            for tx_ in range(int(x0) + 9, int(x1) - 4, 15):
                hull += f'<circle cx="{tx_}" cy="{f(ym(tx_, 0.5))}" r="0.55" fill="#6a4426" opacity="0.7"></circle>'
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
    hull += f'<rect x="870" y="{K - 16}" width="640" height="18" fill="#ffb066" opacity="0.14" filter="url(#ts-b4)"></rect>'
    hull += '<ellipse cx="930" cy="400" rx="90" ry="40" fill="#ffc47e" opacity="0.16" filter="url(#ts-b12)"></ellipse>'
    b += f'<g clip-path="url(#ts-hull)">{hull}</g>'
    # stern post and aphlaston
    cx_, cy_ = 1466, 268
    for i, s_ in enumerate((0.84, 0.7, 0.57)):          # the fan of the aphlaston: nested curling plank ends
        j0 = 22 + i * 3
        pts = [POST[j0 - 4]] + [(cx_ + (x - cx_) * s_ + (1 - s_) * 18, cy_ + (y - cy_) * s_ + (1 - s_) * 30) for x, y in POST[j0:]]
        b += f'<path d="{ribbon(pts, 4.4 - i * 0.6, 2.2, 1)}" fill="{("#2f251f", "#3b2e26", "#45362b")[i]}"></path>'
        b += f'<path d="{poly([(x - 1.2, y - 0.6) for x, y in pts[2:-6]], False)}" fill="none" stroke="#e7b47a" stroke-opacity="0.35" stroke-width="0.7"></path>'
    b += f'<path d="{ribbon(POST, 13, 4.6, 0.8)}" fill="#2e241e"></path>'
    b += f'<path d="{poly([(x - 2.6, y + 0.4) for x, y in POST[6:44]], False)}" fill="none" stroke="#eab27a" stroke-opacity="0.6" stroke-width="1.3"></path>'
    b += f'<path d="{poly([(x + 3, y) for x, y in POST[4:30]], False)}" fill="none" stroke="#120c0a" stroke-opacity="0.5" stroke-width="2"></path>'
    # rail stanchions over the gunwale
    rail = ''
    for i in range(18):
        sx = 936 + i * 28
        sy = sheer_y(sx)
        if rnd.random() < 0.35:
            b += f'<path d="M {f(sx)},{f(sy)} L {f(sx)},{f(sy - 11)}" stroke="#d8a866" stroke-width="2"></path>'
        else:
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
    # the forefoot: heavy timbers the ram is cast over, then the bronze ram with its three fins
    b += '<path d="M 934,440 C 920,439 912,432 906,420 L 916,418 C 920,428 926,434 940,436 Z" fill="#241c17"></path>'
    ram = 'M 914,419 C 900,420 886,423 874,427 L 856,433 L 874,439 C 886,443 900,445 914,446 Z'
    b += f'<path d="{ram}" fill="#5c4a2c"></path>'
    b += ('<path d="M 912,428.6 C 896,429.4 880,430.6 860,432.4 M 912,438 C 896,437.6 880,436.6 860,434.4" stroke="#241c10" stroke-width="1.4" fill="none"></path>'
          '<path d="M 912,426.6 C 896,427.4 880,428.6 862,430.6 M 912,436 C 896,435.6 880,434.6 862,433" stroke="#e8c27a" stroke-width="0.8" fill="none" stroke-opacity="0.55"></path>'
          '<path d="M 914,420 C 900,421 886,424 874,428 L 857,432.8" stroke="#ffe0a0" stroke-width="1.3" fill="none" stroke-opacity="0.85"></path>'
          '<path d="M 912,444 C 898,444 884,442 872,439.6" stroke="#4f7a64" stroke-width="2.4" fill="none" stroke-opacity="0.5"></path>'
          '<path d="M 914,419 L 914,446" stroke="#2c2214" stroke-width="2.4"></path>')
    # steering oar lashed at the stern quarter
    b += ('<path d="M 1418,344 L 1450,430" stroke="#2d221c" stroke-width="3.2" stroke-linecap="round"></path>'
          '<path d="M 1441,404 C 1444,410 1452,432 1455,446 L 1460,444 C 1458,432 1452,412 1447,402 Z" fill="#3a2c23"></path>'
          '<path d="M 1416,345 L 1447,428" stroke="#e8b47c" stroke-width="0.8" stroke-opacity="0.5"></path>')
    # mast, yard lowered along the deck with the furled sail, stays
    MX = 1124
    b += (f'<path d="M {MX - 2.6},384 L {MX - 1.4},172 L {MX + 1.4},172 L {MX + 2.6},384 Z" fill="#33271f"></path>'
          f'<path d="M {MX - 2.2},382 L {MX - 1.2},174" stroke="#f0c08a" stroke-opacity="0.55" stroke-width="0.9"></path>'
          f'<path d="M {MX},176 Q 1010,268 896,348 M {MX},176 Q 1300,262 1470,300" stroke="#2a1f1a" stroke-width="1" fill="none" stroke-opacity="0.8"></path>'
          f'<path d="M {MX - 1},180 L {MX + 22},384 M {MX + 1},180 L {MX - 18},384 M {MX + 2},186 Q {MX + 8},290 {MX + 6},382" stroke="#2a1f1a" stroke-width="0.8" fill="none" stroke-opacity="0.65"></path>'
          f'<rect x="{MX - 4}" y="170" width="8" height="5" rx="1" fill="#2a1f18"></rect>')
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
    q = ''
    pt = WY - 21 * FS                      # top of the plank on the trestles
    for tx_ in (964, 1036):
        q += (f'<path d="M {tx_ - 7},{PF} L {tx_},{f(pt + 5)} L {tx_ + 7},{PF}" stroke="#3b2b20" stroke-width="2.4" fill="none"></path>'
              f'<path d="M {tx_ - 7.6},{PF} L {tx_ - 0.6},{f(pt + 5)}" stroke="#f2c48c" stroke-width="0.7" stroke-opacity="0.5"></path>')
    q += (f'<path d="M 944,{f(pt)} L 1058,{f(pt + 1)} L 1058,{f(pt + 5.6)} L 944,{f(pt + 4.6)} Z" fill="#e3b473"></path>'
          f'<path d="M 944,{f(pt)} L 1058,{f(pt + 1)}" stroke="#fff3d6" stroke-width="1" stroke-opacity="0.85"></path>'
          f'<path d="M 944,{f(pt + 4.6)} L 1058,{f(pt + 5.6)}" stroke="#7a5432" stroke-width="1"></path>'
          f'<rect x="942.6" y="{f(pt)}" width="2.4" height="4.6" fill="#f6d8a4"></rect>')
    for i in range(22):                    # shavings on the stones
        sx_ = rnd.gauss(1010, 26); sy_ = PF - rnd.uniform(0, 5)
        q += f'<path d="M {f(sx_)},{f(sy_)} q 1.6,-2.6 3.6,-0.4" stroke="#f6d49c" stroke-width="{f(rnd.uniform(0.7, 1.2))}" fill="none" opacity="{rnd.uniform(0.5, 0.9):.2f}"></path>'
    # the shipwright (arms and adze are animated); his shadow falls to the right
    q += f'<path d="M {WX - 14},{WY} L {WX + 70},{WY - 4} L {WX + 72},{WY - 1} L {WX + 10},{WY + 1.4} Z" fill="#2a1a14" opacity="0.45" filter="url(#ts-b2)"></path>'
    q += f'<g transform="translate({WX} {WY}) scale({FS})">{FIG}</g>'
    # fresh planks stacked by the trestles
    for i in range(4):
        y = PF - 2 - i * 3.4
        x0 = 880 + i * 3 + rnd.uniform(-3, 3); x1 = 942 - i * 2
        q += (f'<path d="M {f(x0)},{f(y)} L {f(x1)},{f(y)} L {f(x1)},{f(y - 3.2)} L {f(x0)},{f(y - 3.2)} Z" fill="{rnd.choice(NEW)}"></path>'
              f'<path d="M {f(x0)},{f(y - 3.2)} L {f(x1)},{f(y - 3.2)}" stroke="#fff0cc" stroke-width="0.6" stroke-opacity="0.7"></path>'
              f'<path d="M {f(x0)},{f(y)} L {f(x1)},{f(y)}" stroke="#6a4626" stroke-width="0.6"></path>')
    b += q
    amph = ('M 0,0 C -2.6,-2 -6.4,-7 -6.8,-12 C -7,-16 -5,-19 -2.4,-20.4 L -2,-24 L 2,-24 L 2.4,-20.4 '
            'C 5,-19 7,-16 6.8,-12 C 6.4,-7 2.6,-2 0,0 Z')
    props = ''
    for (x, y, rot, col) in [(1296, PF - 3, -8, '#9c5a36'), (1309, PF - 2, 6, '#b06a40'), (1322, PF - 3, -3, '#8a4e30')]:
        props += (f'<g transform="translate({x} {y}) rotate({rot})"><path d="{amph}" fill="{col}"></path>'
                  f'<path d="M -2.4,-20.4 C -5,-21 -6,-19 -5.4,-16.6 M 2.4,-20.4 C 5,-21 6,-19 5.4,-16.6" stroke="{col}" stroke-width="1.2" fill="none"></path>'
                  '<path d="M -6.6,-13 C -6.4,-8 -3,-3 -0.6,-0.6" stroke="#ffcf96" stroke-width="1" stroke-opacity="0.65" fill="none"></path>'
                  '<path d="M 3,-18 C 6,-14 6,-8 2.4,-2.6" stroke="#2a140c" stroke-width="2" stroke-opacity="0.35" fill="none"></path>'
                  '<rect x="-2.4" y="-25" width="4.8" height="1.6" rx="0.6" fill="#6a3a24"></rect></g>')
    props += (f'<g transform="translate(1287 {PF - 2}) rotate(-78)"><path d="{amph}" fill="#a2603a"></path>'
              '<path d="M -6.6,-13 C -6.4,-8 -3,-3 -0.6,-0.6" stroke="#ffcf96" stroke-width="1" stroke-opacity="0.5" fill="none"></path></g>')
    for i in range(5):                     # coil of rope by the foot of the sheerlegs
        props += f'<ellipse cx="1226" cy="{f(PF - 3 - i * 1.5)}" rx="{f(11 - i * 0.6)}" ry="3.4" fill="none" stroke="{("#6a5236", "#7d6242")[i % 2]}" stroke-width="1.8"></ellipse>'
    props += f'<path d="M 1215,{PF - 9} C 1210,{PF - 12} 1206,{PF - 4} 1200,{PF - 2}" stroke="#6a5236" stroke-width="1.6" fill="none"></path>'
    props += f'<path d="M 1216,{PF - 7} C 1220,{PF - 10} 1232,{PF - 10} 1237,{PF - 7}" stroke="#ffd9a0" stroke-width="0.8" stroke-opacity="0.5" fill="none"></path>'
    # pitch pot on a small fire (its smoke is animated)
    props += (f'<ellipse cx="1146" cy="{PF - 3}" rx="16" ry="6" fill="#ff9a40" opacity="0.35" filter="url(#ts-b4)"></ellipse>'
              f'<path d="M 1136,{PF} L 1140,{PF - 5} L 1146,{PF - 1} L 1151,{PF - 6} L 1156,{PF} Z" fill="#ffb455" opacity="0.85" filter="url(#ts-b1)"></path>'
              f'<path d="M 1137,{PF - 6} C 1135,{PF - 14} 1138,{PF - 19} 1146,{PF - 19} C 1154,{PF - 19} 1157,{PF - 14} 1155,{PF - 6} Z" fill="#231a16"></path>'
              f'<ellipse cx="1146" cy="{PF - 19}" rx="8.4" ry="1.8" fill="#0e0a08"></ellipse>'
              f'<path d="M 1137.6,{PF - 8} C 1136,{PF - 14} 1139,{PF - 18} 1143,{PF - 19}" stroke="#ffcf96" stroke-width="0.9" stroke-opacity="0.55" fill="none"></path>'
              f'<path d="M 1150,{PF - 19} L 1160,{PF - 32}" stroke="#4a3626" stroke-width="1.2"></path>')
    # a gull resting on the stem head
    props += ('<g transform="translate(896 346)"><path d="M -6,-3 C -4,-7 2,-8 6,-5 L 9,-6 C 8,-3 6,-1 3,0 L -4,0 C -6,-0.6 -7,-2 -6,-3 Z" fill="#efe4d2"></path>'
              '<path d="M -1,-5.6 C 2,-6.8 6,-5 8.6,-5.6 C 6,-3 2,-2.4 -1,-3 Z" fill="#7a7076"></path>'
              '<circle cx="-4.6" cy="-5.4" r="2.4" fill="#f4ece0"></circle><path d="M -7,-5.4 L -9.6,-5" stroke="#e0a030" stroke-width="1"></path></g>')
    b += props

    # ---- old timbers taken off the hull, stacked on the slipway: tarred, silvered, split
    pile = ''
    rows = [(PF - 1, 1328, 1500, 5), (PF - 6, 1334, 1494, 5), (PF - 11, 1342, 1486, 4), (PF - 15.6, 1350, 1470, 4), (PF - 19.6, 1366, 1446, 3)]
    for (y, xa, xb, n) in rows:
        x = xa + rnd.uniform(-6, 6)
        for _ in range(n):
            pass
        L = xb - xa
        x0 = xa + rnd.uniform(-8, 8); x1 = xb + rnd.uniform(-8, 8)
        th = rnd.uniform(4, 5.2)
        col = rnd.choice(OLD)
        # side face, a jagged rotten end on the right, a lit end face on the left
        pile += (f'<path d="M {f(x0)},{f(y)} L {f(x1)},{f(y - 0.6)} L {f(x1 + 2)},{f(y - th * 0.5)} L {f(x1 - 1)},{f(y - th)} L {f(x0)},{f(y - th)} Z" fill="{col}"></path>'
                 f'<path d="M {f(x0 - 2.6)},{f(y + 0.6)} L {f(x0)},{f(y)} L {f(x0)},{f(y - th)} L {f(x0 - 2.6)},{f(y - th + 0.8)} Z" fill="#9a8270"></path>'
                 f'<path d="M {f(x0)},{f(y - th)} L {f(x1 - 1)},{f(y - th)}" stroke="#d9b48a" stroke-width="0.7" stroke-opacity="0.45"></path>'
                 f'<path d="M {f(x0 + 6)},{f(y - th * 0.5)} L {f(x0 + L * 0.4)},{f(y - th * 0.45)} M {f(x0 + L * 0.55)},{f(y - th * 0.6)} L {f(x1 - 10)},{f(y - th * 0.55)}" '
                 f'stroke="#141010" stroke-width="0.6" stroke-opacity="0.55"></path>')
        # salt bloom
        pile += f'<path d="M {f(x0 + rnd.uniform(10, 40))},{f(y - 1.2)} l {f(rnd.uniform(20, 50))},-0.4" stroke="#d6d0c2" stroke-width="1.4" stroke-opacity="0.35"></path>'
    # two planks leaning on the pile, one cracked through
    pile += (f'<path d="M 1316,{PF} L 1320,{PF} L 1392,{PF - 25} L 1388,{PF - 27} Z" fill="#3a3029"></path>'
             f'<path d="M 1316,{PF} L 1388,{PF - 27}" stroke="#e3b47c" stroke-width="0.7" stroke-opacity="0.5"></path>'
             f'<path d="M 1490,{PF} L 1495,{PF} L 1478,{PF - 34} L 1474,{PF - 33} Z" fill="#4f4741"></path>'
             f'<path d="M 1484,{PF - 14} l -3,2 l 3,1" stroke="#120d0b" stroke-width="0.8" fill="none"></path>')
    b += pile

    # ---- foreground water below the slipway, with a broken reflection of the lit wall
    b = b[:q0] + f'<g id="ts-q" transform="translate({DX} 0)">' + b[q0:] + '</g>'
    b += (f'<clipPath id="ts-below"><rect x="0" y="{PB}" width="1600" height="{700 - PB}"></rect></clipPath>'
          f'<g clip-path="url(#ts-below)"><g filter="url(#ts-refl)" opacity="0.7"><use href="#ts-q" transform="translate(0 {2 * PB}) scale(1 -1)"></use></g></g>')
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
        glint += (f'<rect x="{f(x - w / 2)}" y="{f(y)}" width="{f(w)}" height="{f(0.6 + dep * 1.2)}" rx="0.6" fill="#fff2d2" fill-opacity="0.55" '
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
        lap += (f'<path d="M {x0},{PB + 2} Q {(x0 + x1) / 2},{PB + 4} {x1},{PB + 2}" stroke="#ffe2b4" stroke-width="1" stroke-opacity="0.5" stroke-dasharray="14 9 30 7" fill="none" '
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
    sx, sy = WX + SHOULDER[0] * FS, WY + SHOULDER[1] * FS
    adze = (f'<g transform="translate({f(sx)} {f(sy)}) scale({FS})"><g style="animation: hx-theseus-adze 2.6s ease-in-out infinite">{ADZE}</g></g>')
    chips = ''
    hx_ = sx - 17.4 * FS
    for i in range(4):
        chips += (f'<g transform="translate({f(hx_ + i * 1.5)} {f(pt - 1)})"><g style="animation: hx-theseus-chip 2.6s ease-out {f(-i * 0.05)}s infinite">'
                  f'<path d="M 0,0 q 1.6,-2 3.2,0" stroke="#ffe4b0" stroke-width="1" fill="none"></path></g></g>')
    # pennant at the masthead
    flag = (f'<g transform="translate({MX + 1} 178)"><g style="animation: hx-theseus-flag 3.1s ease-in-out infinite">'
            '<path d="M 0,-3.4 C 14,-4.6 30,-1.6 54,-0.6 L 44,1.2 L 52,2.6 C 30,2.6 14,3 0,3.4 Z" fill="#a33a22"></path>'
            '<path d="M 0,-3.4 C 14,-4.6 30,-1.6 54,-0.6" stroke="#ffb27a" stroke-width="0.8" stroke-opacity="0.75" fill="none"></path>'
            '<path d="M 8,1 C 20,1.4 30,1.2 44,1.2" stroke="#5a1a10" stroke-width="0.8" stroke-opacity="0.5" fill="none"></path></g></g>')
    smoke = ('<defs><radialGradient id="ts-smk"><stop offset="0" stop-color="#e6d2bc" stop-opacity="0.95"></stop>'
             '<stop offset="1" stop-color="#9a8c86" stop-opacity="0"></stop></radialGradient></defs>')
    for i in range(5):
        smoke += (f'<g transform="translate(1146 {PF - 22})"><ellipse cx="0" cy="0" rx="8" ry="6" fill="url(#ts-smk)" '
                  f'style="transform-box: fill-box; transform-origin: center; animation: hx-theseus-smoke 9s ease-out {f(-i * 1.8)}s infinite"></ellipse></g>')
    sail = ('<g style="animation: hx-theseus-sail 170s linear -40s infinite"><g transform="translate(300 360) scale(0.55)">'
            '<path d="M -30,-4 C -20,3 22,3 34,-7 L 30,-9 C 16,-5 -16,-5 -28,-9 Z" fill="#3e3036"></path>'
            '<path d="M 0,-8 L 0,-58" stroke="#3e3036" stroke-width="1.8"></path>'
            '<path d="M -20,-54 C -6,-57 8,-57 22,-54 C 24,-42 23,-26 20,-14 C 6,-16 -6,-16 -18,-14 C -21,-26 -22,-42 -20,-54 Z" fill="#e9c69a"></path>'
            '<path d="M -20,-54 C -21,-42 -21,-26 -18,-14" stroke="#fff0d2" stroke-width="1.4" fill="none"></path>'
            '<path d="M 8,-55 C 10,-42 10,-28 8,-15" stroke="#b88a68" stroke-width="2" stroke-opacity="0.5" fill="none"></path>'
            '<path d="M -30,-2 C -16,4 20,4 34,-4" fill="none" stroke="#ffe0b0" stroke-opacity="0.35" stroke-width="2"></path></g></g>')
    motes = ''
    for _ in range(14):
        x = rnd.uniform(960, 1180); y = rnd.uniform(380, 462)
        fl = rnd.uniform(9, 16); tw_ = rnd.uniform(2.5, 5)
        motes += (f'<g style="animation: hx-float {f(fl)}s ease-in-out {f(-rnd.uniform(0, fl))}s infinite"><circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(0.5, 0.9))}" fill="#ffe8c0" '
                  f'style="animation: hx-tw {f(tw_)}s ease-in-out {f(-rnd.uniform(0, tw_))}s infinite"></circle></g>')
    layers = [sail + birds, glint + lap, f'<g transform="translate({DX} 0)">' + smoke + hang + flag + adze + chips + motes + '</g>']
    return dict(base=b, layers=layers, holes={}, bg=META['bg'])
