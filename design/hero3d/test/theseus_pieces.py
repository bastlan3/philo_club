"""Every piece of the ship in flight, to look at, and a check that none is stretched out of shape.
python theseus_pieces.py PASSES_DIR OUT.jpg   : one row per piece: the old one leaving, the new one coming down, the new one nearly home"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, theseus_post as P
from multiprocessing import Pool
from PIL import Image, ImageDraw
P.setup(sys.argv[1]); WHEN = (1.35, P.NEXT_S + 1.0, P.NEXT_S + 1.9)


def one(i):
    p = P.PIECES[i]; im = Image.new('RGB', (1200, 175)); worst = 0
    for j, s in enumerate(WHEN): im.paste(Image.fromarray((np.clip(P.picture(p['turn'] + s / P.SECS), 0, 1) * 255).astype('u1')).resize((400, 175), 1), (j * 400, 0))
    for s in np.linspace(0, P.NEXT_S + P.IN_S, 60):
        for _, off, sw, _ in P.motion(p, p['turn'] + s / P.SECS):
            a = P.project(p['outline'])[0]; k = np.linalg.svd(P.carry(a, P.project(P.moved(p, p['outline'], off, sw))[0])[:2, :2], compute_uv=False); worst = max(worst, k[0], 1 / k[1])
    ImageDraw.Draw(im).text((4, 4), f"{i} {p['name']}  t={p['turn'] * P.SECS:.1f}s  stretch {worst:.2f}", fill=(255, 220, 90)); return im, worst


if __name__ == '__main__':
    with Pool(4) as q: r = q.map(one, range(len(P.PIECES)), chunksize=1)
    n = (len(r) + 1) // 2; sh = Image.new('RGB', (2410, n * 177))
    for i, (im, _) in enumerate(r): sh.paste(im, (i // n * 1210, i % n * 177))
    sh.save(sys.argv[2], quality=88); w = max(k for _, k in r); print('worst stretch', round(w, 2), 'ok' if w < 1.35 else 'FAIL'); sys.exit(w >= 1.35)
