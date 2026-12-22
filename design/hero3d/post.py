"""Turn rendered frames into looping hero videos and stills.

python post.py mary DIR OUT   DIR has red.png, grey.png and f000.png… (one loop of leaf shadows)
python post.py vat  DIR OUT   DIR has still.png, still-dream.png and f000.png… (the glass only)
Writes OUT.mp4 (H.264) and OUT-still.webp (its first frame, also used for reduced motion).
"""
import glob, math, subprocess, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

kind, d, out = sys.argv[1:4]
W, H, FPS = 1600, 700, 24
load = lambda p: np.asarray(Image.open(p).convert('RGB'), 'f') / 255
frames = sorted(glob.glob(f'{d}/f[0-9]*.png'))
smooth = lambda x: x * x * (3 - 2 * x)
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:H, 0:W].astype('f')


def grain(im, k, amt):  # film grain: hides banding in the dark gradients; 8 plates, in turn
    return im + plates[k % 8][..., None] * amt * (0.35 + np.sqrt(np.clip(im.mean(-1, keepdims=True), 0, 1)) * .65)

plates = [gaussian_filter(rng.normal(0, 1, (H, W)).astype('f'), .7) for _ in range(8)]


def mary():
    F = [load(f) for f in frames]; n = len(F)
    red, grey = load(f'{d}/red.png'), load(f'{d}/grey.png')
    delta, gl = red - grey, grey.mean(-1, keepdims=True)
    loops, secs = 2, 8                       # leaves loop twice while the apple gains and loses its colour once
    N = loops * secs * FPS
    motes = [dict(x=rng.uniform(780, 1600), y=rng.uniform(0, 420), r=rng.uniform(1.0, 3.2), a=rng.uniform(.03, .13), p=rng.uniform(0, 6.28, 4), sx=rng.choice([1, 2]), ax=rng.uniform(15, 50), ay=rng.uniform(10, 34)) for _ in range(46)]
    for k in range(N):
        t = k / N
        u = (t * loops * n) % n; i = int(u); f = u - i
        im = F[i] * (1 - f) + F[(i + 1) % n] * f
        c = smooth(np.interp(t, [0, .30, .44, .66, .80, 1], [1, 1, 0, 0, 1, 1]))  # starts red, like the still
        im = im + c * delta * np.clip((im.mean(-1, keepdims=True) + .02) / (gl + .02), .3, 1.8)
        for m in motes:                      # dust, only where the sun falls
            x = m['x'] + m['ax'] * math.sin(2 * math.pi * t * m['sx'] + m['p'][0]); y = m['y'] + m['ay'] * math.sin(2 * math.pi * t + m['p'][1])
            tw = .55 + .45 * math.sin(2 * math.pi * t * 3 + m['p'][2]); r = m['r']; q = int(r * 3) + 2
            x0, y0 = int(x), int(y)
            if not (q <= x0 < W - q and q <= y0 < H - q): continue
            s_ = np.s_[y0 - q:y0 + q + 1, x0 - q:x0 + q + 1]
            g = np.clip((r + .6 - np.hypot(xx[s_] - x, yy[s_] - y)) / 1.2, 0, 1)
            im[s_] += (g * m['a'] * tw)[..., None]
        yield grain(im, k, .008)


def dream(t, w=640, h=480):                  # the picture on the monitor, as in vat.py, with a moving sea
    y, x = np.mgrid[0:h, 0:w]; u, v = x / w, y / h; hor = .56; dep = np.clip((v - hor) / (1 - hor), 1e-3, 1)
    o = np.zeros((h, w)); cs, sn = math.cos(2 * math.pi * t), math.sin(2 * math.pi * t)
    wave = .85 + (A - A.mean()) * cs * 1.0 + (B - B.mean()) * sn
    gl = np.exp(-((u - .62) / (.03 + .10 * dep)) ** 2) * np.clip((wave - .8) * 5, -.3, 1.6)
    return np.where(v < hor, 1.0, 1 + .22 * (wave - .85) + .55 * gl * .8)


def vat():
    global A, B
    still = load(f'{d}/still.png'); F = [load(f) for f in frames]; n = len(F)
    x0, y0 = round(.628 * W), round(.215 * H); h, w = F[0].shape[:2]
    y0 = min(y0, H - h)
    # Blender rounds the window its own way: find the exact pixel offset against the still
    y0, x0 = min(((y, x) for y in range(y0 - 4, min(y0 + 5, H - h + 1)) for x in range(x0 - 4, x0 + 5)),
                 key=lambda q: np.abs(still[q[0]:q[0] + h, q[1]:q[1] + w] - F[0]).mean())
    # feather the window into the still
    e = lambda L, a, b: np.clip(np.minimum(np.arange(L) / a, (L - 1 - np.arange(L)) / b), 0, 1)
    mask = smooth(e(h, 14, 14)[:, None] * e(w, 14, 14)[None])[..., None].astype('f')
    mean = sum(F) / n                        # same exposure as the still, whatever the sampling
    gain = np.clip((still[y0:y0 + h, x0:x0 + w].mean((0, 1)) + 1e-3) / (mean.mean((0, 1)) + 1e-3), .9, 1.1)
    def field(sx, sy):
        o = 0
        for k in range(3):
            q = rng.random((sy * 2 ** k + 2, sx * 2 ** k + 2)).astype('f'); o = o + np.asarray(Image.fromarray(q).resize((640, 480), 3)) / 2 ** k
        return o
    A, B = field(5, 46), field(5, 46)
    quad = SCREEN
    src = [(0, 0), (640, 0), (640, 480), (0, 480)]
    M = []
    for (X, Y), (u, v) in zip(quad, src):
        M += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]
    co = np.linalg.solve(np.array(M, float), np.array(src, float).ravel())
    warp = lambda a, fill: gaussian_filter(np.asarray(Image.fromarray(a.astype('f')).transform((W, H), Image.PERSPECTIVE, co, Image.BILINEAR, fillcolor=fill)), 2.0)
    inside = warp(np.pad(np.ones((476, 636)), 2), 0)[..., None]
    N = n * FPS // 15
    secs = N / FPS
    for k in range(N):
        t = k / N; u = t * n; i = int(u); f = u - i
        fr = F[i % n] if f < .5 else F[(i + 1) % n]
        im = still.copy()
        r = warp(dream(t * 2), 1.0)[..., None]
        flick = 1 + .012 * math.sin(2 * math.pi * t * 37) + .008 * math.sin(2 * math.pi * t * 61)
        im = im * (1 + (r * flick - 1) * np.clip(inside, 0, 1))
        s_ = np.s_[y0:y0 + h, x0:x0 + w]
        pulse = 1 + .035 * math.sin(2 * math.pi * t * 2)
        im[s_] = im[s_] * (1 - mask) + fr * gain * pulse * mask
        yield grain(im, k, .007)


SCREEN = [(533, 183), (841, 184), (839, 431), (531, 424)]  # monitor corners in the 1600×700 frame
gen = {'mary': mary, 'vat': vat}[kind]()
raw = f'{d}/_raw.mkv'
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264rgb', '-qp', '6', '-preset', 'ultrafast', raw], stdin=subprocess.PIPE)
for k, im in enumerate(gen):
    p.stdin.write((np.clip(im, 0, 1) * 255 + .5).astype('u1').tobytes())
p.stdin.close(); assert p.wait() == 0
st = load(f'{d}/red.png' if kind == 'mary' else f'{d}/still.png')
Image.fromarray((np.clip(grain(st, 0, .006), 0, 1) * 255 + .5).astype('u1')).save(out + '-still.webp', quality=86, method=6)
col = ['-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-an']
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, *col, '-c:v', 'libx264', '-crf', '21', '-preset', 'slow', '-x264-params', 'keyint=600:aq-mode=3:ipratio=1.0', '-movflags', '+faststart', out + '.mp4'], check=True)
