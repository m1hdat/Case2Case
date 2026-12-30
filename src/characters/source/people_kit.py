"""Dựng người từ lưới gốc MakeHuman (tài nguyên CC0): dáng, nét mặt, quần áo, tóc và tư thế.

Dữ liệu MakeHuman không nằm trong repo. Cách tải: xem src/CREDITS.md.
Đơn vị trong tệp gốc là 10 cm; mọi hàm ở đây trả về mét, y hướng lên, mặt nhìn về +z, gót chân ở y = 0.
"""
import json, math, os, re
import numpy as np

ROOT = ""        # thư mục dữ liệu, make_people.py gán trước khi dùng
SCALE = .1
_cache = {}


def norm(v):
    v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)


def read_obj(path):
    """Trả về đỉnh, uv, và các mặt [(nhóm, chỉ số đỉnh, chỉ số uv)]."""
    if path in _cache: return _cache[path]
    V, T, F, g = [], [], [], ""
    for line in open(path, encoding="utf-8", errors="replace"):
        p = line.split()
        if not p: continue
        if p[0] == "v": V.append([float(a) for a in p[1:4]])
        elif p[0] == "vt": T.append([float(a) for a in p[1:3]])
        elif p[0] == "g": g = p[1] if len(p) > 1 else ""
        elif p[0] == "f":
            q = [a.split("/") for a in p[1:]]; F.append((g, [int(a[0]) - 1 for a in q], [int(a[1]) - 1 if len(a) > 1 and a[1] else 0 for a in q]))
    _cache[path] = np.array(V), np.array(T) if T else np.zeros((1, 2)), F; return _cache[path]


def read_target(path):
    if path not in _cache:
        d = np.array([[float(x) for x in l.split()[:4]] for l in open(path, encoding="utf-8", errors="replace") if l.strip() and l[0] not in "#\""]).reshape(-1, 4)
        _cache[path] = d[:, 0].astype(int), d[:, 1:]
    return _cache[path]


def target(V, name, k):
    """Cộng một biến dạng; tên dạng 'nose/nose-hump-incr', hai bên mắt và má thì bỏ tiền tố l-/r-."""
    if abs(k) < 1e-4: return
    d, b = name.split("/", 1) if "/" in name else ("", name); base = os.path.join(ROOT, "mh", "targets", d)
    for f in ([b] if os.path.exists(os.path.join(base, b + ".target")) else ["l-" + b, "r-" + b]):
        i, v = read_target(os.path.join(base, f + ".target")); V[i] += v * k


def face_unit(name):
    """Biến dạng nét mặt (kiểu ARKit): nháy mắt, cười, cau mày..."""
    return read_target(os.path.join(ROOT, "a", "face", "targets", "faceunits", name + ".target"))


def macro(V, gender, age, muscle=.5, weight=.5, height=.5, ideal=.5, race=None):
    """Dáng tổng thể. gender: 0 nữ, 1 nam. age tính bằng năm (25 đến 90)."""
    old = min(max((age - 25) / 65, 0), 1); A = {"young": 1 - old, "old": old}; G = {"female": 1 - gender, "male": gender}
    tri = lambda k, a, b, c: {a: max(0, 1 - 2 * k), c: max(0, 2 * k - 1), b: 1 - abs(2 * k - 1)}
    M, W = tri(muscle, "minmuscle", "averagemuscle", "maxmuscle"), tri(weight, "minweight", "averageweight", "maxweight"); H = {"minheight": max(0, 1 - 2 * height), "maxheight": max(0, 2 * height - 1)}
    for g, kg in G.items():
        for a, ka in A.items():
            for r, kr in (race or {"caucasian": 1}).items(): target(V, f"macrodetails/{r}-{g}-{a}", kg * ka * kr)
            for m, km in M.items():
                for w, kw in W.items():
                    k = kg * ka * km * kw; target(V, f"macrodetails/universal-{g}-{a}-{m}-{w}", k)
                    for h, kh in H.items(): target(V, f"macrodetails/height/{g}-{a}-{m}-{w}-{h}", k * kh)
            if ideal > .5: target(V, f"macrodetails/proportions/{g}-{a}-averagemuscle-averageweight-idealproportions", kg * ka * (2 * ideal - 1))


def base_vertices(): return read_obj(os.path.join(ROOT, "mh", "3dobjs", "base.obj"))[0].copy()


class Cloth:
    """Quần áo, tóc, mắt... bám theo da qua tệp .mhclo."""

    def __init__(self, folder):
        self.folder = os.path.join(ROOT, "a", *folder.split("/")); f = next(x for x in sorted(os.listdir(self.folder)) if x.endswith(".mhclo")); self.name = folder.split("/")[-1]
        self.scale, refs, dels, mode = [None] * 3, [], [], None; self.obj = self.mat = None
        for line in open(os.path.join(self.folder, f), encoding="utf-8", errors="replace"):
            p = line.split()
            if not p or p[0].startswith("#"): continue
            if p[0] == "obj_file": self.obj = p[1]
            elif p[0] == "material": self.mat = p[1]
            elif p[0] in ("x_scale", "y_scale", "z_scale"): self.scale["xyz".index(p[0][0])] = int(p[1]), int(p[2]), float(p[3])
            elif p[0] == "verts": mode = "verts"
            elif p[0] == "delete_verts": mode = "delete"
            elif p[0] in ("weights", "tags") or p[0][0].isalpha(): mode = None if mode != "verts" or not p[0][0].isdigit() else mode
            elif mode == "verts":
                if len(p) == 1: refs.append((int(p[0]), 0, 0, 1, 0, 0, 0, 0, 0))
                elif len(p) >= 6: refs.append((int(p[0]), int(p[1]), int(p[2]), float(p[3]), float(p[4]), float(p[5]), *([float(x) for x in p[6:9]] if len(p) >= 9 else (0, 0, 0))))
            elif mode == "delete":
                q = " ".join(p).replace(" - ", "-").replace("- ", "-").replace(" -", "-")
                for t in q.split():
                    m = re.match(r"^(\d+)-(\d+)$", t); dels += range(int(m[1]), int(m[2]) + 1) if m else [int(t)]
        R = np.array(refs, float); self.idx, self.w, self.off = R[:, :3].astype(int), R[:, 3:6], R[:, 6:9]; self.deleted = np.array(sorted(set(dels)), int)
        self.V0, self.T, self.F = read_obj(os.path.join(self.folder, self.obj)); assert len(self.V0) == len(self.idx), (folder, len(self.V0), len(self.idx))

    def fit(self, B):
        """Vị trí các đỉnh theo thân B."""
        s = np.array([1.0 if c is None else abs(B[c[0], k] - B[c[1], k]) / c[2] for k, c in enumerate(self.scale)])
        return (B[self.idx] * self.w[..., None]).sum(1) + self.off * s

    def weights(self, W): return (W[self.idx] * self.w[..., None]).sum(1)

    def texture(self, key="diffuseTexture"):
        for n in ([self.mat] if self.mat else []) + sorted(x for x in os.listdir(self.folder) if x.endswith(".mhmat")):
            q = os.path.join(self.folder, n)
            if not os.path.exists(q): continue
            for line in open(q, encoding="utf-8", errors="replace"):
                p = line.split(None, 1)
                if len(p) == 2 and p[0] == key: t = os.path.join(self.folder, os.path.basename(p[1].strip())); return t if os.path.exists(t) else None
        return None


class Rig:
    """Bộ xương mặc định của MakeHuman; góc xoay viết theo trục thế giới lúc đứng nghỉ, tính từ xương cha."""

    def __init__(self, B):
        r = json.load(open(os.path.join(ROOT, "mh", "rigs", "default.mhskel"), encoding="utf-8")); J = r["joints"]; self.parent = {k: b["parent"] for k, b in r["bones"].items()}
        at = lambda n: B[J[n]].mean(0)
        self.head = {k: at(b["head"]) for k, b in r["bones"].items()}; self.tail = {k: at(b["tail"]) for k, b in r["bones"].items()}
        self.order = []; left = dict(self.parent)
        while left:
            for k in [k for k, p in left.items() if p is None or p not in left]: self.order.append(k); del left[k]
        self.R = {k: np.eye(3) for k in self.order}; self.shift = np.zeros(3)

    def weights(self, n):
        w = json.load(open(os.path.join(ROOT, "mh", "rigs", "default_weights.mhw"), encoding="utf-8"))["weights"]; W = np.zeros((n, len(self.order)))
        for k, L in w.items():
            if k in self.order and len(L): L = np.array(L); W[L[:, 0].astype(int), self.order.index(k)] += L[:, 1]
        s = W.sum(1, keepdims=True); lone = s[:, 0] < 1e-6; W[lone, self.order.index("root")] = 1; return W / np.where(s < 1e-6, 1, s)

    def solve(self):
        G = {}
        for k in self.order:
            p = self.parent[k]
            if p is None: G[k] = self.R[k], self.head[k] + self.shift
            else: Rp, tp = G[p]; G[k] = Rp @ self.R[k], tp + Rp @ (self.head[k] - self.head[p])
        self.G = G; return G

    def at(self, k, tail=False):
        R, t = self.G[k]; return t + (R @ (self.tail[k] - self.head[k]) if tail else 0)

    def skin(self, V, W):
        G = self.solve(); M = np.stack([G[k][0] for k in self.order]); T = np.stack([G[k][1] - G[k][0] @ self.head[k] for k in self.order])
        return np.einsum("vb,bij,vj->vi", W, M, V, optimize=True) + W @ T

    def turn_world(self, k, Q):
        """Xoay xương k (và mọi xương con) thêm Q theo trục thế giới hiện tại."""
        self.solve(); p = self.parent[k]; Rp = self.G[p][0] if p else np.eye(3); self.R[k] = Rp.T @ Q @ Rp @ self.R[k]

    def bvh(self, path, skip=()):
        """Đặt tư thế từ khung hình đầu của một tệp BVH (z hướng lên)."""
        L = open(path, encoding="utf-8", errors="replace").read().split("\n"); names, chans = [], []
        for l in L:
            p = l.split()
            if p and p[0] in ("ROOT", "JOINT"): names.append(p[1])
            elif p and p[0] == "CHANNELS": chans.append(p[2:])
            elif p and p[0] == "MOTION": break
        i = next(k for k, l in enumerate(L) if l.startswith("Frame Time")); D = [float(x) for x in L[i + 1].split()]; C = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0.0))); at = 0
        for n, ch in zip(names, chans):
            R = np.eye(3)
            for c, v in zip(ch, D[at:at + len(ch)]):
                if c.endswith("rotation"): R = R @ rot("xyz".index(c[0].lower()), v)
            at += len(ch)
            if n in self.R and n not in skip: self.R[n] = C @ R @ C.T


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if isinstance(axis, int): return np.array((((1, 0, 0), (0, c, -s), (0, s, c)), ((c, 0, s), (0, 1, 0), (-s, 0, c)), ((c, -s, 0), (s, c, 0), (0, 0, 1)))[axis], float)
    x, y, z = norm(axis); K = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0))); return np.eye(3) + s * K + (1 - c) * K @ K


def between(a, b):
    """Phép xoay ngắn nhất đưa hướng a về hướng b."""
    a, b = norm(a), norm(b); v = np.cross(a, b); c = a @ b
    if c < -.99999: return rot(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0)), 180)
    K = np.array(((0, -v[2], v[1]), (v[2], 0, -v[0]), (-v[1], v[0], 0))); return np.eye(3) + K + K @ K / (1 + c)


def reach(rig, chain, goal, pole):
    """Hai khúc xương (tay hoặc chân) với tới điểm goal, khuỷu gập về phía pole. chain: (xương trên, xương dưới, xương cuối)."""
    a, b, c = chain; rig.solve(); S, E, W = rig.at(a), rig.at(b), rig.at(c); l1, l2 = np.linalg.norm(E - S), np.linalg.norm(W - E); d = np.asarray(goal, float) - S; L = min(np.linalg.norm(d), (l1 + l2) * .999); d = norm(d)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - x * x, 0)); p = np.asarray(pole, float); p = norm(p - d * (p @ d)); E2 = S + d * x + p * h
    rig.turn_world(a, between(E - S, E2 - S)); rig.solve(); E, W = rig.at(b), rig.at(c); rig.turn_world(b, between(W - E, S + d * L - E)); rig.solve()


def aim_hand(rig, side, fingers, palm, soft=.5):
    """Hướng bàn tay: fingers là hướng ngón, palm là hướng lòng bàn tay. Phần xoay cổ tay chia bớt cho cẳng tay."""
    w = "wrist." + side; rig.solve(); H = rig.at(w); mid, idx, pin = rig.at("finger3-1." + side), rig.at("finger2-1." + side), rig.at("finger5-1." + side)
    f0 = norm(mid - H); s0 = norm(idx - pin); n0 = norm(np.cross(f0, s0)) * (1 if side == "R" else -1); s0 = np.cross(n0, f0); A = np.column_stack((f0, n0, np.cross(f0, n0)))
    f1 = norm(fingers); n1 = np.asarray(palm, float); n1 = norm(n1 - f1 * (n1 @ f1)); Q = np.column_stack((f1, n1, np.cross(f1, n1))) @ A.T
    ax = norm(rig.at(w) - rig.at("lowerarm01." + side)); u = np.array((Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1])) / 2; tw = 2 * math.degrees(math.atan2(u @ ax / max(1e-9, 2 * math.sqrt(max(0, 1 + np.trace(Q)) / 4)) * 1, math.sqrt(max(0, 1 + np.trace(Q)) / 4)))
    for k in ("lowerarm02." + side,): rig.turn_world(k, rot(ax, tw * soft))
    rig.solve(); H = rig.at(w); f0 = norm(rig.at("finger3-1." + side) - H); s0 = norm(rig.at("finger2-1." + side) - rig.at("finger5-1." + side)); n0 = norm(np.cross(f0, s0)) * (1 if side == "R" else -1); A = np.column_stack((f0, n0, np.cross(f0, n0)))
    rig.turn_world(w, np.column_stack((f1, n1, np.cross(f1, n1))) @ A.T); rig.solve()


def curl(rig, side, bend=(18, 24, 18), thumb=(8, 10, 8), spread=0):
    """Co các ngón tay về phía lòng bàn tay."""
    rig.solve(); H = rig.at("wrist." + side)
    for k in range(1, 6):
        for j in range(1, 4):
            b = f"finger{k}-{j}.{side}"; rig.solve(); d = norm(rig.at(b, True) - rig.at(b)); s = norm(rig.at("finger2-1." + side) - rig.at("finger5-1." + side)); f = norm(rig.at("finger3-1." + side) - H); n = norm(np.cross(f, s)) * (1 if side == "R" else -1)
            ax = np.cross(d, n) if k > 1 else np.cross(d, norm(n * .6 - s * .8)); rig.turn_world(b, rot(ax, (bend if k > 1 else thumb)[j - 1] * (1 + .1 * (k - 3) * (k > 1))))


def smooth_normals(V, F):
    """Pháp tuyến đỉnh, mặt nặng theo diện tích."""
    N = np.zeros_like(V)
    for q in F:
        p = V[q]; n = np.cross(p[1] - p[0], p[2] - p[0]) if len(q) == 3 else np.cross(p[2] - p[0], p[3] - p[1])
        N[q] += n
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
