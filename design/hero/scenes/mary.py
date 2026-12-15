"""Mary's room: hero scene. `scene(rnd)` returns the dict that gen.py renders."""
import math

from common import *


# @keyframes used only by this scene. New ones are named hx-mary-*.
KEYFRAMES = """@keyframes hx-red{0%,28%{opacity:0}48%,80%{opacity:1}100%{opacity:0}}
@keyframes hx-tvf{0%,100%{opacity:.55}9%{opacity:.72}17%{opacity:.5}31%{opacity:.8}44%{opacity:.6}58%{opacity:.86}71%{opacity:.52}86%{opacity:.74}}@keyframes hx-birdsh{0%{transform:translate(0,0);opacity:0}1%{opacity:1}7%{transform:translate(-420px,150px);opacity:1}8%,100%{transform:translate(-420px,150px);opacity:0}}"""


# ---- Mary's room detail helpers
# photopic luminous efficiency V(lambda), 400..700 nm every 25 nm (CIE 1924)
V_LAMBDA = [(400, 0.0004), (425, 0.0073), (450, 0.038), (475, 0.1126), (500, 0.323), (525, 0.7932), (550, 0.995),
            (575, 0.9154), (600, 0.631), (625, 0.321), (650, 0.107), (675, 0.0232), (700, 0.0041)]
# CIE 1931 spectral locus (x, y) at selected wavelengths, for the horseshoe
LOCUS = [(0.1741, 0.0050), (0.1666, 0.0089), (0.1440, 0.0297), (0.1241, 0.0578), (0.0913, 0.1327), (0.0687, 0.2007),
         (0.0454, 0.2950), (0.0235, 0.4127), (0.0082, 0.5384), (0.0139, 0.7502), (0.0743, 0.8338), (0.1547, 0.8059),
         (0.2296, 0.7543), (0.3016, 0.6923), (0.3731, 0.6245), (0.4441, 0.5547), (0.5125, 0.4866), (0.5752, 0.4242),
         (0.6270, 0.3725), (0.6658, 0.3340), (0.6915, 0.3083), (0.7079, 0.2920), (0.7347, 0.2653)]


def spectrum_chart(x, y, w, h):
    """A framed print on the wall: the visible spectrum as Mary would see it (luminance only),
    wavelength ticks, the V(lambda) curve beneath, and the CIE horseshoe to the right."""
    o = (f'<rect x="{x - 10}" y="{y - 10}" width="{w + 20}" height="{h + 20}" fill="#1e1e1d"></rect>'
         f'<rect x="{x - 7}" y="{y - 7}" width="{w + 14}" height="{h + 14}" fill="#dcdcd9"></rect>'
         f'<rect x="{x - 10}" y="{y + h + 10}" width="{w + 20}" height="5" fill="#000" opacity="0.25" filter="url(#mr-b3)"></rect>')
    sw = w * 0.6; sh = h * 0.2; sx, sy = x + 10, y + 14
    stops = ''.join(f'<stop offset="{(l - 400) / 300:.3f}" stop-color="#{int(24 + 205 * v ** 0.42):02x}{int(24 + 205 * v ** 0.42):02x}{int(23 + 203 * v ** 0.42):02x}"></stop>'
                    for l, v in V_LAMBDA)
    o += (f'<defs><linearGradient id="mr-spec" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient></defs>'
          f'<rect x="{sx}" y="{sy}" width="{f(sw)}" height="{f(sh)}" fill="url(#mr-spec)"></rect>'
          f'<rect x="{sx}" y="{sy}" width="{f(sw)}" height="{f(sh)}" fill="none" stroke="#3a3a38" stroke-width="0.8"></rect>')
    for l in range(400, 701, 50):
        tx = sx + sw * (l - 400) / 300
        o += (f'<line x1="{f(tx)}" y1="{f(sy + sh)}" x2="{f(tx)}" y2="{f(sy + sh + 4)}" stroke="#3a3a38" stroke-width="0.8"></line>'
              f'<text x="{f(tx)}" y="{f(sy + sh + 11)}" font-family="Helvetica, Arial, sans-serif" font-size="6.4" fill="#4a4a48" text-anchor="middle">{l}</text>')
    # V(lambda) plot
    py0 = sy + sh + 20; ph = h - (py0 - y) - 14
    pts = ' '.join(f'{f(sx + sw * (l - 400) / 300)},{f(py0 + ph - ph * v)}' for l, v in V_LAMBDA)
    o += (f'<line x1="{sx}" y1="{f(py0 + ph)}" x2="{f(sx + sw)}" y2="{f(py0 + ph)}" stroke="#5a5a58" stroke-width="0.7"></line>'
          f'<line x1="{sx}" y1="{f(py0)}" x2="{sx}" y2="{f(py0 + ph)}" stroke="#5a5a58" stroke-width="0.7"></line>'
          f'<polyline points="{pts}" fill="none" stroke="#2a2a29" stroke-width="1.3" stroke-linejoin="round"></polyline>'
          f'<text x="{f(sx + sw / 2)}" y="{f(y + h - 2)}" font-family="Helvetica, Arial, sans-serif" font-size="6.4" fill="#4a4a48" text-anchor="middle">wavelength (nm)</text>')
    # CIE 1931 horseshoe
    cx0 = x + w * 0.68; cw = w * 0.3; cy0 = y + h - 10; ch = h * 0.86
    P = [(cx0 + cw * lx / 0.75, cy0 - ch * ly / 0.85) for lx, ly in LOCUS]
    d = 'M ' + ' L '.join(f'{f(a)},{f(b)}' for a, b in P) + ' Z'
    o += (f'<path d="{d}" fill="#c9c9c6" stroke="#2a2a29" stroke-width="1" stroke-linejoin="round"></path>'
          f'<circle cx="{f(cx0 + cw * 0.3127 / 0.75)}" cy="{f(cy0 - ch * 0.329 / 0.85)}" r="1.6" fill="#2a2a29"></circle>'
          f'<line x1="{f(cx0)}" y1="{f(cy0)}" x2="{f(cx0 + cw)}" y2="{f(cy0)}" stroke="#5a5a58" stroke-width="0.6"></line>'
          f'<line x1="{f(cx0)}" y1="{f(cy0)}" x2="{f(cx0)}" y2="{f(cy0 - ch)}" stroke="#5a5a58" stroke-width="0.6"></line>')
    return o


def bookshelf(rnd, x0, x1, y, depth=10):
    o = (f'<rect x="{x0 - 6}" y="{y}" width="{x1 - x0 + 12}" height="7" fill="#3a3a38"></rect>'
         f'<rect x="{x0 - 6}" y="{y}" width="{x1 - x0 + 12}" height="1.4" fill="#c9c9c6" opacity="0.6"></rect>'
         f'<rect x="{x0 - 6}" y="{y + 7}" width="{x1 - x0 + 12}" height="8" fill="#000" opacity="0.22" filter="url(#mr-b3)"></rect>')
    x = x0
    while x < x1 - 10:
        if rnd.random() < 0.12 and x < x1 - 60:          # a small horizontal stack
            for k in range(rnd.randint(2, 4)):
                bw = rnd.uniform(40, 56); bh = rnd.uniform(6, 9)
                g = int(rnd.uniform(70, 170))
                o += f'<rect x="{f(x)}" y="{f(y - (k + 1) * bh)}" width="{f(bw)}" height="{f(bh - 0.6)}" fill="#{g:02x}{g:02x}{g - 2:02x}"></rect>'
            x += 60
            continue
        bw = rnd.uniform(7, 16); bh = rnd.uniform(46, 76)
        g = int(rnd.uniform(50, 185)); lean = 0 if rnd.random() > 0.1 else rnd.uniform(6, 12)
        col = f'#{g:02x}{g:02x}{max(0, g - 2):02x}'
        o += (f'<g transform="rotate({f(-lean)} {f(x + bw)} {y})"><rect x="{f(x)}" y="{f(y - bh)}" width="{f(bw)}" height="{f(bh)}" fill="{col}"></rect>'
              f'<rect x="{f(x + 1.2)}" y="{f(y - bh + 6)}" width="{f(bw - 2.4)}" height="2" fill="#fff" opacity="0.18"></rect>'
              f'<rect x="{f(x + 1.2)}" y="{f(y - 12)}" width="{f(bw - 2.4)}" height="2" fill="#000" opacity="0.2"></rect>'
              f'<rect x="{f(x + bw - 1.4)}" y="{f(y - bh)}" width="1.4" height="{f(bh)}" fill="#000" opacity="0.25"></rect></g>')
        x += bw + (4 if lean else 0.6)
    return o


def crt_tv(x, y, w, h):
    """A small black-and-white television on the table (x, y: bottom-left)."""
    sx, sy, sw, sh = x + w * 0.1, y - h * 0.86, w * 0.62, h * 0.66
    o = (f'<ellipse cx="{f(x + w / 2)}" cy="{f(y + 2)}" rx="{f(w * 0.6)}" ry="3" fill="#000" opacity="0.35" filter="url(#mr-b3)"></ellipse>'
         f'<rect x="{x}" y="{f(y - h)}" width="{w}" height="{h}" rx="5" fill="#2e2e2d"></rect>'
         f'<rect x="{x}" y="{f(y - h)}" width="{w}" height="2" rx="1" fill="#bdbdba" opacity="0.5"></rect>'
         f'<rect x="{f(sx - 3)}" y="{f(sy - 3)}" width="{f(sw + 6)}" height="{f(sh + 6)}" rx="7" fill="#141413"></rect>'
         f'<rect x="{f(sx)}" y="{f(sy)}" width="{f(sw)}" height="{f(sh)}" rx="6" fill="url(#mr-scr)"></rect>')
    kx = x + w * 0.84
    for k in range(2):
        o += (f'<circle cx="{f(kx)}" cy="{f(sy + 8 + k * 14)}" r="3.6" fill="#1a1a19"></circle>'
              f'<circle cx="{f(kx - 0.8)}" cy="{f(sy + 7.2 + k * 14)}" r="1.4" fill="#9a9a97"></circle>')
    o += (f'<rect x="{f(kx - 5)}" y="{f(sy + 32)}" width="10" height="1.2" fill="#9a9a97" opacity="0.5"></rect>'
          f'<rect x="{f(kx - 5)}" y="{f(sy + 35)}" width="10" height="1.2" fill="#9a9a97" opacity="0.5"></rect>'
          # rabbit-ear antenna
          f'<path d="M {f(x + w / 2)},{f(y - h)} L {f(x + w / 2 - 18)},{f(y - h - 34)} M {f(x + w / 2)},{f(y - h)} L {f(x + w / 2 + 14)},{f(y - h - 38)}" '
          'stroke="#2a2a29" stroke-width="1.3" stroke-linecap="round"></path>'
          f'<ellipse cx="{f(x + w / 2)}" cy="{f(y - h)}" rx="6" ry="2.4" fill="#2a2a29"></ellipse>')
    return o, (sx, sy, sw, sh)


def potted_plant(rnd, x, y):
    o = ''
    for k in range(9):
        a = math.radians(-90 + rnd.uniform(-62, 62)); L = rnd.uniform(26, 52)
        ex, ey = x + L * math.cos(a), y - 22 + L * math.sin(a)
        mx_, my_ = x + L * 0.5 * math.cos(a) + rnd.uniform(-4, 4), y - 22 + L * 0.5 * math.sin(a)
        nxl, nyl = -math.sin(a) * 6, math.cos(a) * 6
        o += (f'<path d="M {f(x)},{f(y - 20)} Q {f(mx_ + nxl)},{f(my_ + nyl)} {f(ex)},{f(ey)} Q {f(mx_ - nxl)},{f(my_ - nyl)} {f(x)},{f(y - 20)} Z" '
              f'fill="#{int(rnd.uniform(58, 92)):02x}{int(rnd.uniform(58, 92)):02x}{int(rnd.uniform(56, 90)):02x}"></path>')
    o += (f'<path d="M {x - 13},{y - 22} L {x + 13},{y - 22} L {x + 10},{y} L {x - 10},{y} Z" fill="#6e6e6b"></path>'
          f'<rect x="{x - 14}" y="{y - 24}" width="28" height="4" fill="#848481"></rect>'
          f'<path d="M {x - 13},{y - 22} L {x - 10},{y}" stroke="#d9d9d6" stroke-opacity="0.5" stroke-width="1"></path>')
    return o


def curtain(x0, x1, y0, y1, n=7):
    """A sheer curtain: translucent vertical folds, darker in the valleys."""
    o = f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="#f4f4f2" opacity="0.22"></rect>'
    w = (x1 - x0) / n
    for k in range(n):
        cx = x0 + w * (k + 0.5)
        o += (f'<path d="M {f(cx - w * 0.12)},{y0} C {f(cx - w * 0.3)},{f(y0 + (y1 - y0) * 0.4)} {f(cx + w * 0.1)},{f(y0 + (y1 - y0) * 0.7)} {f(cx - w * 0.05)},{y1}" '
              f'fill="none" stroke="#fff" stroke-opacity="0.2" stroke-width="{f(w * 0.42)}"></path>'
              f'<path d="M {f(cx + w * 0.38)},{y0} C {f(cx + w * 0.22)},{f(y0 + (y1 - y0) * 0.4)} {f(cx + w * 0.6)},{f(y0 + (y1 - y0) * 0.7)} {f(cx + w * 0.42)},{y1}" '
              f'fill="none" stroke="#4a4a48" stroke-opacity="0.09" stroke-width="{f(w * 0.2)}"></path>')
    return o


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


def scene(rnd):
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
          '<radialGradient id="mr-scr" cx="0.45" cy="0.4" r="0.7"><stop offset="0" stop-color="#8a8a87"></stop><stop offset="0.7" stop-color="#4a4a48"></stop><stop offset="1" stop-color="#262625"></stop></radialGradient>'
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
    b += spectrum_chart(684, 118, 290, 172)
    b += bookshelf(rnd, 56, 278, 206) + bookshelf(rnd, 56, 278, 322)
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
    b += (f'<rect x="{WX0 - 70}" y="{WY0 - 44}" width="{WX1 - WX0 + 120}" height="4" rx="2" fill="#2e2e2d"></rect>'
          f'<circle cx="{WX0 - 72}" cy="{WY0 - 42}" r="5" fill="#2e2e2d"></circle><circle cx="{WX1 + 52}" cy="{WY0 - 42}" r="5" fill="#2e2e2d"></circle>'
          f'<rect x="{WX0 - 70}" y="{WY0 - 44}" width="{WX1 - WX0 + 120}" height="1.2" fill="#d6d6d3" opacity="0.5"></rect>')
    b += potted_plant(rnd, 1300, WY1 + 2)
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
          '<polygon points="1372,447 1402,445 1404,441 1374,442" fill="#e2e2df"></polygon><polygon points="1402,445 1434,447 1432,442 1404,441" fill="#d4d4d1"></polygon>'
          '<polygon points="1372,447 1402,445 1434,447 1434,449 1372,449" fill="#8a8a87"></polygon>'
          '<line x1="1378" y1="443.6" x2="1398" y2="442.8" stroke="#8a8a87" stroke-width="0.5"></line><line x1="1408" y1="442.8" x2="1428" y2="443.8" stroke="#8a8a87" stroke-width="0.5"></line>'
          f'<path d="M {AX},{AY - 12} C {AX + 8},{AY - 17} {AX + 17},{AY - 12} {AX + 17},{AY - 2} C {AX + 17},{AY + 9} {AX + 9},{AY + 14} {AX},{AY + 12} '
          f'C {AX - 9},{AY + 14} {AX - 17},{AY + 9} {AX - 17},{AY - 2} C {AX - 17},{AY - 12} {AX - 8},{AY - 17} {AX},{AY - 12} Z" fill="url(#mr-apple)"></path>'
          f'<path d="M {AX},{AY - 12} C {AX + 1},{AY - 18} {AX + 3},{AY - 21} {AX + 5},{AY - 23}" fill="none" stroke="#2a2a29" stroke-width="1.8" stroke-linecap="round"></path>')
    tv, (TSX, TSY, TSW, TSH) = crt_tv(1162, 446, 80, 62)
    b += tv
    # what is on the screen: a grey apple in a lecture slide, with scan lines
    b += (f'<g opacity="0.55"><circle cx="{f(TSX + TSW * 0.5)}" cy="{f(TSY + TSH * 0.56)}" r="{f(TSH * 0.24)}" fill="#c9c9c6"></circle>'
          f'<rect x="{f(TSX + 5)}" y="{f(TSY + 5)}" width="{f(TSW * 0.5)}" height="2" fill="#c9c9c6"></rect></g>')
    b += ''.join(f'<rect x="{f(TSX)}" y="{f(TSY + k * 2.2)}" width="{f(TSW)}" height="0.8" fill="#000" opacity="0.18"></rect>' for k in range(int(TSH / 2.2)))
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
    tvl = (f'<defs><clipPath id="mr-scl"><rect x="{f(TSX)}" y="{f(TSY)}" width="{f(TSW)}" height="{f(TSH)}" rx="6"></rect></clipPath>'
           f'<radialGradient id="mr-tvglow"><stop offset="0" stop-color="#fff" stop-opacity="0.16"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></radialGradient>'
           '<linearGradient id="mr-band" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"></stop><stop offset="0.5" stop-color="#fff" stop-opacity="0.35"></stop><stop offset="1" stop-color="#fff" stop-opacity="0"></stop></linearGradient></defs>'
           '<g style="animation: hx-tvf 2.3s linear infinite">'
           f'<ellipse cx="{f(TSX + TSW / 2)}" cy="{f(TSY + TSH / 2)}" rx="110" ry="70" fill="url(#mr-tvglow)"></ellipse>'
           f'<rect x="{f(TSX)}" y="{f(TSY)}" width="{f(TSW)}" height="{f(TSH)}" rx="6" fill="#e8e8e5" opacity="0.28"></rect></g>'
           f'<g clip-path="url(#mr-scl)"><g style="animation: hx-scan 3.1s linear infinite"><rect x="{f(TSX)}" y="{f(TSY - 50)}" width="{f(TSW)}" height="12" fill="url(#mr-band)"></rect></g></g>')
    # a branch outside, seen only through the panes, swaying
    mxw = (WX0 + WX1 - 22) / 2
    panes = ''.join(f'<rect x="{f(a)}" y="{f(c)}" width="{f(b2 - a)}" height="{f(d2 - c)}"></rect>'
                    for (a, b2) in [(WX0 + 3.5, mxw - 4), (mxw + 4, WX1 - 25.5)]
                    for (c, d2) in [(WY0 + 3.5, WY0 + (WY1 - WY0) / 3 - 3), (WY0 + (WY1 - WY0) / 3 + 3, WY0 + 2 * (WY1 - WY0) / 3 - 3), (WY0 + 2 * (WY1 - WY0) / 3 + 3, WY1 - 3.5)])
    leaves = ''
    for _ in range(26):
        t = rnd.uniform(0.15, 1)
        lx = WX1 + 40 - 200 * t + rnd.uniform(-14, 14); ly = WY0 - 10 + 110 * t ** 1.4 + rnd.uniform(-22, 18)
        leaves += f'<ellipse cx="{f(lx)}" cy="{f(ly)}" rx="{f(rnd.uniform(6, 11))}" ry="{f(rnd.uniform(3, 5))}" transform="rotate({f(rnd.uniform(-50, 50))} {f(lx)} {f(ly)})"></ellipse>'
    branch = (f'<defs><clipPath id="mr-panes">{panes}</clipPath></defs><g clip-path="url(#mr-panes)" opacity="0.5">'
              f'<g transform="translate({WX1 + 40} {WY0 - 10})"><g style="animation: hx-pend 8s ease-in-out infinite">'
              f'<g transform="translate({-(WX1 + 40)} {-(WY0 - 10)})" fill="#a7a7a4">'
              f'<path d="M {WX1 + 40},{WY0 - 14} C {WX1 - 30},{WY0 + 10} {WX1 - 100},{WY0 + 40} {WX1 - 170},{WY0 + 104}" fill="none" stroke="#a7a7a4" stroke-width="5" stroke-linecap="round"></path>'
              f'<path d="M {WX1 - 60},{WY0 + 30} C {WX1 - 80},{WY0 + 10} {WX1 - 110},{WY0 + 4} {WX1 - 140},{WY0 + 8}" fill="none" stroke="#a7a7a4" stroke-width="2.6" stroke-linecap="round"></path>'
              f'{leaves}</g></g></g></g>')
    cur = (f'<g style="transform-box: fill-box; transform-origin: 50% 0; animation: hx-sway 9s ease-in-out infinite">'
           + curtain(WX1 - 26, WX1 + 46, WY0 - 42, WY1 + 2, 6) + '</g>')
    bird = ('<g transform="translate(1180 560)"><g style="animation: hx-birdsh 23s linear -4s infinite">'
            '<path d="M -22,0 Q -11,-8 0,0 Q 11,-8 22,0 Q 11,-3 0,3 Q -11,-3 -22,0 Z" fill="#000" fill-opacity="0.22"></path></g></g>')
    return dict(base=b, layers=[branch + cur, light + dust + bird, tvl + red], holes={}, bg='#5f5f5d')
