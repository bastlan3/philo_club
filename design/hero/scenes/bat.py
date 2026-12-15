"""Nagel's bat: hero scene. `scene(rnd)` returns the dict that gen.py renders."""
import math

from common import *


# @keyframes used only by this scene. New ones are named hx-bat-*.
KEYFRAMES = """@keyframes hx-bob{0%,100%{transform:translate(0,0)}50%{transform:translate(46px,-24px)}}@keyframes hx-wx{0%,100%{transform:translateX(-190px)}50%{transform:translateX(170px)}}
@keyframes hx-wing{0%,100%{transform:scale(1,1)}45%{transform:scale(.84,-.42)}}@keyframes hx-shoot{0%{transform:translate(0,0);opacity:0}.6%{opacity:1}5%,100%{transform:translate(300px,140px);opacity:0}}"""


# ---- bat scene detail helpers
def bare_branch(rnd, x, y, ang, length, width, depth, out, joints=None):
    """Recursive dead branch as tapered quads; angle in degrees (180 = pointing left, 270 = up).
    Side branches are kept between slightly drooping and steeply rising, and every limb tapers to a point."""
    a = math.radians(ang)
    segs = 4
    px, py, pw = x, y, width
    for k in range(segs):
        L = length / segs
        a += math.radians(rnd.uniform(-10, 10))
        a = math.radians(min(205 if depth > 1 else 250, max(160, math.degrees(a))))
        nx, ny = px + L * math.cos(a), py + L * math.sin(a)
        nw = max(0.7, width * (1 - (k + 1) / segs * 0.9))
        ox, oy = -math.sin(a), math.cos(a)
        out.append((f'{f(px + ox * pw / 2)},{f(py + oy * pw / 2)} {f(nx + ox * nw / 2)},{f(ny + oy * nw / 2)} '
                    f'{f(nx - ox * nw / 2)},{f(ny - oy * nw / 2)} {f(px - ox * pw / 2)},{f(py - oy * pw / 2)}'))
        if depth > 0 and k in (0, 1, 2) and rnd.random() < 0.85:
            na = math.degrees(a) + (rnd.uniform(28, 62) if rnd.random() < 0.72 else -rnd.uniform(12, 22))
            bare_branch(rnd, nx, ny, na, length * rnd.uniform(0.3, 0.5), nw * 0.7, depth - 1, out)
        if joints is not None:
            joints.append((nx, ny, nw))
        px, py, pw = nx, ny, nw
    return px, py


HANGING_BAT = ('M -1.6,0 L 1.6,0 L 2.6,4 C 7,7 8.2,14 7.2,22 C 6.6,27 4.4,30 2.8,31.2 L 3.8,35.4 L 1.4,33.2 L -1.4,33.2 '
               'L -3.8,35.4 L -2.8,31.2 C -4.4,30 -6.6,27 -7.2,22 C -8.2,14 -7,7 -2.6,4 Z')
HANGING_BAT_RIM = 'M -2.6,4 C -7,7 -8.2,14 -7.2,22 C -6.6,27 -4.4,30 -2.8,31.2'


# ------------------------------------------------------------------ Nagel's bat
WING = ('M 7,-4 L 34,-14 L 62,-24 L 66,-31 L 67,-23 L 92,-17 L 121,-6 Q 98,6 106,27 Q 88,18 80,41 '
        'Q 66,27 48,38 Q 30,27 12,25 L 7,10 Z')
BONES = 'M 7,-4 L 62,-24 L 121,-6 M 62,-24 L 106,27 M 62,-24 L 80,41 M 62,-24 L 48,38'
BATBODY = ('M -7,-12 C -7,-18 -6,-21 -8,-29 L -2.5,-20 L 2.5,-20 L 8,-29 C 6,-21 7,-18 7,-12 C 7,-7 5,-4 3,-3 '
           'C 8,-1 10,8 8,18 C 6,25 3,30 0,33 C -3,30 -6,25 -8,18 C -10,8 -8,-1 -3,-3 C -5,-4 -7,-7 -7,-12 Z')


def spruce(rnd, x, base, h, W):
    out = []
    lean = rnd.uniform(-0.035, 0.035)
    out.append(f'{f(x - 2.2)},{f(base + 60)} {f(x + 2.2)},{f(base + 60)} {f(x + lean * h + 0.6)},{f(base - h)} {f(x + lean * h - 0.6)},{f(base - h)}')
    n = max(6, int(h / 5.5))
    for i in range(n):
        t = i / n
        y = base - h * (0.04 + 0.92 * t)
        cx = x + lean * h * (0.04 + 0.92 * t)
        wmax = W * (1 - t) ** 0.95 + 2.5
        for side in (-1, 1):
            if rnd.random() < 0.08 and t < 0.8:
                continue
            w = wmax * rnd.uniform(0.5, 1.15)
            dr = w * rnd.uniform(0.18, 0.5)
            th = 1.6 + (1 - t) * 4.2 * rnd.uniform(0.6, 1.2)
            pts = [(cx, y - th * 0.7), (cx + side * w * 0.45, y + dr * 0.2 - th * 0.55 + rnd.uniform(-1.4, 1.4)),
                   (cx + side * w * 0.8, y + dr * 0.7 + rnd.uniform(-1, 1)), (cx + side * w, y + dr),
                   (cx + side * w * 0.62, y + dr * 0.62 + th * 0.55), (cx + side * w * 0.3, y + dr * 0.3 + th * 0.8), (cx, y + th)]
            out.append(' '.join(f'{f(px)},{f(py)}' for px, py in pts))
    tx = x + lean * h
    out.append(f'{f(tx - 1.6)},{f(base - h * 0.97)} {f(tx)},{f(base - h - rnd.uniform(6, 12))} {f(tx + 1.6)},{f(base - h * 0.97)}')
    return out


def scene(rnd):
    MX, MY, MR = 1236, 168, 56
    d = '<defs>' + GRAIN
    d += ('<linearGradient id="bt-sky" x1="0" y1="0" x2="0" y2="700" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#04060d"></stop><stop offset="0.4" stop-color="#0c1628"></stop><stop offset="0.68" stop-color="#22324f"></stop><stop offset="0.86" stop-color="#3d5070"></stop><stop offset="1" stop-color="#4a5d7c"></stop></linearGradient>')
    d += (f'<radialGradient id="bt-glow" cx="{MX}" cy="{MY}" r="520" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#d8e2f2" stop-opacity="0.55"></stop><stop offset="0.14" stop-color="#9fb2d0" stop-opacity="0.28"></stop><stop offset="0.5" stop-color="#5f7398" stop-opacity="0.08"></stop><stop offset="1" stop-color="#5f7398" stop-opacity="0"></stop></radialGradient>')
    d += (f'<radialGradient id="bt-moon" cx="{MX}" cy="{MY}" r="{MR}" gradientUnits="userSpaceOnUse">'
          '<stop offset="0.6" stop-color="#9a9aa4" stop-opacity="0"></stop><stop offset="1" stop-color="#9a9aa4" stop-opacity="0.35"></stop></radialGradient>')
    d += f'<clipPath id="bt-mclip"><circle cx="{MX}" cy="{MY}" r="{MR}"></circle></clipPath>'
    d += ('<filter id="bt-maria" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.024" numOctaves="5" seed="11"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.58  0 0 0 0 0.59  0 0 0 0 0.63  3.4 0 0 0 -1.55"></feColorMatrix><feGaussianBlur stdDeviation="0.9"></feGaussianBlur></filter>'
          '<filter id="bt-stars" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="1" seed="7"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  9 0 0 0 -5.2"></feColorMatrix></filter>'
          '<filter id="bt-cl1" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0015 0.007" numOctaves="5" seed="17"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.1  0 0 0 0 0.13  0 0 0 0 0.2  2.6 0 0 0 -1.05"></feColorMatrix></filter>'
          '<filter id="bt-cl2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.002 0.011" numOctaves="5" seed="23"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.66  0 0 0 0 0.72  0 0 0 0 0.84  2.8 0 0 0 -1.4"></feColorMatrix></filter>')
    d += (f'<radialGradient id="bt-near" cx="{MX}" cy="{MY}" r="560" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></radialGradient>'
          '<mask id="bt-mnear" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect width="1600" height="700" fill="url(#bt-near)"></rect></mask>'
          '<linearGradient id="bt-fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.45" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>'
          '<mask id="bt-mcl" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="40" width="1600" height="420" fill="url(#bt-fade)"></rect></mask>'
          '<filter id="bt-b1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.2"></feGaussianBlur></filter>'
          '<filter id="bt-b3" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"></feGaussianBlur></filter>'
          '<filter id="bt-b6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"></feGaussianBlur></filter>'
          '<radialGradient id="bt-mw"><stop offset="0" stop-color="#b8c6e6" stop-opacity="0.15"></stop><stop offset="1" stop-color="#b8c6e6" stop-opacity="0"></stop></radialGradient>'
          '<filter id="bt-b24" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="24"></feGaussianBlur></filter>'
          '<radialGradient id="bt-vig" cx="1000" cy="300" r="1050" gradientUnits="userSpaceOnUse"><stop offset="0.45" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.7"></stop></radialGradient>'
          '</defs>')
    b = d
    b += '<rect width="1600" height="700" fill="url(#bt-sky)"></rect>'
    stars = ''
    for _ in range(340):
        x, y = rnd.uniform(0, 1600), (rnd.random() ** 1.5) * 540
        dm = math.hypot(x - MX, y - MY)
        if dm < MR * 1.6:
            continue
        o = rnd.random() ** 2.2 * 0.9 + 0.08
        o *= min(1, (dm / 420) ** 1.2) * (1 - y / 700)
        stars += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(0.45 + rnd.random() ** 3 * 1.1)}" fill="#e8eeff" fill-opacity="{o:.2f}"></circle>'
    b += stars
    # the milky way: a faint band of dense small stars with a darker dust lane, away from the moon
    mw = ''
    ax, ay, bx_, by_ = 40, 520, 1000, -40
    L = math.hypot(bx_ - ax, by_ - ay); ux, uy = (bx_ - ax) / L, (by_ - ay) / L
    for _ in range(520):
        t = rnd.random(); o = rnd.gauss(0, 34)
        x = ax + ux * L * t - uy * o; y = ay + uy * L * t + ux * o
        if not (0 < x < 1600 and 0 < y < 560) or math.hypot(x - MX, y - MY) < 260:
            continue
        mw += f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(0.3 + rnd.random() ** 3 * 0.7)}" fill="#dfe6ff" fill-opacity="{f((0.12 + rnd.random() * 0.4) * (1 - y / 640))}"></circle>'
    ang = math.degrees(math.atan2(uy, ux)); cx_, cy_ = (ax + bx_) / 2, (ay + by_) / 2
    b += (f'<ellipse cx="{f(cx_)}" cy="{f(cy_)}" rx="{f(L / 2)}" ry="62" fill="url(#bt-mw)" transform="rotate({f(ang)} {f(cx_)} {f(cy_)})"></ellipse>'
          + mw +
          f'<ellipse cx="{f(cx_ + 40)}" cy="{f(cy_ - 10)}" rx="{f(L * 0.36)}" ry="9" fill="#04060d" opacity="0.35" filter="url(#bt-b6)" transform="rotate({f(ang + 1.5)} {f(cx_)} {f(cy_)})"></ellipse>')
    b += '<rect width="1600" height="700" fill="url(#bt-glow)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#bt-cl1)" mask="url(#bt-mcl)"></rect>'
    b += '<g mask="url(#bt-mnear)"><rect width="1600" height="700" fill="#fff" filter="url(#bt-cl2)" mask="url(#bt-mcl)" opacity="0.7"></rect></g>'
    # the moon
    b += (f'<circle cx="{MX}" cy="{MY}" r="{MR + 10}" fill="#dfe8f7" opacity="0.35" filter="url(#bt-b24)"></circle>'
          f'<circle cx="{MX}" cy="{MY}" r="{MR}" fill="#f2efe6"></circle>'
          f'<g clip-path="url(#bt-mclip)"><rect x="{MX - MR}" y="{MY - MR}" width="{2 * MR}" height="{2 * MR}" fill="#fff" filter="url(#bt-maria)" opacity="0.75"></rect>'
          f'<circle cx="{MX}" cy="{MY}" r="{MR}" fill="url(#bt-moon)"></circle></g>')
    b += f'<circle cx="{MX}" cy="{MY}" r="164" fill="none" stroke="#cfd9ef" stroke-opacity="0.07" stroke-width="16" filter="url(#bt-b6)"></circle>'
    # a dead branch reaching in from the top right, passing above the moon
    polys, joints = [], []
    bare_branch(rnd, 1650, 64, 185, 470, 21, 2, polys, joints)
    b += '<g fill="#020308">' + ''.join(f'<polygon points="{p}"></polygon>' for p in polys) + '</g>'
    hx_, hy_, hw_ = min(joints, key=lambda j: abs(j[0] - 1330))
    # far ridge with mist, then the forest
    def row(x0, x1, base, hfn, gap, W):
        polys, x = [], x0
        while x < x1:
            h = hfn(x)
            polys += spruce(rnd, x, base + rnd.uniform(-4, 6), h, W * (h / 120) ** 0.55 * rnd.uniform(0.8, 1.2))
            x += rnd.uniform(*gap)
        return ''.join(f'<polygon points="{p}"></polygon>' for p in polys)
    b += ('<g fill="#1b2740" filter="url(#bt-b1)">' + row(-20, 1640, 566, lambda x: rnd.uniform(26, 58), (9, 20), 11)
          + '<rect x="-20" y="566" width="1640" height="140"></rect></g>')
    b += '<rect x="-100" y="520" width="1800" height="90" fill="#8fa0bd" opacity="0.22" filter="url(#bt-b24)"></rect>'
    b += ('<g fill="#0c1220" filter="url(#bt-b1)">' + row(-30, 1660, 650, lambda x: rnd.uniform(60, 150) if x < 760 else rnd.uniform(40, 95), (16, 34), 20)
          + '<rect x="-20" y="648" width="1640" height="60"></rect></g>')
    b += ('<g fill="#030408">' + row(-40, 820, 712, lambda x: rnd.uniform(200, 330) * (1 - x / 1400), (20, 44), 30)
          + row(1470, 1680, 712, lambda x: rnd.uniform(110, 200), (22, 40), 26) + '</g>')
    b += '<rect width="1600" height="700" fill="url(#bt-vig)"></rect>' + grain_rect()

    # ---- animated: twinkle, moth, bat with sonar
    tw = ''
    for _ in range(26):
        x, y = rnd.uniform(0, 1600), (rnd.random() ** 1.2) * 440
        if math.hypot(x - MX, y - MY) < MR * 2.6:
            continue
        dur = rnd.uniform(2.5, 6)
        tw += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(0.9, 1.6))}" fill="#f2f5ff" '
               f'style="animation: hx-tw {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></circle>')
    moth = ('<g style="animation: hx-bob 7s ease-in-out infinite"><g style="animation: hx-drift 11s ease-in-out infinite">'
            '<g transform="translate(1360 300)"><path d="M 0,0 L -7,-5 L -6,3 Z M 0,0 L 7,-5 L 6,3 Z" fill="#d9d6ca" '
            'style="animation: hx-tw 0.5s linear infinite"></path></g></g></g>')
    wings = (f'<g style="animation: hx-wing 0.42s ease-in-out infinite"><path d="{WING}" fill="#06070c" fill-opacity="0.93"></path>'
             f'<path d="{BONES}" fill="none" stroke="#020306" stroke-width="1.8" stroke-linecap="round"></path></g>')
    rings = ''
    for i in range(3):
        rings += (f'<circle cx="0" cy="-12" r="190" fill="none" stroke="#cfe0ff" stroke-width="1.2" vector-effect="non-scaling-stroke" '
                  f'style="transform-box: fill-box; transform-origin: center; animation: hx-ring 2.7s ease-out {f(-i * 0.9)}s infinite"></circle>')
    batg = (f'<g style="animation: hx-wx 26s ease-in-out infinite"><g style="animation: hx-wy 9.5s ease-in-out infinite">'
            f'<g transform="translate(1080 318) scale(0.95)">{rings}'
            f'<g>{wings}</g><g transform="scale(-1 1)">{wings}</g><path d="{BATBODY}" fill="#040509"></path></g></g></g>')
    hang = (f'<g transform="translate({f(hx_)} {f(hy_ + hw_ * 0.35)}) scale(0.95)"><g style="animation: hx-pend 6.5s ease-in-out infinite">'
            f'<path d="{HANGING_BAT}" fill="#020308"></path><path d="{HANGING_BAT_RIM}" fill="none" stroke="#c8d4ea" stroke-opacity="0.45" stroke-width="0.9"></path></g></g>')
    sky = ('<defs><radialGradient id="bt-cloud"><stop offset="0" stop-color="#8b9bb8" stop-opacity="0.5"></stop><stop offset="0.6" stop-color="#6f809f" stop-opacity="0.22"></stop>'
           '<stop offset="1" stop-color="#6f809f" stop-opacity="0"></stop></radialGradient>'
           '<linearGradient id="bt-meteor" x1="-90" y1="-42" x2="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop>'
           '<stop offset="1" stop-color="#f4f7ff" stop-opacity="0.95"></stop></linearGradient></defs>')
    for (y, rx, ry, dur, dl) in [(MY - 14, 190, 22, 230, -88), (MY + 30, 240, 26, 300, -190), (MY - 60, 150, 16, 260, -20)]:
        sky += f'<g style="animation: hx-proc {dur}s linear {dl}s infinite"><ellipse cx="0" cy="{f(y)}" rx="{rx}" ry="{ry}" fill="url(#bt-cloud)"></ellipse></g>'
    for (x, y, dur, dl) in [(230, 70, 13, -2), (620, 40, 21, -12)]:
        sky += (f'<g transform="translate({x} {y})"><g style="animation: hx-shoot {dur}s linear {dl}s infinite">'
                '<path d="M -90,-42 L 0,0" stroke="url(#bt-meteor)" stroke-width="1.6" stroke-linecap="round"></path></g></g>')
    flies = ''
    for _ in range(16):
        x = rnd.uniform(700, 1500) if rnd.random() < 0.7 else rnd.uniform(60, 700)
        y = rnd.uniform(540, 660)
        dur = rnd.uniform(3.2, 7.5); fl = rnd.uniform(8, 15)
        flies += (f'<g style="animation: hx-float {f(fl)}s ease-in-out {f(-rnd.uniform(0, fl))}s infinite">'
                  f'<g style="animation: hx-blink {f(dur)}s linear {f(-rnd.uniform(0, dur))}s infinite">'
                  f'<circle cx="{f(x)}" cy="{f(y)}" r="8" fill="url(#bt-fly)"></circle><circle cx="{f(x)}" cy="{f(y)}" r="1.5" fill="#f4ffc8"></circle></g></g>')
    flies = ('<defs><radialGradient id="bt-fly"><stop offset="0" stop-color="#e6ff9a" stop-opacity="0.7"></stop><stop offset="1" stop-color="#e6ff9a" stop-opacity="0"></stop></radialGradient></defs>' + flies)
    far_bat = (f'<g style="animation: hx-wx 31s ease-in-out -9s infinite"><g style="animation: hx-wy 7s ease-in-out -3s infinite">'
               f'<g transform="translate(470 220) scale(0.3)">'
               f'<g style="animation: hx-wing 0.36s ease-in-out infinite"><path d="{WING}" fill="#06070c"></path></g>'
               f'<g transform="scale(-1 1)"><g style="animation: hx-wing 0.36s ease-in-out infinite"><path d="{WING}" fill="#06070c"></path></g></g>'
               f'<path d="{BATBODY}" fill="#040509"></path></g></g></g>')
    return dict(base=b, layers=[sky + tw + moth + far_bat, hang + flies, batg], holes={}, bg='#0b1426')
