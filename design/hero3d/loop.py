"""Shared by every scene: film grain, and encoding frames into the loop and the still."""
import glob, os, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, laplace

W, H, FPS = 1600, 700, 24
load = lambda p: np.asarray(Image.open(p).convert('RGB'), 'f') / 255
_rng = np.random.default_rng(5)
_plates = [gaussian_filter(_rng.normal(0, 1, (H, W)).astype('f'), .7) for _ in range(8)]


def grain(im, k, amt=.008):
    """Film grain: hides banding in dark gradients. 8 plates in turn, so loops must be a multiple of 8 frames."""
    return im + _plates[k % 8][..., None] * amt * (0.35 + np.sqrt(np.clip(im.mean(-1, keepdims=True), 0, 1)) * .65)


def texture_jump(mp4):
    """How much crisper (+) or softer (-) the first 5 frames are than the last 5."""
    n = int(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout)
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f"select='lt(n,5)+gte(n,{n - 5})'", '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    e = [np.abs(laplace(x)).mean() for x in np.frombuffer(b, 'u1').reshape(10, H, W).astype('f')]
    return np.mean(e[:5]) / np.mean(e[5:]) - 1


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
    compress(raw, out)
    if not os.environ.get('KEEP_RAW'): os.remove(raw)


def compress(raw, out):
    vf = 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p'
    # The encoder starts softer or crisper than it goes on, which shows as a change of texture each time the loop restarts.
    # The right quality for the first frame depends on the scene, so search for the smallest change (it falls as q rises).
    crf = int(os.environ.get('CRF', 21))
    def go(q):
        f = f'{out}-q{q}.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-vf', vf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-an',
                        '-c:v', 'libx264', '-crf', str(crf), '-preset', 'slow', '-x264-params', f'keyint=600:aq-mode=3:ipratio=1.0:zones=0,0,q={q}', '-movflags', '+faststart', f], check=True)
        return f
    lo, hi, tried = crf - 8, crf + 10, {}
    while lo <= hi:
        q = (lo + hi) // 2; f = go(q); tried[f] = texture_jump(f)
        if tried[f] > 0: lo = q + 1
        else: hi = q - 1
    best = min(tried, key=lambda f: abs(tried[f]))
    print(os.path.basename(best), f'texture change at the loop {tried[best] * 100:+.1f}%')
    os.replace(best, out + '.mp4')
    for f in glob.glob(glob.escape(out) + '-q[0-9]*.mp4'): os.remove(f)
