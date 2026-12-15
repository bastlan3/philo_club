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
@keyframes hx-butterfly-c{0%,100%{transform:translate(0,0)}20%{transform:translate(-40px,-50px)}38%{transform:translate(-90px,-20px)}55%{transform:translate(-60px,30px)}72%{transform:translate(10px,-10px)}86%{transform:translate(30px,20px)}}
@keyframes hx-butterfly-bob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-9px) rotate(7deg)}}"""

H = 345            # far shore / horizon of the pond
VPX = 1180         # vanishing point x (eye level is H)
SUN = (360, 120)


def pts_str(pts):
    return ' '.join(f'{f(x)},{f(y)}' for x, y in pts)


# ------------------------------------------------------------------ landscape helpers
def leaf_path(x, y, ang, L, W):
    """A narrow willow leaf hanging from (x, y) at angle ang (degrees, 90 = straight down)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    tx, ty = x + ux * L, y + uy * L
    c1 = (x + ux * L * 0.35 + nx * W, y + uy * L * 0.35 + ny * W)
    c2 = (x + ux * L * 0.35 - nx * W, y + uy * L * 0.35 - ny * W)
    return f'M{f(x)},{f(y)}Q{f(c1[0])},{f(c1[1])} {f(tx)},{f(ty)}Q{f(c2[0])},{f(c2[1])} {f(x)},{f(y)}Z'


def frond(rnd, x, y, length, lean, leaf=1.0, dens=1.0):
    """A hanging willow frond from (x, y): thin stem path + streaming leaves path."""
    pts = []
    n = 14
    wob = rnd.uniform(0, 6)
    for k in range(n + 1):
        t = k / n
        pts.append((x + lean * t * t * length * 0.25 + math.sin(t * 3.4 + wob) * 3, y + length * t))
    stem = 'M' + ' '.join(f'{f(a)},{f(b)}' for a, b in pts[::2])
    leaves = ''
    t = 0.03
    side = 1
    while t < 0.99:
        kk = t * n
        i = min(n - 1, int(kk))
        px = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * (kk - i)
        py = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * (kk - i)
        L = (6 + 7 * math.sin(min(1, t * 1.25) * math.pi) ** 0.5) * leaf * rnd.uniform(0.7, 1.25)
        ang = 90 + side * rnd.uniform(6, 30) + lean * 8
        leaves += leaf_path(px, py, ang, L, L * rnd.uniform(0.12, 0.2))
        if rnd.random() < 0.3:
            leaves += leaf_path(px, py, 90 - side * rnd.uniform(4, 16), L * 0.8, L * 0.14)
        if rnd.random() < 0.75:
            side = -side
        t += rnd.uniform(0.012, 0.04) / dens
    return stem, leaves


def lotus_pad(x, y, r, persp, rot, col, rim, vein_op=0.22):
    """A floating lotus leaf: foreshortened disc with a notch, a lit far rim and faint radial veins."""
    pts = []
    for k in range(29):
        a = math.radians(rot + 8 + k * (344 / 28))
        rr = r * (1 + 0.045 * math.sin(k * 1.7 + rot))
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a) * persp))
    d = f'M{f(x)},{f(y)}L' + ' '.join(f'{f(a)},{f(b)}' for a, b in pts) + 'Z'
    o = f'<path d="{d}" fill="{col}"></path>'
    far = [p for p in pts if p[1] < y]
    if len(far) > 2:
        far.sort(key=lambda p: p[0])
        o += f'<path d="M{" ".join(f"{f(a)},{f(b)}" for a, b in far)}" fill="none" stroke="{rim}" stroke-width="{f(max(0.6, r * 0.045))}" stroke-opacity="0.5"></path>'
    if r > 12:
        v = ''
        for k in range(1, 28, 3):
            a, b = pts[k]
            v += f'M{f(x)},{f(y)}L{f(x + (a - x) * 0.9)},{f(y + (b - y) * 0.9)}'
        o += f'<path d="{v}" stroke="{rim}" stroke-opacity="{vein_op}" stroke-width="{f(max(0.4, r * 0.012))}" fill="none"></path>'
    return o


def lotus_leaf(rnd, x, yw, h, r, tilt, lean=0.0):
    """A lotus leaf standing on its stalk above the water: a shallow cup seen from a little above."""
    cx, cy = x + lean, yw - h
    o = (f'<path d="M{f(x)},{f(yw)}C{f(x + lean * 0.1)},{f(yw - h * 0.4)} {f(x + lean * 0.7)},{f(yw - h * 0.7)} {f(cx)},{f(cy + r * 0.1)}" '
         f'fill="none" stroke="#3f4b2c" stroke-width="{f(max(1.2, r * 0.06))}"></path>')
    pts = []
    for k in range(24):
        a = 2 * math.pi * k / 24
        rr = r * (1 + 0.06 * math.sin(k * 2.3 + x))
        pts.append((rr * math.cos(a), rr * math.sin(a) * 0.34))
    rim = catmull(pts)
    under = catmull([(px, py + (r * 0.22 if py > -r * 0.1 else 0)) for px, py in pts])
    g = f'<g transform="translate({f(cx)} {f(cy)}) rotate({f(tilt)})">'
    g += f'<path d="{under}" fill="#34432a"></path>'
    g += f'<path d="{rim}" fill="url(#bf-lotus)"></path>'
    v = ''
    for k in range(0, 24, 2):
        px, py = pts[k]
        v += f'M0,{f(r * 0.04)}L{f(px * 0.9)},{f(py * 0.9)}'
    g += f'<path d="{v}" stroke="#d6dcae" stroke-opacity="0.22" stroke-width="{f(max(0.4, r * 0.015))}" fill="none"></path>'
    g += f'<ellipse cx="0" cy="{f(r * 0.04)}" rx="{f(r * 0.07)}" ry="{f(r * 0.035)}" fill="#c9d29a" opacity="0.6"></ellipse>'
    g += f'<path d="M{f(-r)},0C{f(-r * 0.5)},{f(-r * 0.36)} {f(r * 0.5)},{f(-r * 0.36)} {f(r)},0" fill="none" stroke="#e4e6b4" stroke-opacity="0.45" stroke-width="{f(max(0.6, r * 0.03))}"></path>'
    return o + g + '</g>'


PETAL = 'M0,0C-{w},-{a} -{v},-{b} 0,-{l}C{v},-{b} {w},-{a} 0,0Z'


def lotus_flower(x, yw, h, s, lean=0.0, bud=False):
    """A lotus bloom (or bud) on its stalk."""
    cx, cy = x + lean, yw - h
    o = f'<path d="M{f(x)},{f(yw)}C{f(x)},{f(yw - h * 0.5)} {f(cx)},{f(cy + h * 0.3)} {f(cx)},{f(cy)}" fill="none" stroke="#45502f" stroke-width="{f(1.4 * s)}"></path>'
    o += f'<g transform="translate({f(cx)} {f(cy)}) scale({f(s)})">'
    if bud:
        o += '<path d="M0,2C-6,-2 -6,-12 0,-22C6,-12 6,-2 0,2Z" fill="url(#bf-petal)"></path><path d="M0,1C-2,-6 -2,-14 0,-21" fill="none" stroke="#b86a78" stroke-opacity="0.5" stroke-width="0.6"></path>'
        return o + '</g>'
    pet = lambda l, w: PETAL.format(l=f(l), w=f(w), v=f(w * 0.7), a=f(l * 0.35), b=f(l * 0.85))
    for ang, l, w, op in [(-62, 15, 6, 0.8), (62, 15, 6, 0.8), (-38, 18, 6.5, 0.9), (38, 18, 6.5, 0.9), (-14, 20, 6.5, 1), (14, 20, 6.5, 1)]:
        o += f'<path d="{pet(l, w)}" fill="url(#bf-petal)" opacity="{op}" transform="rotate({ang})"></path>'
    o += '<ellipse cx="0" cy="-5" rx="4.6" ry="2.4" fill="#e2c25a"></ellipse>'
    for ang in (-24, 0, 24):
        o += f'<path d="{pet(16, 6)}" fill="url(#bf-petal)" transform="translate(0 2) rotate({ang}) scale(1 0.85)"></path>'
    o += '<path d="M-5,-1C-3,-8 -1,-12 0,-15M5,-1C3,-8 1,-12 0,-15" fill="none" stroke="#c87888" stroke-opacity="0.35" stroke-width="0.6"></path>'
    return o + '</g>'


# ------------------------------------------------------------------ butterflies (top-down, body at origin, head up)
# a swallowtail (Papilio xuthus: pale yellow, black veins and borders, blue and orange spots by the tail)
SW_FORE = 'M0.8,-1.6C3,-8.4 10,-14 19.4,-15.6C20.6,-11.4 18.8,-4.8 15.4,-0.4C10.6,1 5,1 0.8,0.2Z'
SW_HIND = 'M0.8,0.4C6,0.2 11.8,1.4 13.2,5.4C13.8,9 11.4,12 8.8,13.2L8.2,20L6.2,13.8C3.8,14.8 1.8,11 0.8,6.8Z'
SW_MARK = ('M1.6,-2.8C5,-7.6 10,-11.8 15.6,-13.4M3,-1.2C6.6,-4.4 11,-7.2 16.4,-8.6M5.6,-0.4C8.6,-1.8 11.6,-2.8 15.2,-3'
           'M2,1.4C5,2.2 8.6,3.6 11.8,6.2M1.6,4.6C3.6,6.6 5.6,9 7,12')
SW_BORDER = 'M19.4,-15.6C20.6,-11.4 18.8,-4.8 15.4,-0.4M13.2,5.4C13.8,9 11.4,12 8.8,13.2'
# a small white (Pieris: rounded wings, grey tips, one dark spot)
PW_FORE = 'M0.8,-1.4C2.6,-7.6 8.6,-12.4 14.6,-12.6C16.4,-9.6 15.6,-4.6 13,-0.8C9,0.6 4.6,0.8 0.8,0.2Z'
PW_HIND = 'M0.8,0.4C5.4,0 10.4,1.4 11.6,5C12,8.6 9,11.2 5.6,11.2C3,10.8 1.4,8 0.8,5Z'
BF_BODY = 'M0,-6.6C1,-6.6 1.3,-4 1,-1C0.9,3 0.7,8 0,10.4C-0.7,8 -0.9,3 -1,-1C-1.3,-4 -1,-6.6 0,-6.6Z'
BF_ANT = 'M-0.3,-6.4C-1.4,-10 -2.6,-12.4 -4,-13.6M0.3,-6.4C1.4,-10 2.6,-12.4 4,-13.6'


def wing_defs():
    sw = ('<g id="bf-ws"><path d="' + SW_HIND + '" fill="#e9dca8"></path><path d="' + SW_FORE + '" fill="#f1e6b8"></path>'
          '<path d="' + SW_MARK + '" fill="none" stroke="#231d14" stroke-width="1.15" stroke-linecap="round"></path>'
          '<path d="' + SW_BORDER + '" fill="none" stroke="#231d14" stroke-width="2.6"></path>'
          '<path d="M18.6,-12.6l.1,1.6M17.8,-8l.1,1.6M16.4,-3.6l.1,1.4M12.2,8.4l.6,1.2" stroke="#f1e6b8" stroke-width="1"></path>'
          '<path d="M9,11.4C10.6,10.6 11.8,9.4 12.4,8" fill="none" stroke="#5a78a8" stroke-width="1.2"></path>'
          '<circle cx="3.6" cy="11.6" r="1.3" fill="#d86a2c"></circle></g>')
    pw = ('<g id="bf-wp"><path d="' + PW_HIND + '" fill="#ece8d8"></path><path d="' + PW_FORE + '" fill="#f6f3e6"></path>'
          '<path d="M14.6,-12.6C16.4,-9.6 15.6,-6 14.6,-4.6C12,-7 10.6,-10 10,-12.4Z" fill="#5c5a52"></path>'
          '<circle cx="9.2" cy="-5.2" r="1.2" fill="#4a4840"></circle><path d="M1.2,-1C3,-3 5,-4.4 7,-5" stroke="#b8b4a0" stroke-width="0.6" fill="none"></path></g>')
    return sw + pw


def butterfly(wing, flap, delay, body='#231d14'):
    """One butterfly at the origin; each wing pair flaps as scaleX around the body."""
    anim = f'animation:{flap} infinite;animation-delay:{f(delay)}s'
    return (f'<g style="{anim}"><use href="#{wing}"></use></g>'
            f'<g transform="scale(-1 1)"><g style="{anim}"><use href="#{wing}"></use></g></g>'
            f'<path d="{BF_BODY}" fill="{body}"></path><path d="{BF_ANT}" fill="none" stroke="{body}" stroke-width="0.5"></path>')


# ------------------------------------------------------------------ the sleeper (local coords: floor contact y=0, head at left)
ROBE = [(44, -36), (46, -50), (54, -62), (62, -72), (70, -82), (80, -88), (94, -86), (110, -78), (128, -68), (146, -61),
        (162, -59), (180, -62), (198, -63), (216, -58), (236, -50), (256, -45), (270, -42), (284, -36), (293, -28), (297, -18),
        (296, -7), (290, 2), (260, 5), (220, 6), (180, 6), (140, 5), (100, 4), (64, 3), (46, -6)]
SLEEVE_R = [(72, -87), (96, -85), (120, -78), (142, -70), (160, -66), (178, -60), (194, -50), (204, -40), (206, -32), (198, -25),
            (188, -17), (178, -12), (168, -15), (160, -25), (150, -40), (136, -54), (116, -64), (96, -72), (80, -79)]
SLEEVE_L = [(56, -60), (44, -59), (31, -51), (19, -41), (11, -30), (7, -19), (11, -11), (24, -9), (37, -14), (47, -23), (54, -35), (58, -48)]
FOREARM = [(16, -35), (23, -47), (30, -60), (36, -70), (44, -69), (40, -57), (33, -44), (28, -33)]
HAND_L = [(35, -71), (39, -78), (45, -83), (52, -83), (54, -78), (50, -72), (44, -67), (38, -65)]
HAND_R = [(199, -34), (207, -35), (213, -30), (216, -22), (215, -15), (211, -14), (207, -20), (201, -26)]
SHOE_A = [(290, -12), (300, -13), (310, -10), (318, -7), (323, -8), (321, -3), (312, 1), (296, 1), (289, -4)]
SHOE_B = [(292, -24), (302, -25), (311, -21), (317, -16), (312, -12), (298, -12), (291, -17)]
# head, drawn upright around its centre, then tilted onto the hand
FACE = [(6, -14), (-2, -15), (-10, -11), (-13, -3), (-12, 5), (-8, 11), (-2, 14.5), (3, 15.5), (7, 12.5), (9.6, 7), (10.6, 1), (10.8, -4), (9, -10)]
HAIR = [(-13, -1), (-12.6, -9), (-7, -15.4), (1, -16.8), (7.6, -14.4), (10, -9.6), (6, -10.4), (0.6, -9.6), (-4, -7), (-7.4, -2), (-9, 3.6), (-12, 3.6)]
BUN = [(-7, -15), (-5.4, -20), (-0.6, -21.6), (3.6, -19.4), (3.6, -15)]
BEARD = [(1.6, 10.4), (5.4, 10), (8.4, 11.6), (8.2, 15.6), (6.4, 20), (3.6, 24.6), (2.2, 19.6), (0.6, 15)]


def poly(pts):
    return catmull(pts)


def soft_folds(folds, dark='#4f4a3e', light='#fff4da', w=3.2, op=0.34):
    return ''.join(f'<path d="{d}" stroke="{dark}" stroke-opacity="{op}" stroke-width="{w}" fill="none" stroke-linecap="round" filter="url(#bf-b1)"></path>'
                   f'<path d="{d}" stroke="{light}" stroke-opacity="{op * 1.3:.2f}" stroke-width="{w * 0.5:.1f}" fill="none" stroke-linecap="round" '
                   f'transform="translate(-2 -1.4)" filter="url(#bf-b1)"></path>' for d in folds)


def sleeper():
    o = ''
    # a lacquered ear-cup by the bolster, and the bolster under the left elbow
    o += ('<ellipse cx="-22" cy="7" rx="9" ry="3.4" fill="#1c1210"></ellipse><ellipse cx="-22" cy="5.6" rx="7.4" ry="2.4" fill="#8a2c1c"></ellipse>'
          '<path d="M-32,5.4h3M-15,5.4h3" stroke="#1c1210" stroke-width="2"></path><ellipse cx="-23" cy="5.2" rx="3.6" ry="1" fill="#d27a50" opacity="0.5"></ellipse>')
    o += ('<ellipse cx="26" cy="-10" rx="31" ry="11" fill="url(#bf-bol)"></ellipse>'
          '<ellipse cx="-4" cy="-10" rx="4.5" ry="10.5" fill="#2b3a33"></ellipse><ellipse cx="-4" cy="-10" rx="2" ry="5" fill="#a08a50" opacity="0.6"></ellipse>'
          '<path d="M-3,-19C10,-22 40,-22 54,-17" fill="none" stroke="#b7c7b0" stroke-opacity="0.45" stroke-width="1.6" filter="url(#bf-b1)"></path>')
    # the feet, behind the hem
    o += f'<path d="{poly(SHOE_B)}" fill="#1e1813"></path>'
    o += f'<path d="{poly(SHOE_A)}" fill="#2a221b"></path><path d="M298,-12C306,-13 313,-10 319,-7" fill="none" stroke="#8a7a62" stroke-width="1" stroke-opacity="0.6"></path>'
    body = poly(ROBE)
    o += f'<path d="{body}" fill="url(#bf-robe)"></path>'
    o += f'<clipPath id="bf-bc"><path d="{body}"></path></clipPath><g clip-path="url(#bf-bc)">'
    # modelling: the front in shadow, lit back, shoulder, hip and the bent knee
    o += ('<g filter="url(#bf-b6)">'
          '<ellipse cx="170" cy="4" rx="150" ry="16" fill="#5d574a" opacity="0.75"></ellipse>'
          '<path d="M150,-56C168,-40 186,-26 226,-16" stroke="#6f6857" stroke-width="12" fill="none" opacity="0.55"></path>'
          '<path d="M262,-34C268,-20 272,-8 270,6" stroke="#665f4f" stroke-width="10" fill="none" opacity="0.6"></path>'
          '<path d="M78,-86C110,-78 140,-62 170,-62C200,-62 230,-52 288,-34" stroke="#fdf3da" stroke-width="10" fill="none" opacity="0.8"></path>'
          '<ellipse cx="206" cy="-50" rx="30" ry="8" fill="#fff8e4" opacity="0.6"></ellipse>'
          '<ellipse cx="250" cy="-30" rx="20" ry="10" fill="#fff8e4" opacity="0.45"></ellipse>'
          '</g>')
    o += soft_folds(['M168,-58C192,-44 216,-36 254,-36', 'M200,-58C212,-42 222,-26 226,4', 'M232,-48C246,-40 256,-34 264,-24',
                     'M282,-32C285,-20 286,-8 284,3', 'M186,-30C198,-18 208,-6 210,5', 'M240,-20C250,-10 254,-2 256,5', 'M266,-38C276,-30 282,-22 286,-12'])
    o += ('<path d="M60,-74C72,-62 92,-46 114,-34C130,-26 144,-20 156,-16" fill="none" stroke="#4a3022" stroke-width="6"></path>'
          '<path d="M58,-70C70,-58 90,-42 112,-30" fill="none" stroke="#f6ecd4" stroke-width="1.2" stroke-opacity="0.8"></path>'
          '<path d="M158,-61C153,-40 152,-20 156,7L167,7C163,-20 164,-40 170,-62Z" fill="#5a3a26"></path>'
          '<path d="M160,-58C156,-40 155,-22 158,5" fill="none" stroke="#c49a62" stroke-opacity="0.45" stroke-width="1"></path>'
          '<path d="M292,-30C296,-18 297,-8 292,3" fill="none" stroke="#4a3022" stroke-width="5"></path>'
          '</g>')
    o += '<path d="M166,-8C170,-2 170,2 168,5" stroke="#5a3a26" stroke-width="1.4" fill="none"></path><circle cx="168" cy="3" r="3.2" fill="#a7bc9f"></circle><circle cx="168" cy="3" r="1" fill="#5d7462"></circle>'
    # the bamboo book slipping from the right hand: a rolled bundle and a run of slips spread on the mat
    slats = ''
    for i in range(26):
        x = 226 + i * 2.8
        slats += f'M{f(x)},{f(-3.6 + i * 0.1)}L{f(x - 1.4)},{f(8.8 + i * 0.05)}'
    o += ('<path d="M224,-4L300,-1L299,10L222,9Z" fill="#cdb37c"></path>'
          f'<path d="{slats}" stroke="#7d6640" stroke-width="0.55" stroke-opacity="0.8"></path>'
          '<path d="M223,0L300,3M222,5.6L299,7.4" stroke="#4a3626" stroke-width="0.7"></path>'
          '<path d="M224,-4L300,-1" stroke="#efdcaa" stroke-width="0.8" stroke-opacity="0.8"></path>'
          '<path d="M210,-9C205,-9 203,9 209,10L228,10C232,9 232,-9 226,-9Z" fill="#b89d68"></path>'
          '<ellipse cx="208.4" cy="0.4" rx="4.2" ry="9.2" fill="#d8c08a"></ellipse>'
          '<path d="M208.4,-6C206,-3 206,4 208.4,7C210.4,4 210.4,-2 208.4,-4" fill="none" stroke="#7d6640" stroke-width="0.6"></path>'
          '<path d="M214,-12L222,-6L224,-9Z" fill="#cdb37c"></path>')
    # right arm in its wide sleeve, hanging like a folded wing over the front of the robe
    sr = poly(SLEEVE_R)
    o += f'<path d="{sr}" fill="url(#bf-sleeve)"></path>'
    o += f'<clipPath id="bf-src"><path d="{sr}"></path></clipPath><g clip-path="url(#bf-src)">'
    o += ('<g filter="url(#bf-b2)"><path d="M120,-62C140,-50 156,-36 172,-16" stroke="#6f6857" stroke-width="10" fill="none" opacity="0.5"></path>'
          '<path d="M78,-86C110,-80 150,-70 190,-50" stroke="#fff8e4" stroke-width="7" fill="none" opacity="0.7"></path></g>')
    o += soft_folds(['M150,-62C160,-48 168,-34 172,-16', 'M164,-60C174,-48 182,-36 186,-22', 'M110,-74C130,-66 150,-60 168,-58', 'M178,-56C186,-48 192,-40 196,-30'], w=2.4)
    o += '<path d="M206,-32L198,-25L188,-17L178,-12" fill="none" stroke="#4a3022" stroke-width="6"></path></g>'
    o += f'<path d="{poly(HAND_R)}" fill="url(#bf-skin2)"></path><path d="M209,-26C211,-22 212,-19 212,-16M206,-24C207,-21 208,-19 208,-17" fill="none" stroke="#8d5f42" stroke-width="0.6" stroke-opacity="0.7"></path>'
    # left arm: sleeve fallen back to the elbow, bare forearm, hand under the cheek
    sl = poly(SLEEVE_L)
    o += f'<path d="{sl}" fill="url(#bf-sleeve)"></path>'
    o += soft_folds(['M44,-56C34,-46 24,-32 20,-14', 'M52,-48C42,-36 34,-24 30,-12'], w=2.4)
    o += '<path d="M11,-30C16,-36 22,-40 28,-42" fill="none" stroke="#4a3022" stroke-width="5"></path>'
    o += f'<path d="{poly(FOREARM)}" fill="url(#bf-skin2)"></path><path d="M38,-66C34,-56 30,-46 26,-36" fill="none" stroke="#f0cfa4" stroke-width="1.2" stroke-opacity="0.5" filter="url(#bf-b1)"></path>'
    o += f'<path d="{poly(HAND_L)}" fill="url(#bf-skin2)"></path>'
    # the head, tilted onto the hand
    o += '<path d="M56,-80C60,-82 66,-82 70,-80L68,-70C64,-68 60,-68 57,-70Z" fill="#b98a64"></path>'
    o += '<g transform="translate(55 -92) rotate(-28)">'
    o += f'<path d="{poly(FACE)}" fill="url(#bf-skin)"></path>'
    o += ('<g filter="url(#bf-b1)"><ellipse cx="4.6" cy="-3" rx="4.2" ry="2.2" fill="#8a5c40" opacity="0.4"></ellipse>'
          '<ellipse cx="-3" cy="7" rx="6" ry="5" fill="#8a5c40" opacity="0.35"></ellipse><ellipse cx="-2" cy="-9" rx="7" ry="3" fill="#f6d8ae" opacity="0.6"></ellipse>'
          '<ellipse cx="7" cy="4" rx="2" ry="2.6" fill="#c07858" opacity="0.35"></ellipse></g>')
    o += f'<path d="{poly(HAIR)}" fill="#201a15"></path><path d="{poly(BUN)}" fill="#201a15"></path>'
    o += '<path d="M-6,-13C-2,-15.6 3,-16 7,-13.6M-4,-18.6C-2,-20.4 1,-20.6 3,-19.4" fill="none" stroke="#8a7a66" stroke-width="0.8" stroke-opacity="0.6"></path>'
    o += '<path d="M-11,-18.6L9,-19.6" stroke="#c4a364" stroke-width="1.1" stroke-linecap="round"></path>'
    o += ('<path d="M-9.6,-1.6C-11,0 -10.6,3 -8.6,3.6C-7.6,2 -7.6,-0.6 -9.6,-1.6Z" fill="#b07a58"></path>'
          '<path d="M1.6,-2.8C3.6,-1.6 6,-1.6 8,-2.8" fill="none" stroke="#3a2a20" stroke-width="0.9" stroke-linecap="round"></path>'
          '<path d="M1.4,-6.4C4,-7.4 6.6,-7.4 9,-6.4" fill="none" stroke="#3a2c22" stroke-width="0.8" stroke-opacity="0.55"></path>'
          '<path d="M10.4,-1.6C11.4,1 11.4,3 9.8,4" fill="none" stroke="#9a6a4a" stroke-width="0.7"></path>')
    o += f'<path d="{poly(BEARD)}" fill="#4a443c" opacity="0.92"></path><path d="M3,8.4C5.6,7.2 8.4,7.6 10,8.8" fill="none" stroke="#4a443c" stroke-width="1.3"></path>'
    o += '</g>'
    return o


# ------------------------------------------------------------------ scene
def range_profile(rnd, peaks, base, rough, step=4):
    """Mountain profile: rounded, asymmetric peaks with shoulders, sub-peaks and fractal roughness."""
    ph = [rnd.uniform(0, 6.3) for _ in range(5)]
    allp = []
    for (c, a, wl, wr) in peaks:
        allp.append((c, a, wl, wr))
        for _ in range(2):
            sd = rnd.choice((-1, 1))
            allp.append((c + sd * rnd.uniform(0.7, 1.3) * (wr if sd > 0 else wl), a * rnd.uniform(0.38, 0.68), wl * 0.55, wr * 0.55))
    amax = max(a for _, a, _, _ in peaks)
    out = []
    x = -20
    while x <= 1620:
        h = 0.0
        for (c, a, wl, wr) in allp:
            dd = abs(x - c) / (wl if x < c else wr)
            h = max(h, a * math.exp(-dd ** 1.85), a * 0.4 * math.exp(-(dd / 2.6) ** 2))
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
<stop offset="0" stop-color="#f0deb0"></stop><stop offset="0.1" stop-color="#dfcc9c"></stop><stop offset="0.45" stop-color="#9c9470"></stop><stop offset="1" stop-color="#3b3a2a"></stop></linearGradient>
<linearGradient id="bf-robe" x1="0" y1="-88" x2="0" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#efe3c4"></stop><stop offset="0.45" stop-color="#d4c6a3"></stop><stop offset="1" stop-color="#8e8670"></stop></linearGradient>
<linearGradient id="bf-sleeve" x1="0" y1="-86" x2="0" y2="4" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#f3e8cb"></stop><stop offset="0.6" stop-color="#d0c3a0"></stop><stop offset="1" stop-color="#9c937b"></stop></linearGradient>
<linearGradient id="bf-skin" x1="-12" y1="-14" x2="10" y2="14" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#e8c094"></stop><stop offset="1" stop-color="#b07e5a"></stop></linearGradient>
<linearGradient id="bf-skin2" x1="0" y1="-80" x2="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#deb48a"></stop><stop offset="1" stop-color="#a87656"></stop></linearGradient>
<linearGradient id="bf-bol" x1="0" y1="-21" x2="0" y2="1" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#6f8a78"></stop><stop offset="1" stop-color="#2b3a32"></stop></linearGradient>
<linearGradient id="bf-col" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b0704a"></stop><stop offset="0.25" stop-color="#7e3f28"></stop><stop offset="0.7" stop-color="#4a2218"></stop><stop offset="1" stop-color="#2e140e"></stop></linearGradient>
<linearGradient id="bf-roof" x1="0" y1="0" x2="1600" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0.55" stop-color="#8a8572"></stop><stop offset="0.8" stop-color="#55544a"></stop><stop offset="1" stop-color="#3a3a34"></stop></linearGradient>
<linearGradient id="bf-lotus" x1="0" y1="-1" x2="0" y2="1" gradientUnits="objectBoundingBox"><stop offset="0" stop-color="#8ea464"></stop><stop offset="1" stop-color="#5b7442"></stop></linearGradient><linearGradient id="bf-petal" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#f8efe2"></stop><stop offset="0.6" stop-color="#f1cfcc"></stop><stop offset="1" stop-color="#d9798c"></stop></linearGradient><linearGradient id="bf-int" x1="900" y1="0" x2="1620" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff0c8" stop-opacity="0.5"></stop><stop offset="0.45" stop-color="#fff0c8" stop-opacity="0.12"></stop><stop offset="1" stop-color="#fff0c8" stop-opacity="0"></stop></linearGradient>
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
        # light from the upper left: an offset darker copy leaves lit rims on the left-facing slopes
        hills += f'<polygon points="{P}" fill="{shade}" opacity="0.75" transform="translate({9 - i * 2} {4 - i})" filter="url(#bf-b{"6" if i == 0 else "2"})"></polygon>'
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
    b += f'<g filter="url(#bf-b1)" opacity="0.9">{pads}</g>'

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
    pav += f'<path d="{tiles}" stroke="#2c2c27" stroke-width="6" opacity="0.4" fill="none" filter="url(#bf-b1)"></path>'
    pav += f'<path d="{tiles}" stroke="#c8bd9c" stroke-width="1.6" opacity="0.3" fill="none" transform="translate(-3.5 0)" filter="url(#bf-b1)"></path>'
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
    b += f'<ellipse cx="1090" cy="420" rx="190" ry="80" fill="#ffe8b4" opacity="0.16" filter="url(#bf-b20)"></ellipse>'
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

    # standing lotus leaves, blooms and buds
    lot = ''
    for (x, yw, h, r, tilt, lean) in [(1590, 640, 90, 46, -6, -10), (1400, 620, 70, 40, 5, 6), (1520, 600, 100, 34, -8, -14), (1340, 650, 50, 44, 3, 0),
                                      (1460, 575, 56, 26, 9, 4), (1250, 600, 30, 30, -2, 0), (880, 560, 70, 30, -7, 8), (960, 590, 40, 36, 4, 0),
                                      (700, 420, 26, 12, -4, 2), (760, 414, 18, 9, 6, 0), (610, 432, 30, 14, 3, 0), (1600, 545, 64, 22, 6, -6)]:
        lot += lotus_leaf(rnd, x, yw, h, r, tilt, lean)
    lot += lotus_flower(1466, 620, 120, 1.35, -14)
    lot += lotus_flower(1548, 586, 150, 0.95, 8, bud=True)
    lot += lotus_flower(904, 590, 108, 1.0, 6)
    lot += lotus_flower(734, 424, 40, 0.5, 4, bud=True)
    b += lot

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
        b += (f'<g opacity="{op}"{" filter=\"url(#bf-b1)\"" if depth == 0 else ""}><path d="{fr_stems}" fill="none" stroke="#3c4a2e" stroke-width="0.6" stroke-opacity="0.5"></path>'
              f'<path d="{fr_leaves}" fill="{col}"></path></g>')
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
               f'<path d="{lv}" fill="{rnd.choice(("#5a6a3a", "#66753e", "#4f6036"))}"></path></g>')
    layers.append(sw)
    fl = 'hx-butterfly-flap 1.15s ease-in-out'
    flw = 'hx-butterfly-flap .7s ease-in-out'
    bf = '<defs>' + wing_defs() + '</defs>'
    # the one at his face: a slow wandering hover
    hero = (f'<g transform="translate(1096 330)"><g style="animation:hx-butterfly-a 13s ease-in-out infinite">'
            f'<g style="animation:hx-butterfly-bob 2.3s ease-in-out infinite"><g transform="scale(0.9)">{butterfly("bf-ws", fl, 0)}</g></g></g></g>')
    # one crossing low over the water, mirrored in it
    WY = 430
    over = (f'<g style="animation:hx-butterfly-b 29s ease-in-out infinite"><g style="animation:hx-butterfly-bob 3.1s ease-in-out -1s infinite">'
            f'<g transform="translate(470 372) scale(0.62)">{butterfly("bf-ws", fl, -0.4)}</g></g></g>')
    refl = f'<g transform="translate(0 {2 * WY}) scale(1 -1)" opacity="0.3">{over}</g>'
    whites = ''
    for (x, y, sc, path, dur, dl, bob) in [(1430, 470, 0.55, 'c', 23, -6, 2.6), (1500, 420, 0.45, 'c', 31, -19, 1.9), (300, 400, 0.42, 'b', 41, -12, 2.2)]:
        whites += (f'<g style="animation:hx-butterfly-{path} {dur}s ease-in-out {dl}s infinite"><g style="animation:hx-butterfly-bob {bob}s ease-in-out {f(dl / 3)}s infinite">'
                   f'<g transform="translate({x} {y}) scale({sc})">{butterfly("bf-wp", flw, dl / 7)}</g></g></g>')
    layers.append(bf + refl + over + whites + hero)
    return dict(base=b, layers=layers, holes={}, bg=META['bg'])
