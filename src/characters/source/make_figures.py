"""Hình 3D của từng người để đứng trong nhà: lưới gọn, một ảnh màu cho cả người, tư thế riêng.

  python make_figures.py <dữ liệu MakeHuman> <thư mục tạm> <thư mục ra> <người...> [xem]

Dùng lại dáng, nét mặt, tóc và quần áo của make_people.py, nên người trong phòng khớp với chân dung lúc nói chuyện.
Mỗi người ra <mã>.glb (hai mặt lưới: "body" và "hair"), <mã>.webp (màu, kênh trong suốt cho mép tóc) và <mã>.json (các
điểm xoay). Không có xương: figure.gdshader quay đầu, chớp mắt, thở bằng số liệu ghi ở từng đỉnh:
  COLOR = (phần đi theo đầu, phần đi theo ngực, độ thoáng sáng, chất liệu / 8)   UV2 = độ khép mi (xuống, ra trước), mét
"xem" chụp thử ba góc bằng Cycles vào thư mục tạm.
"""
import json, math, os, struct, sys, time
import numpy as np
import bpy
from mathutils import Vector, interpolate
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_kit as pk, make_people as mp, studio as st, hair
from people_kit import SCALE, Cloth, aim_hand, curl, face_unit, reach, rot

CLOTH, SKIN, EYE, HAIR, LEATHER, METAL = range(6)       # chất liệu, figure.gdshader đọc lại từ COLOR.a
ATLAS = 1024
# mật độ điểm ảnh so với vải; mặt được nhiều nhất
DENSITY = {"skin": 3.0, "hands": 1.7, "limbs": .8, "eye": 3.6, "hair": 1.45, "moustache": 2.4, "shoes": .6, "suit": 1.0, "dress": .55}
TRIANGLES = {"skin": 5600, "suit": 7600, "dress": 5200, "shoes": 900, "sewn": 2600, "trim": 700, "collar": 1100}


# ---------------------------------------------------------------- lưới gọn

class Clock(dict):
    """Ghi thời gian từng bước để biết chỗ nào chậm."""

    def __init__(self): super().__init__(); self.at = time.time()
    def __call__(self, step): now = time.time(); self[step] = round(now - self.at, 1); self.at = now


class Part:
    """Một mảnh lưới tam giác ở tư thế nghỉ. uv ghi theo từng góc của tam giác, trỏ vào ảnh tex."""

    def __init__(self, name, V, W, tris, uv, tex, kind, dense=1.0, normal=None):
        self.name, self.V, self.W, self.tris, self.uv, self.tex, self.kind, self.dense, self.normal = name, V, W, np.asarray(tris, int), np.asarray(uv, float), tex, kind, dense, normal
        self.blink = np.zeros((len(V), 3)); self.side = np.zeros(len(V))


def corners(faces): return [(q[0], q[i], q[i + 1]) for q in faces for i in range(1, len(q) - 1)]


def lower(V, W, T, F, goal, held=None):
    """Rút lưới còn khoảng goal tam giác; held (0..1) là chỗ phải giữ nguyên. Trả về (đỉnh, trọng số, tam giác, uv, bảng nội suy)."""
    used = np.unique(np.concatenate([f[1] for f in F])); new = np.full(len(V), -1); new[used] = np.arange(len(used)); Q = [new[f[1]].tolist() for f in F]; P = V[used]
    me = bpy.data.meshes.new("low"); me.from_pydata(P.tolist(), [], Q); me.uv_layers.new(name="UV").data.foreach_set("uv", np.concatenate([T[f[2]] for f in F]).astype(np.float32).ravel()); o = bpy.data.objects.new("low", me); bpy.context.scene.collection.objects.link(o); n = sum(len(q) - 2 for q in Q)
    if goal < n:
        seam = edges_of(F, len(V)); held = seam if held is None else np.maximum(held, seam)
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = goal / n; m.use_collapse_triangulate = True
        g = o.vertex_groups.new(name="free"); h = np.round(held[used], 2)
        for v in np.unique(h): g.add(np.where(h == v)[0].tolist(), float(1 - v), "REPLACE")
        m.vertex_group = "free"; m.vertex_group_factor = .35
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); A = np.zeros(len(e.vertices) * 3, np.float32); e.vertices.foreach_get("co", A); A = A.reshape(-1, 3).astype(float); U = np.zeros(len(e.loops) * 2, np.float32); e.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2)
    tri = np.array([t.vertices[:] for t in e.loop_triangles]); uv = U[np.array([t.loops[:] for t in e.loop_triangles])]; bpy.data.objects.remove(o); tree = BVHTree.FromPolygons(P.tolist(), Q); table = []
    for a in A: h = tree.find_nearest(a.tolist()); q = Q[h[2]]; table.append((used[q], np.array(interpolate.poly_3d_calc([Vector(P[i]) for i in q], h[0]))))
    return A, carry(table, W), tri, uv, table


def edges_of(F, n):
    """1 ở đỉnh nằm trên đường nối uv hoặc mép hở, 0 ở chỗ khác."""
    seen, out, count = {}, np.zeros(n), {}
    for _, q, t in F:
        for i, a in enumerate(q):
            if seen.setdefault(a, t[i]) != t[i]: out[a] = 1
            c = q[(i + 1) % len(q)]; e = (min(a, c), max(a, c)); count[e] = count.get(e, 0) + 1
    for (a, c), k in count.items():
        if k == 1: out[a] = out[c] = 1
    return out


def carry(table, X):
    """Chuyển một thuộc tính đỉnh từ lưới gốc sang lưới gọn."""
    return np.stack([w @ X[i] for i, w in table])


def pick(faces, mask): return [f for f in faces if not mask[f[1]].all()]


# ---------------------------------------------------------------- ảnh

def blur(A, s):
    """Làm mờ Gauss cho mảng số thực."""
    r = max(1, int(s * 3)); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k /= k.sum()
    for ax in (0, 1): B = np.pad(A, [(r, r) if i == ax else (0, 0) for i in range(A.ndim)], mode="edge"); A = sum(w * np.take(B, range(i, i + A.shape[ax]), ax) for i, w in enumerate(k))
    return A


def bilinear(A, x, y):
    h, w = A.shape[:2]; x, y = np.clip(x - .5, 0, w - 1.001), np.clip(y - .5, 0, h - 1.001); i, j = y.astype(int), x.astype(int); v, u = y - i, x - j
    if A.ndim == 3: u, v = u[..., None], v[..., None]
    i1, j1 = np.minimum(i + 1, h - 1), np.minimum(j + 1, w - 1); return (A[i, j] * (1 - u) + A[i, j1] * u) * (1 - v) + (A[i1, j] * (1 - u) + A[i1, j1] * u) * v


def mips(im):
    out = [np.asarray(im, np.float32) / 255]
    while min(im.size) > 8: im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.BOX); out.append(np.asarray(im, np.float32) / 255)
    return out


def hair_color(melanin, red):
    """Màu khối tóc dày (tuyến tính) theo cùng công thức sắc tố với vật liệu tóc của Cycles, để khớp chân dung."""
    m = -math.log(max(1 - melanin, 1e-4)); s = m * (1 - red) * np.array((.506, .841, 1.653)) + m * red * np.array((.343, .733, 1.924)); return np.exp(-np.sqrt(s) * 3.7)


def strands_image(X, Y, R, melanin, red, grey, size, rng, depth, shine, locks=230):
    """Vẽ từng sợi (toạ độ ảnh X, Y tính theo điểm ảnh; R là độ cao, cao vẽ sau). depth: độ chìm của từng điểm so với mặt
    ngoài; shine: độ bắt sáng theo hướng sợi. Sợi được gom thành lọn, mép lọn sẫm hơn, để đứng xa vẫn thấy nếp tóc."""
    n, m = X.shape; base = hair_color(melanin, red); silver = np.array((.40, .39, .37)) * min(1, .35 + grey * 1.6) + base * max(0, .65 - grey * 1.6); is_grey = rng.random(n) < grey; key = np.stack((X[:, m // 4], Y[:, m // 4], X[:, m // 2] * .8, Y[:, m // 2] * .8, X[:, -1] * .5, Y[:, -1] * .5), 1); g = key[rng.choice(n, min(locks, n), replace=False)]; far = np.zeros(n); own = np.zeros(n, int)
    for i in range(0, n, 2000): q = np.sqrt(((key[i:i + 2000, None] - g[None]) ** 2).sum(2)); own[i:i + 2000] = q.argmin(1); far[i:i + 2000] = q.min(1)
    far = far / np.maximum(np.bincount(own, far, len(g)) / np.maximum(np.bincount(own, minlength=len(g)), 1), 1e-6)[own]; lock = (.50 + .72 * np.exp(-(far / 1.05) ** 2)) * np.exp(rng.normal(0, .16, len(g)))[own]; tone = np.where(is_grey[:, None], silver, base) * (np.exp(rng.normal(0, .26, n)) * lock)[:, None]; k = np.linspace(0, 1, m); lit = (.30 + .70 * np.exp(-depth / .055)) * (.72 + .45 * k ** .7)
    C = tone[:, None, :] * lit[..., None]; C = C + (C * 1.9 + .036 * (.4 + base / base.max())) * (shine * np.exp(-depth / .03) * np.exp(rng.normal(0, .35, n))[:, None])[..., None]; C = np.clip(C, 0, 1) ** (1 / 2.2) * 255; C = ((C[:, 1:] + C[:, :-1]) / 2).astype(int); z = (R[:, 1:] + R[:, :-1]) / 2; order = np.argsort(z.ravel()); im = Image.new("RGBA", (size, size), (*(np.clip(base * .30, 0, 1) ** (1 / 2.2) * 255).astype(int), 0)); d = ImageDraw.Draw(im); A = np.stack((X[:, :-1], Y[:, :-1], X[:, 1:], Y[:, 1:]), -1).reshape(-1, 4).tolist(); C = C.reshape(-1, 3).tolist()
    for i in order: d.line(A[i], fill=(*C[i], 255), width=2)
    return im


def shine_of(S, out):
    """Độ bắt sáng của sợi tóc: sáng nhất nơi sợi vuông góc với hướng nằm giữa đèn (cao, phía trước) và mắt nhìn (pháp tuyến out)."""
    T = np.gradient(S, axis=1); T /= np.maximum(np.linalg.norm(T, axis=2, keepdims=True), 1e-9); h = out + pk.norm((.25, 1, .55)); h /= np.maximum(np.linalg.norm(h, axis=2, keepdims=True), 1e-9); return np.maximum(1 - (T * h).sum(2) ** 2, 0) ** 22


def soften(a, s): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s)), np.float32) / 255


def close(a, r):
    """Lấp khe hở nhỏ giữa các sợi, giữ nguyên mép ngoài."""
    m = Image.fromarray((a * 255).astype(np.uint8)); return np.asarray(m.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.MinFilter(2 * r + 1)), np.float32) / 255


# ---------------------------------------------------------------- tóc: mặt bao ngoài của các sợi

TILT, SPAN = math.radians(35), math.radians(132)       # trục của tấm tóc ngả ra sau, và góc phủ tính từ trục


def polar(d):
    """Hướng trên đầu -> (u, v) trong [0, 1] trên tấm tóc hình đĩa."""
    pole = np.array((0, math.cos(TILT), -math.sin(TILT))); e2 = np.array((0, math.sin(TILT), math.cos(TILT))); t = np.arccos(np.clip(d @ pole, -1, 1)); a = np.arctan2(d @ e2, d[..., 0]); return np.stack((.5 + .5 * t / SPAN * np.cos(a), .5 + .5 * t / SPAN * np.sin(a)), -1)


def unpolar(uv):
    x, y = (uv[..., 0] - .5) * 2, (uv[..., 1] - .5) * 2; t = np.hypot(x, y) * SPAN; a = np.arctan2(y, x); pole = np.array((0, math.cos(TILT), -math.sin(TILT))); e2 = np.array((0, math.sin(TILT), math.cos(TILT)))
    return np.cos(t)[..., None] * pole + (np.sin(t) * np.cos(a))[..., None] * np.array((1.0, 0, 0)) + (np.sin(t) * np.sin(a))[..., None] * e2


def outer(cell, value, cells, share):
    """Mức cao thứ share trong từng ô; ô trống là nan."""
    o = np.lexsort((value, cell)); c, v = cell[o], value[o]; start = np.searchsorted(c, np.arange(cells)); count = np.bincount(c, minlength=cells); out = np.full(cells, np.nan); k = count > 2; out[k] = v[(start + ((count - 1) * share).astype(int))[k]]; return out


def fill(A, s):
    """Lấp ô trống bằng trung bình các ô gần."""
    have = np.isfinite(A); base = np.where(have, A, 0); out = A.copy()
    for r in (s, s * 3, s * 9): w = blur(have * 1.0, r); f = blur(base, r) / np.maximum(w, 1e-9); out = np.where(np.isfinite(out), out, np.where(w > 1e-3, f, np.nan))
    return np.where(np.isfinite(out), out, np.nanmean(A))


def shell(b, S, mel, red, grey, path, rings=26, around=60, size=1024):
    """Vỏ tóc hình đĩa và ảnh sợi tóc của nó. Trả về (Part, độ phủ tóc) - độ phủ dùng để nhuộm da đầu ở chân tóc."""
    sk = b.skull_ = b.skull(); k = b.k; C = sk.C * k; rng = np.random.default_rng(7); P = S - C; R = np.linalg.norm(P, axis=2); D = P / R[..., None]; uv = np.clip(polar(D), .001, .999); G = 112
    mid = (P[:, 1:] + P[:, :-1]) / 2; r2 = np.linalg.norm(mid, axis=2); u2 = np.clip(polar(mid / r2[..., None]), .001, .999); q = np.concatenate((uv.reshape(-1, 2), u2.reshape(-1, 2))); r = np.concatenate((R.ravel(), r2.ravel())); cell = (q[:, 1] * G).astype(int) * G + (q[:, 0] * G).astype(int); H = outer(cell, r, G * G, .90).reshape(G, G); full = np.isfinite(H); H = blur(fill(H, 1.2), 1.0)
    env = bilinear(H, uv[..., 0] * G, uv[..., 1] * G); im = strands_image(uv[..., 0] * size, uv[..., 1] * size, R, mel, red, grey, size, rng, np.maximum(env - R, 0) / k, shine_of(S, D)); a = np.asarray(im, np.float32)[..., 3] / 255; a = np.clip(soften(close(a, 4), 1.2) * 1.7 - .25, 0, 1);
    tip = outer(cell, np.concatenate((np.tile(np.linspace(0, 1, S.shape[1]), len(S)), np.tile(np.linspace(0, 1, mid.shape[1]), len(S)))), G * G, .30).reshape(G, G); tip = blur(fill(tip, 1.2), 2.0)      # gần 0: chân tóc, gần 1: ngọn tóc buông
    small = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((G, G), Image.BOX), np.float32) / 255; inside = np.clip((blur(small, 2.6) - .50) / .42, 0, 1); inside = inside * inside * (3 - 2 * inside); long_ = b.p["hair"][0] != "groomed"; loose = np.clip((tip - (.16 if long_ else .45)) / (.16 if long_ else .25), 0, 1); hug = inside + (1 - inside) * loose
    rgb = np.asarray(im.convert("RGB")); Image.fromarray(np.dstack((rgb, (a * 255).astype(np.uint8)))).save(path)
    cover = soften(a, 2.0); t = np.linspace(0, 1, rings + 1)[1:] ** .92; ang = np.linspace(0, 2 * math.pi, around, endpoint=False); U = np.concatenate((np.array(((.5, .5),)), np.stack((.5 + .5 * t[:, None] * np.cos(ang), .5 + .5 * t[:, None] * np.sin(ang)), -1).reshape(-1, 2))); d = unpolar(U)
    real = np.array([np.linalg.norm(np.array(h[0]) - sk.C) if (h := sk.tree.ray_cast((sk.C + v * 3).tolist(), (-v).tolist(), 3))[0] else 9.0 for v in d]); skin = np.minimum(sk.radius(d), real) * k + .010 * k; rad = np.maximum(bilinear(H, U[:, 0] * G, U[:, 1] * G), skin); rad = skin + (rad - skin) * bilinear(hug, U[:, 0] * G, U[:, 1] * G)
    if long_: inner = bilinear(cover, U[:, 0] * size, U[:, 1] * size); ear = (sk.radius(d, ears=True) + .035) * k; rad = np.where(inner > .5, np.maximum(rad, ear), rad)
    V = C + d * rad[:, None]; F = [(0, 1 + (j + 1) % around, 1 + j) for j in range(around)]
    for i in range(rings - 1):
        for j in range(around): p = 1 + i * around + j; q_ = 1 + i * around + (j + 1) % around; F += [(p, q_, q_ + around), (p, q_ + around, p + around)]
    F = np.array(F); keep = np.array([bilinear(cover, np.linspace(*U[f][[0, 1], 0], 3) * size, np.linspace(*U[f][[0, 1], 1], 3) * size).max() > .02 or bilinear(cover, U[f][:, 0] * size, U[f][:, 1] * size).max() > .02 or bilinear(cover, U[f].mean(0)[0] * size, U[f].mean(0)[1] * size) > .02 for f in F]); F = F[keep]; used, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); V, U = V[used], U[used]; W = np.zeros((len(V), len(b.rig.order))); W[:, b.rig.order.index("head")] = 1
    uvf = np.stack((U[F][..., 0], 1 - U[F][..., 1]), -1); return Part("hair", V, W, F, uvf, path, HAIR, DENSITY["hair"]), (C, cover)


def lip_hair(b, S, mel, red, grey, path, nx=22, ny=10, size=512):
    """Ria mép: miếng cong phủ môi trên, nhìn thẳng từ phía trước."""
    k = b.k; rng = np.random.default_rng(8); lo, hi = S.reshape(-1, 3).min(0), S.reshape(-1, 3).max(0); m = .02 * k; x0, x1, y0, y1 = lo[0] - m, hi[0] + m, lo[1] - m, hi[1] + m; px = lambda x: (x - x0) / (x1 - x0); py = lambda y: (y1 - y) / (y1 - y0); G = 40; X, Y, Z = px(S[..., 0]), py(S[..., 1]), S[..., 2]; H = outer((np.clip(Y, 0, .999) * G).astype(int).ravel() * G + (np.clip(X, 0, .999) * G).astype(int).ravel(), Z.ravel(), G * G, .85).reshape(G, G); H = blur(fill(H, 1.2), 1.0); env = bilinear(H, X * G, Y * G)
    im = strands_image(X * size, Y * size, Z, mel, red, grey, size, rng, np.maximum(env - Z, 0) / k, shine_of(S, np.tile((0.0, 0, 1), (*S.shape[:2], 1))), 60); a = close(np.asarray(im, np.float32)[..., 3] / 255, 2); Image.fromarray(np.dstack((np.asarray(im.convert("RGB")), (a * 255).astype(np.uint8)))).save(path)
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); V = np.stack((x0 + u * (x1 - x0), y1 - v * (y1 - y0), bilinear(H, u * G, v * G) + .006 * k), -1).reshape(-1, 3); F = np.array([t for j in range(ny - 1) for i in range(nx - 1) for t in ((j * nx + i, (j + 1) * nx + i, (j + 1) * nx + i + 1), (j * nx + i, (j + 1) * nx + i + 1, j * nx + i + 1))]); U = np.stack((u, 1 - v), -1).reshape(-1, 2); W = np.zeros((len(V), len(b.rig.order))); near = [np.argmin(((b.B[:13380] - p) ** 2).sum(1)) for p in V]; W = b.W[near]
    return Part("moustache", V, W, F, U[F], path, HAIR, DENSITY["moustache"])


# ---------------------------------------------------------------- các mảnh của một người

def visible(b, F, scalp):
    """Bỏ khoang miệng, hốc mũi, hốc mắt và da đầu nằm hẳn dưới tóc: không ai thấy mà tốn chỗ trên ảnh."""
    V = b.B; k = b.k; C, cover = scalp; tree = BVHTree.FromPolygons(V.tolist(), [f[1] for f in b.skin_faces]); s = cover.shape[0]; deep = soften(cover, 14) > .985; i = np.arange(26) + .5; ph = math.pi * (1 + 5 ** .5) * i; z = 1 - i / 26; r = np.sqrt(1 - z * z); L = np.stack((r * np.cos(ph), r * np.sin(ph), z), 1); out, hidden = [], []
    for f in F:
        q = V[f[1]]; c = q.mean(0)
        if c[1] < C[1] - 2.2 * k or abs(c[0]) > 1.2 * k: out.append(f); continue
        d = q - C; uv = polar(d / np.linalg.norm(d, axis=1, keepdims=True)); ears = np.abs(np.linalg.norm(d, axis=1) / k - b.skull_.radius(d / np.linalg.norm(d, axis=1, keepdims=True))) > .06
        if not ears.any() and (np.hypot(*(uv - .5).T) < .49).all() and deep[np.clip((uv[:, 1] * s).astype(int), 0, s - 1), np.clip((uv[:, 0] * s).astype(int), 0, s - 1)].all(): continue
        n = pk.norm(np.cross(q[1] - q[0], q[-1] - q[0])); t = pk.norm(np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))); D = L[:, :1] * t + L[:, 1:2] * np.cross(n, t) + L[:, 2:] * n; o = (c + n * .004 * k).tolist()
        (out if any(tree.ray_cast(o, d_, 4 * k)[0] is None for d_ in D.tolist()) else hidden).append(f)
    seen = np.zeros(len(V), bool)
    for f in out: seen[f[1]] = True
    for _ in range(2): near = [f for f in hidden if seen[f[1]].any()]; hidden = [f for f in hidden if not seen[f[1]].any()]; out += near; [seen.__setitem__(f[1], True) for f in near]
    return out


def folds(c, path):
    """Ghi nếp nhăn của ảnh lồi lõm vào màu vải, vì lưới gọn không mang ảnh pháp tuyến."""
    im = Image.open(path).convert("RGB"); A = np.asarray(im, np.float32) / 255; h, w = A.shape[:2]; n, q = c.texture("normalmapTexture"), c.texture("bumpTexture")
    if n: N = np.asarray(Image.open(n).convert("RGB").resize((w, h), Image.LANCZOS), np.float32) / 255 * 2 - 1; A = A * np.clip(1 + .42 * N[..., 1:2] - .12 * np.abs(N[..., :1]), .5, 1.5)
    elif q:
        B = np.asarray(Image.open(q).convert("L").resize((w, h), Image.LANCZOS), np.float32) / 255; g = Image.new("L", (w, h)); d = ImageDraw.Draw(g); [d.polygon([(c.T[i][0] * w, (1 - c.T[i][1]) * h) for i in f[2]], fill=255) for f in c.F]; M = np.asarray(g, np.float32) / 255; near = lambda s: soften(B * M, s) / np.maximum(soften(M, s), .02); inner = np.clip(soften(M, 3) * 2 - 1, 0, 1); A = A * (1 + inner * (np.clip(1 + 1.1 * (B - near(w / 90)) + 6 * np.gradient(near(1.5), axis=0), .60, 1.40) - 1))[..., None]
    out = path[:-4] + "_folds.png"; Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)).save(out); return out


def tint(path, out, sat, value, iris=1.0):
    """Chỉnh độ đậm của ảnh; iris > 1 phóng to tròng mắt (ảnh gốc có hai con mắt)."""
    im = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255; h, w = im.shape[:2]; R = .1135 * w; y, x = np.mgrid[0:h, 0:w] + .5
    if iris != 1:
        for u, v in ((.7070, .2950), (.2930, .7010)): cx, cy = u * w, v * h; r = np.hypot(x - cx, y - cy); f = 1 / iris + (1 - 1 / iris) * np.clip((r / R - iris) / .55, 0, 1); im = np.where((r < R * 2)[..., None], bilinear(im, cx + (x - cx) * f, cy + (y - cy) * f), im)
    g = im.mean(2, keepdims=True); Image.fromarray((np.clip((g + (im - g) * sat) * value, 0, 1) * 255).astype(np.uint8)).save(out); return out


HEM = {"lydia": 2.9, "hilda": 2.8, "pilar": 3.1, "magdalene": .95}       # độ cao gấu váy tính từ sàn (b.k); đầu thập niên 1930 váy ngày dài tới bắp chân, váy tối chấm gót


def hem_at(V, X, step=12):
    """Độ cao gấu váy V theo hướng của từng điểm X quanh trục người (gấu xòe không đều cao)."""
    turn_ = lambda p: np.degrees(np.arctan2(p[:, 0], p[:, 2])); a = turn_(V); grid = np.arange(-180, 180, step); rim = np.array([V[np.abs((a - g + 180) % 360 - 180) < step * .75, 1].min(initial=9e9) for g in grid]); rim[rim > 8e9] = np.median(rim); return np.interp(turn_(X), np.append(grid, 180), np.append(rim, rim[0]))


def skirt(b, V, W, narrow):
    """Vạt váy: phần dưới hông treo theo khung chậu thay vì bám vào chân, kéo dài tới HEM và thu hẹp lại khi hai chân khép."""
    k = b.k; y0 = b.rig.head["upperleg01.L"][1]; hem = V[:, 1].min(); t = np.clip((y0 + .3 * k - V[:, 1]) / (1.2 * k), 0, 1); W = W * (1 - t[:, None]); W[:, b.rig.order.index("root")] += t; V = V.copy(); low = V[:, 1] < y0; turn_ = np.degrees(np.arctan2(V[:, 0], V[:, 2])); rim = np.array([V[low & (np.abs((turn_ - a + 180) % 360 - 180) < 9), 1].min(initial=y0) for a in range(-180, 180, 6)]); rim = np.minimum(rim, y0 - 2 * k); rim = (np.roll(rim, 1) + rim + np.roll(rim, -1)) / 3; local = np.interp(turn_, np.arange(-180, 181, 6), np.append(rim, rim[0])); u = np.clip((y0 - V[:, 1]) / (y0 - local), 0, 1.02); V[:, 1] = np.where(low, y0 - (y0 - V[:, 1]) * (1 + u ** 1.15 * ((y0 - HEM[b.name] * k) / (y0 - local) - 1)), V[:, 1]); V[:, 0] *= 1 - narrow * u; leg = np.array([n.startswith(("upperleg", "lowerleg", "foot", "toe")) for n in b.rig.order]); b.cover |= (b.W[:, leg].sum(1) > .5) & (b.B[:, 1] > hem_at(V[V[:, 1] < y0], b.B) + .22 * k); return V, W


def rim_of(P, c, n=72):
    """Bán kính của bao lồi các điểm P (x, z) nhìn từ tâm c, theo n hướng đều nhau."""
    a = np.linspace(-math.pi, math.pi, n, endpoint=False); D = np.stack((np.sin(a), np.cos(a)), 1); h = ((P - c) @ D.T).max(0); near = np.cos(a[:, None] - a[None, :]); return np.where(near > .05, h[None, :] / np.maximum(near, .05), np.inf).min(1)


def look_up(R, ys, y, a):
    """Đọc bảng bán kính R[độ cao, hướng] tại độ cao y và hướng a."""
    n = R.shape[1]; i = np.clip(np.interp(y, ys, np.arange(len(ys))), 0, len(ys) - 1.001); j = (a + math.pi) / (2 * math.pi) * n; i0, j0 = i.astype(int), np.floor(j).astype(int); u, v = i - i0, j - j0; g = lambda p, q: R[p, q % n]
    return (g(i0, j0) * (1 - v) + g(i0, j0 + 1) * v) * (1 - u) + (g(i0 + 1, j0) * (1 - v) + g(i0 + 1, j0 + 1) * v) * u


def hang(b, sewn):
    """Thân áo may thêm rủ thẳng từ ngực xuống eo như vải thật thay vì bó sát người."""
    V, W, T, F = sewn; k = b.k; r = b.rig; V = V.copy(); limb = np.array([n.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "shoulder")) for n in r.order]); trunk = W[:, limb].sum(1); y0, y1 = b.waist() - .1 * k, r.head["upperarm01.L"][1] - .25 * k; ys = np.linspace(y0, y1, 26); body = V[trunk < .35]; c = np.array((0, np.mean([body[np.abs(body[:, 1] - y) < .3 * k, 2].min() + body[np.abs(body[:, 1] - y) < .3 * k, 2].max() for y in ys]) / 2)); R = np.array([rim_of(body[np.abs(body[:, 1] - y) < .14 * k][:, (0, 2)], c) for y in ys])
    for j in range(R.shape[1]):          # bao lõm theo chiều đứng: vải căng thẳng giữa các chỗ nhô
        top = []
        for y, q in zip(ys, R[:, j]):
            while len(top) > 1 and (top[-1][1] - top[-2][1]) * (y - top[-2][0]) <= (q - top[-2][1]) * (top[-1][0] - top[-2][0]): top.pop()
            top.append((y, q))
        R[:, j] = np.interp(ys, *zip(*top))
    for _ in range(6): R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
    d = V[:, (0, 2)] - c; q = np.linalg.norm(d, axis=1); goal = look_up(R, ys, V[:, 1], np.arctan2(d[:, 0], d[:, 1])); w = np.clip((.55 - trunk) / .35, 0, 1) * np.clip((y1 + .15 * k - V[:, 1]) / (.7 * k), 0, 1) * (V[:, 1] > y0 - .05 * k); V[:, (0, 2)] = c + d * (1 + w * (np.maximum(goal, q * .97) / np.maximum(q, 1e-6) - 1))[:, None]; return V, W, T, F


def belt_of(b, around, n=56, half=.15):
    """Dải thắt lưng phẳng phiu ôm ngoài mọi lớp vải ở eo. around: các đỉnh vải lúc nghỉ."""
    k = b.k; y = b.waist(); P = around[np.abs(around[:, 1] - y) < .30 * k]; near = P[np.abs(P[:, 0]) < 2.2 * k][:, (0, 2)]; c = (near.min(0) + near.max(0)) / 2; R = rim_of(near, c, n); R = (np.roll(R, 1) + R * 2 + np.roll(R, -1)) / 4; a = np.linspace(-math.pi, math.pi, n, endpoint=False); V, T, F = [], [], []; rows = ((-half, -.02), (-half, .05), (-half * .5, .075), (half * .5, .075), (half, .05), (half, -.02)); w = np.zeros(len(b.rig.order)); m = np.abs(b.plain[:13380, 1] - y) < .12 * k; m &= np.abs(b.plain[:13380, 0]) < 1.8 * k; w = b.W[:13380][m].mean(0)
    for i, (h, out) in enumerate(rows): V += [(c[0] + math.sin(t) * (q + out * k), y + h * k, c[1] + math.cos(t) * (q + out * k)) for t, q in zip(a, R)]; T += [(j / n, i / (len(rows) - 1)) for j in range(n)]
    for i in range(len(rows) - 1): F += [("", q, q) for q in ([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for j in range(n))]
    return np.array(V), np.tile(w / w.sum(), (len(V), 1)), np.array(T), F


def clear_legs(b, posed):
    """Đẩy vạt váy ra ngoài bao lồi của hai chân ở tư thế đứng, để không ống chân nào đâm qua vải."""
    r = b.rig; k = b.k; leg = np.array([n.startswith(("upperleg", "lowerleg", "foot")) for n in r.order]); L = r.skin(b.plain[:13380], b.W[:13380])[b.W[:13380][:, leg].sum(1) > .5]; top = r.at("upperleg01.L")[1] - .5 * k; ys = np.linspace(HEM[b.name] * k * .8, top, 30); C = np.array([(q.min(0) + q.max(0)) / 2 for q in (L[np.abs(L[:, 1] - y) < .22 * k][:, (0, 2)] for y in ys)]); C = np.stack([np.convolve(np.pad(C[:, i], 3, mode="edge"), np.ones(7) / 7, "valid") for i in (0, 1)], 1); R = np.array([rim_of(L[np.abs(L[:, 1] - y) < .22 * k][:, (0, 2)], c) for y, c in zip(ys, C)]) + .17 * k
    for _ in range(4): R = np.maximum(R, (np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 2); R[1:-1] = np.maximum(R[1:-1], (R[2:] + R[:-2]) / 2)
    V = posed.copy(); low = V[:, 1] < top; c = np.stack([np.interp(V[:, 1], ys, C[:, i]) for i in (0, 1)], 1); d = V[:, (0, 2)] - c; q = np.linalg.norm(d, axis=1); goal = look_up(R, ys, V[:, 1], np.arctan2(d[:, 0], d[:, 1])) * np.clip((top - V[:, 1]) / (1.0 * k), 0, 1); e = .12 * k; far = np.where(low, .5 * (q + goal + np.sqrt((q - goal) ** 2 + e * e)) - .5 * e * np.exp(-np.maximum(q - goal, 0) / e), q); V[:, (0, 2)] = c + d * (far / np.maximum(q, 1e-6))[:, None]; return V


def poking(b, leg, tris, cloth, faces):
    """Số mảnh da chân nằm ngoài vạt váy: từ mỗi mảnh ở trên gấu váy bắn tia ngang ra ngoài, phải chạm vải."""
    k = b.k; tree = BVHTree.FromPolygons(cloth.tolist(), faces.tolist()); mid = leg[tris].mean(1); hem = hem_at(cloth[cloth[:, 1] < b.rig.at("upperleg01.L")[1]], mid); q = leg[tris]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); n[:, 1] = 0; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); r = b.rig.at("upperleg01.L")[1]; near = (mid[:, 1] > hem + .12 * k) & (mid[:, 1] < r - 1.5 * k) & (np.abs(mid[:, 0]) < 1.6 * k); return sum(tree.ray_cast(c, d, 6 * k)[0] is None for c, d in zip(mid[near].tolist(), n[near].tolist())), int(near.sum())


def shoes_of(b, rows=15, around=14):
    """Giày bít mũi đế thấp của các bà, dựng quanh bàn chân. Trả về (đỉnh, trọng số, uv, mặt)."""
    r = b.rig; k = b.k; out = []; order = r.order; shut = lambda u: np.interp(u, (0, .12, .30, .52, .66, .85, 1), (.78, .72, .52, .50, .62, .50, .26)) * k
    for s in "LR":
        foot = np.array([n.startswith(("foot", "toe")) and n.endswith(s) for n in order]); on = b.W[:, foot].sum(1) > .5; P = b.plain[:13380][b.W[:13380][:, foot].sum(1) > .5]; z0, z1 = P[:, 2].min(), P[:, 2].max(); L = z1 - z0; V, T, F = [], [], []; uu = (b.plain[:, 2] - z0) / L; b.cover |= on & ((uu > .60) | (b.plain[:, 1] < shut(np.clip(uu, 0, 1)) - .04 * k))
        for i in range(rows):
            u = i / (rows - 1); z = z0 + (z1 - z0) * (.02 + .96 * u); q = P[np.abs(P[:, 2] - z) < .10 * L]; a, c = q[:, 0].min(), q[:, 0].max(); mid = (a + c) / 2; toe = np.clip((u - .72) / .28, 0, 1); heel = np.clip((.10 - u) / .10, 0, 1); w = ((c - a) / 2 + .045 * k) * (1 - .62 * toe ** 2.4) * (1 - .30 * heel ** 2); top = min(q[:, 1].max() + .05 * k, shut(u)); base = .015 * k
            for j in range(around): t = 2 * math.pi * j / around; cs, sn = math.cos(t), math.sin(t); x = mid + w * np.sign(cs) * abs(cs) ** .72; y = base + (top - base) * (.5 + .5 * np.sign(sn) * abs(sn) ** (.62 if sn < 0 else .95)); V.append((x, y, z)); T.append((j / around, u))
        V += [((V[0][0] + V[around // 2][0]) / 2, V[0][1] * .8, z0 - .01 * k), ((V[-around][0] + V[-around // 2][0]) / 2, V[-around][1] * .8, z1 + .05 * k)]; T += [(.5, 0), (.5, 1)]; n = rows * around
        for i in range(rows - 1): F += [[i * around + j, (i + 1) * around + j, (i + 1) * around + (j + 1) % around, i * around + (j + 1) % around] for j in range(around)]
        F += [[n, j, (j + 1) % around] for j in range(around)] + [[n + 1, n - around + (j + 1) % around, n - around + j] for j in range(around)]; at = sum(len(x[0]) for x in out); W = np.zeros((len(V), len(order))); W[:, order.index("foot." + s)] = 1; out.append((np.array(V), W, np.array(T), [("", [x + at for x in f], [x + at for x in f]) for f in F]))
    return tuple(np.concatenate([x[i] for x in out]) for i in range(3)) + (out[0][3] + out[1][3],)


BELT = {"pilar": (.24, .018, .026)}
MOOD = {"pilar": {"browInnerUp": .55, "mouthSmile": .12, "eyeWide": .10}, "lydia": {"browInnerUp": .20, "mouthSmile": .10}, "magdalene": {"mouthSmile": .22, "browOuterUp": .15}, "hilda": {"mouthSmile": .20, "browInnerUp": .20}}


def gather(name, tmp):
    """Dựng mọi mảnh của một người ở tư thế nghỉ."""
    mp.PEOPLE[name]["mood"] = {**mp.PEOPLE[name].get("mood", {}), **MOOD.get(name, {})}; mp.PEOPLE[name]["makeup"] = {k: v * {"lid": .4, "lip": .68}.get(k, 1) if not isinstance(v, tuple) else v for k, v in mp.PEOPLE[name].get("makeup", {}).items()}
    lap = Clock()
    b = mp.Body(name); p = b.p; k = b.k; T0 = b.T0; at = lambda s: os.path.join(tmp, f"{name}_{s}.png"); parts = []; A = pk.ROOT + "/a/"; dress = p.get("bodice"); sewn = b.bodice(False) if dress else None; sewn = (hang(b, sewn[0]),) if sewn else None; shoes = None if p["man"] else shoes_of(b); worn = []
    for c, kw in b.clothes: R, wt = c.fit(b.form), c.weights(b.W); R, wt = (R, wt) if p["man"] else skirt(b, R, wt, .06 if name == "magdalene" else .10 if dress else .20); worn.append((c, kw, R, wt))
    S = b.hair_strands(); lap("sợi tóc"); wig, scalp = shell(b, *S[0], at("hair")); lap("vỏ tóc")
    # da: giữ kỹ vùng mắt, mũi, miệng
    F = visible(b, pick(b.skin_faces, b.hidden | b.cover), scalp); V = b.B; d = np.linalg.norm((V - b.eye) * (1, 1.25, .8), axis=1); d = np.minimum(d, np.linalg.norm((V - b.eye * (-1, 1, 1)) * (1, 1.25, .8), axis=1)) / k; face = V[:, 2] > b.eye[2] - .75 * k; y = (V[:, 1] - b.eye[1]) / k
    held = np.clip(1.35 - d / .42, 0, 1); held = np.maximum(held, np.where(face & (np.abs(V[:, 0]) < .42 * k) & (y < .1) & (y > -1.15), .62, 0)); held = np.maximum(held, np.where(face & (y > -1.6) & (y < 1.1), .30, 0)); Q, W, tri, uv, table = lower(V, b.W, T0, F, TRIANGLES["skin"], held)
    skin = Part("skin", Q, W, tri, uv, mp.paint_skin(b, at("skin")), SKIN, DENSITY["skin"], table); D = np.zeros_like(V)
    for s in ("eyeBlinkLeft", "eyeBlinkRight"): i, t = face_unit(s); D[i] += t * 1.03
    skin.blink = carry(table, D); parts.append(skin); bones = lambda *n: W[:, [i for i, x in enumerate(b.rig.order) if x.startswith(n)]].sum(1) > .5; skin.hands = bones("wrist", "finger", "metacarpal"); skin.limbs = bones("lowerarm", "upperarm", "shoulder", "foot", "toe", "lowerleg", "upperleg", "spine", "clavicle", "breast")
    # nhãn cầu: bỏ lớp giác mạc và nửa sau
    c = Cloth("eyes/high-poly"); E = c.fit(b.B); clear = [bool(np.all((c.T[f[2], 0] > .85) & (c.T[f[2], 1] < .15))) for f in c.F]; F = [f for f, x in zip(c.F, clear) if not x and E[f[1], 2].mean() > b.eye[2] - .02 * k]; used = np.unique(np.concatenate([f[1] for f in F])); new = np.full(len(E), -1); new[used] = np.arange(len(used)); ew = c.weights(b.W)
    eye = Part("eye", E[used], ew[used], [new[list(t)] for t in corners([f[1] for f in F])], [c.T[list(t)] for t in corners([f[2] for f in F])], tint(mp.iris(p["eye"], A, at("eye0")), at("eye"), p.get("eye_sat", .55) * 1.25, .84, 1.16), EYE, DENSITY["eye"]); eye.side = np.sign(E[used, 0]); parts.append(eye)
    # quần áo
    lap("da"); rest = {c.name: c.fit(b.form) for c, _ in b.clothes}
    for c, kw, R, wt in worn:
        boot = c.name == mp.SHOES; kw = {**kw, "keep": kw["keep"] * .5} if "keep" in kw else kw; F = [f for f in c.F if not dress or rest[c.name][f[1], 1].min() < b.waist()]; Q, W, tri, uv, table = lower(R, wt, c.T, F, TRIANGLES["shoes" if boot else "dress" if dress else "suit"]); parts.append(Part(c.name, Q, W, tri, uv, folds(c, tint(mp.paint_cloth(c.name, c, kw, at(c.name)), at(c.name + "_in"), 1, 1)), LEATHER if boot else CLOTH, DENSITY["shoes" if boot else "dress" if dress else "suit"], table))
    if sewn:
        sewn = (*sewn, belt_of(b, np.concatenate([sewn[0][0]] + [R[R[:, 1] < b.waist() + .1 * k] for c, _, R, _ in worn])));  kw = p["wear"][0][1]; col = p.get("collar", {}); flat = lambda s, c: mp.plain_cloth(c, at(s)); cl = np.array(kw["cloth"])
        for n, (V, W, T, F), tex, kind in zip(("bodice", "belt"), sewn, (flat("bodice", cl), flat("belt", BELT.get(name, cl * .5))), (CLOTH, LEATHER)): Q, W, tri, uv, table = lower(V, W, T, F, TRIANGLES["sewn"] if n == "bodice" else 260); parts.append(Part(n, Q, W, tri, uv, tex, kind, .55, table))
        tex = {"trim": flat("trim", cl * .8), "collar": flat("collar", np.array(col.get("color", np.minimum(1, cl * 1.12))))}
        for n, V, W, T, F in b.finish(b.bodice()[0]): Q, W, tri, uv, table = lower(V, W, T, F, TRIANGLES[n]); parts.append(Part(n, Q, W, tri, uv, tex[n], CLOTH, .30, table))
    if shoes: V, W, T, F = shoes; Q, W, tri, uv, table = lower(V, W, T, F, 1e9); parts.append(Part("pumps", Q, W, tri, uv, mp.plain_cloth((.024, .020, .020), at("leather")), LEATHER, .4, table))
    # tóc và ria
    lap("áo"); parts.append(wig)
    if len(S) > 1: parts.append(lip_hair(b, *S[1], at("stache")))
    print(name, dict(lap), flush=True)
    return b, parts, scalp


# ---------------------------------------------------------------- tư thế: số đo tính bằng b.k, gốc ở giữa hai khớp hông

def together(r, s, amount=1.0):
    """Khép các ngón đang xoè (tư thế gốc) về song song với ngón giữa, kéo ngón cái vào sát bàn tay."""
    r.solve(); H = r.at("wrist." + s); f = pk.norm(r.at("finger3-1." + s) - H); side = pk.norm(r.at("finger2-1." + s) - r.at("finger5-1." + s)); n = pk.norm(np.cross(f, side)); flat = lambda v: pk.norm(v - n * (v @ n)); mid = flat(r.at("finger3-1." + s, True) - r.at("finger3-1." + s))
    for i in (2, 4, 5): j = f"finger{i}-1.{s}"; r.solve(); d = flat(r.at(j, True) - r.at(j)); a = math.degrees(math.atan2(np.cross(d, mid) @ n, d @ mid)); r.turn_world(j, rot(n, a * amount))
    r.solve(); j = f"finger1-1.{s}"; d = flat(r.at(j, True) - r.at(j)); a = math.degrees(math.atan2(np.cross(d, mid) @ n, d @ mid)); r.turn_world(j, rot(n, a * amount * .55)); r.solve()


def arm(b, s, goal, pole, fingers, palm, bend=(18, 24, 18), thumb=(8, 10, 8)):
    """Đưa cổ tay tới goal, khuỷu về phía pole; trục ngang tính ra phía ngoài thân nên hai tay dùng chung số."""
    r = b.rig; m = np.array((1.0 if s == "L" else -1.0, 1, 1)); r.solve(); hip = (r.at("upperleg01.L") + r.at("upperleg01.R")) / 2; reach(r, ("upperarm01." + s, "lowerarm01." + s, "wrist." + s), hip + np.array(goal) * m * b.k, np.array(pole) * m); aim_hand(r, s, np.array(fingers) * m, np.array(palm) * m); together(r, s); curl(r, s, bend, thumb)


def plant(b, s, x, z, out):
    """Đặt bàn chân phẳng trên sàn, mũi chân xoè ra out độ."""
    r = b.rig; g = 1 if s == "L" else -1; f = "foot." + s; reach(r, ("upperleg01." + s, "lowerleg01." + s, f), np.array((g * x * b.k, r.head[f][1], r.head[f][2] + z * b.k)), (g * .22, 0, 1)); r.turn_world(f, rot(1, g * out) @ r.G[f][0].T); r.solve()


def stand(b, on=1, tilt=3.0, spread=1.0, step=.35, out=9, sink=.05, lean=0, twist=0, sway=.28):
    """Đứng dồn trọng lượng về một chân (on: 1 là chân trái của nhân vật, 0 là đứng nghiêm)."""
    r = b.rig; r.shift = np.array((on * sway * b.k, -sink * b.k, 0)); a = on * tilt; r.turn_world("root", rot(2, a))
    for n, f in (("spine05", .7), ("spine03", .6), ("spine01", .3)): r.turn_world(n, rot(2, -a * f) @ rot(0, lean / 3) @ rot(1, twist / 3))
    for s, g in (("L", 1), ("R", -1)): free = on and g != on; plant(b, s, spread * (1.12 if free else .92), step if free else 0, out + (7 if free else 0))


HANG = dict(goal=(2.02, -.26, .52), pole=(.14, -.1, -1), fingers=(-.05, -1, .20), palm=(-1, 0, -.22), bend=(26, 34, 24), thumb=(12, 16, 12))
EASY = dict(goal=(1.98, -.06, .86), pole=(.22, -.1, -1), fingers=(-.10, -1, .34), palm=(-1, 0, -.30), bend=(30, 40, 28), thumb=(12, 16, 12))
BACK = dict(goal=(.50, 1.05, -1.55), pole=(1, 0, -.5), fingers=(-1, -.35, -.05), palm=(0, -.1, -1), bend=(22, 30, 20))
CLASP_L = dict(goal=(.92, .55, 1.95), pole=(.62, -.2, -1), fingers=(-.93, -.42, .12), palm=(0, .05, -1), bend=(16, 22, 16))
CLASP_R = dict(goal=(.86, .50, 2.12), pole=(.62, -.2, -1), fingers=(-.90, -.42, .02), palm=(0, .05, -1), bend=(24, 34, 22))
HIP = dict(goal=(1.72, 1.55, .55), pole=(1, .05, -.35), fingers=(-.55, -.62, .60), palm=(-1, .1, -.45), bend=(14, 20, 14))
POCKET = dict(goal=(1.62, .42, .55), pole=(.75, -.05, -1), fingers=(-.18, -1, .34), palm=(-1, 0, -.1), bend=(20, 24, 16))


def pose(b, name):
    """Dáng đứng hợp với tính người."""
    look = b.p["look"]; turn = lambda y=0, p=0, t=0: mp.attitude(b, (y, p, t))
    if name == "sugden": stand(b, 0, spread=1.05, out=14); arm(b, "L", **{**HANG, "goal": (2.04, -.34, .30), "bend": (40, 52, 34)}); arm(b, "R", **{**HANG, "goal": (2.04, -.34, .30), "bend": (40, 52, 34)}); turn(p=1)
    elif name == "johnson": stand(b, 1, 2.0, spread=1.05); arm(b, "L", **BACK); arm(b, "R", **{**BACK, "goal": (.30, .82, -1.72)}); turn(t=1)
    elif name == "tressilian": stand(b, 0, lean=7, spread=.9); arm(b, "L", **{**BACK, "goal": (.45, 1.1, -1.5)}); arm(b, "R", **{**BACK, "goal": (.25, .85, -1.68)}); turn(p=-6)
    elif name == "doctor": stand(b, -1, 2.5, lean=5); arm(b, "R", **POCKET); arm(b, "L", **EASY); turn(p=-3, t=2)
    elif name == "harry": stand(b, 1, 4.0, spread=1.1, step=.6, twist=-6); arm(b, "L", **POCKET); arm(b, "R", **{**EASY, "goal": (2.12, -.1, .78)}); turn(p=4, t=3)
    elif name == "stephen": stand(b, -1, 3.0, spread=1.1); arm(b, "L", **POCKET); arm(b, "R", **POCKET); turn(p=1)
    elif name == "alfred": stand(b, 1, 2.0, lean=3); arm(b, "L", **{**CLASP_L, "goal": (.74, -.40, 1.90), "fingers": (-.80, -.62, .10)}); arm(b, "R", **{**CLASP_R, "goal": (.70, -.48, 2.07), "fingers": (-.76, -.66, .02)}); turn(p=-4, t=2)
    elif name == "george": stand(b, 0, spread=1.15, out=16, lean=-3); arm(b, "L", **{**BACK, "goal": (.62, 1.15, -1.75)}); arm(b, "R", **{**BACK, "goal": (.42, .92, -1.92)}); turn(p=5)
    elif name == "david": stand(b, -1, 3.5, lean=3); arm(b, "R", **HANG); arm(b, "L", **POCKET); turn(p=-5, t=4)
    elif name == "horbury": stand(b, 0, spread=.8, out=11, lean=2); arm(b, "L", **{**CLASP_L, "goal": (.92, .95, 1.75)}); arm(b, "R", **{**CLASP_R, "goal": (.86, .90, 1.92)}); turn(t=3)
    elif name == "lydia": stand(b, 1, 2.0, spread=.62, step=.12, sway=.10); arm(b, "L", **{**CLASP_L, "goal": (.92, 1.5, 1.70)}); arm(b, "R", **{**CLASP_R, "goal": (.86, 1.42, 1.88)}); turn(t=-2)
    elif name == "hilda": stand(b, 0, spread=.70); arm(b, "L", **{**CLASP_L, "goal": (.92, 1.0, 2.35)}); arm(b, "R", **{**CLASP_R, "goal": (.86, .94, 2.52)}); turn(t=-1)
    elif name == "magdalene": stand(b, 1, 4.0, spread=.62, step=.30, twist=7, sway=.18); arm(b, "L", **HIP); arm(b, "R", **{**HANG, "goal": (2.02, -.18, .42), "fingers": (.10, -1, .14)}); turn(t=4)
    elif name == "pilar": stand(b, -1, 3.0, spread=.66, step=.18, sway=.16); arm(b, "L", **{**EASY, "goal": (1.86, .2, .95)}); arm(b, "R", **{**HANG, "goal": (1.92, -.1, .42)}); turn(p=3, t=-3)
    else: stand(b); arm(b, "L", **HANG); arm(b, "R", **HANG); turn()


# ---------------------------------------------------------------- gộp, trải ảnh, ghi tệp

def layout(parts):
    """Xếp các mảnh uv vào một ảnh chung. Trả về uv mới của từng góc tam giác."""
    bpy.ops.wm.read_factory_settings(use_empty=True); V = np.concatenate([q.V for q in parts]); base = np.cumsum([0] + [len(q.V) for q in parts]); tri = np.concatenate([q.tris + s for q, s in zip(parts, base)]); uv = np.concatenate([q.uv + (i * 3, 0) for i, q in enumerate(parts)]); me = bpy.data.meshes.new("all"); me.from_pydata(V.tolist(), [], tri.tolist()); lay = me.uv_layers.new(name="UV"); lay.data.foreach_set("uv", uv.astype(np.float32).ravel()); o = bpy.data.objects.new("all", me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT"); out = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", out); out = out.reshape(-1, 3, 2).astype(float); dense = np.concatenate([np.where(q.hands[q.tris].any(1), DENSITY["hands"], np.where(q.limbs[q.tris].all(1), DENSITY["limbs"], q.dense)) if hasattr(q, "hands") else np.full(len(q.tris), q.dense) for q in parts])
    isle = islands(tri, uv); owner = np.concatenate([np.full(len(q.tris), i) for i, q in enumerate(parts)]); twin = {}
    for i in range(isle.max() + 1):
        m = isle == i; q = parts[owner[m][0]]; box = np.round(np.r_[uv[m].min((0, 1)), uv[m].max((0, 1))], 2); c = out[m].reshape(-1, 2); mid = (c.min(0) + c.max(0)) / 2; key = (q.name, *box) if q.kind in (EYE, LEATHER) else (i,); out[m] = (out[m] - mid) * np.median(dense[m]) + (twin.setdefault(key, len(twin)) * 9.0, 0)
    me.uv_layers[0].data.foreach_set("uv", out.astype(np.float32).ravel()); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, scale=True, merge_overlap=True, margin_method="ADD", margin=.003, shape_method="CONCAVE"); bpy.ops.object.mode_set(mode="OBJECT"); out = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", out); return out.reshape(-1, 3, 2).astype(float)


def islands(tri, uv):
    """Số hiệu mảnh uv của từng tam giác."""
    key = {}; ids = np.array([[key.setdefault((int(v), round(float(a[0]), 5), round(float(a[1]), 5)), len(key)) for v, a in zip(t, u)] for t, u in zip(tri, uv)]); root = np.arange(len(key))

    def find(a):
        while root[a] != a: root[a] = root[root[a]]; a = root[a]
        return a
    for a, c, d in ids: r = find(a); root[find(c)] = r; root[find(d)] = r
    return np.unique([find(t[0]) for t in ids], return_inverse=True)[1]


def paint(parts, dst, size, rest):
    """Chép màu từ ảnh của từng mảnh sang ảnh chung. Trả về (ảnh RGBA, vị trí lúc nghỉ của từng điểm, mảnh nào)."""
    N = size * 2; out = np.zeros((N, N, 4), np.float32); where = np.full((N, N), -1, np.int16); pos = np.zeros((N, N, 3), np.float32); at = 0
    for pi, q in enumerate(parts):
        im = Image.open(q.tex).convert("RGBA"); M = mips(im)
        for t, s in zip(q.tris, q.uv):
            d = dst[at] * N; at += 1; d = np.stack((d[:, 0], N - d[:, 1]), 1); lo = np.maximum(np.floor(d.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(d.max(0)).astype(int) + 1, N); X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5); det = (d[1, 0] - d[0, 0]) * (d[2, 1] - d[0, 1]) - (d[2, 0] - d[0, 0]) * (d[1, 1] - d[0, 1])
            if abs(det) < 1e-9 or not X.size: continue
            b1 = ((X - d[0, 0]) * (d[2, 1] - d[0, 1]) - (d[2, 0] - d[0, 0]) * (Y - d[0, 1])) / det; b2 = ((d[1, 0] - d[0, 0]) * (Y - d[0, 1]) - (X - d[0, 0]) * (d[1, 1] - d[0, 1])) / det; b0 = 1 - b1 - b2; m = (b0 > -.02) & (b1 > -.02) & (b2 > -.02)
            if not m.any(): continue
            B = np.stack((b0[m], b1[m], b2[m]), -1); w = B @ s; a = abs(np.cross(s[1] - s[0], s[2] - s[0])) * M[0].shape[0] * M[0].shape[1] / abs(det); L = min(len(M) - 1, max(0, int(round(.5 * math.log2(max(a, 1e-9)))))); I = M[L]; h, wd = I.shape[:2]; x, y = X[m].astype(int), Y[m].astype(int); out[y, x] = bilinear(I, (w[:, 0] % 1.0 if q.uv.max() > 1.01 else w[:, 0]) * wd, (1 - (w[:, 1] % 1.0 if q.uv.max() > 1.01 else w[:, 1])) * h); where[y, x] = pi; pos[y, x] = B @ rest[pi][t]
    return out, pos, where


def drape(parts, out, pos, where):
    """Vẽ nếp vải rủ dọc lên thân áo may thêm, vốn phẳng lì; cùng kiểu nếp với vật liệu của chân dung."""
    for i, q in enumerate(parts):
        if q.name != "bodice": continue
        m = where == i; P = pos[m] * (1.7, .30, 1.7); e = .06; f = lambda dx: value_noise(P + (dx, 0, dx * .6)); n = (f(e) - f(-e)) / (2 * e); out[m, :3] *= np.clip(1 + .16 * n + .10 * (f(0) - .5), .70, 1.22)[:, None]


def value_noise(P, seed=11):
    """Nhiễu mịn 0..1 theo toạ độ ba chiều."""
    G = np.random.default_rng(seed).random((32, 32, 32)); i = np.floor(P).astype(int); t = P - i; t = t * t * (3 - 2 * t); out = 0
    for c in range(8): o = np.array((c & 1, c >> 1 & 1, c >> 2 & 1)); j = (i + o) % 32; out = out + G[j[:, 0], j[:, 1], j[:, 2]] * np.prod(np.where(o, t, 1 - t), 1)
    return out


def brows(b, out, pos, where):
    """In lông mày và viền mi lên da bằng cách chiếu thẳng từ phía trước."""
    c = Cloth("eyebrows/" + b.p["brow"][0]); V = c.fit(b.B); im = np.asarray(Image.open(c.texture()).convert("RGBA"), np.float32) / 255; h, w = im.shape[:2]; F = [f[1] for f in c.F]; tree = BVHTree.FromPolygons(V.tolist(), F); k = b.k; m = (where == 0) & (pos[..., 2] > V[:, 2].min() - .12 * k) & (pos[..., 1] > V[:, 1].min() - .02 * k) & (pos[..., 1] < V[:, 1].max() + .02 * k); ys, xs = np.where(m); color = np.array(b.p["brow"][1]) ** (1 / 2.2)
    for y, x in zip(ys, xs):
        p = pos[y, x]; r = tree.ray_cast((float(p[0]), float(p[1]), float(p[2]) + .30 * k), (0, 0, -1), .5 * k)
        if r[0] is None: continue
        q = F[r[2]]; wt = np.array(interpolate.poly_3d_calc([Vector(V[i]) for i in q], r[0])); u = wt @ c.T[c.F[r[2]][2]]; a = float(bilinear(im[..., 3], np.array([u[0] * w]), np.array([(1 - u[1]) * h]))[0]) * .95; out[y, x, :3] = out[y, x, :3] * (1 - a) + color * a
    # viền mi: vệt sẫm mảnh chạy dọc chân lông mi, tức hàng đỉnh nằm sát nhãn cầu nhất
    c = Cloth("eyelashes/" + ("eyelashes02" if b.p["man"] else "eyelashes03")); V = c.fit(b.B); mid = b.eye * np.stack((np.sign(V[:, 0]), np.ones(len(V)), np.ones(len(V))), 1); gap = np.linalg.norm(V - mid, axis=1) / k; L = []
    for side in (1, -1):
        for up in (True, False):
            m = (np.sign(V[:, 0]) == side) & ((V[:, 1] > b.eye[1]) == up)
            if not m.any(): continue
            lo, hi = gap[m].min(), gap[m].max(); root = m & (gap < lo + .22 * (hi - lo)); E = {(min(i, j), max(i, j)) for f in c.F for i, j in zip(f[1], f[1][1:] + f[1][:1]) if root[i] and root[j]}
            for i, j in E: L += [(*(V[i] * (1 - t) + V[j] * t), 1.0 if up else .4) for t in np.linspace(0, 1, 7)]
    if not L: return
    L = np.array(L); lo, hi = L[:, :3].min(0) - .05 * k, L[:, :3].max(0) + .05 * k; m = (where == 0) & (pos > lo).all(2) & (pos < hi).all(2); P = pos[m]; best = [np.sqrt(((q[:, None] - L[None, :, :3]) ** 2).sum(2)) for q in np.array_split(P, len(P) // 1500 + 1)]; i = np.concatenate([d.argmin(1) for d in best]); d = np.concatenate([d.min(1) for d in best]); size = (.013 if b.p["man"] else .021) * k; a = ((.50 if b.p["man"] else .90) * L[i, 3] * np.exp(-(d / size) ** 2))[:, None]; out[m, :3] = out[m, :3] * (1 - a) + np.array((.10, .075, .065)) * a


def scalp_tone(b, out, pos, where, scalp, mel, red, grey):
    """Nhuộm da đầu gần chân tóc, để mép tóc không bị cắt gắt."""
    C, cover = scalp; m = (where == 0) & (pos[..., 1] > C[1] - .8 * b.k); P = pos[m] - C; r = np.linalg.norm(P, axis=1); uv = polar(P / r[:, None]); s = cover.shape[0]; a = bilinear(soften(cover, 6), np.clip(uv[:, 0], 0, 1) * s, np.clip(uv[:, 1], 0, 1) * s); near = np.clip(1 - (np.abs(r / b.k - b.skull_.radius(P / r[:, None])) - .04) / .08, 0, 1); base = hair_color(mel, red) * (1 - grey) + np.array((.40, .39, .37)) * grey; a = (np.clip(a * 1.1, 0, 1) * near * .85)[:, None]; out[m, :3] = out[m, :3] * (1 - a) + np.clip(base * .8, 0, 1) ** (1 / 2.2) * a


def spread(out, where, steps=7):
    """Thu ảnh về cỡ cuối rồi kéo màu ra ngoài mép mảnh, để không lộ đường nối khi ảnh thu nhỏ."""
    half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4; W = half((where >= 0).astype(np.float32)); A = half(out[..., :3] * (where >= 0)[..., None]) / np.maximum(W, 1e-6)[..., None]; alpha = half(out[..., 3]) / np.maximum(W, 1e-6); have = (W > 0).astype(np.float32)
    for _ in range(steps):
        S = sum(np.roll(A * have[..., None], s, a) for s in (-1, 1) for a in (0, 1)); C = sum(np.roll(have, s, a) for s in (-1, 1) for a in (0, 1)); g = (have == 0) & (C > 0); A[g] = S[g] / C[g][:, None]; have[g] = 1
    return np.dstack((np.where(have[..., None] > 0, A, (.2, .17, .15)), np.where(W > 0, alpha, 0)))


def openness(P, N, tree, reach_=2.6, rays=72):
    """Phần trời thoáng nhìn thấy từ mỗi đỉnh (1 là thoáng hoàn toàn)."""
    rng = np.random.default_rng(4); i = np.arange(rays) + .5; ph = math.pi * (1 + 5 ** .5) * i; z = np.sqrt(1 - i / rays); r = np.sqrt(i / rays); L = np.stack((r * np.cos(ph), r * np.sin(ph), z), 1); out = np.zeros(len(P))
    for j, (p, n) in enumerate(zip(P, N)):
        t = pk.norm(np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))); D = L[:, :1] * t + L[:, 1:2] * np.cross(n, t) + L[:, 2:] * n; o = (p + n * .035).tolist(); s = 0.0
        for d in D.tolist(): h = tree.ray_cast(o, d, reach_); s += 1.0 if h[0] is None else min(1.0, h[3] / reach_) ** .8
        out[j] = s / rays
    return out


def write_glb(path, surfaces):
    """Ghi GLB tối giản: mỗi mặt lưới là (tên, vị trí, pháp tuyến, uv, uv2, màu, chỉ số)."""
    blob, views, acc, prims, mats = b"", [], [], [], []

    def put(a, kind, comp, target_, norm_=False):
        nonlocal blob
        blob += b"\0" * (-len(blob) % 4); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target_)); blob += a.tobytes(); e = dict(bufferView=len(views) - 1, componentType=comp, count=len(a) if kind != "SCALAR" else a.size, type=kind)
        if norm_: e["normalized"] = True
        if kind == "VEC3": e["min"], e["max"] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(e); return len(acc) - 1
    for n, P, N, U, U2, C, I in surfaces:
        f = np.float32; at = dict(POSITION=put(P.astype(f), "VEC3", 5126, 34962), NORMAL=put(N.astype(f), "VEC3", 5126, 34962), TEXCOORD_0=put(U.astype(f), "VEC2", 5126, 34962), TEXCOORD_1=put(U2.astype(f), "VEC2", 5126, 34962), COLOR_0=put((np.clip(C, 0, 1) * 65535 + .5).astype(np.uint16), "VEC4", 5123, 34962, True)); prims.append(dict(attributes=at, indices=put(I.astype(np.uint32).ravel(), "SCALAR", 5125, 34963), material=len(mats))); mats.append(dict(name=n))
    blob += b"\0" * (-len(blob) % 4); js = json.dumps(dict(asset=dict(version="2.0", generator="make_figures.py"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name="Figure")], meshes=[dict(name="figure", primitives=prims)], materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])).encode(); js += b" " * (-len(js) % 4)
    with open(path, "wb") as h: h.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob)


def small_things(b, tmp):
    """Kính và chuỗi hạt, dựng thẳng ở tư thế đã đặt: [(tên, đỉnh, tam giác, màu, chất liệu, theo đầu)]."""
    p = b.p; out = []
    if p.get("glasses"): V, F, _ = mp.spectacle_frame(b, 4, 18); out.append(("rim", V, np.array(corners(F)), (.60, .47, .26), METAL, 1.0))
    if p.get("beads"):
        q = p["beads"]; C = mp.bead_centres(b, q["drop"], q["r"], .035); r = q["r"] * b.k; U = np.array([(0, 1, 0)] + [(.87 * math.cos(a), .5 * h, .87 * math.sin(a)) for h in (1, -1) for a in np.linspace(0, 2 * math.pi, 7)[:-1]] + [(0, -1, 0)]); F = [(0, 1 + (i + 1) % 6, 1 + i) for i in range(6)] + [x for i in range(6) for x in ((1 + i, 1 + (i + 1) % 6, 7 + (i + 1) % 6), (1 + i, 7 + (i + 1) % 6, 7 + i))] + [(13, 7 + i, 7 + (i + 1) % 6) for i in range(6)]; out.append(("beads", (U[None] * r + C[:, None]).reshape(-1, 3), np.concatenate([np.array(F) + 14 * i for i in range(len(C))]), q.get("color", (.80, .76, .68)), LEATHER, 0.0))
    return out


def build(name, tmp, out, look=False):
    lap = Clock()
    st.reset(); b, parts, scalp = gather(name, tmp); r = b.rig; order = r.order; lap("dựng")
    # màu trên lưới nghỉ; tư thế chỉ đổi vị trí đỉnh
    dst = layout(parts); lap("xếp"); img, pos, where = paint(parts, dst, ATLAS, [q.V for q in parts]); lap("chép màu"); drape(parts, img, pos, where); brows(b, img, pos, where); lap("mày mi"); kind, kw, mel, red, grey = b.p["hair"]; scalp_tone(b, img, pos, where, scalp, mel, red, grey); mask = img[..., 3].copy(); 
    # điểm hở ngoài mảnh tóc phải trong suốt, còn trên người thì đặc
    solid = np.isin(where, [i for i, q in enumerate(parts) if q.kind != HAIR]); img[..., 3] = np.where(solid, 1, np.where(where >= 0, mask, 0)); im = Image.fromarray((np.clip(spread(img, where), 0, 1) * 255 + .5).astype(np.uint8)); lap("da đầu"); things = []
    pose(b, name); r.solve(); lead = np.zeros(len(order)); chest = np.zeros(len(order))
    for i, n in enumerate(order):
        a = n; up = []
        while a: up.append(a); a = r.parent[a]
        lead[i] = 1.0 if "head" in up else .72 if "neck03" in up else .45 if "neck02" in up else .20 if "neck01" in up else 0; chest[i] = 1.0 if n in ("spine01", "spine02", "breast.L", "breast.R") else .7 if n.startswith(("clavicle", "shoulder", "upperarm")) else .35 if n in ("spine03",) or n.startswith("lowerarm") else 0
    posed, normals = [], []
    skirts = {c.name for c, _ in b.clothes} if name in HEM else set()
    for q in parts:
        P = r.skin(q.V, q.W); P = clear_legs(b, P) if q.name in skirts else P; N = np.zeros_like(P); t = P[q.tris]; f = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); [np.add.at(N, q.tris[:, i], f) for i in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); posed.append(P); normals.append(N)
    if skirts: q = {x.name: (x, P) for x, P in zip(parts, posed)}; (cloth, V), (leg, P) = q[next(iter(skirts & set(q)))], q["skin"]; print(name, "da lòi qua váy", *poking(b, P, leg.tris, V, cloth.tris), flush=True)
    for n, V, F, color, kind_, w in small_things(b, tmp):      # kính, hạt: màu phẳng, lấy một điểm riêng trên ảnh
        N = np.zeros_like(V); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(N, F[:, i], f) for i in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); things.append((n, V, N, F, color, kind_, w))
    allV = np.concatenate(posed); base = np.cumsum([0] + [len(P) for P in posed]); tree = BVHTree.FromPolygons(allV.tolist(), np.concatenate([q.tris + s for q, s in zip(parts, base) if q.kind != EYE]).tolist()); surf = {"body": [], "hair": []}; at = 0; px = np.asarray(im).copy(); spare = np.argwhere(np.asarray(im.resize((ATLAS // 8, ATLAS // 8), Image.BOX))[..., 3] == 0)
    for q, P, N in zip(parts, posed, normals):
        ao = openness(P, N, tree); lead_ = q.W @ lead; ch = q.W @ chest; blink = np.zeros((len(P), 2)); n = len(q.tris); uv = dst[at:at + n]; at += n
        if q.name == "skin": R = r.G["head"][0]; d = (q.blink @ R.T); blink = np.stack((-d[:, 1], d[:, 2]), 1) * SCALE
        if q.kind == EYE: blink[:, 0] = q.side; ao = np.maximum(ao, .55)
        surf["hair" if q.kind == HAIR else "body"].append((P, N, q.tris, uv, blink, np.stack((lead_, ch, ao, np.full(len(P), q.kind / 8)), 1)))
    for i, (n, V, N, F, color, kind_, w) in enumerate(things):
        y, x = spare[len(spare) // 2 + i * 3] * 8; px[y:y + 8, x:x + 8] = (*(np.array(color) ** (1 / 2.2) * 255).astype(np.uint8), 255); uv = np.tile(((x + 4) / ATLAS, 1 - (y + 4) / ATLAS), (len(F), 3, 1)); surf["body"].append((V, N, F, uv, np.zeros((len(V), 2)), np.stack((np.full(len(V), w), np.full(len(V), 1 - w), np.full(len(V), .9), np.full(len(V), kind_ / 8)), 1)))
    im = Image.fromarray(px); files = []; lap("bóng")
    for n, L in surf.items():
        Pn, Nn, Un, Bn, Cn, In = [], [], [], [], [], []; c = 0
        for P, N, F, uv, bl, col in L:
            key = {}; idx = np.zeros_like(F)
            for i, (f, u) in enumerate(zip(F, uv)):
                for j in range(3): kk = (int(f[j]), round(float(u[j, 0]), 6), round(float(u[j, 1]), 6)); idx[i, j] = key.setdefault(kk, len(key))
            v = np.array([kk[0] for kk in key]); Pn.append(P[v] * SCALE); Nn.append(N[v]); Un.append(np.array([(kk[1], 1 - kk[2]) for kk in key])); Bn.append(bl[v]); Cn.append(col[v]); In.append(idx + c); c += len(v)
        files.append((n, *(np.concatenate(x) for x in (Pn, Nn, Un, Bn, Cn, In))))
    write_glb(os.path.join(out, name + ".glb"), files); im.save(os.path.join(out, name + ".webp"), quality=92, method=6, exact=True)
    r4 = lambda p: [round(float(x) * SCALE, 4) for x in p]; eyes = [r.at("eye.L"), r.at("eye.R")]; json.dump(dict(neck=r4(r.at("neck01")), eyes=[r4(e) for e in eyes], face=r4((eyes[0] + eyes[1]) / 2 - (0, .25 * b.k, 0)), feet=[r4((r.at("foot." + s) + r.at("toe3-1." + s)) / 2 * (1, 0, 1)) for s in "LR"], height=round(float(allV[:, 1].max()) * SCALE, 3)), open(os.path.join(out, name + ".json"), "w"))
    print(name, "tam giác", {n: len(f[-1]) for n, f in zip(surf, files)}, "đỉnh", sum(len(f[1]) for f in files), {q.name: len(q.tris) for q in parts}, "ảnh dùng", round(float((where >= 0).mean()), 2), "giây", dict(lap), flush=True)
    if look: preview(name, files, im, tmp, float(allV[:, 1].max()) * SCALE)


def preview(name, files, im, tmp, h):
    """Chụp thử bằng Cycles: trước, chéo, sau và cận mặt."""
    sc = st.reset(); im.save(os.path.join(tmp, name + "_atlas.png")); m = st.Nodes("a"); t = m.image(os.path.join(tmp, name + "_atlas.png")); m.link(t.outputs[0], m.p, "Base Color"); m.link(t.outputs[1], m.p, "Alpha"); m.p.inputs["Roughness"].default_value = .65; vc = m.add("ShaderNodeVertexColor"); vc.layer_name = "ao"
    for n, P, N, U, U2, C, I in files:
        me = bpy.data.meshes.new(n); me.from_pydata(st.turn(P).tolist(), [], I.tolist()); me.uv_layers.new(name="UV").data.foreach_set("uv", np.stack((U[I.ravel(), 0], 1 - U[I.ravel(), 1]), 1).astype(np.float32).ravel()); me.shade_smooth(); me.normals_split_custom_set_from_vertices(st.turn(N).tolist()); me.materials.append(m.m); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36; st.lights(h - .4, 1.8); shots = []
    for i, (a, d, y, size) in enumerate(((0, 3.45, h * .5, (340, 700)), (48, 3.45, h * .5, (340, 700)), (180, 3.45, h * .5, (340, 700)), (14, 1.0, h - .16, (560, 700)))): q = math.radians(a); st.aim(cam, (math.sin(q) * d, -math.cos(q) * d, y + .04), (0, 0, y)); f = os.path.join(tmp, f"{name}_v{i}.png"); st.shoot(f, size, 5, transparent=False); shots.append(Image.open(f).convert("RGB"))
    W = Image.new("RGB", (sum(s.width for s in shots), 700)); x = 0
    for s in shots: W.paste(s, (x, 0)); x += s.width
    W.save(os.path.join(tmp, name + "_look.png"))


if __name__ == "__main__":
    pk.ROOT, tmp, out = sys.argv[1:4]; who = [a for a in sys.argv[4:] if a != "xem"]; os.makedirs(tmp, exist_ok=True); os.makedirs(out, exist_ok=True)
    for n in who: build(n, tmp, out, "xem" in sys.argv)
