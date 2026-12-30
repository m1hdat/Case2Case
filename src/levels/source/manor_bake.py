"""Nướng ánh sáng cho các khu đã dựng bằng manor_kit và xuất glTF (Blender 4.5, module bpy).
Mặt phẳng lớn và địa hình (L_) dùng lightmap; đồ chi tiết (V_) dùng màu đỉnh; lưới có màu tự tính thì giữ nguyên.
Món đồ chỉ có mặt ở một số chương (khu prop_...) được nướng sau cùng, nên nhà không giữ bóng của món đã mang đi; bóng của nó nằm trong tấm hứng (kit.catcher) và ẩn hiện cùng nó."""
import json, os, math, time
import numpy as np
from PIL import Image
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import manor_kit as kit

PROXY = "proxy"        # khu chỉ để đổ bóng lúc nướng, không xuất ra game
UNLIT = ("glass", "water")
LEAFY = {"fir": .5}    # vật liệu lá cắt theo ảnh: lúc nướng coi như thưa một nửa, để sáng lọt được vào tán
RAW = os.environ.get("LIGHTMAP_RAW")       # đường dẫn .npy: giữ lại tấm sáng chưa khử nhiễu để thử bộ lọc mà không phải nướng lại
PROP, CONTACT = "prop_", "contact"      # đầu tên khu của đồ chỉ có mặt ở một số chương; vật liệu của tấm hứng bóng
to_blender = lambda p: np.column_stack([np.asarray(p)[:, 0], -np.asarray(p)[:, 2], np.asarray(p)[:, 1]])
one = lambda p: (float(p[0]), float(-p[2]), float(p[1]))


def _finish(me, name, mat, normals, scene):
    me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(n) for n in to_blender(normals)]); me.update()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob); return ob


def _color(me, values=None):
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); me.color_attributes.active_color = at; me.color_attributes.render_color_index = 0
    if values is not None: at.data.foreach_set("color", np.asarray(values, np.float32).ravel())
    return at


def _merged(obs, scene, uv=None):
    """Gộp các lưới thành một để Blender chỉ phải nạp cảnh một lần khi nướng; bản gốc được ẩn đi."""
    P, F, NN, UVs, mi, slots, k = [], [], [], [], [], [], 0
    for o in obs:
        m = o.data; n = len(m.vertices); c = np.zeros(n * 3); m.vertices.foreach_get("co", c); P.append(c.reshape(-1, 3)); mt = m.materials[0]
        if mt not in slots: slots.append(mt)
        ls = np.zeros(len(m.polygons), int); m.polygons.foreach_get("loop_total", ls); vi = np.zeros(len(m.loops), int); m.loops.foreach_get("vertex_index", vi); F += [tuple(q) for q in np.split(vi + k, np.cumsum(ls)[:-1])]; mi += [slots.index(mt)] * len(ls)
        q = np.zeros(len(m.loops) * 3); m.corner_normals.foreach_get("vector", q); NN.append(q.reshape(-1, 3))
        if uv: q = np.zeros(len(m.loops) * 2); m.uv_layers[uv].data.foreach_get("uv", q); UVs.append(q)
        k += n; o.hide_render = True
    me = bpy.data.meshes.new("bake"); me.from_pydata(np.vstack(P), [], F); [me.materials.append(m) for m in slots]; me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", [True] * len(F)); me.normals_split_custom_set([tuple(n) for n in np.vstack(NN)])
    if uv: me.uv_layers.new(name="UV2").data.foreach_set("uv", np.concatenate(UVs))
    ob = bpy.data.objects.new("bake", me); scene.collection.objects.link(ob); return ob


def _colors(me):
    c = np.zeros(len(me.vertices) * 4, np.float32); me.color_attributes[0].data.foreach_get("color", c); return c.reshape(-1, 4)


def _bake(ob, target):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", target=target, pass_filter={"DIRECT", "INDIRECT"})


def _clean(px):
    """Khử nhiễu cả tấm ánh sáng bằng bộ lọc OpenImageDenoise của Blender (nút Denoise). px là giá trị sáng chưa nén, đã chép viền quanh từng mảnh."""
    h, w = px.shape[:2]; img = bpy.data.images.new("noisy", w, h, float_buffer=True, alpha=False); img.colorspace_settings.name = "Non-Color"; q = np.ones((h, w, 4), np.float32); q[..., :3] = px; img.pixels.foreach_set(q.ravel()); img.update()
    sc = bpy.data.scenes.new("clean"); sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100; sc.use_nodes = True; t = sc.node_tree; t.nodes.clear()
    a = t.nodes.new("CompositorNodeImage"); a.image = img; d = t.nodes.new("CompositorNodeDenoise"); d.use_hdr = True; d.prefilter = "NONE"; o = t.nodes.new("CompositorNodeComposite"); t.links.new(a.outputs["Image"], d.inputs["Image"]); t.links.new(d.outputs["Image"], o.inputs["Image"]); sc.collection.objects.link(cam := bpy.data.objects.new("c", bpy.data.cameras.new("c"))); sc.camera = cam
    path = os.path.join(bpy.app.tempdir, "clean.exr"); sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"; sc.render.filepath = path; bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(path); r.colorspace_settings.name = "Non-Color"; q = np.empty(h * w * r.channels, np.float32); r.pixels.foreach_get(q); q = q.reshape(h, w, -1)[..., :3].copy(); bpy.data.images.remove(r); bpy.data.images.remove(img); bpy.data.scenes.remove(sc); return np.maximum(q, 0)


def _smooth(me, c, rounds=2, reach=.05):
    """Khử nhiễu màu đỉnh: trung bình với các đỉnh kề ở gần và cùng hướng, nên mép và nếp gấp vẫn rõ."""
    n = len(me.vertices); e = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T
    P, N = np.zeros(n * 3, np.float32), np.zeros(n * 3, np.float32); me.vertices.foreach_get("co", P); me.vertex_normals.foreach_get("vector", N); P, N = P.reshape(-1, 3), N.reshape(-1, 3)
    w = np.clip((N[a] * N[b]).sum(1), 0, 1) ** 4 * (np.linalg.norm(P[a] - P[b], axis=1) < reach); W = 1 + np.bincount(a, w, n) + np.bincount(b, w, n)
    for _ in range(rounds): c = np.column_stack([(q + np.bincount(a, w * q[b], n) + np.bincount(b, w * q[a], n)) / W for q in c.T])
    return c


def _weld(me, c, cell=2e-4, same=.98):
    """Đỉnh trùng chỗ, cùng hướng (hai mảnh kề nhau của vật tiện tròn, cạnh vát của hộp) phải sáng như nhau, nếu không mép giữa hai mảnh hiện thành vạch. Lấy chung một giá trị, nghiêng về đỉnh sáng: đỉnh tối hơn là do tia đo bị chính cạnh đó che."""
    n = len(me.vertices); P, li, q = np.zeros(n * 3, np.float32), np.zeros(len(me.loops), np.int32), np.zeros(len(me.loops) * 3, np.float32); me.vertices.foreach_get("co", P); me.loops.foreach_get("vertex_index", li); me.corner_normals.foreach_get("vector", q)
    P = P.reshape(-1, 3); N = np.zeros((n, 3), np.float32); N[li] = q.reshape(-1, 3); pairs = []      # pháp tuyến đã khai báo; vertex_normals là pháp tuyến hình học, lệch đi ở cạnh vát
    for shift in (0, .5):       # hai lưới lệch nhau nửa ô để không sót cặp nằm sát vạch chia
        k = np.floor(P / cell + shift).astype(np.int64); o = np.lexsort(k.T); g = np.cumsum(np.r_[0, (np.diff(k[o], axis=0) != 0).any(1)]); s = 1
        while (m := g[s:] == g[:-s]).any(): i, j = o[:-s][m], o[s:][m]; ok = (N[i] * N[j]).sum(1) > same; pairs.append(np.sort(np.column_stack([i[ok], j[ok]]), 1)); s += 1
    if not pairs: return c
    i, j = np.unique(np.concatenate(pairs), axis=0).T; w = c.max(1) ** 2 + 1e-9; W = w + np.bincount(i, w[j], n) + np.bincount(j, w[i], n)
    return np.column_stack([(w * q + np.bincount(i, w[j] * q[j], n) + np.bincount(j, w[i] * q[i], n)) / W for q in c.T])


def _fill_hidden(ob, others, c, rays=12):
    """Đỉnh nằm chìm trong vật khác (đầu xà trong gờ trần, hai gờ cắt nhau ở góc phòng) chỉ nướng ra bóng đen rồi loang ra phần nhìn thấy. Lấy lại màu từ các đỉnh kề không bị chìm."""
    n = len(ob.data.vertices); e = np.zeros(len(ob.data.edges) * 2, np.int32); ob.data.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T
    P, N = np.zeros(n * 3, np.float32), np.zeros(n * 3, np.float32); ob.data.vertices.foreach_get("co", P); ob.data.vertex_normals.foreach_get("vector", N); P, N = P.reshape(-1, 3), N.reshape(-1, 3)
    lum = c.mean(1); near = np.bincount(a, lum[b], n) + np.bincount(b, lum[a], n); deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    ask = np.flatnonzero((lum < .4 * near / deg) | (lum < .004)); dg = bpy.context.evaluated_depsgraph_get(); trees = [BVHTree.FromObject(o, dg) for o in (ob, *others)]
    k = np.arange(rays) + .5; r_, f_ = np.sqrt(k / rays), k * 2.39996; local = np.column_stack([r_ * np.cos(f_), r_ * np.sin(f_), np.sqrt(1 - k / rays)])
    Z = N[ask]; T = np.cross(Z, np.where(np.abs(Z[:, 2:]) < .9, (0, 0, 1), (1, 0, 0))); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; B = np.cross(Z, T); start = P[ask] + Z * .0015; bad = np.zeros(n, bool)
    for i, v in enumerate(ask):
        o = Vector(start[i]); back = 0
        for d in (local @ np.stack([T[i], B[i], Z[i]])):
            d = Vector(d); hits = [h for h in (t.ray_cast(o, d, 3.0) for t in trees) if h[0] is not None]
            back += bool(hits) and min(hits, key=lambda h: h[3])[1].dot(d) > 0
        bad[v] = back >= rays * .4
    known = ~bad; w = 1 / (np.linalg.norm(P[a] - P[b], axis=1) + .01); print("đỉnh chìm", int(bad.sum()), "trên", len(ask), "đỉnh tối")
    for _ in range(24):
        W = np.bincount(a, w * known[b], n) + np.bincount(b, w * known[a], n); new = ~known & (W > 0)
        if not new.any(): break
        for q in c.T: s = np.bincount(a, w * known[b] * q[b], n) + np.bincount(b, w * known[a] * q[a], n); q[new] = s[new] / W[new]
        known |= new
    return c


def _bake_props(props, catchers, room, proxies, sc, samples, fill):
    """Nướng riêng đồ ẩn hiện theo chương, khi phần còn lại của nhà (room) đã xong. Trả về màu đỉnh của các món, và độ đậm của bóng tại từng đỉnh của các tấm hứng."""
    ghost = _merged(catchers, sc); _color(ghost.data); shade = []
    for k in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"): setattr(ghost, "visible_" + k, False)      # tấm hứng không được che sáng của ai
    goods = _merged(props, sc); _color(goods.data)
    for hidden in (True, False): goods.hide_render = hidden; sc.cycles.samples = samples * 6; _bake(ghost, "VERTEX_COLORS"); shade.append(_smooth(ghost.data, _colors(ghost.data)[:, :3], 3, .07).mean(1))
    ghost.hide_render = True; sc.cycles.samples = samples * 3; _bake(goods, "VERTEX_COLORS"); c = _colors(goods.data)
    if fill: _fill_hidden(goods, (*room, *proxies), c[:, :3])
    for o in (ghost, goods): bpy.data.objects.remove(o)
    return c, np.clip(1 - shade[1] / np.maximum(shade[0], 1e-5), 0, 1)


def _save_map(img, LW, LH, charts, light_range, path):
    """Khử nhiễu tấm ánh sáng, chép viền từng mảnh ra ngoài 2 điểm ảnh, nén căn bậc hai rồi lưu."""
    q = np.empty(LW * LH * 4, np.float32); img.pixels.foreach_get(q); px = q.reshape(LH, LW, 4)[..., :3].copy()

    def pad():
        for (ox, oy), (w, h) in charts:
            px[oy - 2:oy, ox:ox + w] = px[oy, ox:ox + w]; px[oy + h:oy + h + 2, ox:ox + w] = px[oy + h - 1, ox:ox + w]; px[oy - 2:oy + h + 2, ox - 2:ox] = px[oy - 2:oy + h + 2, ox:ox + 1]; px[oy - 2:oy + h + 2, ox + w:ox + w + 2] = px[oy - 2:oy + h + 2, ox + w - 1:ox + w]
    for (ox, oy), (w, h) in charts: r_ = px[oy:oy + h, ox:ox + w]; r_[:] = np.minimum(r_, np.percentile(r_, 99.8) * 1.5 + .01)
    if RAW: np.save(RAW, px.astype(np.float16)); json.dump([[*map(int, a), *map(int, b)] for a, b in charts], open(RAW + ".json", "w"))
    pad(); px[:] = _clean(px); pad(); print("độ sáng lightmap p50/p95/p99.5", np.percentile(px.max(2), [50, 95, 99.5]))
    Image.fromarray((np.sqrt(np.clip(px[::-1] / light_range, 0, 1)) * 255 + .5).astype(np.uint8)).save(path)


def bake_zones(out, glb, lightmap, samples, lights, size, dens, light_range, sky=(0, 0, 0), fill=False, only_map=False):
    """lights(light, aim) đặt đèn. Giá trị lưu là căn bậc hai của (sáng / light_range); shader nhân ngược lại. fill: vá các đỉnh nằm chìm trong vật khác. only_map: chỉ nướng lại tấm ánh sáng của mặt phẳng, không đụng tới tệp glb."""
    LW, LH = size; islands = kit.islands
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = samples; cy.use_denoising = False; cy.max_bounces = 5; cy.diffuse_bounces = 5; cy.caustics_reflective = False; cy.sample_clamp_indirect = 6
    dims = [tuple(int(math.ceil(v * dens * i[2])) + 1 for v in i[:2]) for i in islands]; pos = {}; x = y = row = 2
    for i in sorted(range(len(islands)), key=lambda i: -dims[i][1]):
        w, h = dims[i]
        if x + w + 4 > LW: x = 2; y += row + 4; row = 0
        pos[i] = (x, y); x += w + 4; row = max(row, h)
    print("lightmap cao", y + row, "/", LH); assert y + row < LH
    img = bpy.data.images.new("lm", LW, LH, float_buffer=True, alpha=False); img.colorspace_settings.name = "Non-Color"; mats = {}

    def material(name, lm):
        if name in mats: return mats[name]
        m = mats[name] = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (*kit.COL.get(name[2:], (.2, .2, .2)), 1); bs.inputs["Roughness"].default_value = 1; bs.inputs["Specular IOR Level"].default_value = 0; bs.inputs["Alpha"].default_value = LEAFY.get(name[2:], 1.0); m.use_backface_culling = False
        if lm: n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
        return m

    lit, own, flats, proxies, props, catchers, fades, count = [], [], [], [], [], [], [], {}
    for (zn, mat), d in kit.verts.items():
        if zn == "key": continue
        P, NN, UV = np.vstack(d["P"]), np.vstack(d["N"]), np.vstack(d["UV"]); me = bpy.data.meshes.new(zn + "__" + mat); me.from_pydata([tuple(p) for p in to_blender(P)], [], d["F"])
        li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li); me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[li].ravel()); ob = _finish(me, zn + "__V_" + mat, material("V_" + mat, False), NN, sc)
        if zn == PROXY: proxies.append(ob); continue
        if mat == CONTACT: _color(me); catchers.append(ob); fades.append(UV[:, 0]); continue
        self_lit = bool(d["C"]) or mat in UNLIT; _color(me, np.vstack(d["C"]) if d["C"] else np.ones((len(P), 4)) if self_lit else None); (own if self_lit else props if zn.startswith(PROP) else lit).append(ob); ob.hide_render = self_lit; count[zn] = count.get(zn, 0) + len(P)
    for o in props + catchers: o.hide_render = True
    print("đỉnh theo khu", count)
    lm_uv = lambda isl, loc: (np.asarray(loc, float) * dens * islands[isl][2] + .5 + np.array(pos[isl])) / (LW, LH)
    for zn, mat in sorted({(q[6], q[0]) for q in kit.quads} | {(g["zone"], g["mat"]) for g in kit.grids}):
        P, F, uv, uv2, NN, CC = [], [], [], [], [], []; n = 0
        for m, p, nn, u, isl, loc, z_ in kit.quads:
            if m != mat or z_ != zn: continue
            P.append(np.array(p)); NN.append(np.tile(nn, (4, 1))); F.append((n, n + 1, n + 2, n + 3)); uv.append(np.array(u)); uv2.append(lm_uv(isl, loc)); n += 4
        for g in kit.grids:
            if g["mat"] != mat or g["zone"] != zn: continue
            P.append(g["P"]); NN.append(g["N"]); F += [tuple(i + n for i in f) for f in g["F"]]; uv.append(g["UV"]); uv2.append(lm_uv(g["isl"], g["loc"])); CC.append(g["C"]); n += len(g["P"])
        me = bpy.data.meshes.new(zn + "__L_" + mat); me.from_pydata([tuple(p) for p in to_blender(np.vstack(P))], [], F); li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.vstack(uv)[li].ravel()); me.uv_layers.new(name="UV2").data.foreach_set("uv", np.vstack(uv2)[li].ravel())
        if CC: _color(me, np.vstack(CC))
        flats.append(_finish(me, zn + "__L_" + mat, material("L_" + mat, True), np.vstack(NN), sc)); count[zn] = count.get(zn, 0) + n

    def light(kind, energy, color, **k):
        l = bpy.data.lights.new("l", kind); l.energy = energy; l.color = color; [setattr(l, a, v) for a, v in k.items()]; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); return o

    def aim(o, p, n=None):
        o.location = one(p)
        if n is not None: o.rotation_euler = Vector(one(n)).to_track_quat("-Z", "Z").to_euler()
    lights(light, aim)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    b = sc.render.bake; b.use_pass_color = False; b.use_pass_direct = True; b.use_pass_indirect = True; b.margin = 3; b.use_clear = True
    t0 = time.time(); Lm = _merged(flats, sc, "UV2"); Vm = _merged(lit, sc); _color(Vm.data); print("gộp", round(time.time() - t0), "s"); t0 = time.time()
    _bake(Lm, "IMAGE_TEXTURES"); print("lightmap", round(time.time() - t0), "s"); t0 = time.time(); _save_map(img, LW, LH, [(pos[i], dims[i]) for i in pos], light_range, os.path.join(out, "textures", lightmap)); print("khử nhiễu", round(time.time() - t0), "s"); t0 = time.time()
    if only_map: return None
    cy.samples = samples * 2; _bake(Vm, "VERTEX_COLORS"); print("đỉnh", round(time.time() - t0), "s")
    c = _colors(Vm.data); t0 = time.time()
    if fill: _fill_hidden(Vm, (Lm, *proxies), c[:, :3]); print("vá", round(time.time() - t0), "s"); t0 = time.time()
    if props:
        extra, dark = _bake_props(props, catchers, (Lm, Vm), proxies, sc, samples, fill); c = np.concatenate([c, extra]); lit += props; j = 0; print("đồ theo chương", round(time.time() - t0), "s, bóng đậm nhất", round(float(dark.max()), 2))
        for o, fade in zip(catchers, fades): n = len(fade); q = np.ones((n, 4), np.float32); q[:, :3] = (dark[j:j + n] * fade)[:, None]; o.data.color_attributes[0].data.foreach_set("color", q.ravel()); j += n
    c[:, 3] = 1; k = 0; measured = None
    for o in lit:
        n = len(o.data.vertices); q = c[k:k + n]
        if o.name.startswith("probe__"): measured = q[:, :3].reshape(-1, 6, 4, 3).mean(2); o.data.color_attributes[0].data.foreach_set("color", q.ravel()); k += n; continue
        q[:, :3] = np.sqrt(np.clip(_weld(o.data, _smooth(o.data, q[:, :3])) / light_range, 0, 1)); o.data.color_attributes[0].data.foreach_set("color", q.ravel()); k += n
    for o in (Lm, Vm, *proxies, *[o for o in lit if o.name.startswith("probe__")]): bpy.data.objects.remove(o)
    [o.select_set(o.type == "MESH") for o in sc.objects]
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, glb), use_selection=True, export_yup=True, export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False, export_cameras=False, export_lights=False)
    return measured      # ánh sáng tới sáu phía (+x -x +y -y +z -z) tại các điểm đo của case_props.probes


def export_key(path):
    """Xuất riêng chìa khoá (khu "key")."""
    sc = bpy.context.scene; bpy.ops.object.select_all(action="DESELECT")
    for (zn, mat), d in kit.verts.items():
        if zn != "key": continue
        P, NN, UV = np.vstack(d["P"]), np.vstack(d["N"]), np.vstack(d["UV"]); me = bpy.data.meshes.new(mat); me.from_pydata([tuple(p) for p in to_blender(P)], [], d["F"]); li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li); me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[li].ravel())
        _finish(me, "Key" if mat == "keymetal" else "Scratches", bpy.data.materials.new("K_" + mat), NN, sc).select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_yup=True, export_image_format="NONE", export_animations=False)
