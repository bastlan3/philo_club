"""Stress test, part 1: the video and still of each scene. python files.py [scene ...]"""
import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy.ndimage import laplace, uniform_filter

HERO = os.path.join(os.path.dirname(__file__), '../../../assets/hero')
names = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(f'{HERO}/*.mp4'))
bad = 0


def check(name, what, ok, detail=''):
    global bad
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name:10} {what:34} {detail}")


for n in names:
    mp4, webp = f'{HERO}/{n}.mp4', f'{HERO}/{n}-still.webp'
    st = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', mp4], capture_output=True, text=True).stdout)['streams']
    v = st[0]
    check(n, 'codec every browser plays', v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p' and v['level'] <= 42, f"{v['codec_name']} {v['profile']} {v['pix_fmt']} level {v['level']}")
    check(n, 'silent, 1600x700', len(st) == 1 and (v['width'], v['height']) == (1600, 700))
    head = open(mp4, 'rb').read()
    check(n, 'starts before fully downloaded', 0 < head.find(b'moov') < head.find(b'mdat'))
    check(n, 'size', len(head) < 2.5e6 and os.path.getsize(webp) < 250e3, f'{len(head) / 1e6:.2f} MB, still {os.path.getsize(webp) / 1e3:.0f} KB')
    err = subprocess.run(['ffmpeg', '-v', 'error', '-xerror', '-i', mp4, '-f', 'null', '-'], capture_output=True, text=True).stderr
    check(n, 'decodes without errors', not err, err[:80])
    W, H = 400, 175
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    F = np.frombuffer(raw, 'u1').reshape(-1, H, W, 3).astype('f') / 255
    step = np.abs(np.diff(F, axis=0)).mean((1, 2, 3))
    seam = np.abs(F[0] - F[-1]).mean()
    # overall: less than one grey level beyond the scene's own motion; in any one place: no more than that motion
    G = np.array([uniform_filter(f.mean(-1), 12) for f in F]); local = np.abs(np.diff(G, axis=0)).max((1, 2)); ls = np.abs(G[0] - G[-1]).max()
    check(n, 'loop has no visible jump', seam < np.percentile(step, 95) + 1 / 255 and ls <= 1.1 * local.max(), f'overall {seam * 255:.2f}, locally {ls * 255:.1f} against {local.max() * 255:.1f} in normal motion')
    fr = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', f"select='lt(n,5)+gte(n,{len(F) - 5})'", '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout, 'u1').reshape(-1, 700, 1600).astype('f')
    e = [np.abs(laplace(x)).mean() for x in fr]; jump = abs(np.mean(e[:5]) / np.mean(e[5:]) - 1)
    check(n, 'no sharpness jump at the loop', len(fr) == 10 and jump < .05, f'{jump * 100:.1f}%')
    check(n, 'no jump cut anywhere', step.max() < 4 * np.median(step) + .004, f'worst {step.max() * 255:.2f}, median {np.median(step) * 255:.2f}')
    check(n, 'it moves', np.abs(F - F.mean(0)).mean((0, 3)).max() > .02)
    s = np.asarray(Image.open(webp).convert('RGB').resize((W, H), Image.BOX), 'f') / 255
    d = np.abs(s - F[0])
    check(n, 'still matches the first frame', d.mean() < .012, f'mean difference {d.mean() * 255:.2f}/255')
    # WCAG 2.3.1: at most 3 flashes a second. A flash is a pair of opposing changes of 10% in
    # relative luminance (darker state below .8). Counted per block of the picture, any 1 s window.
    lin = np.where(F <= .04045, F / 12.92, ((F + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722], 'f')
    B = lin[:, :175, :].reshape(len(F), 7, 25, 16, 25).mean((2, 4)).reshape(len(F), -1)
    worst = 0
    fps = eval(v['avg_frame_rate'])
    for b in B.T:
        ext, turns, up = b[0], [], 0
        for i, x in enumerate(b):
            if up >= 0 and x < ext - .1: turns.append(i); up, ext = -1, x
            elif up <= 0 and x > ext + .1: turns.append(i); up, ext = 1, x
            elif (up >= 0 and x > ext) or (up <= 0 and x < ext): ext = x
        for i in turns: worst = max(worst, sum(i <= j < i + fps for j in turns) / 2)
    check(n, 'no flashing (WCAG 2.3.1)', worst <= 3, f'{worst:.1f} flashes/s at worst')
    # grain and denoiser "boiling": parts that should be still must not shimmer
    hf = np.abs(F[2:] - 2 * F[1:-1] + F[:-2]).mean((0, 3))
    check(n, 'still areas stay still', np.median(hf) < .008, f'shimmer {np.median(hf) * 255:.2f}/255')
print('\nall passed' if not bad else f'\n{bad} FAILED')
sys.exit(bool(bad))
