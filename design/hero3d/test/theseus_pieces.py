"""Every piece of the ship in flight, to look at, and a check that none is bent out of shape (one way stretched more than the other)
or drawn at another size than perspective gives it. Getting smaller as a whole while it rises is right, and no fault.
python theseus_pieces.py PASSES_DIR OUT.jpg   : one row per piece: the old one leaving, the new one coming down, the new one nearly home"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, theseus_post as P
from multiprocessing import Pool
from PIL import Image, ImageDraw
P.setup(sys.argv[1]); WHEN = (1.35, P.NEXT_S + 1.0, P.NEXT_S + 1.9)


def one(i):
    p = P.PIECES[i]; im = Image.new('RGB', (1200, 175)); shape = size = 1
    for j, s in enumerate(WHEN): im.paste(Image.fromarray((np.clip(P.picture(p['turn'] + s / P.SECS), 0, 1) * 255).astype('u1')).resize((400, 175), 1), (j * 400, 0))
    for s in np.linspace(0, P.NEXT_S + P.IN_S, 60):
        for _, off, sw, _ in P.motion(p, p['turn'] + s / P.SECS):
            a = P.project(p['outline'])[0]; b = P.project(P.moved(p, p['outline'], off, sw))[0]; k = np.linalg.svd(P.carry(a, b)[:2, :2], compute_uv=False)
            q = np.sqrt(k[0] * k[1]) / (np.linalg.norm(b - b.mean(0)) / np.linalg.norm(a - a.mean(0))); shape = max(shape, k[0] / k[1]); size = max(size, q, 1 / q)
    ImageDraw.Draw(im).text((4, 4), f"{i} {p['name']}  t={p['turn'] * P.SECS:.1f}s  shape {shape:.2f} size {size:.2f}", fill=(255, 220, 90)); return im, shape, size


if __name__ == '__main__':
    with Pool(4) as q: r = q.map(one, range(len(P.PIECES)), chunksize=1)
    n = (len(r) + 1) // 2; sh = Image.new('RGB', (2410, n * 177))
    for i, (im, *_) in enumerate(r): sh.paste(im, (i // n * 1210, i % n * 177))
    sh.save(sys.argv[2], quality=88); a, b = max(x[1] for x in r), max(x[2] for x in r); bad = a > 1.15 or b > 1.15
    print(f'worst shape {a:.2f}, worst size against true perspective {b:.2f} (both at most 1.15)', 'FAIL' if bad else 'ok'); sys.exit(int(bad))
