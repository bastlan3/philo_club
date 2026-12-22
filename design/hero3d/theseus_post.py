"""The ship of Theseus: turn the passes of theseus.py into the loop.

python theseus_post.py DIR OUT [T,T,...]      DIR is filled by `theseus.py DIR --passes` (see theseus.job); with times, only those moments, as OUT-T.png

Every part of the ship is a piece with its own turn. Over one loop each is hoisted off once and a new one is let down in its
place, in order round the hull; from then on it ages, until its turn comes again. So the last frame runs into the first, and
nothing that was on the ship at the start is still there at the end.
"""
import json, math, os, sys
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_closing, map_coordinates

SECS = 40
OUT_S, NEXT_S, IN_S = 2.3, 1.0, 2.9                         # seconds to take a piece off; when the next starts down; how long it takes to fit
START = 134                                                # the frame to begin at: a calm one, so that the loop closes while little moves
HOLD = .25                                                 # it stays put this long while the picture of it loose fades over the picture of it in place

CAM, LOOK, LENS, FOCUS = (8.9, -13.4, 1.75), (-.25, .0, 2.0), 33, (3.6, -1.8, 2.)
SUN = np.array([.24, .78, -.50]); SUN /= np.linalg.norm(SUN); SUN_DEG = .9
P0, PN, PQ = np.array([0., -9.5, 0]), np.array([0., 1, 0]), np.array([1., 0, 0])   # the open side of the shed, where the sun comes in


def plane_point(x, z): return tuple(P0 + PQ * x + np.array([0, 0, 1]) * z)


def boards():
    """What stands between the sun and the ship, as outlines (x, z) in that plane: the eaves, posts, a boarded bay to the left."""
    q = np.random.default_rng(12); out = [[(-30, 9.0), (30, 9.0), (30, 30), (-30, 30)]]
    x = -30.
    for g, w in ((-9.2, .10), (-8.3, .22), (-7.55, .12), (-6.75, .42)):
        out.append([(x, -5), (g, -5), (g + q.normal(0, .05), 30), (x, 30)]); x = g + w
    out.append([(x, -5), (-5.75, -5), (-5.7, 30), (x, 30)])
    for x, w in ((-1.4, .30), (4.9, .34), (9., .3)): out.append([(x, -5), (x + w, -5), (x + w + .03, 30), (x + .03, 30)])
    out.append([(-1.1, 6.6), (.5, 9.1), (.8, 9.1), (-1.1, 6.15)]); return out          # a brace


# ------------------------------------------------------------------ the loop
cyc = lambda t, *q: sum(a * math.sin(2 * math.pi * (n * t + p)) for n, a, p in q)
sst = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1))
GX0, GZ1, GW, GH, GK = -16., 12., 30., 14., 60            # the raster of the open side, pixels per metre


def raster():
    from PIL import Image, ImageDraw
    im = Image.new('L', (int(GW * GK), int(GH * GK)), 255); dr = ImageDraw.Draw(im)
    for p in boards(): dr.polygon([((x - GX0) * GK, (GZ1 - z) * GK) for x, z in p], fill=0)
    return gaussian_filter(np.asarray(im, 'f') / 255, .035 * GK)


def through(p, im):
    """How much sun reaches point p."""
    r = p - P0; k = (r @ PN) / (SUN @ PN); h = r - SUN * k[..., None]
    return map_coordinates(im, [(GZ1 - h[..., 2]) * GK, (h @ PQ - GX0) * GK], order=1, mode='nearest') * (k > 0)


def camera():
    f = np.array(LOOK, float) - CAM; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); return f, r, np.cross(r, f)


def project(p):
    f, r, u = camera(); v = np.asarray(p, float) - CAM; z = v @ f; fp = LENS / 36 * W
    return np.stack([W / 2 + fp * (v @ r) / z, H / 2 - fp * (v @ u) / z], -1), z


# the sun's own view, for the shadows of what moves
_a = np.cross(SUN, (0, 0, 1)); _a /= np.linalg.norm(_a); _b = np.cross(_a, SUN); SK = 100


def setup(d):
    global H, W, PX, LUT, FULL, DIR, REST, GAPS, PIECES, IDW, FRONT, SHADE, POS, SA, SB, SZ, HAZE, GOBO, MOTES, DEEP, AGEN, BACK
    q = lambda n: np.load(f'{d}/{n}.npy').astype('f')
    DIR = {v: q('sun' + v) for v in 'no'}; FULL = {v: q('sky' + v) + DIR[v] for v in 'no'}; DIR = {v: DIR[v] * .94 for v in 'no'}      # the rest of the sunlight arrives by way of the ground
    H, W = FULL['n'].shape[:2]; PX = W / 1600; LUT = np.load(f'{d}/lut.npy'); GOBO = raster()
    meta = json.load(open(f'{d}/pieces.json')); PIECES = meta['pieces']; ng = meta['groups']
    GAPS = [q(f'gap{g}') for g in range(ng)]
    ids = np.rint(np.load(f'{d}/id.npy')[..., 0]).astype(int); k = ids.shape[0] // H
    cover = lambda m: m.reshape(H, k, W, k).mean((1, 3)).astype('f')
    FRONT = cover(ids == 200)[..., None]
    POS = np.load(f'{d}/pos.npy').astype('f') - 50; DEEP = np.linalg.norm(POS - CAM, axis=-1)
    SA, SB, SZ = (POS @ v for v in (_a.astype('f'), _b.astype('f'), SUN.astype('f')))
    BACK = DEEP > 60
    # how age creeps over the wood: along the grain, in patches
    nz = lambda lx, lz, sd: map_coordinates(np.random.default_rng(sd).normal(0, .6, (64, 64)), [(POS[..., 2] / lz + 7) % 64, (POS[..., 0] / lx + 9) % 64], order=1, mode='grid-wrap')
    AGEN = np.clip(gaussian_filter(.55 * nz(.9, .16, 1) + .35 * nz(.3, .05, 2) + .2 * nz(.12, .02, 3), .7 * PX), -1, 1)[..., None].astype('f')
    # a piece also colours the rim of static pixels around it (lens blur, pixel filter): shared out among the pieces that touch each
    ws = [cover(ids == i + 1) for i in range(len(PIECES))]; still = cover(ids == 0); dil = [gaussian_filter((w > 0).astype('f'), 1.6 * PX) for w in ws]
    dil = [np.clip(d_ * 2.4, 0, 1) for d_ in dil]; tot = np.maximum(sum(dil), 1); ws = [w + still * d_ / tot * (d_ > .02) for w, d_ in zip(ws, dil)]
    for i, p in enumerate(PIECES):
        w = ws[i]; ys, xs = np.nonzero(w > 0)
        y0, y1, x0, x1 = max(ys.min() - 1, 0), ys.max() + 2, max(xs.min() - 1, 0), xs.max() + 2
        p['sl'] = np.s_[y0:y1, x0:x1]; p['w'] = w[y0:y1, x0:x1, None]
        z = np.load(f'{d}/piece{i}.npz'); p['x0'], p['y0'] = z['at']; al = z['fn'][..., 3:]
        # premultiplied light on the piece by itself: the sun full on it, and the rest, matched to what it gets in its place
        for v in 'no':
            D, R = z['s' + v][..., :3], z['f' + v][..., :3]; w_ = p['w']
            here = ((FULL[v] - DIR[v])[p['sl']] * w_).sum((0, 1)) / w_.sum(); alone = R.sum((0, 1)) / al.sum()
            p['D' + v], p['R' + v], p['k' + v] = D, R, (here / np.maximum(alone, 1e-5)).astype('f')
        p['al'] = al; po = z['pos'].astype('f') - 50; bad = (al[..., 0] < .98) | (np.abs(po).max(-1) > 49)
        ix = distance_transform_edt(bad, return_distances=False, return_indices=True); p['pos'] = po[ix[0], ix[1]]
        p['corner'], p['n'] = np.array(p['corner']), np.array(p['n'])
        p['outline'] = np.array(p['outline'])
    for p in PIECES:                                       # the mast stands inside: the near side of the hull stays in front of it
        p['before'] = np.max([np.pad(o['w'], ((o['sl'][0].start, H - o['sl'][0].start - o['w'].shape[0]), (o['sl'][1].start, W - o['sl'][1].start - o['w'].shape[1]), (0, 0))) for o in PIECES if o is not p], 0) if p['name'] == 'mast' else None
    yy, xx = np.mgrid[0:H, 0:W].astype('f') / [[[H]], [[W]]]
    SHADE = ((1 - .55 * sst((.56 - xx) / .5) * (.35 + .65 * sst((yy - .1) / .6))) * (1 - .55 * sst((yy - .62) / .20)))[..., None].astype('f')
    # sunlit haze: the light met on the way from the lens to the wood, at half size
    st = 2; f, ri, up = camera(); fp = LENS / 36 * W; yy, xx = np.mgrid[0:H:st, 0:W:st]
    ray = f + ((xx - W / 2 + .5) / fp)[..., None] * ri - ((yy - H / 2 + .5) / fp)[..., None] * up; ray /= np.linalg.norm(ray, axis=-1, keepdims=True)
    HAZE = []; n = 72                                      # for the ship whole; and without what stands against the sky
    for D_ in (DEEP, np.linalg.norm(np.load(f'{d}/posopen.npy').astype('f') - 50 - CAM, axis=-1)):
        dep = np.minimum(D_[::st, ::st], 26); acc = np.zeros(dep.shape, 'f')
        for j in range(n):
            z = 3 + (dep - 3) * (j + .5) / n; acc += through(np.array(CAM) + ray * z[..., None], GOBO) * (dep - 3) / n
        HAZE.append([gaussian_filter(acc, 1.0 * PX), gaussian_filter(dep, .7 * PX)])
    r = np.random.default_rng(8); MOTES = []
    for _ in range(260): MOTES.append(dict(x=r.uniform(60, 1590) * PX, y=r.uniform(10, 640) * PX, z=r.uniform(4, 11), a=r.uniform(.3, 1.1) ** 2, p=r.random(5), v=r.uniform(.05, .16, 2)))


def view(lin):
    n = LUT.shape[0]; u = (np.log2(np.clip(lin, 2 ** -13, 2 ** 5)) + 13) / 18 * (n - 1); c = [u[..., 2], u[..., 1], u[..., 0]]
    return np.stack([map_coordinates(LUT[..., i], c, order=1, mode='nearest') for i in range(3)], -1)


SUNC, HAZEC, ROPEC = np.array([1.0, .74, .46], 'f'), np.array([.50, .60, .78], 'f'), np.array([.30, .21, .12], 'f')
FOG, AIR, EXPO = .0016, .00028, 1.2
PALE, HONEY = np.array([1.10, 1.16, 1.26], 'f'), np.array([.80, .67, .55], 'f')      # fresh from the saw; and what it turns to before it goes grey


def aged(new, old, a, n):
    """Light from wood of age a (0 fresh, 1 due for replacement); n: patches that run ahead or behind."""
    h = sst(a / .38 + .25 * n * min(a * 8, 1)); g = sst((a - .26 + .16 * n) / .42); d = 1.20 - .48 * sst((a - .55) / .45)
    return new * (PALE + (HONEY - PALE) * h) * (1 - g) + old * d * g


def motion(p, t):
    """None, or (which, offset, swing, seated 0..1) of the pieces of p in the air at time t (0..1)."""
    s = ((t - p['turn']) % 1) * SECS; res = []; n = p['n']; side = np.array([-n[1], n[0], 0])
    if s < OUT_S:                                          # the old one: off the frames, then up and away aft
        s_ = max(s - HOLD, 0); L = OUT_S - HOLD; a = sst(s_ / (.42 * L)); b = np.clip((s_ / L - .22) / .78, 0, 1); b = b ** 2.2 * (1.6 - .6 * b)
        res.append(('o', n * p['out'] * a - side * p['drift'] * b + np.array([0, 0, p['rise'] * b]), p['roll'] * .05 * math.sin(3 * s_) * a, 1 - sst(s / HOLD)))
    s -= NEXT_S
    if 0 <= s < IN_S:                                      # the new one: down, a moment's sway, and home
        L = IN_S - HOLD; b = 1 - np.clip(s / (.66 * L), 0, 1); b = b ** 2.2 * (1.6 - .6 * b); a = 1 - sst((s / L - .62) / .38)
        res.append(('n', n * p['out'] * a + side * p['drift'] * b + np.array([0, 0, p['rise'] * b]), p['roll'] * .045 * math.sin(3.2 * s + 1) * a, sst((s - L) / HOLD)))
    return res


def moved(p, pts, off, sw):
    """pts of a piece, swung by sw about the line of sight and shifted."""
    c = p['corner'].mean(0); f, r, u = camera(); v = pts - c; x, y, z = v @ r, v @ u, v @ f; cs, sn = math.cos(sw), math.sin(sw)
    return c + off + (x * cs - y * sn)[..., None] * r + (x * sn + y * cs)[..., None] * u + z[..., None] * f


def carry(a, b):
    """The affine map that takes points a to b: moved, turned and scaled as a whole; sheared only as far as many points agree.
    (Not four corners: on the most curved planks these almost line up in the picture, and the map between them explodes.)"""
    ca, cb = a.mean(0), b.mean(0); z, w = (a - ca) @ [1, 1j], (b - cb) @ [1, 1j]; q = (np.conj(z) @ w) / (np.conj(z) @ z).real
    R = np.array([[q.real, -q.imag], [q.imag, q.real]]); x = a - ca; e = b - cb - x @ R.T; ridge = len(a) * (110 * PX) ** 2
    M = R + np.linalg.solve(x.T @ x + ridge * np.eye(2), x.T @ e).T
    return np.vstack([np.c_[M, cb - M @ ca], [0, 0, 1]])


def strand(im, a, b, r, col):
    """A thin soft line from a to b."""
    x0, x1 = int(max(min(a[0], b[0]) - 4, 0)), int(min(max(a[0], b[0]) + 5, W)); y0, y1 = int(max(min(a[1], b[1]) - 4, 0)), int(min(max(a[1], b[1]) + 5, H))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.array(b) - a; L2 = d @ d + 1e-6; k = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / L2, 0, 1)
    c = np.clip(r + .5 - np.hypot(xx - a[0] - k * d[0], yy - a[1] - k * d[1]), 0, 1)[..., None] * (1 - FRONT[y0:y1, x0:x1])
    lay = (.92 + .12 * np.sin(k * math.sqrt(L2) / PX * 1.9))[..., None]
    q = im[y0:y1, x0:x1]; q += (np.asarray(col, 'f') * lay - q) * c


def picture(t):
    from PIL import Image, ImageDraw
    lin = FULL['o'].copy(); sun = DIR['o'].copy(); air = []
    for p in PIECES:                                       # each piece at its age, or the hole it left
        sl, w = p['sl'], p['w']; s = ((t - p['turn']) % 1) * SECS; gone = GAPS[p['group']][sl]
        end = NEXT_S + IN_S; mv = motion(p, t); age = max(s - end, 0) / (SECS - end) if s > HOLD else 1
        n = AGEN[sl]; F, D = aged(FULL['n'][sl], FULL['o'][sl], age, n), aged(DIR['n'][sl], DIR['o'][sl], age, n)
        here = float(s < HOLD or s >= end - HOLD)
        lin[sl] += w * (F * here + gone * (1 - here) - FULL['o'][sl]); sun[sl] += w * (D * here + gone * .5 * (1 - here) - DIR['o'][sl])
        air += [(p, *m) for m in mv]; p['here'] = here
    # shadows
    sh, occ = np.zeros((H, W), 'f'), np.zeros((H, W), 'f')
    for p, v, off, sw, seat in air:
        q = moved(p, p['outline'], off, sw); a, b, z = q @ _a, q @ _b, q @ SUN; m = 1.2; am = a.mean()
        bend = lambda x, y: np.stack([x * 0 + 1, x - am, y, (x - am) ** 2], -1); fit = np.linalg.lstsq(bend(a, b), z, rcond=None)[0]      # its depth, bent as it is
        a0, b0, a1, b1 = a.min() - m, b.min() - m, a.max() + m, b.max() + m; d = np.linalg.norm(off)
        im = Image.new('L', (int((a1 - a0) * SK), int((b1 - b0) * SK))); ImageDraw.Draw(im).polygon([((x - a0) * SK, (y - b0) * SK) for x, y in zip(a, b)], fill=255)
        off_ = sst(d / .12); near = np.asarray(im, 'f') / 255; far = gaussian_filter(near, SK * .05); near = gaussian_filter(near, SK * (.012 + .012 * d))
        box = (SA > a0) & (SA < a1) & (SB > b0) & (SB < b1) & ~BACK      # not on the painted distance
        ys, xs = np.nonzero(box)
        if not len(ys): continue
        gap = SZ[ys, xs] - bend(SA[ys, xs], SB[ys, xs]) @ fit; c = [(SB[ys, xs] - b0) * SK, (SA[ys, xs] - a0) * SK]; k = np.clip((gap - .5) / 4, 0, 1)
        m = map_coordinates(near, c, order=1) * (1 - k) + map_coordinates(far, c, order=1) * k; m = m * sst((gap - .3 * d) / (.4 * d + .02))
        sh[ys, xs] = np.maximum(sh[ys, xs], m * off_); occ[ys, xs] = np.maximum(occ[ys, xs], map_coordinates(far, c, order=1) * np.exp(-np.maximum(gap, 0) / .5) * (gap > 0) * off_)
    sh, occ = gaussian_filter(grey_closing(sh, 3), .6 * PX)[..., None], gaussian_filter(occ, 2 * PX)[..., None]
    lin = (lin - sun) * (1 - .45 * occ) + sun * (1 - sh)
    # what hangs in the air
    for p, v, off, sw, seat in sorted(air, key=lambda q: -np.linalg.norm(q[0]['corner'].mean(0) + q[2] - CAM)):
        if seat >= 1: continue
        A = p['corner']; B_ = p['outline']; a2 = project(B_)[0] - (p['x0'], p['y0']); hh, ww = p['al'].shape[:2]; dt = .5 / 24 / SECS; acc = 0
        mvs = [m for u in (-.5, -.25, 0, .25, .5) for m in motion(p, t + u * dt) if m[0] == v] or [(v, off, sw, seat)]
        qs = [project(moved(p, B_, o, w_))[0] for _, o, w_, _ in mvs]
        lo, hi = np.min([q.min(0) for q in qs], 0), np.max([q.max(0) for q in qs], 0); pad = 60 * PX
        X0, Y0, X1, Y1 = int(max(lo[0] - pad, 0)), int(max(lo[1] - pad, 0)), int(min(hi[0] + pad, W)), int(min(hi[1] + pad, H))
        if X1 <= X0 or Y1 <= Y0: continue
        lit = through(moved(p, p['pos'], off, sw), GOBO)[..., None]; k = p['k' + v]; k = k + (1 - k) * .5 * min(np.linalg.norm(off) / .6, 1)
        spr = np.concatenate([p['D' + v] * lit + p['R' + v] * k, p['al']], -1)
        spr[..., :3] *= PALE if v == 'n' else .72
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype('f')
        for q in qs:
            G = np.linalg.inv(carry(a2, q)); c = [G[1, 0] * xx + G[1, 1] * yy + G[1, 2], G[0, 0] * xx + G[0, 1] * yy + G[0, 2]]
            acc = acc + np.stack([map_coordinates(spr[..., i], c, order=1) for i in range(4)], -1) / len(qs)
        al = np.clip(acc[..., 3:], 0, 1); vis = (1 - FRONT[Y0:Y1, X0:X1]) * (1 - seat)
        if p['before'] is not None: vis = vis * (1 - p['before'][Y0:Y1, X0:X1])
        # ropes behind the piece first, their turns round it after
        ho = [moved(p, np.array(h), off, sw) for h in p['hooks']]; rope = min(np.linalg.norm(off) / .2, 1)
        if rope > .3:
            for h in ho:
                a_ = project(h)[0]; b_ = project(h + np.array([0, 0, 7.]))[0]; lt = float(through(h[None], GOBO)[0]); strand(lin, a_, b_, .95 * PX, ROPEC * (.22 + .75 * lt))
        lin[Y0:Y1, X0:X1] = lin[Y0:Y1, X0:X1] * (1 - al * vis) + acc[..., :3] * vis
        if rope > .3:
            for h, e in zip(ho, p['turns']):
                e = moved(p, np.array(e), off, sw); a_, b_ = project(e)[0]; lt = float(through(h[None], GOBO)[0])
                for j in (-1.4, 1.4): strand(lin, a_ + (j * PX, 0), b_ + (j * PX, 0), .8 * PX, ROPEC * (.22 + .75 * lt))
    open_ = np.zeros((H, W), 'f')
    for p in PIECES:
        if not p['here'] and p['name'] in ('stem', 'sternpost', 'mast', 'rail'): open_[p['sl']] = np.maximum(open_[p['sl']], np.clip(p['w'][..., 0], 0, 1))
    open_ = open_[..., None]; hz = HAZE[0][0]; hz2 = HAZE[1][0]; yy, xx = np.mgrid[0:hz.shape[0], 0:hz.shape[1]] / (hz.shape[1] / 6.); tw = 2 * math.pi * t
    sm = 1 + .20 * np.sin(1.9 * xx + 1.1 * yy + 2 * tw) * np.sin(2.3 * yy - .8 * xx - 2 * tw + 1) + .12 * np.sin(4.1 * xx - 2.2 * yy - 3 * tw + 2) * np.sin(3.2 * yy + 1.3 * xx + 3 * tw)
    up = lambda q: map_coordinates(q, np.mgrid[0:H, 0:W].astype('f') / 2, order=1, mode='nearest')[..., None]
    lin = (lin + FOG * (up(hz * sm) * (1 - open_) + up(hz2 * sm) * open_) * SUNC + AIR * (up(HAZE[0][1]) * (1 - open_) + up(HAZE[1][1]) * open_) * HAZEC) * EXPO * SHADE
    f, ri, upv = camera(); fp = LENS / 36 * W
    for q in MOTES:
        p = q['p']; k = fp / q['z']; x = q['x'] + k * q['v'][0] * (cyc(t, (2, 1, p[0]), (3, .35, p[1]))); y = q['y'] + k * q['v'][1] * (cyc(t, (2, .8, p[2]), (4, .3, p[3])))
        xi, yi = int(np.clip(x, 3, W - 4)), int(np.clip(y, 3, H - 4))
        if DEEP[yi, xi] < q['z']: continue
        pt = np.array(CAM) + (f + (x - W / 2) / fp * ri - (y - H / 2) / fp * upv) * q['z']; l = float(through(pt[None], GOBO)[0])
        if l < .05: continue
        yy, xx = np.mgrid[yi - 3:yi + 4, xi - 3:xi + 4]; lin[yi - 3:yi + 4, xi - 3:xi + 4] += (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (1.1 * PX ** 2)) * .30 * q['a'] * l * (.75 + .25 * cyc(t, (5, 1, p[4]))))[..., None] * SUNC
    return view(lin).astype('f')


def _one(k_n): return picture(k_n[0] / k_n[1])


if __name__ == '__main__':
    from multiprocessing import Pool
    from PIL import Image
    src, out = sys.argv[1:3]; setup(src)
    if len(sys.argv) > 3:
        for t in map(float, sys.argv[3].split(',')): Image.fromarray((np.clip(picture(t), 0, 1) * 255 + .5).astype('u1')).save(f'{out}-{t:g}.png')
        sys.exit()
    N = SECS * 24
    from loop import grain, encode
    with Pool(4) as pool:
        encode((grain(im, k, .0055) for k, im in enumerate(pool.imap(_one, [(k + START, N) for k in range(N)], chunksize=2))), out)
