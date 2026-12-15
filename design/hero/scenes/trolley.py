"""The trolley problem (Foot, 1967; Thomson, 1985): hero scene. `scene(rnd)` returns the dict that gen.py renders.

An early-morning tram junction in mist, drawn in true perspective (a pinhole camera over a ground plane).
A tram waits far up the line with its headlamp on; the line splits at a switch; down the straight road five
track workers, down the branch one. In the foreground a lone figure stands at a ground-frame lever whose
point rodding runs out along the cess to the switch, hand near the handle.
"""
import math

from common import *

META = {
    'title': 'The trolley problem',
    'source': 'Foot, 1967',
    'line': 'A runaway tram will kill five unless you pull a lever that sends it toward one. Should you pull it?',
    'alt': ('A misty railway junction at dawn: a tram\'s headlamp glows far up the line, which splits at a switch, '
            'with five track workers on one branch and one on the other. In the foreground a lone figure stands at '
            'the switch lever, hand near the handle. The headlamp swells and fades, mist drifts, workers swing their picks.'),
    'bg': '#1b2026',
    'phone_x': (850, 1486),
}

# @keyframes used only by this scene. New ones are named hx-trolley-*.
KEYFRAMES = """@keyframes hx-trolley-lamp{0%{transform:scale(.82);opacity:.62}80%{transform:scale(1.1);opacity:1}100%{transform:scale(.82);opacity:.62}}@keyframes hx-trolley-glint{0%{opacity:.25}80%{opacity:.9}100%{opacity:.25}}
@keyframes hx-trolley-pick{0%,100%{transform:rotate(-62deg)}38%{transform:rotate(-70deg)}52%{transform:rotate(18deg)}60%{transform:rotate(14deg)}}@keyframes hx-trolley-coat{0%,100%{transform:skewX(-1.4deg)}50%{transform:skewX(1.6deg)}}
@keyframes hx-trolley-puff{0%{transform:translate(0,0) scale(.35);opacity:0}12%{opacity:.55}100%{transform:translate(-16px,-22px) scale(1.5);opacity:0}}@keyframes hx-trolley-wire{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.12)}}"""

# ---- camera: pinhole over a flat ground, units in metres; principal point shifted right of centre
FOC, CAM_H, HOR, CX = 1100.0, 2.6, 345.0, 1130.0
ZF = 62.0                       # fog distance (m): visibility falls to 1/e here
FOG = (0.70, 0.71, 0.69)        # mist colour near the horizon
GAUGE = 1.435


def P(X, Z, Y=0.0):
    return CX + FOC * X / Z, HOR + FOC * (CAM_H - Y) / Z


def pt(X, Z, Y=0.0):
    x, y = P(X, Z, Y)
    return f'{f(x)},{f(y)}'


def hexc(c):
    return '#' + ''.join(f'{max(0, min(255, round(v * 255))):02x}' for v in c)


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def fogged(col, Z, k=1.0):
    """The colour of something at depth Z seen through the mist."""
    c = rgb(col) if isinstance(col, str) else col
    a = (1 - math.exp(-Z / ZF)) * k
    return hexc(tuple(c[i] * (1 - a) + FOG[i] * a for i in range(3)))


def route(start, heading, segs, step=0.5):
    """Centreline as (X, Z, heading) samples: segs are ('s', length) or ('a', radius, turn in degrees)."""
    x, z = start
    th = math.radians(heading)
    out = [(x, z, th)]
    for s in segs:
        if s[0] == 's':
            n = int(s[1] / step)
            for _ in range(n):
                x += step * math.cos(th); z += step * math.sin(th); out.append((x, z, th))
        else:
            R, turn = s[1], math.radians(s[2])
            L = R * abs(turn); n = max(2, int(L / step)); dth = turn / n
            for _ in range(n):
                th += dth / 2; x += L / n * math.cos(th); z += L / n * math.sin(th); th += dth / 2
                out.append((x, z, th))
    return out


def off(p, o):
    """Point offset sideways from a centreline sample (o > 0 to the right, seen from the camera)."""
    x, z, th = p
    return x + math.sin(th) * o, z - math.cos(th) * o


def strip(pts, o0, o1, Y=0.0, zmin=2.0, zmax=400):
    """Polygon of a band along a route between lateral offsets o0 and o1 (at height Y)."""
    a, b = [], []
    for p in pts:
        X0, Z0 = off(p, o0); X1, Z1 = off(p, o1)
        if min(Z0, Z1) < zmin or max(Z0, Z1) > zmax:
            continue
        a.append(pt(X0, Z0, Y)); b.append(pt(X1, Z1, Y))
    return 'M ' + ' L '.join(a + b[::-1]) + ' Z' if len(a) > 1 else ''


def thin(pts, zmin=2.0, zmax=400, k=0.012):
    """Keep samples so that they are roughly evenly spaced on screen."""
    out, last = [], None
    for p in pts:
        if p[1] < zmin or p[1] > zmax:
            continue
        if last is None or abs(p[1] - last[1]) + abs(p[0] - last[0]) >= max(0.5, p[1] * k):
            out.append(p); last = p
    return out


# ---- the line: straight main road toward the tram, a branch curving away to the left at the switch
SZ = 68.0                      # switch toe
MX = -2.0                      # main-line centre
MAIN = route((MX, 3.0), 90, [('s', 420)])
BRANCH = route((MX, SZ), 270, [('s', 3), ('a', 160, -13), ('s', 90)])
FIG = (1.25, 16.0)             # the figure's feet
LEV = (0.35, 16.4)             # the lever's pivot
TRAM_Z = 112.0


def nearest(pts, Z):
    return min(pts, key=lambda p: abs(p[1] - Z))


# ---- people, drawn at the origin (feet at 0,0), 1 unit = 1 cm, facing roughly away from us
FIGURE_COAT = ('M -22,-136 C -26,-128 -28,-112 -28,-96 C -29,-76 -30,-58 -31,-42 C -31,-34 -30,-30 -28,-28 '
               'L -10,-27 L -9,-24 L 8,-24 L 9,-27 L 27,-28 C 29,-32 29,-38 28,-46 C 27,-62 26,-80 25,-98 '
               'C 24,-114 22,-128 18,-136 C 12,-141 4,-142 -2,-142 C -10,-142 -17,-140 -22,-136 Z')
FIGURE_TOP = ('M -20,-137 C -16,-141 -9,-143 -2,-143 C 6,-143 13,-142 18,-137 C 14,-143 9,-146 6,-147 L 6,-150 '
              'C 7,-156 6,-163 2,-167 C -1,-169 -5,-169 -8,-167 C -11,-164 -12,-158 -11,-151 L -10,-147 C -14,-145 -18,-141 -20,-137 Z')
FIGURE_CAP = ('M -13,-160 C -13,-168 -8,-172 -2,-172 C 5,-172 10,-169 11,-163 C 12,-161 13,-160 12,-159 '
              'C 6,-160 -6,-160 -13,-160 Z')
FIGURE_LEGS = ('M -19,-28 L -18,-4 C -18,-1 -20,0 -22,1 L -8,1 C -8,-2 -9,-6 -9,-28 Z '
               'M 7,-28 L 6,-4 C 6,-1 5,0 4,1 L 18,1 C 18,-2 16,-6 15,-28 Z')
# left arm reaching out toward the lever handle, the hand open above it
FIGURE_ARM = ('M -18,-132 C -26,-126 -34,-114 -40,-102 C -45,-92 -50,-84 -55,-79 C -58,-76 -61,-76 -63,-78 '
              'C -64,-80 -63,-82 -61,-84 C -56,-89 -51,-97 -46,-108 C -41,-118 -34,-128 -26,-134 Z')
FIGURE_RARM = ('M 18,-132 C 24,-124 27,-110 27,-96 C 27,-86 25,-76 22,-70 L 16,-71 C 18,-80 19,-92 18,-104 Z')


def worker(kind, s):
    """A small track worker in heavy clothes, 1 unit = 1 cm, feet at the origin. Returns (static, animated arm)."""
    if kind == 'pick':      # standing, pick raised over the head (arm group swings)
        body = ('M -12,-102 C -15,-92 -16,-76 -15,-58 L -14,-44 L -15,-2 L -6,0 L -3,-38 L 2,-38 L 5,0 L 14,-2 '
                'L 12,-44 L 13,-60 C 14,-78 13,-94 10,-104 C 6,-108 -8,-108 -12,-102 Z '
                'M -7,-108 C -8,-118 -4,-124 1,-124 C 6,-124 9,-118 8,-110 C 6,-106 -5,-105 -7,-108 Z')
        arm = ('M -3,-4 L 4,-2 L 38,-16 L 37,-22 Z M 30,-44 C 40,-30 44,-10 38,6 L 34,4 C 39,-10 36,-28 27,-41 Z')
        return body, arm
    if kind == 'shovel':    # bent forward over a shovel
        body = ('M -22,-74 C -18,-84 -6,-88 6,-84 C 14,-80 18,-72 16,-62 L 12,-48 L 14,-2 L 6,0 L 3,-40 L -2,-40 '
                'L -6,0 L -14,-2 L -12,-44 C -18,-54 -22,-64 -22,-74 Z '
                'M -30,-80 C -33,-88 -29,-94 -23,-94 C -17,-94 -14,-88 -16,-82 C -19,-78 -27,-76 -30,-80 Z '
                'M -14,-66 L -36,-30 L -40,-4 L -30,-2 L -32,-28 L -10,-60 Z')
        return body, ''
    # standing, holding a bar or a lantern
    body = ('M -11,-100 C -14,-90 -15,-74 -14,-56 L -13,-42 L -13,-1 L -4,0 L -2,-38 L 2,-38 L 4,0 L 13,-1 '
            'L 12,-42 L 13,-58 C 14,-76 13,-92 10,-102 C 6,-106 -7,-106 -11,-100 Z '
            'M -6,-106 C -7,-116 -3,-122 1,-122 C 6,-122 8,-116 7,-108 C 5,-104 -4,-103 -6,-106 Z '
            'M 11,-90 L 20,-60 L 22,-34 L 18,-34 L 15,-60 L 8,-82 Z')
    return body, ''


def scene(rnd):
    Hy = HOR
    sx_tram, sy_lamp = P(MX, TRAM_Z, 1.25)
    sun = (690, 318)
    # fog over the ground plane as a function of screen height
    fstops = ''
    for k in range(0, 26):
        y = Hy + 0.6 + (k / 25) ** 2.2 * (700 - Hy)
        Z = FOC * CAM_H / max(0.1, y - Hy)
        a = 1 - math.exp(-Z / ZF)
        fstops += f'<stop offset="{(y - Hy) / (700 - Hy):.3f}" stop-color="{hexc(FOG)}" stop-opacity="{a:.3f}"></stop>'
    d = '<defs>' + GRAIN + f'''
<linearGradient id="tr-sky" x1="0" y1="0" x2="0" y2="{Hy}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#28303a"></stop><stop offset="0.35" stop-color="#46505b"></stop><stop offset="0.7" stop-color="#7f8588"></stop><stop offset="0.92" stop-color="#aaaba5"></stop><stop offset="1" stop-color="#b7b6ae"></stop></linearGradient>
<radialGradient id="tr-sun" cx="{sun[0]}" cy="{sun[1]}" r="620" gradientUnits="userSpaceOnUse" gradientTransform="translate({sun[0]} {sun[1]}) scale(1.6 0.6) translate(-{sun[0]} -{sun[1]})">
<stop offset="0" stop-color="#f6dcb4" stop-opacity="0.75"></stop><stop offset="0.16" stop-color="#e4c29a" stop-opacity="0.45"></stop><stop offset="0.5" stop-color="#c4a68c" stop-opacity="0.14"></stop><stop offset="1" stop-color="#c4a68c" stop-opacity="0"></stop></radialGradient>
<linearGradient id="tr-ground" x1="0" y1="{Hy}" x2="0" y2="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#5f625f"></stop><stop offset="0.25" stop-color="#3b3f3e"></stop><stop offset="0.6" stop-color="#252a2b"></stop><stop offset="1" stop-color="#14181b"></stop></linearGradient>
<linearGradient id="tr-gfog" x1="0" y1="{Hy}" x2="0" y2="700" gradientUnits="userSpaceOnUse">{fstops}</linearGradient>
<filter id="tr-cl" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0014 0.008" numOctaves="4" seed="12"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.78  0 0 0 0 0.78  0 0 0 0 0.76  2.4 0 0 0 -1.05"></feColorMatrix></filter>
<filter id="tr-field" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.05" numOctaves="3" seed="4"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.62  0 0 0 0 0.64  0 0 0 0 0.62  1.9 0 0 0 -0.8"></feColorMatrix></filter>
<filter id="tr-stone" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.22 0.4" numOctaves="2" seed="9"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.75  0 0 0 0 0.73  0 0 0 0 0.7  2.2 0 0 0 -1.0"></feColorMatrix></filter>
<linearGradient id="tr-fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.45" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>
<mask id="tr-mcl" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="40" width="1600" height="300" fill="url(#tr-fade)"></rect></mask>
<filter id="tr-b1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="0.8"></feGaussianBlur></filter>
<filter id="tr-b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"></feGaussianBlur></filter>
<filter id="tr-b10" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10"></feGaussianBlur></filter>
<filter id="tr-b24" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="24"></feGaussianBlur></filter>
<radialGradient id="tr-vig" cx="1000" cy="360" r="1050" gradientUnits="userSpaceOnUse"><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.62"></stop></radialGradient>
<radialGradient id="tr-lampg" cx="{f(sx_tram)}" cy="{f(sy_lamp)}" r="300" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#fff0cf" stop-opacity="0.55"></stop><stop offset="0.25" stop-color="#f1d6a6" stop-opacity="0.2"></stop><stop offset="1" stop-color="#e0c79e" stop-opacity="0"></stop></radialGradient>
</defs>'''
    b = d
    # ---- sky, dawn glow behind the mist, faint stratus
    b += f'<rect width="1600" height="{Hy + 4}" fill="url(#tr-sky)"></rect>'
    b += f'<rect width="1600" height="{Hy + 4}" fill="url(#tr-sun)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#tr-cl)" mask="url(#tr-mcl)" opacity="0.55"></rect>'
    # ---- far treeline and poplars, almost gone in the mist
    tl, x = [], -20.0
    while x < 1640:
        w = rnd.uniform(6, 16)
        tl.append(f'{f(x)},{f(Hy - rnd.uniform(2, 9))} {f(x + w / 2)},{f(Hy - rnd.uniform(5, 14))}')
        x += w
    b += f'<polygon points="-20,{Hy + 6} {" ".join(tl)} 1640,{Hy + 6}" fill="{fogged("#3c4240", 260, 0.98)}" filter="url(#tr-b3)"></polygon>'
    for px_, ph_ in [(212, 54), (236, 66), (258, 48), (604, 40), (1384, 46), (1408, 58), (1520, 42)]:
        b += (f'<path d="M {px_ - 6},{Hy + 2} C {px_ - 7},{Hy - ph_ * 0.5} {px_ - 3},{Hy - ph_ * 0.9} {px_},{Hy - ph_} '
              f'C {px_ + 3},{Hy - ph_ * 0.9} {px_ + 7},{Hy - ph_ * 0.5} {px_ + 6},{Hy + 2} Z" fill="{fogged("#3c4240", 200, 0.97)}" filter="url(#tr-b3)"></path>')
    # ---- the ground
    b += f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="url(#tr-ground)"></rect>'
    b += f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="#fff" filter="url(#tr-field)" opacity="0.32"></rect>'
    # ballast beds
    bal = strip(MAIN, -1.7, 1.7, zmax=300) + ' ' + strip(BRANCH, -1.7, 1.7, zmax=300)
    b += f'<path d="{bal}" fill="#55524d"></path>'
    b += f'<clipPath id="tr-balc"><path d="{bal}"></path></clipPath><g clip-path="url(#tr-balc)"><rect y="{Hy}" width="1600" height="{700 - Hy}" fill="#fff" filter="url(#tr-stone)" opacity="0.4"></rect></g>'
    # sleepers
    sl = ''
    for pts in (MAIN, BRANCH):
        k = 0
        for i in range(0, len(pts), 1):
            p = pts[i]
            if p[1] < 2.5 or p[1] > 160:
                continue
            k += 1
            if k % 1:
                continue
        for i in range(0, len(pts)):
            pass
    for pts, phase in ((MAIN, 0.0), (BRANCH, 0.3)):
        s_acc = phase
        for i in range(1, len(pts)):
            s_acc += 0.5
            if s_acc < 0.65:
                continue
            s_acc -= 0.65
            p = pts[i]
            if p[1] < 2.5 or p[1] > 160:
                continue
            x, z, th = p
            tx, tz = math.cos(th) * 0.12, math.sin(th) * 0.12
            c = [off((x - tx, z - tz, th), -1.3), off((x - tx, z - tz, th), 1.3), off((x + tx, z + tz, th), 1.3), off((x + tx, z + tz, th), -1.3)]
            v = rnd.uniform(-0.04, 0.04)
            col = hexc((0.24 + v, 0.215 + v, 0.2 + v))
            sl += f'<path d="M {" L ".join(pt(X, Z, 0.02) for X, Z in c)} Z" fill="{col}"></path>'
    b += sl
    # rails: dark body, then a sky-lit head
    rails = ''
    for pts in (thin(MAIN, zmax=380), thin(BRANCH, zmax=380)):
        for o in (-GAUGE / 2, GAUGE / 2):
            rails += f'<path d="{strip(pts, o - 0.05, o + 0.05, 0.12)}" fill="#1d1d1e"></path>'
    for pts in (thin(MAIN, zmax=380), thin(BRANCH, zmax=380)):
        for o in (-GAUGE / 2, GAUGE / 2):
            rails += f'<path d="{strip(pts, o - 0.022, o + 0.022, 0.16)}" fill="#c9ccca" opacity="0.8"></path>'
    b += rails
    # point rodding from the lever out along the cess to the switch, on little roller stools
    rod0, rod1 = (LEV[0] - 0.1, LEV[1] + 0.4), (MX + 1.35, SZ - 1.0)
    for dxo in (0.0, 0.16):
        b += (f'<path d="M {pt(rod0[0] + dxo, rod0[1], 0.16)} L {pt(rod1[0] + dxo, rod1[1], 0.16)}" stroke="#2a2a29" '
              f'stroke-width="{f(FOC * 0.035 / LEV[1])}" stroke-linecap="round" fill="none"></path>')
    for k in range(1, 26):
        t = k / 26
        X = rod0[0] + (rod1[0] - rod0[0]) * t; Z = rod0[1] + (rod1[1] - rod0[1]) * t
        x0, y0 = P(X - 0.08, Z, 0.0); x1, y1 = P(X + 0.24, Z, 0.2)
        b += f'<rect x="{f(x0)}" y="{f(y1)}" width="{f(x1 - x0)}" height="{f(y0 - y1)}" fill="#262626"></rect>'
    # mist over the ground: everything far dissolves
    b += f'<rect y="{Hy - 2}" width="1600" height="{702 - Hy}" fill="url(#tr-gfog)"></rect>'
    b += f'<rect y="{Hy - 30}" width="1600" height="90" fill="#c9c6bc" opacity="0.35" filter="url(#tr-b24)"></rect>'
    # ---- the tram, head-on, far up the line
    s = FOC / TRAM_Z
    tx_, ty_ = P(MX, TRAM_Z)
    tram_col = fogged('#20262a', TRAM_Z, 0.9)
    b += (f'<g transform="translate({f(tx_)} {f(ty_)}) scale({f(s / 100)})">'
          f'<path d="M -118,-10 L -120,-250 C -120,-300 -90,-336 0,-338 C 90,-336 120,-300 120,-250 L 118,-10 Z" fill="{tram_col}"></path>'
          f'<path d="M -96,-300 L -94,-212 L 94,-212 L 96,-300 C 70,-312 -70,-312 -96,-300 Z" fill="{fogged("#a8916a", TRAM_Z, 0.75)}"></path>'
          f'<path d="M -2,-310 L -2,-212 M -50,-306 L -50,-212 M 50,-306 L 50,-212" stroke="{tram_col}" stroke-width="7"></path>'
          f'<path d="M -6,-338 L -40,-560" stroke="{tram_col}" stroke-width="6"></path>'
          f'<rect x="-128" y="-14" width="256" height="20" fill="{tram_col}"></rect>'
          '</g>')
    # catenary: poles on the left of the main line with bracket arms, the contact wire over each road
    poles = ''
    wires = ''
    for Zp in (23.0, 49.0, 75.0, 101.0, 127.0, 153.0):
        Xp = MX - 2.2
        col = fogged('#222629', Zp)
        bx, by = P(Xp, Zp); txp, typ = P(Xp, Zp, 7.0)
        w = max(1.0, FOC * 0.22 / Zp)
        poles += f'<path d="M {f(bx - w / 2)},{f(by)} L {f(txp - w * 0.35)},{f(typ)} L {f(txp + w * 0.35)},{f(typ)} L {f(bx + w / 2)},{f(by)} Z" fill="{col}"></path>'
        ax, ay = P(Xp, Zp, 6.2); ex, ey = P(MX + 0.6, Zp, 6.2)
        poles += f'<path d="M {f(ax)},{f(ay)} L {f(ex)},{f(ey)}" stroke="{col}" stroke-width="{f(max(0.6, FOC * 0.08 / Zp))}"></path>'
        tx2, ty2 = P(Xp, Zp, 6.9)
        poles += f'<path d="M {f(tx2)},{f(ty2)} L {f(ex)},{f(ey)}" stroke="{col}" stroke-width="{f(max(0.4, FOC * 0.03 / Zp))}"></path>'
    contact = []
    for p in thin(MAIN, 6, 380):
        contact.append(pt(p[0], p[1], 5.6))
    wires += f'<path d="M {" L ".join(contact)}" fill="none" stroke="#2a2f33" stroke-opacity="0.75" stroke-width="1"></path>'
    bc = [pt(p[0], p[1], 5.6) for p in thin(BRANCH, 6, 380)]
    wires += f'<path d="M {" L ".join(bc)}" fill="none" stroke="#2a2f33" stroke-opacity="0.65" stroke-width="1"></path>'
    b += poles + wires
    # ---- the ground-frame lever: a cast base, a long handle leaning back, a worn grip
    s = FOC / LEV[1]
    lx, ly = P(*LEV)
    b += (f'<g transform="translate({f(lx)} {f(ly)}) scale({f(s / 100)})">'
          '<ellipse cx="0" cy="2" rx="46" ry="5" fill="#0d0f10" opacity="0.6"></ellipse>'
          '<path d="M -34,0 L -30,-22 L 30,-22 L 34,0 Z" fill="#1c1d1e"></path><path d="M -30,-22 L 30,-22 L 27,-26 L -27,-26 Z" fill="#4d4d4a"></path>'
          '<path d="M -3,-24 L 20,-112 L 24,-111 L 3,-23 Z" fill="#191a1b"></path>'
          '<path d="M 18,-108 L 22,-124 L 26,-123 L 22,-107 Z" fill="#9b9890"></path>'
          '<path d="M 20,-112 L 24,-111" stroke="#c9c2b2" stroke-width="1.4"></path>'
          '</g>')
    # vignette + grain
    b += '<rect width="1600" height="700" fill="url(#tr-vig)"></rect>' + grain_rect()

    # ================= animated layers =================
    # 1. the headlamp in the mist: a halo that swells as if approaching, then settles back
    lamp = ('<defs><radialGradient id="tr-halo"><stop offset="0" stop-color="#fff6de" stop-opacity="0.9"></stop>'
            '<stop offset="0.08" stop-color="#ffe9bd" stop-opacity="0.5"></stop><stop offset="0.35" stop-color="#f0d5a4" stop-opacity="0.14"></stop>'
            '<stop offset="1" stop-color="#e8cfa4" stop-opacity="0"></stop></radialGradient></defs>'
            f'<g transform="translate({f(sx_tram)} {f(sy_lamp)})"><g style="animation: hx-trolley-lamp 16s ease-in-out infinite">'
            '<ellipse cx="0" cy="0" rx="300" ry="230" fill="url(#tr-halo)"></ellipse></g>'
            '<circle cx="0" cy="0" r="2.6" fill="#fffaf0"></circle></g>')
    # the rails catch the lamp
    gl = ''
    for o in (-GAUGE / 2, GAUGE / 2):
        gl += f'<path d="{strip(thin(MAIN, 14, TRAM_Z - 4), o - 0.02, o + 0.02, 0.17)}" fill="#ffe7bc"></path>'
    glint = ('<defs><linearGradient id="tr-gm" x1="0" y1="{0}" x2="0" y2="700" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>'
             '<mask id="tr-glm" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect y="{0}" width="1600" height="400" fill="url(#tr-gm)"></rect></mask></defs>').format(int(Hy))
    glint += f'<g mask="url(#tr-glm)" style="animation: hx-trolley-glint 16s ease-in-out infinite">{gl}</g>'
    # 2. mist banks drifting across the line
    mist = ('<defs><radialGradient id="tr-mist"><stop offset="0" stop-color="#d6d4cc" stop-opacity="0.42"></stop>'
            '<stop offset="0.55" stop-color="#d6d4cc" stop-opacity="0.16"></stop><stop offset="1" stop-color="#d6d4cc" stop-opacity="0"></stop></radialGradient></defs>')
    for (cx, cy, rx, ry, dur, dl) in [(520, Hy + 18, 520, 30, 46, 0), (1180, Hy + 34, 420, 24, 58, -20), (860, Hy + 66, 560, 36, 64, -41), (1320, Hy + 96, 360, 30, 52, -9)]:
        mist += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#tr-mist)" style="animation: hx-drift {dur}s ease-in-out {dl}s infinite"></ellipse>'
    # 3. the workers: five down the main road, one down the branch
    wk = ''
    crew = [('pick', MX - 0.75, 40.0, 0.0), ('shovel', MX + 0.9, 42.5, 0), ('lamp', MX - 3.1, 44.0, 0), ('pick', MX + 2.6, 46.0, -1.3), ('shovel', MX - 1.9, 48.5, 0)]
    bp = nearest(BRANCH, 44.0)
    crew.append(('pick', bp[0] - 1.6, bp[1], -0.6))
    for kind, X, Z, dl in crew:
        x0, y0 = P(X, Z)
        sc = FOC / Z / 100
        body, arm = worker(kind, sc)
        col = fogged('#1c2023', Z, 0.92)
        wk += f'<g transform="translate({f(x0)} {f(y0)}) scale({f(sc)})"><path d="{body}" fill="{col}"></path>'
        if arm:
            wk += (f'<g transform="translate(-6 -96)"><g style="animation: hx-trolley-pick 2.6s ease-in-out {f(dl)}s infinite">'
                   f'<path d="{arm}" fill="{col}"></path></g></g>')
        wk += '</g>'
    # 4. the figure at the lever
    fx, fy = P(*FIG)
    fs = FOC / FIG[1] / 100
    dark = '#101316'
    fig = (f'<g transform="translate({f(fx)} {f(fy)}) scale({f(fs)})">'
           '<ellipse cx="0" cy="2" rx="40" ry="5" fill="#0a0c0e" opacity="0.6"></ellipse>'
           f'<path d="{FIGURE_LEGS}" fill="{dark}"></path>'
           f'<path d="{FIGURE_RARM}" fill="{dark}"></path>'
           f'<g transform="translate(0 -96)"><g style="animation: hx-trolley-coat 7s ease-in-out infinite"><g transform="translate(0 96)"><path d="{FIGURE_COAT}" fill="#15191c"></path></g></g></g>'
           f'<path d="{FIGURE_TOP}" fill="{dark}"></path><path d="{FIGURE_CAP}" fill="#0b0d0f"></path>'
           f'<path d="{FIGURE_ARM}" fill="{dark}"></path>'
           # rim light from the lamp ahead (up the line, to the left)
           '<path d="M -20,-137 C -16,-141 -9,-143 -2,-143 M -13,-160 C -13,-168 -8,-172 -2,-172 M -18,-132 C -26,-126 -34,-114 -40,-102" '
           'fill="none" stroke="#d9cdb4" stroke-opacity="0.55" stroke-width="1.4" stroke-linecap="round"></path>'
           '</g>')
    puffs = ''
    hx_, hy_ = fx + fs * -8, fy - fs * 158
    for k in range(2):
        puffs += (f'<g transform="translate({f(hx_)} {f(hy_)})"><g style="animation: hx-trolley-puff 5.2s ease-out {f(-k * 2.6)}s infinite">'
                  '<ellipse cx="0" cy="0" rx="9" ry="6" fill="url(#tr-breath)"></ellipse></g></g>')
    puffs = ('<defs><radialGradient id="tr-breath"><stop offset="0" stop-color="#e8e4da" stop-opacity="0.5"></stop>'
             '<stop offset="1" stop-color="#e8e4da" stop-opacity="0"></stop></radialGradient></defs>') + puffs
    return dict(base=b, layers=[lamp + glint + mist, wk, fig + puffs], holes={}, bg=META['bg'])
