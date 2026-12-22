"""The Chinese room: lay the moving slip over the still, let someone pass outside the slot, add steam and dust, encode the loop.

python chinese_post.py FRAMES_DIR OUT      FRAMES_DIR as chinese.job fills it. Writes OUT.mp4 and OUT-still.webp.

Everything that stands still comes from one picture, so nothing shimmers: a rendered window only replaces the pixels
the slip (or its shadow) changes. The light outside is a mix of two renders, with and without it.
"""
import glob, math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from loop import W, H, FPS, load, grain, encode

d, out = sys.argv[1:3]
N = 12 * FPS
yy, xx = np.mgrid[0:H, 0:W].astype('f')
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(np.clip(u, 0, 1))
rng = np.random.default_rng(7)
SLOT = (1229, 240, 218, 26)                # the opening in the plate: centre, width, height
CUP = (1492, 392)                          # the middle of the tea


def place(win, x0, y0, ref):
    """Where a rendered window sits: Blender rounds its edges its own way, so look for the best fit."""
    h, w = win.shape[:2]; x0, y0 = round(x0 * W), round(y0 * H)
    q = min(((y, x) for y in range(max(y0 - 3, 0), min(y0 + 4, H - h + 1)) for x in range(max(x0 - 3, 0), min(x0 + 4, W - w + 1))),
            key=lambda q: np.abs(ref[q[0]:q[0] + h, q[1]:q[1] + w] - win).mean())
    return np.s_[q[0]:q[0] + h, q[1]:q[1] + w]


def feather(h, w, l, r, t, b):
    e = lambda n, a, c: np.minimum(ease(np.arange(n) / a) if a else 1, ease((n - 1 - np.arange(n)) / c) if c else 1) * np.ones(n)
    return (e(h, t, b)[:, None] * e(w, l, r)[None])[..., None].astype('f')


still = load(f'{d}/still.png'); E, D = load(f'{d}/empty.png'), load(f'{d}/dark.png')
big = place(E, .60, .24, still); F = {int(os.path.basename(f)[1:5]): load(f) for f in glob.glob(f'{d}/f[0-9]*.png')}
empty = still.copy(); m = feather(*E.shape[:2], 24, 0, 24, 24); empty[big] = still[big] * (1 - m) + E * m
dark = empty.copy(); dark[big] = empty[big] * (1 - m) + (empty[big] + D - E) * m
win = place(F[0], .69, .26, still); edge = feather(*F[0].shape[:2], 10, 10, 10, 10)


def slip(f):
    """What the slip changes in the empty room, as (picture, mask)."""
    f = np.mean([F[i] for i in f], 0) if len(f) > 1 else F[f[0]]; q = np.abs(f - empty[win]).max(-1)
    q = gaussian_filter(maximum_filter(gaussian_filter(q, .8), 3), 1.0)
    return f, ease((q - .007) / .013)[..., None] * edge


REST = slip([0])


def slip_at(k):
    if k * 8 in F and k: return slip([i for i in range(k * 8, k * 8 + 4) if i in F])
    return None if 101 < k < 193 else REST


# ---- light, steam, dust
light = np.clip(empty - dark, 0, 1).mean(-1)
bloom = sum(a * gaussian_filter(np.where((np.abs(xx - SLOT[0]) < SLOT[2] / 2 + 8) & (np.abs(yy - SLOT[1]) < SLOT[3] / 2 + 8), light, 0), s) for s, a in ((9, .16), (34, .30), (90, .34)))[..., None] * np.array([.50, .74, 1.0], 'f')
vig = 1 - .62 * ease((1080 - xx) / 620) * ease((yy - 350) / 260) - .10 * ease((np.hypot((xx - 1130) / 1250, (yy - 330) / 620) - .55) / .6)


def passer(t):
    """1 where the light outside is blocked: someone walks by, right to left, between t = .40 and .63."""
    u = (t - .40) / .23
    if not 0 < u < 1: return np.zeros((1, W), 'f')
    c = SLOT[0] + 330 - 660 * u; x = np.abs(xx[:1] - c)
    return (.90 * (1 - ease((x - 62) / 95)) + .0).astype('f')


def tile(h, w, sy, sx):                    # smooth noise that repeats every h pixels down
    g = rng.normal(0, 1, (h // sy, w // sx + 3)); o = map_coordinates(np.vstack([g, g[:4]]), np.mgrid[0:h, 0:w].astype('f') / np.array([sy, sx])[:, None, None] + np.array([1, 0])[:, None, None], order=3, mode='nearest')
    return o / o.std()


SX0, SY0, SW, SH = CUP[0] - 108, CUP[1] - 262, 216, 268; sy, sx = np.mgrid[0:SH, 0:SW].astype('f'); up = (SH - 8 - sy) / (SH - 8)     # 0 at the tea, 1 at the top
veil, fine = tile(320, SW, 80, 44), tile(240, SW, 30, 22)
STR = [(-13, .9, 1, 0.3, 2), (9, 1.0, 1, 2.4, 3), (1, .7, 2, 4.4, 2)]       # wisps: offset, strength, sway cycles, phase, second sway


def steam(t):
    w = 2 * math.pi; o = 0; v = np.clip(up, 0, 1)
    lift = lambda a, n: map_coordinates(a, [(sy + n * a.shape[0] * t) % a.shape[0], sx], order=1, mode='grid-wrap')
    n1, n2 = lift(veil, 4), lift(fine, 6)
    for x0, a, c1, ph, c2 in STR:
        cx = SW / 2 + x0 * (1 - .5 * v) + v ** 1.15 * (17 * np.sin(w * (c1 * 2 * t + ph) - 5.0 * v) + 9 * np.sin(w * (c2 * 2 * t + 2 * ph) - 10.5 * v)) + 5 * v * n1 + 13 * v
        wd = 5.0 + 17 * v; r = (sx - cx) / wd
        o = o + a * (np.exp(-r * r) + .55 * np.exp(-((r - .9) / .28) ** 2) * v) / (1 + 1.5 * v)
    o = o * np.clip(.62 + .42 * n1 + .20 * n2, 0, 2) * ease(v / .10) * (1 - ease((v - .35) / .62))
    return gaussian_filter(o, 1.2)


motes = [dict(x=rng.uniform(850, 1420), y=rng.uniform(110, 420), r=rng.uniform(.7, 1.7), a=rng.uniform(.03, .10), p=rng.uniform(0, 6.28, 4), ax=rng.uniform(12, 46), ay=rng.uniform(8, 30)) for _ in range(30)]


def frame(k):
    t = k / N; s = slip_at(k); p = passer(t)[..., None]; w = 2 * math.pi * t
    im = empty * (1 - p) + dark * p if p.any() else empty.copy()
    if s: im[win] = im[win] * (1 - s[1]) + s[0] * s[1]
    mid = float(p[0, SLOT[0] - 100:SLOT[0] + 100].mean()); im = im + bloom * (1 - mid) * (1 - .8 * im)
    st = np.s_[SY0:SY0 + SH, SX0:SX0 + SW]; im[st] += steam(t)[..., None] * np.array([.165, .137, .106], 'f') * (1 - im[st])
    for q in motes:
        x, y = q['x'] + q['ax'] * math.sin(w + q['p'][0]) + 5 * math.sin(3 * w + q['p'][3]), q['y'] + q['ay'] * math.sin(w + q['p'][1]); g = 5; X, Y = int(x), int(y)
        z = np.s_[Y - g:Y + g + 1, X - g:X + g + 1]; im[z] += (np.exp(-((xx[z] - x) ** 2 + (yy[z] - y) ** 2) / q['r'] ** 2) * q['a'] * (.6 + .4 * math.sin(2 * w + q['p'][2])))[..., None] * np.array([1, .80, .58], 'f')
    return im * vig[..., None]


if __name__ == '__main__':
    if len(sys.argv) > 3:                  # python chinese_post.py DIR OUT k,k,k : only these frames, as PNGs
        from PIL import Image
        for k in map(int, sys.argv[3].split(',')): Image.fromarray((np.clip(grain(frame(k), k, .005), 0, 1) * 255 + .5).astype('u1')).save(f'{out}-{k:03d}.png')
    else: encode((grain(frame(k), k, .005) for k in range(N)), out)
