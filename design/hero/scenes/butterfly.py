"""Zhuangzi's butterfly dream: hero scene. `scene(rnd)` returns the dict that gen.py renders."""
import math

from common import *

META = {
    'title': 'The butterfly dream',
    'source': 'Zhuangzi, c. 300 BC',
    'line': 'Zhuangzi dreamt he was a butterfly. Or is a butterfly now dreaming it is Zhuangzi?',
    'alt': ('A scholar dozes in an open pavilion by a lotus pond on a hazy afternoon, a bamboo book slipping from his hand, '
            'while butterflies drift over the water and around his face and willow fronds sway.'),
    'bg': '#2a2c22',
    'phone_x': (880, 1516),
}

# @keyframes used only by this scene, named hx-butterfly-*.
KEYFRAMES = """@keyframes hx-butterfly-flap{0%,100%{transform:scaleX(1)}12%{transform:scaleX(.18)}24%{transform:scaleX(.95)}36%{transform:scaleX(.22)}50%{transform:scaleX(1)}}@keyframes hx-butterfly-sway{0%,100%{transform:rotate(-1.1deg)}50%{transform:rotate(1.5deg)}}
@keyframes hx-butterfly-a{0%,100%{transform:translate(0,0) rotate(-8deg)}18%{transform:translate(-22px,-14px) rotate(6deg)}37%{transform:translate(-8px,-30px) rotate(-14deg)}55%{transform:translate(16px,-12px) rotate(10deg)}74%{transform:translate(6px,8px) rotate(-4deg)}88%{transform:translate(-10px,4px) rotate(8deg)}}
@keyframes hx-butterfly-b{0%{transform:translate(0,0)}14%{transform:translate(120px,-40px)}31%{transform:translate(260px,-6px)}47%{transform:translate(330px,-70px)}63%{transform:translate(210px,-110px)}80%{transform:translate(60px,-60px)}100%{transform:translate(0,0)}}
@keyframes hx-butterfly-bob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-9px) rotate(7deg)}}"""

H = 345            # far shore / horizon of the pond
VPX = 1180         # vanishing point x (eye level is H)
SUN = (360, 120)


def fx(v):
    return f(v)


def pts_str(pts):
    return ' '.join(f'{f(x)},{f(y)}' for x, y in pts)


# ------------------------------------------------------------------ landscape helpers
def hill_profile(rnd, peaks, base, step=5, rough=3.0, seed=0.0):
    """y(x) of a range of rounded peaks (gaussian bumps) with fine roughness."""
    ph = [rnd.uniform(0, 6.3) for _ in range(4)]
    out = []
    x = -20
    while x <= 1620:
        h = 0.0
        for (c, a, w) in peaks:
            d = (x - c) / w
            h = max(h, a * math.exp(-d * d)) + 0.18 * a * math.exp(-d * d) * 0.0
        h += sum(a * 0.35 * math.exp(-((x - c) / (w * 2.2)) ** 2) for (c, a, w) in peaks) * 0.5
        h += rough * (math.sin(x * 0.05 + ph[0]) * 0.6 + math.sin(x * 0.13 + ph[1]) * 0.3 + math.sin(x * 0.31 + ph[2]) * 0.2)
        out.append((x, base - max(0, h)))
        x += step
    return out


def leaf_path(x, y, ang, L, W):
    """A narrow willow leaf hanging from (x, y) at angle ang (degrees, 90 = straight down)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    tx, ty = x + ux * L, y + uy * L
    c1 = (x + ux * L * 0.3 + nx * W, y + uy * L * 0.3 + ny * W)
    c2 = (x + ux * L * 0.3 - nx * W, y + uy * L * 0.3 - ny * W)
    return f'M{f(x)},{f(y)}Q{f(c1[0])},{f(c1[1])} {f(tx)},{f(ty)}Q{f(c2[0])},{f(c2[1])} {f(x)},{f(y)}Z'


def frond(rnd, x, y, length, lean, leaf=1.0, dens=1.0):
    """A hanging willow frond from (x, y): thin stem path + leaves path."""
    pts = []
    n = 14
    for k in range(n + 1):
        t = k / n
        pts.append((x + lean * t * t * length * 0.25 + math.sin(t * 3 + x) * 2, y + length * t))
    stem = 'M' + ' '.join(f'{f(a)},{f(b)}' for a, b in pts[::2])
    leaves = ''
    t = 0.04
    side = 1
    while t < 1:
        k = t * n
        i = min(n - 1, int(k))
        px = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * (k - i)
        py = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * (k - i)
        L = (5.5 + 5 * math.sin(t * math.pi) ** 0.6) * leaf * rnd.uniform(0.75, 1.2)
        ang = 90 + side * rnd.uniform(14, 38) + lean * 10
        leaves += leaf_path(px, py, ang, L, L * 0.17)
        side = -side
        t += rnd.uniform(0.018, 0.034) / dens
    return stem, leaves


def lotus_pad(x, y, r, persp, rot, col, rim, vein_op=0.25):
    """A floating lotus leaf: foreshortened disc with a notch, rim light and faint radial veins."""
    ry = r * persp
    pts = []
    for k in range(29):
        a = math.radians(rot + 8 + k * (344 / 28))
        rr = r * (1 + 0.04 * math.sin(k * 1.7))
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a) * persp))
    d = f'M{f(x)},{f(y)}L' + ' '.join(f'{f(a)},{f(b)}' for a, b in pts) + 'Z'
    o = f'<path d="{d}" fill="{col}"></path>'
    # upper rim catching the light, veins
    arc = pts[2:16] if math.sin(math.radians(rot)) > 0 else pts[14:28]
    o += f'<path d="M{" ".join(f"{f(a)},{f(b)}" for a, b in pts[15:28])}" fill="none" stroke="{rim}" stroke-width="{f(max(0.6, r * 0.05))}" stroke-opacity="0.55"></path>'
    if r > 12:
        v = ''
        for k in range(0, 28, 3):
            a, b = pts[k]
            v += f'M{f(x)},{f(y)}L{f(x + (a - x) * 0.92)},{f(y + (b - y) * 0.92)}'
        o += f'<path d="{v}" stroke="{rim}" stroke-opacity="{vein_op}" stroke-width="{f(max(0.4, r * 0.012))}" fill="none"></path>'
    return o


# ------------------------------------------------------------------ the butterfly (top-down, body at origin, head up)
FORE = 'M0.8,-1.5C3,-8 10,-13.5 18.5,-15.2C19.8,-11 18.4,-4.8 15.2,-0.6C10.5,0.8 5,0.9 0.8,0.2Z'
HIND = 'M0.8,0.4C6,0.2 11.6,1.6 12.8,5.6C13.2,9.2 10.6,12 8.4,13L7.6,19.6L6,13.6C3.6,14.6 1.8,11 0.8,6.8Z'
FORE_MARK = ('M1.6,-2.6C5,-7.4 10,-11.6 15.4,-13.2M3.2,-1C7,-4.2 11.4,-7 16.6,-8.4M14.6,-14.6C16.8,-10 16.4,-5 14,-1.4'
             'M5.6,-0.4C8.4,-1.6 11.4,-2.6 14.8,-2.8')
HIND_MARK = 'M2,1.4C5,2.2 8.4,3.6 11.6,6.2M11.8,9.6C9.6,12 6.6,12.4 4,11.2'
BODY = 'M0,-6.6C1,-6.6 1.3,-4 1,-1C0.9,3 0.7,8 0,10.4C-0.7,8 -0.9,3 -1,-1C-1.3,-4 -1,-6.6 0,-6.6Z'
ANT = 'M-0.3,-6.4C-1.4,-10 -2.6,-12.4 -4,-13.6M0.3,-6.4C1.4,-10 2.6,-12.4 4,-13.6'


def butterfly_defs(prefix, wing, vein, spot):
    w = (f'<g id="{prefix}w"><path d="{HIND}" fill="{wing}"></path><path d="{FORE}" fill="{wing}"></path>'
         f'<path d="{FORE_MARK}{HIND_MARK}" fill="none" stroke="{vein}" stroke-width="1.1" stroke-linecap="round"></path>'
         f'<path d="M18.5,-15.2C19.8,-11 18.4,-4.8 15.2,-0.6M12.8,5.6C13.2,9.2 10.6,12 8.4,13" fill="none" stroke="{vein}" stroke-width="2"></path>'
         f'<circle cx="9.6" cy="11" r="1.1" fill="{spot}"></circle></g>')
    return w


def butterfly(prefix, flap_dur, flap_delay, body='#2a2418'):
    """One butterfly at the origin; each wing pair flaps as scaleX around the body."""
    anim = f'animation:hx-butterfly-flap {f(flap_dur)}s ease-in-out {f(flap_delay)}s infinite'
    return (f'<g style="{anim}"><use href="#{prefix}w"></use></g>'
            f'<g transform="scale(-1 1)"><g style="{anim}"><use href="#{prefix}w"></use></g></g>'
            f'<path d="{BODY}" fill="{body}"></path><path d="{ANT}" fill="none" stroke="{body}" stroke-width="0.5"></path>')


# ------------------------------------------------------------------ the sleeper (local coords: floor contact y=0, head at left)
ROBE = [(8, -10), (10, -26), (22, -40), (40, -52), (56, -62), (68, -70), (84, -74), (104, -70), (128, -61), (152, -54),
        (174, -53), (198, -47), (224, -39), (250, -33), (274, -27), (292, -22), (300, -18), (300, -6), (290, 1),
        (250, 3), (210, 4), (170, 5), (130, 5), (90, 4), (50, 3), (22, 2)]
SLEEVE_R = [(84, -70), (96, -60), (112, -46), (126, -36), (140, -30), (150, -24), (158, -14), (166, -2), (160, 5),
            (146, 6), (134, 3), (124, -6), (114, -16), (100, -28), (88, -44), (80, -58)]
SLEEVE_L = [(4, -12), (8, -30), (16, -44), (28, -58), (36, -66), (44, -60), (40, -46), (34, -32), (28, -20), (22, -10), (12, -6)]
HEAD = [(36, -104), (44, -110), (54, -110), (62, -104), (66, -94), (66, -84), (62, -76), (54, -72), (46, -74), (40, -80), (36, -88), (34, -96)]
HAIR = [(34, -97), (35, -104), (40, -110), (48, -113), (56, -112), (62, -107), (64, -100), (60, -102), (54, -104), (48, -104), (42, -100), (38, -92), (36, -86)]
KNOT = [(30, -112), (34, -118), (41, -120), (46, -116), (44, -110), (38, -108)]
HAND = [(38, -84), (44, -82), (50, -78), (54, -74), (50, -70), (42, -70), (36, -74), (34, -80)]
LEGS = [(300, -18), (308, -16), (314, -10), (314, -3), (304, 0), (296, -2)]


def sleeper():
    robe = catmull(ROBE)
    o = ''
    o += f'<path d="{robe}" fill="url(#bf-robe)"></path>'
    # folds of the robe over hip and legs
    folds = ['M110,-62C140,-40 170,-30 230,-24', 'M150,-52C170,-36 200,-20 260,-14', 'M176,-50C190,-30 196,-14 214,2',
             'M226,-36C232,-22 238,-10 250,2', 'M262,-30C266,-18 270,-8 276,1', 'M120,-58C150,-50 200,-42 286,-22']
    o += '<g fill="none" stroke-linecap="round">' + ''.join(
        f'<path d="{d}" stroke="#6d6656" stroke-opacity="0.45" stroke-width="2.4"></path>'
        f'<path d="{d}" stroke="#f3e8cc" stroke-opacity="0.35" stroke-width="0.9" transform="translate(-1.4 -1.6)"></path>' for d in folds) + '</g>'
    # shoes
    o += f'<path d="{catmull(LEGS)}" fill="#2c2620"></path>'
    # sash
    o += '<path d="M150,-54C148,-36 146,-18 150,4L160,4C157,-16 158,-36 162,-54Z" fill="#8a5a2c" opacity="0.85"></path>'
    # right arm in its wide sleeve, draped over the body
    o += f'<path d="{catmull(SLEEVE_R)}" fill="url(#bf-sleeve)"></path>'
    o += ('<path d="M98,-54C112,-36 128,-20 146,-2M110,-48C124,-30 140,-14 158,0M90,-60C100,-44 110,-30 126,-14" fill="none" '
          'stroke="#6d6656" stroke-opacity="0.45" stroke-width="1.8"></path>')
    o += '<path d="M146,-30C152,-28 156,-22 154,-16C150,-14 144,-18 142,-24Z" fill="#c99a74"></path>'
    # raised left forearm (sleeve fallen back to the elbow), hand under the cheek
    o += f'<path d="{catmull(SLEEVE_L)}" fill="url(#bf-sleeve)"></path>'
    o += '<path d="M28,-58C32,-66 36,-74 38,-80L44,-78C42,-70 40,-62 38,-56Z" fill="#c4956e"></path>'
    o += f'<path d="{catmull(HEAD)}" fill="url(#bf-skin)"></path>'
    o += f'<path d="{catmull(HAIR)}" fill="#1d1813"></path><path d="{catmull(KNOT)}" fill="#1d1813"></path>'
    o += '<path d="M26,-117L50,-114" stroke="#b89a5a" stroke-width="1.4" stroke-linecap="round"></path>'
    o += f'<path d="{catmull(HAND)}" fill="#c99a74"></path>'
    # closed eye, brow, beard
    o += ('<path d="M50,-94C53,-92 56,-92 58,-94" fill="none" stroke="#3a2a20" stroke-width="1.1" stroke-linecap="round"></path>'
          '<path d="M49,-99C53,-101 57,-101 60,-99" fill="none" stroke="#2a2018" stroke-width="1" stroke-opacity="0.7"></path>'
          '<path d="M56,-78C60,-76 62,-70 60,-64C57,-68 53,-72 50,-74Z" fill="#3a332c" opacity="0.85"></path>')
    return o


# ------------------------------------------------------------------ scene
def scene(rnd):
    d = '<defs>' + GRAIN
    d += f'''<linearGradient id="bf-sky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#7f8a7c"></stop><stop offset="0.38" stop-color="#b7b497"></stop><stop offset="0.75" stop-color="#e2d5b0"></stop><stop offset="1" stop-color="#eee2c2"></stop></linearGradient>
<radialGradient id="bf-sun" cx="{SUN[0]}" cy="{SUN[1]}" r="760" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff6dc" stop-opacity="0.95"></stop>
<stop offset="0.14" stop-color="#fbe6b6" stop-opacity="0.6"></stop><stop offset="0.5" stop-color="#f0d39c" stop-opacity="0.18"></stop><stop offset="1" stop-color="#f0d39c" stop-opacity="0"></stop></radialGradient>
<linearGradient id="bf-water" x1="0" y1="{H}" x2="0" y2="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#e6dab9"></stop><stop offset="0.12" stop-color="#c9c3a2"></stop><stop offset="0.45" stop-color="#7f8a74"></stop><stop offset="1" stop-color="#2c362d"></stop></linearGradient>
<linearGradient id="bf-robe" x1="0" y1="-80" x2="0" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ece0c2"></stop><stop offset="0.5" stop-color="#cdbf9e"></stop><stop offset="1" stop-color="#8a8370"></stop></linearGradient>
<linearGradient id="bf-sleeve" x1="0" y1="-70" x2="0" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#f1e6ca"></stop><stop offset="1" stop-color="#a59c84"></stop></linearGradient>
<linearGradient id="bf-skin" x1="30" y1="-110" x2="66" y2="-74" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#e2b88e"></stop><stop offset="1" stop-color="#a87a58"></stop></linearGradient>
<linearGradient id="bf-col" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9a5a3a"></stop><stop offset="0.3" stop-color="#7a3e28"></stop><stop offset="1" stop-color="#3a1c14"></stop></linearGradient>
<linearGradient id="bf-fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.45" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>
<filter id="bf-cl" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0014 0.008" numOctaves="5" seed="9"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.95  0 0 0 0 0.84  2.4 0 0 0 -1.1"></feColorMatrix></filter>
<mask id="bf-mcl" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="20" width="1600" height="300" fill="url(#bf-fade)"></rect></mask>
<filter id="bf-tex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.035 0.06" numOctaves="4" seed="4"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.16  0 0 0 0 0.22  0 0 0 0 0.15  2.2 0 0 0 -0.95"></feColorMatrix></filter>
<filter id="bf-wav" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.14" numOctaves="2" seed="2" result="t"></feTurbulence>
<feDisplacementMap in="SourceGraphic" in2="t" scale="14" xChannelSelector="R" yChannelSelector="G"></feDisplacementMap><feGaussianBlur stdDeviation="1.2"></feGaussianBlur></filter>
<filter id="bf-streak" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.004 0.12" numOctaves="3" seed="31"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.96  0 0 0 0 0.86  2 0 0 0 -0.98"></feColorMatrix></filter>
<filter id="bf-b1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>
<filter id="bf-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2"></feGaussianBlur></filter>
<filter id="bf-b6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"></feGaussianBlur></filter>
<filter id="bf-b20" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="20"></feGaussianBlur></filter>
<radialGradient id="bf-vig" cx="1000" cy="330" r="1050" gradientUnits="userSpaceOnUse"><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#000" stop-opacity="0.55"></stop></radialGradient>
'''
    # hill ranges, far to near: (peaks, top colour, haze colour)
    ranges = [
        ([(140, 95, 110), (520, 170, 70), (640, 120, 55), (770, 150, 62), (990, 105, 85), (1160, 82, 95), (1360, 112, 75), (1560, 74, 110)], '#a5a896', 2.2),
        ([(60, 60, 90), (410, 112, 50), (590, 74, 66), (880, 96, 46), (1060, 62, 76), (1270, 78, 58), (1460, 52, 86)], '#87917f', 1.4),
        ([(260, 40, 140), (690, 58, 110), (840, 40, 80), (1320, 36, 130), (1560, 30, 100)], '#5c6955', 0.8),
    ]
    hills = ''
    for i, (peaks, col, bl) in enumerate(ranges):
        prof = hill_profile(rnd, peaks, H + 4, rough=2.4 + i)
        top = min(y for _, y in prof)
        d += (f'<linearGradient id="bf-h{i}" x1="0" y1="{f(top)}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
              f'<stop offset="0" stop-color="{col}"></stop><stop offset="0.5" stop-color="{col}" stop-opacity="0.85"></stop>'
              f'<stop offset="1" stop-color="#e9ddbc"></stop></linearGradient>')
        poly = f'<polygon points="-20,{H + 6} {pts_str(prof)} 1620,{H + 6}" fill="url(#bf-h{i})" filter="url(#bf-b{"2" if i == 0 else "1"})"></polygon>'
        hills += poly
        if i >= 1:
            d += f'<clipPath id="bf-hc{i}"><polygon points="-20,{H + 6} {pts_str(prof)} 1620,{H + 6}"></polygon></clipPath>'
            hills += f'<rect width="1600" height="{H + 6}" fill="#fff" filter="url(#bf-tex)" clip-path="url(#bf-hc{i})" opacity="{0.35 if i == 1 else 0.6}"></rect>'
        # mist band at the foot of each range
        hills += f'<rect x="-40" y="{H - 40 + i * 8}" width="1680" height="{40 - i * 6}" fill="#efe3c4" opacity="{0.55 - i * 0.1:.2f}" filter="url(#bf-b20)"></rect>'
        if i == 2:
            # small trees along the nearest range
            trees = ''
            for (x, y) in prof[::2]:
                if y < H - 6 and rnd.random() < 0.7:
                    h = rnd.uniform(3, 9)
                    trees += f'<ellipse cx="{f(x)}" cy="{f(y - h * 0.4)}" rx="{f(h * 0.5)}" ry="{f(h * 0.6)}"></ellipse>'
            hills += f'<g fill="#4c5947" opacity="0.8">{trees}</g>'
    d += '</defs>'
    b = d
    b += f'<rect width="1600" height="{H + 4}" fill="url(#bf-sky)"></rect>'
    b += f'<rect width="1600" height="{H + 4}" fill="url(#bf-sun)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#bf-cl)" mask="url(#bf-mcl)" opacity="0.5"></rect>'
    b += f'<g id="bf-hills">{hills}</g>'
    # far shore: a low line of reeds and trees
    shore = ''
    x = -20.0
    while x < 1620:
        w = rnd.uniform(3, 9)
        h = rnd.uniform(1, 6)
        shore += f'{f(x)},{f(H - h * 0.5)} {f(x + w / 2)},{f(H - h)} '
        x += w
    b += f'<polygon points="-20,{H + 3} {shore}1620,{H + 3}" fill="#6e735f" filter="url(#bf-b1)"></polygon>'
    # the pond
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#bf-water)"></rect>'
    b += (f'<clipPath id="bf-wc"><rect y="{H + 2}" width="1600" height="{700 - H}"></rect></clipPath>'
          f'<g clip-path="url(#bf-wc)" opacity="0.5" filter="url(#bf-wav)"><use href="#bf-hills" transform="translate(0 {2 * H + 4}) scale(1 -1)"></use></g>')
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#bf-streak)" opacity="0.35"></rect>'
    b += f'<rect x="0" y="{H}" width="1600" height="3" fill="#fbefd0" opacity="0.5" filter="url(#bf-b1)"></rect>'
    # mid-pond lotus pads
    pads = ''
    for _ in range(60):
        y = H + 12 + (rnd.random() ** 1.6) * 260
        x = rnd.uniform(0, 1600)
        dep = (y - H) / (700 - H)
        r = 4 + dep * 46 * rnd.uniform(0.6, 1.2)
        pads += lotus_pad(x, y, r, 0.16 + dep * 0.32, rnd.uniform(0, 360), '#4e6446' if dep > 0.15 else '#7c876a', '#d8d6a6')
    b += pads

    # ---- the pavilion
    FL_F, FL_B = 482, 438            # floor: front edge, back edge
    k = (FL_F - FL_B) / (FL_F - H)
    cols_f = [930, 1505]
    cols_b = [c + (VPX - c) * k for c in cols_f]
    pav = ''
    # foundation and its reflection
    pav += (f'<rect x="900" y="{FL_F + 14}" width="720" height="34" fill="#6f6a5c"></rect>'
            f'<rect x="900" y="{FL_F + 14}" width="720" height="3" fill="#d9cfb4" opacity="0.6"></rect>')
    joints = ''
    for row in range(2):
        yy = FL_F + 14 + row * 17
        xx = 900 + (row * 37) % 60
        while xx < 1620:
            joints += f'M{f(xx)},{f(yy)}v17'
            xx += rnd.uniform(48, 80)
        joints += f'M900,{f(yy + 17)}h720'
    pav += f'<path d="{joints}" stroke="#3a372f" stroke-width="1.2" opacity="0.6"></path>'
    # floor
    pav += f'<polygon points="{cols_f[0] - 30},{FL_F} 1620,{FL_F} 1620,{FL_B} {f(cols_b[0] - 22)},{FL_B}" fill="#8b6c4a"></polygon>'
    planks = ''
    for i in range(16):
        xf = 900 + i * 48
        xb = xf + (VPX - xf) * k
        planks += f'M{f(xf)},{FL_F}L{f(xb)},{FL_B}'
    pav += f'<path d="{planks}" stroke="#5d4630" stroke-width="1" opacity="0.6"></path>'
    pav += f'<rect x="{cols_f[0] - 30}" y="{FL_F}" width="700" height="14" fill="#4a3424"></rect><rect x="{cols_f[0] - 30}" y="{FL_F}" width="700" height="2" fill="#d6b68a" opacity="0.6"></rect>'
    # back railing between the back columns
    rail = ''
    rx0, rx1 = cols_b[0], 1620
    rail += f'<rect x="{f(rx0)}" y="{FL_B - 36}" width="{f(rx1 - rx0)}" height="4" fill="#4a2a1d"></rect>'
    rail += f'<rect x="{f(rx0)}" y="{FL_B - 8}" width="{f(rx1 - rx0)}" height="8" fill="#4a2a1d"></rect>'
    xx = rx0 + 8
    bal = ''
    while xx < rx1:
        bal += f'M{f(xx)},{FL_B - 32}v24'
        xx += 13
    rail += f'<path d="{bal}" stroke="#4a2a1d" stroke-width="2.2"></path>'
    pav += rail
    # ceiling under the roof, back lintel, back columns
    top_b = 190 + (H - 190) * k
    pav += f'<polygon points="880,150 1620,150 1620,{f(top_b)} {f(cols_b[0] - 20)},{f(top_b)}" fill="#2b1f18"></polygon>'
    raf = ''
    for i in range(30):
        xf = 880 + i * 26
        xb = xf + (VPX - xf) * k
        raf += f'M{f(xf)},190L{f(xb)},{f(top_b)}'
    pav += f'<path d="{raf}" stroke="#4a372a" stroke-width="2" opacity="0.7"></path>'
    pav += f'<rect x="{f(cols_b[0] - 10)}" y="{f(top_b - 2)}" width="{f(1620 - cols_b[0])}" height="12" fill="#3e2419"></rect>'
    for c in cols_b:
        pav += f'<rect x="{f(c - 7)}" y="{f(top_b)}" width="14" height="{f(FL_B - top_b)}" fill="#4a261a"></rect>'
    # roof: eave underside, tiles, semicircular eave tiles
    eave = [(862, 120), (900, 140), (960, 150), (1100, 156), (1300, 158), (1500, 156), (1620, 154)]
    pav += f'<path d="M{pts_str(eave)} L1620,0 L1000,0 C960,40 900,90 862,120Z" fill="#4b4c48"></path>'
    tiles = ''
    for i in range(40):
        x0 = 900 + i * 18
        tiles += f'M{f(x0)},152 C{f(x0 + 1)},100 {f(x0 + 6)},50 {f(x0 + 10)},0'
    pav += f'<path d="{tiles}" stroke="#2e2f2c" stroke-width="5" opacity="0.6"></path>'
    pav += f'<path d="{tiles}" stroke="#8a8676" stroke-width="1.4" opacity="0.5" transform="translate(-3 0)"></path>'
    pav += f'<path d="M{pts_str(eave)} L1620,174 L1300,176 L1100,174 L960,168 L900,156 Z" fill="#2a1e17"></path>'
    pav += f'<path d="M{pts_str(eave)}" fill="none" stroke="#2e2f2c" stroke-width="5"></path>'
    pav += f'<rect x="890" y="170" width="730" height="22" fill="#4e2a1c"></rect><rect x="890" y="170" width="730" height="2" fill="#c99a6a" opacity="0.5"></rect>'
    for c in cols_f:
        pav += (f'<rect x="{c - 10}" y="190" width="20" height="{FL_F - 190}" fill="url(#bf-col)"></rect>'
                f'<rect x="{c - 14}" y="{FL_F - 10}" width="28" height="10" fill="#7a7466"></rect>')
    b += pav
    # the sleeper on a reed mat
    SX, SY, SS = 1000, 462, 1.12
    mat = f'<polygon points="{SX - 30},{SY + 12} {SX + 360},{SY + 12} {SX + 348},{SY - 14} {SX - 14},{SY - 14}" fill="#b49b66"></polygon>'
    b += mat
    b += f'<g transform="translate({SX} {SY}) scale({SS})">{sleeper()}</g>'

    # ---- the willow, framing the left
    trunk = ('M20,700 C40,600 70,520 120,430 C160,350 170,280 200,200 C220,140 250,90 300,40 L330,46 C290,96 262,150 248,210 '
             'C232,290 214,360 186,440 C160,520 150,600 160,700 Z')
    b += f'<path d="{trunk}" fill="#2e2a22"></path>'
    branches = [('M300,40 C380,20 470,24 560,46 C620,60 680,58 740,48', 3.2), ('M250,120 C330,100 420,110 500,130', 2.4),
                ('M200,200 C140,170 90,150 20,150', 2.4), ('M330,46 C380,0 440,-10 520,-6', 3)]
    for bd, w in branches:
        b += f'<path d="{bd}" fill="none" stroke="#2e2a22" stroke-width="{w}"></path>'
    fr_stems, fr_leaves = '', ''
    for _ in range(70):
        x = rnd.uniform(10, 760)
        y = rnd.uniform(0, 60) if x > 280 else rnd.uniform(100, 180)
        st, lv = frond(rnd, x, y, rnd.uniform(120, 300), rnd.uniform(-0.6, 0.6), 1.0, 0.8)
        fr_stems += st
        fr_leaves += lv
    b += f'<path d="{fr_stems}" fill="none" stroke="#3c4a2e" stroke-width="0.8" opacity="0.8"></path><path d="{fr_leaves}" fill="#4d5d36" opacity="0.85"></path>'
    b += f'<path d="M0,520 C120,530 300,580 420,700 L0,700Z" fill="#26261d"></path>'
    b += '<rect width="1600" height="700" fill="url(#bf-vig)"></rect>' + grain_rect()

    # ---- animated layers
    layers = []
    # mist drifting across the far hills
    mist = ('<defs><radialGradient id="bf-mist"><stop offset="0" stop-color="#f6ecd2" stop-opacity="0.5"></stop>'
            '<stop offset="1" stop-color="#f6ecd2" stop-opacity="0"></stop></radialGradient></defs>')
    for (cx, cy, rx, ry, dur, dl) in [(420, 300, 380, 22, 60, 0), (1000, 318, 420, 18, 80, -30), (700, 262, 260, 14, 70, -12)]:
        mist += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#bf-mist)" style="animation:hx-drift {dur}s ease-in-out {dl}s infinite"></ellipse>'
    layers.append(mist)
    # swaying fronds in front
    sw = ''
    for i in range(14):
        x = rnd.uniform(380, 860)
        y = rnd.uniform(20, 60)
        st, lv = frond(rnd, x, y, rnd.uniform(150, 280), rnd.uniform(-0.4, 0.4), 1.1, 1)
        dur = rnd.uniform(5, 8)
        sw += (f'<g style="transform-box:fill-box;transform-origin:50% 0;animation:hx-butterfly-sway {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite">'
               f'<path d="{st}" fill="none" stroke="#33402a" stroke-width="0.8"></path><path d="{lv}" fill="#56653a"></path></g>')
    layers.append(sw)
    # butterflies
    bdefs = '<defs>' + butterfly_defs('bf-y', '#efe3b4', '#2a2418', '#d27a3c') + butterfly_defs('bf-p', '#f3efe0', '#6a6a60', '#e0b060') + '</defs>'
    hero = (f'<g transform="translate(1030 352)"><g style="animation:hx-butterfly-a 13s ease-in-out infinite">'
            f'<g style="animation:hx-butterfly-bob 2.3s ease-in-out infinite"><g transform="scale(0.85)">{butterfly("bf-y", 1.1, 0)}</g></g></g></g>')
    WY = 420
    over = (f'<g style="animation:hx-butterfly-b 29s ease-in-out infinite"><g style="animation:hx-butterfly-bob 3.1s ease-in-out -1s infinite">'
            f'<g transform="translate(470 360) scale(0.6)">{butterfly("bf-p", 0.9, -0.3)}</g></g></g>')
    refl = f'<g transform="translate(0 {2 * WY}) scale(1 -1)" opacity="0.35">{over}</g>'
    layers.append(bdefs + refl + over + hero)
    return dict(base=b, layers=layers, holes={}, bg=META['bg'])
