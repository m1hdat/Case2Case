"""Dò tầm nhìn trong nhà bằng tia: từ mọi chỗ đứng được, khu nào thấy khu nào khi cửa mở, và có chỗ nào tường hở không.
build_manor.py ghi kết quả vào points.json; build_scene.py dựa vào đó để game chỉ vẽ những khu có thể nhìn thấy."""
import math
import numpy as np
import bpy      # nạp trước thì mới có mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import manor_kit as kit

EYE, FEET, STEP, BODY = 1.62, .8, .25, .27     # cao mắt, cao điểm xét khu (như Mansion.probe_height), ô lưới, nửa bề ngang người


def _surfaces(outer_doors):
    """Mọi mặt đứng yên trong nhà. Cửa thông phòng bỏ ra ngoài (coi như đang mở), cửa ra ngoài trời thì giữ lại."""
    V, T, Z, n = [], [], [], 0; zones = list(kit.bounds); kept = {"door_" + d["name"]: d["a"] for d in kit.doors if d["name"] in outer_doors}
    for (z, _), d in kit.verts.items():
        if z.startswith("door_"): z = kept.get(z.rsplit("_", 1)[0])
        if z not in kit.bounds: continue
        P = np.vstack(d["P"]); V.append(P); quads = np.array([f for f in d["F"] if len(f) == 4], int).reshape(-1, 4); tris = np.array([f for f in d["F"] if len(f) == 3], int).reshape(-1, 3)
        t = np.vstack([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]], tris]) + n; T.append(t); Z.append(np.full(len(t), zones.index(z))); n += len(P)
    for _, p, _, _, _, _, z in kit.quads:
        if z in kit.bounds: V.append(np.asarray(p, float)); T.append(np.array([[n, n + 1, n + 2], [n, n + 2, n + 3]])); Z.append(np.full(2, zones.index(z))); n += 4
    V, T, Z = np.vstack(V), np.vstack(T), np.concatenate(Z); area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); keep = area > 1e-7
    return zones, V, T[keep], Z[keep], area[keep]


def _standing(level, seeds, blocked):
    """Các ô đứng được trên một tầng: lan dần từ các điểm xuất phát, né khối va chạm của tường và đồ đạc."""
    B = np.array([b for l in kit.bounds.values() for b in l]); xs, zs = np.arange(B[:, 0].min(), B[:, 1].max(), STEP), np.arange(B[:, 4].min(), B[:, 5].max(), STEP); X, Z = np.meshgrid(xs, zs, indexing="ij"); free = np.ones(X.shape, bool)
    for x0, x1, y0, y1, z0, z1 in blocked:
        if y0 < level + 1 < y1: free &= ~((X > x0) & (X < x1) & (Z > z0) & (Z < z1))
    for s in kit.solids:
        c, R, h = np.array(s["c"]), np.array(s["R"]).reshape(3, 3), np.array(s["s"]) / 2; reach = np.linalg.norm(h) + BODY
        if abs(c[1] - level - 1) > reach + 1: continue
        for y in (.4, 1.0, 1.55):
            q = np.stack([X - c[0], np.full(X.shape, level + y - c[1]), Z - c[2]], -1) @ R; free &= ~((np.abs(q) - h) < (BODY, .02, BODY)).all(-1)
    reach = np.zeros(X.shape, bool)
    for x, z in seeds: reach[int(round((x - xs[0]) / STEP)), int(round((z - zs[0]) / STEP))] = True
    reach &= free; assert reach.any(), "điểm xuất phát bị chặn"
    while True:
        new = reach.copy(); new[1:] |= reach[:-1]; new[:-1] |= reach[1:]; new[:, 1:] |= reach[:, :-1]; new[:, :-1] |= reach[:, 1:]; new &= free
        if (new == reach).all(): break
        reach = new
    return [(float(x), level, float(z)) for x, z in zip(X[reach], Z[reach])]


def _zone_of(p):
    """Khu của một chỗ đứng, tính y như Mansion.zone_at."""
    q = np.array(p) + (0, FEET, 0); return min((float(np.linalg.norm(q - np.clip(q, (b[0], b[2], b[4]), (b[1], b[3], b[5])))), z) for z, l in kit.bounds.items() for b in l)[1]


def look(seeds, slopes, links, blocked=(), outer_doors=(), sphere=160, aimed=70, depth=3, thin=2):
    """Trả về {khu: các khu thấy được từ đó}. seeds: {cao độ sàn: điểm xuất phát}; slopes: cầu thang (chân, đỉnh); links: các cặp khu thông nhau.
    In ra chỗ tia lọt ra ngoài (tường hở) và khu nào không tới được."""
    zones, V, T, Z, area = _surfaces(outer_doors); tree = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True); rng = np.random.default_rng(12); near = {z: set() for z in zones}
    for a, b in links:
        if a in near and b in near: near[a].add(b); near[b].add(a)
    spots = {z: [] for z in zones}
    for level, s in seeds.items():
        for p in _standing(level, s, blocked): spots[_zone_of(p)].append(p)
    for a, b in slopes:
        for t in np.linspace(.04, .96, 14): p = tuple(np.array(a) + t * (np.array(b) - a)); spots[_zone_of(p)].append(p)
    lost = [z for z in zones if not spots[z]]; print("chỗ đứng", sum(map(len, spots.values())), "| khu không tới được:", lost or "không có")
    targets = {}
    for i, z in enumerate(zones): own = np.flatnonzero(Z == i); pick = rng.choice(own, 4000, p=area[own] / area[own].sum()); r = np.sqrt(rng.random((4000, 1))); w = rng.random((4000, 1)); A = V[T[pick]]; targets[z] = (1 - r) * A[:, 0] + r * (1 - w) * A[:, 1] + r * w * A[:, 2]
    seen, holes = {z: {z} for z in zones}, {}; k = np.arange(sphere) + .5; phi, th = np.arccos(1 - 2 * k / sphere), math.pi * (3 - 5 ** .5) * k; ball = np.column_stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)])
    for z, P in spots.items():
        wide = edge = {z}
        for _ in range(depth): edge = {n for e in edge for n in near[e]} - wide; wide = wide | edge
        doors = [q for q in P if _zone_edge(q, z)]; P = P[::thin] + doors
        for p in P:
            eye = np.array(p) + (0, EYE, 0); o = Vector(eye); a = rng.uniform(0, 6.283); c, s = math.cos(a), math.sin(a)
            for d in ball @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]):
                _, _, i, _ = tree.ray_cast(o, Vector(d))
                if i is None: holes.setdefault(z, []).append((eye.round(2).tolist(), d.round(2).tolist()))
                else: seen[z].add(zones[Z[i]])
            for w in wide - seen[z]:
                for t in targets[w][rng.integers(0, 4000, aimed)]:
                    d = t - eye; l = float(np.linalg.norm(d)); _, _, i, far = tree.ray_cast(o, Vector(d / l))
                    if i is not None and (zones[Z[i]] == w or far > l - .02): seen[z].add(w); break
    for z, l in holes.items(): print("TƯỜNG HỞ ở khu", z, len(l), "tia, ví dụ (mắt, hướng):", l[:3])
    return {z: sorted(s) for z, s in seen.items()}


def _zone_edge(p, z):
    """True khi chỗ đứng nằm ở rìa hoặc ngoài hộp bao của khu, tức là trong khung cửa."""
    return not any(b[0] + .3 < p[0] < b[1] - .3 and b[4] + .3 < p[2] < b[5] - .3 for b in kit.bounds[z])
