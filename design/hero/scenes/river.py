"""Heraclitus' river: hero scene. `scene(rnd)` returns the dict that gen.py renders."""
import math

from common import *


# @keyframes used only by this scene. New ones are named hx-river-*.
KEYFRAMES = """@keyframes hx-flow{from{transform:translateX(-1600px)}to{transform:translateX(0)}}
@keyframes hx-flap{0%,100%{transform:scaleY(1)}50%{transform:scaleY(-.5)}}
@keyframes hx-rock{0%,100%{transform:rotate(-.8deg) translateY(0)}50%{transform:rotate(.9deg) translateY(1.5px)}}@keyframes hx-spin{0%,100%{transform:rotate(-14deg) translateY(0)}50%{transform:rotate(12deg) translateY(1.5px)}}@keyframes hx-ring2{0%{transform:scale(.05);opacity:0}3%{opacity:.8}32%,100%{transform:scale(1);opacity:0}}"""


# ---- river detail helpers
def ridge_y(pts, x):
    """Height of a ridge (list of 'x,y' strings) at x, by linear interpolation."""
    P = [tuple(map(float, p.split(','))) for p in pts]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
    return P[-1][1]


def temple(x, y, s=1.0, col='#8e7888', lit='#f3cfa6'):
    """A ruined Doric temple on a far hill: stepped base, broken colonnade, a fragment of entablature."""
    o = ''
    w = 78 * s
    for k in range(3):                       # stylobate steps
        o += f'<rect x="{f(x - w / 2 - (3 - k) * 2 * s)}" y="{f(y - (k + 1) * 2.2 * s)}" width="{f(w + (3 - k) * 4 * s)}" height="{f(2.4 * s)}" fill="{col}"></rect>'
    top = y - 6.6 * s
    hs = [26, 26, 26, 19, 26, 11, 7]          # broken columns to the right
    for k, h in enumerate(hs):
        cx = x - w / 2 + 5 * s + k * (w - 10 * s) / (len(hs) - 1)
        hh = h * s
        o += (f'<path d="M {f(cx - 2.4 * s)},{f(top)} L {f(cx - 1.9 * s)},{f(top - hh)} L {f(cx + 1.9 * s)},{f(top - hh)} L {f(cx + 2.4 * s)},{f(top)} Z" fill="{col}"></path>'
              f'<rect x="{f(cx + 1.2 * s)}" y="{f(top - hh)}" width="{f(0.9 * s)}" height="{f(hh)}" fill="{lit}" opacity="0.35"></rect>')
        if h == 26:
            o += f'<rect x="{f(cx - 3 * s)}" y="{f(top - hh - 1.4 * s)}" width="{f(6 * s)}" height="{f(1.4 * s)}" fill="{col}"></rect>'
    # entablature over the first four columns, with a broken pediment corner
    ex0 = x - w / 2 + 2 * s; ex1 = x - w / 2 + 5 * s + 3 * (w - 10 * s) / 6 + 4 * s
    ey = top - 26 * s - 1.4 * s
    o += (f'<rect x="{f(ex0)}" y="{f(ey - 5 * s)}" width="{f(ex1 - ex0)}" height="{f(5 * s)}" fill="{col}"></rect>'
          f'<path d="M {f(ex0 - 1 * s)},{f(ey - 5 * s)} L {f(ex0 + 22 * s)},{f(ey - 13 * s)} L {f(ex0 + 25 * s)},{f(ey - 11.5 * s)} L {f(ex0 + 18 * s)},{f(ey - 5 * s)} Z" fill="{col}"></path>'
          f'<rect x="{f(ex0)}" y="{f(ey - 5 * s)}" width="{f(ex1 - ex0)}" height="{f(0.8 * s)}" fill="{lit}" opacity="0.4"></rect>')
    # rubble on the steps
    for k in range(5):
        bx = x + w * 0.15 + k * 6 * s
        o += f'<rect x="{f(bx)}" y="{f(top - 2.2 * s)}" width="{f(4.5 * s)}" height="{f(2.2 * s)}" fill="{col}" transform="rotate({(k * 17) % 20 - 10} {f(bx)} {f(top)})"></rect>'
    return o


def cypress(x, y, h, w, col, lit=None):
    o = (f'<path d="M {f(x)},{f(y)} C {f(x - w * 0.62)},{f(y - h * 0.18)} {f(x - w * 0.5)},{f(y - h * 0.62)} {f(x - w * 0.12)},{f(y - h * 0.94)} '
         f'L {f(x + w * 0.04)},{f(y - h)} C {f(x + w * 0.46)},{f(y - h * 0.66)} {f(x + w * 0.6)},{f(y - h * 0.22)} {f(x)},{f(y)} Z" fill="{col}"></path>')
    if lit:
        o += (f'<path d="M {f(x + w * 0.04)},{f(y - h)} C {f(x + w * 0.46)},{f(y - h * 0.66)} {f(x + w * 0.6)},{f(y - h * 0.22)} {f(x + w * 0.2)},{f(y - h * 0.05)}" '
              f'fill="none" stroke="{lit}" stroke-opacity="0.35" stroke-width="0.9"></path>')
    return o


def rock(rnd, x, y, w, h):
    pts = [(x - w / 2, y)]
    for k in range(1, 6):
        t = k / 6
        pts.append((x - w / 2 + w * t + rnd.uniform(-w * 0.05, w * 0.05), y - h * math.sin(t * math.pi) ** 0.7 * rnd.uniform(0.8, 1.1)))
    pts.append((x + w / 2, y))
    d = 'M ' + ' L '.join(f'{f(a)},{f(b)}' for a, b in pts) + ' Z'
    top = 'M ' + ' L '.join(f'{f(a)},{f(b)}' for a, b in pts[2:-1])
    return (f'<path d="{d}" fill="#0d0f16"></path>'
            f'<path d="{top}" fill="none" stroke="#f6cf9c" stroke-opacity="0.55" stroke-width="1.3" stroke-linejoin="round"></path>'
            f'<ellipse cx="{f(x)}" cy="{f(y + 1)}" rx="{f(w * 0.7)}" ry="{f(2.2)}" fill="#e8d6c0" opacity="0.28"></ellipse>')


# the moored boat, drawn at the origin (bow to the left), keel at y=0
BOAT = ('M -74,-10 C -70,-4 -60,2 -40,4 L 46,4 C 58,3 66,-2 70,-12 L 64,-12 C 58,-6 50,-5 40,-5 '
        'L -40,-5 C -54,-5 -64,-8 -68,-14 Z')
BOAT_RIM = 'M -68,-14 C -64,-8 -54,-5 -40,-5 L 40,-5 C 50,-5 58,-6 64,-12 L 70,-12'
LEAF = 'M -8,0 C -5,-4 3,-4.6 8,-0.6 C 3,2.8 -4,3 -8,0 Z'


# ------------------------------------------------------------------ Heraclitus' river
def ridge(rnd, x0, x1, y, amp, step, freq, dip=None):
    ph = [rnd.uniform(0, 6.3) for _ in range(3)]
    pts = []
    x = x0
    while x <= x1 + step:
        t = x / 1600
        yy = y - amp * (0.55 * math.sin(t * freq + ph[0]) + 0.3 * math.sin(t * freq * 2.7 + ph[1]) + 0.15 * math.sin(t * freq * 6.1 + ph[2]))
        if dip:
            yy += dip[1] * math.exp(-((x - dip[0]) / dip[2]) ** 2)
        pts.append(f'{f(x)},{f(yy)}')
        x += step
    return pts


def _wader():
    """Backlit figure standing thigh-deep, head turned a little toward the sun (beard showing), a cloak
    over the left shoulder, right hand on a staff. Built as a smooth outline through landmarks."""
    body = [(0, -155), (6.5, -153.6), (10.4, -149.6), (12, -143.5), (11.8, -137), (10.2, -131.5), (7.6, -127.6),
            (7.4, -124.2), (13, -121.6), (21, -119.2), (27, -116), (31, -111), (33.2, -104),
            (34.6, -96), (35.6, -87), (37.4, -79.5), (40.6, -74.6), (44.6, -73.2), (48.6, -71.4), (49.4, -67.6),
            (47, -64.2), (42.4, -64.4), (37, -67.2), (31.6, -71.4), (25.4, -66), (24, -56), (24, -44), (25, -30),
            (26, -14), (26, 4), (-26, 4),
            (-27.4, -6), (-31, -14), (-34.6, -24), (-36.4, -38), (-37, -54), (-36.4, -72), (-35.2, -88), (-33.4, -102),
            (-29.6, -111), (-22.6, -116.6), (-14.6, -120.4), (-8.6, -123), (-8.2, -125.4),
            (-10.6, -124.4), (-13.2, -123.2), (-13.8, -127.4), (-13.4, -133), (-12.8, -140), (-11, -147), (-6.6, -152.6)]
    staff = 'M 43.6,-188 L 46.4,-188 L 47.6,12 L 44.4,12 Z'
    return catmull(body) + ' ' + staff


WADER = _wader()
# folds of the cloak: from the left shoulder down across the back to the right hip
WADER_FOLDS = ['M -26,-114 C -12,-92 4,-60 20,-26', 'M -31,-104 C -18,-80 -4,-48 8,-12', 'M -34,-88 C -24,-64 -14,-36 -6,-4',
               'M -35,-66 C -30,-48 -24,-28 -20,-2', 'M -18,-118 C -4,-104 10,-88 24,-74']


def scene(rnd):
    H = 402                 # horizon
    SX, SY = 1180, 338      # sun
    FX, FY = 1258, 536      # wader at the waterline
    FS = 0.86
    band = lambda y0, y1, fx, fy, seed, col, a, b_: (
        f'<filter id="rv-n{seed}" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="{fx} {fy}" numOctaves="3" seed="{seed}"></feTurbulence>'
        f'<feColorMatrix values="0 0 0 0 {col[0]}  0 0 0 0 {col[1]}  0 0 0 0 {col[2]}  {a} 0 0 0 {b_}"></feColorMatrix></filter>')
    d = '<defs>' + GRAIN + f'''
<linearGradient id="rv-sky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#18223a"></stop><stop offset="0.36" stop-color="#46506c"></stop><stop offset="0.64" stop-color="#9c7b88"></stop><stop offset="0.86" stop-color="#e0a582"></stop><stop offset="1" stop-color="#f4c995"></stop></linearGradient>
<radialGradient id="rv-sun" cx="{SX}" cy="{SY}" r="560" gradientUnits="userSpaceOnUse" gradientTransform="translate({SX} {SY}) scale(1.5 0.72) translate(-{SX} -{SY})">
<stop offset="0" stop-color="#fff3d6" stop-opacity="0.95"></stop><stop offset="0.08" stop-color="#ffdca6" stop-opacity="0.7"></stop><stop offset="0.38" stop-color="#f29e6c" stop-opacity="0.22"></stop><stop offset="1" stop-color="#f29e6c" stop-opacity="0"></stop></radialGradient>
<linearGradient id="rv-water" x1="0" y1="{H}" x2="0" y2="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#d9a585"></stop><stop offset="0.1" stop-color="#b08580"></stop><stop offset="0.42" stop-color="#585a70"></stop><stop offset="1" stop-color="#191e2c"></stop></linearGradient>
<linearGradient id="rv-col" x1="0" y1="{H}" x2="0" y2="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#fff1d2" stop-opacity="0.95"></stop><stop offset="0.45" stop-color="#ffd59c" stop-opacity="0.55"></stop><stop offset="1" stop-color="#f0b07a" stop-opacity="0.08"></stop></linearGradient>
<linearGradient id="rv-fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.4" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>
<filter id="rv-cl1" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0012 0.009" numOctaves="5" seed="21"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.33  0 0 0 0 0.31  0 0 0 0 0.42  2.6 0 0 0 -1.12"></feColorMatrix></filter>
<filter id="rv-cl2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0016 0.016" numOctaves="5" seed="5"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.78  0 0 0 0 0.6  2.8 0 0 0 -1.3"></feColorMatrix></filter>
<mask id="rv-m1" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="20" width="1600" height="270" fill="url(#rv-fade)"></rect></mask>
<mask id="rv-m2" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="250" width="1600" height="135" fill="url(#rv-fade)"></rect></mask>
{band(0, 0, 0.007, 0.3, 31, (0.07, 0.08, 0.13), 1.9, -0.92)}
{band(0, 0, 0.0035, 0.11, 32, (0.07, 0.08, 0.13), 1.8, -0.88)}
{band(0, 0, 0.0016, 0.045, 33, (0.06, 0.07, 0.11), 1.7, -0.84)}
{band(0, 0, 0.006, 0.2, 34, (1, 0.9, 0.78), 1.6, -0.86)}
<mask id="rv-w1" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="{H}" width="1600" height="90" fill="url(#rv-fade)"></rect></mask>
<mask id="rv-w2" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="{H + 40}" width="1600" height="170" fill="url(#rv-fade)"></rect></mask>
<mask id="rv-w3" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="{H + 140}" width="1600" height="320" fill="url(#rv-fade)"></rect></mask>
<filter id="rv-glint" x="-20%" y="0" width="140%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.16" numOctaves="2" seed="40" result="n"></feTurbulence>
<feColorMatrix in="n" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  3.2 0 0 0 -1.55" result="m"></feColorMatrix>
<feGaussianBlur in="SourceGraphic" stdDeviation="6" result="s"></feGaussianBlur><feComposite in="s" in2="m" operator="in"></feComposite></filter>
<filter id="rv-b1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>
<filter id="rv-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2"></feGaussianBlur></filter>
<filter id="rv-b4" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4"></feGaussianBlur></filter>
<filter id="rv-b16" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="16"></feGaussianBlur></filter>
<filter id="rv-wave" x="-40%" y="-10%" width="180%" height="130%"><feTurbulence type="fractalNoise" baseFrequency="0.015 0.2" numOctaves="2" seed="2" result="t"></feTurbulence>
<feDisplacementMap in="SourceGraphic" in2="t" scale="18" xChannelSelector="R" yChannelSelector="G"></feDisplacementMap><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>
<radialGradient id="rv-vig" cx="900" cy="330" r="1000" gradientUnits="userSpaceOnUse"><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.6"></stop></radialGradient>
</defs>'''
    b = d
    # sky, clouds, sun
    b += f'<rect width="1600" height="{H + 2}" fill="url(#rv-sky)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#rv-cl1)" mask="url(#rv-m1)"></rect>'
    b += f'<rect width="1600" height="{H + 2}" fill="url(#rv-sun)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#rv-cl2)" mask="url(#rv-m2)" opacity="0.8"></rect>'
    b += f'<circle cx="{SX}" cy="{SY}" r="19" fill="#fff8e8" filter="url(#rv-b1)"></circle>'
    # hills: hazy far range, mid range, treeline -- all dip near the sun
    far = ridge(rnd, -20, 1620, H - 40, 30, 14, 8, (SX - 40, 26, 300))
    b += f'<polygon points="-20,{H + 2} {" ".join(far)} 1620,{H + 2}" fill="#a28a96" opacity="0.8" filter="url(#rv-b2)"></polygon>'
    b += f'<g opacity="0.85">{temple(430, ridge_y(far, 430) + 3, 0.95)}</g>'
    mid = ridge(rnd, -20, 1620, H - 16, 16, 9, 13, (SX, 12, 260))
    b += f'<polygon points="-20,{H + 2} {" ".join(mid)} 1620,{H + 2}" fill="#63566a" filter="url(#rv-b1)"></polygon>'
    for cx, ch, cw in [(252, 34, 7), (266, 26, 6), (520, 44, 8), (536, 38, 7.5), (552, 30, 6.5), (806, 36, 7), (1452, 30, 7), (1470, 40, 8)]:
        b += cypress(cx, ridge_y(mid, cx) + 4, ch, cw, '#4a3f52', '#f3cfa6' if cx < SX else None)
    trees, x = [], -20.0
    while x < 1620:
        w = rnd.uniform(4, 11)
        near_sun = abs(x - SX) < 200
        h = rnd.uniform(1, 4) if near_sun else rnd.uniform(4, 14)
        trees.append(f'{f(x)},{f(H - h * 0.5)} {f(x + w * 0.5)},{f(H - h - rnd.uniform(1, 5))} {f(x + w)},{f(H - h * 0.6)}')
        x += w
    b += f'<polygon points="-20,{H + 1} {" ".join(trees)} 1620,{H + 1}" fill="#3b3343" filter="url(#rv-b1)"></polygon>'
    # water: sky-graded, perspective streak bands (fine near the horizon, broad near us)
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#rv-water)"></rect>'
    b += (f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#rv-n31)" mask="url(#rv-w1)" opacity="0.6"></rect>'
          f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#rv-n32)" mask="url(#rv-w2)" opacity="0.75"></rect>'
          f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#rv-n33)" mask="url(#rv-w3)" opacity="0.85"></rect>'
          f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#rv-n34)" mask="url(#rv-w2)" opacity="0.28"></rect>')
    # the sun's broken column on the water
    colp = f'{SX - 10},{H} {SX + 10},{H} {SX + 150},700 {SX - 150},700'
    b += f'<polygon points="{colp}" fill="url(#rv-col)" opacity="0.45" filter="url(#rv-b16)"></polygon>'
    b += f'<polygon points="{colp}" fill="url(#rv-col)" filter="url(#rv-glint)"></polygon>'
    b += f'<rect x="0" y="{H - 1.5}" width="1600" height="3" fill="#f6d3a6" opacity="0.4" filter="url(#rv-b1)"></rect>'
    # the wader, backlit, and a broken reflection
    b += ('<clipPath id="rv-wl"><rect x="-80" y="-200" width="160" height="201"></rect></clipPath>'
          f'<g transform="translate({FX} {FY}) scale({FS} {-FS * 0.85})" opacity="0.5" filter="url(#rv-wave)"><path d="{WADER}" fill="#141722" clip-path="url(#rv-wl)"></path></g>'
          f'<g transform="translate({FX} {FY}) scale({FS})"><g clip-path="url(#rv-wl)">'
          f'<path d="{WADER}" fill="#f4c690" opacity="0.18" filter="url(#rv-b4)"></path>'
          f'<path d="{WADER}" fill="#ffd9a6" opacity="0.8" transform="translate(-2.2 -2.4)" filter="url(#rv-b1)"></path>'
          f'<path d="{WADER}" fill="#12151d"></path>'
          '<clipPath id="rv-wc"><path d="' + WADER + '"></path></clipPath><g clip-path="url(#rv-wc)">'
          + ''.join(f'<path d="{d}" fill="none" stroke="#05060a" stroke-opacity="{0.42 - k * 0.05:.2f}" stroke-width="{3.6 - k * 0.4:.1f}" stroke-linecap="round"></path>'
                    f'<path d="{d}" fill="none" stroke="#3a3446" stroke-opacity="{0.34 - k * 0.04:.2f}" stroke-width="0.9" stroke-linecap="round" transform="translate(-1.8 -0.4)"></path>'
                    for k, d in enumerate(WADER_FOLDS[:4]))
          + '</g></g></g>')
    b += f'<ellipse cx="{FX + 2}" cy="{FY + 1}" rx="36" ry="2.4" fill="#f8dcae" opacity="0.32" filter="url(#rv-b1)"></ellipse>'
    # near banks and reeds
    b += '<path d="M -20,500 C 120,508 250,556 360,606 C 432,640 474,676 504,720 L -20,720 Z" fill="#0e1017"></path>'
    for (rx_, ry_, rw, rh) in [(1408, 668, 40, 14), (1440, 692, 26, 9), (1360, 696, 18, 6), (598, 676, 30, 9), (1010, 640, 16, 4)]:
        b += rock(rnd, rx_, ry_, rw, rh)
    b += '<path d="M 1640,574 C 1574,580 1520,610 1486,646 C 1470,666 1462,690 1460,720 L 1640,720 Z" fill="#0e1017"></path>'
    reeds = ''
    sway_reeds = []
    for _ in range(130):
        t = rnd.uniform(0, 1)
        if rnd.random() < 0.75:
            x = -20 + t * 500; y = 500 + (t ** 1.6) * 214
        else:
            x = 1470 + t * 170; y = 650 - t * 76
        h = rnd.uniform(36, 150) * (1.2 if x < 220 else 1)
        lean = rnd.uniform(-20, 32)
        w = rnd.uniform(1.3, 3)
        one = (f'<path d="M {f(x)},{f(y + 4)} Q {f(x + lean * 0.25)},{f(y - h * 0.6)} {f(x + lean)},{f(y - h)} '
               f'Q {f(x + lean * 0.25 + w)},{f(y - h * 0.6)} {f(x + w * 2)},{f(y + 4)} Z" fill="#0c0e14"></path>')
        if rnd.random() < 0.1:
            cx, cy = x + lean * 0.92, y - h * 0.92
            one += f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="2.6" ry="11" transform="rotate({f(lean * 0.5)} {f(cx)} {f(cy)})" fill="#0c0e14"></ellipse>'
        if h > 96 and x < 460 and len(sway_reeds) < 22:
            dur = 4.2 + (len(sway_reeds) % 5) * 0.55
            sway_reeds.append(f'<g style="transform-box: fill-box; transform-origin: 50% 100%; animation: hx-sway {f(dur)}s ease-in-out {f(-len(sway_reeds) * 0.37)}s infinite">{one}</g>')
        else:
            reeds += one
    b += reeds
    b += '<rect width="1600" height="700" fill="url(#rv-vig)"></rect>' + grain_rect()

    # ---- animated layers
    flow = '<g style="animation: hx-flow 70s linear infinite">'
    for _ in range(64):
        y = H + 4 + (rnd.random() ** 1.4) * (700 - H - 10)
        dep = (y - H) / (700 - H)
        w = 10 + dep * 150 * rnd.uniform(0.4, 1.2)
        x = rnd.uniform(0, 1600)
        op = rnd.uniform(0.07, 0.2) * (1.15 - dep * 0.7)
        hh = 0.6 + dep * 1.4
        col = '#ffe0b8' if dep < 0.35 or abs(x - SX) < 220 else '#c3c9dc'
        for dx in (0, 1600):
            flow += f'<rect x="{f(x + dx)}" y="{f(y)}" width="{f(w)}" height="{f(hh)}" rx="{f(hh / 2)}" fill="{col}" fill-opacity="{op:.2f}"></rect>'
    flow += '</g>'
    spark = ''
    for _ in range(54):
        y = H + 2 + (rnd.random() ** 1.25) * (690 - H)
        dep = (y - H) / (700 - H)
        x = SX + rnd.gauss(0, 8 + dep * 60)
        w = 4 + dep * 30 * rnd.uniform(0.5, 1.2)
        dur = rnd.uniform(1.6, 3.4)
        spark += (f'<rect x="{f(x - w / 2)}" y="{f(y)}" width="{f(w)}" height="{f(0.9 + dep * 1.8)}" rx="1" fill="#fff5de" fill-opacity="0.75" '
                  f'style="animation: hx-tw {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></rect>')
    rings = ''
    mask = (f'<defs><mask id="rv-rm" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect width="1600" height="700" fill="#fff"></rect>'
            f'<g transform="translate({FX} {FY}) scale({FS})"><path d="{WADER}" fill="#000" stroke="#000" stroke-width="3"></path></g></mask></defs>')
    for i in range(3):
        rings += (f'<ellipse cx="{FX - 1}" cy="{FY + 1}" rx="150" ry="12" fill="none" stroke="#f6d4a2" stroke-width="1.2" vector-effect="non-scaling-stroke" '
                  f'style="transform-box: fill-box; transform-origin: center; animation: hx-ring 8s ease-out {f(-i * 8 / 3)}s infinite"></ellipse>')
    mist = ('<defs><radialGradient id="rv-mist"><stop offset="0" stop-color="#f3e3d6" stop-opacity="0.26"></stop><stop offset="1" stop-color="#f3e3d6" stop-opacity="0"></stop></radialGradient></defs>'
            f'<ellipse cx="520" cy="{H + 8}" rx="560" ry="26" fill="url(#rv-mist)" style="animation: hx-drift 40s ease-in-out infinite"></ellipse>'
            f'<ellipse cx="1340" cy="{H + 22}" rx="420" ry="18" fill="url(#rv-mist)" style="animation: hx-drift 52s ease-in-out -24s infinite"></ellipse>')
    birds = ''
    for (y, sc, dl) in [(176, 1.0, 0.0), (198, 0.8, -2.6), (162, 0.75, -5.1), (214, 0.65, -61.0)]:
        birds += (f'<g style="animation: hx-proc 150s linear {f(dl - 40)}s infinite"><g transform="translate(0 {y}) scale({sc})">'
                  f'<path d="M -10,0 Q -5,-5 0,0 Q 5,-5 10,0" fill="none" stroke="#262230" stroke-width="1.7" stroke-linecap="round" '
                  f'style="transform-box: fill-box; transform-origin: 50% 100%; animation: hx-flap 1.5s ease-in-out {f(dl)}s infinite"></path></g></g>')
    # a small ferry poled across the far water; masked so it passes behind the wader
    ferry = ('<g style="animation: hx-proc 210s linear -66s infinite"><g transform="translate(0 434) scale(0.3)">'
             '<g transform="translate(0 6) scale(1 -0.7)" opacity="0.3"><path d="' + BOAT + '" fill="#2a2836"></path></g>'
             '<g style="animation: hx-rock 5s ease-in-out infinite">'
             '<path d="M 74,-2 L 170,-7 M 74,1 L 170,6" stroke="#f3dcc0" stroke-opacity="0.35" stroke-width="2.4"></path>'
             '<path d="' + BOAT + '" fill="#262431"></path>'
             '<path d="' + BOAT_RIM + '" fill="none" stroke="#f6cf9c" stroke-opacity="0.55" stroke-width="3"></path>'
             # the ferryman, leaning on a long pole
             '<path d="M 18,-8 C 16,-26 15,-40 17,-52 C 18,-60 21,-64 24,-64 C 27,-64 30,-60 30,-52 L 34,-30 C 34,-20 32,-12 30,-8 Z" fill="#262431"></path>'
             '<circle cx="24" cy="-72" r="7.5" fill="#262431"></circle>'
             '<path d="M 46,-104 L -6,30" stroke="#262431" stroke-width="3.2" stroke-linecap="round"></path>'
             '<path d="M 17,-52 C 18,-60 21,-64 24,-64 M 17.5,-75 C 19,-79 22,-80 24,-80" fill="none" stroke="#f6cf9c" stroke-opacity="0.5" stroke-width="2.4"></path>'
             '</g></g></g>')
    leaf = ('<g style="animation: hx-proc 140s linear -50s infinite"><g transform="translate(0 598)">'
            '<g style="animation: hx-spin 7s ease-in-out infinite">'
            '<ellipse cx="0" cy="3" rx="9" ry="1.6" fill="#141722" opacity="0.4"></ellipse>'
            f'<g transform="scale(1.3)"><path d="{LEAF}" fill="#9a5a28"></path>'
            '<path d="M -7,0 L 7,-0.6" stroke="#5a3016" stroke-width="0.6"></path>'
            '<path d="M -7.4,-0.4 C -4,-3.6 3,-4.2 7.6,-0.8" fill="none" stroke="#ffd9a6" stroke-opacity="0.7" stroke-width="0.7"></path></g>'
            '</g></g></g>')
    fish = ''
    for (cx, cy, rx, ry, dur, dl) in [(822, 470, 46, 4, 13, -3), (706, 530, 70, 6.5, 19, -11), (1500, 520, 52, 5, 23, -17)]:
        for k in range(2):
            fish += (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#f3dcc0" stroke-width="1" vector-effect="non-scaling-stroke" '
                     f'style="transform-box: fill-box; transform-origin: center; animation: hx-ring2 {dur}s ease-out {f(dl - k * 0.7)}s infinite"></ellipse>')
    wisps = ('<defs><radialGradient id="rv-wisp"><stop offset="0" stop-color="#f6d4c2" stop-opacity="0.2"></stop>'
             '<stop offset="0.5" stop-color="#f6d4c2" stop-opacity="0.09"></stop><stop offset="1" stop-color="#f6d4c2" stop-opacity="0"></stop></radialGradient></defs>')
    for (cx, cy, rx, ry, dur, dl) in [(380, 160, 340, 18, 70, 0), (930, 236, 260, 14, 90, -40), (1380, 292, 300, 15, 80, -22), (620, 304, 220, 11, 64, -10)]:
        wisps += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#rv-wisp)" style="animation: hx-drift {dur}s ease-in-out {dl}s infinite"></ellipse>'
    return dict(base=b, layers=[wisps, mask + '<g mask="url(#rv-rm)">' + flow + spark + rings + fish + ferry + '</g>', mist + birds + leaf, ''.join(sway_reeds)],
                holes={}, bg='#46506c')
