"""Vá những mảnh bị nướng đen kịt dù nằm chỗ thoáng (điểm đo sáng ở mút mảnh rơi vào góc tường nên bằng 0).
Mảnh nào đen mà Poirot nhìn thấy được, phía trước lại trống trải, thì lấy lại ánh sáng từ các đỉnh sáng quanh đó, cùng hướng nhìn.
Chạy sau build_manor.py bằng Python có bpy: python lift_dark.py <manor.glb> <gorston_hall.tscn> [tệp ra]. Không có tệp ra thì chỉ đếm."""
import json, re, struct, sys, time
import numpy as np
import bpy  # noqa: F401  (phải nạp trước mathutils)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

DARK, LIT = .055, .09            # ngưỡng giá trị đã nén căn bậc hai như trong tệp
AREA = .0025                     # bỏ qua mảnh nhỏ hơn (m2)
CLEAR, OPEN = .30, .45           # tia đi được quá CLEAR mét là thoáng; mảnh cần tỉ lệ tia thoáng ít nhất OPEN
EYE, GRID, SIGHT = 1.6, .8, 7.0  # mắt Poirot cao bao nhiêu, thử đứng cách nhau bao nhiêu, nhìn xa bao nhiêu (m)
REACH, KEEP = 1.0, .85           # tìm đỉnh sáng trong bán kính này; giữ lại chừng này độ sáng vì góc vẫn tối hơn
KIND = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; SIZE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read(path):
    raw = open(path, "rb").read(); n = struct.unpack("<I", raw[12:16])[0]; return raw, json.loads(raw[20:20 + n]), bytearray(raw[28 + n:]), 28 + n


def view(doc, data, i):
    """Mảng numpy nhìn thẳng vào phần nhị phân, sửa là sửa vào tệp."""
    a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; t = KIND[a["componentType"]]; k = SIZE[a["type"]]; assert "byteStride" not in v or v["byteStride"] == k * np.dtype(t).itemsize
    return np.frombuffer(data, t, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)


def rays(n, k=18):
    """k hướng rải đều nửa cầu quanh pháp tuyến n, dày hơn về phía n."""
    i = np.arange(k) + .5; r = np.sqrt(i / k * .92); a = i * 2.399963; x = np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)); x /= np.linalg.norm(x); y = np.cross(n, x); return r[:, None] * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) + np.sqrt(1 - r * r)[:, None] * n


def standing(scene):
    """Mắt Poirot tại các điểm rải đều trong từng khu trong nhà, đọc hộp bao của khu trong cảnh."""
    box = re.search(r"zone_boxes = [^{]*\{(.*?)\}", open(scene, encoding="utf-8").read(), re.S)[1]; E = []
    for nums, name in re.findall(r'AABB\(([^)]*)\): &"(\w+)"', box):
        x, y, z, w, _, d = map(float, nums.split(","))
        if name != "garden": E += [(a, y + EYE, b) for a in np.arange(x + .35, x + w - .3, GRID) for b in np.arange(z + .35, z + d - .3, GRID)]
    return np.array(E)


def main(path, scene, out=None):
    t0 = time.time(); raw, doc, data, head = read(path); parts = []; allP, allT = [], []; at = 0
    for node in doc["nodes"]:
        if "mesh" not in node or node.get("name", "").endswith("__V_contact"): continue     # tấm hứng bóng vốn phải đen
        for p in doc["meshes"][node["mesh"]]["primitives"]:
            P = view(doc, data, p["attributes"]["POSITION"]) + np.array(node.get("translation", (0, 0, 0)), np.float32); T = view(doc, data, p["indices"]).astype(int).reshape(-1, 3); allP.append(P); allT.append(T + at); at += len(P)
            if "COLOR_0" in p["attributes"] and "__V_" in node.get("name", ""): parts.append((node["name"], P, view(doc, data, p["attributes"]["NORMAL"]), view(doc, data, p["attributes"]["COLOR_0"]), T))
    tree = BVHTree.FromPolygons(np.concatenate(allP).tolist(), np.concatenate(allT).tolist()); full = 65535 if parts[0][3].dtype == np.uint16 else 255 if parts[0][3].dtype == np.uint8 else 1.0; src = [(P, N, C[:, :3].astype(np.float32) / full) for _, P, N, C, _ in parts]
    lit = [c.max(1) > LIT for _, _, c in src]; LP, LN, LC = (np.concatenate([x[k][m] for x, m in zip(src, lit)]) for k in range(3)); kd = KDTree(len(LP)); [kd.insert(p, i) for i, p in enumerate(LP.tolist())]; kd.balance(); print(f"{len(LP)} đỉnh sáng, {time.time() - t0:.1f} s", flush=True)
    total = 0; eyes = standing(scene)
    def seen(o, n):
        d = eyes - o; far = np.linalg.norm(d, axis=1); face = (d @ n) / far; order = np.where((far < SIGHT) & (face > .06))[0]
        for i in order[np.argsort(-face[order] / (1 + far[order]))][:40]:
            if tree.ray_cast(Vector(o), Vector(d[i] / far[i]), float(far[i]) - .02)[0] is None: return True
        return False
    for (name, P, N, C, T), (_, _, c) in zip(parts, src):
        q = P[T]; f = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); area = np.linalg.norm(f, axis=1) / 2; bad = np.where((c[T].max(2).max(1) < DARK) & (area > AREA))[0]; hit, size, places = set(), 0.0, []
        for i in bad:
            n = N[T[i]].mean(0); n /= max(np.linalg.norm(n), 1e-9); o = q[i].mean(0) + n * .012
            if not seen(o, n): continue
            clear = [h is not None and d > CLEAR for h, _, _, d in (tree.ray_cast(Vector(o), Vector(r)) for r in rays(n))]
            if np.mean(clear) >= OPEN: hit.update(T[i].tolist()); size += area[i]; places.append((area[i], q[i].mean(0)))
        done = 0; C_ = C if C.flags.writeable else None
        for v in hit:
            near = [(i, d) for _, i, d in kd.find_range(Vector(P[v]), REACH) if LN[i] @ N[v] > .6]
            if not near: continue
            i, d = np.array([x[0] for x in near]), np.array([x[1] for x in near]); w = 1 / (d + .06) ** 2; light = np.sqrt((LC[i] ** 2 * w[:, None]).sum(0) / w.sum()) * KEEP
            if out and light.max() > c[v].max(): C_[v, :3] = (light * full).astype(C.dtype) if full != 1.0 else light
            done += 1
        total += len(places)
        if places: print(f"{name:26s} {len(places):4d} mảnh đen chỗ thoáng, {size:5.2f} m2, vá {done}/{len(hit)} đỉnh; lớn nhất ở", " ".join("(%.1f, %.2f, %.1f)" % tuple(p) for _, p in sorted(places, key=lambda x: -x[0])[:4]), flush=True)
    print("tổng", total, "mảnh,", f"{time.time() - t0:.1f} s")
    if out: open(out, "wb").write(raw[:head] + bytes(data))


if __name__ == "__main__": main(*sys.argv[1:4])
