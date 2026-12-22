"""Zhuangzi's butterfly: turn the passes of butterfly.py into the loop.

python butterfly_post.py DIR OUT      DIR holds base.npz, pos.npy, lut.npy and p000.npz..., made by `butterfly.py DIR --passes` (see butterfly.job)

The room never moves. The butterfly was rendered in many positions of its wings, from open to nearly closed, each with its real
shadow on the slips; here they are played in a slow, uneven rhythm. Sunlight and sky light come apart, so the shadows of bamboo leaves
are cast here: every pixel knows its place in space, and a line from there to the sun passes through the leaves.
"""
import glob, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from loop import W, H, FPS, grain, encode

SECS = 12; N = SECS * FPS; TAU = 2 * math.pi
sm = lambda x, lo=0., hi=1.: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
unit = lambda v: v / np.linalg.norm(v)
SUN = unit(np.array([.74, .46, .47])); SA = unit(np.cross([0, 0, 1.], SUN)); SB = np.cross(SUN, SA)   # as in butterfly.py
C0, C1, PITCH = .06, .74, math.radians(10)
cyc = lambda t, *q: sum(k * math.sin(TAU * (n * t + p)) for n, k, p in q)

# seconds, how far the wings are closed: it opens to the sun, folds up, hesitates half way
KEYS = [(0, .40), (1.5, .11), (2.2, .07), (4.3, .66), (5.0, .73), (6.5, .41), (7.1, .37), (8.1, .55), (8.5, .57), (10.1, .17), (10.8, .15), (12, .40)]
_k = np.array([(t + SECS * j, c) for j in (-1, 0, 1) for t, c in KEYS[:-1]]); RHYTHM = PchipInterpolator(_k[:, 0], _k[:, 1])


def fit(A):
    """Drafts are smaller: bring them to 1600 x 700 scale."""
    if SCALE == 1: return A.astype('f')
    A = A.astype('f'); A = A[..., None] if A.ndim == 2 else A; h, w = round(A.shape[0] * SCALE), round(A.shape[1] * SCALE)
    return np.stack([np.asarray(Image.fromarray(A[..., i]).resize((w, h), Image.BICUBIC)) for i in range(A.shape[2])], -1).squeeze()


# ------------------------------------------------------------------ leaves outside, between the lattice and the sun
LP = 420                                                     # pixels per metre across the beam
def spray(seed, n, size=.62):
    """A hanging spray of bamboo, softened as the sun softens a shadow from some way off."""
    g = np.random.default_rng(seed); s = int(size * 2 * LP); im = Image.new('L', (s * 2, s * 2), 0); d = ImageDraw.Draw(im); P = lambda x, y: ((x + size) * LP * 2, (size - y) * LP * 2)
    for _ in range(n):
        x, y = 0., size * .75; an = g.uniform(-2.5, -.6); pts = []
        for k in range(7):
            pts.append((x, y)); x += .075 * math.cos(an); y += .075 * math.sin(an); an += g.normal(-.06, .10)
            if k > 1:
                for _ in range(g.integers(2, 4)):            # leaves: long, pointed, hanging
                    a_ = an + g.normal(-.1, .55); L = g.uniform(.085, .150); w = L * g.uniform(.055, .085); u = np.linspace(0, 1, 14); prof = w * np.sin(math.pi * u ** .72) ** .8; bend = g.normal(0, .25)
                    cx = x + L * u * math.cos(a_) - bend * L * u ** 2 * math.sin(a_); cy = y + L * u * math.sin(a_) + bend * L * u ** 2 * math.cos(a_); nx, ny = -math.sin(a_), math.cos(a_)
                    d.polygon([P(p, q) for p, q in zip(cx + nx * prof, cy + ny * prof)] + [P(p, q) for p, q in zip((cx - nx * prof)[::-1], (cy - ny * prof)[::-1])], fill=255)
        d.line([P(*p) for p in pts], fill=255, width=4)
    q = np.asarray(im.resize((s, s), Image.BOX), 'f') / 255; return gaussian_filter(q, .0085 * LP) * .75 + gaussian_filter(q, .020 * LP) * .25, size


#          seed, stems, where across and up the beam, sway: radians, metres, phase
LEAVES = [(3, 5, .50, -.05, .050, .016, .10), (5, 6, 1.00, -.16, .060, .022, .45), (8, 5, 1.28, -.38, .055, .020, .80), (12, 4, .72, -.42, .050, .018, .30), (21, 3, -.30, .00, .040, .010, .62)]


def leaves(t):
    """How much sun reaches each pixel past the leaves."""
    v = np.ones((H, W), 'f')
    for (_, _, a0, b0, r, mv, ph), (im, size) in zip(LEAVES, SPRAYS):
        an = r * cyc(t, (1, 1, ph), (2, .55, ph * 3 + .2), (5, .16, ph * 5)); da, db = mv * cyc(t, (1, 1, ph + .3), (3, .35, ph * 2)), .5 * mv * cyc(t, (2, 1, ph + .1))
        x, y = PA - a0 - da, PB - b0 - db - size * .75; c, s_ = math.cos(an), math.sin(an); x, y = x * c + y * s_, -x * s_ + y * c + size * .75
        row, col = (size - y) * LP, (x + size) * LP; box = (row > 0) & (row < im.shape[0] - 1) & (col > 0) & (col < im.shape[1] - 1)
        v[box] *= 1 - .80 * map_coordinates(im, [row[box], col[box]], order=1)
    lv = [v] + [gaussian_filter(v[::k, ::k], q / k) for q, k in ((3.5, 1), (8., 2), (14., 4))]                               # out of focus like the things they fall on
    lv = [q if q.shape == v.shape else np.asarray(Image.fromarray(q).resize((W, H), Image.BICUBIC)) for q in lv]
    return sum(q * k for q, k in zip(lv, FOCUS))


# ------------------------------------------------------------------ the picture
def setup(d):
    global SCALE, S0, A0, PA, PB, LUT, POSES, X0, Y0, MASK, SPRAYS, MOTES, YY, XX, CALM, FOCUS
    z = np.load(f'{d}/base.npz'); SCALE = W / z['S'].shape[1]; S0, A0 = fit(z['S']), fit(z['A']); pos = fit(np.load(f'{d}/pos.npy')); LUT = np.load(f'{d}/lut.npy')
    S0, A0, pos = S0[:H], A0[:H], pos[:H]; PA, PB = (pos @ SA).astype('f'), (pos @ SB).astype('f'); YY, XX = np.mgrid[0:H, 0:W].astype('f')
    dep = 1.32 + pos[..., 1] * math.cos(PITCH) - pos[..., 2] * math.sin(PITCH); coc = 16 * np.abs(dep - 1.32) / dep; lv = [0, 3.5, 8, 14]; FOCUS = [np.interp(coc, lv, np.eye(4)[i]).astype('f') for i in range(4)]   # blur in pixels
    POSES = []
    for f in sorted(glob.glob(f'{d}/p[0-9]*.npz')):
        z = np.load(f); POSES.append((fit(z['S']), fit(z['A']), np.clip(fit(z['fly']), 0, 1)))
    x, y = z['box'][0] * W, z['box'][2] * H; h, w = POSES[0][0].shape[:2]; lum = lambda q: (q[0] + q[1]).mean(-1); q = lum(POSES[0]); L0 = (S0 + A0).mean(-1)
    # the renderer rounds the window its own way: find it to the pixel by its lowest rows, which hardly change
    e = np.s_[-int(.10 * h):]; _, Y0, X0 = min((np.abs(L0[j:j + h, i:i + w][e] - q[e]).mean(), j, i) for j in range(max(0, round(y) - 4), min(H - h, round(y) + 4) + 1) for i in range(round(x) - 4, round(x) + 5))
    b = L0[Y0:Y0 + h, X0:X0 + w]; D = np.max([np.maximum(gaussian_filter(np.abs(lum(p) - b), 2.) / (gaussian_filter(b, 6) + .02), p[2] * 2) for p in POSES], 0)
    e = lambda L: sm(np.minimum(np.arange(L), L - 1 - np.arange(L)), 0, 12); MASK = (sm(gaussian_filter((D > .05).astype('f'), 10), .02, .45) * e(h)[:, None] * e(w)[None])[..., None].astype('f')
    print('window', X0, Y0, w, h, 'edge of mask', float(MASK[[1, -2]].max()), float(MASK[:, [1, -2]].max()), len(POSES), 'poses')
    SPRAYS = [spray(q[0], q[1]) for q in LEAVES]; CALM = 1 - .40 * sm(YY, 330, 700) * sm(XX, 1000, 300) - .52 * sm(YY, 430, 730) * sm(XX, 500, 860)
    g = np.random.default_rng(8); MOTES = [dict(x=g.uniform(420, 1600), y=g.uniform(0, 470), r=g.uniform(1.0, 1.5) if g.random() < .55 else g.uniform(1.8, 4.2), a=g.uniform(.35, 1), p=g.random(5), ax=g.uniform(14, 55), ay=g.uniform(10, 34)) for _ in range(46)]


def view(lin):
    n = LUT.shape[0]; u = (np.log2(np.clip(lin, 2 ** -13, 2 ** 5)) + 13) / 18 * (n - 1); c = [u[..., 2], u[..., 1], u[..., 0]]
    return np.stack([map_coordinates(LUT[..., i], c, order=1, mode='nearest') for i in range(3)], -1)


ROOT, TIPS = (1181., 281.), ((1134., 252.), (1180., 229.))    # where the antennae start and end, in pixels
def twitch(im, t):
    """Feel the air: each antenna swings by a degree or two, now and then with a quick small start."""
    x0, y0, x1, y1 = 1096, 196, 1212, 292; x, y = XX[y0:y1, x0:x1], YY[y0:y1, x0:x1]; dx, dy = x - ROOT[0], y - ROOT[1]; r = np.hypot(dx, dy) + 1e-3; th = np.arctan2(dy, dx); ox, oy = 0., 0.
    for k, (tx, ty) in enumerate(TIPS):
        start = sum(math.exp(-(((t - u + .5) % 1 - .5) * SECS / .16) ** 2) * v for u, v in ([(.17, 1.), (.205, -.7), (.62, .9)] if k else [(.185, -1.), (.64, 1.), (.67, -.6)]))
        an = .022 * cyc(t, (2, 1, .1 + .4 * k), (5, .6, .3 + .5 * k), (9, .3, .7 * k)) + .050 * start; q = np.exp(-(((th - math.atan2(ty - ROOT[1], tx - ROOT[0]) + math.pi) % TAU - math.pi) / .24) ** 2) * sm(r, 4, 26) * (1 - sm(r, 66, 90)) * an
        ox, oy = ox - dy * q, oy + dx * q
    im[y0:y1, x0:x1] = np.stack([map_coordinates(im[..., c], [y - oy, x - ox], order=1) for c in range(3)], -1)


def picture(t):
    u = (float(RHYTHM(t * SECS)) - C0) / (C1 - C0) * (len(POSES) - 1); i = int(np.clip(u, 0, len(POSES) - 2)); f = min(max(u - i, 0), 1)
    h, w = MASK.shape[:2]; s_ = np.s_[Y0:Y0 + h, X0:X0 + w]; S, A = S0.copy(), A0.copy(); P, Q = POSES[i], POSES[i + 1]
    S[s_] += MASK * (P[0] * (1 - f) + Q[0] * f - S[s_]); A[s_] += MASK * (P[1] * (1 - f) + Q[1] * f - A[s_]); fly = (P[2] * (1 - f) + Q[2] * f) * MASK[..., 0]; S[s_] *= 1 + .22 * fly[..., None]
    m = leaves(t); near = np.exp(-((XX - 1200) / 105) ** 2 - ((YY - 300) / 115) ** 2); m = m + (1 - m) * near * .8               # the leaves leave it a place in the sun
    m[s_] = m[s_] * (1 - fly) + fly * (.97 + .03 * cyc(t, (1, 1, .2), (3, .6, .7)))
    lit = gaussian_filter(m[::4, ::4], 9); lit = np.asarray(Image.fromarray(lit).resize((W, H), Image.BICUBIC))                      # the light they bounce is softer
    L = S * (.90 * m + .10 * lit)[..., None] * 1.12 + A; twitch(L, t)
    air = gaussian_filter((S0.mean(-1))[::4, ::4], 12)
    for q in MOTES:                                                                                                                  # dust, seen only where the sun crosses the air
        x = q['x'] + q['ax'] * cyc(t, (1, 1, q['p'][0]), (2, .3, q['p'][1])); y = q['y'] + q['ay'] * cyc(t, (1, 1, q['p'][2]), (2, .25, q['p'][4])); r = q['r']; n = int(r) + 3; X, Y = int(x), int(y)
        if not (n <= X < W - n and n <= Y < H - n): continue
        q = dict(q, a=q['a'] * float(1 - .85 * sm(y, 200, 300) * sm(x, 800, 860)))                   # not in front of the book, where it would look like dirt
        k = np.s_[Y - n:Y + n + 1, X - n:X + n + 1]; g = np.clip(r + .6 - np.hypot(XX[k] - x, YY[k] - y), 0, 1.2) / 1.2; tw = .55 + .45 * cyc(t, (3, 1, q['p'][3]))
        L[k] += (g * q['a'] * tw * (.16 + .7 * min(float(air[Y // 4, X // 4]), .5)) / max(1, .55 * r))[..., None] * np.array([1, .74, .45], 'f') * .55
    L *= CALM[..., None]; b = L[::4, ::4]; b = np.stack([gaussian_filter(b[..., c], 2.) * .035 + gaussian_filter(b[..., c], 9) * .035 + gaussian_filter(b[..., c], 34) * .03 for c in range(3)], -1)   # a little bloom in the lens
    L = L * .94 + np.stack([np.asarray(Image.fromarray(b[..., c].astype('f')).resize((W, H), Image.BICUBIC)) for c in range(3)], -1); L *= (1 - .20 * (((XX - 800) / 800) ** 2 * .6 + ((YY - 350) / 350) ** 2 * .4))[..., None]
    return view(L).astype('f')


def _one(k): return picture(k / N)


if __name__ == '__main__':
    from multiprocessing import Pool
    d, out = sys.argv[1:3]; setup(d)
    if len(sys.argv) > 3:                                    # python butterfly_post.py DIR OUT.png T : one picture
        Image.fromarray((np.clip(picture(float(sys.argv[3])), 0, 1) * 255 + .5).astype('u1')).save(out); sys.exit()
    with Pool(4) as pool: encode((grain(im, k, .006) for k, im in enumerate(pool.imap(_one, range(N), chunksize=2))), out)
