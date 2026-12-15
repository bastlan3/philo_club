"""Plato's cave: hero scene. `scene(rnd)` returns the dict that gen.py renders."""
import math

from common import *


# @keyframes used only by this scene. New ones are named hx-cave-*.
KEYFRAMES = """@keyframes hx-flick{0%,100%{opacity:.5}9%{opacity:.78}21%{opacity:.58}34%{opacity:.9}47%{opacity:.6}61%{opacity:.84}74%{opacity:.55}88%{opacity:.75}}
@keyframes hx-flame{0%{opacity:.60}2.9%{opacity:.66}5.9%{opacity:.80}8.8%{opacity:.61}11.8%{opacity:.56}14.7%{opacity:.88}17.6%{opacity:.79}20.6%{opacity:.68}23.5%{opacity:.61}26.5%{opacity:.74}29.4%{opacity:.95}32.4%{opacity:.66}35.3%{opacity:.56}38.2%{opacity:.71}41.2%{opacity:.66}44.1%{opacity:.68}47.1%{opacity:.50}50%{opacity:.56}52.9%{opacity:.80}55.9%{opacity:.58}58.8%{opacity:.71}61.8%{opacity:.82}64.7%{opacity:.87}67.7%{opacity:.80}70.6%{opacity:.56}73.5%{opacity:.68}76.5%{opacity:.87}79.4%{opacity:.63}82.3%{opacity:.63}85.3%{opacity:.55}88.2%{opacity:.76}91.2%{opacity:.82}94.1%{opacity:.50}97.1%{opacity:.63}100%{opacity:.60}}
@keyframes hx-rise{0%{transform:translate(0,0);opacity:0}12%{opacity:.9}100%{transform:translate(40px,-320px);opacity:0}}
@keyframes hx-trot{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}@keyframes hx-turn{0%,52%,100%{transform:rotate(0)}64%,86%{transform:rotate(-9deg) translateX(-5px)}}@keyframes hx-face{0%,56%,100%{opacity:0}66%,84%{opacity:1}}"""


# ---- prisoners seen from behind, chains, pebbles
def bust_parts(rnd, W=124, head=1.0):
    """Torso (with neck) and head outlines of a seated figure seen from behind; origin at bottom centre."""
    j = lambda a: rnd.uniform(-a, a)
    right = [(W + 2, 12), (W + 5 + j(2), -34), (W - 4 + j(3), -72), (W - 22 + j(3), -97), (W - 50 + j(3), -109),
             (64 + j(3), -117), (38, -128), (26, -141), (23, -158)]
    left = [(-x + j(2), y + j(2)) for (x, y) in reversed(right)]
    torso = catmull(right + left)
    h = head
    hp = [(0, -136), (17, -139), (29, -152), (39, -160), (45, -172), (46, -186), (45, -196)]
    # skull with a ragged hair contour
    sk = []
    for k in range(9):
        a = math.radians(-10 + k * 22.5)          # from right side (-10deg) over the crown to the left side
        r = 48 + j(2.4)
        sk.append((r * math.cos(a), -196 - r * 1.15 * math.sin(a) + (6 if k in (0, 8) else 0)))
    lhp = [(-x + j(1.5), y + j(1.5)) for (x, y) in reversed(hp[1:])]
    pts = [(x * h, -136 + (y + 136) * h) for (x, y) in hp + sk[1:-1] + lhp]
    return torso, catmull(pts)


def figure_detail(rnd, uid, torso, headd, lit=1.0, with_head=True, shift=(0, 4)):
    """Interior modelling for a seated figure, clipped to its outline (static; goes in the base).
    Rim light only where the outline faces the lit wall: the rim colour is covered by the body shifted
    away from the light, leaving a sliver on the upward-facing edges."""
    j = lambda a: rnd.uniform(-a, a)
    dx, dy = shift
    s = (f'<clipPath id="{uid}-ct"><path d="{torso}"></path></clipPath><clipPath id="{uid}-ch"><path d="{headd}"></path></clipPath>'
         f'<g clip-path="url(#{uid}-ct)">'
         f'<path d="{torso}" fill="url(#cv-rimt)"></path>'
         f'<path d="{torso}" fill="url(#cv-skin)" transform="translate({f(dx)} {f(dy)})"></path>'
         f'<ellipse cx="{f(j(10))}" cy="-86" rx="96" ry="62" fill="url(#cv-back)" opacity="{f(lit)}"></ellipse>'
         '<path d="M -10,-138 C -6,-110 -4,-80 0,-40 L 8,-40 C 6,-80 8,-110 10,-138 Z" fill="#040100" opacity="0.45" filter="url(#cv-b6)"></path>')
    # cloth folds of a mantle thrown over one shoulder
    side = 1 if rnd.random() < 0.5 else -1
    for k in range(4):
        x0 = side * (-80 + k * 24 + j(6)); y0 = -106 + k * 7
        x1 = side * (40 + k * 28 + j(10)); y1 = 14
        cx = side * (-10 + k * 20); cy = -40 + j(10)
        s += (f'<path d="M {f(x0)},{f(y0)} Q {f(cx)},{f(cy)} {f(x1)},{f(y1)}" fill="none" stroke="#020100" stroke-opacity="0.5" stroke-width="8" filter="url(#cv-b2)"></path>'
              f'<path d="M {f(x0 + 5)},{f(y0 - 3)} Q {f(cx + 5)},{f(cy - 3)} {f(x1 + 5)},{f(y1 - 3)}" fill="none" stroke="#7a3f1c" stroke-opacity="{f(0.2 * lit)}" stroke-width="4" filter="url(#cv-b2)"></path>')
    s += '</g>'
    if with_head:
        s += head_detail(rnd, uid, headd, lit, shift=shift)
    return s


def head_detail(rnd, uid, headd, lit=1.0, blur='cv-b6', rim='cv-rimc', skin='cv-skin', back='cv-headlit', shift=(0, 3.5)):
    j = lambda a: rnd.uniform(-a, a)
    dx, dy = shift
    s = (f'<g clip-path="url(#{uid}-ch)">'
         f'<path d="{headd}" fill="url(#{rim})"></path>'
         f'<path d="{headd}" fill="url(#{skin})" transform="translate({f(dx * 0.9)} {f(dy * 0.9)})"></path>'
         # firelight from behind the viewer lights the middle of the back of the head, edges fall off
         f'<ellipse cx="{f(j(3))}" cy="-200" rx="40" ry="50" fill="url(#{back})" opacity="{f(lit)}"></ellipse>')
    # hair: a few soft clumps following the skull, then sparse fine strands
    for k in range(6):
        a = math.radians(205 + k * 26 + j(6))
        x1 = 40 * math.cos(a); y1 = -198 - 40 * math.sin(a) * 1.15
        cx = 0.45 * x1 + j(6); cy = -226 + j(5)
        s += (f'<path d="M {f(j(5))},-240 Q {f(cx)},{f(cy)} {f(x1)},{f(y1)}" fill="none" stroke="{"#5a2d14" if k % 2 else "#0e0602"}" '
              f'stroke-opacity="0.35" stroke-width="{f(rnd.uniform(6, 10))}" stroke-linecap="round" filter="url(#{blur})"></path>')
    for k in range(7):
        a = math.radians(210 + k * 20 + j(8))
        x1 = 46 * math.cos(a); y1 = -198 - 46 * math.sin(a) * 1.15
        s += (f'<path d="M {f(j(6))},-238 Q {f(0.5 * x1 + j(10))},{f(-224 + j(8))} {f(x1)},{f(y1)}" fill="none" stroke="#7a4220" '
              f'stroke-opacity="{f(rnd.uniform(0.12, 0.25))}" stroke-width="0.9"></path>')
    s += f'<ellipse cx="0" cy="-141" rx="24" ry="10" fill="#020100" opacity="0.55" filter="url(#{blur})"></ellipse></g>'
    return s


def chain(p0, p1, sag, link=9):
    """A sagging iron chain between two points: alternating face-on and edge-on links."""
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0) + sag
    n = max(3, int(L / (link * 0.82)))
    s = ''
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
        dy = (y1 - y0) + sag * 4 * (1 - 2 * t); dx = (x1 - x0)
        ang = math.degrees(math.atan2(dy, dx))
        if i % 2:
            s += (f'<g transform="translate({f(x)} {f(y)}) rotate({f(ang)})"><rect x="{f(-link / 2)}" y="-1.6" width="{f(link)}" height="3.2" rx="1.6" fill="#0a0503"></rect>'
                  f'<rect x="{f(-link / 2 + 1)}" y="-1.6" width="{f(link - 2)}" height="1" rx="0.5" fill="#d98a4c" fill-opacity="0.55"></rect></g>')
        else:
            s += (f'<g transform="translate({f(x)} {f(y)}) rotate({f(ang)})"><ellipse rx="{f(link / 2)}" ry="3.2" fill="none" stroke="#0a0503" stroke-width="2.2"></ellipse>'
                  f'<path d="M {f(-link / 2 + 1)},-1.8 Q 0,-4.2 {f(link / 2 - 1)},-1.8" fill="none" stroke="#e39a5a" stroke-opacity="0.55" stroke-width="1"></path></g>')
    return s


def collar(y=-134, w=27):
    return (f'<path d="M {-w},{y} Q 0,{y + 7} {w},{y} L {w},{y + 9} Q 0,{y + 16} {-w},{y + 9} Z" fill="#0b0503"></path>'
            f'<path d="M {-w + 2},{y + 1} Q 0,{y + 7.5} {w - 2},{y + 1}" fill="none" stroke="#e8a060" stroke-opacity="0.5" stroke-width="1.4"></path>')


def pebble(rnd, sx, sy, rx):
    ry = rx * rnd.uniform(0.45, 0.65)
    pts = []
    for k in range(7):
        a = k / 7 * math.tau
        r = rnd.uniform(0.82, 1.12)
        pts.append((sx + rx * r * math.cos(a), sy - ry * r * math.sin(a) * (1.25 if math.sin(a) > 0 else 0.7)))
    return (f'<ellipse cx="{f(sx + rx * 0.2)}" cy="{f(sy + ry * 0.55)}" rx="{f(rx * 1.25)}" ry="{f(ry * 0.6)}" fill="#030100" fill-opacity="0.7"></ellipse>'
            f'<path d="{catmull(pts)}" fill="url(#cv-peb)" fill-opacity="{rnd.uniform(0.6, 0.95):.2f}"></path>')


# ------------------------------------------------------------------ Plato's cave
BUSTS = [
    ('M -120,0 C -118,-58 -96,-96 -46,-110 C -34,-114 -26,-122 -26,-134 C -44,-146 -52,-168 -50,-190 '
     'C -48,-226 -24,-244 0,-244 C 24,-244 48,-226 50,-190 C 52,-168 44,-146 26,-134 '
     'C 26,-122 34,-114 46,-110 C 96,-96 118,-58 120,0 Z'),
    ('M -126,0 C -122,-62 -100,-98 -50,-108 C -36,-112 -30,-118 -30,-128 C -52,-138 -60,-170 -56,-196 '
     'C -52,-232 -26,-250 4,-248 C 34,-246 56,-224 56,-190 C 56,-160 48,-140 30,-128 '
     'C 30,-118 38,-112 52,-108 C 100,-98 122,-62 124,0 Z'),
    ('M -114,0 C -112,-56 -92,-92 -44,-106 C -32,-110 -24,-118 -24,-130 C -40,-142 -46,-162 -44,-184 '
     'C -42,-214 -22,-232 0,-232 C 22,-232 42,-214 44,-184 C 46,-162 40,-142 24,-130 '
     'C 24,-118 32,-110 44,-106 C 92,-92 112,-56 114,0 Z'),
    ('M -130,0 C -126,-64 -104,-102 -52,-114 C -38,-118 -30,-126 -30,-138 C -58,-150 -66,-186 -60,-208 '
     'C -52,-240 -26,-256 2,-254 C 32,-252 58,-232 58,-198 C 60,-168 50,-148 30,-138 '
     'C 30,-126 40,-118 54,-114 C 104,-102 126,-64 128,0 Z'),
]

STATUE = ('M -16,-126 C -26,-124 -30,-114 -30,-100 L -32,-72 C -32,-66 -26,-66 -26,-72 L -22,-98 L -20,-70 '
          'C -21,-60 -22,-52 -20,-46 L -22,-4 L -12,-4 L -6,-42 L 0,-42 L 6,-4 L 16,-4 L 18,-46 '
          'C 20,-56 20,-64 20,-72 L 22,-98 L 26,-112 L 34,-150 L 40,-150 L 34,-108 C 32,-118 26,-124 16,-126 '
          'L 6,-128 L -6,-128 Z M 0,-152 C 8,-152 13,-146 13,-139 C 13,-132 8,-127 0,-127 C -8,-127 -13,-132 -13,-139 '
          'C -13,-146 -8,-152 0,-152 Z M 36,-196 L 39,-196 L 39,-24 L 36,-24 Z M -20,-6 L 20,-6 L 20,0 L -20,0 Z')
HORSE = ('M -70,-40 C -70,-56 -50,-62 -20,-60 C 10,-58 30,-62 44,-72 L 60,-96 C 64,-102 72,-104 78,-100 '
         'L 92,-86 C 94,-82 90,-78 86,-80 L 70,-84 C 66,-70 62,-58 56,-50 C 58,-36 56,-26 52,-22 L 62,-4 '
         'L 56,-2 L 44,-24 L 40,-24 L 40,-2 L 34,-2 L 32,-30 C 10,-32 -20,-32 -40,-30 L -44,-2 L -50,-2 '
         'L -52,-26 L -58,-6 L -64,-6 L -64,-30 C -70,-32 -74,-36 -70,-40 Z '
         'M -70,-44 C -86,-44 -94,-30 -96,-14 C -88,-26 -80,-34 -70,-38 Z M 70,-100 L 68,-112 L 76,-102 Z '
         'M -24,-2 L 24,-2 L 24,4 L -24,4 Z')
AMPHORA = ('M -10,-110 L 10,-110 L 8,-100 C 8,-96 12,-94 18,-90 C 34,-80 40,-56 34,-34 C 30,-20 20,-8 8,-2 '
           'L 8,4 L -8,4 L -8,-2 C -20,-8 -30,-20 -34,-34 C -40,-56 -34,-80 -18,-90 C -12,-94 -8,-96 -8,-100 Z '
           'M 9,-98 C 28,-106 32,-88 24,-78 L 21,-80 C 26,-88 24,-98 10,-94 Z '
           'M -9,-98 C -28,-106 -32,-88 -24,-78 L -21,-80 C -26,-88 -24,-98 -10,-94 Z')
EAGLE = ('M -66,-34 C -46,-46 -24,-50 -10,-44 L -6,-56 C -2,-62 6,-62 9,-56 L 13,-50 L 22,-52 L 13,-45 '
         'C 26,-50 48,-46 68,-34 C 56,-34 50,-30 46,-26 C 40,-30 34,-28 30,-22 C 26,-26 20,-24 16,-18 '
         'L 10,-12 L 14,0 L 4,-6 L -4,-6 L -10,0 L -8,-12 L -16,-18 C -20,-24 -26,-26 -30,-22 '
         'C -34,-28 -40,-30 -46,-26 C -50,-30 -56,-34 -66,-34 Z')
BIRD = ('M -34,-92 C -26,-80 -16,-72 -6,-70 C -10,-64 -12,-58 -10,-54 C -4,-50 6,-50 14,-54 L 30,-50 L 22,-58 '
        'C 26,-62 26,-68 22,-72 C 32,-84 38,-98 34,-110 C 24,-96 14,-84 4,-78 C -4,-84 -18,-90 -34,-92 Z M 0,-52 L 3,-52 L 3,0 L 0,0 Z')
DOG = ('M -46,-44 C -40,-50 -20,-52 6,-50 C 18,-50 26,-54 32,-62 L 34,-72 C 36,-76 40,-76 42,-72 L 46,-66 L 56,-62 '
       'C 58,-58 56,-56 52,-56 L 44,-56 C 42,-48 38,-42 34,-40 L 36,-20 L 40,-4 L 34,-4 L 28,-24 L 24,-36 '
       'C 10,-34 -10,-34 -24,-36 L -30,-20 L -28,-4 L -34,-4 L -38,-22 L -40,-36 C -48,-40 -56,-48 -62,-60 '
       'C -56,-54 -50,-48 -46,-44 Z M -2,-4 L 2,-4 L 2,0 L -2,0 Z')
P2_BODY = 'M -114,0 C -112,-56 -92,-92 -44,-106 C -32,-110 -24,-118 -24,-136 L 24,-136 C 24,-118 32,-110 44,-106 C 92,-92 112,-56 114,0 Z'
P2_HEAD = 'M 0,-232 C 22,-232 42,-214 44,-184 C 46,-162 40,-142 24,-124 L -24,-124 C -40,-142 -46,-162 -44,-184 C -42,-214 -22,-232 0,-232 Z'
P2_FACE = 'M -42,-200 C -48,-194 -50,-186 -55,-178 C -52,-176 -50,-173 -47,-170 C -49,-166 -47,-161 -42,-158 Z'
TREE = ('M -4,0 L -4,-60 C -24,-62 -40,-74 -42,-92 C -56,-96 -62,-112 -54,-126 C -62,-142 -50,-160 -32,-160 '
        'C -28,-176 -10,-184 4,-178 C 18,-188 40,-180 42,-162 C 60,-158 66,-140 56,-128 C 64,-114 56,-96 40,-94 '
        'C 36,-76 20,-64 4,-62 L 4,0 Z')


def scene(rnd):
    b = '<defs>' + GRAIN + '''
<radialGradient id="cv-light" cx="960" cy="340" r="760" gradientUnits="userSpaceOnUse" gradientTransform="translate(960 340) scale(1.6 0.95) translate(-960 -340)">
<stop offset="0" stop-color="#ffcc94"></stop><stop offset="0.18" stop-color="#ee9550"></stop><stop offset="0.45" stop-color="#934820"></stop><stop offset="0.76" stop-color="#33190b"></stop><stop offset="1" stop-color="#110704"></stop></radialGradient>
<filter id="cv-rock" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency="0.0032 0.0055" numOctaves="7" seed="4" result="a"></feTurbulence>
<feTurbulence type="turbulence" baseFrequency="0.011 0.016" numOctaves="4" seed="9" result="b"></feTurbulence>
<feComposite in="a" in2="b" operator="arithmetic" k1="0" k2="0.78" k3="0.3" k4="0" result="h"></feComposite>
<feDiffuseLighting in="h" surfaceScale="17" lighting-color="#ffffff"><feDistantLight azimuth="100" elevation="38"></feDistantLight></feDiffuseLighting>
<feComponentTransfer><feFuncR type="linear" slope="0.82" intercept="0.25"></feFuncR><feFuncG type="linear" slope="0.82" intercept="0.25"></feFuncG><feFuncB type="linear" slope="0.82" intercept="0.25"></feFuncB></feComponentTransfer>
</filter>
<filter id="cv-b60" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"></feGaussianBlur></filter>
<filter id="cv-b30" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="30"></feGaussianBlur></filter>
<filter id="cv-b6" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"></feGaussianBlur></filter>
<filter id="cv-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"></feGaussianBlur></filter>
<filter id="cv-b07" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="0.7"></feGaussianBlur></filter>
<radialGradient id="cv-peb" cx="0.5" cy="0.75" r="0.7"><stop offset="0" stop-color="#b8692f"></stop><stop offset="0.6" stop-color="#5a2a10"></stop><stop offset="1" stop-color="#1e0c04"></stop></radialGradient>
<linearGradient id="cv-rimc" x1="0" y1="-256" x2="0" y2="-50" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffc480" stop-opacity="0.8"></stop><stop offset="0.5" stop-color="#ffa860" stop-opacity="0.7"></stop><stop offset="0.72" stop-color="#ff9a52" stop-opacity="0.45"></stop><stop offset="1" stop-color="#ff9a52" stop-opacity="0"></stop></linearGradient>
<linearGradient id="cv-rimt" x1="0" y1="-160" x2="0" y2="-50" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffb070" stop-opacity="0.6"></stop><stop offset="0.45" stop-color="#ff9a52" stop-opacity="0.3"></stop><stop offset="1" stop-color="#ff9a52" stop-opacity="0"></stop></linearGradient>
<radialGradient id="cv-headlit"><stop offset="0" stop-color="#7a3d1a" stop-opacity="0.55"></stop><stop offset="1" stop-color="#7a3d1a" stop-opacity="0"></stop></radialGradient>
<radialGradient id="cv-back"><stop offset="0" stop-color="#7a3c19" stop-opacity="0.6"></stop><stop offset="1" stop-color="#6e3516" stop-opacity="0"></stop></radialGradient>
<linearGradient id="cv-rimst" x1="0" y1="-256" x2="0" y2="-40" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffc480" stop-opacity="0.95"></stop><stop offset="0.45" stop-color="#ffa860" stop-opacity="0.6"></stop><stop offset="0.75" stop-color="#ff9a52" stop-opacity="0.32"></stop><stop offset="1" stop-color="#ff9a52" stop-opacity="0"></stop></linearGradient>
<filter id="cv-dof1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.3"></feGaussianBlur></filter>
<linearGradient id="cv-flow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c0a03" stop-opacity="0.3"></stop><stop offset="0.55" stop-color="#2a1206" stop-opacity="0.14"></stop><stop offset="1" stop-color="#2a1206" stop-opacity="0"></stop></linearGradient>
<filter id="cv-dof" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3.2"></feGaussianBlur></filter>
<filter id="cv-rim" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="7"></feGaussianBlur></filter>
<radialGradient id="cv-vig" cx="880" cy="360" r="1000" gradientUnits="userSpaceOnUse"><stop offset="0.42" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.9"></stop></radialGradient>
<linearGradient id="cv-floor" x1="0" y1="430" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#0d0603" stop-opacity="0.15"></stop><stop offset="0.2" stop-color="#0d0603" stop-opacity="0.86"></stop><stop offset="1" stop-color="#040201"></stop></linearGradient>
<linearGradient id="cv-skin" x1="0" y1="-256" x2="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#3a1f10"></stop><stop offset="0.3" stop-color="#170b05"></stop><stop offset="1" stop-color="#050201"></stop></linearGradient>
</defs>'''
    b += '<rect width="1600" height="700" fill="url(#cv-light)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#cv-rock)" style="mix-blend-mode: multiply"></rect>'
    b += ('<g filter="url(#cv-b60)" fill="#000">'
          '<ellipse cx="200" cy="230" rx="320" ry="190" opacity="0.6"></ellipse>'
          '<ellipse cx="1500" cy="170" rx="280" ry="220" opacity="0.55"></ellipse>'
          '<ellipse cx="620" cy="70" rx="460" ry="80" opacity="0.5"></ellipse>'
          '<ellipse cx="1260" cy="310" rx="140" ry="60" opacity="0.22"></ellipse>'
          '<ellipse cx="420" cy="360" rx="160" ry="50" opacity="0.2"></ellipse></g>')
    for (x0, y0, x1, y1, c) in [(140, 150, 760, 120, -30), (980, 110, 1540, 160, 25), (260, 300, 700, 330, 20), (1120, 250, 1500, 230, -15)]:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 + c
        b += (f'<path d="M {x0},{y0} Q {mx},{my} {x1},{y1}" fill="none" stroke="#1a0b04" stroke-opacity="0.55" stroke-width="10" filter="url(#cv-b6)"></path>'
              f'<path d="M {x0},{y0 + 9} Q {mx},{my + 9} {x1},{y1 + 9}" fill="none" stroke="#ffc690" stroke-opacity="0.16" stroke-width="5" filter="url(#cv-b6)"></path>')
    b += ('<polygon points="-80,-40 360,-40 1000,760 380,760" fill="#c9dbec" opacity="0.10" filter="url(#cv-b30)" style="mix-blend-mode: screen"></polygon>'
          '<polygon points="40,-40 200,-40 700,760 470,760" fill="#dce8f3" opacity="0.07" filter="url(#cv-b30)" style="mix-blend-mode: screen"></polygon>')
    cracks = ''
    def crack(x, y, ang, n, w):
        nonlocal cracks
        pts = [(x, y)]
        for k in range(n):
            ang += rnd.uniform(-0.55, 0.55)
            st = rnd.uniform(7, 16)
            x += math.cos(ang) * st; y += math.sin(ang) * st
            pts.append((x, y))
            if rnd.random() < 0.18 and n > 6:
                crack(x, y, ang + rnd.choice([-1, 1]) * rnd.uniform(0.6, 1.2), int(n * 0.4), w * 0.6)
        d_ = 'M ' + ' L '.join(f'{f(px)},{f(py)}' for px, py in pts)
        cracks += (f'<path d="{d_}" fill="none" stroke="#ffbd80" stroke-opacity="0.2" stroke-width="{f(w * 0.8)}" transform="translate(0.9 1.6)" stroke-linejoin="round"></path>'
                   f'<path d="{d_}" fill="none" stroke="#180903" stroke-opacity="0.62" stroke-width="{f(w)}" stroke-linejoin="round"></path>')
    for (cx0, cy0, a0, n0) in [(330, 210, 1.2, 16), (560, 300, 0.4, 14), (860, 190, 1.7, 12), (1080, 330, -0.3, 13), (1330, 220, 1.4, 15), (1480, 330, 2.6, 10), (700, 400, -0.1, 9)]:
        crack(cx0, cy0, a0, n0, 1.8)
    b += f'<g filter="url(#cv-b07)">{cracks}</g>'
    flow = ''
    # mineral stains: clusters of thin wavy rivulets running down from the ceiling
    for fx in (250, 470, 780, 1010, 1290, 1420):
        for k in range(rnd.randint(3, 5)):
            x = fx + rnd.uniform(-22, 22); y = rnd.uniform(40, 70); L = rnd.uniform(90, 300)
            pts = [f'{f(x)},{f(y)}']
            steps = 9
            for _ in range(steps):
                y += L / steps; x += rnd.uniform(-5, 5)
                pts.append(f'{f(x)},{f(y)}')
            flow += (f'<polyline points="{" ".join(pts)}" fill="none" stroke="url(#cv-flow)" stroke-width="{f(rnd.uniform(2, 6))}" '
                     f'stroke-linecap="round" stroke-linejoin="round"></polyline>')
    b += f'<g filter="url(#cv-b2)" style="mix-blend-mode: multiply">{flow}</g>'
    # ceiling: an irregular rock mass with a few rounded stalactites
    pts = []
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    stal = {int(rnd.uniform(5, 15)), int(rnd.uniform(25, 35)), int(rnd.uniform(45, 52)), int(rnd.uniform(60, 70)), int(rnd.uniform(74, 80))}
    for k in range(0, 82):
        x = -10 + k * 20
        t = x / 1600
        base_y = 60 + 90 * (1 - math.sin(math.pi * min(max(t, 0), 1))) ** 1.6 + 30 * math.sin(t * 7 + ph[0])
        y = base_y + 9 * math.sin(t * 31 + ph[1]) + 4 * math.sin(t * 73 + ph[2]) + rnd.uniform(-3, 3)
        if k in stal:
            L = rnd.uniform(26, 60)
            pts.append(f'C {f(x - 6)},{f(y)} {f(x - 3)},{f(y + L * 0.7)} {f(x + 1)},{f(y + L)} C {f(x + 5)},{f(y + L * 0.7)} {f(x + 8)},{f(y)} {f(x + 14)},{f(y)}')
        else:
            pts.append(f'L {f(x)},{f(y)}')
    ceil = 'M -10,-10 L -10,240 ' + ' '.join(pts) + ' L 1610,-10 Z'
    b += f'<path d="{ceil}" fill="#d98a4c" opacity="0.22" transform="translate(0 12)" filter="url(#cv-b30)"></path>'
    b += f'<path d="{ceil}" fill="#090402" filter="url(#cv-b2)"></path>'
    tops = []
    x = -20
    while x < 1640:
        w = rnd.uniform(70, 150); h = 438 + rnd.uniform(-7, 7)
        tops.append(f'L {f(x)},{f(h)} L {f(x + w)},{f(h + rnd.uniform(-3, 3))}')
        x += w
    b += f'<path d="M -20,700 {" ".join(tops)} L 1640,700 Z" fill="url(#cv-floor)" filter="url(#cv-b6)"></path>'
    stones = ''
    for _ in range(26):
        sy = rnd.uniform(452, 600)
        stones += pebble(rnd, rnd.uniform(-20, 1620), sy, rnd.uniform(3, 11) * (0.6 + (sy - 450) / 260))
    b += f'<g filter="url(#cv-b07)">{stones}</g>'
    b += '<rect width="1600" height="700" fill="url(#cv-vig)"></rect>'
    xs = [690, 955, 1215, 1478]
    scs = [0.95, 1.08, 0.98, 1.14]
    rots = [-3, 2, -1.5, 3.5]
    ws = [124, 128, 118, 132]; hs = [1.0, 1.04, 0.97, 1.06]
    parts = []
    for i, (x, sc, r) in enumerate(zip(xs, scs, rots)):
        torso, headd = bust_parts(rnd, ws[i], hs[i])
        parts.append((torso, headd))
        shape = torso if i == 2 else torso + ' ' + headd     # prisoner 2's head lives in an animated layer
        sh = (max(-2.2, min(2.2, -(960 - x) / 150)), 4)
        b += (f'<g transform="translate({x} 748) scale({sc}) rotate({r})">'
              f'<path d="{shape}" fill="#ff9a52" opacity="0.2" transform="translate(0 -6)" filter="url(#cv-rim)"></path>'
              f'<g filter="url(#cv-dof1)"><path d="{shape}" fill="url(#cv-skin)"></path>'
              + figure_detail(rnd, f'cvp{i}', torso, headd, with_head=(i != 2), shift=sh) + collar() + '</g></g>')
    # the chain that runs from neck to neck, and on out of frame on both sides
    necks = [((x - 27 * sc, 748 - 130 * sc), (x + 27 * sc, 748 - 130 * sc)) for x, sc in zip(xs, scs)]
    ch = chain((440, 720), necks[0][0], 40)
    for k in range(3):
        ch += chain(necks[k][1], necks[k + 1][0], 64 + 10 * k)
    ch += chain(necks[3][1], (1640, 690), 40)
    b += f'<g filter="url(#cv-dof1)">{ch}</g>'
    b += grain_rect()

    flick = ('<defs><radialGradient id="cv-glow" cx="960" cy="380" r="640" gradientUnits="userSpaceOnUse" '
             'gradientTransform="translate(960 380) scale(1.5 0.9) translate(-960 -380)">'
             '<stop offset="0" stop-color="#ffb46e" stop-opacity="0.5"></stop><stop offset="0.5" stop-color="#d86a2c" stop-opacity="0.18"></stop>'
             '<stop offset="1" stop-color="#000" stop-opacity="0"></stop></radialGradient></defs>'
             '<rect width="1600" height="700" fill="url(#cv-glow)" style="mix-blend-mode: screen; animation: hx-flame 6.9s linear infinite"></rect>'
             '<defs><radialGradient id="cv-smoke"><stop offset="0" stop-color="#1c0e06" stop-opacity="0.42"></stop><stop offset="1" stop-color="#1c0e06" stop-opacity="0"></stop></radialGradient></defs>'
             + ''.join(f'<g style="animation: hx-proc {p}s linear {dl}s infinite"><ellipse cx="0" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#cv-smoke)"></ellipse></g>'
                       for (p, dl, y, rx, ry) in [(170, -20, 120, 300, 46), (210, -110, 170, 240, 34), (190, -160, 96, 360, 54), (230, -60, 210, 200, 30)]))

    objs = [(STATUE, 1.75), (HORSE, 1.7), (BIRD, 1.6), (AMPHORA, 1.75), (DOG, 1.6), (EAGLE, 1.9), (TREE, 1.6)]
    period = 110
    # one filter pass per object: a crisp umbra and a wide offset penumbra merged
    proc = ('<defs><filter id="cv-sh" x="-30%" y="-30%" width="170%" height="160%" color-interpolation-filters="sRGB">'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="5.2" result="a"></feGaussianBlur>'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="15.5" result="b"></feGaussianBlur>'
            '<feOffset in="b" dx="18" dy="0" result="bo"></feOffset>'
            '<feColorMatrix in="a" type="matrix" values="0 0 0 0 0.090 0 0 0 0 0.039 0 0 0 0 0.016 0 0 0 0.78 0" result="ac"></feColorMatrix>'
            '<feColorMatrix in="bo" type="matrix" values="0 0 0 0 0.102 0 0 0 0 0.047 0 0 0 0 0.020 0 0 0 0.32 0" result="bc"></feColorMatrix>'
            '<feMerge><feMergeNode in="bc"></feMergeNode><feMergeNode in="ac"></feMergeNode></feMerge></filter></defs>'
            '<g style="animation: hx-flick 3.3s ease-in-out infinite reverse">')
    for i, (d, sc) in enumerate(objs):
        extra = {2: 'animation: hx-wy 5.5s ease-in-out infinite', 4: 'animation: hx-trot 0.55s ease-in-out infinite'}.get(i, '')
        proc += (f'<g style="animation: hx-proc {period}s linear {{{{hero.d{i}}}}}s infinite"><g style="{extra}">'
                 f'<g style="transform-box: fill-box; transform-origin: 50% 100%; animation: hx-sway 3.3s ease-in-out {f(-i * 0.7)}s infinite">'
                 f'<g transform="translate(0 440)" filter="url(#cv-sh)"><g transform="scale({sc})"><path d="{d}"></path><rect x="-2" y="0" width="4" height="30"></rect></g></g>'
                 f'</g></g></g>')
    proc += '</g>'

    em = ''
    for i in range(14):
        x = rnd.uniform(380, 1500); y = rnd.uniform(560, 700); r = rnd.uniform(1.1, 2.3)
        dur = rnd.uniform(9, 16); dl = -rnd.uniform(0, dur)
        em += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="#ffc98e" '
               f'style="animation: hx-rise {f(dur)}s ease-out {f(dl)}s infinite"></circle>')
    for i in range(12):
        t = rnd.uniform(0.05, 0.8); x = 120 + t * 640 + rnd.uniform(-70, 70); y = t * 640 + rnd.uniform(-40, 40)
        dur = rnd.uniform(14, 26); dl = -rnd.uniform(0, dur)
        em += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(0.8, 1.5))}" fill="#e9f0f6" fill-opacity="0.5" '
               f'style="animation: hx-float {f(dur)}s ease-in-out {f(dl)}s infinite"></circle>')

    holes = {f'd{i}': -(period / len(objs)) * i for i in range(len(objs))}
    hd = parts[2][1]
    face = ('M -38,-210 C -46,-206 -50,-200 -50,-194 C -51,-188 -54,-182 -59,-176 C -56,-173 -52,-172 -50,-171 '
            'C -52,-168 -51,-165 -48,-163 C -50,-160 -50,-156 -47,-152 C -42,-148 -36,-148 -32,-150 Z')
    face_edge = ('M -46,-206 C -50,-200 -50,-194 -51,-189 C -52,-184 -55,-180 -59,-176 C -56,-173 -52,-172 -50,-171 '
                 'C -52,-168 -51,-165 -48,-163 C -50,-160 -50,-156 -47,-152')
    pr = ('<defs><filter id="cv-l-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"></feGaussianBlur></filter>'
          '<filter id="cv-l-b6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"></feGaussianBlur></filter>'
          '<filter id="cv-l-dof" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.3"></feGaussianBlur></filter>'
          '<linearGradient id="cv-l-skin" x1="0" y1="-256" x2="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#3a1f10"></stop><stop offset="0.3" stop-color="#170b05"></stop><stop offset="1" stop-color="#050201"></stop></linearGradient>'
          '<linearGradient id="cv-l-rim" x1="0" y1="-256" x2="0" y2="-50" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffc480" stop-opacity="0.8"></stop><stop offset="0.5" stop-color="#ffa860" stop-opacity="0.7"></stop><stop offset="0.72" stop-color="#ff9a52" stop-opacity="0.45"></stop><stop offset="1" stop-color="#ff9a52" stop-opacity="0"></stop></linearGradient>'
          '<radialGradient id="cv-l-headlit"><stop offset="0" stop-color="#7a3d1a" stop-opacity="0.55"></stop><stop offset="1" stop-color="#7a3d1a" stop-opacity="0"></stop></radialGradient>'
          f'<clipPath id="cvl2-ch"><path d="{hd}"></path></clipPath></defs>'
          '<g transform="translate(1215 748) scale(0.98) rotate(-1.5)">'
          '<g style="transform-origin: 0px -126px; animation: hx-turn 24s ease-in-out -6s infinite">'
          f'<path d="{hd}" fill="#ff9a52" opacity="0.2" transform="translate(0 -6)" filter="url(#cv-l-b6)"></path>'
          f'<g filter="url(#cv-l-dof)"><path d="{hd}" fill="url(#cv-l-skin)"></path>'
          + head_detail(rnd, 'cvl2', hd, blur='cv-l-b6', rim='cv-l-rim', skin='cv-l-skin', back='cv-l-headlit', shift=(1.7, 4)) +
          f'<g transform="translate(0 -136) scale({hs[2]}) translate(0 136)" style="animation: hx-face 24s ease-in-out -6s infinite">'
          f'<path d="{face}" fill="#120804"></path><path d="{face_edge}" fill="none" stroke="#ffb070" stroke-opacity="0.75" stroke-width="1.8"></path></g>'
          '</g></g></g>')
    return dict(base=b, layers=[flick, proc, em, pr], holes=holes, period=period, n=len(objs), bg='#110704')
