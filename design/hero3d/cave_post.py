"""Plato's cave: turn the light passes of cave.py into the loop.

python cave_post.py DIR OUT      DIR holds the .npy passes made by `cave.py DIR --passes` (see cave.job)

The camera and the rock never move, only the carried objects and the fire do. So the path tracer renders the
light of the fire on the bare wall once, noise free, together with the 3D position of every pixel, and the
shadows are cast here, 24 times a second: a ray from each wall point to the fire crosses the plane in which the
objects are carried, and the objects' silhouettes (the same outlines cave.py builds as solids) are looked up there,
softened by the size of the flame. This matches a full render (cave.py OUT.png --t T), but never flickers or shows double edges.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

# ------------------------------------------------------------------ geometry shared with cave.py (metres)
FIRE = np.array([5.1, -6.3, 4.5])   # the fire, above and behind to the right
FIRE_R = .062                       # its size: sets how soft the shadows are
PLANE = -2.7                        # the objects are carried in this plane, parallel to the wall
MAG = (0 - FIRE[1]) / (PLANE - FIRE[1])          # size of a shadow over size of its object
PERIOD = 6.90                       # length of the whole train on the wall
SECS = 16

to_plane = lambda x, z: (FIRE[0] + (x - FIRE[0]) / MAG, FIRE[2] + (z - FIRE[2]) / MAG)   # wall point -> object plane


def smooth_closed(p, n=8):
    p = np.asarray(p, float); m = len(p); out = []
    for i in range(m):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % m], p[(i + 2) % m]
        for u in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def stroke(p, n=8):
    """A tapering limb through (x, z, width) points."""
    p = np.asarray(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); s = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for u in np.arange(n) / n:
            s.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    s = np.array(s + [p[-1]]); t = np.gradient(s[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-t[:, 1], t[:, 0]], 1) * s[:, 2:3] / 2
    return np.vstack([s[:, :2] + nrm, (s[:, :2] - nrm)[::-1]])


def ellipse(x, z, a, b, rot=0, n=40):
    t = np.arange(n) * 2 * math.pi / n; c, s = math.cos(rot), math.sin(rot); u, v = a * np.cos(t), b * np.sin(t)
    return np.stack([x + u * c - v * s, z + u * s + v * c], 1)


rect = lambda x0, x1, z0, z1: np.array([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], float)


def horse():
    body = smooth_closed([(.80, 1.34), (.70, 1.285), (.58, 1.18), (.47, 1.06), (.36, 1.0), (.15, .945), (-.05, .94), (-.25, .985), (-.40, .95), (-.49, .86), (-.53, .74),
                          (-.50, .62), (-.36, .565), (-.22, .55), (-.05, .50), (.15, .47), (.32, .49), (.44, .55), (.53, .67), (.55, .80), (.605, .92), (.68, 1.03), (.75, 1.085),
                          (.80, 1.075), (.88, 1.02), (.985, .945), (1.04, .945), (1.065, .99), (1.045, 1.05), (.98, 1.16), (.925, 1.27), (.88, 1.34)])
    ear = np.array([(.80, 1.32), (.835, 1.455), (.895, 1.32)])
    mane = smooth_closed([(.80, 1.37), (.68, 1.325), (.55, 1.22), (.43, 1.09), (.38, .98), (.50, 1.00), (.66, 1.16), (.80, 1.29)])
    return [body, ear, mane,
            stroke([(.40, .62, .17), (.42, .42, .115), (.43, .30, .095), (.43, .14, .070), (.435, .07, .078), (.46, .0, .11)]),
            stroke([(.42, .60, .16), (.61, .53, .12), (.72, .48, .098), (.715, .32, .070), (.70, .25, .076), (.655, .18, .095)]),
            stroke([(-.38, .74, .28), (-.37, .54, .19), (-.52, .34, .105), (-.505, .16, .074), (-.495, .07, .080), (-.46, 0, .11)]),
            stroke([(-.30, .66, .25), (-.18, .50, .15), (-.235, .33, .10), (-.165, .15, .072), (-.15, .07, .078), (-.115, 0, .11)]),
            stroke([(-.45, .90, .05), (-.62, .89, .09), (-.75, .72, .12), (-.77, .52, .11), (-.72, .35, .02)]),
            rect(-.62, .72, -.065, 0)]


def amphora():
    half = [(.135, 1.0), (.14, .97), (.10, .945), (.085, .90), (.08, .80), (.105, .745), (.19, .69), (.265, .60), (.29, .49), (.27, .37), (.21, .23), (.13, .11), (.075, .05), (.115, .025), (.115, 0)]
    r = np.array(half); z = np.linspace(1, 0, 90); w = np.interp(z, r[::-1, 1], r[::-1, 0]); w = gaussian_filter(w, 1.1, mode='nearest')
    body = np.vstack([np.stack([w, z], 1), np.stack([-w, z], 1)[::-1]])
    h = [(.09, .925, .04), (.20, .93, .042), (.262, .87, .044), (.262, .78, .044), (.21, .66, .05)]
    return [body, stroke(h), stroke([(-x, z, w) for x, z, w in h]), rect(-.16, .16, -.045, 0)]


def bird():
    """Wings up, tail spread: carved in flight."""
    body = smooth_closed([(.50, .235), (.40, .23), (.29, .13), (.10, .11), (-.15, .08), (-.40, .045), (-.80, .13), (-.93, .10), (-.90, .0), (-.80, -.09), (-.42, -.055), (-.1, -.15), (.14, -.16), (.33, -.07), (.46, .07), (.54, .15)])
    beak = np.array([(.50, .22), (.68, .145), (.52, .11)])
    near = smooth_closed([(.20, .04), (.13, .25), (-.03, .47), (-.27, .68), (-.55, .82), (-.72, .85), (-.66, .75), (-.70, .67), (-.60, .60), (-.62, .51), (-.50, .46), (-.50, .37), (-.37, .32), (-.33, .20), (-.24, .04)])
    far = smooth_closed([(.24, .04), (.32, .25), (.36, .50), (.32, .76), (.22, 1.00), (.14, 1.06), (.12, .95), (.04, .88), (.07, .76), (.0, .66), (.05, .52), (.0, .38), (.03, .22), (.0, .04)])
    return [body, beak, near, far]


def statue():
    """A small draped figure with one arm raised."""
    robe = smooth_closed([(-.055, .80), (-.135, .775), (-.165, .70), (-.135, .58), (-.115, .47), (-.15, .34), (-.175, .16), (-.185, .02), (-.10, .0), (.08, .0), (.16, .02), (.165, .18), (.15, .36), (.105, .48), (.115, .60), (.15, .72), (.13, .775), (.055, .80)])
    return [robe, ellipse(.012, .905, .058, .076), ellipse(-.03, .925, .05, .05), stroke([(0, .76, .085), (.005, .86, .07)]),
            stroke([(.10, .745, .085), (.20, .73, .068), (.275, .82, .058), (.285, .95, .045), (.292, 1.0, .055)]),
            stroke([(-.13, .74, .08), (-.215, .60, .066), (-.17, .47, .055), (-.09, .46, .05)]), rect(-.24, .24, -.07, 0)]


# (outline, height of one unit on the wall, position along the train, height of its base, bobbing phase)
TRAIN = [(horse, .80, 0, 1.16, .3), (amphora, 1.06, 1.36, 1.22, 2.1), (bird, .84, 3.35, 1.74, 4.0), (statue, 1.18, 5.55, 1.14, 5.2)]
X0, X_IN = 1.60, -2.75               # where the horse stands at t = 0; where things enter, in the dark


def train(t):
    """Silhouettes in the object plane at time t: [(polygons, name, x, z, tilt)], wrapped where the wall is dark."""
    out = []; w = 2 * math.pi
    for f, size, at, base, ph in TRAIN:
        x = (X0 + at + t * PERIOD - X_IN) % PERIOD + X_IN     # carried left to right
        z = base + .016 * math.sin(w * 7 * t + ph) + .010 * math.sin(w * 4 * t + 2 * ph)
        x += .018 * math.sin(w * 7 * t + ph + 1)
        tilt = .016 * math.sin(w * 5 * t + ph) + .010 * math.sin(w * 3 * t + 1.7 * ph)
        polys = list(POLY[f.__name__])
        gx, gz = to_plane(x, z)
        out.append((polys, f.__name__, gx, gz, tilt, size / MAG))
    return out


def _poly():
    d = {}
    for f, *_ in TRAIN:
        p = f(); lo = min(q[:, 1].min() for q in p)
        d[f.__name__] = p + [stroke([(-.005, lo + .06, .036), (.004, lo - .5, .034), (-.004, lo - 1.4, .038)], 3)]   # the pole
    return d


POLY = _poly()


# ------------------------------------------------------------------ the loop
def silhouette(res, ss=2):
    """Draw each object's outline once, big, blurred by the flame as seen through the object plane: name -> (image, x0, z0)."""
    from PIL import Image, ImageDraw
    d = {}
    for f, size, *_ in TRAIN:
        polys, k = POLY[f.__name__], size / MAG / res
        x0, z1, w, h = -1.1, 1.6, 2.2, 3.4
        im = Image.new('L', (int(w * k * ss), int(h * k * ss)), 0); dr = ImageDraw.Draw(im)
        for p in polys: dr.polygon([((x - x0) * k * ss, (z1 - z) * k * ss) for x, z in p], fill=255)
        q = np.asarray(im.resize((im.width // ss, im.height // ss), Image.BOX), 'f') / 255
        d[f.__name__] = (disc(q, FIRE_R * (1 - 1 / MAG) / res), x0, z1, k)
    return d


def disc(q, r):
    from scipy.signal import fftconvolve
    n = int(r) + 2; y, x = np.mgrid[-n:n + 1, -n:n + 1]; k = np.clip(r + .5 - np.hypot(x, y), 0, 1)
    return np.clip(fftconvolve(q, k / k.sum(), mode='same'), 0, 1).astype('f')


def setup(d):
    global D1, D2, I1, A, LUT, GX, GZ, SIL, ENTER, H, W, PX
    D1, D2, F1, A, pos = (np.load(f'{d}/{n}.npy') for n in ('D1', 'D2', 'F1', 'A', 'pos'))
    H, W = D1.shape[:2]; PX = W / 1600
    pos = pos - 10
    lo = lambda q: gaussian_filter(q, (9 * PX, 9 * PX, 0))      # bounced light is smooth: take its level from the renders, its grain from the fill
    I1 = np.maximum(lo(F1 - D1), 0) * np.clip(A / (lo(A) + 1e-5), .1, 2.5); LUT = np.load(f'{d}/lut.npy')
    s = (PLANE - FIRE[1]) / (pos[..., 1] - FIRE[1])            # the ray from the fire to each wall point meets the object plane here
    GX, GZ = FIRE[0] + (pos[..., 0] - FIRE[0]) * s, FIRE[2] + (pos[..., 2] - FIRE[2]) * s
    ENTER = np.clip((pos[..., 0] - X_IN - .15) / .9, 0, 1); ENTER = ENTER * ENTER * (3 - 2 * ENTER)
    SIL = silhouette(.0016 / PX if PX < 1 else .0016)


def view(lin):
    n = LUT.shape[0]; u = (np.log2(np.clip(lin, 2 ** -13, 2 ** 5)) + 13) / 18 * (n - 1)
    c = [u[..., 2], u[..., 1], u[..., 0]]
    return np.stack([map_coordinates(LUT[..., i], c, order=1, mode='nearest') for i in range(3)], -1)


def seen(t, dx=0., dz=0.):
    """How much of the fire each wall point sees past the carried things. dx, dz: the flame leaning."""
    k_ = 1 - 1 / MAG; v = np.ones(GX.shape, 'f')
    for polys, name, x, z, tilt, size in train(t):
        im, x0, z1, k = SIL[name]
        u, w = (GX + dx * k_ - x), (GZ + dz * k_ - z)
        c, s = math.cos(tilt), math.sin(tilt); u, w = u * c + w * s, -u * s + w * c
        row, col = (z1 - w / size) * k, (u / size - x0) * k
        box = (row > -1) & (row < im.shape[0]) & (col > -1) & (col < im.shape[1])
        if box.any(): v[box] *= 1 - map_coordinates(im, [row[box], col[box]], order=1, mode='constant')
    return 1 - (1 - v) * ENTER


cyc = lambda t, *q: sum(a * math.sin(2 * math.pi * (n * t + p)) for n, a, p in q)


def frame(t):
    # the fire breathes: slow swells, small uneven flutter, all whole cycles of the loop
    b = 1 + cyc(t, (3, .014, .1), (7, .010, .6), (19, .008, .3), (29, .006, .8), (43, .004, .2))
    m = .30 + cyc(t, (5, .11, .4), (11, .08, .9), (23, .05, .15))       # how far it leans to its second place
    v = seen(t, *(cyc(t, (5, .012, .4), (17, .006, .2)), cyc(t, (4, .010, .7), (13, .006, .5))))[..., None]
    spread = gaussian_filter(v[::4, ::4, 0], 26 * PX)
    spread = map_coordinates(spread, np.mgrid[0:H, 0:W].astype('f') / 4, order=1, mode='nearest')[..., None]
    return b * ((D1 * (1 - m) + D2 * m) * v + I1 * spread) + A * (.85 + .15 * b)


rng = np.random.default_rng(8)
MOTES = [dict(x=rng.uniform(330, 1590), y=rng.uniform(10, 470), r=rng.uniform(.8, 2.4), a=rng.uniform(.010, .040), p=rng.uniform(0, 1, 4), ax=rng.uniform(12, 46), ay=rng.uniform(8, 30)) for _ in range(34)]
EMBERS = [dict(x=rng.uniform(760, 1540), y=rng.uniform(330, 520), rise=rng.uniform(170, 330), r=rng.uniform(.9, 1.7), p=rng.random(), life=rng.uniform(.22, .36), dr=rng.uniform(-70, 20), q=rng.random(3)) for _ in range(9)]


def dot(im, x, y, r, col):
    q = int(r * 4) + 2; x0, y0 = int(x), int(y)
    if not (q <= x0 < W - q and q <= y0 < H - q): return
    yy, xx = np.mgrid[y0 - q:y0 + q + 1, x0 - q:x0 + q + 1]; d2 = ((xx - x) ** 2 + (yy - y) ** 2) / (r * r)
    im[y0 - q:y0 + q + 1, x0 - q:x0 + q + 1] += (np.exp(-d2) + .10 * np.exp(-d2 / 7))[..., None] * np.asarray(col, 'f')


def picture(t):
    lin = frame(t)
    for m in MOTES:
        x = m['x'] + m['ax'] * cyc(t, (1, 1, m['p'][0]), (2, .3, m['p'][1])); y = m['y'] + m['ay'] * cyc(t, (1, 1, m['p'][2]))
        dot(lin, x * PX, y * PX, m['r'] * PX, np.array([1, .62, .32]) * m['a'] * (.6 + .4 * cyc(t, (3, 1, m['p'][3]))))
    for e in EMBERS:
        u = ((t - e['p']) % 1) / e['life']
        if u < 1:
            x = e['x'] + e['dr'] * u + 14 * math.sin(6.28 * (1.3 * u + e['q'][0])) * u; y = e['y'] - e['rise'] * u ** .9
            dot(lin, x * PX, y * PX, e['r'] * PX, np.array([1, .36, .08]) * 1.1 * min(1, u * 6) * (1 - u) ** 1.2 * (.8 + .2 * math.sin(40 * u + 6 * e['q'][1])))
    return view(lin).astype('f')


def _one(k_n): return picture(k_n[0] / k_n[1])


if __name__ == '__main__':
    from multiprocessing import Pool
    src, out = sys.argv[1:3]
    setup(src)
    N = SECS * 24
    from loop import grain, encode
    os.environ.setdefault('CRF', '24')                         # the grain of the rock moves with the firelight, which costs bits
    with Pool(4) as pool:
        encode((grain(im, k, .0055) for k, im in enumerate(pool.imap(_one, [(k, N) for k in range(N)], chunksize=2))), out)
