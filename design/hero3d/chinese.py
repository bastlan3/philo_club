"""Searle's Chinese room: a desk at night against a panelled door, a rulebook, and a slip coming in through the mail slot.

python chinese.py OUT.png [--t 0..1] [--w 1600] [--spp 64] [--frames a:b:n | --frames k,k,k:n] [--part x0,x1,y0,y1] [--empty] [--dark]
--empty: no slip in the slot.  --dark: the light outside is blocked (someone stands at the door); chinese_post.py mixes the two.
The Chinese is real text set from WenQuanYi Zen Hei (installed system font); brush() turns its glyphs into brush strokes.
"""
import argparse, functools, math, os, random
import numpy as np
import bpy
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--t', type=float, default=0); ap.add_argument('--w', type=int, default=1600)
ap.add_argument('--spp', type=int, default=64); ap.add_argument('--frames', default=''); ap.add_argument('--part', default='')
ap.add_argument('--empty', action='store_true'); ap.add_argument('--dark', action='store_true')
a = ap.parse_args()
TEX = os.path.join(os.path.dirname(os.path.abspath(a.out)), 'chinese-tex'); os.makedirs(TEX, exist_ok=True)


# ------------------------------------------------------------------ textures, all drawn here
ZH = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
SERIF = '/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'
rs = np.random.default_rng(1980)


def noise2(h, w, sy, sx, seed, octaves=4, gain=.5):
    """Smooth noise about -1..1 with features sy by sx pixels."""
    r = np.random.default_rng(seed); o = np.zeros((h, w), 'f'); a = 1
    for _ in range(octaves):
        g = r.normal(0, .55, (int(h / max(sy, 1)) + 4, int(w / max(sx, 1)) + 4)).astype('f')
        H_, W_ = g.shape
        o += a * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC, box=(1, 1, 1 + min(w / max(sx, 1), W_ - 2), 1 + min(h / max(sy, 1), H_ - 2))))
        a *= gain; sy /= 2; sx /= 2
    return o


def thin(b):
    """Zhang-Suen thinning of a boolean image to one-pixel lines."""
    b = np.pad(b, 1).astype('i1')
    while True:
        gone = 0
        for step in (0, 1):
            p = [np.roll(b, s, (0, 1)) for s in ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]   # N NE E SE S SW W NW
            n = sum(p); c = sum(((p[i] == 0) & (p[(i + 1) % 8] == 1)).astype('i1') for i in range(8))
            m = (b == 1) & (n >= 2) & (n <= 6) & (c == 1)
            m &= (p[0] * p[2] * p[4] == 0) & (p[2] * p[4] * p[6] == 0) if step == 0 else (p[0] * p[2] * p[6] == 0) & (p[0] * p[4] * p[6] == 0)
            b[m] = 0; gone += m.sum()
        if not gone: return b[1:-1, 1:-1].astype(bool)


@functools.lru_cache(None)
def strokes(ch, S=260):
    """The pen strokes of a real glyph of the installed font: its centre lines, joined straight through crossings."""
    f = ImageFont.truetype(ZH, int(S * .86)); im = Image.new('L', (S, S)); ImageDraw.Draw(im).text((S * .07, -S * .02), ch, 255, font=f)
    sk = thin(np.asarray(im) > 127); pts = set(map(tuple, np.argwhere(sk)))
    nb = lambda p: [q for q in ((p[0] + i, p[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j) if q in pts]
    def deg(p):                                        # number of branches leaving a pixel
        r = [(p[0] + i, p[1] + j) in pts for i, j in ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]
        return sum(r[i] and not r[i - 1] for i in range(8))
    node = {p for p in pts if deg(p) != 2}
    cl, cid = [], {}                                   # clusters of node pixels
    for p in node:
        if p in cid: continue
        st, grp = [p], []; cid[p] = len(cl)
        while st:
            q = st.pop(); grp.append(q)
            for r in nb(q):
                if r in node and r not in cid: cid[r] = len(cl); st.append(r)
        cl.append(np.mean(grp, 0))
    edges, used = [], set()
    for p in node:
        for q in nb(p):
            if q in node or q in used: continue
            path, prev, cur = [p, q], p, q; used.add(q)
            while True:
                nx = [r for r in nb(cur) if r not in used and r != prev and not (r in node and cid[r] == cid[p] and len(path) < 6)]
                e = [r for r in nx if r in node]
                nx = e or sorted(nx, key=lambda r: abs(r[0] - cur[0]) + abs(r[1] - cur[1]))
                if not nx: break
                prev, cur = cur, nx[0]; path.append(cur)
                if cur in node: break
                used.add(cur)
            a, b = cid[p], cid.get(path[-1])
            c = np.array(path, float); c[0] = cl[a]
            if b is not None: c[-1] = cl[b]
            edges.append([a, b, c])
    for p in pts - node - used:                        # closed rings, such as 口 without junctions
        if p in used: continue
        path, cur = [p], p; used.add(p)
        while True:
            nx = sorted([r for r in nb(cur) if r not in used], key=lambda r: abs(r[0] - cur[0]) + abs(r[1] - cur[1]))
            if not nx: break
            cur = nx[0]; used.add(cur); path.append(cur)
        if len(path) > 4: edges.append([None, None, np.array(path + [p], float)])
    count = {}
    for a, b, c in edges:
        for k in (a, b): count[k] = count.get(k, 0) + 1
    edges = [e for e in edges if not (len(e[2]) < S * .045 and (count.get(e[0]) == 1 or count.get(e[1]) == 1) and (count.get(e[0], 0) > 2 or count.get(e[1], 0) > 2))]
    def away(e, k):                                    # direction leaving node k
        c = e[2] if e[0] == k else e[2][::-1]; m = min(len(c) - 1, int(S * .07)); d = c[m] - c[0]
        return d / (np.linalg.norm(d) + 1e-9)
    for k in range(len(cl)):
        while True:
            E = [e for e in edges if (e[0] == k) != (e[1] == k)]
            best = min(((float(away(x, k) @ away(y, k)), i, j) for i, x in enumerate(E) for j, y in enumerate(E) if i < j), default=(1, 0, 0))
            if best[0] > -.80: break
            x, y = E[best[1]], E[best[2]]
            cx = x[2] if x[1] == k else x[2][::-1]; cy = y[2] if y[0] == k else y[2][::-1]
            new = [x[0] if x[1] == k else x[1], y[1] if y[0] == k else y[0], np.vstack([cx, cy[1:]])]
            edges = [e for e in edges if e is not x and e is not y] + [new]
            if new[0] == k or new[1] == k: break
    out = [e[2][:, ::-1] / S for e in edges if len(e[2]) > 3]
    for p in pts:                                      # a round or square dot thins to a single point
        if not nb(p) or (len(cl) and p in cid and count.get(cid[p], 0) == 0): out.append((np.array([p, p], float) + [(-.012 * S, -.004 * S), (.012 * S, .004 * S)])[:, ::-1] / S)
    return out


def brush(ch, size, seed, weight=1.0):
    """One character written with a brush: returns ink 0..1, size x size. Shapes come from the font, the hand from here."""
    r = np.random.default_rng(seed); K = 4 if size < 90 else 2; n = size * K
    im = Image.new('L', (n, n)); dr = ImageDraw.Draw(im)
    sh, rot, sc = r.normal(-.055, .02), r.normal(0, .015), r.uniform(.93, 1.02)
    ph = r.uniform(0, 6.28, 6)
    ang = np.linspace(0, 2 * np.pi, 20, endpoint=False); th = math.radians(-48)
    ell = np.stack([np.cos(ang), .60 * np.sin(ang)], 1) @ np.array([[math.cos(th), math.sin(th)], [-math.sin(th), math.cos(th)]])
    st = strokes(ch); weight = weight * min(1.06, 1.22 - .028 * len(st))
    for c in st:
        d = c[-1] - c[0]; closed = np.hypot(*d) < .02
        if not closed and ((abs(d[0]) > abs(d[1]) and d[0] < 0) or (abs(d[0]) <= abs(d[1]) and d[1] < 0)): c = c[::-1]; d = -d
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; L = s[-1]; m = max(int(L * n / 1.2), 8)
        q = np.stack([np.interp(np.linspace(0, L, m), s, c[:, i]) for i in (0, 1)], 1)
        sg = min(.016 * m / max(L, .05), m / 6); e = q[[0, -1]].copy(); q = gaussian_filter1d(q, sg, axis=0, mode='nearest')
        fade = np.exp(-np.arange(m) / (sg + 1)); q += (e[0] - q[0]) * fade[:, None]; q += (e[1] - q[-1]) * fade[::-1, None]
        x, y = q[:, 0] - .5, q[:, 1] - .5
        x, y = x + .014 * np.sin(5 * y + ph[0]) + .008 * np.sin(9 * x + ph[1]), y + sh * x + .012 * np.sin(6 * x + ph[2])
        x, y = sc * (x * math.cos(rot) - y * math.sin(rot)) + r.normal(0, .005), sc * (x * math.sin(rot) + y * math.cos(rot)) + r.normal(0, .005)
        u = np.linspace(0, 1, m); l = u * L; rl = L - l
        flat = abs(d[0]) > 2.2 * abs(d[1]); lean = d[0] < -.25 * abs(d[1]) and not closed
        w = .80 + .38 * np.exp(-(l / .045) ** 2)                                            # press on landing, lift in the middle
        if L < .20: w = .72 + .62 * np.sin(np.pi * np.clip(u * .75 + .12, 0, 1)) ** 1.0      # dots and ticks: a drop
        elif flat: w += .34 * np.exp(-((rl - .02) / .045) ** 2)                              # horizontals end in a press
        elif lean: w *= np.clip(rl / (.45 * L), .16, 1) ** .55                               # left-falling strokes taper out
        else: w = (w + .16 * np.sin(np.pi * u)) * np.clip((rl + .012) / .075, .3, 1) ** .6
        w *= 1 + .09 * np.sin(l * 17 + ph[3]) + .05 * np.sin(l * 41 + ph[4])
        rad = .046 * weight * w * n * r.uniform(.92, 1.1)
        for X, Y, R_ in zip((x + .5) * n, (y + .5) * n, rad): dr.polygon([tuple(p) for p in ell * R_ + (X, Y)], fill=255)
    a = np.asarray(im.resize((size, size), Image.LANCZOS), 'f') / 255
    a = gaussian_filter(a, size * .007) + .20 * noise2(size, size, size * .035, size * .035, seed + 5, 3) * gaussian_filter(a, size * .02)
    a = np.clip((a - .36) / .34, 0, 1)                                                      # bleed into the fibres
    tone = .965 + .035 * noise2(size, size, size * .22, size * .22, seed + 9, 3)
    halo = .16 * gaussian_filter(a, size * .02)
    return np.clip(np.maximum(a * tone, halo), 0, 1)


def paper(h, w, seed, tint=(.86, .80, .67), px=8):
    """Old paper: mottling, fibres, darker towards the edges. px is pixels per millimetre."""
    m = noise2(h, w, 60 * px, 60 * px, seed, 6, .6) * .022 + noise2(h, w, .5 * px, .9 * px, seed + 1, 2) * .012
    yy, xx = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / px
    edge = -.07 * np.exp(-e / 9) - .05 * np.exp(-e / 2.0) * (1 + noise2(h, w, 9 * px, 9 * px, seed + 2, 3))
    im = np.array(tint, 'f') + (m + edge)[..., None] * np.array([.8, 1.0, 1.35], 'f')
    fx = np.random.default_rng(seed + 3)                                                    # foxing
    for _ in range(int(h * w / px ** 2 / 2600)):
        x, y, r_ = fx.uniform(0, w), fx.uniform(0, h), fx.uniform(.3, 1.3) * px
        s_ = np.s_[max(int(y - 4 * r_), 0):int(y + 4 * r_) + 1, max(int(x - 4 * r_), 0):int(x + 4 * r_) + 1]
        im[s_] -= (np.exp(-((xx[s_] - x) ** 2 + (yy[s_] - y) ** 2) / r_ ** 2) * fx.uniform(.02, .10))[..., None] * np.array([.6, 1, 1.4], 'f')
    return im


INK = np.array([.020, .018, .020], 'f')


def ink(im, a, x, y, col=INK):
    h, w = a.shape; x, y = int(x), int(y); X0, Y0 = max(x, 0), max(y, 0); X1, Y1 = min(x + w, im.shape[1]), min(y + h, im.shape[0])
    if X1 > X0 and Y1 > Y0:
        k = a[Y0 - y:Y1 - y, X0 - x:X1 - x, None]; im[Y0:Y1, X0:X1] = im[Y0:Y1, X0:X1] * (1 - k) + col * k


def slip_tex(cols, wmm, hmm, size, seed, top=9, px=12, gap=1.02, tint=(.92, .89, .81), weight=1.0):
    """A slip with brush writing in columns, right to left, top to bottom. size in mm."""
    w, h = int(wmm * px), int(hmm * px); im = paper(h, w, seed, tint, px); r = np.random.default_rng(seed); S = int(size * px)
    pitch = min(size * 1.12, wmm / len(cols) * .94)
    for i, col in enumerate(cols):
        cx = wmm / 2 + ((len(cols) - 1) / 2 - i) * pitch
        for j, ch in enumerate(col):
            k = brush(ch, S, seed * 100 + i * 10 + j, weight)
            if ch in '？。': k = np.roll(k, int(-S * .06), 0)
            ink(im, k, (cx - size / 2 + r.normal(0, .5)) * px + (0 if ch != '。' else S * .28), (top + (j - (.32 if ch == '。' else 0)) * size * gap + i * size * .10 + r.normal(0, .5)) * px)
    return im


RULES = [('你好吗？', '我很好。'), ('你懂中文吗？', '当然懂。'), ('天是什么颜色？', '蓝色。'), ('今天冷吗？', '有一点冷。'), ('你喜欢茶吗？', '喜欢。'), ('谁在里面？', '一个朋友。'),
         ('雪是什么颜色？', '白色。'), ('你累吗？', '不累。'), ('鱼住在哪里？', '住在水里。'), ('你在想什么？', '没想什么。'), ('火是热的吗？', '是热的。'), ('你会写字吗？', '会写。'),
         ('月亮圆吗？', '今晚很圆。'), ('门关了吗？', '关了。'), ('下雨了吗？', '还没下。'), ('你饿吗？', '不饿。'), ('花是什么颜色？', '红色。'), ('你有名字吗？', '有。')]


def page_tex(k, left, wmm=190, hmm=230, px=9, rows=6):
    """A page of the rulebook: when a slip shows these shapes, write those shapes."""
    w, h = wmm * px, hmm * px; im = paper(h, w, 40 + k, (.80, .725, .57)); r = np.random.default_rng(k)
    m = Image.new('L', (w, h)); d = ImageDraw.Draw(m); F = lambda n, s: ImageFont.truetype(SERIF % n, int(s * px)); Z = ImageFont.truetype(ZH, int(12.2 * px))
    inner, outer = 17, 9; x0, x1 = (outer, wmm - inner) if left else (inner, wmm - outer); xm = x0 + (x1 - x0) * .585
    t = lambda x, y, s, f, anchor='lt', v=235: d.text((x * px, y * px), s, v, font=f, anchor=anchor)
    t((x0 + x1) / 2, 11, 'RULES FOR THE SLIPS', F('Regular', 4.2), 'mt'); t(x0 if left else x1, 10.6, str(412 + 2 * k + (not left)), F('Regular', 5), 'lt' if left else 'rt')
    line = lambda y, v=200, t_=.35: d.line([(x0 * px, y * px), (x1 * px, y * px)], v, max(int(t_ * px), 1))
    line(19, t_=.6); line(20.4); t(x0 + 8, 23.5, 'If the slip shows', F('Italic', 6.2)); t(xm + 4, 23.5, 'write', F('Italic', 6.2)); line(32.5)
    top, bot = 34, hmm - 24; dy = (bot - top) / rows
    for i in range(rows):
        q, a_ = RULES[(k * rows + i + (0 if left else rows)) % len(RULES)]; y = top + (i + .5) * dy
        t(x0 + 1, y, str(1 + i + (0 if left else rows)), F('Regular', 4.6), 'lm', 190); d.text(((x0 + 8) * px, y * px), q, 250, font=Z, anchor='lm', stroke_width=2); d.text(((xm + 4) * px, y * px), a_, 250, font=Z, anchor='lm', stroke_width=2)
        line(top + (i + 1) * dy, 110, .22)
    d.line([(xm * px, 21 * px), (xm * px, bot * px)], 150, max(int(.25 * px), 1))
    t((x0 + x1) / 2, hmm - 17, 'Compare the shapes only.  The meaning is not required.', F('Italic', 4.8), 'mt')
    a = np.asarray(m, 'f') / 255; a = gaussian_filter(a, .09 * px); a *= .97 + .10 * noise2(h, w, 3 * px, 3 * px, 70 + k, 3) + .06 * noise2(h, w, 60 * px, 90 * px, 71 + k, 2)
    a = np.clip(a, 0, 1)[..., None]; im = im * (1 - a) + np.array([.045, .038, .035], 'f') * a
    if left:                                                                                # rule 2, marked in red pencil by whoever sits here
        q = Image.new('L', (w, h)); d = ImageDraw.Draw(q); yb = top + 1.5 * dy + 8.6; u = np.linspace(0, 1, 60)
        for x_, l_ in ((x0 + 7.5, 74), (xm + 3.5, 41)): d.line([((x_ + l_ * v) * px, (yb - .8 * v + .35 * math.sin(7 * v + x_)) * px) for v in u], 215, int(1.7 * px))
        q = gaussian_filter(np.asarray(q, 'f') / 255, .12 * px) * np.clip(.80 + .45 * noise2(h, w, .5 * px, .5 * px, 88, 2), 0, 1); q = q[..., None]; im = im * (1 - q) + np.array([.42, .035, .025], 'f') * q
    yy = np.arange(h)[:, None] / h; xx = np.arange(w)[None] / w; u = 1 - xx if left else xx
    im *= (1 - .06 * np.exp(-((u - .97) / .10) ** 2 - ((yy - .93) / .10) ** 2))[..., None]   # thumbed corner
    return im


def wood(h, w, seed, dark, lite, px, figure=1.0, cathedral=True):
    """Boards sawn along x. Returns colour and a height map; px is pixels per millimetre."""
    y, x = np.mgrid[0:h, 0:w].astype('f') / px; r = np.random.default_rng(seed)
    warp = noise2(h, w, 55 * px, 420 * px, seed, 3) * 13 * figure + noise2(h, w, 14 * px, 130 * px, seed + 1, 3) * 2.2
    c = h / px * r.uniform(.3, .7); v = y - c + warp
    rad = np.sqrt(v ** 2 + ((x - r.uniform(0, w / px)) * .055) ** 2 + 60) if cathedral else v
    p = rad / 5.2 + .35 * noise2(h, w, 30 * px, 300 * px, seed + 2, 2); f = p - np.floor(p); id_ = np.floor(p).astype(int)
    late = f ** 3.2 * (1 - np.clip((f - .93) / .07, 0, 1)); tone = np.random.default_rng(seed + 3).normal(0, 1, 4096)[id_ % 4096]
    fib = noise2(h, w, .45 * px, 34 * px, seed + 4, 3, .7); pore = np.clip(noise2(h, w, .28 * px, 7 * px, seed + 5, 1) - .62, 0, 1) * 2.0
    broad = noise2(h, w, 70 * px, 500 * px, seed + 6, 3)
    k = np.clip(.60 + .10 * tone * .6 - .48 * late + .11 * fib - .60 * pore + .16 * broad, 0, 1)[..., None]
    col = np.array(dark, 'f') * (1 - k) + np.array(lite, 'f') * k
    return col, .5 + .16 * fib - .35 * pore - .20 * late


def desk_tex(px=2.0, wm=2.3, hm=.80):
    """The desk top: boards, seams, worn varnish, scratches, ink and cup rings. Returns colour, roughness, height."""
    w, h = int(wm * 1000 * px), int(hm * 1000 * px); col = np.zeros((h, w, 3), 'f'); hgt = np.zeros((h, w), 'f'); y = 0; i = 0
    r = np.random.default_rng(77); seams = []
    while y < h:
        b = int(r.uniform(120, 165) * px); b = min(b, h - y) if h - y - b > 60 * px else h - y
        c, g = wood(b, w, 200 + 11 * i, (.022, .011, .006), (.155, .082, .042), px); g = g + r.normal(0, .02); col[y:y + b] = c * r.uniform(.82, 1.15); hgt[y:y + b] = g
        y += b; i += 1; seams.append(y)
    yy, xx = np.mgrid[0:h, 0:w].astype('f')
    for s_ in seams[:-1]:
        g = np.exp(-((yy - s_ - 1.2 * noise2(1, w, 1, 90 * px, s_, 3)) / (.55 * px)) ** 2); col *= (1 - .85 * g)[..., None]; hgt -= 2.2 * g
    wear = noise2(h, w, 120 * px, 200 * px, 300, 5, .6); rough = .40 + .10 * wear + .05 * noise2(h, w, 2 * px, 9 * px, 301, 3)
    m = Image.new('L', (w, h)); d = ImageDraw.Draw(m)
    for _ in range(330):
        x, y_, l, an = r.uniform(0, w), r.uniform(0, h), r.exponential(26) * px, r.normal(0, .9); dx, dy = l * math.cos(an), l * math.sin(an); bow = r.normal(0, .06) * l
        d.line([(x, y_), (x + dx / 2 - bow * math.sin(an), y_ + dy / 2 + bow * math.cos(an)), (x + dx, y_ + dy)], int(r.uniform(50, 230)), 1 if r.random() < .8 else 2)
    sc = gaussian_filter(np.asarray(m, 'f') / 255, .5); col = col * (1 + .9 * sc[..., None]) + .02 * sc[..., None]; hgt -= .8 * sc; rough += .22 * sc
    def ring(X, Y, R_, a, wd):
        q = np.hypot(xx - X, yy - Y) / px - R_; t = np.arctan2(yy - Y, xx - X); return a * np.exp(-(q / wd) ** 2) * np.clip(.6 + .6 * np.sin(t * 2 + X) + .3 * np.sin(5 * t), 0, 1)
    stain = ring(1.72 * 1000 * px, (hm - .42) * 1000 * px, 34, .5, 1.6) + ring(1.09 * 1000 * px, (hm - .55) * 1000 * px, 37, .45, 1.5)
    for _ in range(16):
        X, Y, R_ = r.uniform(.8, 1.5) * 1000 * px, r.uniform(.4, .95) * h, r.exponential(1.6) * px + .8; stain += .85 * np.clip((R_ - np.hypot(xx - X, (yy - Y) * r.uniform(.8, 1.25))) / 1.5 + .5, 0, 1)
    col *= (1 - np.clip(stain, 0, .9))[..., None]; dust = np.clip(noise2(h, w, 200 * px, 200 * px, 310, 4), 0, 1)
    return col, np.clip(rough + .06 * dust, .2, .8), hgt


def save(name, a, linear=False):
    """Linear reflectances in, sRGB file out (or raw data for roughness and height)."""
    a = np.clip(a, 0, 1)
    if not linear: a = np.where(a < .0031308, 12.92 * a, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)
    p = f'{TEX}/{name}.png'; Image.fromarray((a * 255 + .5).astype('u1')).save(p, compress_level=1); return p


# ------------------------------------------------------------------ materials
s = reset(a.w, round(a.w * 7 / 16), a.spp, exposure=0, look='AgX - Medium High Contrast')
s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces, s.cycles.transparent_max_bounces = 7, 4, 3, 6, 8
R = random.Random(4)


def img(mat, path, data=False, uv='UVMap'):
    n = mat.node('ShaderNodeTexImage', image=bpy.data.images.load(path, check_existing=True)); n.extension = 'EXTEND'
    if data: n.image.colorspace_settings.name = 'Non-Color'
    mat.link(mat.node('ShaderNodeUVMap', uv_map=uv).outputs[0], n.inputs[0]); return n.outputs[0]


def uvs(ob, f):
    """UVs from local vertex positions: f(co) -> (u, v)."""
    l = ob.data.uv_layers.new(name='UVMap'); vs = [f(v.co) for v in ob.data.vertices]
    for lp in ob.data.loops: l.data[lp.index].uv = vs[lp.vertex_index]
    return ob


def sheet_mat(name, tex, through=.22):
    """Paper: matt, a little light comes through it."""
    m = Mat(name, rough=.82, Specular_IOR_Level=.25); c = img(m, tex); m.link(c, m.p.inputs['Base Color'])
    tr = m.node('ShaderNodeBsdfTranslucent'); m.link(c, tr.inputs[0]); mx = m.node('ShaderNodeMixShader'); mx.inputs[0].default_value = through
    m.link(m.p.outputs[0], mx.inputs[1]); m.link(tr.outputs[0], mx.inputs[2]); m.link(mx.outputs[0], m.out.inputs['Surface'])
    m.bump(m.noise(m.coords(), 900, 3), .10, .0003); return m


def wood_mat(name, seed, dark, lite, size, rough=(.30, .50), coat=.25, px=1.6):
    """A varnished board texture size[0] x size[1] mm, grain along u."""
    c, g = wood(int(size[1] * px), int(size[0] * px), seed, dark, lite, px)
    m = Mat(name, rough=.4, Coat_Weight=coat, Coat_Roughness=.22); m.link(img(m, save(name, c)), m.p.inputs['Base Color'])
    m.link(m.ramp(m.noise(m.coords(), 9, 7, .7), [(.3, rough[0]), (.72, rough[1])]), m.p.inputs['Roughness']); m.bump(img(m, save(name + '-h', g, True), True), .35, .0006); return m


brass = Mat('brass', (.62, .41, .17), .3, Metallic=1)
c = brass.coords(); n_ = brass.noise(c, 24, 8, .7, .4)
brass.link(brass.ramp(n_, [(.32, (.60, .40, .17)), (.55, (.50, .32, .13)), (.8, (.27, .165, .075))]), brass.p.inputs['Base Color'])
brass.link(brass.ramp(brass.noise(c, 60, 8, .75), [(.3, .20), (.7, .46)]), brass.p.inputs['Roughness']); brass.bump(brass.noise(brass.coords(scale=(6, 6, 500)), 3, 4), .05, .0003)
black = Mat('black', (.012, .012, .013), .38)

# ------------------------------------------------------------------ the desk (its top is z = 0) and the door behind it
BACK, DOOR, SX = .175, .30, .37                                  # rear edge of the desk, face of the door, centre of the slot
dc, dr_, dh = desk_tex(); DW, DH = 2.3, .80
desk = Mat('desk', rough=.4, Coat_Weight=.18, Coat_Roughness=.25); desk.link(img(desk, save('desk', dc)), desk.p.inputs['Base Color'])
desk.link(img(desk, save('desk-r', dr_, True), True), desk.p.inputs['Roughness']); desk.bump(img(desk, save('desk-h', dh, True), True), .55, .0008)
uvs(box('desk', (DW, DH, .034), (.15, BACK - DH / 2, -.017), desk, bevel=.004), lambda v: (v.x / DW + .5, v.y / DH + .5 + v.z * .3))

doorw = wood_mat('door', 500, (.018, .0065, .0035), (.135, .050, .021), (1300, 420), (.24, .44), .35)


def loft(name, loops, mat, cap=False, smooth=True):
    v = [p for l in loops for p in l]; n = len(loops[0]); f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(loops) - 1) for i in range(n)]
    if cap: f.append(tuple(range((len(loops) - 1) * n, len(loops) * n)))
    o = mesh(name, v, f, mat, smooth); o.data.set_sharp_from_angle(angle=math.radians(28)); return o


def rrect(cx, cz, w, h, r, y, n=8):
    """A rounded rectangle in the plane of the door."""
    out = []
    for qx, qz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n):
            t = math.radians(a0 + 90 * i / (n - 1)); out.append((cx + qx * (w / 2 - r) + r * math.cos(t), y, cz + qz * (h / 2 - r) + r * math.sin(t)))
    return out


SZ, SW, SH = .077, .240, .032                                    # the opening: centre height, width, height
def wall_with_hole(x0, x1, z0, z1, mat, y):
    hx0, hx1, hz0, hz1 = SX - SW / 2 - .004, SX + SW / 2 + .004, SZ - SH / 2 - .004, SZ + SH / 2 + .004
    xs, zs = [x0, hx0, hx1, x1], [z0, hz0, hz1, z1]; v = [(x, y, z) for z in zs for x in xs]
    return uvs(mesh('rail', v, [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(3) for i in range(3) if (i, j) != (1, 1)], mat, False), lambda q: ((q.x + .1) / 1.3, (q.z + .32) / .50))
DX0, DX1, ST, RAIL = -.05, .80, .115, .158
wall_with_hole(DX0 + ST, DX1 - ST, -.30, RAIL, doorw, DOOR)
for x in (DX0, DX1 - ST): uvs(box('stile', (ST - .0008, .04, 1.2), (x + ST / 2, DOOR + .0197, .30), doorw, bevel=.0012), lambda q, x=x: ((q.z + .62) / 1.3, (q.x + .09 + (x > 0) * .2) / .42))
x0, x1 = DX0 + ST, DX1 - ST
prof = [(0, 0), (.0015, .0002), (.004, .003), (.007, .0035), (.010, .008), (.012, .0125), (.030, .0125), (.032, .0095), (.075, .0030), (.077, .0012)]
uvs(loft('panel', [[(x0 + i, DOOR + d, RAIL + i), (x1 - i, DOOR + d, RAIL + i), (x1 - i, DOOR + d, 1.0 - i), (x0 + i, DOOR + d, 1.0 - i)] for i, d in prof], doorw, True), lambda q: ((q.z + .02) / 1.3, (q.x - .02) / .75) if q.z > RAIL + .031 else ((q.x + .1) / 1.3, (q.z - RAIL + .02) / .30))
wallm = Mat('wall', (.030, .040, .034), .62); wallm.bump(wallm.noise(wallm.coords(), 60, 8, .7), .3, .003)
box('wall', (3, .1, 3), (DX0 - .1 - 1.5, DOOR + .062, .6), wallm, bevel=0)
box('jamb', (.012, .06, 2), (DX0 - .008, DOOR + .034, .5), doorw, bevel=.001)
for x_, w_, t_ in ((DX0 - .058, .086, .022), (DX0 - .096, .016, .032), (DX0 - .026, .010, .027)): uvs(box('casing', (w_, t_, 1.6), (x_, DOOR + .012 - t_ / 2, .4), doorw, bevel=.004), lambda q: ((q.z + .82) / 1.65, (q.x + .1) / .42))

# ---- the brass mail slot, screwed on
Y = DOOR
plate = [(.306, .078, .006, 0), (.306, .078, .006, -.0022), (.3045, .0765, .0055, -.0034), (.300, .072, .005, -.0038), (.297, .069, .005, -.0032), (.2955, .0675, .005, -.0036), (.256, .048, .005, -.0036),
         (.2535, .0455, .005, -.0048), (.250, .042, .005, -.0072), (.2465, .0385, .0045, -.0080), (.2425, .0345, .004, -.0072), (.2405, .0325, .0035, -.0045), (.240, .032, .0035, .004)]
loft('plate', [rrect(SX, SZ, w, h, r, Y + y) for w, h, r, y in plate], brass)
iron = Mat('iron', (.10, .085, .07), .5, Metallic=.5); ic = iron.noise(iron.coords(scale=(1, .25, 1)), 160, 8, .75); iron.link(iron.ramp(ic, [(.35, (.022, .017, .014)), (.65, (.13, .105, .085))]), iron.p.inputs['Base Color']); iron.bump(ic, .5, .002)
loft('lining', [rrect(SX, SZ, .240, .032, .0035, Y + y) for y in (.004, .050)], iron)
for q_ in ((DX0 - .3, SX - .125, -.6, 1.4), (SX + .125, 1.2, -.6, 1.4), (SX - .126, SX + .126, -.6, SZ - .017), (SX - .126, SX + .126, SZ + .017, 1.4)):   # the back of the door: no light through the joints
    mesh('stop', [(q_[0], Y + .049, q_[2]), (q_[1], Y + .049, q_[2]), (q_[1], Y + .049, q_[3]), (q_[0], Y + .049, q_[3])], [(0, 1, 2, 3)], black, False)
for sx in (-1, 1):
    x = SX + sx * .139
    lathe('screw', [(1e-5, .0021), (.0022, .0020), (.0036, .0012), (.0041, 0)], brass, 32, (x, Y - .0036, SZ + .001), (math.pi / 2, 0, 0))
    box('slotcut', (.0072, .0006, .0009), (x, Y - .00555, SZ + .001), black, (0, .6 * sx + .3, 0), 0)

# ---- outside: a cold corridor light
cold = (.46, .70, 1.0)
if not a.dark:
    back = Mat('outside', (0, 0, 0), 1); back.set('Emission Color', (*cold, 1)); back.set('Emission Strength', .16)
    back.link(back.ramp(back.noise(back.coords(), 7, 2), [(.35, (.02, .035, .06)), (.65, (.45, .70, 1.0))]), back.p.inputs['Emission Color']); mesh('outside', [(-.6, 1.1, -.9), (1.4, 1.1, -.9), (1.4, 1.1, .9), (-.6, 1.1, .9)], [(0, 1, 2, 3)], back)
    light('AREA', (SX + .20, .92, .325), (SX - .01, .25, .05), 3.0, cold, .15, .12)      # grazes the slip and the desk
    light('AREA', (SX + .06, .62, .420), (SX, .34, .05), 3.4, cold, .09, .05)            # steeper: brightens the far half of the sill

# ------------------------------------------------------------------ the rulebook
BX, BY, BR = .258, .000, math.radians(2.5); PW, PH = .190, .230; COVER = .0035
cs, sn = math.cos(BR), math.sin(BR); toW = lambda x, y, z: (BX + x * cs - y * sn, BY + x * sn + y * cs, z)
THICK = {-1: .030, 1: .039}


def top(x, lift=0):
    """Height of the open pages at x from the spine."""
    sd = 1 if x >= 0 else -1; u = min(abs(x) / PW, 1.3); T = THICK[sd]
    return COVER + T * (.42 + .58 * (1 - math.exp(-abs(x) / .016))) + .0050 * math.sin(math.pi * min(u, 1)) - .0050 * u ** 3 + lift * u ** 2.5


edge = Mat('edge', (.70, .61, .45), .85)
edge.link(edge.ramp(edge.noise(edge.coords(scale=(9, 9, 2300)), 1, 4, .7), [(.32, (.20, .155, .10)), (.48, (.56, .47, .33)), (.7, (.72, .63, .47))]), edge.p.inputs['Base Color'])
edge.bump(edge.noise(edge.coords(scale=(9, 9, 2300)), 1, 4, .7), .5, .0008)
cloth = Mat('cloth', (.045, .010, .012), .72); cloth.bump(cloth.noise(cloth.coords(), 1500, 2), .4, .0005)


wave = lambda u, y, lift: .0012 * lift / .004 * math.sin(3 * y / PH + 2 * u) * u ** 2


def page(sd, tex, lift=0, dz=0, skew=0, short=0):
    nx, ny = 46, 14; v, f, uv = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u = (i / nx) ** 1.4; x = sd * (u * (PW - short)); y = (j / ny - .5) * PH
            z = top(x, lift) + dz + wave(u, y, lift)
            v.append(toW(x + skew * y * 0, y + skew * abs(x), z)); uv.append((u if sd > 0 else 1 - u, j / ny))
    for j in range(ny):
        for i in range(nx): k = j * (nx + 1) + i; f.append((k, k + 1, k + nx + 2, k + nx + 1) if sd > 0 else (k, k + nx + 1, k + nx + 2, k + 1))
    o = mesh('page', v, f, tex); l = o.data.uv_layers.new(name='UVMap')
    for lp in o.data.loops: l.data[lp.index].uv = uv[lp.vertex_index]
    return o


pl, pr = (sheet_mat(f'page{i}', save(f'page{i}', page_tex(i, i == 0)), .12) for i in (0, 1)); blank = sheet_mat('blank', save('blank', paper(900, 700, 9, px=4)), .15)
for sd in (-1, 1):
    n = 40; v, f = [], []                                        # the block of pages: near, far and outer faces
    for y in (-PH / 2 + .0006, PH / 2 - .0006):
        for i in range(n + 1):
            x = sd * (i / n) ** 1.4 * PW; zt = top(x) - .0003; v += [toW(x, y, zt), toW(x + sd * .004 * (i / n) ** 6, y, COVER)]
    m_ = 2 * (n + 1)
    for q in (0, m_): f += [(q + 2 * i, q + 2 * i + 1, q + 2 * i + 3, q + 2 * i + 2) for i in range(n)]
    f += [(2 * n, 2 * n + 1, m_ + 2 * n + 1, m_ + 2 * n)] + [(2 * i, 2 * i + 2, m_ + 2 * i + 2, m_ + 2 * i) for i in range(n)]
    mesh('block', v, f, edge, False)
    box('cover', (PW + .008, PH + .012, .003), toW(sd * (PW / 2 + .003), 0, .0016), cloth, (0, 0, BR), .0012)
for k, (l, sh) in enumerate([(.0012, .0010), (.0030, .0004)]): page(1, blank, l, .0002 + .0002 * k, 0, sh)
page(1, pr, .0055, .0007); page(-1, blank, .0014, .0003, 0, .0008); page(-1, pl, .0032, .0006)
ribbon = Mat('ribbon', (.20, .012, .010), .5)
rp = [(.004 + .006 * math.sin(u * 5) * u, PH / 2 - u * (PH + .05)) for u in np.linspace(0, 1, 40)]
v = []
for x, y in rp:
    z = max(top(max(x, .001)) + .0014, 0) if y > -PH / 2 else max(.018 - (-PH / 2 - y) * .75, .0012); v += [toW(x - .0032, y, z), toW(x + .0032, y, z + .0004)]
mesh('ribbon', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(39)], ribbon)


def drape(tex, w, h, loc, rot, seed=0, over=True, curl=.002, mat=None):
    """A slip lying on the desk or on the open book."""
    nx, ny = 24, 40; v, f, uv = [], [], []; c_, s_ = math.cos(rot), math.sin(rot); r = random.Random(seed); p = r.uniform(0, 6)
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = (i / nx - .5) * w, (j / ny - .5) * h; X, Y_ = loc[0] + x * c_ - y * s_, loc[1] + x * s_ + y * c_
            bx = (X - BX) * cs + (Y_ - BY) * sn; e = max(abs(i / nx - .5), abs(j / ny - .5)) * 2
            by = -(X - BX) * sn + (Y_ - BY) * cs; lf = .0055 if bx > 0 else .0032
            z = (top(bx, lf) + wave(abs(bx) / PW, by, lf) + .0017 if over else loc[2]) + curl * e ** 3 * (1 + .6 * math.sin(p + 3 * i / nx + 2 * j / ny)); v.append((X, Y_, z)); uv.append((i / nx, j / ny))
    for j in range(ny):
        for i in range(nx): k = j * (nx + 1) + i; f.append((k, k + 1, k + nx + 2, k + nx + 1))
    o = mesh('slip', v, f, mat or sheet_mat(f'slip{seed}', tex)); l = o.data.uv_layers.new(name='UVMap')
    for lp in o.data.loops: l.data[lp.index].uv = uv[lp.vertex_index]
    return o


drape(save('answer', slip_tex(['当然懂。'], 54, 108, 24, 14, top=8, gap=.98, weight=1.22)), .054, .108, toW(.139, -.022, 0), math.radians(-9), 14, True, .0012)

# ---- finished and blank slips, a pile under the lamp
def pile(x, y, n, w, h, rot, tex, seed, jit=.0016):
    r = random.Random(seed); z = 0
    for k in range(n - 1):
        th = r.uniform(.0003, .0005); box('card', (w, h, th), (x + r.gauss(0, jit), y + r.gauss(0, jit), z + th / 2), cardm, (0, 0, rot + r.gauss(0, .015)), 0); z += th + .00008
    drape(tex, w, h, (x, y, z + .0006), rot, seed, False, .0025)
    return z
cardm = Mat('card', (.68, .61, .47), .85)
pile(-.086, .082, 40, .070, .115, .16, save('pile', slip_tex(['我很好。'], 70, 115, 24, 21, top=8)), 21)
drape(save('loose', slip_tex(['蓝色。'], 60, 110, 25, 33, top=12)), .060, .110, (-.158, .060, .0009), -.42, 33, False)

# ------------------------------------------------------------------ lamp
LX, LY, LZ = -.03, .070, .318                                    # centre of the shade's rim
enamel = Mat('enamel', (.018, .085, .052), .2, Coat_Weight=1, Coat_Roughness=.05); enamel.bump(enamel.noise(enamel.coords(), 30, 5), .03, .001)
white = Mat('white', (.86, .82, .74), .45)
o1 = lathe('shade', [(.090, 0), (.0905, .0012), (.0895, .003), (.086, .016), (.076, .038), (.060, .058), (.040, .072), (.026, .078), (.024, .084)], enamel, 128)
o2 = lathe('shadein', [(.0225, .082), (.025, .076), (.039, .0702), (.0588, .0565), (.0746, .037), (.0846, .0155), (.088, .003), (.0888, .0004), (.090, 0)], white, 128)
o3 = lathe('neck', [(.0252, .078), (.0262, .084), (.0262, .098), (.022, .104), (.0205, .128), (.017, .134), (1e-5, .135)], brass, 64)
bulb = light('POINT', (0, 0, .034), (0, 0, 0), 8.5, (1, .71, .43), .017)
lamp = bpy.data.objects.new('lamp', None); s.collection.objects.link(lamp); lamp.location = (LX, LY, LZ); lamp.rotation_euler = (math.radians(3), math.radians(-9), 0)
for o in (o1, o2, o3, bulb): o.parent = lamp
tube('arm', [(-.245, .105, .02), (-.247, .105, .20), (-.25, .105, .40), (-.20, .10, .52), (-.09, .08, .52), (-.045, .072, .455), (-.044, .071, .44)], .0062, brass)
lathe('foot', [(1e-5, .026), (.012, .026), (.014, .020), (.050, .015), (.070, .009), (.074, .004), (.074, 0)], brass, 96, (-.245, .105, 0))

# ------------------------------------------------------------------ tea
CX_, CY_ = .548, .075
glaze = Mat('glaze', (.70, .68, .62), .12, Coat_Weight=.6, Coat_Roughness=.04, Subsurface_Weight=.08, Subsurface_Scale=.004)
wob = lambda t, r, z: (r * (1 + .004 * math.sin(2 * t + 1)), z)
lathe('saucer', [(1e-5, .004), (.024, .004), (.027, .0052), (.045, .009), (.063, .0165), (.0645, .0175), (.0640, .0160), (.046, .0065), (.028, .0015), (.026, 0), (1e-5, 0)], glaze, 96, (CX_, CY_, 0), warp=wob)
lathe('cup', [(1e-5, .0075), (.019, .0075), (.0195, .0055), (.0215, .0055), (.0225, .0085), (.033, .019), (.0395, .036), (.0425, .058), (.0435, .0660), (.0425, .0668), (.0412, .0658), (.0400, .056), (.037, .037), (.031, .021), (.020, .012), (1e-5, .0115)], glaze, 96, (CX_, CY_, 0), warp=wob)
tea = Mat('tea', (.085, .022, .004), .02, Specular_IOR_Level=.6); lathe('tea', [(1e-5, .0445), (.0372, .0445), (.0385, .0452)], tea, 64, (CX_, CY_, 0))
an = math.radians(-28); hx, hy = math.cos(an), math.sin(an)
tube('handle', [(CX_ + hx * r, CY_ + hy * r, z) for r, z in ((.040, .055), (.050, .060), (.063, .056), (.065, .042), (.056, .028), (.044, .026), (.036, .029))], .0036, glaze)

# ------------------------------------------------------------------ reading glasses, folded open on the left page
gx = bpy.data.objects.new('gx', None); s.collection.objects.link(gx)
wire = Mat('wire', (.55, .42, .22), .22, Metallic=1); lens = Mat('lens', (1, 1, 1), 0)
gl_, tp_, fr_, mx_ = lens.node('ShaderNodeBsdfGlossy'), lens.node('ShaderNodeBsdfTransparent'), lens.node('ShaderNodeFresnel'), lens.node('ShaderNodeMixShader')
gl_.inputs['Roughness'].default_value = 0; fr_.inputs[0].default_value = 1.45; tp_.inputs[0].default_value = (.93, .95, .94, 1)
lens.link(fr_.outputs[0], mx_.inputs[0]); lens.link(tp_.outputs[0], mx_.inputs[1]); lens.link(gl_.outputs[0], mx_.inputs[2]); lens.link(mx_.outputs[0], lens.out.inputs['Surface'])
for sd in (-1, 1):
    rim = [(sd * .0335 + .0235 * math.copysign(abs(math.cos(t)) ** .85, math.cos(t)), -.0006 * math.cos(2 * t), .0195 + .0190 * math.copysign(abs(math.sin(t)) ** .9, math.sin(t))) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    o = tube('rim', rim, .00095, wire, cyclic=True); o.parent = gx
    o = mesh('lens', [(sd * .0335, -.0025, .0195)] + rim, [(0, i + 1, (i + 1) % 28 + 1) for i in range(28)], lens); o.parent = gx
    o = tube('temple', [(sd * .057, 0, .026), (sd * .062, .003, .026), (sd * .064, .03, .025), (sd * .0635, .085, .022), (sd * .062, .112, .012), (sd * .060, .128, -.004)], .00085, wire, radii=[1, 1, 1, 1, 1.6, 1.9]); o.parent = gx
    o = tube('pad', [(sd * .0105, .001, .021), (sd * .009, .005, .019), (sd * .0085, .006, .014)], .0008, wire); o.parent = gx
o = tube('bridge', [(-.0105, 0, .025), (-.006, -.001, .0305), (0, -.0015, .032), (.006, -.001, .0305), (.0105, 0, .025)], .001, wire); o.parent = gx
g_ = toW(-.112, -.080, 0); gx.location = (g_[0], g_[1], top(-.1, .003) + .0018); gx.rotation_euler = (math.radians(-4), 0, math.radians(14))

# ------------------------------------------------------------------ inkstone and brush
stone = Mat('stone', (.018, .018, .020), .55); stone.bump(stone.noise(stone.coords(), 90, 6), .25, .001)
IX, IY = .004, .058
def irr(w, h, r, z): return [(IX + (x - 0) * math.cos(.1) - (y) * math.sin(.1), IY + x * math.sin(.1) + y * math.cos(.1), z) for x, _, y in rrect(0, 0, w, h, r, 0)]
loft('inkstone', [irr(.074, .108, .012, 0), irr(.074, .108, .012, .014), irr(.072, .106, .011, .016), irr(.062, .096, .009, .016), irr(.059, .093, .009, .0135), irr(.052, .086, .009, .0118)], stone, True)
wet = Mat('wet', (.004, .004, .005), .03, Coat_Weight=1); mesh('inkpool', [(IX + .021 * math.cos(t) * 1.05, IY + .024 + .012 * math.sin(t), .0124) for t in np.linspace(0, 6.283, 40, endpoint=False)], [tuple(range(40))], wet)
bamboo = Mat('bamboo', (.42, .26, .10), .35, Coat_Weight=.4); bamboo.link(bamboo.ramp(bamboo.noise(bamboo.coords(scale=(260, 260, 4)), 1, 4), [(.3, (.26, .14, .05)), (.7, (.46, .29, .12))]), bamboo.p.inputs['Base Color'])
hair = Mat('hair', (.012, .010, .010), .32); hair.bump(hair.noise(hair.coords(scale=(900, 900, 12)), 1, 3), .6, .001)
br_ = bpy.data.objects.new('br', None); s.collection.objects.link(br_)
for o in (lathe('stick', [(1e-5, .205), (.0028, .205), (.0034, .203), (.0035, .150), (.0037, .149), (.0035, .148), (.0036, .036), (.0044, .034), (.0046, .026), (.0040, .0245)], bamboo, 32),
          lathe('tuft', [(.0040, .026), (.0046, .018), (.0042, .010), (.0026, .003), (.0010, -.003), (1e-5, -.006)], hair, 32)): o.parent = br_
from mathutils import Vector
p0, p1 = Vector((IX + .006, IY + .006, .0200)), Vector((IX - .100, IY - .155, .0040)); br_.location = p0; br_.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler()

# ------------------------------------------------------------------ to the left, out of the lamp's reach: a card drawer and more rulebooks
oak = wood_mat('oak', 900, (.030, .014, .006), (.21, .110, .048), (420, 130), (.35, .55), .1, 2.4)
wuv = lambda q: ((q.x + q.y + .2) / .42, (q.z + .06) / .13)
dw = bpy.data.objects.new('dw', None); s.collection.objects.link(dw); dw.location = (-.455, .015, 0); dw.rotation_euler = (0, 0, .13)
for sz, lc in (((.150, .010, .105), (0, -.145, .054)), ((.150, .010, .105), (0, .145, .054)), ((.009, .28, .090), (-.0705, 0, .046)), ((.009, .28, .090), (.0705, 0, .046)), ((.14, .28, .006), (0, 0, .003))):
    o = uvs(box('drawer', sz, lc, oak, bevel=.0015), wuv); o.parent = dw
r2 = random.Random(12); y = -.133
while y < .13:
    h = .098 + r2.gauss(0, .0012); o = box('fc', (.126, .0006, h), (r2.gauss(0, .0008), y, .006 + h / 2), cardm, (r2.gauss(-.10, .03), 0, 0), 0); o.parent = dw
    if r2.random() < .12: o = box('tab', (.026, .0007, .012), (r2.choice([-.045, -.015, .015, .045]), y + .0002, .006 + h + .0045), blank, (-.10, 0, 0), 0); o.parent = dw
    y += r2.uniform(.0012, .0030)
lathe('pull', [(1e-5, .016), (.007, .0155), (.0085, .012), (.005, .007), (.005, 0)], brass, 32, (0, -.150, .050), (math.pi / 2, 0, 0)).parent = dw
hues = [(.06, .012, .012), (.012, .028, .040), (.045, .032, .014), (.014, .034, .022)]; z = 0
for k in range(4):
    T_, w_, d_ = (.044, .040, .050, .036)[k], .30 - .01 * k, .215; q = bpy.data.objects.new('bk', None); s.collection.objects.link(q); q.location = (-.80 + r2.gauss(0, .008), .02 + r2.gauss(0, .01), z); q.rotation_euler = (0, 0, r2.gauss(-.05, .05))
    m = Mat('bc', hues[k], .6); m.bump(m.noise(m.coords(), 1200, 2), .4, .0005)
    for o in (box('b', (w_, d_, .003), (0, 0, .0015), m, bevel=.001), box('b', (w_, d_, .003), (0, 0, T_ - .0015), m, bevel=.001), box('sp', (w_, .006, T_), (0, -d_ / 2, T_ / 2), m, bevel=.0028), box('pg', (w_ - .010, d_ - .012, T_ - .006), (0, .002, T_ / 2), edge, bevel=0),
              box('lb', (.05, .0006, T_ * .5), (.03, -d_ / 2 - .0033, T_ / 2), blank, bevel=0)): o.parent = q
    z += T_ + .0004

# ------------------------------------------------------------------ the slip in the slot
LIP = (DOOR - .0072, SZ - SH / 2 + .0012); SL, SWD = .156, .104; REST = .113; FOLD = .0815     # folded once on its way here
qt = slip_tex(['你懂中', '文吗？'], SWD * 1000, SL * 1000, 31, 3, top=49, gap=1.0, weight=1.22); yf = (np.arange(len(qt)) / 12 - FOLD * 1000)[:, None]
qt *= (1 - .16 * np.exp(-(yf / .28) ** 2) - .035 * np.exp(-np.abs(yf) / 3) * (yf > 0) + .03 * np.exp(-np.abs(yf) / 2) * (yf < 0))[..., None]
qmat = sheet_mat('question', save('question', qt), .30)
NX, NY = 20, 90
slip = mesh('question', [(0, 0, 0)] * ((NX + 1) * (NY + 1)), [(j * (NX + 1) + i, (j + 1) * (NX + 1) + i, (j + 1) * (NX + 1) + i + 1, j * (NX + 1) + i + 1) for j in range(NY) for i in range(NX)], qmat)
l = slip.data.uv_layers.new(name='UVMap')
for lp in slip.data.loops: k = lp.vertex_index; l.data[lp.index].uv = (k % (NX + 1) / NX, 1 - k // (NX + 1) / NY)
ease = lambda x: (lambda u: u * u * (3 - 2 * u))(min(max(x, 0), 1))


def slip_shape(out, fall):
    """Vertices of the slip when `out` metres of it have come through; fall 0..1 is the drop behind the desk."""
    ds = SL / NY; hid = max(SL - out, 0); y, z, v = 0, 0, []; pts = []
    droop = .30 + .55 * (max(out, 0) / REST) ** 2.2 + .55 * ease((out - REST - .002) / .036) if out > 0 else 0
    y, z = LIP[0] + hid, LIP[1] + .0004
    if fall: y, z = LIP[0] - .030 * ease(fall * 1.5), LIP[1] - .33 * fall ** 2
    for j in range(NY + 1):
        d = j * ds - hid; pts.append((y, z))
        if d < 0 and not fall: ang = 0
        else:
            u = max(d, 0) / max(out, 1e-3); ang = droop * (1 - (1 - min(u, 1)) ** 2) * .74 + .05 + .20 * ease((j * ds - FOLD) / .005 + .5) * ease(out / .10); ang = min(ang, 1.50)
            if fall: ang = ang * (1 - ease(fall * 1.6)) + 1.50 * ease(fall * 1.6)
        y -= math.cos(ang) * ds; z -= math.sin(ang) * ds
    for j, (y, z) in enumerate(pts):
        for i in range(NX + 1):
            x = i / NX - .5; cup = .0065 * (4 * x * x + .5 * x) * ease((j * ds - hid + .01) / .06)
            v.append((SX - .012 + x * SWD + (j / NY - .5) * .006, y - .001 * x, z + cup + .0006 * math.sin(9 * j / NY + 5 * x)))
    return v


T0, T1, T2, T3, T4 = .235, .325, .358, .670, .860                # rests; pushed on; falls; (empty); comes in; rests
def timeline(t):
    """-> (length of slip inside, fall) or None when the slot is empty."""
    if t < T0: return REST, 0
    if t < T1: u = (t - T0) / (T1 - T0); return REST + .040 * u * u * (1.6 - .6 * u), 0
    if t < T2: return .150, max((t - T1) / (T2 - T1), .001)
    if t < T3: return None
    if t < T4:                                                   # a hand outside feeds it in with two pushes
        u = (t - T3) / (T4 - T3); return -.028 + (REST + .028) * (.62 * ease(u / .55) + .38 * ease((u - .50) / .50)), 0
    return REST, 0


def pose(t):
    st = None if a.empty else timeline(t % 1); slip.hide_render = st is None
    if st: slip.data.vertices.foreach_set('co', np.array(slip_shape(*st), 'f').ravel()); slip.data.update(); slip.update_tag()


# ------------------------------------------------------------------ dim room light, camera
world((.50, .62, .85), .010)
light('AREA', (-.1, -1.0, 1.7), (.25, .1, 0), 3.2, (1, .80, .60), 2.2, .35)
CAM = (0, -1.106, .833); pitch = math.radians(32)
camera(CAM, (0, CAM[1] + math.cos(pitch), CAM[2] - math.sin(pitch)), lens=40, fstop=3.0, focus=(SX, DOOR - .07, SZ))
c_ = s.camera; c_.data.dof.focus_distance = (Vector((SX, DOOR - .07, SZ)) - Vector(CAM)).dot(Vector((0, math.cos(pitch), -math.sin(pitch))))

if a.part:
    x0, x1, y0, y1 = map(float, a.part.split(','))
    q = s.render; q.use_border = q.use_crop_to_border = True
    q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = x0, x1, 1 - y1, 1 - y0
if a.frames:
    *w_, n = a.frames.split(':'); n = int(n)
    for i in (range(int(w_[0]), int(w_[1])) if len(w_) == 2 else map(int, w_[0].split(','))): pose(i / n); render(a.out % i)
else:
    pose(a.t); render(a.out)
