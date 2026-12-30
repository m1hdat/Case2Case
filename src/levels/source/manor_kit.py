"""Bộ dụng cụ dựng hình dùng chung cho build_manor.py (trong nhà) và build_grounds.py (ngoài trời).
Toạ độ viết theo Godot: x phải, y lên, z ra trước nhà. Phần nướng ánh sáng ở manor_bake.py."""
import sys, os, math, random
import numpy as np
from make_paintings import ATLAS, WIDE, TALL

sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.abspath(sys.argv[1])
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 48
random.seed(1938)

X, ZS, ZN = 7.0, 8.0, -7.0          # nửa bề ngang sảnh, tường nam, tường bắc
U, H = 4.0, 8.4                     # cao độ tầng trên, trần sảnh
GZ = -3.6                           # mép hành lang trên
SX, SZ0, STEPS = 4.4, 4.6, 22       # cầu thang: mép trong, chân, số bậc
RX, RZ0, RZ1, RH = 4.5, -7.2, -13.2, 7.8   # phòng Simeon
DW, DH = .65, 2.3                   # nửa rộng và cao cửa phòng Simeon

TILE = dict(wall_gold=1.3, wall_blue=1.4, wall_sage=1.4, wood=1.3, parquet=1.2, marble=1.5, wall_red=1.5, wall_green=1.3, plaster=3, stone=1.6, velvet=.5, bedding=.5, leather=.6, carpet=.5, brick=1.2)
COL = dict(fir=(.035, .062, .04), silver=(.42, .42, .40), wall_gold=(.17, .11, .05), wall_blue=(.05, .06, .11), wall_sage=(.16, .17, .13), silk_blue=(.05, .08, .17), silk_gold=(.35, .24, .1), ebony=(.02, .02, .02), statue=(.6, .58, .55), shade=(.6, .45, .25), runner=(.14, .03, .03), wood=(.13, .07, .04), parquet=(.18, .1, .055), marble=(.34, .31, .28), wall_red=(.15, .045, .04), wall_green=(.07, .1, .075),
           plaster=(.4, .34, .26), stone=(.24, .21, .17), velvet=(.13, .012, .016), bedding=(.45, .4, .32), leather=(.06, .02, .015), carpet=(.16, .02, .02),
           rug=(.16, .05, .04), brass=(.45, .28, .1), gilt=(.40, .25, .10), iron=(.03, .03, .03), wax=(.7, .62, .45), pine=(.02, .05, .025), painting=(.12, .08, .05), brick=(.05, .035, .03),
           dial=(.6, .55, .42), bauble=(.4, .04, .03), bauble_blue=(.03, .06, .25), wool=(.035, .034, .038), tweed=(.09, .065, .04), blood=(.05, .003, .003), rubber=(.40, .10, .12), splinter=(.42, .29, .16), scuff=(.02, .013, .009), mirror=(.25, .27, .28), family=(.10, .065, .045))

verts = {}   # (khu, vật liệu V_): dữ liệu theo đỉnh
quads = []   # mặt phẳng lớn dùng lightmap
islands = []


def norm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


class Fr:
    """Hệ trục cục bộ: gốc và ba trục (cột)."""
    def __init__(s, o=(0, 0, 0), R=None):
        s.o = np.asarray(o, float); s.R = np.eye(3) if R is None else np.asarray(R, float)

    def p(s, v): return np.asarray(v, float) @ s.R.T + s.o
    def n(s, v): return np.asarray(v, float) @ s.R.T

    def at(s, x=0, y=0, z=0, ry=0, rx=0, rz=0):
        c, d = math.cos(math.radians(ry)), math.sin(math.radians(ry)); A = np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]])
        c, d = math.cos(math.radians(rx)), math.sin(math.radians(rx)); B = np.array([[1, 0, 0], [0, c, -d], [0, d, c]])
        c, d = math.cos(math.radians(rz)), math.sin(math.radians(rz)); C = np.array([[c, -d, 0], [d, c, 0], [0, 0, 1]])
        return Fr(s.p((x, y, z)), s.R @ A @ B @ C)


W0 = Fr()
MOON = (.28, -.62, -.85)   # hướng ánh trăng đi tới; shader ngoài trời và moonbeams.gd dùng cùng hướng này
XF = Fr()            # phép đặt cả khu vào nhà
ZONE = "hall"        # khu đang dựng: mỗi khu là một nhóm lưới, game ẩn khu không nhìn thấy
bounds, solids, doors, plates, skies = {}, [], [], [], []
ramps = []            # khối đỡ chân dưới cầu thang phụ: mỗi khối là danh sách đỉnh của một khối lồi
rugs = []             # [khu, x0, x1, y0, y1, z0, z1]: chỗ có thảm, để bước chân nghe êm đi


def zone(name, box=None, xf=None):
    """Bắt đầu một khu. box: (x0, x1, y0, y1, z0, z1) trong toạ độ nhà."""
    global ZONE, XF
    ZONE = name; XF = xf or Fr()
    if box: bounds.setdefault(name, []).append(box)


def solid(f, a, b):
    """Khối va chạm theo hệ trục cục bộ."""
    a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
    solids.append(dict(c=XF.p(f.p((a + b) / 2)).round(4).tolist(), R=(XF.R @ f.R).round(6).tolist(), s=(b - a).round(4).tolist(), zone=ZONE))


def wall_frame(o, inward):
    y = np.array((0, 1.0, 0)); z = norm(inward); return Fr(o, np.column_stack([np.cross(y, z), y, z]))


SOUTH, NORTH = wall_frame((X, 0, ZS), (0, 0, -1)), wall_frame((-X, 0, ZN), (0, 0, 1))
WEST, EAST = wall_frame((-X, 0, ZS), (1, 0, 0)), wall_frame((X, 0, ZN), (-1, 0, 0))
RS, RN = wall_frame((RX, U, RZ0), (0, 0, -1)), wall_frame((-RX, U, RZ1), (0, 0, 1))
RW, RE = wall_frame((-RX, U, RZ0), (1, 0, 0)), wall_frame((RX, U, RZ1), (-1, 0, 0))


tint = [None]   # khi đặt một hàm P -> (n, 4): lưới dùng màu đỉnh tự tính và không nướng (cây, nước, núi)


PALETTE = {}     # tên màu -> ô trong dải 16 màu, dùng cho đồ nhỏ nhiều màu: vật liệu "pal_tên"
PALETTE_MAT = "palette"      # vật liệu mang dải màu đó: ngoài trời là palette.png, trong nhà là trinkets.png (đổi ở fittings.py)


def add(mat, f, P, NN, UV, F):
    if mat.startswith("pal_"): UV = np.tile(((PALETTE[mat[4:]] + .5) / 16, .5), (len(np.asarray(P, float).reshape(-1, 3)), 1)); mat = PALETTE_MAT
    b = verts.setdefault((ZONE, mat), dict(P=[], N=[], UV=[], F=[], C=[], c=0))
    P = np.asarray(P, float).reshape(-1, 3)
    if tint[0]: b["C"].append(np.asarray(tint[0](XF.p(f.p(P))), float).reshape(-1, 4))
    b["P"].append(XF.p(f.p(P))); b["N"].append(XF.n(f.n(np.asarray(NN, float).reshape(-1, 3)))); b["UV"].append(np.asarray(UV, float).reshape(-1, 2))
    b["F"] += [tuple(int(i) + b["c"] for i in q) for q in F]; b["c"] += len(P)


def box(f, a, b, mat, r=.012, step=.45):
    """Hộp bo cạnh: pháp tuyến nội suy qua phần vát nên cạnh trông tròn."""
    a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
    d = b - a; r = min(r, d.min() * .45); L = int(np.argmax(d)); t = TILE.get(mat, 1.0)
    off = np.array((random.random(), random.random())) * (1 if mat in ("wood", "stone", "leather", "velvet") else 0)
    ts = [np.linspace(a[k] + r, b[k] - r, max(2, int(math.ceil(d[k] / step)) + 1)) for k in range(3)]
    P, NN, UV, F = [], [], [], []

    def vert(pos, k, s):
        q = np.array(pos, float); q[k] = b[k] if s > 0 else a[k]
        o = [m for m in range(3) if m != k]
        if L in o: u, v = q[L], q[[m for m in o if m != L][0]]
        else: u, v = q[o[0]], q[o[1]]
        nn = np.zeros(3); nn[k] = s
        P.append(q); NN.append(nn); UV.append((u / t + off[0], v / t + off[1])); return len(P) - 1

    def face(ids, out):
        q = [P[i] for i in ids]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), out) < 0: ids = ids[::-1]
        F.append(ids)
    for k in range(3):
        i, j = [m for m in range(3) if m != k]
        for s in (-1, 1):
            g = []
            for u in ts[i]:
                row = []
                for v in ts[j]:
                    q = np.zeros(3); q[i] = u; q[j] = v; row.append(vert(q, k, s))
                g.append(row)
            out = np.zeros(3); out[k] = s
            for m in range(len(g) - 1):
                for n in range(len(g[0]) - 1): face([g[m][n], g[m + 1][n], g[m + 1][n + 1], g[m][n + 1]], out)
    for m in range(3):
        k1, k2 = [q for q in range(3) if q != m]
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                e = np.zeros(3); e[k1] = b[k1] - r if s1 > 0 else a[k1] + r; e[k2] = b[k2] - r if s2 > 0 else a[k2] + r
                rows = []
                for u in ts[m]:
                    q = e.copy(); q[m] = u; rows.append((vert(q, k1, s1), vert(q, k2, s2)))
                out = np.zeros(3); out[k1] = s1; out[k2] = s2
                for n in range(len(rows) - 1): face([rows[n][0], rows[n + 1][0], rows[n + 1][1], rows[n][1]], out)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = np.array((sx, sy, sz)); q = np.where(s > 0, b - r, a + r); face([vert(q, k, s[k]) for k in range(3)], s)
    add(mat, f, P, NN, UV, F)


def block(f, a, b, mat):
    """Hộp cạnh thẳng, ít đỉnh, cho đồ nhỏ nhiều cái như sách."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = TILE.get(mat, 1.0); o = random.random(); P, NN, UV, F = [], [], [], []
    for k in range(3):
        i, j = [m for m in range(3) if m != k]
        for s in (-1, 1):
            q = np.zeros((4, 3)); q[:, k] = b[k] if s > 0 else a[k]; q[:, i] = (a[i], b[i], b[i], a[i]); q[:, j] = (a[j], a[j], b[j], b[j]); n = np.zeros(3); n[k] = s; c = len(P)
            F.append((c, c + 1, c + 2, c + 3) if np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0 else (c + 3, c + 2, c + 1, c)); P += list(q); NN += [n] * 4; UV += [(v[i] / t + o, v[j] / t + o) for v in q]
    add(mat, f, P, NN, UV, F)


def strip_normals(pr):
    pr = np.asarray(pr, float); d = np.diff(pr, axis=0); n = np.column_stack([d[:, 1], -d[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    s = []
    for i in range(len(d)):
        a = n[i] + n[i - 1] if i > 0 and n[i] @ n[i - 1] > .55 else n[i]; b = n[i] + n[i + 1] if i < len(d) - 1 and n[i] @ n[i + 1] > .55 else n[i]
        s.append((a / np.linalg.norm(a), b / np.linalg.norm(b)))
    return pr, s


def lathe(f, prof, mat, seg=14):
    """Tiện tròn quanh trục y. prof: (bán kính, cao) từ dưới lên. Mặt gỗ nằm ngang (mặt bàn) có vân thẳng như ván ghép."""
    pr, ns = strip_normals(prof); t = TILE.get(mat, 1.0); P, NN, UV, F = [], [], [], []; an = np.linspace(0, 2 * math.pi, seg + 1); rr = max(pr[:, 0])
    for i in range(len(pr) - 1):
        plank = mat == "wood" and abs(pr[i + 1][0] - pr[i][0]) > max(.05, 4 * abs(pr[i + 1][1] - pr[i][1]))
        for e in (0, 1):
            r, y = pr[i + e]; nr, ny = ns[i][e]
            for a in an: P.append((r * math.cos(a), y, -r * math.sin(a))); NN.append((nr * math.cos(a), ny, -nr * math.sin(a))); UV.append((P[-1][0] / t, P[-1][2] / t) if plank else (y / t, a * rr / t))
        s = len(P) - 2 * (seg + 1)
        for k in range(seg): F.append((s + k, s + k + 1, s + seg + 2 + k, s + seg + 1 + k))
    add(mat, f, P, NN, UV, F)


def mould(f, prof, x0, x1, mat, step=.5, out=(0, 0)):
    """Gờ chỉ chạy dọc trục x cục bộ. prof: (nhô ra z, cao y) từ dưới lên. Đoạn ngắn vẫn có đỉnh ở giữa, vì hai đầu thường chìm trong khung cửa và góc tường nên nướng ra màu đen.
    out: đầu x0, đầu x1 có nằm ở góc nhà lồi không; nếu có thì cắt chéo cho khớp với gờ của tường bên."""
    pr, ns = strip_normals(prof); t = TILE.get(mat, 1.0); xs = np.linspace(x0, x1, max(4, int((x1 - x0) / step) + 1)); P, NN, UV, F = [], [], [], []; v = 0
    for i in range(len(pr) - 1):
        l = np.linalg.norm(pr[i + 1] - pr[i])
        for e in (0, 1):
            z, y = pr[i + e]; nz, ny = ns[i][e]
            for x in np.linspace(x0 - out[0] * z, x1 + out[1] * z, len(xs)): P.append((x, y, z)); NN.append((0, ny, nz)); UV.append((x / t, (v + e * l) / t))
        v += l; n = len(xs); s = len(P) - 2 * n
        for k in range(n - 1): F.append((s + k, s + k + 1, s + n + k + 1, s + n + k))
    add(mat, f, P, NN, UV, F)


def ball(f, r, mat, seg=12, squash=1):
    seg = min(seg, 8 if r < .024 else 10 if r < .05 else seg)
    lathe(f, [(max(r * math.sin(a), 1e-4), -r * math.cos(a) * squash) for a in np.linspace(0, math.pi, seg // 2 + 2)], mat, seg)


def cyl(f, r, y0, y1, mat, seg=12): seg = min(seg, 8) if r < .02 else seg; lathe(f, [(1e-4, y0), (r * .9, y0), (r, y0 + r * .1), (r, y1 - r * .1), (r * .9, y1), (1e-4, y1)], mat, seg)


def ring(f, R, r, mat, seg=32, s2=8):
    P, NN, UV, F = [], [], [], []
    for i in range(seg + 1):
        a = i / seg * 2 * math.pi
        for j in range(s2 + 1):
            b = j / s2 * 2 * math.pi; n = (math.cos(b) * math.cos(a), math.sin(b), -math.cos(b) * math.sin(a))
            P.append(((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), -(R + r * math.cos(b)) * math.sin(a))); NN.append(n); UV.append((a, b))
    for i in range(seg):
        for j in range(s2): k = i * (s2 + 1) + j; F.append((k, k + s2 + 1, k + s2 + 2, k + 1))
    add(mat, f, P, NN, UV, F)


def pane(f, x0, x1, y0, y1, z, mat, n=6, uv=(0, 0, 1, 1)):
    P, NN, UV, F = [], [], [], []
    for i in range(n + 1):
        for j in range(n + 1): u, v = i / n, j / n; P.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z)); NN.append((0, 0, 1)); UV.append((uv[0] + (uv[2] - uv[0]) * u, uv[1] + (uv[3] - uv[1]) * v))
    for i in range(n):
        for j in range(n): k = i * (n + 1) + j; F.append((k, k + n + 1, k + n + 2, k + 1))
    add(mat, f, P, NN, UV, F)


def cloth(f, x0, x1, y0, y1, amp, folds, mat, tie=None, nx=56, ny=14):
    """Rèm có nếp; tie = (cao độ buộc, tâm x, độ thắt)."""
    G = np.zeros((nx + 1, ny + 1, 3)); ph = random.random() * 6
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny; y = y0 + (y1 - y0) * v; x = x0 + (x1 - x0) * u; a = amp * (.65 + .35 * (1 - v))
            if tie: k = math.exp(-((y - tie[0]) / .55) ** 2) * tie[2]; x = x * (1 - k) + tie[1] * k; a *= 1 - .4 * k
            G[i, j] = (x, y, a * math.sin(u * folds * 2 * math.pi + ph + .5 * math.sin(v * 3)) + a * .3 * math.sin(u * folds * 4.7 + ph))
    du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=2, keepdims=True)
    uv = np.dstack(np.meshgrid(np.linspace(0, 6, nx + 1), np.linspace(0, 6, ny + 1), indexing="ij")); q = lambda i, j: i * (ny + 1) + j
    add(mat, f, G, n, uv, [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(nx) for j in range(ny)])


# ---------- mặt phẳng lớn (lightmap)
def flat(f, x0, x1, y0, y1, mat, holes=(), z=0, uv01=False, rep=(1, 1), k=1.0):
    """Mặt chữ nhật trong mặt phẳng xy cục bộ, khoét lỗ, cả mặt nằm chung một vùng lightmap. k: hệ số mật độ lightmap."""
    if mat in ("rug", "runner"): p = [XF.p(f.p((x, y, 0))) for x in (x0, x1) for y in (y0, y1)]; rugs.append([ZONE] + [round(float(g(q[i] for q in p)), 3) for i in range(3) for g in (min, max)])
    isl = len(islands); islands.append((x1 - x0, y1 - y0, k)); xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]}); ys = sorted({y0, y1, *[h[2] for h in holes], *[h[3] for h in holes]}); t = TILE.get(mat, 1)
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            if any(h[0] <= (a + b) / 2 <= h[1] and h[2] <= (c + d) / 2 <= h[3] for h in holes): continue
            co = [(a, c), (b, c), (b, d), (a, d)]
            uv = [((p - x0) / (x1 - x0) * rep[0], (q - y0) / (y1 - y0) * rep[1]) if uv01 else (p / t, q / t) for p, q in co]
            quads.append((mat, [XF.p(f.p((p, q, z))) for p, q in co], XF.n(f.n((0, 0, 1))), uv, isl, [(p - x0, q - y0) for p, q in co], ZONE))


def catcher(f, x0, x1, z0, z1, fade=(1, 1, 1, 1), step=.025):
    """Tấm hứng bóng cho món đồ chỉ có mặt ở một số chương, nằm sát mặt đỡ, y cục bộ là pháp tuyến. manor_bake.py đo món đồ che mất bao nhiêu ánh sáng rồi ghi vào tấm này,
    nên đồ hiện thì bóng hiện, đồ đi thì bóng đi theo. fade: các mép x0, x1, z0, z1 có mờ dần hay không."""
    xs, zs = (np.linspace(a, b, max(2, int(math.ceil((b - a) / step)) + 1)) for a, b in ((x0, x1), (z0, z1))); X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); m = len(zs); q = lambda i, j: i * m + j
    edge = np.min([np.where(k, d / .12, 9) for k, d in zip(fade, (X_ - x0, x1 - X_, Z_ - z0, z1 - Z_))], axis=0)
    add("contact", f, np.dstack([X_, 0 * X_, Z_]), np.tile((0, 1, 0), (X_.size, 1)), np.column_stack([np.clip(edge, 0, 1).ravel(), 0 * X_.ravel()]), [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(len(xs) - 1) for j in range(m - 1)])


grids = []   # mặt cong lớn dùng lightmap (địa hình)


def terrain(mat, xs, zs, height, paint, k=1.0, skip=None):
    """Mặt đất theo lưới. height(x, z) -> y; paint(x, z) -> (n, 4) tỉ lệ pha vật liệu; skip(x, z): bỏ ô nằm dưới nhà."""
    xs, zs = np.asarray(xs, float), np.asarray(zs, float); X_, Z_ = np.meshgrid(xs, zs, indexing="ij"); Y_ = height(X_, Z_); e = .3
    n = np.dstack([height(X_ - e, Z_) - height(X_ + e, Z_), np.full_like(X_, 2 * e), height(X_, Z_ - e) - height(X_, Z_ + e)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    q = lambda i, j: i * len(zs) + j; isl = len(islands); islands.append((xs[-1] - xs[0], zs[-1] - zs[0], k))
    F = [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(len(xs) - 1) for j in range(len(zs) - 1) if not (skip and skip((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2))]
    grids.append(dict(zone=ZONE, mat=mat, P=np.dstack([X_, Y_, Z_]).reshape(-1, 3), N=n.reshape(-1, 3), UV=np.column_stack([X_.ravel(), Z_.ravel()]), loc=np.column_stack([X_.ravel() - xs[0], Z_.ravel() - zs[0]]), F=F, isl=isl, C=paint(X_.ravel(), Z_.ravel())))


def up(x, y, z): return Fr((x, y, z), np.column_stack([(1, 0, 0), (0, 0, -1), (0, 1, 0)]))
def down(x, y, z): return Fr((x, y, z), np.column_stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)]))


# ---------- chi tiết kiến trúc
CORNICE = [(0, -.42), (.03, -.42), (.045, -.36), (.045, -.30), (.09, -.27), (.13, -.2), (.15, -.13), (.24, -.1), (.24, -.05), (.3, -.03), (.32, 0)]
DADO = [(.05, 0), (.075, .01), (.085, .03), (.075, .05), (.095, .06), (.095, .085), (.05, .09), (0, .09)]
SKIRT = [(.05, 0), (.075, 0), (.075, .17), (.06, .2), (.045, .215)]


def wainscot(f, x0, x1, h=1.45, out=(0, 0), mat="wood"):
    """Ốp gỗ ghép đố và ô nổi; không có mặt nào bị vùi nên ánh sáng nướng không ra sọc đen. out: như ở mould; ở góc lồi, ván của tường có đầu x1 trùm lên đầu ván của tường kia."""
    if x1 - x0 < .12: return
    mould(f, SKIRT, x0, x1, mat, out=out); mould(f.at(0, h - .02), DADO, x0, x1, mat, out=out); lid = x1 + .05 * out[1]
    box(f, (x0, .216, 0), (lid, .34, .05), mat, .01); box(f, (x0, h - .15, 0), (lid, h - .02, .05), mat, .01)
    n = max(1, round((x1 - x0) / .85)); w = (x1 - x0) / n; e = .07
    for i in range(n + 1):
        c = x0 + i * w; a, b = max(x0, c - e), lid if i == n else c + e; box(f, (a, .34, 0), (b, h - .15, .05), mat, .01)
        if i < n: a, b = c + e, c + w - e; box(f, (a, .34, -.02), (b, h - .15, .022), mat, .008, .3); box(f, (a + .05, .39, .0), (b - .05, h - .2, .042), mat, .02, .3)


def tiling(f, x0, x1, h):
    """Chân tường lát gạch men trắng, có gờ sứ trên và dưới."""
    if x1 - x0 < .04: return
    flat(f.at(0, 0, .014), x0, x1, 0, h, "tile_wall"); mould(f.at(0, h - .01), [(.014, 0), (.03, .008), (.034, .025), (.028, .042), (0, .05)], x0, x1, "enamel"); mould(f, [(.014, 0), (.04, 0), (.04, .09), (.03, .11), (.014, .115)], x0, x1, "stone")


def wall_solid(f, L, y0, y1, passes=()):
    """Va chạm của tường, chừa các lối đi qua."""
    xs = sorted({0, L, *[q for p in passes for q in p[:2]]})
    for a, b in zip(xs, xs[1:]):
        y = y0
        for p in sorted((p for p in passes if p[0] <= (a + b) / 2 <= p[1]), key=lambda p: p[2]):
            if p[2] > y + .01: solid(f, (a, y, -.16), (b, p[2], .06))
            y = p[3]
        if y1 > y + .01: solid(f, (a, y, -.16), (b, y1, .06))


def wall(f, L, y0, y1, mat, holes=(), gaps=(), wains=True, cornice=True, h=1.45, passes=(), lap=0.0, out=(0, 0), panel="wood"):
    """holes: lỗ cửa sổ (x0,x1,y0,y1); passes: lối đi qua; gaps: đoạn không ốp chân tường; lap: chờm qua góc phòng bao nhiêu mét để hai tường không hở khe; out: đầu tường nào là góc nhà lồi; panel: vật liệu ốp chân tường, "tile" là lát gạch men."""
    flat(f, -lap, L + lap, y0, y1, mat, [*holes, *passes]); wall_solid(f, L, y0, y1, passes)
    if wains:
        cuts = sorted([(g[0], g[1]) for g in gaps]); x = 0
        g = f.at(0, y0); clad = lambda a, b, o: tiling(g, a, b, h) if panel == "tile" else wainscot(g, a, b, h, o, panel)
        for a, b in cuts: clad(x, a, (out[0] * (x == 0), 0)); x = b
        clad(x, L, (out[0] * (x == 0), out[1]))
    if cornice: mould(f.at(0, y1), CORNICE, 0, L, "plaster", out=out)


def architrave(f, w, h, mat="wood"):
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w + .17))); box(f, (a, 0, 0), (b, h + .02, .07), mat, .015); box(f, (a + .045, .25, .06), (b - .045, h - .02, .09), mat, .012); box(f, (a - .015, 0, 0), (b + .015, .24, .1), mat, .012)
    box(f, (-w - .19, h, 0), (w + .19, h + .2, .08), mat, .015)
    mould(f.at(0, h + .2), [(.0, 0), (.1, 0), (.12, .03), (.17, .06), (.19, .1), (.0, .12)], -w - .27, w + .27, mat)


def leaf(f, w, h, t=.05, both=False):
    """Cánh cửa 6 ô ghép đố, x từ 0 tới w, mặt trước ở +z."""
    c = (w - .36) / 2; k = t / 2
    for a, b in ((0, .12), (.12 + c, .24 + c), (w - .12, w)): box(f, (a, .005, -k), (b, h, k), "wood", .008)
    ys = ((.005, .16), (.78, .92), (1.62, 1.76), (h - .14, h))
    for x in (.12, .24 + c):
        for a, b in ys: box(f, (x, a, -k), (x + c, b, k), "wood", .008)
        for (_, a), (b, _) in zip(ys, ys[1:]): box(f, (x, a, -k * .45), (x + c, b, k * .45), "wood", .006, .3); box(f, (x + .035, a + .035, -k * .95 if both else 0), (x + c - .035, b - .035, k * .95), "wood", .02, .3)


def knob(f): lathe(f.at(0, 0, 0, rx=90), [(.028, 0), (.03, .006), (.012, .012), (.011, .035), (.028, .045), (.033, .06), (.024, .075), (1e-4, .08)], "brass", 14)


def door(f, x, w=.55, h=2.35):
    g = f.at(x, 0, .0); architrave(g, w, h); leaf(g.at(-w, 0, .02), 2 * w, h); knob(g.at(w - .1, 1.05, .05))


def guest_door(f, x, name):
    """Cửa phòng ngủ đóng kín, có thẻ tên trong khung đồng như các biệt thự hay đón khách."""
    door(f, x); g = f.at(x, 1.62, .058); box(g, (-.15, -.045, 0), (.15, .045, .012), "brass", .004); box(g, (-.132, -.03, .01), (.132, .03, .0135), "dial", .001)
    plates.append(dict(p=XF.p(g.p((0, 0, .0155))).round(4).tolist(), R=(XF.R @ g.R).round(6).tolist(), text=name, zone=ZONE))


def window(f, x, y0, y1, w, gap=0.0, depth=.28, curtains=True, floor=0.0, cm="velvet", view="glass", sky=None, ext=.5):
    """Cửa sổ trong nhà. gap: khe hở dưới cánh; ext: rèm toả sang hai bên bao nhiêu mét."""
    g = f.at(x); skies.append((XF.p(g.p((0, (y0 + y1) / 2, .02))), XF.n(g.n((0, 0, 1))), 1.5 * w, y1 - y0, sky or 13 * 2 * w * (y1 - y0)))
    flat(Fr(g.p((-w, 0, 0)), np.column_stack([g.R @ (0, 0, -1), g.R @ (0, 1, 0), g.R @ (1, 0, 0)])), 0, depth, y0, y1, "plaster")
    flat(Fr(g.p((w, 0, -depth)), np.column_stack([g.R @ (0, 0, 1), g.R @ (0, 1, 0), g.R @ (-1, 0, 0)])), 0, depth, y0, y1, "plaster")
    flat(Fr(g.p((-w, y1, 0)), np.column_stack([g.R @ (1, 0, 0), g.R @ (0, 0, -1), g.R @ (0, -1, 0)])), 0, 2 * w, 0, depth, "plaster")
    box(g, (-w - .1, y0 - .06, -depth), (w + .1, y0, .1), "wood", .015)
    pane(g, -w, w, y0, y1, -depth, view, 1)
    z0, z1 = -depth + .04, -depth + .1; b = y0 + gap
    for a, c, e in (((-w, b), (-w + .07, y1), 0), ((w - .07, b), (w, y1), 0), ((-w, b), (w, b + .09), .003), ((-w, y1 - .07), (w, y1), .003)): box(g, (a[0], a[1], z0 + e), (c[0], c[1], z1 - e), "wood", .012)
    nx, ny = (max(3, round(2 * w / .62)), max(3, round((y1 - y0) / .62)))
    for i in range(1, nx): q = -w + 2 * w * i / nx; box(g, (q - .016, b, z0 + .01), (q + .016, y1, z1 - .01), "wood", .006)
    for i in range(1, ny): q = b + (y1 - b) * i / ny; t, e = (.035, .007) if i == ny // 2 else (.016, .013); box(g, (-w, q - t, z0 + e), (w, q + t, z1 - e), "wood", .006, .2)
    for a, c in (((-w - .14, y0), (-w, y1 + .01)), ((w, y0), (w + .14, y1 + .01)), ((-w - .155, y1), (w + .155, y1 + .15))): box(g, (a[0], a[1], 0), (c[0], c[1], .06 if a[1] == y0 else .072), "wood", .014)
    if curtains:
        t = y1 + .32; e = w + ext; cyl(g.at(-e - .05, t, .17, rz=-90), .022, 0, 2 * e + .1, "brass"); [ball(g.at(s * (e + .07), t, .17), .045, "brass") for s in (-1, 1)]
        for s in (-1, 1):
            x0, x1 = sorted((s * e, s * (w - .22))); cloth(g.at(0, 0, .17), x0, x1, floor + .02, t - .03, .055, 6, cm, (floor + 1.35, s * (e - .16), .55))
        for i in range(5):
            c = -e + 2 * e * (i + .5) / 5; hw = e / 5
            nx_, ny_ = 14, 6; Gd = np.zeros((nx_ + 1, ny_ + 1, 3))
            for a in range(nx_ + 1):
                for q in range(ny_ + 1): uu = a / nx_ * 2 - 1; vv = q / ny_; dp = .5 * (1 - uu * uu * .75); Gd[a, q] = (c + uu * hw, t + .02 - dp * vv, .268 + .04 * math.sin(vv * 9) * (1 - uu * uu))     # nếp rèm phía sau nhô tới .22
            n = np.cross(np.gradient(Gd, axis=0), np.gradient(Gd, axis=1)); n /= -np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
            add(cm, g, Gd, n, Gd[..., :2] * 6, [(a * (ny_ + 1) + q, a * (ny_ + 1) + q + 1, (a + 1) * (ny_ + 1) + q + 1, (a + 1) * (ny_ + 1) + q) for a in range(nx_) for q in range(ny_)])


# Mặt cắt khung tranh từ mép ngoài vào: (cách ô tranh, nhô khỏi tường)
FRAME = [(.126, 0), (.126, .048), (.120, .060), (.112, .064), (.108, .079), (.098, .090), (.084, .090), (.072, .079), (.057, .059), (.040, .048), (.022, .046), (.016, .053), (.008, .057), (0, .051), (0, .030)]


def gilt_frame(f, w, h, s):
    """Khung mạ vàng vát góc quanh ô tranh nửa rộng w, nửa cao h, bốn góc chạm lá nổi. s: cỡ khung."""
    pr, ns = strip_normals([(o * s, z) for o, z in FRAME]); P, NN, UV, F = [], [], [], []
    for out, al, D, L in (((0, 1), (1, 0), h, w), ((1, 0), (0, -1), w, h), ((0, -1), (-1, 0), h, w), ((-1, 0), (0, 1), w, h)):
        n = math.ceil(2 * L / .22) + 1; v = 0
        for i in range(len(pr) - 1):
            l = np.linalg.norm(pr[i + 1] - pr[i]); b = len(P)
            for e in (0, 1):
                (o, z), (no, nz) = pr[i + e], ns[i][e]
                for t in np.linspace(-1, 1, n): k = t * (L + o); P.append((al[0] * k + out[0] * (D + o), al[1] * k + out[1] * (D + o), z)); NN.append((out[0] * no, out[1] * no, nz)); UV.append((k / .5, (v + e * l) / .5))
            v += l; F += [(b + k, b + n + k, b + n + k + 1, b + k + 1) for k in range(n - 1)]
    add("gilt", f, P, NN, UV, F)
    a = np.linspace(0, 2 * math.pi, 29); rho = np.array((0, .3, .55, .78, .93, 1.0))[:, None]; lobe = lambda c: np.exp(-(np.angle(np.exp(1j * (a - c))) / .42) ** 2)
    R_ = s * (.058 + .085 * (lobe(0) + lobe(math.pi / 2)) + .009 * np.cos(a * 7)); Z = .048 + .062 * np.sqrt(1 - .98 * rho ** 2) * (1 + .13 * np.cos(a * 7) * rho)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Q = np.dstack([sx * (w + .070 * s) - sx * rho * R_ * np.cos(a), sy * (h + .070 * s) - sy * rho * R_ * np.sin(a), np.broadcast_to(Z, (6, 29))]); n = np.cross(np.gradient(Q, axis=0), np.gradient(Q, axis=1)); n[0] = (0, 0, 1); n *= np.where(n[..., 2:] < 0, -1, 1); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; n[:, -1] = n[:, 0]
            add("gilt", f, Q.reshape(-1, 3), n.reshape(-1, 3), Q[..., :2].reshape(-1, 2) / .5, [q if sx == sy else q[::-1] for q in ((i * 29 + j, i * 29 + 29 + j, i * 29 + 30 + j, i * 29 + 1 + j) for i in range(5) for j in range(28))])


def painting(f, x, y, w, h):
    """Tranh treo tường, nửa rộng w, nửa cao h. Lấy bức (ngang hoặc dọc, xuôi hoặc lật gương, trong paintings.png) có bản giống nó treo xa nhất."""
    g = f.at(x, y); tall = h > w; cells = TALL if tall else WIDE; here = XF.p(g.o) * (1, 3, 1)   # khác tầng thì coi như xa

    def spare(c):   # cùng phòng thì coi như gần, lật gương thì coi như xa gấp đôi
        return min((np.linalg.norm(here - q) * (.3 if z == ZONE else 1) * (1 + (m != c[1])) for n, m, z, q in painting.hung[tall] if n == c[0]), default=1e9)
    pick, flip = max(((n, m) for m in (0, 1) for n in range(len(cells))), key=spare); painting.hung[tall].append((pick, flip, ZONE, here)); x0, y0, cw, ch = cells[pick]
    k = min(1, (w / h) / (cw / ch)), min(1, (cw / ch) / (w / h)); mx, my, rx, ry = x0 + cw / 2, y0 + ch / 2, (cw / 2 - 8) * k[0], (ch / 2 - 8) * k[1]   # cắt vừa khung, chừa mép
    rx *= 1 - 2 * flip; pane(g, -w, w, -h, h, .035, "painting", 4, ((mx - rx) / ATLAS, 1 - (my + ry) / ATLAS, (mx + rx) / ATLAS, 1 - (my - ry) / ATLAS)); gilt_frame(g, w, h, min(1.05, max(.72, .5 + .62 * min(w, h))))


painting.hung = [], []


def portrait(f, x, y, w, h, k):
    """Chân dung người nhà, ô thứ k trong family.png (ba ô bằng nhau, xếp ngang)."""
    g = f.at(x, y); u = .004; pane(g, -w, w, -h, h, .035, "family", 5, ((k + u) / 3, .006, (k + 1 - u) / 3, .994)); gilt_frame(g, w, h, min(1.15, .55 + .75 * min(w, h)))


flames, lamps = [], []


def lamp(f, x, y, z, power): lamps.append((XF.p(f.p((x, y, z))), power))


def candle(f, h=.13, r=.013, power=0):
    lathe(f, [(r * 2.6, -.012), (r * 3, 0), (r * 1.4, .004), (r, .008), (r, h - .004), (r * .7, h), (1e-4, h - .003)], "wax", 8); flames.append((ZONE, XF.p(f.p((0, h + .035, 0)))))
    if power: lamp(f, 0, h + .06, 0, power)


def sconce(f, x, y, power=9):
    g = f.at(x, y); lathe(g.at(0, 0, 0, rx=90), [(.075, 0), (.08, .012), (.05, .022), (.02, .035), (1e-4, .04)], "brass", 16)
    for s in (-1, 1):
        cyl(g.at(0, 0, .03, ry=s * 38, rx=90), .009, 0, .17, "brass", 8); c = g.p((math.sin(math.radians(s * 38)) * .17, 0, .03 + math.cos(math.radians(38)) * .17)); q = Fr(c, g.R)
        lathe(q, [(1e-4, -.03), (.012, -.02), (.02, 0), (.034, .02), (.034, .026), (1e-4, .026)], "brass", 10); candle(q.at(0, .03, 0), .11, .011)
    lamp(g, 0, .22, .24, power)


def fireplace(f, w=1.0, h=1.25, breast=None, power=260):
    """w: nửa rộng miệng lò. Mặt sau áp tường."""
    d = .42
    for s in (-1, 1):
        a, b = sorted((s * w, s * (w + .36))); box(f, (a, 0, 0), (b, h + .05, d), "stone", .02); m0, m1 = a + .07, b - .07
        box(f, (m0, .22, d - .01), (m1, h - .1, d + .035), "stone", .02); box(f, (a - .03, 0, 0), (b + .03, .16, d + .06), "stone", .02)
        for k in range(3): box(f, (m0 + .03 + k * .063, .3, d + .02), (m0 + .06 + k * .063, h - .18, d + .05), "stone", .012)
        lathe(f.at((m0 + m1) / 2, h + .13, d + .0, rx=90), [(.1, 0), (.105, .02), (.075, .035), (.07, .025), (.04, .03), (.03, .05), (1e-4, .055)], "stone", 20)
    box(f, (-w - .36, h, 0), (w + .36, h + .3, d), "stone", .02); box(f, (-w + .1, h + .07, d - .01), (w - .1, h + .23, d + .03), "stone", .02)
    lathe(f.at(0, h + .15, d + .02, rx=90), [(.16, 0), (.165, .02), (.13, .04), (.12, .03), (.06, .035), (.05, .06), (1e-4, .07)], "stone", 24)
    mould(f.at(0, h + .3), [(d, 0), (d + .05, .02), (d + .07, .05), (d + .14, .07), (d + .14, .13), (d + .1, .14), (0, .14)], -w - .5, w + .5, "stone")
    for s in (-1, 1): box(f, (s * (w + .5), h + .3, 0), (s * (w + .36), h + .43, d + .1), "stone", .02)
    pane(f, -w, w, 0, h, .012, "brick", 6); box(f, (-w - .5, 0, d), (w + .5, .05, d + .62), "stone", .015)
    for i, (x, z, ry, y) in enumerate(((-.12, .2, 82, .13), (.14, .27, 97, .13), (.0, .23, 60, .24), (-.05, .24, 118, .3))): cyl(f.at(x - .32 * math.sin(math.radians(ry)), y, z - .32 * math.cos(math.radians(ry)), ry=ry, rx=90), .062, 0, .68, "brick", 9)
    for s in (-1, 1): box(f, (s * .42 - .015, 0, .06), (s * .42 + .015, .09, .4), "iron"); lathe(f.at(s * .42, 0, .4), [(.03, 0), (.014, .03), (.014, .3), (.032, .34), (.02, .39), (1e-4, .4)], "iron", 10)
    if breast: box(f, (-w - .36, h + .44, 0), (w + .36, breast, .2), "wood", .012); box(f, (-w - .1, h + .62, .19), (w + .1, breast - .25, .225), "wood", .015)
    fires.append((XF.p(f.p((0, .33, .3))), XF.n(f.n((0, 0, 1))), power, w, ZONE)); solid(f, (-w - .5, 0, 0), (w + .5, h + .45, .58)); solid(f, (-w - .5, 0, 0), (w + .5, .05, 1.04))


fires = []


def baluster(f, h):
    k = h / .9; lathe(f, [(.026, 0), (.03, .05 * k), (.03, .09 * k), (.017, .11 * k), (.024, .14 * k), (.036, .22 * k), (.033, .3 * k), (.018, .42 * k), (.014, .56 * k), (.02, .66 * k), (.026, .69 * k), (.016, .72 * k), (.024, .78 * k), (.024, h)], "wood", 10)


def newel(f, h=1.25):
    box(f, (-.09, 0, -.09), (.09, h - .14, .09), "wood", .012); [box(f, (-.055, .25, s * .085 - .01), (.055, h - .34, s * .085 + .01), "wood", .008) for s in (-1, 1)]; [box(f, (s * .085 - .01, .25, -.055), (s * .085 + .01, h - .34, .055), "wood", .008) for s in (-1, 1)]
    box(f, (-.12, h - .15, -.12), (.12, h - .1, .12), "wood", .012); lathe(f.at(0, h - .1), [(.05, 0), (.035, .02), (.05, .05), (.085, .1), (.092, .15), (.07, .21), (.03, .245), (1e-4, .25)], "wood", 18)


def handrail(f, L): mould(f, [(.0, -.045), (.028, -.045), (.028, -.025), (.05, -.015), (.052, .01), (.035, .03), (0, .036)], 0, L, "wood"); mould(f.at(L, 0, 0, ry=180), [(.0, -.045), (.028, -.045), (.028, -.025), (.05, -.015), (.052, .01), (.035, .03), (0, .036)], 0, L, "wood")


def armchair(f, m="leather"):
    box(f, (-.36, .2, -.34), (.36, .36, .36), m, .05); box(f, (-.29, .34, -.26), (.29, .49, .39), m, .07); box(f.at(0, .3, -.33, rx=-9), (-.35, 0, -.09), (.35, .88, .07), m, .07)
    for s in (-1, 1): a, b = sorted((s * .3, s * .43)); box(f, (a, .2, -.36), (b, .62, .36), m, .06); c, d = sorted((s * .29, s * .39)); box(f.at(0, .55, -.3, rx=-7), (c, 0, -.1), (d, .6, .2), m, .045)
    for x in (-.32, .32):
        for z in (-.3, .3): lathe(f.at(x, 0, z), [(.018, 0), (.022, .05), (.034, .15), (.034, .21)], "wood", 10)


def round_table(f, r=.34, h=.68): lathe(f, [(.2, 0), (.2, .03), (.05, .07), (.03, .14), (.055, .26), (.04, .36), (.025, .5), (.06, h - .05), (r, h - .035), (r + .015, h - .015), (r, h), (1e-4, h)], "wood", 26)


def clock(f, hour=22, minute=10):
    """Đồng hồ tủ đứng. Kim chỉ đêm 24/12, sau án mạng."""
    box(f, (-.27, 0, 0), (.27, .5, .3), "wood", .015); box(f, (-.2, .12, .29), (.2, .4, .32), "wood", .02); box(f, (-.21, .5, .02), (.21, 1.6, .26), "wood", .012); box(f, (-.13, .66, .25), (.13, 1.46, .275), "brick", .012)
    cyl(f.at(0, .8, .285), .004, 0, .62, "brass", 6); lathe(f.at(0, .8, .283, rx=90), [(.065, 0), (.06, .012), (1e-4, .018)], "brass", 20); box(f, (-.27, 1.6, 0), (.27, 2.12, .3), "wood", .015)
    lathe(f.at(0, 1.86, .298, rx=90), [(.2, 0), (.2, .014), (.183, .02), (.18, .01)], "brass", 32); lathe(f.at(0, 1.86, .3, rx=90), [(.182, .004), (1e-4, .006)], "dial", 32)
    for a, l, w in ((6 * minute, .14, .009), (30 * (hour % 12) + minute / 2, .095, .012)): box(f.at(0, 1.86, .312, rz=-a), (-w / 2, -.02, 0), (w / 2, l, .004), "iron", .001)
    for k in range(12): box(f.at(0, 1.86, .308, rz=30 * k), (-.004, .145, 0), (.004, .168, .003), "iron", .001)
    mould(f.at(0, 2.12), [(.3, 0), (.34, .03), (.36, .08), (0, .09)], -.32, .32, "wood")
    for s in (-1, 0, 1): lathe(f.at(s * .24, 2.2 + (.06 if s == 0 else 0), .22), [(.022, 0), (.026, .008), (.012, .016), (.012, .026), (.030, .044), (.034, .060), (.028, .078), (.011, .092), (.013, .100), (.006, .125), (1e-4, .150)], "brass", 16)
    box(f, (-.16, 2.18, .1), (.16, 2.28, .3), "wood", .03)


def tree(f, h=3.7, spread=1.28, boughs=170, seed=7):
    """Cây thông Giáng sinh cao h, tán xoè spread. Cành lá cắt từ ảnh foliage.png (vật liệu fir), quấn dây kim tuyến, treo quả châu, nơ và bóng đèn nhỏ, trên ngọn có sao."""
    r_ = np.random.default_rng(seed); k = max(.62, min(1, h / 4.6)); low = .42 * k + .12; P, NN, UV, F = [], [], [], []; U0, UM, U1 = 0.0, .25, .5; wide = lambda t: spread * (1 - t) ** .82 + .10 * k
    cyl(f, .05 * k + .012, 0, h * .93, "wood", 8); lathe(f, [(.20 * k, 0), (.27 * k, .30 * k), (.285 * k, .32 * k), (.285 * k, .35 * k), (.25 * k, .35 * k), (1e-4, .31 * k)], "brass", 26); lathe(f, [(.225 * k, .06 * k), (.236 * k, .075 * k), (.236 * k, .10 * k), (.23 * k, .115 * k)], "velvet", 26)
    ang = r_.random() * 7; hang = []
    for i in range(boughs):
        t = float(np.clip(.015 + .965 * (i / (boughs - 1)) ** .84 + r_.normal(0, .007), 0, .985)); ang += 2.3999 + r_.uniform(-.3, .3); y = low + (h - low - .10) * t; full = wide(t); L = full * (r_.uniform(.84, 1.1) if r_.random() < .8 else r_.uniform(.5, .7)); w = max(L * r_.uniform(.72, .92), .16 * k)
        pitch = float(np.interp(t, (0, .4, .8, .93, 1), (-.34, -.26, -.06, .45, 1.6))) + r_.uniform(-.10, .10); curl = .24 if t < .85 else 0; d = np.array((math.cos(ang), 0, math.sin(ang))); q = np.array((-math.sin(ang), 0, math.cos(ang))); at = lambda e: np.array((0, y, 0)) + d * L * e + np.array((0, L * (pitch * e + curl * e * e), 0)); out = lambda v, lift: norm((v[0], lift * full + .10, v[2])); c = len(P)
        for j, e in enumerate((0, .33, .67, 1)):
            for sd, u in ((-1, U0), (0, UM), (1, U1)): v = at(e) + q * sd * w * (.38, .5, .48, .34)[j] - np.array((0, abs(sd) * w * (.10, .17, .17, .08)[j], 0)); P.append(v); UV.append((u, e)); NN.append(out(v, .7))
        F += [(c + 3 * j + e, c + 3 * j + e + 1, c + 3 * j + e + 4, c + 3 * j + e + 3) for j in range(3) for e in range(2)]
        c = len(P); far = UM + (U1 - UM) * r_.choice((-1, 1))      # lá rủ dưới cành, che khoảng trống giữa các tầng
        for j, e in enumerate((.08, .5, .96)):
            for sd in (0, 1): v = at(e) + (np.array((0, -w * (.42, .58, .24)[j], 0)) + q * r_.uniform(-.14, .14) * w) * sd; P.append(v); UV.append((UM + (far - UM) * sd, e)); NN.append(out(v, .3))
        F += [(c, c + 1, c + 3, c + 2), (c + 2, c + 3, c + 5, c + 4)]
        if t < .95 and L > .6 * full: hang.append((at(.90) - np.array((0, .02, 0)), ang, t))
    add("fir", f, P, NN, UV, F)
    # dây kim tuyến quấn quanh tán, võng nhẹ giữa các cành
    turns = 4 + round(h * .55); e = np.linspace(0, 1, 60 * turns); th = 2 * math.pi * turns * e; R = np.array([wide(v * .93) for v in e]) * (.84 + .07 * np.sin(th * 3.5 + 1)); tube(f, np.column_stack([R * np.cos(th), low + .06 * k + (h - low - .35) * .93 * e - .09 * k * np.abs(np.sin(th * 3.5)) * (1 - .6 * e), R * np.sin(th)]), .0065 * k + .001, "gilt", 5)
    for i, (v, az, t) in enumerate(hang):
        g = f.at(*v); size = (.046 - .018 * t) * (.8 + .2 * k)
        if i % 5 == 4: tree_lights.append(XF.p(g.p((0, .05, 0)))); ball(g.at(0, .05, 0), .011, "wax", 7, 1.5)
        elif i % 11 == 7: bow(g.at(0, 0, 0, ry=90 - math.degrees(az)).at(0, 0, .03), 1.15 * k)
        else: m = ("bauble", "brass", "bauble", "silver", "bauble_blue", "brass")[i % 6]; ball(g.at(0, -size - .03, 0), size, m, 12); cyl(g.at(0, -.032, 0), size * .24, 0, .014, "brass", 7)
    ball(f.at(0, h + .06, 0), .035, "brass", 10); star = [((.21 if q % 2 == 0 else .085) * k * math.sin(math.pi * q / 5), (.21 if q % 2 == 0 else .085) * k * math.cos(math.pi * q / 5)) for q in range(10)]; g = f.at(0, h + .06 + .17 * k, 0)
    for sd in (1, -1): add("brass", g.at(ry=0 if sd > 0 else 180), [(x, y, 0) for x, y in star] + [(0, 0, .045 * k)], [norm((x, y, .16)) for x, y in star] + [(0, 0, 1)], [(0, 0)] * 11, [(10, (q + 1) % 10, q) for q in range(10)])
    for a, y, e in ((45, .43, 16), (104, .65, 10)) + (((220, .5, 14), (300, .3, 14)) if h > 4.5 else ()): d = spread * (1 - y) ** .85 + .55; lamp(f, d * math.cos(math.radians(a)), y * h, d * math.sin(math.radians(a)), e)


tree_lights = []


# ---------- đồ đạc dùng lại nhiều phòng
def tube(f, pts, r, mat, seg=9, caps=False):
    """Ống tròn chạy theo đường gấp khúc. r là số hoặc danh sách bán kính. caps: hai đầu có chỏm tròn."""
    pts = np.asarray(pts, float); rs = np.broadcast_to(r, len(pts)); tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    a = np.cross(tg[0], (0, 1, 0) if abs(tg[0][1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); P, NN, UV, F = [], [], [], []
    for i, (q, t) in enumerate(zip(pts, tg)):
        a = a - t * (a @ t); a /= np.linalg.norm(a); b = np.cross(t, a)
        for k in range(seg + 1): c = 2 * math.pi * k / seg; n = a * math.cos(c) + b * math.sin(c); P.append(q + n * rs[i]); NN.append(n); UV.append((i * .1, k / seg))
    for i in range(len(pts) - 1):
        for k in range(seg): j = i * (seg + 1) + k; F.append((j, j + 1, j + seg + 2, j + seg + 1))
    add(mat, f, P, NN, UV, F)
    if caps:
        for q, t, r_ in ((pts[0], -tg[0], rs[0]), (pts[-1], tg[-1], rs[-1])):
            a = np.cross(t, (0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); lathe(Fr(f.p(q), f.R @ np.column_stack([a, t, np.cross(a, t)])), [(r_, 0), (r_ * .87, r_ * .42), (r_ * .5, r_ * .74), (1e-4, r_ * .86)], mat, seg)


def prism(f, out, y0, y1, mat, cap=True):
    """Khối trụ đáy đa giác (x, z)."""
    o = np.asarray(out, float); n = len(o); ar = sum(o[i][0] * o[(i + 1) % n][1] - o[(i + 1) % n][0] * o[i][1] for i in range(n))
    if ar < 0: o = o[::-1]
    P, NN, UV, F = [], [], [], []
    for i in range(n):
        a, b = o[i], o[(i + 1) % n]; d = b - a; l = np.linalg.norm(d); nn = (d[1] / l, 0, -d[0] / l); m = max(1, int(l / .4)); k = len(P)
        for q in range(m + 1):
            for y in (y0, y1): c = a + d * q / m; P.append((c[0], y, c[1])); NN.append(nn); UV.append((q * l / m, y))
        F += [(k + 2 * q, k + 2 * q + 1, k + 2 * q + 3, k + 2 * q + 2) for q in range(m)]
    if cap:
        for y, s in ((y0, -1), (y1, 1)): k = len(P); P += [(q[0], y, q[1]) for q in o]; NN += [(0, s, 0)] * n; UV += [(q[0], q[1]) for q in o]; F.append(tuple(range(k, k + n))[::-s])
    add(mat, f, P, NN, UV, F)


def desk(f):
    """Bàn viết hai hộc, người ngồi phía +z."""
    box(f, (-.8, .72, -.42), (.8, .78, .42), "wood", .018); box(f, (-.62, .776, -.3), (.62, .784, .3), "leather", .003); solid(f, (-.8, 0, -.42), (.8, .8, .42))
    for s in (-1, 1):
        a, e = sorted((s * .3, s * .75)); box(f, (a, .04, -.38), (e, .72, .38), "wood", .012)
        for k in range(3): box(f, (a + .04, .1 + k * .205, .37), (e - .04, .28 + k * .205, .395), "wood", .01); knob(f.at((a + e) / 2, .19 + k * .205, .39))
    for k in range(5): box(f.at(-.55, .784 + k * .036, -.1, ry=8 * k), (-.12, 0, -.085), (.12, .034, .085), ("leather", "velvet", "carpet")[k % 3], .006)
    box(f.at(.05, .785, .05, ry=9), (-.11, 0, -.15), (.11, .004, .15), "dial", .001); box(f.at(.16, .786, .02, ry=-14), (-.11, 0, -.15), (.11, .004, .15), "dial", .001)
    return f


def bookcase(f, h=2.5):
    box(f, (-.86, 0, 0), (.86, .12, .36), "wood", .01); box(f, (-.83, .1, .002), (.83, h, .04), "wood", .008); [box(f, (a, .1, 0), (a + .05, h, .34), "wood", .01) for a in (-.85, -.025, .8)]; solid(f, (-.88, 0, -.05), (.88, h + .1, .38))
    n = round((h - .2) / .46)
    for k in range(n + 1): box(f, (-.83, .12 + k * .46, .02), (.83, .15 + k * .46, .33), "wood", .008)
    mould(f.at(0, h - .05), [(.34, 0), (.38, .03), (.4, .08), (0, .1)], -.88, .88, "wood")
    for k in range(n):
        for h0 in (-.79, .035):
            x = h0
            while x < h0 + .72:
                w = random.uniform(.03, .06); t = random.uniform(.26, .38)
                if random.random() > .07: block(f, (x, .152 + k * .46, .06), (x + w * .94, .152 + k * .46 + t, random.uniform(.24, .3)), random.choice(("leather", "velvet", "wood", "carpet", "leather", "silk_blue")))
                x += w


def safe(f):
    """Két sắt khoá số ở góc phòng."""
    box(f, (-.3, .04, -.28), (.3, .92, .28), "iron", .02); box(f, (-.255, .1, .27), (.255, .87, .3), "iron", .015); solid(f, (-.3, 0, -.28), (.3, .95, .3)); [box(f, (-.32, y, -.3), (.32, y + .05, .31), "brass", .01) for y in (0, .9)]
    lathe(f.at(-.06, .56, .3, rx=90), [(.062, 0), (.062, .012), (.045, .018), (.04, .04), (1e-4, .042)], "brass", 24); box(f.at(.13, .56, .32, rz=-25), (-.012, -.075, 0), (.012, .075, .022), "brass", .006); [cyl(f.at(-.262, y, .29), .014, 0, .1, "brass", 8) for y in (.2, .68)]


def chair(f, m="leather"):
    """Ghế ăn, người ngồi quay mặt về +z."""
    box(f, (-.23, .4, -.21), (.23, .45, .23), "wood", .012); box(f, (-.215, .44, -.195), (.215, .5, .215), m, .025)
    for x in (-.205, .205): box(f, (x - .02, 0, .185), (x + .02, .41, .225), "wood", .008); box(f.at(x, 0, -.2, rx=-7), (-.02, 0, -.02), (.02, 1.02, .02), "wood", .008)
    g = f.at(0, 0, -.2, rx=-7); box(g, (-.235, .93, -.022), (.235, 1.04, .022), "wood", .015); box(g, (-.2, .56, -.014), (.2, .6, .014), "wood", .008); [box(g, (x - .02, .59, -.009), (x + .02, .94, .009), "wood", .006) for x in (-.11, 0, .11)]


def sofa(f, m="silk_blue", w=.95):
    solid(f, (-w - .14, 0, -.42), (w + .14, .9, .45)); box(f, (-w, .18, -.36), (w, .34, .42), m, .05); n = round(w / .33)
    for i in range(n): a = -w + 2 * w * i / n; b = a + 2 * w / n; box(f, (a + .005, .33, -.27), (b - .005, .49, .43), m, .07, .3); box(f.at(0, .4, -.3, rx=-10), (a + .01, 0, -.06), (b - .01, .52, .1), m, .075, .3)
    box(f.at(0, .3, -.36, rx=-9), (-w, 0, -.09), (w, .62, .04), m, .05)
    for s in (-1, 1): a, b = sorted((s * (w - .01), s * (w + .15))); box(f, (a, .18, -.4), (b, .58, .42), m, .06); cyl(f.at(s * (w + .07), .6, -.4, rx=90), .095, 0, .83, m, 14); lathe(f.at(s * (w + .07), .6, .43, rx=90), [(.07, 0), (.075, .008), (.03, .012), (1e-4, .02)], "wood", 14)
    for s in (-1, 1): q = f.at(s * (w - .28), .47, .12, ry=-s * 22, rx=-28); box(q, (-.2, 0, -.06), (.2, .36, .06), "silk_gold", .06, .2)
    for x in (-w + .06, w - .06):
        for z in (-.32, .36): lathe(f.at(x, 0, z), [(.018, 0), (.024, .05), (.036, .15), (.036, .19)], "wood", 10)


def table_lamp(f, power=30):
    lathe(f, [(.085, 0), (.09, .015), (.03, .035), (.025, .06), (.06, .12), (.075, .18), (.05, .25), (.018, .29), (.014, .42), (1e-4, .42)], "dial", 20); lathe(f.at(0, .36), [(.185, 0), (.19, .004), (.12, .22), (.115, .222)], "shade", 24); lathe(f.at(0, .36), [(.115, .218), (.185, .002)][::-1], "shade", 24); lamp(f, 0, .47, 0, power); lamp(f, 0, .66, 0, power * .5)


def side_table(f, r=.3, h=.62): round_table(f, r, h); solid(f, (-r, 0, -r), (r, h, r))


def rect_table(f, w, d, h, mat="wood"):
    box(f, (-w, h - .04, -d), (w, h, d), mat, .014); box(f, (-w + .05, h - .13, -d + .05), (w - .05, h - .035, d - .05), mat, .01); solid(f, (-w, 0, -d), (w, h, d))
    for x in (-w + .09, w - .09):
        for z in (-d + .09, d - .09): lathe(f.at(x, 0, z), [(.022, 0), (.034, .04), (.02, .09), (.026, h * .5), (.044, h - .22), (.03, h - .19), (.045, h - .16), (.045, h - .04)], mat, 12)


def cabinet(f, w, h, d=.5):
    """Tủ thấp có cánh, lưng áp tường."""
    box(f, (-w, .1, 0), (w, h - .04, d), "wood", .012); box(f, (-w - .04, h - .045, 0), (w + .04, h, d + .04), "wood", .014); box(f, (-w - .02, 0, 0), (w + .02, .11, d + .02), "wood", .012); solid(f, (-w - .04, 0, 0), (w + .04, h, d + .04)); n = max(2, round(w / .3))
    for i in range(n): a = -w + 2 * w * i / n; b = a + 2 * w / n; box(f, (a + .03, h - .2, d - .01), (b - .03, h - .07, d + .015), "wood", .01); box(f, (a + .03, .15, d - .01), (b - .03, h - .24, d + .012), "wood", .01); box(f, (a + .09, .21, d), (b - .09, h - .3, d + .024), "wood", .018); knob(f.at((a + b) / 2, h - .135, d + .012)); knob(f.at(b - .06 if i % 2 == 0 else a + .06, h * .5, d + .008))


def chandelier(f, R=.5, n=8, drop=.8, power=90):
    """f đặt ở trần."""
    c = f.at(0, -drop - .35); cyl(c.at(0, .3), .01, 0, drop + .03, "iron", 6); lathe(f.at(0, -.05), [(1e-4, 0), (.05, .01), (.11, .035), (.13, .05)], "brass", 18); lathe(c, [(1e-4, -.2), (.035, -.17), (.055, -.11), (.03, -.04), (.07, .04), (.08, .1), (.035, .2), (.02, .3), (1e-4, .31)], "brass", 16)
    for i in range(n):
        q = c.at(0, 0, 0, ry=360 / n * i); tube(q, [(.05, .02, 0), (.18, -.07, 0), (.34, -.09, 0), (R - .04, -.03, 0), (R, .06, 0)], .009, "brass", 7); lathe(q.at(R, .06), [(.012, 0), (.02, .015), (.042, .03), (.042, .036), (1e-4, .036)], "brass", 10); candle(q.at(R, .11), .11, .012)
    lamp(c, 0, .42, 0, power * .6); lamp(c, 0, -.35, 0, power * .4)


def candelabra(f, power=26):
    lathe(f, [(.085, 0), (.09, .012), (.03, .03), (.018, .07), (.03, .12), (.016, .16), (.014, .34), (.03, .36), (.034, .375), (1e-4, .375)], "brass", 16); candle(f.at(0, .395), .13, .012, power)
    for s in (-1, 1): tube(f, [(0, .24, 0), (s * .07, .22, 0), (s * .14, .25, 0), (s * .15, .31, 0)], .008, "brass", 7); lathe(f.at(s * .15, .31), [(.012, 0), (.032, .02), (.032, .026), (1e-4, .026)], "brass", 10); candle(f.at(s * .15, .35), .12, .012)


def telephone(f):
    """Máy điện thoại để bàn thập niên 1930."""
    box(f, (-.1, 0, -.09), (.1, .035, .09), "ebony", .012); lathe(f.at(0, .03), [(.085, 0), (.07, .04), (.045, .075), (.04, .09), (1e-4, .09)], "ebony", 18); lathe(f.at(0, .062, .058, rx=62), [(.05, 0), (.05, .008), (.018, .01), (1e-4, .012)], "dial", 24)
    for s in (-1, 1): box(f, (s * .05 - .008, .1, -.03), (s * .05 + .008, .145, .03), "ebony", .005)
    tube(f, [(-.12, .1, 0), (-.115, .14, 0), (-.08, .165, 0), (0, .172, 0), (.08, .165, 0), (.115, .14, 0), (.12, .1, 0)], [.03, .024, .014, .013, .014, .024, .032], "ebony", 12); tube(f, [(-.1, .02, -.05), (-.16, .01, -.1), (-.2, .008, -.02), (-.26, .008, -.12), (-.3, .008, -.3)], .005, "ebony", 6)


def globe(f):
    [tube(f, [(.24 * math.cos(a), 0, .24 * math.sin(a)), (.1 * math.cos(a), .3, .1 * math.sin(a)), (.19 * math.cos(a), .62, .19 * math.sin(a))], .017, "wood", 8) for a in (0, 2.09, 4.19)]; ring(f.at(0, .64), .3, .02, "wood", 36); ball(f.at(0, .68, 0, rz=23), .255, "silk_blue", 26); ring(f.at(0, .68, 0, rx=90, rz=23), .27, .007, "brass", 36, 6); ring(f.at(0, .68, 0, rz=23), .2565, .003, "silk_gold", 36, 5); solid(f, (-.3, 0, -.3), (.3, .95, .3))


PIANO = [(-.76, .36), (-.76, -1.42), (-.73, -1.58), (-.62, -1.7), (-.45, -1.75), (-.25, -1.72), (-.08, -1.62), (.05, -1.45), (.14, -1.24), (.22, -1.02), (.33, -.82), (.48, -.64), (.62, -.48), (.72, -.3), (.76, -.1), (.76, .36)]


def piano(f):
    """Đàn đại dương cầm, người chơi ngồi phía +z."""
    prism(f, PIANO, .66, .96, "ebony"); prism(f, [(x * .93, z * .95 - .02) for x, z in PIANO], .955, .963, "silk_gold"); prism(f.at(-.75, .985, 0, rz=30), [(x + .75, z) for x, z in PIANO if z < .3] + [(1.51, .05), (0, .05)], 0, .018, "ebony"); box(f.at(.35, .96, -.35, rz=14), (-.008, 0, -.008), (.008, .72, .008), "ebony", .003)
    box(f, (-.76, .6, .3), (.76, .7, .72), "ebony", .015); [box(f, (s * .69 - .07, .69, .34), (s * .69 + .07, .84, .72), "ebony", .03) for s in (-1, 1)]; box(f, (-.62, .7, .34), (.62, .86, .37), "ebony", .006)
    for i in range(36): x = -.612 + i * .034; box(f, (x + .001, .7, .5), (x + .033, .722, .7), "dial", .002, 1); (i % 7 in (0, 1, 3, 4, 5)) and box(f, (x + .023, .715, .47), (x + .043, .737, .61), "ebony", .003, 1)
    box(f, (-.62, .7, .36), (.62, .716, .52), "dial", .002); [lathe(f.at(x, 0, z), [(.03, 0), (.04, .03), (.028, .07), (.035, .3), (.06, .55), (.045, .58), (.065, .62), (.065, .67)], "ebony", 16) for x, z in ((-.64, .4), (.64, .4), (-.42, -1.4))]
    box(f, (-.09, .06, .12), (.09, .1, .3), "ebony", .008); [box(f, (s * .06 - .008, .08, .16), (s * .06 + .008, .67, .18), "brass", .004) for s in (-1, 1)]; q = f.at(0, .965, .1, rx=-18); box(q, (-.32, 0, 0), (.32, .26, .015), "ebony", .006); box(q, (-.21, .02, .015), (-.005, .27, .019), "dial", .001); box(q, (.005, .02, .015), (.21, .27, .019), "dial", .001)
    solid(f, (-.78, 0, -1.76), (.4, 1.1, .74)); solid(f, (.3, 0, -.75), (.78, 1.1, .74)); b = f.at(0, 0, 1.2); box(b, (-.42, .4, -.18), (.42, .47, .18), "ebony", .01); box(b, (-.4, .46, -.17), (.4, .52, .17), "velvet", .025); [lathe(b.at(x, 0, z), [(.02, 0), (.03, .04), (.02, .08), (.034, .35), (.034, .41)], "ebony", 10) for x in (-.37, .37) for z in (-.13, .13)]; solid(b, (-.42, 0, -.18), (.42, .52, .18))


def harp(f):
    tube(f, [(.42, .12, 0), (.43, .9, 0), (.44, 1.72, 0)], [.034, .024, .03], "brass", 14); lathe(f.at(.44, 1.7), [(.03, 0), (.055, .03), (.03, .07), (.05, .1), (1e-4, .14)], "brass", 14); tube(f, [(.44, 1.72, 0), (.3, 1.78, 0), (.14, 1.68, 0), (0, 1.5, 0), (-.16, 1.42, 0), (-.3, 1.46, 0)], [.03, .034, .03, .03, .036, .045], "brass", 12)
    tube(f, [(-.31, 1.46, 0), (-.12, .85, 0), (.1, .24, 0), (.18, .1, 0)], [.03, .06, .09, .1], "wood", 14); box(f, (-.02, 0, -.17), (.52, .13, .17), "brass", .03); solid(f, (-.35, 0, -.18), (.52, 1.7, .18))
    for i in range(17): t = i / 16; top = np.interp(t, (0, .3, .6, 1), (1.45, 1.52, 1.7, 1.74)); x = -.24 + .6 * t; y0 = max(.14, 1.46 - (x + .31) / .49 * 1.36); box(f, (x - .0012, y0, -.0012), (x + .0012, top, .0012), "dial", .0004, 3)


def bench(f, w=.75):
    box(f, (-w, .43, -.2), (w, .48, .2), "wood", .014); [box(f, (s * (w - .12) - .03, 0, -.17), (s * (w - .12) + .03, .43, .17), "wood", .012) for s in (-1, 1)]; box(f, (-w + .1, .16, -.02), (w - .1, .24, .02), "wood", .01); solid(f, (-w, 0, -.2), (w, .48, .2))


def vase(f, k=1.0, mat="dial"): lathe(f, [(a * k, b * k) for a, b in ((.05, 0), (.06, .02), (.1, .12), (.11, .2), (.06, .3), (.045, .34), (.07, .38), (.06, .37), (1e-4, .3))], mat, 20)


def swag(f, x0, x1, y, z, sag, r=.088, step=.027):
    """Dây lá thông võng xuống giữa hai điểm: các vành lá nhọn xếp gối lên nhau dọc theo dây."""
    n = max(4, int((x1 - x0) / step)); t = np.linspace(0, 1, n + 1); C = np.column_stack([x0 + (x1 - x0) * t, y - 4 * sag * t * (1 - t), np.full(n + 1, float(z))]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); k = 10; P, NN, UV, F = [], [], [], []
    for i in range(n + 1):
        up_ = np.cross((0, 0, 1.0), T[i]); o = random.random() * 6; b = len(P); P.append(C[i] - T[i] * .02); NN.append(up_); UV.append((.5, .5))
        for q in range(2 * k):
            a = math.pi * q / k + o; e = up_ * math.cos(a) + np.array((0, 0, 1.0)) * math.sin(a); tip = q % 2; rr = r * (random.uniform(.8, 1.15) if tip else .30); P.append(C[i] + e * rr + T[i] * (random.uniform(.045, .075) if tip else .012) - (0, .012 * tip, 0)); NN.append(norm(e + T[i] * .3 + (0, .35, 0))); UV.append((rr * 6, a))
        F += [(b, b + 1 + (q + 1) % (2 * k), b + 1 + q) for q in range(2 * k)]
    add("pine", f, P, NN, UV, F)


def bow(f, s=1.0, mat="bauble"):
    """Nơ ruy băng quay mặt ra +z: hai vòng phồng, hai đuôi khía, một nút."""
    a = np.linspace(0, 2 * math.pi, 17)[:-1]; k = 1 - np.cos(a)
    for sg in (-1, 1):
        rim = np.column_stack([sg * .036 * k, .024 * np.sin(a) * k + .010 * k, .004 + .004 * k]); P = np.vstack([rim, [(sg * .040, .011, .026)]]) * s; n = P - np.array((sg * .036, .010, -.05)) * s; n /= np.linalg.norm(n, axis=1, keepdims=True)
        add(mat, f, P, n, P[:, :2] * 3, [((q, (q + 1) % 16, 16) if sg < 0 else ((q + 1) % 16, q, 16)) for q in range(16)])
        P = np.array([(sg * x, y, z) for x, y, z in ((-.004, -.004, .008), (.016, .002, .008), (.026, -.060, .016), (.050, -.054, .016), (.044, -.128, .007), (.058, -.112, .008), (.076, -.120, .007))]) * s
        add(mat, f, P, np.tile((0, 0, 1.0), (7, 1)), P[:, :2] * 3, [q if sg > 0 else q[::-1] for q in ((0, 2, 3, 1), (2, 4, 5), (2, 5, 3), (3, 5, 6))])
    ball(f.at(0, 0, .012 * s), .016 * s, mat, 10)


def garland(f, x0, x1, y, z, n):
    """Dây lá thông gồm n nhịp võng, mỗi đầu nhịp có nơ và hai quả châu."""
    d = (x1 - x0) / n
    for i in range(n): swag(f, x0 + d * i, x0 + d * (i + 1), y, z, .175 * d)
    for i in range(n + 1): g = f.at(x0 + d * i, y + .01, z + .085); bow(g); ball(g.at(-.035, -.06, .0), .022, "bauble", 9); ball(g.at(.03, -.075, .005), .019, "brass", 9)


def statue(f, turn=0, mirror=False):
    """Tượng thiếu phụ cẩm thạch ôm nếp áo, trên bệ đá. Hình tượng do make_statue.py nặn sẵn."""
    box(f, (-.35, 0, -.33), (.35, .1, .35), "stone", .02); box(f, (-.29, .1, -.27), (.29, .42, .29), "stone", .015); box(f, (-.34, .42, -.32), (.34, .5, .34), "stone", .02)
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "statue.npz")); m = np.array((-1.0 if mirror else 1.0, 1, 1)); P = d["P"] * m
    add("statue", f.at(0, .5, 0, ry=turn), P, d["N"] * m, np.column_stack([P[:, 0] + P[:, 2], P[:, 1]]) / 1.6, d["F"][:, ::-1] if mirror else d["F"])


def coat(f, m, length=1.08, turn=0):
    """Áo khoác dài treo móc: thân áo nhiều nếp, vạt trước chồng nhau, hai tay áo buông, cổ đứng, ve áo và hàng cúc. Lưng áo tựa vào tường (z = 0)."""
    na, nv = 60, 30; top = 1.61; G = np.zeros((na + 1, nv + 1, 3)); ph = random.random() * 6; g = f.at(0, top, 0, rz=turn).at(0, -top, 0)
    size = lambda v: (np.interp(v, (0, .05, .13, .30, 1), (.070, .115, .188, .175, .235)), np.interp(v, (0, .05, .13, .5, 1), (.046, .060, .080, .085, .115)))

    def front(x, y): w, d = size((max(0, top - y) / length) ** (1 / .96)); return .085 + d * math.sqrt(max(.05, 1 - (x / w) ** 2))
    for j in range(nv + 1):
        v = j / nv; w, d = size(v); fold = .088 * max(0, v - .2) ** .8
        for i in range(na + 1):
            a = 2 * math.pi * i / na; k = 1 + fold * (math.sin(6 * a + ph + 1.3 * v) + .5 * math.sin(11 * a + 2 * ph)); x, z = w * k * math.cos(a), d * k * math.sin(a)
            if z > 0: z += .012 * min(1, max(0, (x + .012) / .008)) * min(1, v * 5)     # vạt phải đè lên vạt trái
            G[i, j] = (x + .02 * math.sin(ph) * v, top - length * v ** .96, max(z + .085, .006))
    n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); n[0] = n[-1] = n[0] + n[-1]; n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    uv = np.dstack(np.meshgrid(np.linspace(0, 2, na + 1), np.linspace(0, 2, nv + 1), indexing="ij")); q = lambda i, j: i * (nv + 1) + j
    add(m, g, G, n, uv, [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(na) for j in range(nv)])
    for s in (-1, 1):
        t = np.linspace(0, 1, 12); px = s * np.interp(t, (0, .12, .5, 1), (.12, .185, .232, .222)); py = np.interp(t, (0, .12, .5, 1), (1.505, 1.45, 1.18, .90)); pz = np.interp(t, (0, .5, 1), (.09, .115, .145))
        tube(g, np.column_stack([px, py, pz]), [.03, .058, .062, .060, .060, .056, .059, .054, .055, .051, .052, .050], m, 14); tube(g, [(px[-1], .905, .145), (px[-1], .93, .143), (px[-1], .985, .139)], [.054, .057, .055], m, 14)
        L = np.zeros((9, 4, 3))      # ve áo: từ cổ tới cúc trên cùng
        for i, u in enumerate(np.linspace(0, 1, 9)):
            y = 1.575 - .325 * u; x0, x1 = np.interp(u, (0, 1), (.036, .006)), np.interp(u, (0, .22, .28, .36, 1), (.074, .108, .088, .120, .014))
            for j in range(4): x = x0 + (x1 - x0) * j / 3; L[i, j] = (s * x, y, front(x, y) + .010 + .009 * math.sin(math.pi * (j + .6) / 4.2) + (.012 if s > 0 else .004))
        n = np.cross(np.gradient(L, axis=1), np.gradient(L, axis=0)) * s * -1; n *= np.sign(n[..., 2:] + 1e-9); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
        add(m, g, L, n, L[..., :2] * 4, [e if s > 0 else e[::-1] for e in ((i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j) for i in range(8) for j in range(3))])
    P, NN = [], []; a = np.linspace(-.62, math.pi + .62, 25)      # cổ đứng, hở phía trước
    for y, k in ((top - .03, 1.10), (top + .012, 1.16), (top + .046, 1.02), (top + .040, .94), (top - .02, .86)): P += [(.074 * k * math.cos(q), y + .012 * math.sin(q), .085 - .052 * k * math.sin(q)) for q in a]; NN += [norm((math.cos(q), .5 if k > .95 else -.2, -math.sin(q))) if k > .95 else norm((-math.cos(q), .6, math.sin(q))) for q in a]
    add(m, g, P, NN, [(p[0] * 4, p[1] * 4) for p in P], [(r * 25 + i, r * 25 + i + 1, r * 25 + 26 + i, r * 25 + 25 + i) for r in range(4) for i in range(24)])
    for y in (1.21, 1.08, .95, .82): lathe(g.at(.030, y, front(.03, y) + .013 + .010 * max(0, 1.2 - y), rx=90), [(.014, 0), (.014, .005), (.010, .008), (1e-4, .007)], "brass", 10)
    tube(f, [(0, 1.70, -.03), (0, 1.63, .0), (0, 1.60, .05), (0, 1.65, .075)], .008, "brass", 7)


def hat(f, m, crown=.12, r=.098):
    """Mũ quả dưa (crown thấp) hoặc mũ chóp cao, đặt ngửa vành xuống kệ."""
    dome = [(r, .02), (r * 1.02, crown * .55), (r * .93, crown * .82), (r * .66, crown * .97), (1e-4, crown)] if crown < .15 else [(r, .02), (r * .97, crown * .5), (r * 1.04, crown * .985), (r * 1.0, crown), (1e-4, crown)]
    lathe(f, [(r * .98, .008), (.150, .004), (.166, .014), (.158, .020), (r * 1.06, .010), (r * 1.01, .014)] + dome, m, 26); lathe(f, [(r * 1.022, .016), (r * 1.035, .02), (r * 1.035, .045), (r * 1.022, .05)], "ebony", 26)


def rug(x, y, z, w, l, ry=0, mat="rug", rep=(1, 1)):
    """Thảm rộng w, dài l; ry=90 thì chiều dài nằm theo trục x."""
    g = W0.at(x, y + .013, z, ry=ry).at(rx=-90); flat(g, -w / 2, w / 2, -l / 2, l / 2, mat, uv01=True, rep=rep)


# ---------- phòng và cửa đi
def room(name, x0, x1, z0, z1, y0, h, mat, floor="parquet", dado=1.1, S=(), N=(), W=(), E=(), panel="wood"):
    """Phòng chữ nhật. Mỗi tường nhận danh sách: ("pass", tâm, nửa rộng, cao), ("arch", tâm, nửa rộng, chân vòm, phần cong), ("door", tâm), ("guest", tâm, tên), ("win", tâm, nửa rộng, y0, y1, vải, độ toả của rèm), ("gap", tâm, nửa rộng). Tâm tính theo toạ độ nhà. panel: xem wall."""
    zone(name, (x0, x1, y0, y0 + h, z0, z1))
    flat(up((x0 + x1) / 2, y0, (z0 + z1) / 2), (x0 - x1) / 2, (x1 - x0) / 2, (z0 - z1) / 2, (z1 - z0) / 2, floor); flat(down((x0 + x1) / 2, y0 + h, (z0 + z1) / 2), (x0 - x1) / 2, (x1 - x0) / 2, (z0 - z1) / 2, (z1 - z0) / 2, "plaster"); solid(W0, (x0, y0 - .3, z0), (x1, y0, z1)); solid(W0, (x0, y0 + h, z0), (x1, y0 + h + .2, z1)); fr = {}
    for side, feats, f, L, loc in (("S", S, wall_frame((x1, y0, z1), (0, 0, -1)), x1 - x0, lambda c: x1 - c), ("N", N, wall_frame((x0, y0, z0), (0, 0, 1)), x1 - x0, lambda c: c - x0), ("W", W, wall_frame((x0, y0, z1), (1, 0, 0)), z1 - z0, lambda c: z1 - c), ("E", E, wall_frame((x1, y0, z0), (-1, 0, 0)), z1 - z0, lambda c: c - z0)):
        holes, passes, gaps = [], [], []
        for t in feats:
            c = loc(t[1])
            if t[0] == "pass": passes.append((c - t[2], c + t[2], 0, t[3])); gaps.append((c - t[2] - .17, c + t[2] + .17))
            elif t[0] == "arch": passes.append((c - t[2], c + t[2], 0, t[3] + t[4])); gaps.append((c - t[2] - .2, c + t[2] + .2))
            elif t[0] in ("door", "guest"): gaps.append((c - .72, c + .72))
            elif t[0] == "win": holes.append((c - t[2], c + t[2], t[3], t[4])); gaps.append((c - t[2] - .14, c + t[2] + .14))
            else: gaps.append((c - t[2], c + t[2]))
        wall(f, L, 0, h, mat, holes, gaps, h=dado, passes=passes, lap=.004, panel=panel)
        for t in feats:
            c = loc(t[1])
            if t[0] == "door": door(f, c)
            elif t[0] == "guest": guest_door(f, c, t[2])
            elif t[0] == "win":
                window(f, c, t[3], t[4], t[2], curtains=bool(t[5]), cm=t[5], ext=t[6] if len(t) > 6 else .5); a, b = c - t[2] - .14, c + t[2] + .14
                if panel == "tile": tiling(f, a, b, min(dado, t[3] - .06))
                elif t[3] > .5: wainscot(f, a, b, t[3] - .05, mat=panel)
                else: mould(f, SKIRT, a, b, "wood"); box(f, (a, .216, 0), (b, t[3] - .055, .05), "wood", .01)     # cửa sổ gần sát sàn: chỉ còn chỗ cho gờ chân tường và một tấm ván
        fr[side] = (f, loc)
    return lambda side, c, y=0, z=0: fr[side][0].at(fr[side][1](c), y, z)


def opening(g, w, h, d=.3, floor="parquet", back=True, far=None):
    """Khung lối đi xuyên tường. g ở giữa mép dưới, z hướng vào phía A; phía B nằm ở z = -d. back=False: phía B là mặt ngoài nhà, đã có khung đá.
    far: tên khu ở phía B. Mỗi khu giữ nửa khung phía mình, để khi cửa khép và phòng bên kia được ẩn đi thì khung vẫn còn."""
    global ZONE
    near = ZONE; solid(g, (-w, -.3, -d), (w, 0, 0))
    for z0, z1, side in (((0, d / 2, near), (d / 2, d, far)) if far else ((0, d, near),)):
        ZONE = side; q = g.at(0, 0, -z0); flat(Fr(q.p((0, 0, 0)), g.R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)), -w, w, 0, z1 - z0, floor)
        flat(Fr(q.p((0, -.003, .03)), g.R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)), -w - .02, w + .02, 0, z1 - z0 + .08, floor, k=.3)     # lót dưới ngưỡng cho kín khe
        for s in (-1, 1): box(q, (s * w, -.012, z0 - z1 - .005), (s * (w + .02), h, .005), "wood", .003)     # chân khuôn chìm dưới sàn nên không lộ khe
        box(q, (-w, h, z0 - z1 - .005), (w, h + .02, .005), "wood", .003)
        for s in (-1, 1): box(q, (s * (w + .003), h - .012, z0 - z1), (s * (w + .019), h + .017, 0), "wood", .002)     # chêm sau hai góc trên, chỗ các cạnh bo gặp nhau
    ZONE = near; architrave(g, w, h)
    if back: ZONE = far or near; architrave(g.at(0, 0, -d, ry=180), w, h)
    ZONE = near


def swing_door(name, g, w, h, a, b, d=.3, double=False, back=True):
    """Cửa mở được giữa khu a (phía +z của g) và khu b."""
    opening(g, w, h, d, back=back, far=b if back else None); keep = ZONE; hinges = []
    for s in ((-1, 1) if double else (-1,)):
        zone(f"door_{name}_{'LR'[s > 0]}"); lw = (w if double else 2 * w) - .008; m = g.at(s * (w - .003), .006, -d / 2, ry=0 if s < 0 else 180); leaf(m, lw, h - .012, both=True)
        for q in (m.at(lw - .09, 1.05, .024), m.at(lw - .09, 1.05, -.024, ry=180)): knob(q); box(q, (-.03, -.09, -.002), (.03, .06, .004), "brass", .002)
        hinges.append(dict(p=m.p((0, 0, 0)).round(4).tolist(), R=m.R.round(6).tolist(), w=round(lw, 4), h=round(h, 4), side=s))
    zone(keep); doors.append(dict(name=name, a=a, b=b, p=g.p((0, 0, -d / 2)).round(4).tolist(), R=g.R.round(6).tolist(), leaves=hinges))
