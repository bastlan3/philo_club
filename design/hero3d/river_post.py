"""Lay the moving water over the still and encode the loop.

python river_post.py FRAMES_DIR OUT   FRAMES_DIR has still.png, mask.png (white where nothing moves) and f000.png… (one loop of
water, rendered smaller, from just below the far bank down). Writes OUT.mp4 and OUT-still.webp.
"""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from loop import W, H, FPS, load, grain, encode

os.environ.setdefault('CRF', '27')        # moving water is dear; it hides the coarser setting
d, out = sys.argv[1:3]
names = sorted(glob.glob(f'{d}/f[0-9]*.png'))
still = load(f'{d}/still.png')
mask = np.clip(gaussian_filter(load(f'{d}/mask.png')[..., 0], .8) * 1.15 - .02, 0, 1)
TOP = .272                                # above this the water is a fixed band of haze
yy = np.arange(H, dtype='f')[:, None]
u = np.clip((yy - TOP * H) / 14, 0, 1)
move = ((1 - mask) * u * u * (3 - 2 * u))[..., None]


def water(path):
    """A frame at full size: put it back at the bottom of its picture, enlarge, and sharpen what enlarging softened."""
    f = load(path); h, w, _ = f.shape; full = round(w * H / W)
    f = np.concatenate([np.repeat(f[:1], full - h, 0), f])
    f = np.stack([np.asarray(Image.fromarray(f[..., c]).resize((W, H), Image.LANCZOS)) for c in range(3)], -1)
    return f + .45 * (f - gaussian_filter(f, (1.1, 1.1, 0))) if w < W else f


n = len(names); N = 8 * FPS
sel = np.s_[round(H * .3):]
first = water(names[0])
gain = np.clip((still * move)[sel].mean((0, 1)) / (first * move)[sel].mean((0, 1)), .93, 1.07)   # same exposure as the still


def warm(im):
    """Sun and glitter in low-sun peach: pure white turns a dead grey under the page's shading."""
    k = np.clip((im.min(-1, keepdims=True) - .72) / .28, 0, 1); k = k * k * (3 - 2 * k)
    return im * (1 - k * np.array([.0, .085, .16], 'f'))


def frames():
    for k in range(N if n >= 32 else n):
        t = k * n / N if n >= 32 else k
        i = int(t); q = t - i
        w = water(names[i]) if q == 0 else water(names[i]) * (1 - q) + water(names[(i + 1) % n]) * q
        yield grain(warm(still * (1 - move) + np.clip(w * gain, 0, 1) * move), k, .004)


encode(frames(), out)
