"""Cây cho vườn và rừng quanh Gorston Hall: thông núi, cây rụng lá mùa đông. Dùng ảnh foliage.png (cành thông | chùm cành khô, cụm cỏ)."""
import math
import numpy as np
from manor_kit import add, tube, norm, tint, W0

NEEDLE = (0.0, .5, 0.0, 1.0)      # vùng ảnh cành thông: u0, u1, v0, v1 (gốc cành ở v0)
TWIG = (.503, .997, .503, .997)         # chùm cành khô
GRASS = (.5, 1.0, 0.0, .5)        # cụm cỏ


def fir(f, h, seed, spread=.27, dense=1.0, mat="foliage", bark="bark", shade=None):
    """Thông núi cao h. Màu đỉnh: r = độ thoáng (tối dần vào trong tán), g = trăng chiếu tới, b = sắc riêng của cây."""
    rng = np.random.default_rng(seed); hue = rng.random(); moon = shade or (lambda P: np.ones(len(P))); base = f.p((0, 0, 0)); keep = tint[0]

    def paint(P):
        P = np.asarray(P); r = np.hypot(P[:, 0] - base[0], P[:, 2] - base[2]); t = np.clip((P[:, 1] - base[1]) / h, 0, 1); reach = np.maximum(h * spread * (1 - t) ** .8, .15)
        return np.column_stack([np.clip(.12 + .88 * np.clip(r / reach, 0, 1) ** 1.4, 0, 1) * (.45 + .55 * t ** .6), moon(P), np.full(len(P), hue), np.ones(len(P))])
    tint[0] = paint
    lean = rng.uniform(-.012, .012, 2) * h; tube(f, [(0, -.4, 0), (lean[0] * .4, h * .4, lean[1] * .4), (lean[0], h * .97, lean[1])], [h * .013, h * .009, .01], bark, 6)
    P, NN, UV, F = [], [], [], []; u0, u1, v0, v1 = NEEDLE; um = (u0 + u1) / 2; count = int(150 * dense); a = rng.random() * 7
    for i in range(count):     # cành mọc xoắn ốc quanh thân, dày dần lên ngọn
        t = np.clip(.07 + .915 * (i / (count - 1)) ** .86 + rng.normal(0, .008), .05, .985); a += 2.3999 + rng.uniform(-.35, .35); y = h * t; full = h * spread * (1 - t) ** .78 + .2; L = full * (rng.uniform(.78, 1.14) if rng.random() < .85 else rng.uniform(.5, .7)); w = L * rng.uniform(.72, .9)
        pitch = np.interp(t, (0, .35, .75, .9, 1), (-.5, -.36, -.12, .35, 1.3)) + rng.uniform(-.12, .1); curl = .2 if t < .85 else 0; d = np.array((math.cos(a), 0, math.sin(a))); s = np.array((-math.sin(a), 0, math.cos(a))); p0 = np.array((lean[0] * t, y, lean[1] * t)); c = len(P)
        at = lambda e: p0 + d * L * e + np.array((0, L * (pitch * e + curl * e * e), 0)); out = lambda v, k: norm((v[0] - p0[0], k * full + .12, v[2] - p0[2]))
        for q, e in enumerate((0, .5, 1)):
            for sd, u in ((-1, u0), (0, um), (1, u1)): v = at(e) + s * sd * w * (.4, .5, .4)[q] + np.array((0, -abs(sd) * w * (.12, .2, .1)[q], 0)); P.append(v); UV.append((u, v0 + (v1 - v0) * e)); NN.append(out(v, .75))
        F += [(c + 3 * q + e, c + 3 * q + e + 1, c + 3 * q + e + 4, c + 3 * q + e + 3) for q in range(2) for e in range(2)]
        c = len(P); far = um + (u1 - um) * rng.choice((-1, 1))     # rèm lá rủ dưới cành
        for q, e in enumerate((.1, .55, 1)):
            for sd in (0, 1): v = at(e) + (np.array((0, -w * (.5, .72, .3)[q], 0)) + s * rng.uniform(-.12, .12) * w) * sd; P.append(v); UV.append((um + (far - um) * sd, v0 + (v1 - v0) * e)); NN.append(out(v, .35))
        F += [(c, c + 1, c + 3, c + 2), (c + 2, c + 3, c + 5, c + 4)]
    add(mat, f, P, NN, UV, F); tint[0] = keep


def bare_tree(f, h, seed, mat="twigs", bark="bark", shade=None, twigs=True, depth=5, thick=1.0, full=1.0):
    """Cây già rụng lá: thân và cành chia nhánh, đầu cành là chùm cành khô."""
    rng = np.random.default_rng(seed); hue = rng.random(); moon = shade or (lambda P: np.ones(len(P))); base = f.p((0, 0, 0)); keep = tint[0]
    if keep is None or shade: tint[0] = lambda P: np.column_stack([np.clip(.35 + .65 * (P[:, 1] - base[1]) / h, 0, 1), moon(P), np.full(len(P), hue), np.ones(len(P))])
    TP, TN, TU, TF = [], [], [], []

    def grow(p, d, L, r, k):
        n = 4 if k > 2 else 3; pts, rad = [p], [r]; q, e = p.copy(), d.copy()
        for i in range(n): e = norm(e + rng.normal(0, .13, 3) + np.array((0, .05 if k < 4 else 0, 0))); q = q + e * L / n; pts.append(q.copy()); rad.append(r * (1 - .42 * (i + 1) / n))
        if k == depth: rad[0] *= 1.5; pts.insert(1, p + (pts[1] - p) * .25); rad.insert(1, r * 1.04)
        tube(f, pts, rad, bark, (4, 4, 5, 6, 8, 9)[min(k, 5)])
        if k <= 1 or r < .016:
            for _ in range(3 if full > 1 else 2):
                size = max(L, h * .07) * rng.uniform(1.3, 1.9); s = norm(np.cross(e, rng.normal(0, 1, 3))); c = len(TP); b = q - e * L * .55
                for v, sd in ((0, -1), (0, 1), (1, 1), (1, -1)): m = b + e * size * v + s * sd * size * .5; TP.append(m); TN.append(norm(m - np.array((0, h * .5, 0)))); TU.append((TWIG[0] + (TWIG[1] - TWIG[0]) * (sd + 1) / 2, TWIG[2] + (TWIG[3] - TWIG[2]) * v))
                TF.append((c, c + 1, c + 2, c + 3))
            return
        m = 3 if k >= 3 or full > 1 else 2 + (rng.random() < .45); az = rng.random() * 7; a = norm(np.cross(e, (.3, .2, 1))); b = np.cross(e, a)
        for i in range(m):
            th = rng.uniform(.42, .88) if i or k < depth else rng.uniform(.15, .3); c = az + 2 * math.pi * i / m + rng.uniform(-.4, .4); grow(q - e * L * rng.uniform(0, .12) * (i > 0), norm(e * math.cos(th) + (a * math.cos(c) + b * math.sin(c)) * math.sin(th)), L * rng.uniform(.68, .9), rad[-1] * rng.uniform(.62, .82), k - 1)
        if k == depth - 1 or k == depth - 2: i = len(pts) // 2; grow(pts[i], norm(e * .5 + (a * math.cos(az + 1) + b * math.sin(az + 1)) * .8), L * .6, rad[i] * .45, k - 2)
    grow(np.array((0, -.3, 0.)), norm((rng.uniform(-.06, .06), 1, rng.uniform(-.06, .06))), h * .23, h * .024 * thick, depth)
    if twigs: add(mat, f, TP, TN, TU, TF)
    tint[0] = keep


def tuft(f, w, h, mat="foliage", ry=0.0):
    """Cụm cỏ: hai tấm bắt chéo."""
    P, NN, UV, F = [], [], [], []
    for a in (ry, ry + 1.4):
        s = np.array((math.cos(a), 0, math.sin(a))) * w / 2; c = len(P); P += [-s, s, s + (0, h, 0), -s + (0, h, 0)]; NN += [(0, 1, 0)] * 4; UV += [(GRASS[0] + .01, GRASS[2] + .01), (GRASS[1] - .01, GRASS[2] + .01), (GRASS[1] - .01, GRASS[3] - .02), (GRASS[0] + .01, GRASS[3] - .02)]; F.append((c, c + 1, c + 2, c + 3))
    add(mat, f, P, NN, UV, F)
