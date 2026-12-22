"""Turn the bat's layers into the loop:  python bat_post.py DIR OUT
DIR has b000.npz… (one wingbeat) and m000.npz… (one flutter of the moth), from bat.py. The night behind them is computed here."""
import glob, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from loop import W, H, FPS, grain, encode

TAU = 2 * math.pi
yy, xx = np.mgrid[0:H, 0:W].astype('f')
sm = lambda x, lo=0., hi=1.: (lambda u: u * u * (3 - 2 * u))(np.clip((x - lo) / (hi - lo), 0, 1))
MOON = (1400., 112., 41.)                                  # x, y, radius


def develop(L):
    """Linear light to the screen: a soft shoulder, a little colour lost in the highlights."""
    L = np.maximum(L, 0) * 1.0; Y = L.mean(-1, keepdims=True); L = L + (Y - L) * np.clip(Y * .35, 0, .5)
    x = 1 - np.exp(-L * 1.45); x = x * (.62 + .38 * sm(x, 0, .16))            # a denser foot, like film
    return np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.35) - .055)


def disc(im, r):
    """Blur by an open aperture, not a Gaussian."""
    n = int(math.ceil(r)) + 1; y, x = np.mgrid[-n:n + 1, -n:n + 1]; k = np.clip(r + .5 - np.hypot(x, y), 0, 1); k /= k.sum()
    from scipy.signal import fftconvolve
    p = np.pad(im, n, mode='edge'); return fftconvolve(p, k, 'same')[n:-n, n:-n].astype('f')


def fbm(w, h, sx, sy, seed, octs=6, gain=.55):
    """Tiling cloud noise with features sx by sy pixels."""
    fx, fy = np.fft.fftfreq(w)[None], np.fft.fftfreq(h)[:, None]; g = np.random.default_rng(seed); out = 0
    F = np.fft.fft2(g.normal(0, 1, (h, w)))
    k = np.sqrt((fx * sx) ** 2 + (fy * sy) ** 2) + .35
    A = k ** -1.75 * (k < 2 ** octs)
    o = np.real(np.fft.ifft2(F * A)); return ((o - o.mean()) / o.std()).astype('f')


# ---------------------------------------------------------------- the trees
def conifer(d, x, base, h, g, ss):
    """The outline of a spruce, bough by bough."""
    w = h * g.uniform(.15, .21); n = int(h / 5.5); lean = g.normal(0, .012) * h
    px = lambda a_, b_: (a_ * ss, b_ * ss)
    d.polygon([px(x - h * .008, base), px(x + h * .008, base), px(x + lean + .4, base - h), px(x + lean - .4, base - h)], fill=255)
    gap = g.uniform(.3, .8)
    for i in range(n):
        u = (i + g.uniform(-.3, .3)) / n                     # 0 at the tip
        if u < .015: continue
        y = base - h * (1 - u); cx = x + lean * (1 - u)
        for sd in (-1, 1):
            if g.random() < .07 + .10 * (abs(u - gap) < .05): continue
            L = w * (u ** .82) * g.uniform(.62, 1.12); dr = L * (.16 + .42 * u) * g.uniform(.7, 1.3); th = 2.2 + L * .15
            tip = (cx + sd * L, y + dr - L * .06)
            d.polygon([px(cx, y - 1.5), px(cx + sd * L * .5, y + dr * .42), px(*tip), px(cx + sd * L * .72, y + dr * .9 + th * .7), px(cx + sd * L * .4, y + dr * .62 + th), px(cx, y + th * 1.2)], fill=255)
            for _ in range(int(L / 4)):                      # hanging twigs
                v = g.uniform(.2, .98); a_, b_ = cx + sd * L * v, y + dr * v ** 1.1
                d.line([px(a_, b_), px(a_ + sd * g.uniform(0, 2.5), b_ + g.uniform(2, 4 + th))], fill=255, width=max(1, int(ss * 1.1)))


def treeline(seed, top, spread, hmin, hmax, step, blur, pad=40):
    """Coverage of one row of the wood. top(x): height of the canopy in the frame."""
    ss = 2; g = np.random.default_rng(seed); w, h = W + 2 * pad, H + pad; im = Image.new('L', (w * ss, h * ss), 0); d = ImageDraw.Draw(im)
    lump = gaussian_filter(g.normal(0, 1, w + 400), step * 5); lump /= lump.std(); fine = gaussian_filter(g.normal(0, 1, w + 400), step * 1.6); fine /= fine.std()
    x = -20.
    while x < w + 20:                                        # groups of trees, clearings, a few old giants
        c = lump[int(x) + 100] + .5 * fine[int(x) + 100]; big = g.random()
        t = top(x - pad) - c * spread * .9 + g.normal(0, spread * .7) - (big < .07) * spread * g.uniform(1.2, 2.6); hh = g.uniform(hmin, hmax) * (1.25 if big < .07 else 1)
        if g.random() < float(sm(c, -1.5, -.4)): conifer(d, x, t + hh, hh, g, ss)
        x += step * g.gamma(1.3, .75) * float(np.interp(c, [-1.2, 1.2], [2.4, .75])) + 1.5
    A = np.asarray(im.resize((w, h), Image.LANCZOS), 'f') / 255
    A = np.maximum(A, sm(np.mgrid[0:h, 0:w][0].astype('f') - np.array([top(q - pad) for q in range(w)])[None], hmin * .35, hmin * 1.7))
    return disc(A, blur)


class Night:
    def __init__(self):
        soft = lambda *q: gaussian_filter(fbm(2048, 1024, *q), 5, mode='wrap')
        self.cl = [soft(900, 330, 3), soft(430, 150, 8), soft(620, 210, 21)]
        self.mist = [gaussian_filter(soft(700, 230, 31), 9, mode='wrap'), gaussian_filter(soft(520, 190, 37), 9, mode='wrap')]
        x = lambda *p: (lambda q: float(np.interp(q, *zip(*p))))
        self.rows = [  # a valley: canopy profile, mist in front of it, blur, how much the hand-held camera moves it
            (treeline(1, x((0, 418), (300, 455), (650, 476), (1000, 484), (1250, 470), (1600, 420)), 11, 42, 90, 13, 5), .74, 4.0),
            (treeline(2, x((0, 400), (250, 470), (640, 528), (1000, 536), (1300, 508), (1600, 425)), 17, 100, 190, 27, 7.5), .36, 6.0),
            (treeline(3, x((0, 330), (120, 440), (380, 565), (760, 640), (1180, 640), (1400, 560), (1520, 430), (1600, 330)), 34, 230, 380, 62, 12), .07, 10.0)]
        self.bank = [(q * sm(gaussian_filter(fbm(W, H, 420, 160, sd), 10), .0, 1.3))[..., None] for q, sd in ((.92, 51), (.55, 57))]   # banks of mist that swallow part of the wood
        mx, my, r = MOON; d = np.hypot(xx - mx, yy - my); self.d = d
        face = 1 - .22 * sm(gaussian_filter(fbm(W, H, 60, 60, 5), 5), .2, 1.2)
        self.moon = disc((np.clip(r + .5 - d, 0, 1) * face).astype('f'), 13)
        self.glow = [np.exp(-(d / 95) ** 1.5), 1 / (1 + (d / 170) ** 2), 1 / (1 + (np.hypot((xx - mx) * .62, yy - my) / 420) ** 2)]

    def cloud(self, k, t, drift, seam=2):
        """Cloud that drifts for ever: two copies half a loop apart, each fading out before it jumps back."""
        out = 0; ph = [(t + .5 * i) % 1 for i in range(2)]
        for i, p in enumerate(ph):
            w = math.sin(math.pi * p) ** 2
            f = self.F[k][i]; q = drift * (p - .5); j = math.floor(q); a_ = q - j
            r = lambda n: np.roll(f, n, 1)[:H, :W]
            out = out + w * (r(j) * (1 - a_) + r(j + 1) * a_)
        return out

    def prepare(self):
        self.F = {}
        for k, f in enumerate(self.cl + self.mist): self.F[k] = (f, np.roll(f, (311, 977), (0, 1)))

    def frame(self, t):
        """The night at time t of the loop, linear light."""
        if not hasattr(self, 'F'): self.prepare()
        c = .70 * self.cloud(0, t, 120) + .42 * self.cloud(1, t, 170) + .35 * self.cloud(2, t, 95)
        den = sm(c + .25 - .5 * sm(yy, 330, 520), -.9, 1.5)                  # optical depth, 0..1
        g0, g1, g2 = self.glow
        base = np.stack([np.interp(yy[:, 0], [0, 260, 480, 700], q) for q in ([.0030, .0052, .0135, .010], [.0052, .0088, .0200, .015], [.0115, .0178, .0330, .024])], -1)[:, None].astype('f')
        base = base * (.45 + .75 * sm(xx, 0, 1150))[..., None]
        tint = lambda a_, col: a_[..., None] * np.array(col, 'f')
        L = base * (1 - .35 * den[..., None])
        thin = np.exp(-2.1 * den)
        L = L + tint(g2 * (.35 + 1.0 * den) * (.4 + .6 * thin), (.046, .062, .092)) + tint(g1 * den * thin, (.52, .50, .49)) + tint(g0 * (.25 + den) * thin, (1.0, .84, .64))
        L = L + tint(self.moon * np.exp(-2.6 * den), (5.2, 4.6, 3.7))
        # the wood, each row paler and bluer with the mist in front of it
        sx, sy = 5.0 * math.sin(TAU * t) + 2.0 * math.sin(TAU * 2 * t + 1), 2.6 * math.sin(TAU * t + .8) + 1.2 * math.sin(TAU * 3 * t)
        haze = np.array([.036, .051, .076], 'f')
        side = (.30 + .95 * np.exp(-((xx - 1330) / 420) ** 2))[..., None]
        for i, (A, far, par) in enumerate(self.rows):
            ox, oy = 40 + sx * par / 7, 10 + sy * par / 7; ix, iy = int(math.floor(ox)), int(math.floor(oy)); fx, fy = ox - ix, oy - iy
            B = A[iy:iy + H + 1, ix:ix + W + 1]; B = B[:-1] * (1 - fy) + B[1:] * fy; B = (B[:, :-1] * (1 - fx) + B[:, 1:] * fx)[..., None]
            m = self.cloud(3 + i % 2, (t + .21 * i) % 1, 130 + 60 * i)
            dens = np.clip(far * (.75 + .30 * m) * (.55 + .75 * sm(yy, 430 + 45 * i, 600 + 40 * i)), 0, 1)[..., None]
            if i < 2: dens = np.clip(dens + self.bank[i] * (1 - dens), 0, 1)
            col = np.array([.0022, .0030, .0042], 'f') * (1 - dens) + haze * side * dens
            L = L * (1 - B) + col * B
            if i < 2:                                        # mist lying between the rows
                b = np.exp(-((yy - (560 + 45 * i)) / 48) ** 2) * np.clip(.5 + .32 * m, 0, 1.2); b = (b * .42)[..., None]
                L = L * (1 - b) + haze * side * b * 1.05
        fall = 1 - .72 * sm(700 - yy + (xx - 200) * .35, 420, -60) * sm(xx, 1250, 500)
        return L * fall[..., None]


def lens(L):
    """Bloom, and the darker corners of a fast lens."""
    s_ = L[::4, ::4]; b = sum(np.stack([gaussian_filter(s_[..., c], q) for c in range(3)], -1) * w for q, w in ((3, .05), (12, .035)))
    b = np.stack([np.asarray(Image.fromarray(b[..., c].astype('f')).resize((W, H), Image.BICUBIC)) for c in range(3)], -1)
    v = 1 - .22 * (((xx - 800) / 800) ** 2 * .7 + ((yy - 350) / 350) ** 2 * .3)
    return (L * .93 + b) * v[..., None]


def paste(L, A, x, y):
    """Lay premultiplied RGBA A over L with its corner at (x, y)."""
    ix, iy = int(x), int(y)
    h, w = A.shape[:2]; a0, b0 = max(0, iy), max(0, ix); a1, b1 = min(H, iy + h), min(W, ix + w); q = A[a0 - iy:a1 - iy, b0 - ix:b1 - ix]
    s_ = np.s_[a0:a1, b0:b1]; L[s_] = L[s_] * (1 - np.clip(q[..., 3:], 0, 1)) + q[..., :3]


def at_scale(A, corner, dx=0., dy=0., roll=0., size=1., pivot=(0., 0.)):
    """Bring a layer (rendered larger) to the 1600 frame: moved by fractions of a pixel, rolled and scaled about a point of the frame."""
    k = A.scale; h, w = A.shape[:2]; m = 14; X, Y = corner[0] * W, corner[1] * H; q = int(round(k))
    x0, y0 = int(X) - m, int(Y) - m; nw, nh = int(w / k) + 2 * m, int(h / k) + 2 * m; c, s_ = math.cos(roll) / size, math.sin(roll) / size
    px, py = pivot[0] + dx, pivot[1] + dy                                       # (i, j) counts samples of a grid q times finer
    fx = lambda i, j: (c * (x0 + i / q - px) + s_ * (y0 + j / q - py) + pivot[0] - X) * k
    fy = lambda i, j: (-s_ * (x0 + i / q - px) + c * (y0 + j / q - py) + pivot[1] - Y) * k
    co = (fx(1, 0) - fx(0, 0), fx(0, 1) - fx(0, 0), fx(0, 0), fy(1, 0) - fy(0, 0), fy(0, 1) - fy(0, 0), fy(0, 0))
    P = [Image.fromarray(np.ascontiguousarray(A[..., i], 'f')).transform((nw * q, nh * q), Image.AFFINE, co, Image.BICUBIC) for i in range(4)]
    return np.stack([np.asarray(p if q == 1 else p.resize((nw, nh), Image.LANCZOS)) for p in P], -1).copy(), x0, y0


class Layer(np.ndarray): scale = 2.


def read(f):
    z = np.load(f); A = np.maximum(z['a'].astype('f'), 0).view(Layer); A.scale = float(z['scale']); return A, z['box']


# ---------------------------------------------------------------- the air: droplets that answer the call for an instant
class Air:
    def __init__(self, n=640):
        g = np.random.default_rng(12); self.g = g; u = lambda a_, b_: g.uniform(a_, b_, n)
        self.x, self.y, self.z = u(860, 1290), u(20, 440), u(-170, 170); self.ph = u(0, 1); self.vx, self.vy = u(120, 210), u(-22, 30)
        self.r = .8 + np.abs(self.z) / 170 * 2.6 * u(.6, 1.2); self.a = u(.3, 1.) ** 2; self.w = u(0, TAU)

    def draw(self, L, t, beats, mouth):
        age = (t * beats + CALL) % 1.0; R = 18 + 330 * age; amp = sm(age, .0, .10) * (1 - sm(age, .60, .98))   # one call to a wingbeat
        for i in range(len(self.x)):
            p = (t + self.ph[i]) % 1; life = math.sin(math.pi * p) ** 2; x = self.x[i] + self.vx[i] * (p - .5); y = self.y[i] + self.vy[i] * (p - .5) + 5 * math.sin(TAU * 2 * t + self.w[i])
            dx, dy = x - mouth[0], y - mouth[1]; d = math.sqrt(dx * dx + dy * dy + self.z[i] ** 2) + 1e-3
            cone = float(sm(np.array((-dx * .97 - dy * .1) / d), .30, .80))
            lit = .012 + .42 * amp * cone * math.exp(-((d - R) / 26) ** 2) / (1 + (d / 190) ** 2)
            r_ = self.r[i]; a_ = self.a[i] * life * lit / max(1., r_ * r_ * .8)
            q = int(r_) + 2; X, Y = int(round(x)), int(round(y))
            if a_ < 2e-4 or not (q <= X < W - q and q <= Y < H - q): continue
            s_ = np.s_[Y - q:Y + q + 1, X - q:X + q + 1]
            L[s_] += (np.clip(r_ + .5 - np.hypot(xx[s_] - x, yy[s_] - y), 0, 1) * a_)[..., None] * np.array([.92, .97, 1.], 'f')


MOUTH, BODY, BEATS = (1166., 232.), (1212., 262.), 5
CALL = .46                                                 # where in its call the loop begins


def loop(d):
    B = [read(f) for f in sorted(glob.glob(f'{d}/b[0-9]*.npz'))]; M = [read(f) for f in sorted(glob.glob(f'{d}/m[0-9]*.npz'))]
    n, N = len(B), len(B) * BEATS; night, air = Night(), Air()
    for k in range(N):
        yield picture(night, air, B[k % n], M[k % len(M)] if M else None, k / N, k)


def picture(night, air, bat, moth, t, k):
    s_ = lambda n, p=0.: math.sin(TAU * (n * t + p))
    L = night.frame(t); bx, by = 5.0 * s_(1, .1) + 2.2 * s_(2, .4), 3.6 * s_(1, .55) + 1.8 * s_(3, .2)   # the camera never quite holds it
    if moth is not None:
        A, x, y = at_scale(*moth, 11 * s_(1, .3) + 6 * s_(3, .1) + 2.5 * s_(7), 9 * s_(2, .15) + 6 * s_(5, .5)); age = (t * BEATS + CALL) % 1
        A[..., :3] *= 1 + .35 * math.exp(-((age - .73) / .10) ** 2); paste(L, np.maximum(A, 0), x, y)
    # no two beats alike: it banks, sinks and climbs a little, all of it periodic over the whole loop
    roll = math.radians(2.6 * s_(1, .62) + 1.7 * s_(2, .13) + .9 * s_(3, .4)); by += 6.5 * s_(2, .30) + 3.0 * s_(4, .72); size = 1 + .016 * s_(1, .85) + .008 * s_(3, .1)
    c, s2, qx, qy = math.cos(roll) * size, math.sin(roll) * size, MOUTH[0] - BODY[0], MOUTH[1] - BODY[1]
    air.draw(L, t, BEATS, (BODY[0] + bx + c * qx - s2 * qy, BODY[1] + by + s2 * qx + c * qy))
    A, x, y = at_scale(*bat, bx, by, roll, size, BODY); paste(L, np.maximum(A, 0), x, y)
    return grain(develop(lens(L)), k)


def still(A, corner, out, w, z=1):
    """One draft picture straight from bat.py."""
    A = np.maximum(A, 0).copy().view(Layer); A.scale = w * z / W
    im = picture(Night(), Air(), (A, corner), read(MOTH) if os.path.exists(MOTH) else None, 0, 0)
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype('u1')).save(out)


MOTH = os.environ.get('MOTH', '')
if __name__ == '__main__':
    encode(loop(sys.argv[1]), sys.argv[2])
