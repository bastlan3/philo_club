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
@keyframes hx-trolley-pick{0%,100%{transform:rotate(-100deg)}36%{transform:rotate(-110deg)}48%{transform:rotate(38deg)}58%{transform:rotate(34deg)}}@keyframes hx-trolley-coat{0%,100%{transform:skewX(-1.4deg)}50%{transform:skewX(1.6deg)}}
@keyframes hx-trolley-puff{0%{transform:translate(0,0) scale(.35);opacity:0}12%{opacity:.55}100%{transform:translate(-16px,-22px) scale(1.5);opacity:0}}@keyframes hx-trolley-sit{0%,62%{opacity:1}63%,93%{opacity:0}100%{opacity:1}}@keyframes hx-trolley-fly{0%,62%{transform:translate(0,0);opacity:0}63%{opacity:1}74%{opacity:1}84%,100%{transform:translate(-260px,-190px);opacity:0}}@keyframes hx-trolley-flap{0%,100%{transform:scaleY(1)}50%{transform:scaleY(-.55)}}@keyframes hx-trolley-dig{0%,100%{transform:rotate(0)}30%{transform:rotate(-9deg)}55%{transform:rotate(4deg)}}"""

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
SZ = 62.0                      # switch toe
MX = -2.0                      # main-line centre
MAIN = route((MX, 3.0), 90, [('s', 420)])
BRANCH = route((MX, SZ), 270, [('s', 2), ('a', 90, -18), ('s', 90)])
FIG = (1.25, 16.0)             # the figure's feet
TRAM_Z = 112.0


def nearest(pts, Z):
    return min(pts, key=lambda p: abs(p[1] - Z))


# ---- the figure at the lever, in cm with the feet at the origin: seen from behind, a little turned to the
# left (toward the lever and the line), long wool overcoat with the collar up, flat cap; the left arm reaches
# down toward the lever's grip and stops just short of it. The right hand is in the coat pocket.
FIG_HEAD = 'M -4,-175 C -12,-174 -15,-168 -14,-160 C -13,-153 -8,-149 -2,-149 C 5,-149 9,-154 9,-161 C 9,-169 4,-175 -4,-175 Z'
FIG_CAP = ('M -15,-165 C -16,-174 -9,-180 -1,-180 C 7,-180 12,-176 13,-169 C 13,-166 11,-164 8,-164 C 1,-165 -8,-165 -15,-165 Z '
           'M -14,-168 C -19,-168 -23,-166 -23,-163 C -20,-162 -16,-163 -13,-165 Z')
FIG_COLLAR = 'M -17,-147 C -17,-155 -10,-158 -2,-158 C 6,-158 12,-155 14,-148 L 12,-141 L -15,-141 Z'
FIG_UPPER = ('M -16,-150 C -22,-148 -27,-145 -29,-138 C -31,-126 -31,-112 -31,-94 L 26,-94 C 26,-112 27,-128 25,-138 '
             'C 23,-145 18,-148 13,-150 C 5,-152 -8,-152 -16,-150 Z')
FIG_SKIRT = ('M -31,-100 C -31,-82 -32,-64 -33,-48 C -34,-42 -33,-38 -30,-36 C -18,-33 -7,-34 1,-33 C 11,-33 21,-34 28,-37 '
             'C 29,-41 29,-47 28,-55 C 27,-70 26,-86 26,-100 Z')
FIG_BELT = 'M -24,-101 C -10,-99 8,-99 22,-101 L 22,-96 C 8,-94 -10,-94 -24,-96 Z'
FIG_RARM = 'M 19,-147 C 26,-143 30,-133 31,-119 C 32,-107 31,-97 28,-89 L 21,-90 C 23,-100 24,-112 23,-124 C 22,-132 21,-140 19,-147 Z'
FIG_LARM = ('M -19,-149 C -26,-148 -33,-143 -38,-136 C -42,-129 -46,-121 -49,-114 C -50,-111 -51,-109 -51,-107 '
            'L -43,-104 C -41,-109 -38,-115 -35,-121 C -31,-128 -27,-133 -22,-137 Z')
FIG_HAND = ('M -51,-108 C -55,-107 -58,-104 -59,-100 C -60,-97 -58,-96 -56,-98 L -55,-100 C -55,-97 -53,-95 -51,-96 '
            'C -49,-96 -48,-99 -47,-101 L -43,-105 Z')
FIG_LEGS = ('M -18,-37 L -16,-7 L -6,-7 L -6,-37 Z M 4,-37 L 5,-7 L 15,-7 L 16,-37 Z '
            'M -17,-8 C -17,-3 -19,-1 -21,1 L -4,1 C -4,-3 -5,-6 -6,-8 Z M 4,-8 C 4,-4 3,-1 2,1 L 18,1 C 17,-3 16,-6 15,-8 Z')
# folds in the wool: darker valleys, catching a little light on the ridges
FIG_FOLDS = ['M -26,-90 C -27,-72 -28,-56 -29,-40', 'M -12,-92 C -13,-72 -13,-54 -14,-36', 'M 12,-92 C 13,-74 14,-56 15,-36',
             'M 22,-92 C 23,-74 24,-58 25,-40', 'M -20,-140 C -16,-124 -14,-112 -13,-100', 'M 16,-140 C 14,-126 13,-112 12,-100']
# the ground-frame lever beside him (same frame, a few cm further away): cast base and quadrant, the handle
# leaning toward him with the spring catch along it; its worn grip is just below his open hand
LEVER = ('M -90,1 L -88,-9 L -40,-9 L -38,1 Z',                                   # cast frame on its timber
         'M -82,-9 L -80,-15 C -72,-21 -58,-21 -48,-15 L -46,-9 Z',                  # the quadrant with its notches
         'M -67,-13 L -56,-84 C -55,-87 -52,-87 -52,-84 L -61,-12 Z',                # the handle, leaning toward him
         'M -56,-84 L -54.5,-92 C -54,-94 -51,-94 -51.5,-92 L -52,-84 Z',            # worn grip, just below his hand
         'M -58,-76 L -54,-75 L -52,-81 L -56,-82 Z')                                # spring catch
LEVER_X = -0.6           # the lever's position relative to the figure, metres


# ---- the track workers, cm, feet at the origin, side views facing +x. Each returns (body, arm-group or '', pivot)
WK_HEAD = 'M -4,-176 C -11,-176 -14,-170 -13,-163 C -12,-157 -7,-153 -2,-153 C 4,-153 8,-158 8,-164 C 8,-171 3,-176 -4,-176 Z'
WK_CAP = 'M -14,-167 C -13,-176 -6,-180 0,-179 C 6,-178 9,-174 9,-170 L 16,-168 L 15,-166 C 4,-166 -6,-166 -14,-166 Z'
WORKERS = {
    'pick': ('M -12,-152 C -18,-148 -21,-138 -21,-124 C -21,-110 -19,-98 -17,-88 L 13,-88 C 15,-100 16,-114 14,-128 '
             'C 12,-140 7,-150 0,-153 C -4,-154 -9,-154 -12,-152 Z '
             'M 2,-90 L 14,-48 L 18,-5 L 28,-1 L 28,-4 L 24,-7 L 22,-48 L 13,-90 Z '
             'M -15,-90 L -16,-46 L -23,-5 L -12,0 L -10,-4 L -6,-46 L -3,-90 Z ' + WK_HEAD + ' ' + WK_CAP,
             'M -4,-6 C 10,-6 24,-5 34,-3 L 44,-1 L 44,5 L 32,6 C 20,7 8,8 -4,8 Z M 38,-1 L 112,-1 L 112,3 L 38,3 Z '
             'M 109,-34 C 113,-20 115,-6 115,1 C 115,8 113,20 107,32 L 111,32 C 118,18 120,6 120,1 C 120,-6 118,-20 113,-34 Z',
             (0, -142)),
    'shovel': ('M 16,-92 C 18,-104 14,-118 4,-126 C -6,-134 -20,-136 -30,-130 C -36,-126 -36,-118 -32,-112 C -24,-108 -10,-104 -2,-96 L 2,-90 Z '
               'M 0,-92 L -4,-48 L -11,-5 L -1,-1 L 0,-4 L 4,-46 L 12,-92 Z M 8,-92 L 16,-48 L 17,-5 L 28,-1 L 27,-4 L 24,-48 L 18,-92 Z '
               'M -44,-138 C -51,-138 -54,-132 -53,-126 C -52,-120 -47,-117 -42,-118 C -36,-119 -33,-124 -34,-130 C -35,-135 -39,-138 -44,-138 Z '
               'M -54,-130 C -53,-138 -46,-142 -40,-141 C -35,-140 -32,-136 -33,-132 L -27,-129 L -29,-127 C -38,-128 -46,-129 -54,-129 Z',
               'M -26,-124 L -40,-92 L -46,-74 L -39,-71 L -33,-90 L -19,-118 Z M -22,-104 L -25,-102 L -66,-8 L -62,-6 Z '
               'M -72,-12 L -58,-4 L -63,8 L -77,1 Z',
               (-22, -118)),
    'lamp': ('M -13,-151 C -19,-147 -21,-136 -21,-122 C -21,-108 -20,-96 -18,-86 L 15,-86 C 17,-98 18,-112 16,-126 '
             'C 14,-140 8,-150 1,-152 C -4,-153 -9,-153 -13,-151 Z M -15,-88 L -14,-5 L -4,-5 L -2,-50 L 2,-50 L 5,-5 L 15,-5 L 14,-88 Z '
             'M -16,-6 L -2,-6 L 0,0 L -18,0 Z M 3,-6 L 17,-6 L 22,0 L 4,0 Z '
             'M 12,-146 C 18,-140 21,-128 22,-112 C 23,-100 23,-90 22,-80 L 16,-80 C 16,-92 16,-104 14,-116 Z '
             'M 19,-80 L 19,-66 M 13,-66 L 25,-66 L 24,-48 L 14,-48 Z ' + WK_HEAD + ' ' + WK_CAP, '', None),
    'bar': ('M -10,-151 C -17,-148 -20,-138 -20,-124 C -20,-110 -18,-98 -16,-88 L 14,-88 C 16,-100 17,-114 15,-128 '
            'C 13,-140 8,-150 1,-153 C -3,-154 -7,-153 -10,-151 Z M -14,-90 L -15,-5 L -5,-5 L -2,-52 L 1,-52 L 4,-5 L 14,-5 L 13,-90 Z '
            'M -16,-6 L -3,-6 L 1,0 L -18,0 Z M 3,-6 L 16,-6 L 22,0 L 4,0 Z '
            'M 10,-146 C 18,-140 26,-128 32,-114 L 27,-111 C 22,-122 16,-132 8,-138 Z M 33,-118 L 46,2 L 42,2 L 29,-116 Z ' + WK_HEAD + ' ' + WK_CAP,
            '', None),
}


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
<filter id="tr-stone2" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.09 0.16" numOctaves="2" seed="19"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.78  0 0 0 0 0.76  0 0 0 0 0.72  2.6 0 0 0 -1.25"></feColorMatrix></filter>
<filter id="tr-frost" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.07" numOctaves="3" seed="27"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.8  0 0 0 0 0.83  0 0 0 0 0.84  3 0 0 0 -1.6"></feColorMatrix></filter>
<linearGradient id="tr-nf" x1="0" y1="{Hy}" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"></stop><stop offset="0.45" stop-color="#fff" stop-opacity="0.3"></stop><stop offset="0.7" stop-color="#fff" stop-opacity="0"></stop></linearGradient>
<linearGradient id="tr-nn" x1="0" y1="{Hy}" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0.3" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.7" stop-color="#fff"></stop></linearGradient>
<mask id="tr-mfar" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect y="{Hy}" width="1600" height="{700 - Hy}" fill="url(#tr-nf)"></rect></mask>
<mask id="tr-mnear" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect y="{Hy}" width="1600" height="{700 - Hy}" fill="url(#tr-nn)"></rect></mask>
<linearGradient id="tr-railg" x1="0" y1="{Hy}" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#d8d8d2" stop-opacity="0.3"></stop><stop offset="0.25" stop-color="#d4d6d2" stop-opacity="0.85"></stop><stop offset="1" stop-color="#9da2a4" stop-opacity="0.9"></stop></linearGradient>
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
    # ---- the ground: frosted field, then the permanent way
    b += f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="url(#tr-ground)"></rect>'
    b += f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="#fff" filter="url(#tr-field)" opacity="0.3"></rect>'
    b += f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="#fff" filter="url(#tr-frost)" opacity="0.5" mask="url(#tr-mnear)"></rect>'
    gv = ''
    for _ in range(26):
        X = rnd.uniform(-40, 16); Z = rnd.uniform(6, 60)
        x_, y_ = P(X, Z)
        rx_ = FOC * rnd.uniform(2, 6) / Z; ry_ = FOC * CAM_H * rnd.uniform(1.5, 4) / Z ** 2
        gv += f'<ellipse cx="{f(x_)}" cy="{f(y_)}" rx="{f(rx_)}" ry="{f(ry_)}" fill="{"#0c0e10" if rnd.random() < 0.55 else "#9a9d98"}" opacity="{rnd.uniform(0.12, 0.3):.2f}"></ellipse>'
    b += f'<g filter="url(#tr-b10)">{gv}</g>'
    # ballast beds with darker shoulders sloping away into the grass
    bal = strip(MAIN, -1.55, 1.55, zmax=300) + ' ' + strip(BRANCH, -1.55, 1.55, zmax=300)
    sh = ' '.join(strip(r_, a_, b_, zmax=300) for r_ in (MAIN, BRANCH) for a_, b_ in ((-2.1, -1.5), (1.5, 2.1)))
    b += f'<path d="{sh}" fill="#3a3936" opacity="0.9"></path><path d="{bal}" fill="#4b4945"></path>'
    b += (f'<clipPath id="tr-balc"><path d="{bal} {sh}"></path></clipPath><g clip-path="url(#tr-balc)">'
          f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="#fff" filter="url(#tr-stone)" opacity="0.38" mask="url(#tr-mfar)"></rect>'
          f'<rect y="{Hy}" width="1600" height="{700 - Hy}" fill="#fff" filter="url(#tr-stone2)" opacity="0.5" mask="url(#tr-mnear)"></rect></g>')
    # sleepers: irregular spacing, a little skew and wear, half sunk in the ballast; baseplates near by
    sl, plates = '', ''
    for pts, phase in ((MAIN, 0.0), (BRANCH, 0.33)):
        s_acc = phase
        nxt = 0.65
        for i in range(1, len(pts)):
            s_acc += 0.5
            if s_acc < nxt:
                continue
            s_acc -= nxt
            nxt = rnd.uniform(0.6, 0.72)
            x, z, th = pts[i]
            if z < 2.5 or z > 160:
                continue
            if pts is BRANCH and z > SZ - 9:      # the turnout timbers are the main line's
                continue
            th2 = th + math.radians(rnd.uniform(-2.2, 2.2))
            hw = rnd.uniform(0.11, 0.135)
            L0, L1 = -rnd.uniform(1.22, 1.34), rnd.uniform(1.22, 1.34)
            sx_ = rnd.uniform(-0.05, 0.05)
            tx, tz = math.cos(th2) * hw, math.sin(th2) * hw
            q = lambda a_, o_: off((x + a_ * tx, z + a_ * tz, th2), o_ + sx_)
            c = [q(-1, L0), q(-1, L1), q(1, L1), q(1, L0)]
            v = rnd.uniform(-0.035, 0.035)
            col = hexc((0.215 + v, 0.195 + v * 0.9, 0.18 + v * 0.8))
            sl += f'<path d="M {" L ".join(pt(X, Z, 0.03) for X, Z in c)} Z" fill="{col}"></path>'
            if z < 34:
                lit = [q(1, L0 + 0.05), q(1, L1 - 0.05)]
                sl += (f'<path d="M {pt(*lit[0], 0.035)} L {pt(*lit[1], 0.035)}" stroke="#8d8a82" stroke-opacity="{0.35 * (1 - z / 34):.2f}" '
                       f'stroke-width="{f(max(0.4, FOC * 0.02 / z))}"></path>')
                for o in (-GAUGE / 2, GAUGE / 2):
                    pa, pb = off((x - tx * 1.4, z - tz * 1.4, th), o - 0.17), off((x + tx * 1.4, z + tz * 1.4, th), o + 0.17)
                    pc, pd = off((x - tx * 1.4, z - tz * 1.4, th), o + 0.17), off((x + tx * 1.4, z + tz * 1.4, th), o - 0.17)
                    plates += f'<path d="M {pt(*pa, 0.06)} L {pt(*pc, 0.06)} L {pt(*pb, 0.06)} L {pt(*pd, 0.06)} Z" fill="#1b1a19"></path>'
    b += sl + plates
    # rails: shadow on the ballast, dark web, then the bright worn head catching the sky
    rails = ''
    for pts in (thin(MAIN, zmax=380), thin(BRANCH, zmax=380)):
        for o in (-GAUGE / 2, GAUGE / 2):
            rails += f'<path d="{strip(pts, o - 0.02, o + 0.09, 0.0)}" fill="#151515" opacity="0.5"></path>'
            rails += f'<path d="{strip(pts, o - 0.04, o + 0.04, 0.12)}" fill="#1f1e1d"></path>'
    for pts in (thin(MAIN, zmax=380), thin(BRANCH, zmax=380)):
        for o in (-GAUGE / 2, GAUGE / 2):
            rails += f'<path d="{strip(pts, o - 0.02, o + 0.016, 0.16)}" fill="url(#tr-railg)"></path>'
    b += rails
    # point rodding from the lever out along the cess to the switch, on little roller stools
    rod0, rod1 = (FIG[0] + LEVER_X - 0.1, FIG[1] + 0.5), (MX + 1.3, SZ - 1.0)
    for dxo in (0.0, 0.14):
        b += (f'<path d="M {pt(rod0[0] + dxo, rod0[1], 0.14)} L {pt(rod1[0] + dxo, rod1[1], 0.14)}" stroke="#2b2a28" '
              f'stroke-width="{f(FOC * 0.03 / rod0[1])}" stroke-linecap="round" fill="none"></path>')
    for k in range(2, 30):
        t = (k / 30) ** 1.3
        X = rod0[0] + (rod1[0] - rod0[0]) * t; Z = rod0[1] + (rod1[1] - rod0[1]) * t
        x0, y0 = P(X - 0.04, Z, 0.0); x1, y1 = P(X + 0.18, Z, 0.12)
        b += f'<rect x="{f(x0)}" y="{f(y1)}" width="{f(x1 - x0)}" height="{f(y0 - y1)}" fill="#1f1e1d" opacity="0.8"></rect>'
    b += (f'<path d="M {pt(rod0[0], rod0[1], 0.15)} L {pt(rod1[0], rod1[1], 0.15)}" stroke="#a7a49c" stroke-opacity="0.35" '
          f'stroke-width="{f(FOC * 0.008 / rod0[1])}" fill="none"></path>')
    # dry grass in the cess and the field, frosted near by
    tufts = ''
    patches = [(rnd.uniform(-30, 12), 3 + rnd.random() ** 1.5 * 46) for _ in range(70)]
    for _ in range(620):
        cxp, czp = patches[rnd.randrange(len(patches))]
        Z = max(3.2, czp + rnd.gauss(0, 0.6 + czp * 0.04)); X = cxp + rnd.gauss(0, 0.9 + czp * 0.05)
        sx_, sy_ = P(X, Z)
        if not (60 < sx_ < 1560 and sy_ < 712):
            continue
        intrack = any(abs(nearest(r_, Z)[0] - X) < 2.0 and abs(nearest(r_, Z)[1] - Z) < 2 for r_ in (MAIN, BRANCH))
        if intrack and (Z > 26 or rnd.random() < 0.75):
            continue
        if abs(X - FIG[0] + 0.25) < 0.75 and abs(Z - FIG[1]) < 1.0:
            continue
        sc = FOC / Z
        n = rnd.randint(4, 9)
        pale = rnd.random() < 0.45
        col = fogged('#302f2b' if pale else '#1c2021', Z)
        dd = ''
        hmax = 0.4 if not intrack else 0.18
        for _k in range(n):
            hh = rnd.uniform(0.08, hmax) * sc; lean = rnd.uniform(-0.7, 0.7) * hh; bx = sx_ + rnd.uniform(-0.16, 0.16) * sc
            w = max(0.4, 0.009 * sc)
            dd += f'M {f(bx - w)},{f(sy_)} Q {f(bx + lean * 0.3)},{f(sy_ - hh * 0.6)} {f(bx + lean)},{f(sy_ - hh)} Q {f(bx + lean * 0.3 + w)},{f(sy_ - hh * 0.6)} {f(bx + w)},{f(sy_)} Z '
        tufts += f'<path d="{dd}" fill="{col}"></path>'
        if Z < 18 and pale and rnd.random() < 0.5:
            tufts += f'<path d="{dd}" fill="#dfe2dc" opacity="0.08" transform="translate(-0.5 -0.7)"></path>'
    b += tufts
    # mist over the ground: everything far dissolves
    b += f'<rect y="{Hy - 2}" width="1600" height="{702 - Hy}" fill="url(#tr-gfog)"></rect>'
    b += f'<rect y="{Hy - 30}" width="1600" height="90" fill="#c9c6bc" opacity="0.35" filter="url(#tr-b24)"></rect>'
    # ---- the lineman's hut on the right: brick, pitched roof, a lit window toward the line, a chimney
    hut = ''
    X0, X1, Z0, Z1, Hw, Hr = 6.2, 8.8, 50.0, 53.4, 2.5, 3.5
    hc = lambda c: fogged(c, Z0, 0.8)
    side = f'M {pt(X0, Z0)} L {pt(X0, Z1)} L {pt(X0, Z1, Hw)} L {pt(X0, (Z0 + Z1) / 2, Hr)} L {pt(X0, Z0, Hw)} Z'
    front = f'M {pt(X0, Z0)} L {pt(X1, Z0)} L {pt(X1, Z0, Hw)} L {pt(X0, Z0, Hw)} Z'
    roof = f'M {pt(X0 - 0.25, Z0 - 0.3, Hw - 0.1)} L {pt(X0 - 0.25, (Z0 + Z1) / 2, Hr + 0.05)} L {pt(X1 + 0.25, (Z0 + Z1) / 2, Hr + 0.05)} L {pt(X1 + 0.25, Z0 - 0.3, Hw - 0.1)} Z'
    hut += f'<path d="{side}" fill="{hc("#3a3330")}"></path><path d="{front}" fill="{hc("#2a2624")}"></path><path d="{roof}" fill="{hc("#1d2022")}"></path>'
    hut += f'<path d="M {pt(X0 + 0.9, Z0, 0)} L {pt(X0 + 0.9, Z0, 1.95)} L {pt(X0 + 1.7, Z0, 1.95)} L {pt(X0 + 1.7, Z0, 0)} Z" fill="{hc("#151719")}"></path>'
    hut += f'<path d="M {pt(X0, Z0 + 1.2, 1.1)} L {pt(X0, Z0 + 2.3, 1.1)} L {pt(X0, Z0 + 2.3, 1.9)} L {pt(X0, Z0 + 1.2, 1.9)} Z" fill="{fogged("#e9b66a", Z0, 0.45)}"></path>'
    hut += f'<path d="M {pt(X1 - 0.7, Z1 - 0.8, 3.0)} L {pt(X1 - 0.7, Z1 - 0.8, 4.1)} L {pt(X1 - 0.35, Z1 - 0.8, 4.1)} L {pt(X1 - 0.35, Z1 - 0.8, 3.0)} Z" fill="{hc("#262422")}"></path>'
    b += hut
    # ---- the signal by the switch: a post with a lamp case and hood, facing the tram
    sgx, sgz = MX + 2.1, SZ + 3.0
    scol = fogged('#1c1f21', sgz)
    b += (f'<path d="M {pt(sgx - 0.06, sgz)} L {pt(sgx - 0.05, sgz, 3.3)} L {pt(sgx + 0.05, sgz, 3.3)} L {pt(sgx + 0.06, sgz)} Z" fill="{scol}"></path>'
          f'<path d="M {pt(sgx - 0.22, sgz, 2.7)} L {pt(sgx - 0.22, sgz, 3.45)} L {pt(sgx + 0.22, sgz, 3.45)} L {pt(sgx + 0.22, sgz, 2.7)} Z" fill="{scol}"></path>')
    # ---- far left: pollarded willows along a ditch and a line of fence posts, nearly gone in the mist
    far = ''
    for k in range(9):
        Xw, Zw = -34 - k * 9 + rnd.uniform(-2, 2), 90 + k * 7 + rnd.uniform(-4, 4)
        bx_, by_ = P(Xw, Zw)
        if bx_ < 40:
            continue
        sc = FOC / Zw
        th_ = rnd.uniform(2.0, 2.8) * sc; cr = rnd.uniform(2.6, 4.2) * sc
        wc = fogged("#2c302f", Zw, 0.985)
        far += f'<path d="M {f(bx_ - 0.3 * sc)},{f(by_)} C {f(bx_ - 0.2 * sc)},{f(by_ - th_ * 0.6)} {f(bx_ - 0.32 * sc)},{f(by_ - th_ * 0.9)} {f(bx_ - 0.4 * sc)},{f(by_ - th_)} L {f(bx_ + 0.4 * sc)},{f(by_ - th_)} C {f(bx_ + 0.3 * sc)},{f(by_ - th_ * 0.9)} {f(bx_ + 0.22 * sc)},{f(by_ - th_ * 0.6)} {f(bx_ + 0.3 * sc)},{f(by_)} Z" fill="{wc}"></path>'
        tw = ''
        for _j in range(22):
            ang = rnd.uniform(-1.05, 1.05); ln = cr * rnd.uniform(0.6, 1.1) * (1 - abs(ang) * 0.25)
            ox = bx_ + rnd.uniform(-0.35, 0.35) * sc
            tw += f'M {f(ox)},{f(by_ - th_)} Q {f(ox + math.sin(ang) * ln * 0.3)},{f(by_ - th_ - ln * 0.6)} {f(ox + math.sin(ang) * ln)},{f(by_ - th_ - math.cos(ang) * ln)} '
        far += f'<path d="{tw}" fill="none" stroke="{wc}" stroke-width="{f(max(0.5, 0.05 * sc))}"></path>'
    for k in range(16):
        Zp = 24 + k * 5.5
        Xp = -16 - Zp * 0.32
        bx_, by_ = P(Xp, Zp); tx2, ty2 = P(Xp, Zp, 1.2)
        far += f'<path d="M {f(bx_)},{f(by_)} L {f(tx2)},{f(ty2)}" stroke="{fogged("#24282a", Zp)}" stroke-width="{f(max(0.6, FOC * 0.1 / Zp))}"></path>'
    b += f'<g filter="url(#tr-b3)" opacity="0.85">{far}</g>'
    # ---- a telegraph line along the right, poles leaning a little, wires sagging between crossarms
    tp = [(10.0 + rnd.uniform(-0.2, 0.2), Zt, rnd.uniform(-0.04, 0.04)) for Zt in (30.0, 62.0, 94.0, 126.0, 158.0)]
    tel = ''
    for Xt, Zt, lean in tp:
        col = fogged('#1e2224', Zt)
        bx_, by_ = P(Xt, Zt); tx2, ty2 = P(Xt + lean * 7.4, Zt, 7.4)
        w = max(0.9, FOC * 0.24 / Zt)
        tel += f'<path d="M {f(bx_ - w / 2)},{f(by_)} L {f(tx2 - w * 0.36)},{f(ty2)} L {f(tx2 + w * 0.36)},{f(ty2)} L {f(bx_ + w / 2)},{f(by_)} Z" fill="{col}"></path>'
        for Yc in (7.0, 6.4):
            ax, ay = P(Xt + lean * Yc - 0.8, Zt, Yc); ex, ey = P(Xt + lean * Yc + 0.8, Zt, Yc)
            tel += f'<path d="M {f(ax)},{f(ay)} L {f(ex)},{f(ey)}" stroke="{col}" stroke-width="{f(max(0.6, FOC * 0.1 / Zt))}"></path>'
    for Yc, dxs in ((7.0, (-0.7, -0.25, 0.25, 0.7)), (6.4, (-0.6, 0.6))):
        for dx in dxs:
            d_ = ''
            for (X0, Z0, l0), (X1, Z1, l1) in zip(tp, tp[1:]):
                for k in range(13):
                    t = k / 12
                    X = X0 + (X1 - X0) * t + dx + (l0 + (l1 - l0) * t) * Yc; Z = Z0 + (Z1 - Z0) * t
                    Y = Yc + 0.05 - 0.55 * 4 * t * (1 - t)
                    d_ += ('M ' if k == 0 else 'L ') + pt(X, Z, Y) + ' '
            tel += f'<path d="{d_}" fill="none" stroke="#33383b" stroke-opacity="0.55" stroke-width="0.7"></path>'
    # a near span coming in from beyond the frame to the first pole
    for dx in (-0.7, -0.25, 0.25, 0.7):
        X0, Z0, l0 = tp[0]
        d_ = ''
        for k in range(13):
            t = k / 12
            Z = 16 + (Z0 - 16) * t; X = X0 + dx + l0 * 7
            Y = 7.05 - 0.55 * 4 * (0.5 + t / 2) * (0.5 - t / 2)
            d_ += ('M ' if k == 0 else 'L ') + pt(X, Z, Y) + ' '
        tel += f'<path d="{d_}" fill="none" stroke="#2c3134" stroke-opacity="0.6" stroke-width="0.8"></path>'
    b += tel
    b += f'<circle cx="{f(sx_tram)}" cy="{f(sy_lamp)}" r="300" fill="url(#tr-lampg)" opacity="0.7" transform="translate({f(sx_tram)} {f(sy_lamp)}) scale(1 0.55) translate({f(-sx_tram)} {f(-sy_lamp)})"></circle>'
    # ---- the tram, head-on, far up the line: dash, lifeguard, three lit windscreen panes, destination box, trolley pole
    s = FOC / TRAM_Z
    tx_, ty_ = P(MX, TRAM_Z)
    tc = fogged('#1d2226', TRAM_Z, 0.86)
    tc2 = fogged('#2b3236', TRAM_Z, 0.86)
    win = fogged('#c6a56e', TRAM_Z, 0.55)
    b += (f'<g transform="translate({f(tx_)} {f(ty_)}) scale({f(s / 100)})">'
          f'<path d="M -120,-262 C -116,-312 -70,-338 0,-340 C 70,-338 116,-312 120,-262 L 118,-20 L -118,-20 Z" fill="{tc}"></path>'
          f'<path d="M -104,-252 L -102,-162 L -36,-162 L -36,-262 C -64,-262 -90,-258 -104,-252 Z M -30,-263 L -30,-162 L 30,-162 L 30,-263 Z '
          f'M 104,-252 L 102,-162 L 36,-162 L 36,-262 C 64,-262 90,-258 104,-252 Z" fill="{win}"></path>'
          f'<rect x="-42" y="-302" width="84" height="22" fill="{fogged("#d9c79e", TRAM_Z, 0.6)}"></rect>'
          f'<path d="M -118,-150 L 118,-150 L 118,-140 L -118,-140 Z" fill="{tc2}"></path>'
          f'<path d="M -112,-22 L 112,-22 L 104,-6 L -104,-6 Z" fill="{tc}"></path>'
          f'<circle cx="0" cy="-118" r="13" fill="{fogged("#f3e2bd", TRAM_Z, 0.3)}"></circle>'
          f'<path d="M -6,-338 L -42,-560" stroke="{tc}" stroke-width="5"></path><circle cx="-42" cy="-560" r="6" fill="{tc}"></circle>'
          '</g>')
    # catenary: tubular poles on the left with bracket arms and stays; contact wire over each road
    poles = ''
    def pole(Xp, Zp, Xw):
        col = fogged('#1f2326', Zp)
        bx, by = P(Xp, Zp); txp, typ = P(Xp, Zp, 7.1)
        w = max(0.9, FOC * 0.2 / Zp)
        o = (f'<path d="M {f(bx - w / 2)},{f(by)} L {f(txp - w * 0.33)},{f(typ)} L {f(txp + w * 0.33)},{f(typ)} L {f(bx + w / 2)},{f(by)} Z" fill="{col}"></path>'
             f'<circle cx="{f(txp)}" cy="{f(typ - w * 0.3)}" r="{f(w * 0.45)}" fill="{col}"></circle>'
             f'<path d="M {f(bx - w * 0.7)},{f(by)} L {f(bx - w * 0.6)},{f(by - w * 2)} L {f(bx + w * 0.6)},{f(by - w * 2)} L {f(bx + w * 0.7)},{f(by)} Z" fill="{col}"></path>')
        ax, ay = P(Xp, Zp, 6.0); ex, ey = P(Xw + 0.5, Zp, 6.0)
        sx2, sy2 = P(Xp, Zp, 6.9)
        wl = max(0.5, FOC * 0.06 / Zp)
        o += (f'<path d="M {f(ax)},{f(ay)} L {f(ex)},{f(ey)} M {f(sx2)},{f(sy2)} L {f(ex)},{f(ey)}" stroke="{col}" stroke-width="{f(wl)}" fill="none"></path>')
        ix, iy = P(Xw, Zp, 6.0); jx, jy = P(Xw, Zp, 5.6)
        o += f'<path d="M {f(ix)},{f(iy)} L {f(jx)},{f(jy)}" stroke="{col}" stroke-width="{f(wl * 1.6)}"></path>'
        return o
    for Zp in (23.0, 49.0, 75.0, 101.0, 127.0, 153.0):
        poles += pole(MX - 2.3, Zp, MX)
    for Zb in (32.0, 54.0):
        p_ = nearest(BRANCH, Zb)
        poles += pole(p_[0] - 2.4, p_[1], p_[0])
    contact = [pt(p[0], p[1], 5.6) for p in thin(MAIN, 9, 380)]
    wires = f'<path d="M {" L ".join(contact)}" fill="none" stroke="#2a2f33" stroke-opacity="0.8" stroke-width="1.1"></path>'
    bc = [pt(p[0], p[1], 5.6) for p in thin(BRANCH, 9, SZ - 6)]
    wires += f'<path d="M {" L ".join(bc)}" fill="none" stroke="#2a2f33" stroke-opacity="0.7" stroke-width="1"></path>'
    b += poles + wires
    # ---- the ground-frame lever, in the figure's frame
    fx, fy = P(*FIG)
    fs = FOC / FIG[1] / 100
    b += (f'<g transform="translate({f(fx)} {f(fy)}) scale({f(fs)})">'
          '<ellipse cx="-62" cy="1" rx="40" ry="4" fill="#0b0c0d" opacity="0.55"></ellipse>'
          f'<path d="{LEVER[0]}" fill="#1b1c1c"></path><path d="{LEVER[1]}" fill="#232423"></path>'
          f'<path d="{LEVER[2]}" fill="#161717"></path><path d="{LEVER[3]}" fill="#2e2d2a"></path><path d="M -55.4,-85 L -54,-92.5" stroke="#bdb6a6" stroke-opacity="0.55" stroke-width="0.8"></path><path d="{LEVER[4]}" fill="#1e1f1f"></path>'
          '<path d="M -66,-15 L -55,-84" stroke="#a9a397" stroke-opacity="0.22" stroke-width="0.7"></path>'
          '<path d="M -80,-15 C -72,-20 -58,-20 -48,-15" fill="none" stroke="#6a6860" stroke-opacity="0.5" stroke-width="0.8"></path>'
          '<path d="M -92,-1 L -40,-1" stroke="#000" stroke-opacity="0.4" stroke-width="2"></path>'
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
            '<circle cx="0" cy="0" r="2.2" fill="#fffaf0"></circle></g>')
    # the rails catch the lamp
    gl = ''
    for o in (-GAUGE / 2, GAUGE / 2):
        gl += f'<path d="{strip(thin(MAIN, 14, TRAM_Z - 4), o - 0.016, o + 0.012, 0.17)}"></path>'
    glint = (f'<defs><linearGradient id="tr-gm" x1="0" y1="{f(Hy)}" x2="0" y2="560" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#ffe7bc" stop-opacity="0.2"></stop><stop offset="0.12" stop-color="#ffe7bc"></stop><stop offset="1" stop-color="#ffe7bc" stop-opacity="0"></stop></linearGradient></defs>'
             f'<g fill="url(#tr-gm)" style="animation: hx-trolley-glint 16s ease-in-out infinite">{gl}</g>')
    # 2. mist banks drifting across the line
    mist = ('<defs><radialGradient id="tr-mist"><stop offset="0" stop-color="#d6d4cc" stop-opacity="0.42"></stop>'
            '<stop offset="0.55" stop-color="#d6d4cc" stop-opacity="0.16"></stop><stop offset="1" stop-color="#d6d4cc" stop-opacity="0"></stop></radialGradient></defs>')
    for (cx, cy, rx, ry, dur, dl) in [(520, Hy + 18, 520, 30, 46, 0), (1180, Hy + 34, 420, 24, 58, -20), (860, Hy + 66, 560, 36, 64, -41), (1320, Hy + 96, 360, 30, 52, -9)]:
        mist += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#tr-mist)" style="animation: hx-drift {dur}s ease-in-out {dl}s infinite"></ellipse>'
    # 3. the workers: five down the main road, one down the branch
    wk = ''
    bp = nearest(BRANCH, 33.0)
    crew = [('pick', MX - 0.5, 38.0, 1, 0.0), ('shovel', MX + 0.8, 40.0, -1, 0), ('lamp', MX + 2.4, 41.5, 1, 0),
            ('pick', MX + 3.2, 43.5, 1, -1.4), ('bar', MX - 0.2, 45.5, 1, 0), ('pick', bp[0] - 1.4, bp[1], 1, -0.7)]
    for kind, X, Z, flip, dl in crew:
        x0, y0 = P(X, Z)
        sc = FOC / Z / 100
        body, arm, piv = WORKERS[kind]
        col = fogged('#1a1e21', Z, 0.9)
        parts = ''.join(f'<path d="{("M " + sp) if not sp.startswith("M") else sp}"></path>' for sp in body.split(' M '))
        wk += f'<g transform="translate({f(x0)} {f(y0)}) scale({f(sc * flip)} {f(sc)})" fill="{col}">{parts}'
        if arm:
            anim = 'hx-trolley-pick 2.8s' if kind == 'pick' else 'hx-trolley-dig 4.4s'
            aparts = ''.join(f'<path d="{("M " + sp) if not sp.startswith("M") else sp}"></path>' for sp in arm.split(' M '))
            if kind == 'shovel':          # drawn in body coordinates: move them to the pivot
                aparts = f'<g transform="translate({-piv[0]} {-piv[1]})">{aparts}</g>'
            wk += (f'<g transform="translate({piv[0]} {piv[1]})"><g style="animation: {anim} ease-in-out {f(dl)}s infinite">'
                   f'{aparts}</g></g>')
        wk += '</g>'
        if kind == 'lamp':
            lx_, ly_ = x0 + 19 * sc * flip, y0 - 57 * sc
            wk += (f'<circle cx="{f(lx_)}" cy="{f(ly_)}" r="16" fill="url(#tr-lan)" style="animation: hx-breathe 3.1s ease-in-out infinite"></circle>'
                   f'<circle cx="{f(lx_)}" cy="{f(ly_)}" r="0.9" fill="#ffe0a0"></circle>')
    wk = ('<defs><radialGradient id="tr-lan"><stop offset="0" stop-color="#ffd28a" stop-opacity="0.75"></stop>'
          '<stop offset="1" stop-color="#ffd28a" stop-opacity="0"></stop></radialGradient></defs>') + wk
    # 4. the figure at the lever
    dark = '#0f1214'
    coat = '#14181b'
    folds = ''.join(f'<path d="{d_}" fill="none" stroke="#07090a" stroke-opacity="0.5" stroke-width="2.6" stroke-linecap="round"></path>'
                    f'<path d="{d_}" fill="none" stroke="#3b4044" stroke-opacity="0.35" stroke-width="0.8" stroke-linecap="round" transform="translate(-1.6 0)"></path>'
                    for d_ in FIG_FOLDS)
    fig = (f'<g transform="translate({f(fx)} {f(fy)}) scale({f(fs)})">'
           '<ellipse cx="0" cy="1" rx="34" ry="4" fill="#090b0c" opacity="0.6"></ellipse>'
           f'<path d="{FIG_LEGS}" fill="{dark}"></path>'
           f'<g transform="translate(0 -96)"><g style="animation: hx-trolley-coat 7s ease-in-out infinite"><g transform="translate(0 96)">'
           f'<clipPath id="tr-skc"><path d="{FIG_SKIRT}"></path></clipPath>'
           f'<path d="{FIG_SKIRT}" fill="{coat}"></path><g clip-path="url(#tr-skc)">{folds}</g>'
           '<path d="M -32,-60 C -33,-50 -33,-42 -31,-37" fill="none" stroke="#c9c2b0" stroke-opacity="0.3" stroke-width="1.1"></path>'
           '</g></g></g>'
           f'<path d="{FIG_UPPER}" fill="{coat}"></path><path d="{FIG_BELT}" fill="#0c0f11"></path>'
           f'<path d="{FIG_RARM}" fill="#111517"></path>'
           f'<path d="{FIG_HEAD}" fill="#1a1715"></path><path d="{FIG_COLLAR}" fill="#101315"></path><path d="{FIG_CAP}" fill="#0b0d0f"></path>'
           f'<path d="{FIG_LARM}" fill="#121619"></path><path d="{FIG_HAND}" fill="#2a2420"></path>'
           # cool light from the sky on the crown, warmer rim from the mist ahead on the left edges
           '<path d="M -14,-170 C -11,-177 -5,-180 1,-180" fill="none" stroke="#cfd2cc" stroke-opacity="0.5" stroke-width="1.2" stroke-linecap="round"></path>'
           '<path d="M -22,-148 C -27,-146 -30,-141 -32,-135" fill="none" stroke="#d8ccb2" stroke-opacity="0.45" stroke-width="1.3" stroke-linecap="round"></path>'
           '<path d="M -26,-148 C -32,-144 -37,-138 -41,-131 C -44,-125 -47,-119 -49,-114" fill="none" stroke="#e0d2b4" stroke-opacity="0.38" stroke-width="1.2" stroke-linecap="round"></path>'
           '<path d="M -30,-128 C -31,-116 -31,-104 -31,-96" fill="none" stroke="#c9c0ac" stroke-opacity="0.22" stroke-width="1.1"></path>'
           '<path d="M -14,-160 C -15,-156 -13,-151 -10,-150" fill="none" stroke="#bda98e" stroke-opacity="0.35" stroke-width="1"></path>'
           '<path d="M -57,-99 C -58,-101 -56,-104 -53,-106" fill="none" stroke="#e8d6b8" stroke-opacity="0.4" stroke-width="0.9"></path>'
           '</g>')
    puffs = ''
    hx_, hy_ = fx - fs * 16, fy - fs * 160
    for k in range(2):
        puffs += (f'<g transform="translate({f(hx_)} {f(hy_)})"><g style="animation: hx-trolley-puff 5.2s ease-out {f(-k * 2.6)}s infinite">'
                  '<ellipse cx="0" cy="0" rx="9" ry="6" fill="url(#tr-breath)"></ellipse></g></g>')
    puffs = ('<defs><radialGradient id="tr-breath"><stop offset="0" stop-color="#e8e4da" stop-opacity="0.5"></stop>'
             '<stop offset="1" stop-color="#e8e4da" stop-opacity="0"></stop></radialGradient></defs>') + puffs
    # 5. starlings on the contact wire; now and then one lifts off into the mist
    BIRD = 'M -10,-9 C -10,-13 -5,-14 -3,-11 C 2,-11 8,-8 10,-4 L 17,-1 L 16,1 L 8,-1 C 3,1 -4,0 -7,-4 C -9,-5 -11,-7 -10,-9 Z M -10,-10 L -14,-9 L -10,-8 Z'
    FLY = 'M 0,0 C -8,-7 -17,-9 -26,-5 C -17,-4 -9,-1 -3,4 L 3,4 C 9,-1 17,-4 26,-5 C 17,-9 8,-7 0,0 Z'
    birds = ''
    for k, (Zb, flip, lift) in enumerate([(12.6, 1, None), (13.4, -1, 0.0), (15.2, 1, None), (17.8, 1, -9.0)]):
        bx_, by_ = P(MX, Zb, 5.6)
        sc = FOC / Zb / 100 * 0.95
        perch = f'<g transform="translate({f(bx_)} {f(by_)}) scale({f(sc * flip)} {f(sc)})"><path d="{BIRD}" fill="#15191c"></path></g>'
        if lift is None:
            birds += perch
        else:
            birds += (f'<g style="animation: hx-trolley-sit 23s linear {f(lift)}s infinite">{perch}</g>'
                      f'<g transform="translate({f(bx_)} {f(by_ - 6)})"><g style="animation: hx-trolley-fly 23s linear {f(lift)}s infinite">'
                      f'<g transform="scale({f(sc)})"><path d="{FLY}" fill="#15191c" style="animation: hx-trolley-flap 0.3s ease-in-out infinite"></path></g></g></g>')
    # 6. smoke from the hut's chimney, the signal's lamp breathing
    chx, chy = P(8.8 - 0.52, 53.4 - 0.8, 4.15)
    smoke = ''
    for k in range(3):
        smoke += (f'<g transform="translate({f(chx)} {f(chy - 3)})"><g style="animation: hx-trolley-puff 7.5s ease-out {f(-k * 2.5)}s infinite">'
                  '<ellipse cx="0" cy="0" rx="10" ry="7" fill="url(#tr-smoke)"></ellipse></g></g>')
    sgx_, sgy_ = P(MX + 2.1, SZ + 3.0, 3.08)
    smoke += (f'<circle cx="{f(sgx_)}" cy="{f(sgy_)}" r="14" fill="url(#tr-sig)" style="animation: hx-breathe 4.6s ease-in-out infinite"></circle>'
              f'<circle cx="{f(sgx_)}" cy="{f(sgy_)}" r="1.1" fill="#fff3d0"></circle>')
    smoke = ('<defs><radialGradient id="tr-smoke"><stop offset="0" stop-color="#b9b7b0" stop-opacity="0.55"></stop><stop offset="1" stop-color="#b9b7b0" stop-opacity="0"></stop></radialGradient>'
             '<radialGradient id="tr-sig"><stop offset="0" stop-color="#ffe3a8" stop-opacity="0.8"></stop><stop offset="1" stop-color="#ffe3a8" stop-opacity="0"></stop></radialGradient></defs>') + smoke
    return dict(base=b, layers=[lamp + glint + mist, smoke + wk, birds, fig + puffs], holes={}, bg=META['bg'])
