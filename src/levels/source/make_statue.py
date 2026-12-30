"""Nặn pho tượng thiếu phụ cẩm thạch ôm chặt xiêm áo trong hốc tường (CASE-01.md mục 2) và lưu vào statue.npz.
Chạy bằng Python có bpy: python make_statue.py <thư mục levels> [ảnh xem thử]. build_manor.py đọc statue.npz.

Cách làm: mô tả khối bằng trường khoảng cách (âm ở trong đá), lấy mặt bằng surface nets (đầu dùng lưới dày hơn thân),
khâu hai phần thành một lưới kín, rồi giảm số tam giác.
Tượng cao khoảng 1,75 m, quay mặt về +z, gốc toạ độ ở giữa hai bàn chân."""
import math
import os
import sys

import bpy
import bmesh                               # nằm trong gói bpy nên phải nạp sau
import numpy as np

HEAD_AT = np.array((.012, 1.592, .030))
YAW, PITCH, ROLL = math.radians(24), math.radians(13), math.radians(-6)   # đầu ngoảnh sang trái và cúi xuống
NECK_CUT = 1.452                                                          # dưới mức này là thân, trên là đầu (lưới dày hơn)


def rotation(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    return np.array(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))) @ np.array(((1, 0, 0), (0, cp, -sp), (0, sp, cp))) @ np.array(((cr, -sr, 0), (sr, cr, 0), (0, 0, 1)))


HEAD_ROT = rotation(YAW, PITCH, ROLL)


# ---------- khối cơ bản
def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ellipsoid(p, c, r):
    q = p - np.array(c, np.float32)
    k0 = np.linalg.norm(q / np.array(r, np.float32), axis=-1)
    k1 = np.linalg.norm(q / np.array(r, np.float32) ** 2, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-5)


def limb(p, a, b, ra, rb):
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    h = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - h[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * h)


def chain(p, points, radii, k):
    d = None
    for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
        e = limb(p, a, b, ra, rb)
        d = e if d is None else smin(d, e, k)
    return d


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pleat(w):
    """Nếp vải: lưng tròn, khe hẹp và sâu; mỗi nếp cao thấp khác nhau. Trả về -0.5..0.5."""
    n = np.floor(w)
    t = w - n
    size = .55 + .9 * np.modf(np.abs(np.sin(n * 12.9898 + 4.1)) * 43758.5453)[0]
    lift = np.sqrt(np.sin(np.pi * t) ** 2 + .012) - .11
    return lift * np.minimum(size, 1.25) - .5


# ---------- đầu
def head(p):
    q = (p - HEAD_AT) @ HEAD_ROT
    q = q.astype(np.float32)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    m = np.stack([np.abs(x), y, z], -1)          # mặt đối xứng: chỉ tả một bên
    d = smin(ellipsoid(q, (0, .030, -.014), (.074, .086, .092)), ellipsoid(q, (0, -.028, .016), (.058, .079, .068)), .035)
    d = smin(d, ellipsoid(m, (.036, -.026, .046), (.024, .030, .026)), .030)                     # gò má
    d = smin(d, ellipsoid(q, (0, -.090, .050), (.021, .017, .020)), .026)                        # cằm
    d = smin(d, limb(m, (.010, .024, .073), (.041, .022, .058), .0105, .009), .018)              # cung mày
    d = smax(d, -ellipsoid(m, (.030, .005, .083), (.0165, .0105, .0165)), .012)                  # hốc mắt
    d = smin(d, ellipsoid(m, (.0295, .0035, .0625), (.0135, .0118, .0128)), .004)                # nhãn cầu
    lid = np.abs(ellipsoid(m, (.0295, .0035, .0625), (.0148, .0130, .0141))) - .0011
    d = smin(d, smax(lid, -(y - .0050 - .10 * (z - .07)), .002), .003)                           # mi trên
    d = smin(d, smax(lid, y + .0030, .002), .003)                                                # mi dưới
    nose = smin(limb(q, (0, .022, .0755), (0, -.020, .0965), .0072, .0090), ellipsoid(m, (.0085, -.0245, .0850), (.0072, .0064, .0092)), .008)
    d = smin(d, nose, .009)
    d = smax(d, -ellipsoid(m, (.0052, -.0318, .0905), (.0030, .0032, .0042)), .003)              # lỗ mũi
    d = smin(d, ellipsoid(q, (0, -.0535, .0690), (.0250, .0170, .0150)), .012)                   # vùng miệng
    d = smin(d, limb(m, (.0045, -.0478, .0842), (.0175, -.0520, .0765), .0044, .0022), .005)     # môi trên
    d = smin(d, limb(m, (.000, -.0590, .0835), (.0135, -.0565, .0780), .0054, .0026), .005)      # môi dưới
    d = smax(d, -limb(m, (.000, -.0532, .0905), (.0190, -.0532, .0815), .0017, .0006), .003)     # khe môi
    d = smin(d, ellipsoid(m, (.0745, -.006, -.010), (.0095, .026, .016)), .006)                  # tai

    # Tóc rẽ ngôi giữa, lọn to vuốt qua thái dương ra sau thành búi
    u = m[..., 0]
    flow = np.arctan2(u, y + .060 + .5 * np.maximum(-z, 0))
    strand = np.sin(flow * 21 + 1.6 * np.sin(z * 34 + y * 12) + z * 18) * .0036 + np.sin(flow * 47 - z * 30 + 1.2 * np.sin(y * 40)) * .0014
    hair = ellipsoid(q, (0, .036, -.020), (.0850, .0935, .1010))
    hair = smin(hair, ellipsoid(m, (.064, .012, .018), (.028, .044, .044)), .022)                # tóc bồng ở thái dương
    front = (.064 - 11 * u ** 2) - y                                                             # đường chân tóc trước trán
    side = z - .014 - .25 * y                                                                    # và sau gò má
    keep = smax(smin(front, side, .010), -.052 - y - .25 * z, .010)
    hair = smax(hair - strand, keep * .8, .009) + .0055 * np.exp(-(x / .0045) ** 2) * ramp(-.07, .01, z)
    band = np.abs(z + .010 + .42 * (y - .06)) - .0075                                            # dải buộc tóc
    hair = smin(hair, smax(ellipsoid(q, (0, .036, -.020), (.0905, .0985, .1060)), smax(band, -y - .005, .004), .003), .003)
    b = q - np.array((0, .030, -.128), np.float32)
    coil = np.sin(np.arctan2(b[..., 1], b[..., 0]) * 2 + np.linalg.norm(b[..., :2], axis=-1) * 210) * .0022
    hair = smin(hair, ellipsoid(q, (0, .030, -.130), (.050, .048, .040)) - coil, .008)           # búi tóc
    return smin(d, hair, .0035)


# ---------- da thịt: cổ, vai, tay
def flesh(p):
    d = smin(limb(p, (-.150, 1.338, -.016), (.150, 1.338, -.016), .056, .056), ellipsoid(p, (0, 1.275, -.008), (.158, .130, .098)), .06)
    d = smin(d, limb(p, (0, 1.335, -.022), (.004, 1.430, -.004), .080, .055), .05)
    d = smin(d, limb(p, (.002, 1.40, -.006), (.012, 1.545, .016), .0515, .0480), .025)
    m = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    d = smin(d, limb(m, (.014, 1.372, .062), (.116, 1.380, .020), .009, .005), .024)             # xương đòn
    right = chain(p, ((-.180, 1.322, -.014), (-.238, 1.090, .030), (-.088, 1.168, .168)), (.060, .046, .031), .03)
    left = chain(p, ((.180, 1.322, -.014), (.252, 1.085, -.004), (.156, .915, .138)), (.060, .046, .031), .03)
    d = smin(d, smin(right, left, .01), .035)
    # Tay phải nắm chặt vải trước ngực, tay trái túm vạt áo bên hông
    hand = smin(ellipsoid(p, (-.050, 1.196, .186), (.043, .032, .023)), limb(p, (-.082, 1.178, .188), (-.038, 1.150, .224), .0125, .0095), .010)
    for i in range(4):
        x = -.078 + .0205 * i
        hand = smin(hand, chain(p, ((x, 1.222 - .003 * abs(i - 1), .192), (x + .006, 1.221 - .003 * abs(i - 1), .229), (x + .010, 1.186, .238)), (.0105, .0098, .0085), .003), .0022)
    d = smin(d, hand, .012)
    hand = smin(ellipsoid(p, (.146, .890, .162), (.042, .038, .023)), limb(p, (.112, .908, .172), (.094, .866, .204), .0125, .0095), .010)
    for i in range(4):
        x = .115 + .0205 * i
        hand = smin(hand, chain(p, ((x, .868, .176), (x - .002, .834, .204), (x - .002, .802, .190)), (.0105, .0098, .0085), .003), .0022)
    return smin(d, hand, .012)


# ---------- xiêm áo
def drapery(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    angle = np.arctan2(x, z)
    # Váy: hông, hai chân (chân trái co, đầu gối đẩy vải ra) và khối vải phủ ngoài
    body = smin(ellipsoid(p, (.010, .905, -.010), (.192, .175, .138)), ellipsoid(p, (.002, 1.070, -.004), (.138, .150, .100)), .07)
    body = smin(body, chain(p, ((-.078, .86, -.004), (-.072, .46, .012), (-.068, .05, -.010)), (.108, .082, .055), .04), .06)
    body = smin(body, chain(p, ((.082, .86, .002), (.104, .480, .092), (.114, .05, .040)), (.108, .080, .055), .04), .06)
    ax = np.interp(y, (0, .10, .45, .85, 1.0), (.262, .236, .196, .182, .135)).astype(np.float32)
    az = np.interp(y, (0, .10, .45, .85, 1.0), (.222, .198, .156, .130, .095)).astype(np.float32)
    column = smax((np.hypot(x / ax, z / az) - 1) * az * .95, y - .95, .05)
    body = smin(body, column, .055)
    # Nếp váy dồn về tay trái đang túm vải
    gather = .74
    swing = angle - gather
    swing = np.arctan2(np.sin(swing), np.cos(swing))
    pull = 1 + 1.15 * ramp(.30, .92, y)
    w = swing * pull * 17 / (2 * math.pi) + .55 * np.sin(1.9 * angle + 2.6 * y) + .22 * np.sin(7.5 * y + 3 * angle)
    depth = np.interp(y, (0, .22, .60, .86, 1.02), (.044, .034, .021, .012, .005)).astype(np.float32)
    skirt = body - depth * pleat(w)
    # Thân áo quấn ngang ngực, nếp toả ra từ tay phải
    m = np.stack([np.abs(x), y, z], -1)
    bust = smin(ellipsoid(p, (0, 1.180, -.008), (.158, .165, .106)), ellipsoid(m, (.072, 1.222, .070), (.072, .070, .062)), .035)
    ray = np.arctan2(y - 1.190, x + .035)
    near = np.exp(-np.hypot(x + .035, y - 1.190) / .20) * ramp(-.02, .06, z)
    wrap = bust - .014 - .017 * near * pleat(ray * 19 / (2 * math.pi) + .3 * np.sin(ray * 3)) - .009 * (1 - near) * pleat(y * 23 + 1.4 * np.sin(angle * 1.5 + 1) + x * 4)
    top = 1.292 - .018 * np.cos(angle * 2) + .022 * np.sin(angle)
    twist = .0035 * np.sin(angle * 26 + y * 90)
    hem = np.hypot(np.maximum(wrap, -.02), y - top) - .0165 - twist                              # mép áo cuộn tròn
    wrap = smin(smax(wrap, y - top, .008), hem, .006)
    d = smin(skirt, wrap, .022)
    # Dải vải vắt chéo từ tay phải xuống tay trái, rồi buông thành thác nếp tới chân
    along = p @ np.array((.62, -.76, .18), np.float32)
    sash = chain(p, ((-.036, 1.184, .196), (.012, 1.060, .152), (.072, .950, .160), (.134, .868, .172)), (.026, .034, .037, .030), .03)
    d = smin(d, sash - .010 * pleat((x * .76 + y * .62) * 34 + .8 * np.sin(along * 14)), .010)
    fall = chain(p, ((.136, .850, .176), (.150, .620, .196), (.166, .330, .216), (.182, .020, .236)), (.032, .050, .060, .070), .03)
    d = smin(d, fall - .017 * pleat((x - z * .35) * 25 + .5 * np.sin(y * 11)), .010)
    tail = chain(p, ((-.030, 1.170, .206), (-.036, 1.030, .184), (-.054, .850, .172), (-.078, .600, .160), (-.092, .380, .150)), (.022, .036, .046, .050, .034), .03)
    return smin(d, tail - .014 * pleat((x + z * .3) * 30 + .4 * np.sin(y * 9)), .016)


def solid(p):
    """Khoảng cách có dấu tới mặt tượng (gần đúng)."""
    d = smin(flesh(p), drapery(p), .006)
    near = p[..., 1] > 1.42
    if near.any():
        e = np.full(d.shape, 9.0, np.float32)
        e[near] = head(p[near])
        d = smin(d, e, .012)
    return smax(d, -p[..., 1] - .004, .004)


# ---------- lấy mặt
def sample(lo, hi, h):
    axes = [np.arange(a, b + h, h, dtype=np.float32) for a, b in zip(lo, hi)]
    d = np.empty([len(a) for a in axes], np.float32)
    for j in range(0, len(axes[1]), 24):
        d[:, j:j + 24] = solid(np.stack(np.meshgrid(axes[0], axes[1][j:j + 24], axes[2], indexing="ij"), -1))
    return d


def surface_nets(d, lo, h):
    """Mỗi ô có mặt đi qua cho một đỉnh ở trung bình các giao điểm trên cạnh ô."""
    inside = d < 0
    n = np.array(d.shape) - 1
    total, count = np.zeros((*n, 3), np.float32), np.zeros(n, np.int16)
    corner = lambda a, o: a[tuple(slice(o[k], o[k] + n[k]) for k in range(3))]
    for axis in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = [u, v]
                o.insert(axis, 0)
                e = list(o)
                e[axis] = 1
                a, b = corner(d, o), corner(d, e)
                cross = corner(inside, o) != corner(inside, e)
                t = np.where(cross, a / np.where(cross, a - b, 1), 0)
                for k in range(3):
                    total[..., k] += np.where(cross, t if k == axis else o[k], 0)
                count += cross
    active = count > 0
    index = np.full(n, -1, np.int64)
    index[active] = np.arange(active.sum())
    cells = np.argwhere(active)
    P = (cells + total[active] / count[active][:, None]) * h + np.array(lo)
    F = []
    for axis in range(3):
        b, c = [k for k in range(3) if k != axis]
        first = [slice(None)] * 3
        first[axis] = slice(0, -1)
        second = [slice(None)] * 3
        second[axis] = slice(1, None)
        change = inside[tuple(first)] != inside[tuple(second)]
        g = np.argwhere(change)
        g = g[(g[:, b] > 0) & (g[:, c] > 0) & (g[:, b] < d.shape[b] - 1) & (g[:, c] < d.shape[c] - 1)]
        quad = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = g.copy()
            q[:, b] -= db
            q[:, c] -= dc
            quad.append(index[tuple(q.T)])
        quad = np.column_stack(quad)
        flip = inside[tuple(g.T)] != (axis == 1)
        quad[~flip] = quad[~flip][:, ::-1]
        F.append(quad)
    return P, np.vstack(F)


def join(body, top):
    """Cắt hai lưới ở cùng một mặt phẳng ngang cổ rồi khâu mép lại, để không còn đường nối."""
    bm = bmesh.new()
    for (P, F), upper in ((body, False), (top, True)):
        me = bpy.data.meshes.new("s")
        me.from_pydata(P.tolist(), [], F.tolist())
        part = bmesh.new()
        part.from_mesh(me)
        bmesh.ops.bisect_plane(part, geom=part.verts[:] + part.edges[:] + part.faces[:], plane_co=(0, NECK_CUT, 0), plane_no=(0, 1, 0), clear_outer=not upper, clear_inner=upper)
        part.to_mesh(me)
        part.free()
        bm.from_mesh(me)
    bmesh.ops.bridge_loops(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    seam = [e for e in bm.edges if all(abs(v.co.y - NECK_CUT) < .0004 for v in e.verts)]
    bmesh.ops.dissolve_degenerate(bm, dist=.0007, edges=seam)                                    # bỏ tam giác dẹt ở chỗ khâu
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    print("mép còn hở", sum(e.is_boundary for e in bm.edges))
    return bm


def simplify(bm, triangles):
    """Giảm số tam giác. Phần đầu được phóng to trong lúc giảm nên giữ được nhiều chi tiết hơn."""
    level = np.linspace(-.05, 1.85, 4000)
    zoom = 1 + 3.6 * ramp(1.44, 1.53, level)
    raised = level[0] + np.concatenate([[0], np.cumsum((zoom[1:] + zoom[:-1]) / 2 * np.diff(level))])
    axis = HEAD_AT * (1, 0, 1)
    me = bpy.data.meshes.new("s")
    bm.to_mesh(me)
    p = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    p = p.reshape(-1, 3) - axis
    k = np.interp(p[:, 1], level, zoom)
    me.vertices.foreach_set("co", np.column_stack([p[:, 0] * k, np.interp(p[:, 1], level, raised), p[:, 2] * k]).ravel())
    ob = bpy.data.objects.new("s", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = triangles / len(me.polygons)
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    out.calc_loop_triangles()
    p = np.zeros(len(out.vertices) * 3)
    out.vertices.foreach_get("co", p)
    f = np.zeros(len(out.loop_triangles) * 3, int)
    out.loop_triangles.foreach_get("vertices", f)
    bpy.data.objects.remove(ob)
    p = p.reshape(-1, 3)
    y = np.interp(p[:, 1], raised, level)
    k = np.interp(y, level, zoom)
    return np.column_stack([p[:, 0] / k, y, p[:, 2] / k]) + axis, f.reshape(-1, 3)


def normals(P):
    reach = np.where(P[:, 1] > NECK_CUT, .0014, .0025)[:, None]
    n = np.empty_like(P)
    for k in range(3):
        o = np.eye(3)[k] * reach
        n[:, k] = solid((P + o).astype(np.float32)) - solid((P - o).astype(np.float32))
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)


def preview(P, N, F, path):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 20
    sc.cycles.use_denoising = False
    flip = lambda a: np.column_stack([a[:, 0], -a[:, 2], a[:, 1]])
    me = bpy.data.meshes.new("p")
    me.from_pydata(flip(P).tolist(), [], F.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.normals_split_custom_set_from_vertices(flip(N).tolist())
    ob = bpy.data.objects.new("p", me)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.7, .69, .66, 1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .5
    me.materials.append(mat)
    from mathutils import Vector
    for at, power, size in (((-1.6, -2.2, 2.9), 90, .7), ((2.2, -1.2, 1.4), 18, 1.2)):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size = power, size
        o = bpy.data.objects.new("l", l)
        o.location = at
        o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    from PIL import Image
    sheet = Image.new("RGB", (1500, 900))
    for i, (a, dist, high, lens, w, h) in enumerate(((0, 4.2, .88, 74, 450, 900), (50, 4.2, .88, 74, 450, 900), (14, 1.5, 1.57, 105, 600, 600))):
        r = math.radians(a)
        cam.location = (math.sin(r) * dist, -math.cos(r) * dist, high)
        cam.rotation_euler = (math.pi / 2, 0, r)
        cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit = lens, 36, "HORIZONTAL" if w >= h else "VERTICAL"
        cam.data.sensor_height = 36
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.filepath = path + f".{i}.png"
        bpy.ops.render.render(write_still=True)
        sheet.paste(Image.open(sc.render.filepath).convert("RGB"), ((0, 450, 900)[i], 0))
        os.remove(sc.render.filepath)
    sheet.save(path)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body, top = [surface_nets(sample(lo, hi, h), lo, h) for lo, hi, h in (((-.33, -.012, -.27), (.33, NECK_CUT + .014, .33), .0043), ((-.12, NECK_CUT - .014, -.19), (.15, 1.74, .18), .0026))]
    P, F = simplify(join(body, top), 34000)
    N = normals(P)
    print("lưới", len(P), "đỉnh", len(F), "tam giác, riêng phần đầu", int((P[F, 1].min(1) > NECK_CUT).sum()))
    face = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    if np.einsum("ij,ij->i", face, N[F].sum(1)).sum() < 0:
        F, face = F[:, ::-1], -face
    smooth = np.zeros_like(P)              # trong khe hẹp trường khoảng cách không trơn: lấy pháp tuyến của lưới
    for k in range(3):
        np.add.at(smooth, F[:, k], face)
    smooth /= np.linalg.norm(smooth, axis=1, keepdims=True) + 1e-12
    odd = np.einsum("ij,ij->i", smooth, N) < .45
    N[odd] = smooth[odd]
    print("pháp tuyến thay bằng của lưới", int(odd.sum()), "/", len(P))
    np.savez_compressed(os.path.join(sys.argv[1], "source", "statue.npz"), P=P.astype(np.float32), N=N.astype(np.float32), F=F.astype(np.int32))
    if len(sys.argv) > 2:
        preview(P, N, F, sys.argv[2])
    print("xong")
