"""Grow a folded brain surface: Swift-Hohenberg stripes on a sphere give the gyri, sulci and their
branching without any hand-drawn lines. Writes brain.npz (verts, faces, fold height, part)."""
import sys, math
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla


def icosphere(n, field=None, start=0):
    """Unit sphere, 20*4^n faces. A field given on level `start` is carried up by midpoint averaging."""
    p = (1 + 5 ** .5) / 2
    v = [(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = np.array(v, float); f = np.array(f)
    v /= np.linalg.norm(v, axis=1)[:, None]
    for lvl in range(n):
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel()
        if field is not None and lvl >= start:
            field = np.r_[field, field[u].mean(1)]
        m = v[u].mean(1); m /= np.linalg.norm(m, axis=1)[:, None]
        k = len(f); a, b, c = (inv[i * k:(i + 1) * k] + len(v) for i in range(3))
        v = np.vstack([v, m])
        f = np.vstack([np.c_[f[:, 0], a, c], np.c_[f[:, 1], b, a], np.c_[f[:, 2], c, b], np.c_[a, b, c]])
    return (v, f) if field is None else (v, f, field)


def laplacian(v, f):
    n = len(v); W = sp.csr_matrix((n, n)); area = np.zeros(n)
    for i in range(3):
        a, b, c = f[:, i], f[:, (i + 1) % 3], f[:, (i + 2) % 3]
        x, y = v[a] - v[c], v[b] - v[c]
        cr = np.linalg.norm(np.cross(x, y), axis=1)
        cot = (x * y).sum(1) / cr / 2
        W = W + sp.csr_matrix((np.r_[cot, cot], (np.r_[a, b], np.r_[b, a])), shape=(n, n))
        np.add.at(area, a, cr / 6); np.add.at(area, b, cr / 6); np.add.at(area, c, cr / 6)
    L = W - sp.diags(np.asarray(W.sum(1)).ravel())
    return sp.diags(1 / area) @ L


def folds(v, f, wavelength, seed, steps=160, dt=.4, aniso=None):
    L = laplacian(v, f); k2 = (2 * math.pi / wavelength) ** 2
    I = sp.identity(len(v), format='csc'); D = (I + L / k2)
    A = (I * (1 + dt * 0) + dt * (D @ D)).tocsc()
    lu = sla.splu(A, permc_spec='MMD_AT_PLUS_A', diag_pivot_thresh=0.01)
    u = np.random.default_rng(seed).normal(0, .1, len(v))
    r, g = .55, .35
    for _ in range(steps):
        u = lu.solve(u + dt * (r * u + g * u * u - u ** 3))
    return u


def main(out, sub=6):
    parts_v, parts_f, parts_h, parts_k = [], [], [], []
    off = 0
    def add(v, f, h, k):
        nonlocal off
        parts_v.append(v); parts_f.append(f + off); parts_h.append(h); parts_k.append(np.full(len(v), k)); off += len(v)
    s5, f5 = icosphere(5)
    for side in (-1, 1):
        s, f, u = icosphere(sub, folds(s5, f5, .30, 3 + side), 5)
        h = np.clip((u - np.percentile(u, 3)) / (np.percentile(u, 97) - np.percentile(u, 3)), 0, 1)
        gy = 1 - (1 - h) ** 2.6  # broad rounded ridges, narrow deep valleys
        x, y, z = s.T
        # one hemisphere: x = left/right, y = front(-)/back(+), z = up
        rad = .93 + .10 * gy
        X, Y, Z = x * rad * .50, y * rad * .86, z * rad * .72
        Z = np.where(Z < 0, Z * .80, Z)                       # flatter underside
        X *= 1 - .16 * np.clip(-Y, 0, 1) ** 1.5                  # narrower front
        Z -= .10 * np.clip(Y, 0, 1) ** 2                          # drops at the back
        t = np.exp(-(((Y + .12) / .36) ** 2 + ((Z + .30) / .17) ** 2)) * np.clip(side * X / .3, 0, 1)
        Z -= .23 * t; X += side * .07 * t; Y -= .10 * t           # temporal lobe
        syl = np.exp(-((Z + .12 - .28 * (Y + .1)) / .035) ** 2) * np.clip((side * X - .18) / .12, 0, 1) * np.clip((.25 - Y) / .15, 0, 1)
        X -= side * .055 * syl                                    # lateral fissure
        X = side * (np.maximum(side * X + .425, .012 + .012 * gy) )  # flat against the midline
        add(np.c_[X, Y, Z], f, gy * (1 - .7 * syl), 0)
    s2, f2 = icosphere(5)
    for side in (-1, 1):                                          # cerebellum: fine parallel leaves
        x, y, z = s2.T
        wob = .5 * np.sin(5 * x + side) + .25 * np.sin(9 * y)
        g = (.5 + .5 * np.sin(z * 46 + wob * 2)) ** .6
        r = .95 + .05 * g
        add(np.c_[x * r * .27 + side * .20, y * r * .27 + .55, z * r * .17 - .44], f2, g, 1)
    x, y, z = s2.T                                                # brain stem
    u = np.clip((1 - z) / 2, 0, 1)
    q = (1 - np.abs(z) ** 7) ** (1 / 7) / np.sqrt(np.maximum(1 - z * z, 1e-4)); q = np.minimum(q, 8)  # blunt, cut end
    add(np.c_[x * q * (.115 - .035 * u), y * q * (.115 - .035 * u) + .24 + .12 * u, z * .30 - .60], f2, np.full(len(s2), .8), 2)
    v = np.vstack(parts_v)
    np.savez_compressed(out, v=v, f=np.vstack(parts_f), h=np.concatenate(parts_h), k=np.concatenate(parts_k))
    print(len(v), v.min(0), v.max(0))


main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
