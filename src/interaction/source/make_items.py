"""Các vật cầm lên xoay xem: mẩu cao su và chốt gỗ, túi đựng bọt biển, kim cương thô.
Mỗi vật dài khoảng 1 đơn vị, tâm ở gốc. Chìa khoá thì do src/levels/source/build_manor.py tạo ra.
Chạy: python make_items.py <src/interaction/items> [tên...]   (cần bpy 4.5, numpy)"""
import math, os, sys
import bpy, bmesh
from mathutils import Matrix
import numpy as np

OUT = sys.argv[1]; rng = np.random.default_rng(24)


def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)


def smooth_noise(n, cell):
    """Nhiễu lặp lại được, giá trị quanh 0."""
    g = rng.normal(size=(cell, cell)); F = np.fft.fft2(g, (cell, cell)); y, x = np.mgrid[0:n, 0:n] * cell / n; i, j = np.floor(y).astype(int), np.floor(x).astype(int); v, u = y - i, x - j; v, u = v * v * (3 - 2 * v), u * u * (3 - 2 * u); at = lambda a, b: g[(i + a) % cell, (j + b) % cell]; return (at(0, 0) * (1 - u) + at(0, 1) * u) * (1 - v) + (at(1, 0) * (1 - u) + at(1, 1) * u) * v


def material(name, rgb, rough, texture=None, metal=0.0, double=False, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not double; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if texture is not None:
        h, w = texture.shape[:2]; im = bpy.data.images.new(name, w, h); im.pixels.foreach_set(np.dstack((np.clip(texture[::-1], 0, 1), np.ones((h, w)))).astype(np.float32).ravel()); im.pack(); t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def mesh(name, V, F, mat, uv=None, flat=False, bevel=0.0, sub=0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(mat)
    if uv is not None:
        L = me.uv_layers.new(name="uv")
        for p in me.polygons:
            for li in p.loop_indices: L.data[li].uv = uv[me.loops[li].vertex_index]
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    if sub: s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub
    for p in me.polygons: p.use_smooth = not flat
    return o


def export(name, upright=True):
    """upright: vật dựng theo trục y hướng lên, còn Blender coi z là hướng lên nên phải dựng lại trước khi xuất."""
    if upright:
        for o in list(bpy.context.scene.objects): o.matrix_world = Matrix.Rotation(math.radians(90), 4, "X") @ o.matrix_world
        bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), export_format="GLB", export_apply=True, use_selection=True, export_image_format="JPEG", export_image_quality=90); print(name, os.path.getsize(os.path.join(OUT, name + ".glb")) // 1024, "KB")


def rubber(tone):
    n = 256; k = .06 * smooth_noise(n, 6) + .05 * smooth_noise(n, 24) + .03 * rng.normal(size=(n, n)); return np.array(tone) ** (1 / 2.2) * (1 + k)[..., None]


PINK = (.64, .20, .23)


def fake():
    """Mẩu cao su hồng hình tam giác, hơi cong, và cái chốt gỗ gọt thô."""
    reset(); m = material("cao_su", PINK, .62, rubber(PINK)); n = 14; A = np.array(((-.50, -.22), (.12, -.30), (-.16, .34))); V, F, T = [], [], []; idx = {}
    for side in (1, -1):
        for i in range(n + 1):
            for j in range(n + 1 - i):
                a, b = i / n, j / n; x, y = A[0] * (1 - a - b) + A[1] * a + A[2] * b; r = math.hypot(x + .18, y); z = .30 * (r - .2) ** 2 + .05 * math.sin(3 * x) * y; idx[side, i, j] = len(V); V.append((x, y, z + side * .014)); T.append((x + .5, y + .5))
        for i in range(n):
            for j in range(n - i):
                q = [idx[side, i, j], idx[side, i + 1, j], idx[side, i, j + 1]]; F.append(q[::side])
                if j < n - i - 1: q = [idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]]; F.append(q[::side])
    rim = [(i, 0) for i in range(n)] + [(n - k, k) for k in range(n)] + [(0, n - k) for k in range(n)]
    for a, b in zip(rim, rim[1:] + rim[:1]): F.append((idx[1, *a], idx[-1, *a], idx[-1, *b], idx[1, *b]))
    o = mesh("rubber", V, F, m, T); e = o.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = math.radians(50)
    g = 256; y, x = np.mgrid[0:g, 0:g] / g; grain = np.sin((x * 22 + .8 * smooth_noise(g, 5)) * 2 * np.pi) * .5 + .5; tex = np.array((.60, .43, .26)) * (.78 + .20 * grain + .10 * smooth_noise(g, 20))[..., None]; wood = material("go", (.4, .25, .12), .8, tex)
    R, k = 26, 14; V, F, T = [], [], []; prof = [(-.26, .040), (-.255, .058), (-.20, .066), (-.02, .064), (.12, .058), (.22, .045), (.255, .034), (.26, .012)]
    for a, (x, r) in enumerate(prof):
        for j in range(k): t = 2 * math.pi * j / k; q = r * (1 + .07 * math.sin(j * 2.4 + a * .7)); V.append((x, q * math.cos(t), q * math.sin(t))); T.append((j / k, a / 7))
    for a in range(len(prof) - 1):
        for j in range(k): F.append((a * k + j, (a + 1) * k + j, (a + 1) * k + (j + 1) % k, a * k + (j + 1) % k))
    F += [tuple(range(k)), tuple(reversed(range((len(prof) - 1) * k, len(prof) * k)))]; c, s = math.cos(.9), math.sin(.9); V = [(x * c - y * s + .36, x * s + y * c + .02, z + .02) for x, y, z in V]; mesh("peg", V, F, wood, T, flat=True, bevel=.006); export("fake")


def sponge_bag():
    """Túi cao su hồng có dây rút; góc dưới bên phải bị cắt mất."""
    reset(); tex = rubber(PINK); m = material("tui", PINK, .55, tex, double=False); dark = material("long_tui", (.085, .028, .032), .8); n, rows = 96, 40; V, T = [], []
    for j in range(rows + 1):
        v = j / rows; y = -.46 + .92 * v
        neck = 1 - .56 * math.exp(-((v - .80) / .055) ** 2); flare = 1 + .12 * max(0, (v - .84) / .16); w = .40 * (1 - .10 * (1 - v) ** 2) * neck * flare * (1 - .10 * math.exp(-(v / .04) ** 2)); d = (.17 * math.sin(math.pi * min(v / .80, 1)) ** .55 + .02) * (1 if v < .8 else 1) + (.055 if v > .78 else 0)
        pleat = .5 * (1 + math.tanh((v - .62) / .07))
        for i in range(n):
            t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t); p = 2.6; k = (abs(c) ** p + abs(s) ** p) ** (-1 / p); r = 1 + pleat * .10 * math.sin(t * 17 + 1.5 * math.sin(j * .3)) + .018 * math.sin(3 * t + 7 * v); V.append((w * k * c * r, y + .012 * math.sin(2 * t + 1) * v, d * k * s * r)); T.append((i / n * 2, v))
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows) for i in range(n)]
    F += [(i, i + 1, n - 2 - i, n - 1 - i)[::-1] for i in range(n // 2 - 1)]   # đáy túi khép lại thành đường may
    o = mesh("bag", V, F, m, T); o.data.materials.append(dark); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    # Một nhát kéo thẳng qua góc dưới, rồi cho vải có bề dày để thấy lớp lót bên trong.
    bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(.29, -.29, 0), plane_no=(1, -1, 0), clear_outer=True); b.to_mesh(o.data); b.free()
    k = o.modifiers.new("day", "SOLIDIFY"); k.thickness = .014; k.offset = -1; k.material_offset = 1; k.material_offset_rim = 0; k.use_quality_normals = True
    cord = material("day", (.62, .55, .42), .9); P = []
    for i in range(65): t = 2 * math.pi * i / 64; P.append((.205 * math.cos(t), .278 + .008 * math.sin(3 * t), .115 * math.sin(t)))
    for tail, sx in ((((.07, .27, .12), (.12, .16, .19), (.10, .02, .21), (.13, -.10, .215)), 1), (((.04, .27, .12), (.02, .17, .19), (.05, .04, .215), (.03, -.05, .22)), 1)):
        c = bpy.data.curves.new("tail", "CURVE"); c.dimensions = "3D"; s = c.splines.new("BEZIER"); s.bezier_points.add(len(tail) - 1)
        for b, p in zip(s.bezier_points, tail): b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
        c.bevel_depth = .011; c.bevel_resolution = 3; c.materials.append(cord); bpy.context.collection.objects.link(bpy.data.objects.new("tail", c)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.024, location=tail[-1], segments=14, ring_count=8); bpy.context.object.data.materials.append(cord)
    c = bpy.data.curves.new("cord", "CURVE"); c.dimensions = "3D"; s = c.splines.new("POLY"); s.points.add(len(P) - 1)
    for b, p in zip(s.points, P): b.co = (*p, 1)
    c.bevel_depth = .013; c.bevel_resolution = 3; c.materials.append(cord); bpy.context.collection.objects.link(bpy.data.objects.new("cord", c)); export("sponge_bag")


def diamonds():
    """Bảy viên kim cương thô: bát diện mòn cạnh, đục và trơn như bôi mỡ, lẫn hai hòn sỏi."""
    reset(); glass = [material(f"kim_cuong{i}", c, .16, coat=.6) for i, c in enumerate(((.78, .84, .88), (.86, .85, .78), (.70, .80, .90)))]; stone = material("soi", (.20, .17, .14), .85)
    spots = [(-.28, -.05, .0, .17), (.02, -.12, .05, .20), (.31, -.02, .0, .155), (-.10, .17, .02, .15), (.17, .19, .03, .165), (.03, .03, .26, .15), (-.36, .20, -.02, .115)]
    for i, (x, y, z, r) in enumerate(spots):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); o = bpy.context.object; o.scale = (r * rng.uniform(.85, 1.1), r * rng.uniform(.85, 1.1), r * rng.uniform(1, 1.25)); o.location = (x, y, z); o.rotation_euler = rng.uniform(0, 6.28, 3); me = o.data; P = np.array([v.co for v in me.vertices]); q = np.abs(P).sum(1, keepdims=True); P = P / q ** .82 * (1 + rng.normal(0, .05, (len(P), 1)))
        for v, p in zip(me.vertices, P): v.co = p
        b = o.modifiers.new("b", "BEVEL"); b.width = .10; b.segments = 2; me.materials.append(glass[i % 3])
        for p in me.polygons: p.use_smooth = False
    for x, y, z, r in ((.40, .24, -.03, .10), (-.12, -.27, -.03, .095)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; o.scale = (r * 1.3, r, r * .75); o.location = (x, y, z); o.rotation_euler = rng.uniform(0, 6.28, 3); o.data.materials.append(stone); bpy.ops.object.shade_smooth()
    export("diamonds", upright=False)


for make in (fake, sponge_bag, diamonds):
    if not sys.argv[2:] or make.__name__ in sys.argv[2:]: make()
