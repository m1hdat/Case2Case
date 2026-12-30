"""Dựng các món đồ trên bàn làm việc của Poirot để làm nền và khung cho giao diện, bằng Blender (module bpy 4.5, Cycles).
Chạy: python make_desk.py <thư mục ra> <ảnh ngôi nhà để làm ảnh chụp> [số mẫu] [món...]   (xem JOBS ở cuối tệp)
Mọi món đều nhìn thẳng từ trên xuống (máy thu thanh thì nhìn thẳng mặt trước), đèn bàn ở góc trên bên trái, nên xếp chồng lên nhau vẫn khớp bóng.
Món có nền trong suốt giữ luôn bóng đổ mềm. Chữ do giao diện viết, không có chữ nào nằm trong ảnh."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, "..", "..", "levels", "textures"); FONTS = os.path.join(HERE, "..", "fonts")
OUT, HOUSE = sys.argv[1], sys.argv[2]; SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 96
TMP = os.path.join(OUT, "tmp"); os.makedirs(TMP, exist_ok=True)
rng = np.random.default_rng(1938)


# ---------------------------------------------------------------- vật liệu
def material(name, color, rough=.6, metal=0.0, tex=None, scale=1.0, bump=0.0, bump_scale=300.0, coat=0.0, sheen=0.0, mix=.0, weave=False):
    """Vật liệu Principled: màu trơn hoặc nhân với ảnh; bump là nhiễu mịn (thớ giấy, da, nỉ)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .18; b.inputs["Sheen Weight"].default_value = sheen
    co = t.nodes.new("ShaderNodeTexCoord"); src = None
    if tex:
        i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(tex if os.path.isabs(tex) else os.path.join(TEX, tex), check_existing=True); mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale); t.links.new(co.outputs["UV"], mp.inputs[0]); t.links.new(mp.outputs[0], i.inputs[0])
        x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*color, 1); t.links.new(i.outputs[0], x.inputs[6]); src = x.outputs[2]
    if mix:       # loang màu nhẹ cho giấy, da cũ
        n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 14; n.inputs["Detail"].default_value = 6; t.links.new(co.outputs["Object"], n.inputs["Vector"]); r = t.nodes.new("ShaderNodeMapRange"); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .3, .72, 1 - mix, 1 + mix * .4; t.links.new(n.outputs["Fac"], r.inputs[0])
        x = t.nodes.new("ShaderNodeVectorMath"); x.operation = "SCALE"; t.links.new(r.outputs[0], x.inputs["Scale"])
        if src: t.links.new(src, x.inputs[0])
        else: x.inputs[0].default_value = color
        src = x.outputs[0]
    if src: t.links.new(src, b.inputs["Base Color"])
    if bump:
        n = t.nodes.new("ShaderNodeTexVoronoi" if weave else "ShaderNodeTexNoise"); n.inputs["Scale"].default_value = bump_scale; t.links.new(co.outputs["Object"], n.inputs["Vector"]); u = t.nodes.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .0006; t.links.new(n.outputs[0], u.inputs["Height"]); t.links.new(u.outputs[0], b.inputs["Normal"])
    return m


def picture(name, path, rough=.45, coat=0.0, glow=0.0):
    """Ảnh phủ kín mặt trên của một tấm phẳng (toạ độ UV 0..1)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(path); i.extension = "EXTEND"; t.links.new(i.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .12
    if glow: t.links.new(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow
    return m


# ---------------------------------------------------------------- hình khối (x phải, y lên trên trang, z ra phía mắt nhìn)
def link(me, mat, name="o", smooth=False, bevel=0.0, seg=3):
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if bevel: b = ob.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; w = ob.modifiers.new("w", "WEIGHTED_NORMAL"); w.keep_sharp = False; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return ob


def slab(x, y, z, w, h, d, mat, bevel=.0006, turn=0.0, uv=1.0, bend=0.0, cells=1, corner=0.0):
    """Tấm hộp dẹt tâm (x, y), đáy ở z, dày d; bend: mép vồng lên; corner: cong góc phải dưới."""
    n = cells; X, Y = np.meshgrid(np.linspace(-w / 2, w / 2, n + 1), np.linspace(-h / 2, h / 2, n + 1)); lift = bend * ((X / (w / 2)) ** 2 * .6 + (Y / (h / 2)) ** 2 * .4) + corner * np.clip((X / (w / 2) - Y / (h / 2)) / 2 - .35, 0, 1) ** 2 * 2.4
    top = np.stack([X, Y, lift + d], -1).reshape(-1, 3); low = np.stack([X, Y, lift], -1).reshape(-1, 3); q = lambda i, j: i * (n + 1) + j; N = len(top); F = [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(n) for j in range(n)]
    rim = [q(0, j) for j in range(n + 1)] + [q(i, n) for i in range(1, n + 1)] + [q(n, j) for j in range(n - 1, -1, -1)] + [q(i, 0) for i in range(n - 1, 0, -1)]; G = F + [tuple(N + v for v in f[::-1]) for f in F] + [(rim[k], N + rim[k], N + rim[(k + 1) % len(rim)], rim[(k + 1) % len(rim)])[::-1] for k in range(len(rim))]
    P = np.concatenate([top, low]); me = bpy.data.meshes.new("slab"); me.from_pydata(P.tolist(), [], G); u = me.uv_layers.new(name="UVMap"); li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li); V = P[li]
    u.data.foreach_set("uv", (np.column_stack([V[:, 0] / w + .5, V[:, 1] / h + .5]) if uv == "fit" else np.column_stack([V[:, 0], V[:, 1]]) * uv).ravel()); me.update()
    ob = link(me, mat, "slab", cells > 1, bevel if cells == 1 else 0); ob.location = (x, y, z); ob.rotation_euler.z = math.radians(turn); return ob


def lathe(x, y, z, prof, mat, seg=96, turn=(0, 0, 0)):
    """Vật tròn xoay quanh trục z: prof = [(bán kính, cao)]."""
    P = [(r * math.cos(a), r * math.sin(a), h) for r, h in prof for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)]; F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(prof) - 1) for j in range(seg)]
    me = bpy.data.meshes.new("lathe"); me.from_pydata(P, [], F); me.update(); ob = link(me, mat, "lathe", True); ob.location = (x, y, z); ob.rotation_euler = [math.radians(v) for v in turn]; e = ob.modifiers.new("e", "EDGE_SPLIT"); e.split_angle = math.radians(38); return ob


def tube(points, r, mat, closed=False, smooth=True):
    """Sợi tròn theo đường cong: dây buộc, kẹp giấy, mắt xích."""
    c = bpy.data.curves.new("tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 5; c.resolution_u = 10; s = c.splines.new("NURBS" if smooth else "POLY"); s.points.add(len(points) - 1); [setattr(s.points[i], "co", (*p, 1)) for i, p in enumerate(points)]; s.use_cyclic_u = closed; s.use_endpoint_u = True; s.order_u = 3
    ob = bpy.data.objects.new("tube", c); bpy.context.scene.collection.objects.link(ob); c.materials.append(mat); return ob


def ring(x, y, z, r, thick, mat, tilt=(0, 0, 0), stretch=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=thick, major_segments=40, minor_segments=14, location=(x, y, z), rotation=[math.radians(v) for v in tilt]); o = bpy.context.object; o.scale.x = stretch; o.data.materials.append(mat); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); return o


# ---------------------------------------------------------------- phòng chụp
def start(w, h, span, alpha=False, key=1.0, fill=1.0, lamp=(-.34, .30, .42), dark=(.010, .010, .013), soft=1.0):
    """Cảnh mới: khung w x h điểm ảnh, bề ngang span mét, đèn bàn ấm góc trên trái, trăng lạnh rất nhẹ bên phải."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = sc.cycles; c.device = "CPU"; c.samples = SAMPLES; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 6; r.film_transparent = alpha; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA" if alpha else "RGB"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = span * max(1, w / h) / (w / h) if w < h else span; cam.location = (0, 0, 1.2); sc.camera = cam
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (*dark, 1)
    def area(at, power, color, size, to=(0, 0, 0)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = power; l.color = color; l.size = size; o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    area(lamp, 7.5 * key, (1, .66, .34), .13, (lamp[0] * .25, lamp[1] * .25, 0)); area((.55, -.10, .50), 1.5 * fill, (.40, .56, 1), .5); area((-.05, .12, 1.6), 1.1 * soft, (1, .80, .60), .9); return sc


def catcher():
    """Mặt phẳng chỉ giữ lại bóng đổ, cho món đồ có nền trong suốt."""
    me = bpy.data.meshes.new("catch"); me.from_pydata([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], [], [(0, 1, 2, 3)]); o = link(me, material("catch", (.1, .1, .1))); o.is_shadow_catcher = True


def shoot(name, q=90):
    """Chụp rồi lưu webp."""
    p = os.path.join(TMP, name + ".png"); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); Image.open(p).save(os.path.join(OUT, name + ".webp"), quality=q, method=6); print("chụp", name, flush=True)


def paper_bits():
    return dict(manila=material("manila", (.50, .34, .17), .78, bump=.35, bump_scale=900, mix=.20), sheet=material("sheet", (.74, .68, .55), .8, bump=.2, bump_scale=900, mix=.08), label=material("label", (.82, .76, .62), .7, bump=.15, bump_scale=1200, mix=.08), red=material("red", (.30, .035, .025), .6), string=material("string", (.36, .20, .10), .85, bump=.8, bump_scale=2500), brass=material("brass", (.72, .47, .17), .26, 1.0, bump=.10, bump_scale=700), steel=material("steel", (.55, .55, .56), .22, 1.0), dark=material("dark", (.035, .022, .016), .5))


# ---------------------------------------------------------------- các món
def desk():
    """Mặt bàn gỗ óc chó và tấm lót da xanh thẫm viền chỉ vàng: nền của màn chọn vụ án."""
    start(1920, 1080, 1.10, key=1.9, fill=1.6, lamp=(-.40, .30, .42)); wood = material("wood", (.46, .33, .27), .42, tex="wood.png", scale=2.4, coat=.10, bump=.12, bump_scale=60); slab(0, 0, -.03, 2.2, 1.6, .03, wood, 0)
    green = material("leather", (.018, .052, .036), .46, bump=.55, bump_scale=1150, mix=.25, weave=True); slab(0, -.030, 0, .94, .47, .005, green, .002); gold = material("gold", (.80, .52, .18), .3, 1.0)
    for d, r in ((.016, .00055), (.0205, .00025)):
        a, b = .47 - d, .235 - d; tube([(-a, -b - .030, .0052), (a, -b - .030, .0052), (a, b - .030, .0052), (-a, b - .030, .0052)], r, gold, True, False)
    K = paper_bits(); f = K["brass"]
    # khay bút, lọ mực, bộ ria chải: nằm sát mép trên, chừa giữa bàn cho hồ sơ
    slab(.30, .255, 0, .26, .040, .010, material("ebony", (.022, .014, .010), .28, coat=.5), .004); pen = material("pen", (.012, .012, .014), .16, coat=1.0)
    p = lathe(.20, .256, .016, [(.0001, 0), (.0046, .002), (.0058, .02), (.0058, .085), (.0050, .118), (.0028, .124)], pen, 48, (0, 90, -3)); lathe(.318, .2498, .016, [(.0030, 0), (.0024, .012), (.0003, .024)], f, 32, (0, 90, -3)); lathe(.252, .2532, .016, [(.0063, 0), (.0065, .002), (.0063, .005)], f, 48, (0, 90, -3))
    ink = material("ink", (.010, .016, .040), .08, coat=1.0); lathe(-.345, .252, 0, [(.030, 0), (.031, .004), (.031, .024), (.026, .030), (.015, .032), (.015, .040)], ink, 64); lathe(-.345, .252, .040, [(.017, 0), (.0175, .002), (.0175, .008), (.015, .010), (.0001, .0102)], f, 64)
    shoot("desk", 88)


def _folder(tab, tint):
    K = paper_bits(); m = material("cover", tint, .74, bump=.4, bump_scale=800, mix=.30); W, H = .240, .318
    slab(.004, -.002, 0, W, H, .0022, m, .0008, -.5)
    for i in range(6): slab(rng.uniform(-.001, .005), rng.uniform(-.004, .002), .0022 + i * .0011, W - .012, H - .012, .0009, K["sheet"], .0002, rng.uniform(-.9, .9))
    slab(tab, H / 2 + .006, .0074, .070, .030, .0014, m, .005); slab(0, 0, .0088, W, H, .0022, m, .0008, 0, cells=24, corner=.004)
    slab(0, .098, .0112, .176, .062, .0005, K["label"], .0002)
    for d, r in ((.0040, .00055), (.0064, .00025)):
        a, b = .088 - d, .031 - d; tube([(-a, .098 - b, .0118), (a, .098 - b, .0118), (a, .098 + b, .0118), (-a, .098 + b, .0118)], r, K["red"], True, False)
    return K


def folder_house():
    """Hồ sơ Gorston Hall: bìa giấy ngà, ảnh ngôi nhà cài kẹp thép."""
    start(620, 820, .285, True); catcher(); K = _folder(-.070, (.50, .33, .16)); im = Image.open(HOUSE).convert("L"); w, h = im.size; s = min(w / 1.45, h) * .98; im = im.crop((int(w / 2 - s * .725), int(h / 2 - s / 2), int(w / 2 + s * .725), int(h / 2 + s / 2))).resize((870, 600), Image.LANCZOS); a = np.asarray(im, float) / 255; lo, hi = np.percentile(a, [.5, 99.7]); a = np.clip((a - lo) / (hi - lo), 0, 1) ** .72
    t = np.stack([a ** .92 * .93 + .045, a * .86 + .035, a ** 1.10 * .74 + .025], -1); page = np.ones((660, 930, 3)) * (.90, .85, .74); page[30:630, 30:900] = t; Image.fromarray((np.clip(page, 0, 1) * 255).astype(np.uint8)).save(os.path.join(TMP, "photo.png"))
    slab(.004, -.052, .0125, .192, .1363, .0006, picture("photo", os.path.join(TMP, "photo.png"), .32, .5), 0, -2.2, "fit", .0022, 20); c = K["steel"]; x, y, z = .052, .020, .0135
    tube([(x - .0035, y - .020, z + .0022), (x - .0035, y + .008, z + .0022), (x, y + .0118, z + .0022), (x + .0035, y + .008, z + .0022), (x + .0035, y - .024, z + .0026), (x + .001, y - .0275, z + .0026), (x - .0016, y - .024, z + .0026), (x - .0016, y + .003, z + .0026)], .00058, c); shoot("folder_house")


def folder_closed():
    """Hồ sơ chưa mở: bìa xám nâu, dây buộc chữ thập, ổ khoá đồng nhỏ ở chỗ thắt."""
    start(620, 820, .285, True); catcher(); K = _folder(.070, (.185, .165, .150)); s = K["string"]
    for d in (-.0011, .0011): tube([(-.121, -.052 + d, .0), (-.1205, -.052 + d, .0118), (-.04, -.052 + d, .0122), (.04, -.052 + d, .0122), (.1205, -.052 + d, .0118), (.121, -.052 + d, 0)], .00105, s, False, False); tube([(d, -.160, .0), (d, -.1595, .0118), (d, -.05, .0128), (d, .066, .0122), (d, .0665, .0100)], .00105, s, False, False)
    b = K["brass"]; slab(0, -.074, .0128, .036, .030, .0085, b, .0032); slab(0, -.074, .0213, .029, .023, .0008, material("face", (.60, .38, .13), .34, 1.0), .0005); lathe(0, -.071, .0221, [(.0001, .0006), (.0030, .0006), (.0034, 0)], K["dark"], 32); slab(0, -.0775, .0221, .0022, .0080, .0006, K["dark"], .0002)
    tube([(-.0100, -.062, .0165), (-.0100, -.050, .0165), (-.0085, -.0425, .0165), (0, -.0385, .0165), (.0085, -.0425, .0165), (.0100, -.050, .0165), (.0100, -.062, .0165)], .0023, K["steel"]); shoot("folder_closed")


def folder_done():
    """Hồ sơ khép lại sau khi kết án: bìa ngà để trống cho con dấu và nét chữ."""
    start(900, 1100, .270, True); catcher(); _folder(-.070, (.50, .33, .16)); shoot("folder_done")


def _dial(path, n=1400):
    """Mặt đồng hồ men trắng, số La Mã, vạch phút, mặt giây nhỏ. Không có kim: kim do giao diện vẽ theo giờ trong truyện."""
    im = Image.new("RGB", (n, n), (236, 228, 208)); d = ImageDraw.Draw(im); c = n / 2; R = n / 2; ink = (28, 22, 20)
    for i in range(60):
        a = math.radians(i * 6); s, k = math.sin(a), -math.cos(a); r0, r1, w = (.885, .945, 7) if i % 5 == 0 else (.905, .940, 3); d.line([c + s * R * r0, c + k * R * r0, c + s * R * r1, c + k * R * r1], fill=ink, width=w)
    for r in (.945, .885): d.ellipse([c - R * r, c - R * r, c + R * r, c + R * r], outline=ink, width=2)
    f = ImageFont.truetype(os.path.join(FONTS, "playfair.ttf"), int(n * .108)); f.set_variation_by_axes([600])
    for i, t in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        if i == 6: continue
        q = Image.new("L", (int(n * .30), int(n * .15)), 0); ImageDraw.Draw(q).text((q.width / 2, q.height / 2), t, 255, f, "mm"); q = q.resize((int(q.width * .78), q.height), Image.LANCZOS); q = q.rotate(-i * 30, Image.BICUBIC, True); a = math.radians(i * 30); x, y = c + math.sin(a) * R * .765, c - math.cos(a) * R * .765; im.paste(Image.new("RGB", q.size, ink), (int(x - q.width / 2), int(y - q.height / 2)), q)
    x, y, r = c, c + R * .50, R * .235; d.ellipse([x - r, y - r, x + r, y + r], fill=(228, 219, 197), outline=ink, width=3)
    for i in range(60): a = math.radians(i * 6); r0 = .80 if i % 5 == 0 else .88; d.line([x + math.sin(a) * r * r0, y - math.cos(a) * r * r0, x + math.sin(a) * r * .95, y - math.cos(a) * r * .95], fill=ink, width=3 if i % 5 == 0 else 1)
    a = math.radians(52); d.line([x, y, x + math.sin(a) * r * .78, y - math.cos(a) * r * .78], fill=(30, 36, 70), width=5); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(30, 36, 70)); im.filter(ImageFilter.GaussianBlur(.6)).save(path)


def watch():
    """Đồng hồ quả quýt vỏ vàng, dây xích uốn. Tâm mặt số ở (.5, .59) của ảnh, bán kính mặt số .355 bề ngang."""
    _dial(os.path.join(TMP, "dial.png")); start(760, 1000, .0785, True, key=.75, lamp=(-.22, .24, .34)); catcher(); K = paper_bits(); g = material("gold", (.80, .50, .17), .20, 1.0, bump=.04, bump_scale=400); y0 = -.0093
    lathe(0, y0, 0, [(.0001, 0), (.026, 0), (.0305, .0018), (.0322, .0048), (.0318, .0076), (.0304, .0092), (.0290, .0096), (.0283, .0088), (.0281, .0070)], g, 160); lathe(0, y0, .0069, [(.0001, 0), (.0282, 0)], K["dark"], 96)
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=.0279, fill_type="NGON", location=(0, y0, .0071)); o = bpy.context.object; o.data.materials.append(picture("dial", os.path.join(TMP, "dial.png"), .22, .8))
    lathe(0, y0 + .0325, .0050, [(.0042, 0), (.0042, .0026), (.0036, .0030), (.0036, .0044)], g, 48, (-90, 0, 0))
    for i in range(18): a = i * 20; q = math.radians(a); slab(.0052 * math.sin(q), y0 + .0385, .0050 + .0052 * math.cos(q), .0011, .0056, .0011, g, .0002)
    lathe(0, y0 + .0358, .0050, [(.0001, 0), (.0050, .0002), (.0053, .0010), (.0053, .0046), (.0046, .0056), (.0001, .0058)], g, 64, (-90, 0, 0)); ring(0, y0 + .0445, .0052, .0068, .00105, g, (8, 0, 0))
    P = [Vector((.0010, .0400, .004)), Vector((.0060, .0470, .003)), Vector((.0160, .0478, .0022)), Vector((.0260, .0430, .0020)), Vector((.0330, .0350, .0020)), Vector((.0420, .0300, .0020))]
    pts = []; [pts.append(P[i].lerp(P[i + 1], t)) for i in range(len(P) - 1) for t in np.linspace(0, 1, 60, endpoint=False)]; L, last = [pts[0]], pts[0]
    for p in pts:
        if (p - last).length > .00235: L.append(p); last = p
    for i, (a, b) in enumerate(zip(L, L[1:])): q = math.degrees(math.atan2(b.y - a.y, b.x - a.x)); ring(*((a + b) / 2), .00125, .00036, g, (72 if i % 2 else 12, 0, q), 1.35)
    shoot("watch")


def calendar():
    """Lịch xé để bàn: tấm gỗ sẫm, kẹp đồng, xấp giấy. Tờ trên cùng để trống cho giao diện viết ngày."""
    start(760, 900, .172, True, key=1.05); catcher(); K = paper_bits(); wood = material("wood", (.42, .22, .13), .3, tex="wood.png", scale=6, coat=.5); slab(0, 0, 0, .148, .180, .0060, wood, .0025); y = -.010
    for i in range(14): slab(rng.uniform(-.0004, .0004), y + rng.uniform(-.0005, .0003), .006 + i * .0009, .122, .140, .0008, K["sheet"], .0001, rng.uniform(-.25, .25))
    slab(0, y, .0188, .122, .140, .0004, K["label"], 0, 0, cells=24, corner=.0045); slab(0, .0665, .0192, .130, .0150, .0026, K["brass"], .0014)
    for x in (-.046, .046): lathe(x, .0665, .0218, [(.0001, .0018), (.0022, .0014), (.0034, 0)], K["brass"], 40)
    shoot("calendar")


def leaf():
    """Một tờ lịch đã xé rời."""
    start(560, 660, .140, True, key=1.05); catcher(); K = paper_bits(); slab(0, 0, .002, .122, .140, .0004, K["label"], 0, 0, bend=.004, cells=24, corner=.010); shoot("leaf")


def radio():
    """Mặt trước máy thu thanh gỗ óc chó: loa bọc vải và nan gỗ xoè bên trái, ô kính sáng đèn bên phải để đặt các mục cài đặt."""
    start(1920, 1080, 1.00, key=2.6, fill=1.3, lamp=(-.40, .46, .50)); wood = material("wood", (.52, .36, .28), .34, tex="wood.png", scale=2.6, coat=.35, bump=.05, bump_scale=50); dark = material("dark", (.20, .10, .060), .28, tex="wood.png", scale=3.0, coat=.8); brass = paper_bits()["brass"]
    slab(0, 0, -.05, 1.3, .9, .05, wood, 0); slab(0, .292, 0, 1.2, .022, .012, dark, .005); slab(0, -.292, 0, 1.2, .022, .012, dark, .005)
    # loa: vải dệt sau nan gỗ xoè
    cloth = material("cloth", (.32, .185, .075), .85, bump=1.0, bump_scale=420, weave=True, mix=.18); X, Y, R = -.322, .030, .148; lathe(X, Y, .001, [(.0001, 0), (R, 0)], cloth, 128); lathe(X, Y, 0, [(R - .002, 0), (R - .002, .016), (R + .006, .021), (R + .017, .017), (R + .021, 0)], dark, 128); lathe(X, Y, 0, [(R + .023, 0), (R + .0245, .004), (R + .026, 0)], brass, 128)
    for a in np.linspace(-60, 60, 7): q = math.radians(90 - a); L = 2 * (R + .004) * math.cos(math.radians(a)); slab(X + math.cos(q) * L * .5, Y - R * .98 + math.sin(q) * L * .5, .004, L, .0095, .011, dark, .003, 90 - a)
    lathe(X, Y - R + .006, .002, [(.034, 0), (.034, .016), (.030, .020), (.0001, .0205)], dark, 64)
    for x in (-.415, -.322, -.229): lathe(x, -.205, 0, [(.031, 0), (.031, .003), (.028, .005)], brass, 80); lathe(x, -.205, .005, [(.0245, 0), (.0235, .017), (.0215, .020), (.0001, .0212)], material("knob", (.030, .014, .010), .16, coat=1.0), 80); slab(x + .0070, -.1965, .0245, .0016, .013, .0010, material("dot", (.80, .72, .55), .5), .0004, -39)
    # ô kính: viền đồng, nền ngà sáng từ phía sau
    n = Image.new("RGB", (1200, 860)); g = np.zeros((860, 1200, 3)); yy, xx = np.mgrid[0:860, 0:1200]; v = 1 - .17 * np.abs(xx / 600 - 1) ** 2.4 - .16 * np.abs(yy / 430 - 1) ** 2.2; g[:] = (.90, .80, .60); g *= v[..., None]; Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(os.path.join(TMP, "glass.png"))
    x0, y0, w, h = .152, 0, .604, .470; slab(x0, y0, 0, w + .034, h + .034, .010, dark, .006); slab(x0, y0, .0085, w + .014, h + .014, .0040, brass, .002); slab(x0, y0, .0110, w, h, .0020, picture("glass", os.path.join(TMP, "glass.png"), .30, .25, .42), 0, 0, "fit"); shoot("radio", 88)


def baize():
    """Mặt bàn nỉ xanh dưới đèn: nền của màn chỉ mặt hung thủ."""
    start(1920, 1080, .92, key=.62, fill=.7, lamp=(-.04, .05, .36), soft=.12); slab(0, 0, -.01, 1.5, 1.1, .01, material("baize", (.010, .046, .028), .95, bump=.7, bump_scale=1500, sheen=.18, mix=.06), 0); wood = material("wood", (.46, .22, .13), .26, tex="wood.png", scale=2.6, coat=.8); slab(0, -.268, -.006, 1.5, .050, .018, wood, .007); slab(0, .268, -.006, 1.5, .050, .018, wood, .007); tube([(-.7, -.2415, .0005), (.7, -.2415, .0005)], .0011, paper_bits()["brass"]); tube([(-.7, .2415, .0005), (.7, .2415, .0005)], .0011, paper_bits()["brass"]); shoot("baize", 88)


def blotter():
    """Tấm da nâu sẫm và khăn lụa: nền của màn tạm dừng, tối hơn hẳn mặt bàn chọn hồ sơ."""
    start(1920, 1080, .74, key=.50, fill=1.5, lamp=(-.26, .14, .46), soft=.25); slab(0, 0, -.01, 1.4, 1.0, .01, material("hide", (.040, .017, .012), .50, bump=.6, bump_scale=760, mix=.35, weave=True), 0); st = material("stitch", (.42, .25, .11), .8)
    for y in (-.176, .176):
        tube([(-.7, y * 1.028, -.0003), (.7, y * 1.028, -.0003)], .0011, material("seam", (.018, .008, .006), .6))
        for x in np.arange(-.60, .60, .0092): slab(x, y, 0, .0060, .0011, .0007, st, .0004)
    shoot("blotter", 88)


JOBS = dict(desk=desk, folder_house=folder_house, folder_closed=folder_closed, folder_done=folder_done, watch=watch, calendar=calendar, leaf=leaf, radio=radio, baize=baize, blotter=blotter)
for name in (sys.argv[4:] or JOBS): JOBS[name]()
