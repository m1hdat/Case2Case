"""Vẽ ảnh lá cành (foliage.png), rồi dựng cây 3D bằng trees.py và chụp lại làm rừng xa (forest.png). Không dùng ảnh ngoài.
Chạy: python make_foliage.py <thư mục src/levels> [số mẫu tia] (cần bpy).
forest.png không phải màu: R = trăng chiếu từ phía người nhìn, G = trăng chiếu từ sau cây, B = trời tối toả đều, A = hình cây."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.abspath(sys.argv[1]), "textures"); rng = np.random.default_rng(24)
S = 3   # vẽ lớn rồi thu nhỏ cho mịn


def layer(w, h): im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def shade(c, k): return tuple(int(np.clip(v * k, 0, 255)) for v in c) + (255,)


def fir_branch(w=512, h=1024):
    im, d = layer(w, h); cx = w * S / 2; H = h * S; back, front = [], []

    def needles(x0, y0, x1, y1, ln, w0):
        L = math.hypot(x1 - x0, y1 - y0); n = int(L / (S * 1.5)); a = math.atan2(y1 - y0, x1 - x0)
        for i in range(n):
            t = (i + rng.random()) / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; k = ln * (1 - .45 * t) * rng.uniform(.75, 1.1)
            for s in (-1, 1): b = a + s * rng.uniform(.5, .95); (back if rng.random() < .5 else front).append((x, y, x + math.cos(b) * k, y + math.sin(b) * k, rng.uniform(.55, 1.25) * (.8 + .5 * t), w0))
    n = 24
    for i in range(n):
        t = i / n; y = H * (1 - .03 - .93 * t); ln = w * S * .47 * (1 - t) ** .62 * np.interp(t, (0, .12, 1), (.55, 1, 1))
        for s in (-1, 1):
            a = -math.pi / 2 + s * rng.uniform(.78, 1.0); L = ln * rng.uniform(.82, 1.05) / math.sin(abs(a + math.pi / 2)) * .92; x1, y1 = cx + math.cos(a) * L, y + math.sin(a) * L; back.append((cx, y, x1, y1, -1, 5 * S * .5)); needles(cx, y, x1, y1, 17 * S, 1.5)
            for q in (.2, .36, .52, .68, .84):
                bx, by = cx + (x1 - cx) * q, y + (y1 - y) * q
                for e in (-1, 1): b = a + e * .62; m = L * .3 * (1.15 - q); needles(bx, by, bx + math.cos(b) * m, by + math.sin(b) * m, 14 * S, 1.4)
    needles(cx, H * .97, cx, H * .02, 18 * S, 1.6); back.append((cx, H, cx, H * .06, -1, 7 * S * .5))
    for grp in (back, front):
        for x0, y0, x1, y1, k, wd in grp: d.line((x0, y0, x1, y1), fill=(74, 58, 44, 255) if k < 0 else shade((62, 84, 62), k), width=max(1, int(wd * S * .85)))
    return im.resize((w, h), Image.LANCZOS)


def twigs(w=512):
    im, d = layer(w, w)

    def go(x, y, a, L, t, k):
        x1, y1 = x + math.cos(a) * L, y + math.sin(a) * L; d.line((x, y, x1, y1), fill=shade((108, 96, 84), rng.uniform(.6, 1.2)), width=max(1, int(t)))
        if k: [go(x + (x1 - x) * q, y + (y1 - y) * q, a + rng.uniform(.2, .75) * s, L * rng.uniform(.5, .78), t * .66, k - 1) for q, s in ((.45, 1), (.7, -1), (1, rng.choice((-1, 1))), (1, rng.choice((-1, 1)) * .3))[: 4 if k > 1 else 3]]
    go(w * S / 2, w * S, -math.pi / 2, w * S * .33, 6.5 * S, 5); return im.resize((w, w), Image.LANCZOS)


def grass(w=512):
    im, d = layer(w, w)
    for i in sorted(range(190), key=lambda _: rng.random()):
        x = w * S * (.5 + rng.normal(0, .15)); L = w * S * rng.uniform(.35, .95) * math.exp(-((x / (w * S) - .5) / .3) ** 2); a = (x / (w * S) - .5) * 1.6 + rng.normal(0, .16); n = 9; k = rng.uniform(.55, 1.25); p = [(x, w * S)]; q = rng.uniform(.3, .9)
        for j in range(n): b = a * (.4 + q * j / n * 1.6); p.append((p[-1][0] + math.sin(b) * L / n, p[-1][1] - math.cos(b) * L / n))
        col = (92, 104, 70) if rng.random() < .75 else (138, 122, 82)
        for j in range(n): d.line((*p[j], *p[j + 1]), fill=shade(col, k * (.45 + .75 * j / n)), width=max(1, int(S * 4.6 * (1 - j / n) ** .7)))
    return im.resize((w, w), Image.LANCZOS)


def bleed(im, col):
    """Đổ màu nền trong suốt cho giống lá để viền không bị đen khi thu nhỏ."""
    a = np.asarray(im).astype(float); al = a[..., 3:] / 255; a[..., :3] = np.where(al > .02, a[..., :3], np.array(col, float)); return Image.fromarray(a.astype(np.uint8), "RGBA")


atlas = Image.new("RGBA", (1024, 1024)); atlas.paste(bleed(fir_branch(), (50, 68, 50)), (0, 0)); atlas.paste(bleed(twigs(), (90, 80, 70)), (512, 0)); atlas.paste(bleed(grass(), (70, 80, 54)), (512, 512)); atlas.save(os.path.join(OUT, "foliage.png")); print("foliage xong")
if len(sys.argv) > 3: sys.exit()

# ---------- chụp cây 3D
import bpy
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "24"]
import manor_kit as kit, trees
from manor_bake import to_blender
CELL = (512, 1024); H_ = 14.0
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(sys.argv[2]); sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = CELL; sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "16"
tex = bpy.data.images.load(os.path.join(OUT, "foliage.png"))


def material(nm):
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); df = nt.nodes.new("ShaderNodeBsdfDiffuse")
    if nm == "bark": df.inputs[0].default_value = (.1, .1, .1, 1); nt.links.new(df.outputs[0], out.inputs[0]); return m
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = tex; bw = nt.nodes.new("ShaderNodeRGBToBW"); g = nt.nodes.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = 5.0; g.use_clamp = True; mixs = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tl = nt.nodes.new("ShaderNodeBsdfTranslucent"); ad = nt.nodes.new("ShaderNodeMixShader"); ad.inputs[0].default_value = .3
    for a, b in ((t.outputs[0], bw.inputs[0]), (bw.outputs[0], g.inputs[0]), (g.outputs[0], df.inputs[0]), (g.outputs[0], tl.inputs[0]), (df.outputs[0], ad.inputs[1]), (tl.outputs[0], ad.inputs[2]), (t.outputs[1], mixs.inputs[0]), (tr.outputs[0], mixs.inputs[1]), (ad.outputs[0], mixs.inputs[2]), (mixs.outputs[0], out.inputs[0])): nt.links.new(a, b)
    return m


mt = {n: material(n) for n in ("foliage", "bark")}; world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True; bg = world.node_tree.nodes["Background"]
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sc.collection.objects.link(sun); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = H_ * 1.03
from mathutils import Vector
cam.location = (0, -40, H_ * .505); cam.rotation_euler = Vector((0, 1, 0)).to_track_quat("-Z", "Y").to_euler(); sheet = np.zeros((CELL[1], CELL[0] * 4, 4), np.float32)
kinds = (lambda: trees.fir(kit.W0, H_, 5, .25, 2.2), lambda: trees.fir(kit.W0, H_, 11, .18, 2.0), lambda: trees.fir(kit.W0, H_, 23, .22, 1.7), lambda: trees.fir(kit.W0, H_, 31, .3, 1.5))
for k, build in enumerate(kinds):
    kit.verts.clear(); build(); obs = []
    for (_, mat), d in kit.verts.items():
        P, UV = np.vstack(d["P"]), np.vstack(d["UV"]); me = bpy.data.meshes.new("t"); me.from_pydata([tuple(p) for p in to_blender(P)], [], d["F"]); li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li); me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[li].ravel()); me.materials.append(mt[mat]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(n) for n in to_blender(np.vstack(d["N"]))]); o = bpy.data.objects.new("t", me); sc.collection.objects.link(o); obs.append(o)
    wide = [np.concatenate([np.array([v.co[a] for v in o.data.vertices]) for o in obs]) for a in (0,)][0]; lo, hi = np.percentile(wide, [.5, 99.5]); fit = min(1, 6.9 / (hi - lo))
    for o in obs: o.location.x = -(lo + hi) / 2 * fit; o.scale = (fit, fit, fit)     # canh giữa ô ảnh, cây xoè quá thì thu lại
    print("cây", k, "tam giác", sum(sum(len(f) - 2 for f in d["F"]) for d in kit.verts.values()))
    for ch, (direction, power, amb) in enumerate((((.28, .85, -.62), 5.0, 0), ((.28, -.85, -.62), 7.0, 0), (None, 0, 1.6))):
        sun.data.energy = power; sun.data.angle = .05; bg.inputs[0].default_value = (amb, amb, amb, 1)
        if direction: sun.rotation_euler = Vector(direction).to_track_quat("-Z", "Z").to_euler()
        p = os.path.join(OUT, "_shot.png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p, check_existing=False); im.colorspace_settings.name = "Non-Color"; a = np.array(im.pixels[:], np.float32).reshape(CELL[1], CELL[0], 4); bpy.data.images.remove(im)
        sheet[:, k * CELL[0]:(k + 1) * CELL[0], ch] = a[..., 0]; sheet[:, k * CELL[0]:(k + 1) * CELL[0], 3] = a[..., 3]
    [bpy.data.objects.remove(o) for o in obs]
os.remove(os.path.join(OUT, "_shot.png")); al = sheet[..., 3:]; print("sáng p50/p95 mỗi kênh", [np.percentile(sheet[..., c][al[..., 0] > .5], [50, 95]).round(3).tolist() for c in range(3)])
# lan màu ra ngoài mép cây
c = sheet[..., :3].copy(); w = (al > .5).astype(np.float32); c *= w
for _ in range(24):
    s = sum(np.roll(c, d, a) for a in (0, 1) for d in (-1, 1)); n = sum(np.roll(w, d, a) for a in (0, 1) for d in (-1, 1)); f = (w < .5) & (n > 0); c = np.where(f, s / np.maximum(n, 1e-6), c); w = np.where(f, 1, w)
sheet[..., :3] = c; Image.fromarray((np.clip(np.dstack([np.sqrt(np.clip(sheet[::-1, :, :3], 0, 1)), sheet[::-1, :, 3]]), 0, 1) * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "forest.png")); print("forest xong")
