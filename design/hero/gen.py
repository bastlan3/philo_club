"""Hero scenes: a pre-rendered static base (SVG -> WebP) plus light animated SVG layers."""
import random, math, sys, json

VB = 'viewBox="0 0 1600 700" preserveAspectRatio="xMidYMid slice"'


def svg(inner, extra=''):
    return (f'<svg {VB} aria-hidden="true" style="position: absolute; inset: 0; width: 100%; height: 100%; display: block;{extra}">'
            f'{inner}</svg>')


def f(x):
    return f'{x:.1f}'.rstrip('0').rstrip('.')


KEYFRAMES = """@keyframes hx-fade{from{opacity:0}to{opacity:1}}
@keyframes hx-flick{0%,100%{opacity:.5}9%{opacity:.78}21%{opacity:.58}34%{opacity:.9}47%{opacity:.6}61%{opacity:.84}74%{opacity:.55}88%{opacity:.75}}
@keyframes hx-sway{0%,100%{transform:skewX(-1.5deg) scaleY(1)}33%{transform:skewX(1deg) scaleY(1.02)}66%{transform:skewX(2deg) scaleY(.99)}}
@keyframes hx-proc{from{transform:translateX(-420px)}to{transform:translateX(1900px)}}
@keyframes hx-flow{from{transform:translateX(-1600px)}to{transform:translateX(0)}}
@keyframes hx-rise{0%{transform:translate(0,0);opacity:0}12%{opacity:.9}100%{transform:translate(40px,-320px);opacity:0}}
@keyframes hx-float{0%,100%{transform:translate(0,0)}50%{transform:translate(26px,-18px)}}
@keyframes hx-tw{0%,100%{opacity:.15}50%{opacity:.95}}
@keyframes hx-ring{from{transform:scale(.04);opacity:.75}to{transform:scale(1);opacity:0}}
@keyframes hx-flap{0%,100%{transform:scaleY(1)}50%{transform:scaleY(-.5)}}
@keyframes hx-bob{0%,100%{transform:translate(0,0)}50%{transform:translate(46px,-24px)}}
@keyframes hx-red{0%,28%{opacity:0}48%,80%{opacity:1}100%{opacity:0}}
@keyframes hx-dash{to{stroke-dashoffset:-1000}}
@keyframes hx-drift{0%,100%{transform:translateX(-50px)}50%{transform:translateX(50px)}}
@keyframes hx-wx{0%,100%{transform:translateX(-190px)}50%{transform:translateX(170px)}}@keyframes hx-wy{0%,100%{transform:translateY(-46px)}50%{transform:translateY(38px)}}
@keyframes hx-wing{0%,100%{transform:scale(1,1)}45%{transform:scale(.84,-.42)}}@keyframes hx-breathe{0%,100%{opacity:.35}50%{opacity:1}}
@keyframes hx-hover{0%,100%{transform:translateY(-5px)}50%{transform:translateY(6px)}}@keyframes hx-bubble{0%{transform:translateY(0);opacity:0}10%{opacity:.9}100%{transform:translateY(-320px);opacity:0}}
@keyframes hx-scan{from{transform:translateY(0)}to{transform:translateY(90px)}}@keyframes hx-wave{from{transform:translateX(0)}to{transform:translateX(-60px)}}
@media (prefers-reduced-motion: reduce){.phx *{animation:none !important}}"""

GRAIN = ('<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.85" '
         'numOctaves="2" seed="3"></feTurbulence><feColorMatrix values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 0.10"></feColorMatrix></filter>')


def grain_rect():
    return '<rect width="1600" height="700" fill="#fff" filter="url(#grain)" style="mix-blend-mode: overlay"></rect>'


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
TREE = ('M -4,0 L -4,-60 C -24,-62 -40,-74 -42,-92 C -56,-96 -62,-112 -54,-126 C -62,-142 -50,-160 -32,-160 '
        'C -28,-176 -10,-184 4,-178 C 18,-188 40,-180 42,-162 C 60,-158 66,-140 56,-128 C 64,-114 56,-96 40,-94 '
        'C 36,-76 20,-64 4,-62 L 4,0 Z')


def cave(rnd):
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
    b += '<rect width="1600" height="700" fill="url(#cv-vig)"></rect>'
    xs = [690, 955, 1215, 1478]
    scs = [0.95, 1.08, 0.98, 1.14]
    rots = [-3, 2, -1.5, 3.5]
    for i, (x, s, r) in enumerate(zip(xs, scs, rots)):
        d = BUSTS[i]
        b += (f'<g transform="translate({x} 748) scale({s}) rotate({r})">'
              f'<path d="{d}" fill="#ff9a52" opacity="0.3" transform="translate(0 -9)" filter="url(#cv-rim)"></path>'
              f'<path d="{d}" fill="url(#cv-skin)" filter="url(#cv-dof)"></path></g>')
    b += grain_rect()

    flick = ('<defs><radialGradient id="cv-glow" cx="960" cy="380" r="640" gradientUnits="userSpaceOnUse" '
             'gradientTransform="translate(960 380) scale(1.5 0.9) translate(-960 -380)">'
             '<stop offset="0" stop-color="#ffb46e" stop-opacity="0.5"></stop><stop offset="0.5" stop-color="#d86a2c" stop-opacity="0.18"></stop>'
             '<stop offset="1" stop-color="#000" stop-opacity="0"></stop></radialGradient></defs>'
             '<rect width="1600" height="700" fill="url(#cv-glow)" style="mix-blend-mode: screen; animation: hx-flick 3.3s ease-in-out infinite"></rect>')

    objs = [(STATUE, 1.75), (HORSE, 1.7), (AMPHORA, 1.75), (EAGLE, 1.9), (TREE, 1.6)]
    period = 110
    proc = ('<defs><filter id="cv-sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"></feGaussianBlur></filter>'
            '<filter id="cv-sh2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"></feGaussianBlur></filter></defs>'
            '<g style="animation: hx-flick 3.3s ease-in-out infinite reverse">')
    for i, (d, sc) in enumerate(objs):
        proc += (f'<g style="animation: hx-proc {period}s linear {{{{hero.d{i}}}}}s infinite">'
                 f'<g style="transform-box: fill-box; transform-origin: 50% 100%; animation: hx-sway 3.3s ease-in-out {f(-i * 0.7)}s infinite">'
                 f'<g transform="translate(18 440) scale({sc})" fill="#1a0c05" fill-opacity="0.32" filter="url(#cv-sh2)"><path d="{d}"></path><rect x="-2" y="0" width="4" height="30"></rect></g>'
                 f'<g transform="translate(0 440) scale({sc})" fill="#170a04" fill-opacity="0.78" filter="url(#cv-sh)"><path d="{d}"></path><rect x="-2" y="0" width="4" height="30"></rect></g>'
                 f'</g></g>')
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
    return dict(base=b, layers=[flick, proc, em], holes=holes, period=period, n=len(objs), bg='#110704')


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


WADER = ('M -1,-154 C 7,-155 11.5,-149 12,-141 C 12.5,-135 10.5,-130 7.5,-127 L 8,-121 '
         'C 14,-119 24,-117 30,-114 C 35,-112 37,-106 36,-98 L 37,-84 C 38,-78 40,-74 43,-73 L 46,-73 L 46,-65 '
         'L 41,-64 C 37,-65 34,-70 32,-76 L 30,-86 L 27,-96 C 26,-84 25,-74 24,-66 C 26,-50 27,-34 25,0 L -25,0 '
         'C -27,-34 -27,-50 -24,-66 C -25,-78 -26,-90 -27,-100 C -28,-108 -29.5,-112 -30,-114 '
         'C -24,-117 -14,-119 -8,-121 L -8.5,-127 C -12,-130 -14.5,-135 -14,-141 C -13.5,-149 -9,-154 -1,-154 Z '
         'M -36,-100 C -40,-84 -44,-62 -43,-40 C -42.5,-31 -40,-27 -37,-29 C -36,-40 -35,-52 -33.5,-60 Z '
         'M -30,-114 C -35,-112 -38,-106 -37.5,-98 L -37,-70 C -37,-62 -35.5,-56 -33,-54 C -31,-53 -29.5,-55 -30,-60 '
         'L -30.5,-96 C -30.5,-102 -29.5,-108 -28,-112 Z '
         'M 43.5,-186 L 46.5,-186 L 47.5,12 L 44.5,12 Z')


def river(rnd):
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
    mid = ridge(rnd, -20, 1620, H - 16, 16, 9, 13, (SX, 12, 260))
    b += f'<polygon points="-20,{H + 2} {" ".join(mid)} 1620,{H + 2}" fill="#63566a" filter="url(#rv-b1)"></polygon>'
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
    b += (f'<g transform="translate({FX} {FY}) scale({FS} {-FS * 0.85})" opacity="0.5" filter="url(#rv-wave)"><path d="{WADER}" fill="#141722"></path></g>'
          f'<g transform="translate({FX} {FY}) scale({FS})">'
          f'<path d="{WADER}" fill="#f4c690" opacity="0.18" filter="url(#rv-b4)"></path>'
          f'<path d="{WADER}" fill="#ffd9a6" opacity="0.8" transform="translate(-2.2 -2.4)" filter="url(#rv-b1)"></path>'
          f'<path d="{WADER}" fill="#12151d"></path></g>')
    b += f'<ellipse cx="{FX + 2}" cy="{FY + 1}" rx="34" ry="3" fill="#f8dcae" opacity="0.5" filter="url(#rv-b1)"></ellipse>'
    # near banks and reeds
    b += '<path d="M -20,500 C 120,508 250,556 360,606 C 432,640 474,676 504,720 L -20,720 Z" fill="#0e1017"></path>'
    b += '<path d="M 1640,574 C 1574,580 1520,610 1486,646 C 1470,666 1462,690 1460,720 L 1640,720 Z" fill="#0e1017"></path>'
    reeds = ''
    for _ in range(130):
        t = rnd.uniform(0, 1)
        if rnd.random() < 0.75:
            x = -20 + t * 500; y = 500 + (t ** 1.6) * 214
        else:
            x = 1470 + t * 170; y = 650 - t * 76
        h = rnd.uniform(36, 150) * (1.2 if x < 220 else 1)
        lean = rnd.uniform(-20, 32)
        w = rnd.uniform(1.3, 3)
        reeds += (f'<path d="M {f(x)},{f(y + 4)} Q {f(x + lean * 0.25)},{f(y - h * 0.6)} {f(x + lean)},{f(y - h)} '
                  f'Q {f(x + lean * 0.25 + w)},{f(y - h * 0.6)} {f(x + w * 2)},{f(y + 4)} Z" fill="#0c0e14"></path>')
        if rnd.random() < 0.1:
            cx, cy = x + lean * 0.92, y - h * 0.92
            reeds += f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="2.6" ry="11" transform="rotate({f(lean * 0.5)} {f(cx)} {f(cy)})" fill="#0c0e14"></ellipse>'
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
    return dict(base=b, layers=[mask + '<g mask="url(#rv-rm)">' + flow + spark + rings + '</g>', mist + birds], holes={}, bg='#46506c')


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


def bat(rnd):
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
    b += '<rect width="1600" height="700" fill="url(#bt-glow)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#bt-cl1)" mask="url(#bt-mcl)"></rect>'
    b += '<g mask="url(#bt-mnear)"><rect width="1600" height="700" fill="#fff" filter="url(#bt-cl2)" mask="url(#bt-mcl)" opacity="0.7"></rect></g>'
    # the moon
    b += (f'<circle cx="{MX}" cy="{MY}" r="{MR + 10}" fill="#dfe8f7" opacity="0.35" filter="url(#bt-b24)"></circle>'
          f'<circle cx="{MX}" cy="{MY}" r="{MR}" fill="#f2efe6"></circle>'
          f'<g clip-path="url(#bt-mclip)"><rect x="{MX - MR}" y="{MY - MR}" width="{2 * MR}" height="{2 * MR}" fill="#fff" filter="url(#bt-maria)" opacity="0.75"></rect>'
          f'<circle cx="{MX}" cy="{MY}" r="{MR}" fill="url(#bt-moon)"></circle></g>')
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
    return dict(base=b, layers=[tw + moth, batg], holes={}, bg='#0b1426')


# ------------------------------------------------------------------ Mary's room (a grey interior; only the apple can turn red)
MARY_HAIR = ('M 3,-192 C 12,-192 18,-185 18,-175 C 18,-166 15,-160 10,-157 L -4,-157 C -10,-160 -13,-166 -13,-175 '
             'C -13,-185 -6,-192 3,-192 Z M 1,-204 C 6,-204 9,-200 9,-196 C 9,-191 6,-188 1,-188 C -4,-188 -7,-191 -7,-196 '
             'C -7,-200 -4,-204 1,-204 Z')
MARY_NAPE = 'M -4,-160 L 10,-160 L 11,-144 L -5,-144 Z'
MARY_DRESS = ('M -38,-132 C -28,-143 -12,-146 2,-146 C 16,-146 32,-143 42,-132 C 48,-124 50,-108 50,-94 '
              'C 51,-84 53,-76 52,-68 C 50,-62 46,-60 42,-62 C 38,-50 36,-38 38,-26 C 46,-12 58,0 66,10 '
              'C 72,40 76,70 80,92 L -76,92 C -72,70 -68,40 -62,10 C -54,0 -42,-12 -34,-26 C -32,-38 -34,-50 -38,-62 '
              'C -42,-60 -46,-62 -48,-68 C -49,-76 -47,-84 -46,-94 C -46,-108 -44,-124 -38,-132 Z')
MARY_CREASE = 'M 40,-120 C 40,-100 41,-82 44,-66 M -36,-120 C -36,-100 -37,-82 -40,-66 M 2,-140 C 3,-110 2,-70 1,-30'
CHAIR = ('M -54,-92 C -20,-98 24,-98 58,-92 L 58,-85 C 24,-91 -20,-91 -54,-85 Z '
         'M -53,-88 L -47,-88 L -46,0 L -52,0 Z M 51,-88 L 57,-88 L 56,0 L 50,0 Z')


def mary(rnd):
    FL = 540            # wall / floor junction
    VX, VY = 800, 250   # vanishing point
    WX0, WY0, WX1, WY1 = 1110, 90, 1362, 396   # glass
    MXp, MYp = 1072, 522  # Mary's seat
    AX, AY = 1322, 437    # apple
    d = '<defs>' + GRAIN
    d += ('<linearGradient id="mr-wall" x1="0" y1="0" x2="1600" y2="0" gradientUnits="userSpaceOnUse">'
          '<stop offset="0" stop-color="#5f5f5d"></stop><stop offset="0.45" stop-color="#7c7c79"></stop><stop offset="0.74" stop-color="#9c9c99"></stop><stop offset="1" stop-color="#858582"></stop></linearGradient>'
          '<linearGradient id="mr-wallv" x1="0" y1="0" x2="0" y2="540" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#000" stop-opacity="0.35"></stop><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.12"></stop></linearGradient>'
          '<filter id="mr-plaster" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.02" numOctaves="5" seed="6"></feTurbulence>'
          '<feDiffuseLighting surfaceScale="2.2" lighting-color="#fff"><feDistantLight azimuth="10" elevation="55"></feDistantLight></feDiffuseLighting>'
          '<feComponentTransfer><feFuncR type="linear" slope="0.3" intercept="0.72"></feFuncR><feFuncG type="linear" slope="0.3" intercept="0.72"></feFuncG><feFuncB type="linear" slope="0.3" intercept="0.72"></feFuncB></feComponentTransfer></filter>'
          '<linearGradient id="mr-floor" x1="0" y1="540" x2="0" y2="700" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#545452"></stop><stop offset="1" stop-color="#2b2b2a"></stop></linearGradient>'
          f'<linearGradient id="mr-sky" x1="0" y1="{WY0}" x2="0" y2="{WY1}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#f4f4f2"></stop><stop offset="1" stop-color="#dededb"></stop></linearGradient>'
          '<filter id="mr-trees" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.02 0.03" numOctaves="4" seed="14"></feTurbulence>'
          '<feColorMatrix values="0 0 0 0 0.55  0 0 0 0 0.55  0 0 0 0 0.54  3 0 0 0 -1.25"></feColorMatrix><feGaussianBlur stdDeviation="2.5"></feGaussianBlur></filter>'
          f'<linearGradient id="mr-treem" x1="0" y1="{WY0}" x2="0" y2="{WY1}" gradientUnits="userSpaceOnUse"><stop offset="0.35" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.75" stop-color="#fff"></stop></linearGradient>'
          f'<mask id="mr-tm" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}" fill="url(#mr-treem)"></rect></mask>'
          '<filter id="mr-b1" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.2"></feGaussianBlur></filter>'
          '<filter id="mr-b3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"></feGaussianBlur></filter>'
          '<filter id="mr-b8" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="8"></feGaussianBlur></filter>'
          '<filter id="mr-b28" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="28"></feGaussianBlur></filter>'
          '<radialGradient id="mr-vig" cx="1000" cy="330" r="1000" gradientUnits="userSpaceOnUse"><stop offset="0.45" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.62"></stop></radialGradient>'
          f'<radialGradient id="mr-apple" cx="{AX + 6}" cy="{AY - 6}" r="19" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#b4b4b1"></stop><stop offset="0.55" stop-color="#7a7a77"></stop><stop offset="1" stop-color="#3a3a38"></stop></radialGradient>'
          '</defs>')
    b = d
    # wall, plaster, light from the window
    b += f'<rect width="1600" height="{FL}" fill="url(#mr-wall)"></rect>'
    b += f'<rect width="1600" height="{FL}" fill="#fff" filter="url(#mr-plaster)" style="mix-blend-mode: multiply"></rect>'
    b += f'<rect width="1600" height="{FL}" fill="url(#mr-wallv)"></rect>'
    b += f'<ellipse cx="{(WX0 + WX1) / 2}" cy="300" rx="420" ry="300" fill="#fff" opacity="0.16" filter="url(#mr-b28)"></ellipse>'

    def panel(x0, y0, x1, y1, k=1.0):
        return (f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="#2f2f2e" stroke-opacity="{0.45 * k:.2f}" stroke-width="2.4" transform="translate(1.6 1.6)"></rect>'
                f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="#d6d6d3" stroke-opacity="{0.4 * k:.2f}" stroke-width="1.6"></rect>')
    # dado rail, wainscot, upper panels, skirting
    b += '<rect x="0" y="396" width="1600" height="5" fill="#bdbdba" opacity="0.6"></rect><rect x="0" y="401" width="1600" height="3" fill="#2c2c2b" opacity="0.5"></rect>'
    for x0 in range(-30, 1600, 196):
        b += panel(x0 + 18, 424, x0 + 178, 506)
    for (x0, x1) in [(30, 300), (600, 1040), (1446, 1700)]:
        b += panel(x0, 64, x1, 368, 0.8)
    b += f'<rect x="0" y="{FL - 22}" width="1600" height="22" fill="#3f3f3d"></rect><rect x="0" y="{FL - 22}" width="1600" height="2" fill="#a9a9a6" opacity="0.5"></rect>'
    # door, left
    b += ('<rect x="326" y="98" width="250" height="420" fill="#b2b2af" opacity="0.55"></rect>'
          '<rect x="342" y="114" width="218" height="404" fill="#8d8d8a"></rect>'
          '<rect x="342" y="114" width="218" height="404" fill="none" stroke="#2d2d2c" stroke-opacity="0.5" stroke-width="3"></rect>')
    for (y0, y1) in [(140, 300), (330, 492)]:
        for (x0, x1) in [(364, 442), (460, 538)]:
            b += panel(x0, y0, x1, y1, 1.2)
    b += '<circle cx="540" cy="318" r="5" fill="#cfcfcc"></circle><circle cx="541" cy="319" r="5" fill="#2c2c2b" opacity="0.5" filter="url(#mr-b1)"></circle>'
    # window: architrave, right reveal, glass with garden, sash bars, sill
    b += f'<rect x="{WX0 - 26}" y="{WY0 - 24}" width="{WX1 - WX0 + 52}" height="{WY1 - WY0 + 34}" fill="#b9b9b6" opacity="0.55"></rect>'
    b += f'<rect x="{WX0 - 12}" y="{WY0 - 10}" width="{WX1 - WX0 + 24}" height="{WY1 - WY0 + 12}" fill="#3a3a38"></rect>'
    b += f'<rect x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}" fill="url(#mr-sky)"></rect>'
    b += f'<rect x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}" fill="#fff" filter="url(#mr-trees)" mask="url(#mr-tm)"></rect>'
    b += f'<polygon points="{WX1 - 22},{WY0} {WX1},{WY0 - 8} {WX1},{WY1 + 4} {WX1 - 22},{WY1}" fill="#c9c9c6"></polygon>'
    mx = (WX0 + WX1 - 22) / 2
    bars = (f'<rect x="{WX0}" y="{WY0}" width="{WX1 - 22 - WX0}" height="{WY1 - WY0}" fill="none" stroke="#3c3c3a" stroke-width="7"></rect>'
            f'<rect x="{mx - 4}" y="{WY0}" width="8" height="{WY1 - WY0}" fill="#3c3c3a"></rect>')
    for k in (1, 2):
        y = WY0 + (WY1 - WY0) * k / 3
        bars += f'<rect x="{WX0}" y="{f(y - 3)}" width="{WX1 - 22 - WX0}" height="6" fill="#3c3c3a"></rect>'
    b += f'<g filter="url(#mr-b1)">{bars}</g>'
    b += f'<rect x="{WX0}" y="{WY0}" width="{WX1 - WX0}" height="{WY1 - WY0}" fill="#fff" opacity="0.32" filter="url(#mr-b8)"></rect>'
    b += f'<rect x="{WX0 - 30}" y="{WY1 + 2}" width="{WX1 - WX0 + 60}" height="10" fill="#d2d2cf"></rect><rect x="{WX0 - 30}" y="{WY1 + 12}" width="{WX1 - WX0 + 60}" height="4" fill="#2a2a29" opacity="0.6"></rect>'
    # floor boards in perspective
    b += f'<rect y="{FL}" width="1600" height="{700 - FL}" fill="url(#mr-floor)"></rect>'
    lines = ''
    for i in range(-30, 60):
        x = -500 + i * 46
        t = (700 - VY) / (FL - VY)
        x2 = VX + (x - VX) * t
        lines += f'<line x1="{f(x)}" y1="{FL}" x2="{f(x2)}" y2="700" stroke="#1d1d1c" stroke-opacity="0.45" stroke-width="1.1"></line>'
    b += lines
    # light: shaft through the air, patch with bar shadows on the floor
    patch = '930,560 1170,560 1010,700 690,700'
    b += f'<polygon points="{WX0},{WY0} {WX1},{WY0} 1170,560 1010,700 690,700" fill="#fff" opacity="0.07" filter="url(#mr-b28)"></polygon>'
    b += (f'<g filter="url(#mr-b3)"><polygon points="{patch}" fill="#e9e9e6" opacity="0.4"></polygon>'
          '<line x1="1050" y1="560" x2="850" y2="700" stroke="#2c2c2b" stroke-opacity="0.35" stroke-width="7"></line>'
          '<line x1="900" y1="606" x2="1135" y2="606" stroke="#2c2c2b" stroke-opacity="0.3" stroke-width="6"></line>'
          '<line x1="830" y1="652" x2="1080" y2="652" stroke="#2c2c2b" stroke-opacity="0.3" stroke-width="6"></line></g>')
    b += f'<rect x="0" y="{FL}" width="1600" height="7" fill="#000" opacity="0.25" filter="url(#mr-b3)"></rect>'
    # table
    b += ('<ellipse cx="1290" cy="612" rx="190" ry="14" fill="#000" opacity="0.4" filter="url(#mr-b8)"></ellipse>'
          '<rect x="1172" y="462" width="9" height="148" fill="#1f1f1e"></rect><rect x="1436" y="462" width="9" height="148" fill="#1f1f1e"></rect>'
          '<rect x="1214" y="462" width="7" height="128" fill="#2a2a29"></rect><rect x="1400" y="462" width="7" height="128" fill="#2a2a29"></rect>'
          '<polygon points="1146,452 1474,452 1466,466 1154,466" fill="#272726"></polygon>'
          '<polygon points="1170,444 1450,444 1474,452 1146,452" fill="#5b5b59"></polygon>'
          '<line x1="1146" y1="452" x2="1474" y2="452" stroke="#c9c9c6" stroke-opacity="0.55" stroke-width="1.2"></line>')
    # plate, book, apple (grey)
    b += (f'<ellipse cx="{AX}" cy="{AY + 12}" rx="36" ry="6" fill="#2a2a29" opacity="0.6" filter="url(#mr-b1)"></ellipse>'
          f'<ellipse cx="{AX}" cy="{AY + 10}" rx="34" ry="5.5" fill="#d9d9d6"></ellipse><ellipse cx="{AX}" cy="{AY + 10}" rx="24" ry="3.4" fill="#b9b9b6"></ellipse>'
          '<polygon points="1196,446 1262,446 1268,441 1202,441" fill="#e2e2df"></polygon><polygon points="1196,446 1262,446 1262,449 1196,449" fill="#8a8a87"></polygon>'
          f'<path d="M {AX},{AY - 12} C {AX + 8},{AY - 17} {AX + 17},{AY - 12} {AX + 17},{AY - 2} C {AX + 17},{AY + 9} {AX + 9},{AY + 14} {AX},{AY + 12} '
          f'C {AX - 9},{AY + 14} {AX - 17},{AY + 9} {AX - 17},{AY - 2} C {AX - 17},{AY - 12} {AX - 8},{AY - 17} {AX},{AY - 12} Z" fill="url(#mr-apple)"></path>'
          f'<path d="M {AX},{AY - 12} C {AX + 1},{AY - 18} {AX + 3},{AY - 21} {AX + 5},{AY - 23}" fill="none" stroke="#2a2a29" stroke-width="1.8" stroke-linecap="round"></path>')
    # Mary, from behind, rim-lit from the window
    b += f'<ellipse cx="{MXp - 40}" cy="{MYp + 96}" rx="120" ry="12" fill="#000" opacity="0.45" filter="url(#mr-b8)"></ellipse>'
    b += (f'<g transform="translate({MXp} {MYp})">'
          '<rect x="-50" y="60" width="5" height="34" fill="#1b1b1a"></rect><rect x="50" y="60" width="5" height="34" fill="#1b1b1a"></rect>'
          f'<g filter="url(#mr-b1)" transform="translate(3 -1.5)" fill="#a9a9a6"><path d="{MARY_DRESS}"></path><path d="{MARY_HAIR}"></path></g>'
          f'<path d="{MARY_DRESS}" fill="#181817"></path>'
          f'<path d="{MARY_CREASE}" fill="none" stroke="#3a3a38" stroke-width="1.6" stroke-opacity="0.8" filter="url(#mr-b1)"></path>'
          f'<path d="{CHAIR}" fill="#262625"></path><path d="M -54,-92 C -20,-98 24,-98 58,-92" fill="none" stroke="#9a9a97" stroke-width="1.4" stroke-opacity="0.7"></path>'
          '<line x1="56.5" y1="-86" x2="55.5" y2="0" stroke="#8a8a87" stroke-width="1.2" stroke-opacity="0.6"></line>'
          '<g transform="rotate(6 3 -150)">'
          f'<path d="{MARY_NAPE}" fill="#a3a3a0"></path><path d="M 7,-160 L 11,-144 L 5,-144 Z" fill="#c9c9c6" opacity="0.6"></path>'
          f'<path d="{MARY_HAIR}" fill="#2b2b2a"></path>'
          '<path d="M 11,-188 C 16,-183 18,-176 17,-168" fill="none" stroke="#8a8a87" stroke-width="2" stroke-opacity="0.6" filter="url(#mr-b1)"></path></g>'
          '<path d="M -38,-132 C -28,-143 -12,-146 2,-146 C 16,-146 32,-143 42,-132" fill="none" stroke="#4a4a48" stroke-width="2.4" stroke-opacity="0.7"></path>'
          '</g>')
    b += '<rect width="1600" height="700" fill="url(#mr-vig)"></rect>' + grain_rect() + grain_rect()

    # ---- animated: daylight breathing as clouds pass, dust in the beam, red arriving in the apple
    light = ('<defs><radialGradient id="mr-breath" cx="1080" cy="420" r="560" gradientUnits="userSpaceOnUse">'
             '<stop offset="0" stop-color="#fff" stop-opacity="0.22"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></radialGradient></defs>'
             '<rect width="1600" height="700" fill="url(#mr-breath)" style="mix-blend-mode: soft-light; animation: hx-breathe 17s ease-in-out infinite"></rect>')
    dust = ''
    for _ in range(26):
        t = rnd.uniform(0.05, 0.95)
        x = WX0 + (WX1 - WX0) * rnd.uniform(0, 1) * (1 - t) + (700 + 400 * rnd.uniform(0, 1)) * t
        y = WY0 + (WY1 - WY0) * rnd.uniform(0.3, 1) * (1 - t) + 640 * t
        dur = rnd.uniform(16, 30)
        dust += (f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(0.7, 1.5))}" fill="#fff" fill-opacity="{rnd.uniform(0.3, 0.7):.2f}" '
                 f'style="animation: hx-float {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite"></circle>')
    red = (f'<defs><radialGradient id="mr-red" cx="{AX + 6}" cy="{AY - 7}" r="20" gradientUnits="userSpaceOnUse">'
           '<stop offset="0" stop-color="#e2574a"></stop><stop offset="0.5" stop-color="#b3241b"></stop><stop offset="1" stop-color="#5c0d09"></stop></radialGradient></defs>'
           '<g style="animation: hx-red 18s ease-in-out infinite">'
           f'<ellipse cx="{AX}" cy="{AY + 10}" rx="22" ry="3" fill="#c0392b" fill-opacity="0.25"></ellipse>'
           f'<path d="M {AX},{AY - 12} C {AX + 8},{AY - 17} {AX + 17},{AY - 12} {AX + 17},{AY - 2} C {AX + 17},{AY + 9} {AX + 9},{AY + 14} {AX},{AY + 12} '
           f'C {AX - 9},{AY + 14} {AX - 17},{AY + 9} {AX - 17},{AY - 2} C {AX - 17},{AY - 12} {AX - 8},{AY - 17} {AX},{AY - 12} Z" fill="url(#mr-red)"></path>'
           f'<ellipse cx="{AX + 7}" cy="{AY - 6}" rx="3.2" ry="4.4" fill="#fff" fill-opacity="0.4"></ellipse></g>')
    return dict(base=b, layers=[light + dust, red], holes={}, bg='#5f5f5d')


# ------------------------------------------------------------------ Putnam's brain in a vat
CEREBRUM = ('M -100,10 C -108,-20 -96,-56 -64,-72 C -36,-86 4,-88 36,-78 C 70,-68 98,-44 104,-12 '
            'C 108,8 100,24 86,32 C 76,38 64,38 54,34 C 44,30 30,32 18,36 C 0,42 -30,42 -48,34 '
            'C -60,28 -66,22 -72,24 C -84,28 -96,24 -100,10 Z')
CEREBELLUM = 'M 40,20 C 58,14 86,20 94,34 C 99,48 84,58 62,56 C 47,54 34,40 40,20 Z'
STEM = 'M 24,22 C 34,30 38,48 36,68 L 30,92 L 19,90 C 22,72 20,52 10,32 Z'


def vat(rnd):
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
    return dict(base=b, mid=m, mid_anim='hx-hover 7s ease-in-out infinite', layers=[glass + bub + pulses + mon + led + glow], holes={}, bg='#0b1a1d')


SCENES = {'cave': cave, 'river': river, 'bat': bat, 'mary': mary, 'vat': vat}


def preview(name):
    sc = SCENES[name](random.Random(7))
    html = f'<img src="{name}-base.webp" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block">'
    if sc.get('mid'):
        html += f'<img src="{name}-mid.webp" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;animation:{sc["mid_anim"]}">'
        open(f'mid-{name}.html', 'w').write(f'<!doctype html><html><body style="margin:0;background:transparent"><svg viewBox="0 0 1600 700" width="1600" height="700" style="display:block">{sc["mid"]}</svg></body></html>')
    html += ''.join(svg(l) for l in sc['layers'])
    for k, v in sc['holes'].items():
        html = html.replace('{{hero.%s}}' % k, f(v))
    page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#111;font-family:Inter,system-ui,sans-serif}}
{KEYFRAMES}
</style></head><body>
<section class="phx" style="position: relative; height: 640px; overflow: hidden; background: {sc['bg']}">
{html}
<div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(10,7,5,.45) 0%, rgba(10,7,5,0) 20%, rgba(10,7,5,0) 46%, rgba(10,7,5,.84) 100%)"></div>
<div style="position:absolute;left:0;right:0;bottom:0;max-width:1040px;margin:0 auto;padding:0 32px 48px;color:#F6EFE3">
<p style="margin:0 0 14px;font-size:13px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#F2B98C">A reading group for [lab name]</p>
<h1 style="margin:0;max-width:680px;font-family:Georgia,serif;font-weight:400;font-size:56px;line-height:1.05">We read one text, then argue about it for ninety minutes.</h1>
<p style="margin:18px 0 0;max-width:560px;font-size:18px;line-height:1.6;color:#E6DCCB">Open to everyone in the lab. No preparation beyond the reading.</p></div>
</section></body></html>'''
    open(f'preview-{name}.html', 'w').write(page)
    open(f'base-{name}.html', 'w').write(f'<!doctype html><html><body style="margin:0;background:{sc["bg"]}"><svg viewBox="0 0 1600 700" width="1600" height="700" style="display:block">{sc["base"]}</svg></body></html>')


if __name__ == '__main__':
    preview(sys.argv[1])
    print('ok')
