"""The trolley problem: turn the light passes of trolley.py into the loop.

python trolley_post.py DIR OUT      DIR holds the .npy passes made by `trolley.py DIR --passes` (see trolley.job)

The path tracer gives the scene without any fog: the day (A) and the lamp (L) as separate linear light, the lever cut out
(LA, LL), and the depth of every pixel averaged over the lens (Z). Here the fog is laid in as a stack of slabs that drift at
their own speeds, with the far things (trees, tram, the six at work) standing between them, and the lamp glowing in it.
Every movement is a sum of whole cycles, so the loop has no seam.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
from scipy.signal import fftconvolve

# ------------------------------------------------------------------ geometry shared with trolley.py (metres; z = 0 is the top of the sleepers)
CAM, LENS, FSTOP, VP = (0., 0., .95), 50., 2.8, (1040, 215)      # VP: where the lines meet, in pixels of a 1600 x 700 frame
F = LENS / 36 * 1600
GAUGE, XC, Y0, YF = 1.0, -1.15, 7.0, 94.0                        # metre gauge; the track's middle; the points; where the lines have joined again
LEVER, LS = (.317, 3.9, .0), 1.0
LAMP, LAMPCOL, RIM = (-1.15, 122., 1.25), (1., .53, .19), 60.
R, OFF = 105., 2.3                                                 # radius of the curves, sideways shift of each line
_T1 = math.sqrt(2 * R * OFF / 2)
SECS = 16
ZL = 45.                                                          # the depth pass holds exp(-distance / ZL)


def split(y):
    """How far each line has moved from the middle at distance y."""
    t = np.maximum(np.minimum(np.asarray(y, float) - Y0, YF - np.asarray(y, float)), 0)
    return np.where(t < _T1, t * t / (2 * R), np.where(t < 2 * _T1, OFF - np.maximum(2 * _T1 - t, 0) ** 2 / (2 * R), OFF))
t_at = lambda q: math.sqrt(2 * R * q)
px = lambda x, d: VP[0] + F * (x - CAM[0]) / d
py = lambda z, d: VP[1] - F * (z - CAM[2]) / d
coc = lambda d: LENS / FSTOP * LENS * (d - LEVER[1]) / (d * (LEVER[1] * 1000 - LENS)) / 36 * 1600 * 1.          # blur diameter in pixels
cyc = lambda t, *q: sum(a * math.sin(2 * math.pi * (n * t + p)) for n, a, p in q)

# ------------------------------------------------------------------ the fog
DW, DT = 52., 118.                                                # the six at work; the tram
EDGE = [4.4, 8, 13, 20, 30, 41, DW, 72, 96, DT, 180, 420]        # slabs of fog between these distances
REACH = 47.                                                       # distance over which the fog takes all but 1/e of the light
WIND = .17                                                        # metres per second
Q = 4                                                             # fog is computed at a quarter of the size


def bank(i):
    """Spectrum of slab i on a tile twice the frame, and the whole number of turns each wave makes in one loop."""
    r = np.random.default_rng(70 + i); d = (EDGE[i] * EDGE[i + 1]) ** .5; h, w = 256, 800; f = F / Q * PX / d
    ky, kx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    lx, lz = 7.5 * f, 1.5 * f                                     # size of a bank in pixels: long and low
    k2 = (kx * lx) ** 2 + (ky * lz) ** 2
    amp = 1 / (1 + 6 * k2) ** 1.45 * (k2 > 0) * np.exp(-(kx ** 2 + ky ** 2) * 60)
    sp = amp * np.exp(2j * np.pi * r.random((h, w // 2 + 1))); n = np.fft.irfft2(sp, (h, w)); sp /= n.std()
    speed = WIND * F / Q * PX / d * (1 if i % 3 else .55) * SECS       # tile pixels per loop
    turns = np.rint(kx * speed + .5 * np.sin(ky * 90 + i) * (kx * lx) ** .5)
    return sp, turns


def noise(i, t):
    sp, n = BANK[i]; return np.fft.irfft2(sp * np.exp(-2j * np.pi * n * t), (256, 800))[:HQ, :WQ].astype('f')
up = lambda q: zoom(q, (H / q.shape[0], W / q.shape[1]), order=1, mode='nearest', grid_mode=True)[:H, :W]


# ------------------------------------------------------------------ far things, drawn as outlines and blurred by the lens
from PIL import Image, ImageDraw
def disc(q, r):
    n = int(r) + 2; y, x = np.mgrid[-n:n + 1, -n:n + 1]; k = np.clip(r + .5 - np.hypot(x, y), 0, 1); return np.clip(fftconvolve(q, k / k.sum(), mode='same'), 0, 1).astype('f')


class Sheet:
    """A patch of the picture at distance d, drawn in metres."""
    def __init__(s_, d, x0, x1, y0, y1, ss=4):
        s_.d, s_.ss = d, ss; s_.x0, s_.y0 = int(x0 * PX), int(y0 * PX); s_.w, s_.h = int(x1 * PX) - s_.x0, int(y1 * PX) - s_.y0
        s_.im = Image.new('L', (s_.w * ss, s_.h * ss), 0); s_.dr = ImageDraw.Draw(s_.im); s_.m = F / d * PX * ss
    def p(s_, x, z): return ((px(x, s_.d) * PX - s_.x0) * s_.ss, (py(z, s_.d) * PX - s_.y0) * s_.ss)
    def limb(s_, pts, w, v=255):
        q = [s_.p(*a) for a in pts]; w = np.broadcast_to(w, len(q)) * s_.m / 2
        for (x0, y0), (x1, y1), r0, r1 in zip(q, q[1:], w, w[1:]):
            L = math.hypot(x1 - x0, y1 - y0) + 1e-6; nx, ny = (y1 - y0) / L, -(x1 - x0) / L
            s_.dr.polygon([(x0 + nx * r0, y0 + ny * r0), (x1 + nx * r1, y1 + ny * r1), (x1 - nx * r1, y1 - ny * r1), (x0 - nx * r0, y0 - ny * r0)], fill=v)
        for (x, y), r in zip(q, w): s_.dr.ellipse((x - r, y - r, x + r, y + r), fill=v)
    def poly(s_, pts, v=255): s_.dr.polygon([s_.p(*a) for a in pts], fill=v)
    def done(s_, blur=1.):
        q = np.asarray(s_.im.resize((s_.w, s_.h), Image.BOX), 'f') / 255; return disc(q, coc(s_.d) / 2 * PX * blur)
    def put(s_, q):
        full = np.zeros((H, W), 'f'); y0, x0 = max(s_.y0, 0), max(s_.x0, 0); y1, x1 = min(s_.y0 + s_.h, H), min(s_.x0 + s_.w, W); full[y0:y1, x0:x1] = q[y0 - s_.y0:y1 - s_.y0, x0 - s_.x0:x1 - s_.x0]; return full


def elbow(a, b, l1, l2, side):
    dx, dz = b[0] - a[0], b[1] - a[1]; L = min(math.hypot(dx, dz), (l1 + l2) * .999); h = math.atan2(dz, dx); c = math.acos(np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L + 1e-9), -1, 1))
    return (a[0] + l1 * math.cos(h + side * c), a[1] + l1 * math.sin(h + side * c))


def person(S, x, z, face, lean, sink, hands, tool=None, coat=1., k=1.):
    """face = +1 looks right. lean: of the back, radians. sink: how far the hips drop. hands: two points from the feet. tool: a line, with a head."""
    q = lambda a, b: (x + face * a * k, z + b * k)
    hip = (-.10 * math.sin(lean) - .10 * sink, .90 - sink); sh = (hip[0] + .50 * math.sin(lean), hip[1] + .50 * math.cos(lean)); hd = (sh[0] + .20 * math.sin(lean * 1.1), sh[1] + .20 * math.cos(lean * 1.1) + .02)
    for fx in (.16, -.15):
        ft = (fx, .05); kn = elbow(hip, ft, .45, .45, 1); S.limb([q(*hip), q(*kn), q(*ft)], [.19 * k, .145 * k, .11 * k]); S.limb([q(fx - .05, .04), q(fx + .16, .035)], .08 * k)
    S.limb([q(*hip), q((hip[0] + sh[0]) / 2, (hip[1] + sh[1]) / 2), q(*sh)], [.30 * k * coat, .29 * k, .27 * k])
    S.limb([q(*sh), q(*hd)], .11 * k); S.limb([q(hd[0], hd[1] - .02), q(hd[0] + .01, hd[1] + .06)], .185 * k)
    S.limb([q(hd[0] - .09, hd[1] + .10), q(hd[0] + .15, hd[1] + .085)], .05 * k)                 # a cap
    if tool:
        a, b, kind = tool; S.limb([q(*a), q(*b)], .045 * k); L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        if kind == 'pick': S.limb([q(b[0] - uz * .27 - ux * .07, b[1] + ux * .27 - uz * .07), q(*b), q(b[0] + uz * .27 - ux * .07, b[1] - ux * .27 - uz * .07)], [.03 * k, .07 * k, .03 * k])
        if kind == 'spade': S.limb([q(*b), q(b[0] + ux * .26, b[1] + uz * .26)], [.17 * k, .13 * k])
    for h in hands: S.limb([q(sh[0], sh[1] - .03), q(*elbow(sh, h, .31, .30, -1)), q(*h)], [.13 * k, .105 * k, .085 * k])


def along(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
ease = lambda t, n, p, k=0.: .5 - .5 * math.cos(2 * math.pi * (n * t + p) + k * math.sin(2 * math.pi * (n * t + p)))


def swinging(S, x, z, face, t, n, p, k=1.):
    """Lifts a pick, slowly, and lets it down."""
    e = ease(t, n, p, .5); lean = .75 - .62 * e; hip = (-.1 * math.sin(lean), .9); c = (hip[0] + .5 * math.sin(lean), hip[1] + .5 * math.cos(lean)); th = -.95 + 2.05 * e
    h0 = (c[0] + .46 * math.cos(th), c[1] + .46 * math.sin(th)); ph = -.80 + 2.75 * e; b = (h0[0] + .72 * math.cos(ph), h0[1] + .72 * math.sin(ph)); person(S, x, z, face, lean, .06 * (1 - e), [h0, along(h0, b, .28)], (h0, b, 'pick'), k=k)
def digging(S, x, z, face, t, n, p, k=1.):
    e = ease(t, n, p); a, b = (.22 + .05 * e, .98 + .12 * e), (.72 - .05 * e, .10 + .34 * e); person(S, x, z, face, .62 - .30 * e, .08 * (1 - e), [along(a, b, .05), along(a, b, .45)], (a, b, 'spade'), k=k)
def leaning(S, x, z, face, t, n, p, k=1.):
    e = ease(t, n, p); a, b = (.36, 1.12), (.42, .24); person(S, x, z, face, .16 + .035 * e, .0, [(.35, 1.13), (.30, 1.10)], (a, b, 'spade'), k=k)
def bending(S, x, z, face, t, n, p, k=1.):
    e = ease(t, n, p); a, b = (.45, .62 + .10 * e), (.86, .02); person(S, x, z, face, 1.05 - .12 * e, .20, [along(a, b, .05), along(a, b, .30)], (a, b, ''), k=k)
def standing(S, x, z, face, t, n, p, k=1.):
    e = ease(t, n, p); person(S, x, z, face, .05 + .03 * e, 0, [(.10, .82), (-.06, .84)], None, 1.12, k)


def six(t):
    S = Sheet(DW, 780, 1200, 90, 330); o = float(split(DW)); L, Rr = XC - o, XC + o
    swinging(S, L - .95, 0, 1, t, 2, .10); leaning(S, L - .30, .0, 1, t, 1, .3, .97); bending(S, L + .75, 0, -1, t, 2, .55, 1.02); standing(S, L + 1.35, .02, -1, t, 1, .7, 1.03); digging(S, L - 2.0, -.02, 1, t, 3, .4, .98)
    digging(S, Rr + .05, 0, -1, t, 2, .85)
    return S


def trees(d, seed, n, size, x0=-200, x1=1900):
    r = np.random.default_rng(seed); S = Sheet(d, -60, 1660, -60, 420, 3); base = -.3
    def grow(x, z, a, L, w, k):
        x1_, z1_ = x + L * math.sin(a), z + L * math.cos(a); m = (x + (x1_ - x) * .5 + r.normal(0, .05) * L, z + (z1_ - z) * .5); S.limb([(x, z), m, (x1_, z1_)], [w, w * .86, w * .72])
        if k == 0: return
        for _ in range(r.integers(2, 4)): grow(x1_, z1_, a + r.normal(0, .46) - .10 * a, L * r.uniform(.62, .86), w * .62, k - 1)
        if k > 1 and r.random() < .7: grow(*m, a + r.choice([-1, 1]) * r.uniform(.5, 1.), L * .6, w * .45, k - 2)
    for _ in range(n):
        X = (r.uniform(x0, x1) - VP[0]) * d / F
        if abs(X - XC) < 5.5: continue
        h = size * r.uniform(.6, 1.25); grow(X, base, r.normal(0, .07), h * .30, h * .034, 6)
    xs = np.linspace(-60, 1660, 90); hz = .8 + 1.5 * np.abs(gaussian_filter(r.normal(0, 1, 90), 2.2)) * 2.0             # hedge and scrub below them
    for x, h in zip(xs, hz):
        X = (x - VP[0]) * d / F
        if abs(X - XC) > 5: S.limb([(X, base - .5), (X + r.normal(0, .4), h * min(1, (abs(X - XC) - 5) / 4))], [2.2, 1.3], 230)
    return S.put(S.done())


def tram():
    S = Sheet(DT, 960, 1090, 120, 260, 8); x = LAMP[0]; b = 1.12
    S.poly([(x - b, .35), (x - b, 2.4), (x - b * .93, 3.0), (x - b * .75, 3.28), (x + b * .75, 3.28), (x + b * .93, 3.0), (x + b, 2.4), (x + b, .35)]); S.limb([(x, 3.3), (x + .1, 5.5)], .08); S.limb([(x - .55, 5.52), (x + .75, 5.52)], .07); body = S.put(S.done())
    S = Sheet(DT, 960, 1090, 120, 260, 8)
    for q in (-.68, 0, .68): S.poly([(x + q - .29, 1.75), (x + q - .29, 2.55), (x + q + .29, 2.55), (x + q + .29, 1.75)])
    return body, S.put(S.done())


# ------------------------------------------------------------------ setting up
def setup(d):
    global A, L, LA, LL, FR, LUT, H, W, PX, HQ, WQ, BANK, FOG, HALO, CORE, TREES, TRAM, SHADE, SPOT, DIST, LG
    A, L, LA, LL, Z = (np.load(f'{d}/{n}.npy').astype('f') for n in ('A', 'L', 'LA', 'LL', 'Z')); LUT = np.load(f'{d}/lut.npy').astype('f'); SPOT = np.load(f'{d}/spots.npy')
    H, W = A.shape[:2]; PX = W / 1600; HQ, WQ = H // Q + 1, W // Q + 1
    DIST = np.clip(-ZL * np.log(np.clip(Z[..., 0], 1e-9, 1)), 3, 1e4); A, L = A[..., :3], L[..., :3]
    FR = [np.clip((DIST - a) / (b - a), 0, 1).astype('f') for a, b in zip(EDGE, EDGE[1:])]
    BANK = [bank(i) for i in range(len(EDGE) - 1)]
    y, x = np.mgrid[0:H, 0:W].astype('f') / PX
    # colour of the fog itself: palest low down where the day is coming, dull overhead and at the sides
    ry = (y - VP[1]) / 700; side = np.exp(-((x - 1010) / 760) ** 2)
    v = (.045 + .235 * np.exp(-(np.minimum(ry, 0) / .20) ** 2)) * (.34 + .66 * side); v = v * (1 - .45 * np.clip(ry / .55, 0, 1))
    FOG = v[..., None] * np.array([.60, .78, 1.0], 'f') + (np.exp(-((x - 1010) / 520) ** 2 - ((y - 215) / 105) ** 2) * .035)[..., None] * np.array([1, .86, .70], 'f')
    lx, ly = px(LAMP[0], LAMP[1]), py(LAMP[2], LAMP[1]); r = np.hypot(x - lx, (y - ly) * 1.04)
    HALO = .85 * np.exp(-(r / 13) ** 1.3) + .34 / (1 + (r / 32) ** 2) ** 1.2 + .11 / (1 + (r / 120) ** 2) ** 1.5
    q = np.clip(coc(LAMP[1]) / 2 + 2.0 - r, 0, 2.) / 2.; CORE = gaussian_filter(q.astype('f'), 1.7 * PX)
    TREES = {8: trees(96, 5, 15, 11.), 10: trees(180, 9, 30, 15.), 7: trees(72, 23, 5, 8., 1280, 1750)}; TRAM = tram()
    ease_ = np.clip((y - 360) / 260, 0, 1); SHADE = (1 - .40 * np.exp(-(np.abs(x - 380) / 480) ** 3) * ease_ * ease_ * (3 - 2 * ease_))[..., None]        # the headline sits here
    LG = np.log(np.clip(DIST, 4, 200)).astype('f')


def view(lin):
    n = LUT.shape[0]; u = (np.log2(np.clip(lin, 2 ** -13, 2 ** 5)) + 13) / 18 * (n - 1); c = [u[..., 2], u[..., 1], u[..., 0]]
    return np.stack([map_coordinates(LUT[..., i], c, order=1, mode='nearest') for i in range(3)], -1)


breath = lambda t: 1 + cyc(t, (1, .026, .12), (2, .016, .55), (3, .009, .30), (5, .004, .8))             # the lamp, as the banks pass before it
AMB, LMP, LGAIN, EXPO, HAL, CORES = 1.0, 1.0, 4.2, 2.1, 2.5, 2.6
WARM = np.array(LAMPCOL, 'f')


def drop(im, x, y, r, tall=1., alpha=1.):
    """A bead of water holds the scene upside down: dark above, light below, one spark."""
    n = int(r * tall + r) + 3; x0, y0 = int(x), int(y)
    if not (n <= x0 < W - n and n <= y0 < H - n): return
    yy, xx = np.mgrid[y0 - n:y0 + n + 1, x0 - n:x0 + n + 1].astype('f'); u, v = (xx - x) / r, (yy - y) / (r * tall); q = np.hypot(u, v); a = np.clip((1 - q) * r + .5, 0, 1)[..., None]
    c = (.03 + .34 * np.clip(.5 + .75 * v, 0, 1) ** 2)[..., None] * np.array([.62, .80, 1.], 'f') + np.exp(-((u + .3) ** 2 + (v + .4) ** 2) * 9)[..., None] * .5
    p = im[y0 - n:y0 + n + 1, x0 - n:x0 + n + 1]; p += (c - p) * a * alpha


FALLS = [(0, .30, .26), (0, .815, .30), (1, .57, .34)]            # where, when it lets go, how long it gathers (parts of the loop)


def picture(t):
    b = breath(t); out = np.zeros((H, W, 3), 'f'); V = np.ones((H, W), 'f'); S = six(t); men = S.put(S.done())
    lampf = b * LMP; body, win = TRAM
    for i in range(len(EDGE) - 1):
        d0, d1 = EDGE[i], EDGE[i + 1]; dm = (d0 * d1) ** .5; n = noise(i, t)
        z = CAM[2] - (np.mgrid[0:HQ, 0:WQ][0] * Q / PX - VP[1]) * dm / F                          # height above ground at this distance: the fog lies low
        dens = (.62 + .75 * np.exp(-np.maximum(z, 0) / 2.2)) * np.clip(1 + (.34 + .42 * min(1, i / 4)) * n, .10, 3.) * (.55 if i == 0 else .62 if d0 >= DW else 1)
        e = np.exp(-up((dens * (d1 - d0) / REACH).astype('f')) * FR[i]); g = V * (1 - e)
        near = min(1, dm / 90); out += g[..., None] * (FOG * (1 + (.07 + .10 * min(1, i / 5)) * up(np.clip(n, -2.2, 2.6)))[..., None] + (lampf * HAL * near ** 1.3 * HALO)[..., None] * WARM); V *= e
        far = np.clip(FR[i] * 6 - 5, 0, 1)
        def over(al, col): 
            nonlocal V, out
            al = al * far; out += (V * al)[..., None] * col; V = V * (1 - al)
        if d1 == DW: over(men * .96, np.array([.010, .012, .014], 'f'))
        if i + 1 in TREES: over(TREES[i + 1] * .9, np.array([.012, .015, .018], 'f'))
        if d1 == DT:
            over(body * .93, np.array([.016, .016, .018], 'f')); out += (far * win * .020 * b)[..., None] * WARM; out += (far * CORE * CORES * lampf)[..., None] * np.array([1, .78, .48], 'f')
    # the lamp's light on the ground swells and fades along the line as the banks go by
    w = 1 + .075 * np.sin(LG * 3.1 + 2 * math.pi * (2 * t)) + .055 * np.sin(LG * 7.3 - 2 * math.pi * (3 * t + .3))
    out += V[..., None] * (AMB * A + (lampf * LGAIN * w)[..., None] * L)
    al = LA[..., 3:4]; out = out * (1 - al) + (AMB * LA[..., :3] + lampf * LL[..., :3]) * .97 + al * FOG * .022
    for k, at, life in FALLS:                                      # a drop gathers, hangs, falls
        x, d, z = SPOT[k]; X, Y = px(x, d) * PX, py(z, d) * PX; u = (t - at) % 1
        if u > 1 - life: q = 1 - (1 - u) / life; r = (.6 + 1.65 * q ** .6) * PX; drop(out, X, Y + r * (.35 + .75 * q ** 3), r, 1 + .28 * q ** 4)
        sec = u * SECS
        if sec < .5: y = Y + 2 + .5 * 9.81 * sec ** 2 * F / d * PX; drop(out, X, y, 1.9 * PX, 1 + 9.81 * sec * F / d * PX / 48 / (1.9 * PX), .6)
    out *= SHADE; q = out[::Q, ::Q]; q = gaussian_filter(np.clip(q, 0, 6), (14 * PX, 14 * PX, 0)); out = out * .955 + .045 * up3(q)          # the lens blooms a little
    return view(out * EXPO).astype('f')


up3 = lambda q: np.stack([up(q[..., i]) for i in range(3)], -1)
def _one(k_n): return picture(k_n[0] / k_n[1])


if __name__ == '__main__':
    from multiprocessing import Pool
    src, out = sys.argv[1:3]; setup(src); N = SECS * 24
    from loop import grain, encode
    with Pool(4) as pool: encode((grain(im, k, .007) for k, im in enumerate(pool.imap(_one, [(k, N) for k in range(N)], chunksize=2))), out)
