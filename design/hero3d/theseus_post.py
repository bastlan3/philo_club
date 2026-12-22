"""The ship of Theseus: turn the light passes of theseus.py into the loop.

python theseus_post.py DIR OUT      DIR holds the .npy passes made by `theseus.py DIR --passes` (see theseus.job)

Nothing solid moves, so the path tracer renders each light once. Here the leaves outside sway (a mix of three shadow
states), a thin cloud passes, sunlit haze is integrated along every line of sight through the same gaps that light the
hull, dust drifts through it, and two planks slowly change places: an old one turns new while a new one turns grey.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

SECS = 16

CAM, LOOK, LENS, FOCUS = (-.95, -5.3, 1.90), (1.60, -1.62, 1.515), 54, (2.75, -1.60, 1.6)
SUN = np.array([-.78, .50, -.40]); SUN /= np.linalg.norm(SUN); SUN_DEG = .9
# the wall the sun comes through: a vertical plane 3.6 m up-sun of the plank being fitted
_h = np.array([SUN[0], SUN[1], 0]); _h /= np.linalg.norm(_h); PN = _h; PQ = np.array([-_h[1], _h[0], 0]) * -1
P0 = np.array(FOCUS) - SUN * 3.6


def plane_point(x, z): return tuple(P0 + PQ * x + np.array([0, 0, 1]) * z)


def boards(state=0):
    """Outlines (x, z) in that plane, the focal plank being lit through (0, 0). state: how the leaves outside hang."""
    q = np.random.default_rng(12); out = []; R = lambda x0, x1, z0=-4, z1=4, t=0: out.append([(x0 + t, z0), (x1 + t, z0), (x1 - t, z1), (x0 - t, z1)])
    gaps = [(-1.55, .009), (-1.15, .015), (-.76, .024), (-.32, .74), (.78, .06), (1.02, .11), (1.35, .05), (1.62, .07), (2.0, .16), (-2.0, .02)]
    x = -7.
    for g, w in sorted(gaps):
        R(x, g - w / 2 if w < .2 else g - .10, t=q.normal(0, .01)); x = g + w / 2 if w < .2 else g + w - .10
    R(x, 7.)
    # a branch outside, leaves across the opening
    dx, dz, rot = ((0, 0, 0), (.022, -.016, .05), (-.020, .012, -.05))[state]
    for i in range(34):
        u = q.random(); cx, cz = -.50 + .95 * u + q.normal(0, .05), .62 - .42 * u + q.normal(0, .10); th = q.uniform(-1, .4); l, w = q.uniform(.045, .085), q.uniform(.016, .028)
        a_ = th + rot * (1 + q.random()); cx, cz = cx + dx * (.7 + .6 * q.random()), cz + dz * (.7 + .6 * q.random())
        out.append([(cx + l * math.cos(p) * math.cos(a_) - w * math.sin(p) * math.sin(a_), cz + l * math.cos(p) * math.sin(a_) + w * math.sin(p) * math.cos(a_)) for p in np.arange(8) * math.pi / 4])
    return out


LEAF = (.55, .95, 0, .85)                                  # and where the leaves move
WIN = (.29, .87, .10, .80)                                 # the part of the frame where the two planks change


# ------------------------------------------------------------------ the loop
cyc = lambda t, *q: sum(a * math.sin(2 * math.pi * (n * t + p)) for n, a, p in q)
sst = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1))
GX0, GZ1, GW, GH, GK = -3., 2.2, 7., 4.4, 220             # the raster of the gaps, pixels per metre


def raster(state):
    from PIL import Image, ImageDraw
    im = Image.new('L', (int(GW * GK), int(GH * GK)), 255); dr = ImageDraw.Draw(im)
    for p in boards(state): dr.polygon([((x - GX0) * GK, (GZ1 - z) * GK) for x, z in p], fill=0)
    return gaussian_filter(np.asarray(im, 'f') / 255, 2.6)


def through(p, im):
    """How much sun reaches point p in the air."""
    r = p - P0; k = (r @ PN) / (SUN @ PN); h = r - SUN * k[..., None]
    return map_coordinates(im, [(GZ1 - h[..., 2]) * GK, (h @ PQ - GX0) * GK], order=1, mode='constant') * (k > 0)


def camera():
    f = np.array(LOOK, float) - CAM; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); return f, r, np.cross(r, f)


def feather(h, w, H_, m=24, top=True):
    m = m * H_ / 700; yy, xx = np.mgrid[0:h, 0:w]
    return sst(np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy + (1e3 if top and LEAF[2] == 0 else 0), h - 1 - yy)) / m)[..., None].astype('f')


def setup(d):
    global SHADE, S, H, W, PX, LUT, HAZE, HK, MOTES, SELF, MASK, DEEP
    q = {n: np.load(f'{d}/{n}.npy') for n in ('S0a', 'D0a', 'D1a', 'D2a', 'Aa', 'S0b', 'D0b', 'D1b', 'D2b', 'Ab', 'pos')}
    H, W = q['Aa'].shape[:2]; PX = W / 1600; LUT = np.load(f'{d}/lut.npy'); pos = q['pos'] - 20
    y0, x0 = round(WIN[2] * H), round(WIN[0] * W)
    lx, ly = round(LEAF[0] * W), round(LEAF[2] * H)
    for n in ('D1a', 'D2a'):
        f = q['D0a'].copy(); z = q[n]; h, w = z.shape[:2]
        if h < H: k = feather(h, w, H); f[ly:ly + h, lx:lx + w] += (z - f[ly:ly + h, lx:lx + w]) * k; q[n] = f
    S = {}
    for v in 'ab':                                         # sun with its bounces, for three places of the leaves; the rest of the daylight
        I = np.maximum(q['S0' + v] - q['D0' + v], 0)
        S[v] = [q[f'D{i}{v}'] + I for i in range(3)] + [q['A' + v]]
    h, w = S['b'][0].shape[:2]
    for i in range(4): f = S['a'][i].copy(); z = f[y0:y0 + h, x0:x0 + w]; z += (S['b'][i] - z) * feather(h, w, H, 8, False); S['b'][i] = f
    yy, xx = np.mgrid[0:H, 0:W].astype('f') / [[[H]], [[W]]]; SHADE = (1 - .50 * sst((.62 - xx) / .62) * (.45 + .55 * sst((yy - .15) / .6))) * (1 - .30 * sst((yy - .78) / .2))
    SHADE = SHADE[..., None]                               # calm behind the words
    # how the change creeps over the wood: along the grain, in patches, the edges of the plank first
    r = np.random.default_rng(6); nz = lambda lx, lz, sd: map_coordinates(np.random.default_rng(sd).normal(0, .6, (64, 64)), [(pos[..., 2] / lz + 7) % 64, (pos[..., 0] / lx + 9) % 64], order=1, mode='grid-wrap')
    MASK = gaussian_filter(.5 + .30 * nz(.55, .10, 1) + .16 * nz(.16, .022, 2) + .10 * nz(.05, .008, 3), .8 * PX)
    MASK = np.clip((MASK - MASK.min()) / (np.ptp(MASK) + 1e-6), 0, 1)[..., None]
    # sunlit haze: the light met on the way from the lens to the wood, at half size
    st = 2; f, ri, up = camera(); fp = LENS / 36 * W; yy, xx = np.mgrid[0:H:st, 0:W:st]
    ray = f + ((xx - W / 2 + .5) / fp)[..., None] * ri - ((yy - H / 2 + .5) / fp)[..., None] * up; ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
    dep = np.linalg.norm(pos[::st, ::st] - CAM, axis=-1); dep[dep > 25] = 11; DEEP = np.linalg.norm(pos - CAM, axis=-1)
    n = 56; HAZE = []
    for i in range(3):
        im = raster(i); acc = np.zeros(dep.shape, 'f')
        for j in range(n):
            z = 1.2 + (np.minimum(dep, 9.5) - 1.2) * (j + .5) / n; p = np.array(CAM) + ray * z[..., None]
            acc += through(p, im) * (np.minimum(dep, 9.5) - 1.2) / n
        HAZE.append(gaussian_filter(acc, 1.2 * PX))
    HAZE.append(gaussian_filter(np.minimum(dep, 11), 2 * PX))
    r = np.random.default_rng(8); im = raster(0); MOTES = []; SELF = im
    for _ in range(420):                                   # dust, placed in the room; it shows where the sun finds it
        x, y, z = r.uniform(60, 1590) * PX, r.uniform(10, 640) * PX, r.uniform(1.6, 5.2)
        MOTES.append(dict(x=x, y=y, z=z, a=r.uniform(.3, 1.1) ** 2, p=r.random(5), v=r.uniform(.02, .06, 2), s=r.uniform(.5, 1)))


def view(lin):
    n = LUT.shape[0]; u = (np.log2(np.clip(lin, 2 ** -13, 2 ** 5)) + 13) / 18 * (n - 1)
    c = [u[..., 2], u[..., 1], u[..., 0]]
    return np.stack([map_coordinates(LUT[..., i], c, order=1, mode='nearest') for i in range(3)], -1)


SUNC, HAZEC = np.array([1.0, .74, .46], 'f'), np.array([.50, .60, .78], 'f')
FOG, AIR, EXPO = .0125, .0003, 1.22


def dot(im, x, y, r, col):
    q = int(r * 3) + 2; x0, y0 = int(x), int(y)
    if not (q <= x0 < W - q and q <= y0 < H - q): return
    yy, xx = np.mgrid[y0 - q:y0 + q + 1, x0 - q:x0 + q + 1]; d = np.hypot(xx - x, yy - y)
    im[y0 - q:y0 + q + 1, x0 - q:x0 + q + 1] += (1 / (1 + np.exp((d - r) * 2.2 / max(r * .35, .6))))[..., None] * np.asarray(col, 'f')


def change(t):
    """0 at the start, 1 with the two planks changed, 0 again: still at both ends, slow between."""
    return float(sst((t - .05) / .42) - sst((t - .55) / .42))


ROPE = (1262, 352, 470, 30)                                # the hanging tail: x, top, foot, half-width of what moves with it


def sway(im, t):
    x, y0, y1, w = (v * PX for v in ROPE); a, b, c, d = int(y0), int(y1 + 14 * PX), int(x - 1.8 * w), int(x + 1.8 * w); q = im[a:b, c:d]
    yy, xx = np.mgrid[0:b - a, 0:d - c].astype('f'); u = np.clip(yy / (y1 - y0), 0, 1)
    k = u ** 1.4 * np.clip((b - a - 1 - yy) / (12 * PX), 0, 1) * np.exp(-((xx - (x - c)) / w) ** 4)
    dx = PX * k * (4.2 * cyc(t, (3, 1, .1)) + 1.4 * np.sin(2 * math.pi * (5 * t - .12 * u + .3)))
    im = im.copy(); im[a:b, c:d] = np.stack([map_coordinates(q[..., i], [yy, xx + dx], order=3, mode='nearest') for i in range(3)], -1); return im


def picture(t):
    g = cyc(t, (2, .55, .1), (3, .32, .55), (5, .13, .2))   # the branch, and the cloud
    w = np.array([1 - abs(g), max(g, 0), max(-g, 0)]); b = 1 + cyc(t, (1, .030, .4), (2, .014, .1))
    c = change(t); m = sst((c * 1.8 - MASK) / .8)
    lin = 0
    for v, k in (('a', 1 - m), ('b', m)):
        lin = lin + k * (b * sum(w[i] * S[v][i] for i in range(3)) + S[v][3])
    hz = sum(w[i] * HAZE[i] for i in range(3))
    # slow smoke in the shafts
    yy, xx = np.mgrid[0:hz.shape[0], 0:hz.shape[1]] / (hz.shape[1] / 6.); tw = 2 * math.pi * t
    sm = 1 + .22 * np.sin(1.9 * xx + 1.1 * yy + tw) * np.sin(2.3 * yy - .8 * xx - tw + 1) + .14 * np.sin(4.1 * xx - 2.2 * yy - tw + 2) * np.sin(3.2 * yy + 1.3 * xx + 2 * tw)
    up = lambda q: map_coordinates(q, np.mgrid[0:H, 0:W].astype('f') / 2, order=1, mode='nearest')[..., None]
    lin = (lin + FOG * b * up(hz * sm) * SUNC + AIR * up(HAZE[3]) * HAZEC) * EXPO
    lin = sway(lin * SHADE, t)
    f, ri, upv = camera(); fp = LENS / 36 * W; foc = np.linalg.norm(np.array(FOCUS) - CAM)
    for q in MOTES:
        p = q['p']; k = fp / q['z']                        # metres to pixels at its depth
        x = q['x'] + k * q['v'][0] * (cyc(t, (1, 1, p[0]), (2, .35, p[1]))); y = q['y'] + k * q['v'][1] * (cyc(t, (1, .8, p[2]), (2, .3, p[3])))
        xi, yi = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, H - 1))
        if DEEP[yi, xi] < q['z']: continue
        ray = f + (x - W / 2) / fp * ri - (y - H / 2) / fp * upv; pt = np.array(CAM) + ray * q['z']
        lit = float(through(pt[None], SELF)[0])
        if lit < .02: continue
        coc = abs(q['z'] - foc) / q['z'] * (LENS / 1000) ** 2 / (1.6 * foc) / .036 * W / 2; r = math.hypot(.95 * PX, coc)
        e = .9 * q['a'] * lit * (.75 + .25 * cyc(t, (3, 1, p[4]))) / (r / PX) ** 1.7
        dot(lin, x, y, r, SUNC * e)
    return view(lin).astype('f')


def _one(k_n): return picture(k_n[0] / k_n[1])


if __name__ == '__main__':
    from multiprocessing import Pool
    from PIL import Image
    src, out = sys.argv[1:3]; setup(src)
    if len(sys.argv) > 3:                                  # a few moments as pictures: OUT-T.png
        for t in map(float, sys.argv[3].split(',')): Image.fromarray((np.clip(picture(t), 0, 1) * 255 + .5).astype('u1')).save(f'{out}-{t:g}.png')
        sys.exit()
    N = SECS * 24
    from loop import grain, encode
    with Pool(4) as pool:
        encode((grain(im, k, .0055) for k, im in enumerate(pool.imap(_one, [(k, N) for k in range(N)], chunksize=2))), out)
