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
BODY = [(44, -36), (46, -50), (54, -62), (62, -72), (70, -82), (80, -88), (94, -86), (110, -78), (128, -68), (146, -61),
        (162, -59), (180, -61), (198, -61), (216, -56), (234, -49), (254, -43), (272, -37), (290, -29), (300, -21), (303, -11),
        (298, -3), (280, 3), (240, 5), (200, 6), (160, 6), (120, 5), (84, 4), (56, 2), (40, -8)]
SLEEVE_R = [(76, -86), (96, -81), (116, -71), (132, -61), (141, -49), (145, -35), (148, -22), (152, -14), (141, -9), (130, -5),
            (118, -1), (104, 3), (95, -4), (97, -19), (99, -35), (93, -52), (82, -66), (72, -78)]
SLEEVE_L = [(56, -60), (44, -59), (31, -51), (19, -41), (11, -30), (7, -19), (11, -11), (24, -9), (37, -14), (47, -23), (54, -35), (58, -48)]
FOREARM = [(17, -36), (25, -48), (32, -61), (37, -70), (44, -68), (40, -57), (33, -43), (27, -33)]
HAND_L = [(35, -70), (40, -76), (46, -80), (52, -79), (53, -75), (49, -71), (44, -66), (38, -64)]
HAND_R = [(140, -18), (147, -14), (153, -8), (156, -2), (150, 0), (142, -3), (137, -9)]
SHOES = [(293, -20), (304, -21), (313, -17), (318, -10), (316, -3), (305, 0), (296, -4)]
# head, drawn upright around its centre, then tilted onto the hand
FACE = [(6, -14), (-2, -15), (-10, -11), (-13, -3), (-12, 5), (-8, 11), (-1, 15), (4, 16), (8, 12), (10, 6), (11, 0), (11, -5), (9, -10)]
HAIR = [(-13, -2), (-12, -10), (-6, -16), (2, -17), (8, -14), (10, -9), (6, -11), (1, -10), (-4, -7), (-7, -2), (-9, 4), (-12, 4)]
BUN = [(-8, -16), (-6, -22), (0, -24), (5, -21), (4, -15)]
BEARD = [(2, 10), (6, 9), (9, 11), (9, 16), (7, 22), (4, 28), (2, 22), (0, 16)]


def poly(pts):
    return catmull(pts)


def sleeper():
    o = ''
    # bolster under the left elbow
    o += ('<ellipse cx="26" cy="-10" rx="31" ry="11" fill="url(#bf-bol)"></ellipse>'
          '<ellipse cx="-4" cy="-10" rx="4.5" ry="10.5" fill="#2b3a33"></ellipse>'
          '<path d="M-3,-19C10,-22 40,-22 54,-17" fill="none" stroke="#a9bba6" stroke-opacity="0.4" stroke-width="1.6"></path>')
    body = poly(BODY)
    o += f'<path d="{body}" fill="url(#bf-robe)"></path>'
    o += f'<clipPath id="bf-bc"><path d="{body}"></path></clipPath><g clip-path="url(#bf-bc)">'
    # modelling: shadowed front and creases, lit back, shoulder, hip and thigh
    o += ('<g filter="url(#bf-b6)">'
          '<ellipse cx="170" cy="2" rx="140" ry="14" fill="#5d574a" opacity="0.7"></ellipse>'
          '<path d="M150,-56C168,-40 186,-24 230,-12" stroke="#6f6857" stroke-width="10" fill="none" opacity="0.6"></path>'
          '<path d="M244,-40C250,-26 254,-14 252,4" stroke="#6f6857" stroke-width="9" fill="none" opacity="0.55"></path>'
          '<path d="M78,-86C110,-78 140,-62 170,-60C200,-60 230,-50 280,-34" stroke="#fbf1d8" stroke-width="9" fill="none" opacity="0.75"></path>'
          '<ellipse cx="205" cy="-50" rx="28" ry="7" fill="#fff6e0" opacity="0.6"></ellipse>'
          '<ellipse cx="262" cy="-30" rx="18" ry="6" fill="#fff6e0" opacity="0.45"></ellipse>'
          '</g>')
    folds = ['M170,-56C196,-42 220,-30 262,-24', 'M200,-56C214,-40 226,-22 234,2', 'M262,-34C268,-22 272,-10 274,3',
             'M282,-28C285,-18 286,-8 285,3', 'M186,-30C200,-20 212,-8 216,4', 'M166,-34C176,-20 180,-8 180,5']
    o += ('<g fill="none" stroke-linecap="round">' + ''.join(
        f'<path d="{d}" stroke="#4f4a3e" stroke-opacity="0.4" stroke-width="2.6" filter="url(#bf-b1)"></path>'
        f'<path d="{d}" stroke="#fff4da" stroke-opacity="0.5" stroke-width="1" transform="translate(-1.8 -1.2)"></path>' for d in folds) + '</g>')
    # cross collar (right over left), sash with a jade pendant, hem border
    o += ('<path d="M60,-74C72,-62 88,-48 104,-38C122,-26 140,-16 156,-8" fill="none" stroke="#4a3022" stroke-width="6"></path>'
          '<path d="M58,-70C70,-58 86,-44 102,-34" fill="none" stroke="#f6ecd4" stroke-width="1.2" stroke-opacity="0.8"></path>'
          '<path d="M158,-60C153,-40 152,-20 156,6L167,6C163,-20 164,-40 170,-60Z" fill="#5a3a26"></path>'
          '<path d="M160,-58C156,-40 155,-22 158,4" fill="none" stroke="#c49a62" stroke-opacity="0.5" stroke-width="1"></path>'
          '<path d="M300,-24C297,-14 296,-6 297,2" fill="none" stroke="#4a3022" stroke-width="5"></path>'
          '</g>')
    o += '<path d="M166,-10C170,-4 170,0 168,4" stroke="#5a3a26" stroke-width="1.4" fill="none"></path><circle cx="168" cy="1" r="3.2" fill="#9fb59a"></circle><circle cx="168" cy="1" r="1" fill="#5d7462"></circle>'
    o += f'<path d="{poly(SHOES)}" fill="#2a221b"></path><path d="M298,-19C306,-21 312,-18 316,-12" fill="none" stroke="#7a6a58" stroke-width="1" stroke-opacity="0.7"></path>'
    # right arm in its wide sleeve, hanging like a folded wing over the front of the robe
    sr = poly(SLEEVE_R)
    o += f'<path d="{sr}" fill="url(#bf-sleeve)"></path>'
    o += f'<clipPath id="bf-src"><path d="{sr}"></path></clipPath><g clip-path="url(#bf-src)">'
    o += ('<g filter="url(#bf-b2)"><path d="M92,-52C100,-30 102,-12 106,4" stroke="#6f6857" stroke-width="8" fill="none" opacity="0.55"></path>'
          '<path d="M80,-84C104,-76 126,-64 140,-46" stroke="#fff8e4" stroke-width="7" fill="none" opacity="0.6"></path></g>')
    o += ''.join(f'<path d="{d}" fill="none" stroke="#5a5446" stroke-opacity="0.45" stroke-width="1.8" filter="url(#bf-b1)"></path>'
                 f'<path d="{d}" fill="none" stroke="#fff4da" stroke-opacity="0.45" stroke-width="0.8" transform="translate(-1.4 -0.8)"></path>'
                 for d in ['M100,-62C112,-46 118,-26 116,-2', 'M112,-62C124,-46 130,-30 130,-6', 'M124,-60C134,-46 140,-32 142,-14'])
    o += '<path d="M152,-14L141,-9L130,-5L118,-1L104,3" fill="none" stroke="#4a3022" stroke-width="7"></path></g>'
    o += f'<path d="{poly(HAND_R)}" fill="url(#bf-skin2)"></path><path d="M144,-6C147,-4 150,-2 152,-1" fill="none" stroke="#8d5f42" stroke-width="0.7"></path>'
    # left arm: sleeve fallen back to the elbow, bare forearm, hand under the cheek
    sl = poly(SLEEVE_L)
    o += f'<path d="{sl}" fill="url(#bf-sleeve)"></path>'
    o += ('<path d="M44,-56C34,-46 24,-32 20,-14M52,-48C42,-36 34,-24 30,-12" fill="none" stroke="#5a5446" stroke-opacity="0.4" stroke-width="1.8" filter="url(#bf-b1)"></path>'
          '<path d="M11,-30C16,-36 22,-40 28,-42" fill="none" stroke="#4a3022" stroke-width="5"></path>')
    o += f'<path d="{poly(FOREARM)}" fill="url(#bf-skin2)"></path>'
    o += f'<path d="{poly(HAND_L)}" fill="url(#bf-skin2)"></path>'
    # the head, tilted onto the hand
    o += '<g transform="translate(55 -91) rotate(-20)">'
    o += f'<path d="{poly(FACE)}" fill="url(#bf-skin)"></path>'
    o += ('<g filter="url(#bf-b1)"><ellipse cx="4" cy="-3" rx="4.5" ry="2.4" fill="#8a5c40" opacity="0.45"></ellipse>'
          '<ellipse cx="-2" cy="6" rx="6" ry="5" fill="#8a5c40" opacity="0.3"></ellipse><ellipse cx="-4" cy="-8" rx="6" ry="3" fill="#f4d2a6" opacity="0.6"></ellipse></g>')
    o += f'<path d="{poly(HAIR)}" fill="#1f1914"></path><path d="{poly(BUN)}" fill="#1f1914"></path>'
    o += '<path d="M-13,-20L10,-21" stroke="#c4a364" stroke-width="1.2" stroke-linecap="round"></path>'
    o += '<path d="M-5,-12C-2,-15 3,-16 7,-14" fill="none" stroke="#5a4a3c" stroke-width="0.8" stroke-opacity="0.8"></path>'
    o += ('<ellipse cx="-8" cy="0" rx="2" ry="3.2" fill="#b98463"></ellipse>'
          '<path d="M1,-3C3,-1.6 6,-1.6 8,-3" fill="none" stroke="#3a2a20" stroke-width="0.9" stroke-linecap="round"></path>'
          '<path d="M1,-6.5C4,-8 7,-8 9.4,-6.6" fill="none" stroke="#2a2018" stroke-width="1" stroke-opacity="0.75"></path>'
          '<path d="M10.6,-2C11.6,1 11.6,3 10,4" fill="none" stroke="#9a6a4a" stroke-width="0.8"></path>')
    o += f'<path d="{poly(BEARD)}" fill="#3b3530" opacity="0.9"></path><path d="M3,8C6,6.6 9,7 10.6,8.4" fill="none" stroke="#3b3530" stroke-width="1.4"></path>'
    o += '</g>'
    return o


# ------------------------------------------------------------------ scene
def range_profile(rnd, peaks, base, rough, step=4):
    """Mountain profile: sharp-shouldered asymmetric peaks with fractal roughness."""
    ph = [rnd.uniform(0, 6.3) for _ in range(5)]
    amax = max(a for _, a, _, _ in peaks)
    out = []
    x = -20
    while x <= 1620:
        h = 0.0
        for (c, a, wl, wr) in peaks:
            dd = abs(x - c) / (wl if x < c else wr)
            h = max(h, a * math.exp(-dd ** 1.45), a * 0.42 * math.exp(-(dd / 2.6) ** 2))
        n = (math.sin(x * 0.043 + ph[0]) * 0.5 + math.sin(x * 0.11 + ph[1]) * 0.28 + math.sin(x * 0.27 + ph[2]) * 0.14
             + math.sin(x * 0.61 + ph[3]) * 0.08)
        h += rough * n * (0.35 + h / amax)
        out.append((x, base - max(0.0, h)))
        x += step
    return out


def scene(rnd):
    d = '<defs>' + GRAIN
    d += f'''<linearGradient id="bf-sky" x1="0" y1="0" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#8d8a70"></stop><stop offset="0.36" stop-color="#c4b68e"></stop><stop offset="0.74" stop-color="#e8d6aa"></stop><stop offset="1" stop-color="#f1e1b8"></stop></linearGradient>
<radialGradient id="bf-sun" cx="{SUN[0]}" cy="{SUN[1]}" r="820" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff8e2" stop-opacity="1"></stop>
<stop offset="0.1" stop-color="#ffecc0" stop-opacity="0.75"></stop><stop offset="0.42" stop-color="#f4d49a" stop-opacity="0.25"></stop><stop offset="1" stop-color="#f0d39c" stop-opacity="0"></stop></radialGradient>
<linearGradient id="bf-water" x1="0" y1="{H}" x2="0" y2="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#eedcb0"></stop><stop offset="0.1" stop-color="#d6c69a"></stop><stop offset="0.42" stop-color="#8f8a68"></stop><stop offset="1" stop-color="#2f3527"></stop></linearGradient>
<linearGradient id="bf-robe" x1="0" y1="-88" x2="0" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#efe3c4"></stop><stop offset="0.45" stop-color="#d4c6a3"></stop><stop offset="1" stop-color="#8e8670"></stop></linearGradient>
<linearGradient id="bf-sleeve" x1="0" y1="-86" x2="0" y2="4" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#f3e8cb"></stop><stop offset="0.6" stop-color="#d0c3a0"></stop><stop offset="1" stop-color="#9c937b"></stop></linearGradient>
<linearGradient id="bf-skin" x1="-12" y1="-14" x2="10" y2="14" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#e8c094"></stop><stop offset="1" stop-color="#b07e5a"></stop></linearGradient>
<linearGradient id="bf-skin2" x1="0" y1="-80" x2="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#deb48a"></stop><stop offset="1" stop-color="#a87656"></stop></linearGradient>
<linearGradient id="bf-bol" x1="0" y1="-21" x2="0" y2="1" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#6f8a78"></stop><stop offset="1" stop-color="#2b3a32"></stop></linearGradient>
<linearGradient id="bf-col" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b0704a"></stop><stop offset="0.25" stop-color="#7e3f28"></stop><stop offset="0.7" stop-color="#4a2218"></stop><stop offset="1" stop-color="#2e140e"></stop></linearGradient>
<linearGradient id="bf-roof" x1="0" y1="0" x2="1600" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0.55" stop-color="#8a8572"></stop><stop offset="0.8" stop-color="#55544a"></stop><stop offset="1" stop-color="#3a3a34"></stop></linearGradient>
<linearGradient id="bf-int" x1="900" y1="0" x2="1620" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff0c8" stop-opacity="0.5"></stop><stop offset="0.45" stop-color="#fff0c8" stop-opacity="0.12"></stop><stop offset="1" stop-color="#fff0c8" stop-opacity="0"></stop></linearGradient>
<linearGradient id="bf-fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.45" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient>
<filter id="bf-cl" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.0014 0.008" numOctaves="4" seed="9"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.95  0 0 0 0 0.82  2.4 0 0 0 -1.1"></feColorMatrix></filter>
<mask id="bf-mcl" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect x="0" y="20" width="1600" height="300" fill="url(#bf-fade)"></rect></mask>
<filter id="bf-tex" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.03 0.012" numOctaves="4" seed="4"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.2  0 0 0 0 0.25  0 0 0 0 0.17  2.4 0 0 0 -1.05"></feColorMatrix></filter>
<filter id="bf-gul" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.045 0.007" numOctaves="3" seed="12"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.25  0 0 0 0 0.27  0 0 0 0 0.22  2.6 0 0 0 -1.2"></feColorMatrix></filter>
<filter id="bf-bark" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.09 0.02" numOctaves="3" seed="6"></feTurbulence>
<feColorMatrix values="0 0 0 0 0.62  0 0 0 0 0.52  0 0 0 0 0.36  2.4 0 0 0 -1.15"></feColorMatrix></filter>
<filter id="bf-wav" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.12" numOctaves="2" seed="2" result="t"></feTurbulence>
<feDisplacementMap in="SourceGraphic" in2="t" scale="14" xChannelSelector="R" yChannelSelector="G"></feDisplacementMap><feGaussianBlur stdDeviation="1.4"></feGaussianBlur></filter>
<filter id="bf-streak" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.003 0.07" numOctaves="2" seed="31"></feTurbulence>
<feColorMatrix values="0 0 0 0 1  0 0 0 0 0.95  0 0 0 0 0.82  2 0 0 0 -1"></feColorMatrix></filter>
<filter id="bf-b1" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1"></feGaussianBlur></filter>
<filter id="bf-b2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2"></feGaussianBlur></filter>
<filter id="bf-b6" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"></feGaussianBlur></filter>
<filter id="bf-b12" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="12"></feGaussianBlur></filter>
<filter id="bf-b20" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="20"></feGaussianBlur></filter>
<radialGradient id="bf-vig" cx="1000" cy="330" r="1050" gradientUnits="userSpaceOnUse"><stop offset="0.5" stop-color="#000" stop-opacity="0"></stop><stop offset="1" stop-color="#1a1408" stop-opacity="0.55"></stop></radialGradient>
'''
    # mountain ranges, far to near: peaks (centre, height, left width, right width), colour, shade, roughness
    ranges = [
        ([(120, 80, 90, 120), (505, 168, 52, 78), (610, 112, 40, 60), (760, 146, 58, 46), (985, 104, 70, 96), (1170, 80, 90, 80),
          (1370, 116, 60, 84), (1560, 76, 100, 90)], '#aaa68e', '#8e8b76', 5),
        ([(40, 56, 80, 90), (400, 112, 38, 56), (575, 72, 50, 60), (880, 96, 40, 52), (1080, 62, 60, 80), (1275, 80, 46, 62), (1470, 52, 70, 90)],
         '#8b8e74', '#6c705b', 4),
        ([(250, 42, 120, 160), (690, 58, 90, 120), (845, 38, 70, 90), (1320, 36, 120, 140), (1560, 30, 100, 100)], '#5f6a4e', '#48523c', 3),
    ]
    hills = ''
    for i, (peaks, col, shade, rough) in enumerate(ranges):
        prof = range_profile(rnd, peaks, H + 4, rough)
        top = min(y for _, y in prof)
        d += (f'<linearGradient id="bf-h{i}" x1="0" y1="{f(top)}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
              f'<stop offset="0" stop-color="{col}"></stop><stop offset="0.55" stop-color="{col}" stop-opacity="0.9"></stop>'
              f'<stop offset="1" stop-color="#eedcae"></stop></linearGradient>')
        P = f'-20,{H + 6} {pts_str(prof)} 1620,{H + 6}'
        d += f'<clipPath id="bf-hc{i}"><polygon points="{P}"></polygon></clipPath>'
        hills += f'<polygon points="{P}" fill="url(#bf-h{i})"></polygon><g clip-path="url(#bf-hc{i})">'
        # light from the upper left: shadowed right flanks, lit left flanks, gullies
        sh = ''
        for (c, a, wl, wr) in peaks:
            sh += f'<polygon points="{f(c + 3)},{f(H + 4 - a)} {f(c + wr * 1.9)},{H + 4} {f(c + wr * 0.2)},{H + 4}" fill="{shade}" opacity="0.55"></polygon>'
            sh += f'<polygon points="{f(c - 3)},{f(H + 4 - a)} {f(c - wl * 0.9)},{f(H + 4 - a * 0.3)} {f(c - wl * 0.2)},{f(H + 4 - a * 0.2)}" fill="#f6e6bc" opacity="0.35"></polygon>'
        hills += f'<g filter="url(#bf-b12)">{sh}</g>'
        hills += f'<rect width="1600" height="{H + 6}" fill="#fff" filter="url(#bf-gul)" opacity="{[0.35, 0.45, 0.55][i]}"></rect>'
        if i == 2:
            hills += f'<rect width="1600" height="{H + 6}" fill="#fff" filter="url(#bf-tex)" opacity="0.7"></rect>'
        # haze lying at the foot of each range
        hills += f'<rect x="-40" y="{H - 70 + i * 12}" width="1680" height="{90 - i * 14}" fill="url(#bf-mistv)"></rect>'
        hills += '</g>'
        if i == 2:
            # a forested crest: overlapping crowns along the ridge, and a few pines
            crowns = ''
            for (x, y) in prof:
                if y < H - 3 and rnd.random() < 0.8:
                    r = rnd.uniform(1.6, 4.2)
                    crowns += f'M{f(x - r)},{f(y + r * 0.8)}a{f(r)},{f(r * 1.1)} 0 0 1 {f(2 * r)},0z'
            hills += f'<path d="{crowns}" fill="#56614a" filter="url(#bf-b1)"></path>'
        if i < 2:
            hills += f'<rect x="-40" y="{H - 30}" width="1680" height="40" fill="#f2e2b8" opacity="0.5" filter="url(#bf-b12)"></rect>'
    d += ('<linearGradient id="bf-mistv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3e3ba" stop-opacity="0"></stop>'
          '<stop offset="1" stop-color="#f3e3ba" stop-opacity="0.85"></stop></linearGradient>')
    d += '</defs>'
    b = d
    b += f'<rect width="1600" height="{H + 4}" fill="url(#bf-sky)"></rect>'
    b += f'<rect width="1600" height="{H + 4}" fill="url(#bf-sun)"></rect>'
    b += '<rect width="1600" height="700" fill="#fff" filter="url(#bf-cl)" mask="url(#bf-mcl)" opacity="0.45"></rect>'
    b += f'<g id="bf-hills">{hills}</g>'
    # far shore: reeds and low trees
    shore = ''
    x = -20.0
    while x < 1620:
        w = rnd.uniform(3, 9)
        h = rnd.uniform(1, 5) * (1.8 if 560 < x < 900 else 1)
        shore += f'{f(x)},{f(H - h * 0.5)} {f(x + w / 2)},{f(H - h)} '
        x += w
    b += f'<polygon points="-20,{H + 3} {shore}1620,{H + 3}" fill="#77775c" filter="url(#bf-b1)"></polygon>'
    # the pond
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="url(#bf-water)"></rect>'
    b += (f'<clipPath id="bf-wc"><rect y="{H + 2}" width="1600" height="{700 - H}"></rect></clipPath>'
          f'<g clip-path="url(#bf-wc)" opacity="0.55" filter="url(#bf-wav)"><use href="#bf-hills" transform="translate(0 {2 * H + 4}) scale(1 -1)"></use></g>')
    b += f'<ellipse cx="{SUN[0] + 40}" cy="560" rx="160" ry="150" fill="#fff0c8" opacity="0.18" filter="url(#bf-b20)"></ellipse>'
    b += f'<rect y="{H}" width="1600" height="{700 - H}" fill="#fff" filter="url(#bf-streak)" opacity="0.3"></rect>'
    b += f'<rect x="0" y="{H}" width="1600" height="3" fill="#fbefd0" opacity="0.55" filter="url(#bf-b1)"></rect>'
    # floating lotus pads, small and hazy far off, larger near
    pads = ''
    for _ in range(70):
        y = H + 10 + (rnd.random() ** 1.5) * 300
        x = rnd.uniform(0, 1600)
        if 900 < x < 1620 and 470 < y < 540:
            continue
        dep = (y - H) / (700 - H)
        r = 3 + dep * 44 * rnd.uniform(0.6, 1.2)
        cols = ['#5a6c45', '#4b5f3e', '#6b7a4c', '#55683f']
        col = cols[rnd.randrange(4)] if dep > 0.18 else '#8a8d6a'
        pads += f'<ellipse cx="{f(x + r * 0.1)}" cy="{f(y + r * 0.12)}" rx="{f(r * 1.05)}" ry="{f(r * (0.16 + dep * 0.32))}" fill="#2a3022" opacity="0.35"></ellipse>'
        pads += lotus_pad(x, y, r, 0.16 + dep * 0.32, rnd.uniform(0, 360), col, '#e8e0b0' if dep > 0.18 else '#e8dcb4')
    b += pads

    # ---- the pavilion
    FL_F, FL_B = 482, 438            # floor: front edge, back edge
    WL = FL_F + 48                   # waterline at the foundation
    k = (FL_F - FL_B) / (FL_F - H)
    cols_f = [930, 1505]
    cols_b = [c + (VPX - c) * k for c in cols_f]
    top_b = 192 + (H - 192) * k
    pav = ''
    pav += f'<rect x="896" y="{FL_F + 14}" width="724" height="34" fill="#7a7262"></rect>'
    joints = ''
    for row in range(2):
        yy = FL_F + 14 + row * 17
        xx = 896 + (row * 37) % 60
        while xx < 1620:
            joints += f'M{f(xx)},{f(yy)}v17'
            xx += rnd.uniform(44, 76)
        joints += f'M896,{f(yy + 17)}h724'
    pav += f'<path d="{joints}" stroke="#3a372f" stroke-width="1.3" opacity="0.65"></path>'
    pav += f'<rect x="896" y="{FL_F + 14}" width="724" height="34" fill="#fff" filter="url(#bf-tex)" opacity="0.45"></rect>'
    pav += f'<rect x="896" y="{FL_F + 14}" width="724" height="10" fill="#1e1a14" opacity="0.45" filter="url(#bf-b2)"></rect>'
    # floor
    pav += f'<polygon points="{cols_f[0] - 32},{FL_F} 1620,{FL_F} 1620,{FL_B} {f(cols_b[0] - 24)},{FL_B}" fill="#86664a"></polygon>'
    planks = ''
    for i in range(17):
        xf = 896 + i * 46
        planks += f'M{f(xf)},{FL_F}L{f(xf + (VPX - xf) * k)},{FL_B}'
    pav += f'<path d="{planks}" stroke="#57402c" stroke-width="1" opacity="0.55"></path>'
    pav += f'<polygon points="{cols_f[0] - 32},{FL_F} 1620,{FL_F} 1620,{FL_B} {f(cols_b[0] - 24)},{FL_B}" fill="#241a12" opacity="0.35" filter="url(#bf-b12)" transform="translate(140 -6)"></polygon>'
    pav += (f'<rect x="{cols_f[0] - 32}" y="{FL_F}" width="700" height="14" fill="#4a3424"></rect>'
            f'<rect x="{cols_f[0] - 32}" y="{FL_F}" width="700" height="1.6" fill="#e2c294" opacity="0.7"></rect>')
    # back railing
    rx0 = cols_b[0]
    bal = ''
    xx = rx0 + 9
    while xx < 1620:
        bal += f'M{f(xx)},{FL_B - 32}v24'
        xx += 12
    pav += (f'<path d="{bal}" stroke="#4a2a1d" stroke-width="2.2"></path>'
            f'<rect x="{f(rx0)}" y="{FL_B - 37}" width="{f(1620 - rx0)}" height="5" fill="#4a2a1d"></rect>'
            f'<rect x="{f(rx0)}" y="{FL_B - 37}" width="{f(1620 - rx0)}" height="1.2" fill="#d6b080" opacity="0.5"></rect>'
            f'<rect x="{f(rx0)}" y="{FL_B - 8}" width="{f(1620 - rx0)}" height="8" fill="#43261a"></rect>')
    # ceiling, back lintel, back columns
    pav += f'<polygon points="880,150 1620,150 1620,{f(top_b)} {f(cols_b[0] - 20)},{f(top_b)}" fill="#2e2119"></polygon>'
    raf = ''
    for i in range(30):
        xf = 880 + i * 26
        raf += f'M{f(xf)},192L{f(xf + (VPX - xf) * k)},{f(top_b)}'
    pav += f'<path d="{raf}" stroke="#5a4232" stroke-width="2.2" opacity="0.6"></path>'
    pav += f'<rect x="{f(cols_b[0] - 12)}" y="{f(top_b - 3)}" width="{f(1620 - cols_b[0])}" height="13" fill="#3e2419"></rect>'
    for c in cols_b:
        pav += (f'<rect x="{f(c - 7)}" y="{f(top_b)}" width="14" height="{f(FL_B - top_b)}" fill="url(#bf-col)" opacity="0.85"></rect>'
                f'<rect x="{f(c - 9)}" y="{FL_B - 6}" width="18" height="6" fill="#6a6456"></rect>')
    # roof: tiled slope with sun on its left, a row of half-round end tiles, dark eave underside, lintel
    eave = [(860, 118), (884, 134), (920, 146), (1000, 152), (1200, 157), (1400, 156), (1620, 152)]
    pav += f'<path d="M{pts_str(eave)} L1620,0 L1004,0 C962,40 902,88 860,118Z" fill="url(#bf-roof)"></path>'
    tiles = ''
    for i in range(42):
        x0 = 898 + i * 17.5
        top_x = 1004 + (x0 - 898) * 0.92
        tiles += f'M{f(x0)},{f(152 if x0 > 930 else 150)}C{f(x0 + 4)},100 {f(top_x - 8)},40 {f(top_x)},0'
    pav += f'<path d="{tiles}" stroke="#2c2c27" stroke-width="6" opacity="0.55" fill="none"></path>'
    pav += f'<path d="{tiles}" stroke="#c8bd9c" stroke-width="1.5" opacity="0.4" fill="none" transform="translate(-3.5 0)"></path>'
    pav += '<path d="M860,118C902,88 962,40 1004,0" fill="none" stroke="#2e2d28" stroke-width="9"></path><path d="M858,116C900,86 960,38 1002,-2" fill="none" stroke="#d8cba4" stroke-width="1.6" opacity="0.6"></path>'
    pav += f'<rect width="1600" height="160" fill="#fff" filter="url(#bf-tex)" opacity="0.35" clip-path="url(#bf-rfc)"></rect>'
    d_roof = f'<clipPath id="bf-rfc"><path d="M{pts_str(eave)} L1620,0 L1004,0 C962,40 902,88 860,118Z"></path></clipPath>'
    pav = d_roof + pav
    pav += f'<path d="M{pts_str(eave)} L1620,176 L1300,178 L1100,176 L960,170 L900,158 Z" fill="#2a1e17"></path>'
    ends = ''
    for i in range(42):
        x0 = 898 + i * 17.5 - 3.5
        if x0 > 1625:
            break
        yy = 150 + 6 * math.sin(min(1, (x0 - 860) / 160) * math.pi / 2)
        ends += f'M{f(x0 - 5)},{f(yy + 1)}a5,5 0 0 0 10,0z'
    pav += f'<path d="{ends}" fill="#3e3d37"></path><path d="{ends}" fill="none" stroke="#bfb393" stroke-width="0.8" opacity="0.5"></path>'
    rends = ''
    for i in range(46):
        x0 = 900 + i * 16
        rends += f'M{f(x0)},166a3,3 0 1 0 0.1,0z'
    pav += f'<path d="{rends}" fill="#7a5a40" opacity="0.8"></path>'
    pav += (f'<rect x="888" y="172" width="732" height="22" fill="#55301f"></rect><rect x="888" y="172" width="732" height="2" fill="#d8aa76" opacity="0.55"></rect>'
            f'<rect x="888" y="186" width="732" height="8" fill="#1c120c" opacity="0.45"></rect>')
    for c in cols_f:
        pav += (f'<rect x="{c - 10}" y="192" width="20" height="{FL_F - 192}" fill="url(#bf-col)"></rect>'
                f'<rect x="{c - 10}" y="192" width="20" height="{FL_F - 192}" fill="#fff" filter="url(#bf-gul)" opacity="0.25"></rect>'
                f'<path d="M{c - 15},{FL_F}L{c - 13},{FL_F - 9}L{c + 13},{FL_F - 9}L{c + 15},{FL_F}Z" fill="#8a8272"></path>'
                f'<rect x="{c - 13}" y="{FL_F - 9}" width="26" height="1.4" fill="#e8dcbc" opacity="0.6"></rect>')
    b += f'<g id="bf-pav">{pav}</g>'
    # its reflection
    b += (f'<clipPath id="bf-wc2"><rect x="860" y="{WL}" width="760" height="{700 - WL}"></rect></clipPath>'
          f'<g clip-path="url(#bf-wc2)" opacity="0.5" filter="url(#bf-wav)"><use href="#bf-pav" transform="translate(0 {2 * WL}) scale(1 -1)"></use></g>'
          f'<rect x="880" y="{WL}" width="740" height="4" fill="#f4e4bc" opacity="0.35" filter="url(#bf-b1)"></rect>')
    # warm light reaching in from the left
    b += f'<polygon points="880,192 1620,192 1620,{FL_F} 880,{FL_F}" fill="url(#bf-int)"></polygon>'
    # the sleeper on a reed mat
    SX, SY, SS = 1000, 462, 1.12
    mat = (f'<polygon points="{SX - 34},{SY + 13} {SX + 372},{SY + 13} {SX + 356},{SY - 14} {SX - 18},{SY - 14}" fill="#b89f68"></polygon>'
           f'<polygon points="{SX - 34},{SY + 13} {SX + 372},{SY + 13} {SX + 371},{SY + 10} {SX - 33},{SY + 10}" fill="#6e5a38"></polygon>')
    weave = ''
    for i in range(0, 41):
        xf = SX - 34 + i * 10.15
        weave += f'M{f(xf)},{SY + 12}L{f(xf + (VPX - xf) * 0.08 + 3)},{SY - 14}'
    mat += f'<path d="{weave}" stroke="#8a7448" stroke-width="0.7" opacity="0.5"></path>'
    mat += f'<ellipse cx="{SX + 170}" cy="{SY + 8}" rx="200" ry="10" fill="#2a1d12" opacity="0.5" filter="url(#bf-b6)"></ellipse>'
    b += mat
    b += f'<g transform="translate({SX} {SY}) scale({SS})">{sleeper()}</g>'

    # ---- the willow, backlit, framing the left
    trunk = ('M10,700 C34,600 66,520 112,430 C150,352 160,282 190,204 C212,146 246,92 296,40 L326,46 C288,96 262,150 246,212 '
             'C230,290 210,362 182,440 C156,520 146,600 156,700 Z')
    b += f'<path d="{trunk}" fill="#2c271f"></path>'
    b += f'<clipPath id="bf-tc"><path d="{trunk}"></path></clipPath><rect width="400" height="700" fill="#fff" filter="url(#bf-bark)" clip-path="url(#bf-tc)" opacity="0.5"></rect>'
    b += '<path d="M326,46C288,96 262,150 246,212C230,290 210,362 182,440" fill="none" stroke="#f2d49a" stroke-width="3" opacity="0.45" filter="url(#bf-b2)"></path>'
    branches = [('M300,40 C380,20 470,24 560,46 C620,60 680,58 760,46', 4), ('M246,120 C330,98 420,108 500,130', 2.6),
                ('M196,200 C140,170 90,150 20,150', 2.6), ('M326,46 C380,0 440,-10 520,-6', 3.4), ('M500,40 C560,10 640,4 720,10', 2)]
    for bd, w in branches:
        b += f'<path d="{bd}" fill="none" stroke="#2c271f" stroke-width="{w}"></path>'
    for depth, (n, col, op) in enumerate([(50, '#7d8a5a', 0.55), (60, '#4f5e34', 0.9)]):
        fr_stems, fr_leaves = '', ''
        for _ in range(n):
            x = rnd.uniform(0, 780)
            y = rnd.uniform(0, 50) if x > 280 else rnd.uniform(100, 180)
            st, lv = frond(rnd, x, y, rnd.uniform(110, 300) * (0.8 if depth == 0 else 1), rnd.uniform(-0.6, 0.6), 1.0, 0.8)
            fr_stems += st
            fr_leaves += lv
        b += f'<g opacity="{op}"><path d="{fr_stems}" fill="none" stroke="#3c4a2e" stroke-width="0.8"></path><path d="{fr_leaves}" fill="{col}"></path></g>'
    # light shafts from the sun through the willow
    rays = ''
    for (a0, a1, op) in [(28, 31, 0.16), (36, 38, 0.12), (44, 47.5, 0.14), (55, 57, 0.1), (20, 22, 0.1)]:
        L = 1100
        p1 = (SUN[0] + L * math.cos(math.radians(a0)), SUN[1] + L * math.sin(math.radians(a0)))
        p2 = (SUN[0] + L * math.cos(math.radians(a1)), SUN[1] + L * math.sin(math.radians(a1)))
        rays += f'<polygon points="{SUN[0]},{SUN[1]} {f(p1[0])},{f(p1[1])} {f(p2[0])},{f(p2[1])}" fill="#fff2cc" opacity="{op}"></polygon>'
    b += f'<g filter="url(#bf-b12)" mask="url(#bf-mray)">{rays}</g>'
    b = b.replace('</defs>', f'<radialGradient id="bf-rayg" cx="{SUN[0]}" cy="{SUN[1]}" r="900" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></radialGradient>'
                  '<mask id="bf-mray" maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"><rect width="1600" height="700" fill="url(#bf-rayg)"></rect></mask></defs>', 1)
    b += f'<ellipse cx="{SUN[0]}" cy="{SUN[1]}" rx="120" ry="110" fill="#fff6dc" opacity="0.35" filter="url(#bf-b20)"></ellipse>'
    b += '<path d="M0,520 C120,530 300,580 420,700 L0,700Z" fill="#26261d"></path>'
    b += '<rect width="1600" height="700" fill="url(#bf-vig)"></rect>' + grain_rect()

    # ---- animated layers
    layers = []
    mist = ('<defs><radialGradient id="bf-mist"><stop offset="0" stop-color="#f8edd0" stop-opacity="0.55"></stop>'
            '<stop offset="1" stop-color="#f8edd0" stop-opacity="0"></stop></radialGradient></defs>')
    for (cx, cy, rx, ry, dur, dl) in [(420, 302, 380, 22, 60, 0), (1000, 320, 420, 18, 80, -30), (700, 262, 260, 14, 70, -12)]:
        mist += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#bf-mist)" style="animation:hx-drift {dur}s ease-in-out {dl}s infinite"></ellipse>'
    layers.append(mist)
    sw = ''
    for i in range(14):
        x = rnd.uniform(380, 860)
        y = rnd.uniform(20, 60)
        st, lv = frond(rnd, x, y, rnd.uniform(150, 280), rnd.uniform(-0.4, 0.4), 1.1, 1)
        dur = rnd.uniform(5, 8)
        sw += (f'<g style="transform-box:fill-box;transform-origin:50% 0;animation:hx-butterfly-sway {f(dur)}s ease-in-out {f(-rnd.uniform(0, dur))}s infinite">'
               f'<path d="{st}" fill="none" stroke="#33402a" stroke-width="0.8"></path><path d="{lv}" fill="#5a6a3a"></path></g>')
    layers.append(sw)
    bdefs = '<defs>' + butterfly_defs('bf-y', '#efe3b4', '#2a2418', '#d27a3c') + butterfly_defs('bf-p', '#f3efe0', '#6a6a60', '#e0b060') + '</defs>'
    hero = (f'<g transform="translate(1092 336)"><g style="animation:hx-butterfly-a 13s ease-in-out infinite">'
            f'<g style="animation:hx-butterfly-bob 2.3s ease-in-out infinite"><g transform="scale(0.85)">{butterfly("bf-y", 1.1, 0)}</g></g></g></g>')
    WY = 420
    over = (f'<g style="animation:hx-butterfly-b 29s ease-in-out infinite"><g style="animation:hx-butterfly-bob 3.1s ease-in-out -1s infinite">'
            f'<g transform="translate(470 360) scale(0.6)">{butterfly("bf-p", 0.9, -0.3)}</g></g></g>')
    refl = f'<g transform="translate(0 {2 * WY}) scale(1 -1)" opacity="0.35">{over}</g>'
    layers.append(bdefs + refl + over + hero)
    return dict(base=b, layers=layers, holes={}, bg=META['bg'])
