"""Putnam's brain in a vat: hero scene. `scene(rnd)` returns the dict that gen.py renders."""
import math

from common import *


# @keyframes used only by this scene. New ones are named hx-vat-*.
KEYFRAMES = """@keyframes hx-dash{to{stroke-dashoffset:-1000}}
@keyframes hx-hover{0%,100%{transform:translateY(-5px)}50%{transform:translateY(6px)}}@keyframes hx-bubble{0%{transform:translateY(0);opacity:0}10%{opacity:.9}100%{transform:translateY(-320px);opacity:0}}
@keyframes hx-gridflow{0%{transform:translateY(0);opacity:0}25%{opacity:.9}100%{transform:translateY(34px);opacity:.9}}@keyframes hx-needle{0%,100%{transform:rotate(-38deg)}22%{transform:rotate(6deg)}41%{transform:rotate(-14deg)}63%{transform:rotate(30deg)}82%{transform:rotate(-4deg)}}
@keyframes hx-wave{from{transform:translateX(0)}to{transform:translateX(-60px)}}"""


# ------------------------------------------------------------------ Putnam's brain in a vat
CEREBRUM = ('M -100,10 C -108,-20 -96,-56 -64,-72 C -36,-86 4,-88 36,-78 C 70,-68 98,-44 104,-12 '
            'C 108,8 100,24 86,32 C 76,38 64,38 54,34 C 44,30 30,32 18,36 C 0,42 -30,42 -48,34 '
            'C -60,28 -66,22 -72,24 C -84,28 -96,24 -100,10 Z')
CEREBELLUM = 'M 40,20 C 58,14 86,20 94,34 C 99,48 84,58 62,56 C 47,54 34,40 40,20 Z'
STEM = 'M 24,22 C 34,30 38,48 36,68 L 30,92 L 19,90 C 22,72 20,52 10,32 Z'


# ---- vat scene detail helpers
def flask(x, y, h, liq='#3fd4c4'):
    """Erlenmeyer flask standing on the bench at (x, y)."""
    w = h * 0.62; nk = h * 0.14
    body = (f'M {f(x - nk / 2)},{f(y - h)} L {f(x - nk / 2)},{f(y - h * 0.62)} L {f(x - w / 2)},{f(y - 3)} Q {f(x - w / 2)},{f(y)} {f(x - w / 2 + 4)},{f(y)} '
            f'L {f(x + w / 2 - 4)},{f(y)} Q {f(x + w / 2)},{f(y)} {f(x + w / 2)},{f(y - 3)} L {f(x + nk / 2)},{f(y - h * 0.62)} L {f(x + nk / 2)},{f(y - h)} Z')
    ly = y - h * 0.3
    t = (h * 0.3) / (h * 0.62 - 3)
    lx0 = x - w / 2 + (w / 2 - nk / 2) * t; lx1 = x + w / 2 - (w / 2 - nk / 2) * t
    liquid = f'M {f(lx0)},{f(ly)} L {f(x - w / 2)},{f(y - 3)} Q {f(x - w / 2)},{f(y)} {f(x - w / 2 + 4)},{f(y)} L {f(x + w / 2 - 4)},{f(y)} Q {f(x + w / 2)},{f(y)} {f(x + w / 2)},{f(y - 3)} L {f(lx1)},{f(ly)} Z'
    return (f'<path d="{liquid}" fill="{liq}" fill-opacity="0.45"></path>'
            f'<line x1="{f(lx0)}" y1="{f(ly)}" x2="{f(lx1)}" y2="{f(ly)}" stroke="#c9fff8" stroke-opacity="0.6" stroke-width="1"></line>'
            f'<path d="{body}" fill="#bff7f0" fill-opacity="0.06" stroke="#bff7f0" stroke-opacity="0.45" stroke-width="1.3" stroke-linejoin="round"></path>'
            f'<rect x="{f(x - nk / 2 - 2)}" y="{f(y - h - 2)}" width="{f(nk + 4)}" height="3" rx="1.5" fill="#bff7f0" fill-opacity="0.4"></rect>'
            f'<line x1="{f(x + nk / 2 + 1)}" y1="{f(y - h * 0.58)}" x2="{f(x + w / 2 - 3)}" y2="{f(y - 6)}" stroke="#fff" stroke-opacity="0.35" stroke-width="1.6"></line>')


def beaker(x, y, w, h, fill_to=0.45, liq='#7dffb0'):
    ly = y - h * fill_to
    o = (f'<rect x="{f(x - w / 2)}" y="{f(ly)}" width="{f(w)}" height="{f(y - ly)}" fill="{liq}" fill-opacity="0.22"></rect>'
         f'<line x1="{f(x - w / 2)}" y1="{f(ly)}" x2="{f(x + w / 2)}" y2="{f(ly)}" stroke="#c9fff8" stroke-opacity="0.6" stroke-width="1"></line>'
         f'<path d="M {f(x - w / 2 - 3)},{f(y - h)} L {f(x - w / 2)},{f(y - h + 3)} L {f(x - w / 2)},{f(y)} L {f(x + w / 2)},{f(y)} L {f(x + w / 2)},{f(y - h)}" '
         'fill="#bff7f0" fill-opacity="0.05" stroke="#bff7f0" stroke-opacity="0.45" stroke-width="1.3" stroke-linejoin="round"></path>')
    for k in range(1, 5):
        yy = y - h * k / 5
        o += f'<line x1="{f(x - w / 2 + 2)}" y1="{f(yy)}" x2="{f(x - w / 2 + (8 if k % 2 == 0 else 5))}" y2="{f(yy)}" stroke="#bff7f0" stroke-opacity="0.5" stroke-width="0.8"></line>'
    o += f'<line x1="{f(x + w / 2 - 4)}" y1="{f(y - h + 4)}" x2="{f(x + w / 2 - 4)}" y2="{f(y - 4)}" stroke="#fff" stroke-opacity="0.3" stroke-width="1.6"></line>'
    return o


def tube_rack(x, y, n=5):
    o = (f'<rect x="{x}" y="{y - 24}" width="{n * 14 + 8}" height="4" fill="#1d2a2b"></rect><rect x="{x}" y="{y - 6}" width="{n * 14 + 8}" height="6" fill="#1d2a2b"></rect>'
         f'<rect x="{x}" y="{y - 24}" width="2.4" height="24" fill="#1d2a2b"></rect><rect x="{x + n * 14 + 5.6}" y="{y - 24}" width="2.4" height="24" fill="#1d2a2b"></rect>')
    cols = ['#7dffb0', '#3fd4c4', '#ffb54d', '#3fd4c4', '#a6fff2', '#7dffb0']
    for k in range(n):
        tx = x + 8 + k * 14; lv = 0.3 + (k * 37 % 50) / 100
        o += (f'<rect x="{tx - 3.5}" y="{y - 40 + 40 * (1 - lv)}" width="7" height="{f(40 * lv - 4)}" fill="{cols[k % 6]}" fill-opacity="0.4"></rect>'
              f'<path d="M {tx - 3.5},{y - 42} L {tx - 3.5},{y - 6} Q {tx},{y - 2} {tx + 3.5},{y - 6} L {tx + 3.5},{y - 42}" fill="none" stroke="#bff7f0" stroke-opacity="0.5" stroke-width="1"></path>')
    o += f'<rect x="{x}" y="{y - 24}" width="{n * 14 + 8}" height="1" fill="#6fb4ab" opacity="0.5"></rect>'
    return o


def control_box(x, y, w, h):
    """Instrument box on the bench: meter, knobs, LED row (LEDs and needle animated separately)."""
    o = (f'<rect x="{x}" y="{y - h}" width="{w}" height="{h}" rx="4" fill="#162123"></rect>'
         f'<rect x="{x}" y="{y - h}" width="{w}" height="1.6" rx="1" fill="#6f9592" opacity="0.6"></rect>'
         f'<rect x="{x + 3}" y="{y - h + 3}" width="{w - 6}" height="{h - 6}" rx="3" fill="none" stroke="#0a1112" stroke-width="1.2"></rect>')
    mx, my, mw, mh = x + 10, y - h + 10, w * 0.42, h * 0.56
    o += (f'<rect x="{f(mx)}" y="{f(my)}" width="{f(mw)}" height="{f(mh)}" rx="2" fill="#d7e6d9"></rect>'
          f'<path d="M {f(mx + 8)},{f(my + mh - 8)} A {f(mw / 2 - 8)} {f(mw / 2 - 8)} 0 0 1 {f(mx + mw - 8)},{f(my + mh - 8)}" fill="none" stroke="#2b3a3a" stroke-width="0.8"></path>')
    pcx, pcy, pr = mx + mw / 2, my + mh - 8, mw / 2 - 8
    for k in range(9):
        a = math.radians(180 + 22.5 * k)
        o += (f'<line x1="{f(pcx + pr * math.cos(a))}" y1="{f(pcy + pr * math.sin(a))}" x2="{f(pcx + (pr - (4 if k % 2 == 0 else 2.4)) * math.cos(a))}" '
              f'y2="{f(pcy + (pr - (4 if k % 2 == 0 else 2.4)) * math.sin(a))}" stroke="#2b3a3a" stroke-width="0.8"></line>')
    o += f'<path d="M {f(pcx + pr * math.cos(math.radians(315)))},{f(pcy + pr * math.sin(math.radians(315)))} A {f(pr)} {f(pr)} 0 0 1 {f(pcx + pr)},{f(pcy)}" fill="none" stroke="#c0392b" stroke-width="1.6"></path>'
    kx0 = x + w * 0.6
    for k in range(3):
        kx = kx0 + k * (w * 0.13)
        o += (f'<circle cx="{f(kx)}" cy="{f(y - h * 0.62)}" r="6.4" fill="#0b1314"></circle><circle cx="{f(kx)}" cy="{f(y - h * 0.62)}" r="4.6" fill="#2b3b3c"></circle>'
              f'<line x1="{f(kx)}" y1="{f(y - h * 0.62)}" x2="{f(kx + 3.6 * math.cos(k * 1.7 - 1))}" y2="{f(y - h * 0.62 + 3.6 * math.sin(k * 1.7 - 1))}" stroke="#a9c4c1" stroke-width="1.1"></line>')
    for k in range(6):
        o += f'<circle cx="{f(kx0 - 2 + k * 9)}" cy="{f(y - h * 0.22)}" r="2.2" fill="#0b1314"></circle>'
    return o, (pcx, pcy, pr), [(kx0 - 2 + k * 9, y - h * 0.22) for k in range(6)]


def wall_poster(x, y, w, h):
    """An out-of-focus anatomical chart: a brain in side view with leader lines."""
    o = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#10292a"></rect>'
         f'<rect x="{x + 6}" y="{y + 6}" width="{w - 12}" height="{h - 12}" fill="none" stroke="#3a7a73" stroke-opacity="0.4" stroke-width="1.2"></rect>'
         f'<g transform="translate({x + w * 0.44} {y + h * 0.52}) scale({w / 330})" fill="none" stroke="#5fd0c4" stroke-opacity="0.55" stroke-width="2.4">'
         f'<path d="{CEREBRUM}"></path><path d="{CEREBELLUM}"></path><path d="{STEM}"></path>'
         '<path d="M -60,-50 C -30,-30 -10,-60 20,-40 M -80,-10 C -50,0 -30,-20 0,-6 M 30,-56 C 50,-30 70,-40 90,-20 M -40,20 C -10,10 20,20 50,10" stroke-opacity="0.35"></path></g>')
    for k, (px_, py_) in enumerate([(0.25, 0.34), (0.5, 0.26), (0.7, 0.44), (0.38, 0.62)]):
        lx = x + w * px_; ly = y + h * py_
        side = x + w - 14 if px_ > 0.45 else x + 14
        o += (f'<line x1="{f(lx)}" y1="{f(ly)}" x2="{f(side)}" y2="{f(ly - 10 + k * 3)}" stroke="#5fd0c4" stroke-opacity="0.35" stroke-width="1"></line>'
              f'<rect x="{f(side - (22 if side > lx else 0))}" y="{f(ly - 13 + k * 3)}" width="22" height="3" fill="#5fd0c4" fill-opacity="0.3"></rect>')
    o += f'<rect x="{x + 14}" y="{y + 14}" width="{w * 0.5}" height="5" fill="#5fd0c4" fill-opacity="0.35"></rect>'
    return o


def scene(rnd):
    CX, R = 1140, 112
    GT, GB = 158, 540          # glass top / bottom
    LS = 200                   # liquid surface
    BX, BY = 1140, 352         # brain
    d = '<defs>' + GRAIN
    d += ('<linearGradient id="vt-wall" x1="0" y1="0" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#050b0d"></stop><stop offset="0.8" stop-color="#0b1a1d"></stop><stop offset="1" stop-color="#081214"></stop></linearGradient>'
          f'<radialGradient id="vt-halo" cx="{CX}" cy="360" r="620" gradientUnits="userSpaceOnUse" gradientTransform="translate({CX} 360) scale(1.25 0.9) translate(-{CX} -360)">'
          '<stop offset="0" stop-color="#3fd4c4" stop-opacity="0.5"></stop><stop offset="0.25" stop-color="#1c8d86" stop-opacity="0.22"></stop><stop offset="0.6" stop-color="#0d4a48" stop-opacity="0.07"></stop><stop offset="1" stop-color="#0d4a48" stop-opacity="0"></stop></radialGradient>'
          '<filter id="vt-tex" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.01 0.015" numOctaves="5" seed="2"></feTurbulence>'
          '<feDiffuseLighting surfaceScale="3" lighting-color="#fff"><feDistantLight azimuth="20" elevation="60"></feDistantLight></feDiffuseLighting>'
          '<feComponentTransfer><feFuncR type="linear" slope="0.35" intercept="0.68"></feFuncR><feFuncG type="linear" slope="0.35" intercept="0.68"></feFuncG><feFuncB type="linear" slope="0.35" intercept="0.68"></feFuncB></feComponentTransfer></filter>'
          f'<radialGradient id="vt-liq" cx="{BX}" cy="{BY - 10}" r="230" gradientUnits="userSpaceOnUse" gradientTransform="translate({BX} {BY}) scale(0.75 1.25) translate(-{BX} -{BY})">'
          '<stop offset="0" stop-color="#8ff7ea"></stop><stop offset="0.35" stop-color="#3cc4b6"></stop><stop offset="0.75" stop-color="#11706b"></stop><stop offset="1" stop-color="#073a39"></stop></radialGradient>'
          f'<clipPath id="vt-glass"><path d="M {CX - R},{LS} A {R} 18 0 0 0 {CX + R},{LS} L {CX + R},{GB} A {R} 20 0 0 1 {CX - R},{GB} Z"></path></clipPath>'
          '<filter id="vt-caus" x="0" y="0" width="100%" height="100%"><feTurbulence type="turbulence" baseFrequency="0.03 0.012" numOctaves="2" seed="8"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.75  0 0 0 0 1  0 0 0 0 0.95  -4 0 0 0 1.1"></feColorMatrix></filter>'
          f'<linearGradient id="vt-steel" x1="{CX - R - 12}" y1="0" x2="{CX + R + 12}" y2="0" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#0b1213"></stop><stop offset="0.18" stop-color="#3b4a4b"></stop><stop offset="0.32" stop-color="#8fa3a3"></stop><stop offset="0.42" stop-color="#3a4849"></stop>'
          '<stop offset="0.78" stop-color="#1b2425"></stop><stop offset="0.9" stop-color="#4e6262"></stop><stop offset="1" stop-color="#0a1011"></stop></linearGradient>'
          f'<linearGradient id="vt-steeltop" x1="0" y1="110" x2="0" y2="160" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5f7273"></stop><stop offset="1" stop-color="#1e2829"></stop></linearGradient>'
          '<linearGradient id="vt-bench" x1="0" y1="566" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#132527"></stop><stop offset="0.08" stop-color="#0a1416"></stop><stop offset="1" stop-color="#030708"></stop></linearGradient>'
          '<linearGradient id="vt-crt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d2a1c"></stop><stop offset="1" stop-color="#051309"></stop></linearGradient>'
          '<pattern id="vt-scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1.2" fill="#000" fill-opacity="0.45"></rect></pattern>'
          '<filter id="vt-b1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.1"></feGaussianBlur></filter>'
          '<filter id="vt-b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"></feGaussianBlur></filter>'
          '<filter id="vt-b10" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10"></feGaussianBlur></filter>'
          '<filter id="vt-b30" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="30"></feGaussianBlur></filter>'
          '<radialGradient id="vt-vig" cx="1050" cy="330" r="1000" gradientUnits="userSpaceOnUse"><stop offset="0.4" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.75"></stop></radialGradient>'
          '</defs>')
    b = d
    b += '<rect width="1600" height="700" fill="url(#vt-wall)"></rect>'
    b += '<rect width="1600" height="566" fill="#fff" filter="url(#vt-tex)" style="mix-blend-mode: multiply" opacity="0.8"></rect>'
    b += '<rect width="1600" height="700" fill="url(#vt-halo)"></rect>'
    # out-of-focus shelves of jars on the left
    shelf = ''
    for sy in (214, 352):
        shelf += f'<rect x="-20" y="{sy}" width="640" height="7" fill="#183033"></rect><rect x="-20" y="{sy}" width="640" height="1.5" fill="#4fa59c" opacity="0.4"></rect>'
        x = 10.0
        while x < 590:
            w = rnd.uniform(26, 52); h = rnd.uniform(40, 96)
            shelf += (f'<rect x="{f(x)}" y="{f(sy - h)}" width="{f(w)}" height="{f(h)}" rx="{f(min(10, w / 4))}" fill="#0e2224" fill-opacity="0.9"></rect>'
                      f'<rect x="{f(x + w * 0.7)}" y="{f(sy - h + 6)}" width="{f(w * 0.12)}" height="{f(h - 12)}" rx="2" fill="#5fd0c4" fill-opacity="{rnd.uniform(0.1, 0.28):.2f}"></rect>')
            x += w + rnd.uniform(6, 22)
    b += f'<g filter="url(#vt-b3)">{shelf}</g>'
    b += f'<g filter="url(#vt-b3)" opacity="0.85">{wall_poster(690, 108, 200, 160)}</g>'
    # wall monitors: the world the brain is fed
    mons = [(1256, 168, 118, 90), (1386, 182, 104, 80)]
    for (x, y, w, h) in mons:
        b += (f'<rect x="{x - 8}" y="{y - 8}" width="{w + 16}" height="{h + 26}" rx="10" fill="#151d1f"></rect>'
              f'<rect x="{x - 8}" y="{y - 8}" width="{w + 16}" height="2" rx="1" fill="#59706f" opacity="0.6"></rect>'
              f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="url(#vt-crt)"></rect>'
              f'<circle cx="{x + w - 6}" cy="{y + h + 9}" r="2" fill="#7dffb0" opacity="0.7"></circle>')
    x, y, w, h = mons[0]
    hz = y + h * 0.58
    world = (f'<polyline points="{x + 6},{f(hz)} {x + 24},{f(hz - 16)} {x + 38},{f(hz - 8)} {x + 56},{f(hz - 30)} {x + 76},{f(hz - 6)} {x + 92},{f(hz - 18)} {x + w - 6},{f(hz)}" fill="none"></polyline>'
             f'<line x1="{x + 4}" y1="{f(hz)}" x2="{x + w - 4}" y2="{f(hz)}"></line><circle cx="{x + 96}" cy="{f(hz - 34)}" r="7"></circle>')
    for k in range(-5, 6):
        world += f'<line x1="{f(x + w / 2 + k * 6)}" y1="{f(hz)}" x2="{f(x + w / 2 + k * 30)}" y2="{y + h - 4}"></line>'
    for yy in (hz + 8, hz + 18, hz + 32):
        world += f'<line x1="{x + 6}" y1="{f(yy)}" x2="{x + w - 6}" y2="{f(yy)}"></line>'
    b += (f'<clipPath id="vt-mA"><rect x="{x + 3}" y="{y + 3}" width="{w - 6}" height="{h - 6}" rx="8"></rect></clipPath><g clip-path="url(#vt-mA)">'
          f'<g fill="none" stroke="#7dffb0" stroke-width="3" opacity="0.35" filter="url(#vt-b3)">{world}</g>'
          f'<g fill="none" stroke="#a8ffc9" stroke-width="1.1">{world}</g></g>')
    for (x, y, w, h) in mons:
        b += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="url(#vt-scan)"></rect>'
              f'<rect x="{x - 30}" y="{y - 30}" width="{w + 60}" height="{h + 60}" fill="#4dff9a" opacity="0.06" filter="url(#vt-b30)"></rect>')
    b += '<rect x="1236" y="290" width="380" height="8" fill="#152022"></rect><rect x="1236" y="290" width="380" height="1.5" fill="#5a8a84" opacity="0.5"></rect>'
    # cables from the lid: two up into the ceiling, one to the monitors
    cables = [f'M {CX - 8},112 C {CX - 10},40 {CX - 60},0 {CX - 90},-20', f'M {CX + 6},112 C {CX + 8},50 {CX + 40},10 {CX + 70},-20',
              f'M {CX + 16},116 C {CX + 60},60 1200,90 1230,180 C 1240,214 1250,250 1262,290']
    for c in cables:
        b += (f'<path d="{c}" fill="none" stroke="#070c0d" stroke-width="9" stroke-linecap="round"></path>'
              f'<path d="{c}" fill="none" stroke="#5d8f8a" stroke-width="1.6" stroke-opacity="0.45" transform="translate(-2 0)"></path>')
    # bench with the vat's reflection
    b += '<rect x="0" y="566" width="1600" height="134" fill="url(#vt-bench)"></rect><rect x="0" y="566" width="1600" height="1.5" fill="#6fb4ab" opacity="0.35"></rect>'
    b += f'<ellipse cx="{CX}" cy="600" rx="190" ry="34" fill="#3fd4c4" opacity="0.28" filter="url(#vt-b30)"></ellipse>'
    b += f'<rect x="{CX - R * 0.7}" y="580" width="{R * 1.4}" height="110" fill="#3fd4c4" opacity="0.1" filter="url(#vt-b10)"></rect>'
    # bench clutter: test tubes, a flask, a beaker; an instrument box on the right
    b += tube_rack(846, 566) + flask(958, 566, 64) + beaker(1002, 566, 24, 42, 0.5)
    cb, (NCX, NCY, NR), LEDS = control_box(1292, 566, 156, 64)
    b += cb
    # the vat: liquid, caustics, back wall of the glass
    b += f'<rect x="{CX - R - 40}" y="{GT - 30}" width="{2 * R + 80}" height="{GB - GT + 60}" fill="#3fd4c4" opacity="0.18" filter="url(#vt-b30)"></rect>'
    b += (f'<g clip-path="url(#vt-glass)"><rect x="{CX - R}" y="{LS - 20}" width="{2 * R}" height="{GB - LS + 40}" fill="url(#vt-liq)"></rect>'
          f'<rect x="{CX - R}" y="{LS - 20}" width="{2 * R}" height="{GB - LS + 40}" fill="#fff" filter="url(#vt-caus)" opacity="0.16"></rect>'
          f'<ellipse cx="{CX}" cy="{GB}" rx="{R}" ry="20" fill="#062b2a" opacity="0.6" filter="url(#vt-b3)"></ellipse></g>')
    b += f'<path d="M {CX - R},{GT} L {CX - R},{LS}  A {R} 18 0 0 0 {CX + R},{LS} L {CX + R},{GT} Z" fill="#9ef3ea" opacity="0.06"></path>'
    b += f'<ellipse cx="{CX}" cy="{LS}" rx="{R}" ry="18" fill="#b4fff5" fill-opacity="0.18" stroke="#c9fff8" stroke-opacity="0.5" stroke-width="1.2"></ellipse>'
    # pedestal and lid
    b += (f'<path d="M {CX - R - 12},{GB - 6} L {CX - R - 12},{GB + 32} A {R + 12} 20 0 0 0 {CX + R + 12},{GB + 32} L {CX + R + 12},{GB - 6} Z" fill="url(#vt-steel)"></path>'
          f'<ellipse cx="{CX}" cy="{GB - 6}" rx="{R + 12}" ry="20" fill="none" stroke="#9fb6b5" stroke-opacity="0.5" stroke-width="1.4"></ellipse>'
          f'<rect x="{CX - 70}" y="{GB + 14}" width="40" height="6" rx="2" fill="#071011"></rect>'
          f'<path d="M {CX - R - 8},{GT - 26} L {CX - R - 8},{GT + 4} A {R + 8} 20 0 0 0 {CX + R + 8},{GT + 4} L {CX + R + 8},{GT - 26} Z" fill="url(#vt-steel)"></path>'
          f'<ellipse cx="{CX}" cy="{GT - 26}" rx="{R + 8}" ry="20" fill="url(#vt-steeltop)"></ellipse>'
          f'<rect x="{CX - 22}" y="{GT - 50}" width="44" height="26" fill="url(#vt-steel)"></rect><ellipse cx="{CX}" cy="{GT - 50}" rx="22" ry="5" fill="#6c8080"></ellipse>')
    for k in range(-4, 5):
        bx = CX + (R + 4) * math.sin(k * 0.33)
        by = GT + 4 + 18 * math.cos(k * 0.33) - 10
        b += f'<circle cx="{f(bx)}" cy="{f(by)}" r="2.6" fill="#a7bcbc"></circle>'
    b += f'<path d="M {CX - R - 8},{GT + 4} A {R + 8} 20 0 0 0 {CX + R + 8},{GT + 4}" fill="none" stroke="#3fd4c4" stroke-opacity="0.45" stroke-width="2" filter="url(#vt-b1)"></path>'
    b += '<rect width="1600" height="700" fill="url(#vt-vig)"></rect>' + grain_rect()

    # ---- mid (baked with transparency, floats): brain, electrodes, wires to the lid
    m = ('<defs><filter id="br-gyri" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
         '<feTurbulence type="turbulence" baseFrequency="0.058 0.042" numOctaves="2" seed="5" result="t"></feTurbulence>'
         '<feColorMatrix in="t" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.4 0 0 0 0" result="h"></feColorMatrix>'
         '<feDiffuseLighting in="h" surfaceScale="7" lighting-color="#fff" result="L0"><feDistantLight azimuth="235" elevation="48"></feDistantLight></feDiffuseLighting>'
         '<feComponentTransfer in="L0" result="L"><feFuncR type="linear" slope="0.55" intercept="0.5"></feFuncR><feFuncG type="linear" slope="0.55" intercept="0.5"></feFuncG><feFuncB type="linear" slope="0.55" intercept="0.5"></feFuncB></feComponentTransfer>'
         '<feColorMatrix in="t" values="0 0 0 0 0.36  0 0 0 0 0.17  0 0 0 0 0.18  -9 0 0 0 1.1" result="S"></feColorMatrix>'
         '<feBlend in="SourceGraphic" in2="L" mode="multiply" result="B"></feBlend>'
         '<feComposite in="S" in2="B" operator="over" result="C"></feComposite><feComposite in="C" in2="SourceGraphic" operator="in"></feComposite></filter>'
         '<filter id="br-folia" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
         '<feTurbulence type="turbulence" baseFrequency="0.02 0.16" numOctaves="2" seed="9" result="t"></feTurbulence>'
         '<feColorMatrix in="t" values="0 0 0 0 0.42  0 0 0 0 0.22  0 0 0 0 0.22  -5 0 0 0 0.95" result="S"></feColorMatrix>'
         '<feComposite in="S" in2="SourceGraphic" operator="over" result="C"></feComposite><feComposite in="C" in2="SourceGraphic" operator="in"></feComposite></filter>'
         f'<clipPath id="br-c1"><path d="{CEREBRUM}"></path></clipPath><clipPath id="br-c2"><path d="{CEREBELLUM}"></path></clipPath>'
         '<radialGradient id="br-shade" cx="-40" cy="-60" r="170" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity="0.22"></stop><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#1b0f12" stop-opacity="0.45"></stop></radialGradient>'
         '<filter id="br-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2"></feGaussianBlur></filter></defs>')
    el = [(-58, -62), (-14, -84), (34, -76), (78, -46)]
    wires = ''
    for i, (ex, ey) in enumerate(el):
        tx = -54 + i * 36
        wires += (f'<path d="M {ex},{ey} C {ex},{ey - 60} {tx},{GT + 70 - BY} {tx},{GT + 38 - BY}" fill="none" stroke="#0a1a1b" stroke-width="2.6"></path>'
                  f'<path d="M {ex},{ey} C {ex},{ey - 60} {tx},{GT + 70 - BY} {tx},{GT + 38 - BY}" fill="none" stroke="#9ff3e8" stroke-opacity="0.35" stroke-width="0.9" transform="translate(-1 0)"></path>')
    m += (f'<g transform="translate({BX} {BY}) scale(1.02)">'
          f'<g clip-path="url(#vt-glass-m)">{wires}</g>'
          f'<path d="{STEM}" fill="#d6aea6"></path><path d="{STEM}" fill="url(#br-shade)"></path>'
          f'<g clip-path="url(#br-c2)"><rect x="32" y="12" width="70" height="48" fill="#e0b8ae" filter="url(#br-folia)"></rect></g>'
          f'<path d="{CEREBELLUM}" fill="url(#br-shade)"></path>'
          '<path d="M 4,30 C 30,34 60,30 96,20" fill="none" stroke="#2a1416" stroke-width="12" stroke-opacity="0.55" filter="url(#br-b2)"></path>'
          f'<g clip-path="url(#br-c1)"><rect x="-110" y="-92" width="220" height="140" fill="#ebc3b9" filter="url(#br-gyri)"></rect>'
          f'<path d="{CEREBRUM}" fill="url(#br-shade)"></path>'
          '<path d="M -52,22 C -30,10 -6,4 22,-8" fill="none" stroke="#3a1c20" stroke-width="3.2" stroke-opacity="0.7" stroke-linecap="round" filter="url(#br-b2)"></path>'
          '<path d="M 8,-86 C 10,-60 2,-34 -4,-6" fill="none" stroke="#3a1c20" stroke-width="2.6" stroke-opacity="0.55" stroke-linecap="round" filter="url(#br-b2)"></path></g>'
          f'<path d="{CEREBRUM}" fill="#2fb5a8" opacity="0.18" style="mix-blend-mode: multiply"></path>')
    for (ex, ey) in el:
        m += f'<ellipse cx="{ex}" cy="{ey}" rx="5" ry="3" fill="#c7d6d4"></ellipse><ellipse cx="{ex}" cy="{ey - 0.8}" rx="3" ry="1.4" fill="#f4ffff"></ellipse>'
    m += '</g>'
    m = m.replace('<g clip-path="url(#vt-glass-m)">', f'<g>')

    # ---- animated, in front: glass highlights (gradients only), bubbles, pulses, monitors, LED
    glass = (f'<defs><linearGradient id="vt-gl" x1="{CX - R}" y1="0" x2="{CX + R}" y2="0" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#021213" stop-opacity="0.55"></stop><stop offset="0.07" stop-color="#e8fffb" stop-opacity="0.32"></stop><stop offset="0.12" stop-color="#e8fffb" stop-opacity="0.04"></stop>'
             '<stop offset="0.22" stop-color="#e8fffb" stop-opacity="0.12"></stop><stop offset="0.3" stop-color="#e8fffb" stop-opacity="0"></stop>'
             '<stop offset="0.86" stop-color="#e8fffb" stop-opacity="0"></stop><stop offset="0.93" stop-color="#e8fffb" stop-opacity="0.2"></stop><stop offset="1" stop-color="#021213" stop-opacity="0.6"></stop></linearGradient></defs>'
             f'<path d="M {CX - R},{GT} L {CX - R},{GB} A {R} 20 0 0 0 {CX + R},{GB} L {CX + R},{GT} Z" fill="url(#vt-gl)"></path>'
             f'<path d="M {CX - R},{GB} A {R} 20 0 0 0 {CX + R},{GB}" fill="none" stroke="#c9fff8" stroke-opacity="0.35" stroke-width="1.4"></path>'
             f'<defs><linearGradient id="vt-steel2" x1="{CX - R - 12}" y1="0" x2="{CX + R + 12}" y2="0" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#0b1213"></stop><stop offset="0.18" stop-color="#3b4a4b"></stop><stop offset="0.32" stop-color="#8fa3a3"></stop><stop offset="0.42" stop-color="#3a4849"></stop>'
             '<stop offset="0.78" stop-color="#1b2425"></stop><stop offset="0.9" stop-color="#4e6262"></stop><stop offset="1" stop-color="#0a1011"></stop></linearGradient></defs>'
             f'<path d="M {CX - R - 8},{GT + 2} L {CX - R - 8},{GT + 30} A {R + 8} 20 0 0 0 {CX + R + 8},{GT + 30} L {CX + R + 8},{GT + 2} A {R + 8} 20 0 0 1 {CX - R - 8},{GT + 2} Z" fill="url(#vt-steel2)"></path>'
             f'<path d="M {CX - R - 8},{GT + 30} A {R + 8} 20 0 0 0 {CX + R + 8},{GT + 30}" fill="none" stroke="#7ff2e4" stroke-opacity="0.55" stroke-width="1.6"></path>')
    bub = ''
    for _ in range(26):
        x = CX + rnd.uniform(-R * 0.85, R * 0.85)
        y0 = rnd.uniform(GB - 30, GB - 4)
        r = rnd.uniform(1.4, 4.2) if rnd.random() < 0.8 else rnd.uniform(4.5, 7)
        dur = rnd.uniform(5, 10)
        bub += (f'<circle cx="{f(x)}" cy="{f(y0)}" r="{f(r)}" fill="#dffff9" fill-opacity="0.18" stroke="#e8fffb" stroke-opacity="0.75" stroke-width="0.9" '
                f'style="animation: hx-bubble {f(dur)}s ease-in {f(-rnd.uniform(0, dur))}s infinite"></circle>')
    pulses = ''
    for i, c in enumerate(cables):
        pulses += (f'<path d="{c}" fill="none" stroke="#a6fff2" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="7 93" '
                   f'style="animation: hx-dash {f(7 + i * 1.3)}s linear {f(-i * 2.1)}s infinite"></path>')
    x, y, w, h = mons[1]
    wave = ''
    for row, (amp, per, col) in enumerate([(10, 20, '#a8ffc9'), (6, 12, '#7dffb0'), (14, 30, '#c8ffe0')]):
        yy = y + 22 + row * 25
        pts = ' '.join(f'{f(x + 4 + k * 2)},{f(yy + amp * math.sin(k * 2 * 2 * math.pi / per) * (0.6 + 0.4 * math.sin(k * 0.21)))}' for k in range(0, int((w + 70) / 2)))
        wave += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.2"></polyline>'
    mon = (f'<defs><clipPath id="vt-mc"><rect x="{x + 3}" y="{y + 3}" width="{w - 6}" height="{h - 6}" rx="8"></rect></clipPath></defs>'
           f'<g clip-path="url(#vt-mc)"><g style="animation: hx-wave 3s linear infinite">{wave}</g></g>'
           f'<rect x="{mons[0][0]}" y="{mons[0][1]}" width="{mons[0][2]}" height="12" fill="#c8ffe0" fill-opacity="0.12" '
           f'style="animation: hx-scan 4.5s linear infinite"></rect>')
    led = f'<circle cx="{CX - 80}" cy="{GB + 17}" r="2.6" fill="#ffb54d" style="animation: hx-tw 2.2s ease-in-out infinite"></circle>'
    glow = (f'<defs><radialGradient id="vt-pulse" cx="{CX}" cy="{BY}" r="330" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#7ff2e4" stop-opacity="0.22"></stop>'
            '<stop offset="1" stop-color="#7ff2e4" stop-opacity="0"></stop></radialGradient></defs>'
            f'<rect width="1600" height="700" fill="url(#vt-pulse)" style="mix-blend-mode: screen; animation: hx-breathe 6s ease-in-out infinite"></rect>')
    # graduations printed on the front of the glass
    grad = ''
    gx = CX - R + 16
    for k, yy in enumerate(range(GB - 24, LS + 30, -15)):
        big = k % 5 == 0
        grad += f'<line x1="{gx}" y1="{yy}" x2="{gx + (16 if big else 8)}" y2="{yy}" stroke="#d6fff9" stroke-opacity="{0.55 if big else 0.35}" stroke-width="1.1"></line>'
        if big and k:
            grad += f'<text x="{gx + 20}" y="{yy + 3.5}" font-family="Helvetica, Arial, sans-serif" font-size="9.5" fill="#d6fff9" fill-opacity="0.5">{k // 5 * 2}L</text>'
    # the scene on monitor A scrolls toward the viewer
    xA, yA, wA, hA = mons[0]
    hzA = yA + hA * 0.58
    flowA = (f'<defs><clipPath id="vt-mA2"><rect x="{xA + 3}" y="{yA + 3}" width="{wA - 6}" height="{hA - 6}" rx="8"></rect></clipPath></defs><g clip-path="url(#vt-mA2)">'
             + ''.join(f'<g style="animation: hx-gridflow 2.4s ease-in {f(-k * 0.8)}s infinite"><line x1="{xA + 4}" y1="{f(hzA)}" x2="{xA + wA - 4}" y2="{f(hzA)}" stroke="#a8ffc9" stroke-width="1.1"></line></g>' for k in range(3))
             + '</g>')
    needle = (f'<g transform="translate({f(NCX)} {f(NCY)})"><g style="animation: hx-needle 5.2s ease-in-out infinite">'
              f'<line x1="0" y1="2" x2="0" y2="{f(-(NR - 3))}" stroke="#1a1a1a" stroke-width="1.1"></line></g><circle r="2.2" fill="#1a1a1a"></circle></g>')
    leds = ''.join(f'<circle cx="{f(lx)}" cy="{f(ly)}" r="2.2" fill="{"#7dffb0" if k < 4 else "#ffb54d"}" style="animation: hx-blink 1.8s linear {f(k * 0.3)}s infinite"></circle>'
                   for k, (lx, ly) in enumerate(LEDS))
    # neural sparkles riding on the brain (same hover timing as the brain image)
    spk = ('<defs><radialGradient id="vt-spk"><stop offset="0" stop-color="#e8fffb" stop-opacity="0.8"></stop><stop offset="1" stop-color="#7ff2e4" stop-opacity="0"></stop></radialGradient></defs>'
           '<g style="animation: hx-hover 7s ease-in-out infinite">')
    for _ in range(14):
        a = rnd.uniform(0, math.tau); r_ = rnd.random() ** 0.5
        sx_, sy_ = BX - 6 + 82 * r_ * math.cos(a), BY - 26 + 44 * r_ * math.sin(a)
        dur = rnd.uniform(2.2, 4.6)
        spk += (f'<g style="animation: hx-blink {f(dur)}s linear {f(-rnd.uniform(0, dur))}s infinite">'
                f'<circle cx="{f(sx_)}" cy="{f(sy_)}" r="6" fill="url(#vt-spk)"></circle><circle cx="{f(sx_)}" cy="{f(sy_)}" r="1.2" fill="#f2fffd"></circle></g>')
    spk += '</g>'
    return dict(base=b, mid=m, mid_anim='hx-hover 7s ease-in-out infinite',
                layers=[spk + glass + grad + bub + pulses + mon + flowA + led + needle + leds + glow], holes={}, bg='#0b1a1d')
