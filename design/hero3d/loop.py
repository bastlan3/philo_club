"""Shared by every scene: film grain, and encoding frames into the loop and the still."""
import os, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

W, H, FPS = 1600, 700, 24
load = lambda p: np.asarray(Image.open(p).convert('RGB'), 'f') / 255
_rng = np.random.default_rng(5)
_plates = [gaussian_filter(_rng.normal(0, 1, (H, W)).astype('f'), .7) for _ in range(8)]


def grain(im, k, amt=.008):
    """Film grain: hides banding in dark gradients. 8 plates in turn, so loops must be a multiple of 8 frames."""
    return im + _plates[k % 8][..., None] * amt * (0.35 + np.sqrt(np.clip(im.mean(-1, keepdims=True), 0, 1)) * .65)


def encode(frames, out, still=None):
    """frames: iterable of HxWx3 floats in 0..1, exactly one loop. Writes OUT.mp4 and OUT-still.webp.
    still defaults to the first frame; the page fades from it to the video, so it must match that frame."""
    raw = out + '-raw.mkv'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264rgb', '-qp', '6', '-preset', 'ultrafast', raw], stdin=subprocess.PIPE)
    for im in frames:
        still = im if still is None else still
        p.stdin.write((np.clip(im, 0, 1) * 255 + .5).astype('u1').tobytes())
    p.stdin.close(); assert p.wait() == 0
    Image.fromarray((np.clip(still, 0, 1) * 255 + .5).astype('u1')).save(out + '-still.webp', quality=86, method=6)
    vf = 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-vf', vf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-an',
                    '-c:v', 'libx264', '-crf', os.environ.get('CRF', '21'), '-preset', 'slow', '-x264-params', 'keyint=600:aq-mode=3:ipratio=1.0', '-movflags', '+faststart', out + '.mp4'], check=True)
    if not os.environ.get('KEEP_RAW'): os.remove(raw)
