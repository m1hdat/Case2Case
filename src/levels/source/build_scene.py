"""Sinh vật liệu .tres, gorston_hall.tscn và player.tscn. Màn chơi (main.tscn) và giao diện thì sửa thẳng trong Godot.
Chạy sau build_manor.py và build_grounds.py: python build_scene.py <thư mục src>"""
import sys, os, math, json
SRC = sys.argv[1]
pts = json.load(open(os.path.join(SRC, "levels/source/points.json"), encoding="utf-8"))
out = json.load(open(os.path.join(SRC, "levels/source/grounds.json"), encoding="utf-8"))   # ngoài trời, từ build_grounds.py


class Scene:
    def __init__(s): s.ext, s.sub, s.nodes, s.n = [], [], [], 0
    def E(s, t, p): i = f"e{len(s.ext)+1}"; s.ext.append(f'[ext_resource type="{t}" path="res://src/{p}" id="{i}"]'); return f'ExtResource("{i}")'
    def S(s, t, **k): s.n += 1; i = f"{t}_{s.n}"; s.sub.append(f'[sub_resource type="{t}" id="{i}"]\n' + "".join(f"{a.replace('__','/')} = {b}\n" for a, b in k.items())); return f'SubResource("{i}")'
    def node(s, name, t=None, parent=None, inst=None, groups=None, **k):
        h = f'[node name="{name}"' + (f' type="{t}"' if t else "") + (f' parent="{parent}"' if parent is not None else "") + (f' groups=["{groups}"]' if groups else "") + (f" instance={inst}" if inst else "")
        s.nodes.append(h + "]\n" + "".join(f"{a.replace('__','/')} = {b}\n" for a, b in k.items()))
    def save(s, p, head="[gd_scene format=3]"): open(os.path.join(SRC, p), "w", encoding="utf-8", newline="\n").write(head + "\n\n" + "\n".join(s.ext) + "\n\n" + "\n".join(s.sub) + "\n" + "\n".join(s.nodes))


def V(*a): return "Vector3(%s)" % ", ".join(f"{x:.5g}" for x in a)
def T(p, rx=0, ry=0, sc=1.0):
    cx, sx, cy, sy = [f(math.radians(a)) for a in (rx, ry) for f in (math.cos, math.sin)]
    M = [[cy, sy * sx, sy * cx], [0, cx, -sx], [-sy, cy * sx, cy * cx]]
    return "Transform3D(%s)" % ", ".join(f"{x:.6g}" for x in [M[i][j] * sc for i in range(3) for j in range(3)] + list(p))


# ---------- vật liệu: ảnh, màu nhân, nhám, kim loại, độ bóng xiên
M = dict(wood=("wood", (1.12, 1.2, 1.12), .42, 0, .9), parquet=("parquet", (1.1, 1.1, 1.0), .32, 0, 1.0), marble=("marble", (1, .97, .92), .16, 0, 1.4), wall_red=("wall_red", (1.0, 1.35, 1.25), .8, 0, .25),
         wall_green=("wall_green", (1.35, 1.3, 1.3), .8, 0, .25), plaster=("plaster", (1, .96, .88), .9, 0, .1), stone=("stone", (1, .95, .87), .75, 0, .3), velvet=("fabric", (.44, .045, .055), .95, 0, 1.6),
         bedding=("fabric", (.9, .84, .72), .95, 0, .5), leather=("fabric", (.27, .10, .055), .45, 0, 1.0), carpet=("fabric", (.42, .06, .06), .95, 0, .8), rug=("rug", (1, .96, .92), .95, 0, .3),
         brass=(None, (.86, .60, .27), .3, .85, .8), iron=(None, (.09, .085, .08), .45, .6, .6), wax=(None, (.95, .87, .68), .5, 0, .4), pine=("fabric", (.05, .15, .075), .9, 0, .5), painting=("paintings", (1, 1, 1), .4, 0, .3), gilt=("stone", (1.18, .80, .36), .4, .6, .8),
         brick=("stone", (.24, .15, .12), .95, 0, 0), dial=(None, (.88, .82, .66), .5, 0, .3), wool=("fabric", (.155, .15, .17), .95, 0, 1.2), tweed=("fabric", (.36, .26, .16), .95, 0, .8), wall_gold=("wall_gold", (1.05, 1.0, .95), .6, .15, .5), wall_blue=("wall_blue", (1.25, 1.3, 1.35), .8, 0, .3), wall_sage=("wall_sage", (1, 1, .97), .8, 0, .25),
         silk_blue=("fabric", (.10, .17, .40), .7, 0, 1.4), silk_gold=("fabric", (.72, .50, .20), .6, 0, 1.2), ebony=(None, (.02, .018, .018), .3, 0, 1.6), statue=("plaster", (1.25, 1.28, 1.35), .45, 0, .5), shade=("fabric", (1.0, .74, .42), .9, 0, .2), runner=("runner", (1, .96, .92), .95, 0, .3), bauble=(None, (.72, .05, .05), .15, .5, 1.6), bauble_blue=(None, (.05, .11, .50), .15, .5, 1.6),
         masonry=("masonry", (.86, .84, .84), .9, 0, .25), slate=("slate", (.95, 1, 1.05), .55, 0, 1.3), flagstone=("flagstone", (.95, .95, .95), .7, 0, .9), yew=("yew", (1.15, 1.15, 1.1), .95, 0, .15), palette=("palette", (1, 1, 1), .5, 0, .5), pond_bed=("flagstone", (.16, .22, .2), .8, 0, 0), curtain=("fabric", (.75, .6, .42), .95, 0, .2), lily=("lily", (1, 1, 1), .6, 0, .3),
         rubber=(None, (.80, .27, .34), .42, 0, .7), splinter=("wood", (2.7, 2.3, 1.8), .8, 0, .1), scuff=(None, (.05, .032, .022), .95, 0, 0), family=("family", (1, 1, 1), .42, 0, .35),
         paper_rose=("paper_rose", (1.05, .98, .94), .8, 0, .25), paper_stripe=("paper_stripe", (1.12, 1.04, .84), .8, 0, .25), paper_blue=("paper_stripe", (.56, .74, 1.02), .8, 0, .25), paper_leaf=("paper_leaf", (1.05, 1.08, 1.0), .8, 0, .25), paper_nursery=("paper_nursery", (1, .98, .92), .85, 0, .2),
         tile_floor=("tile_floor", (1, .98, .94), .26, 0, 1.0), tile_wall=("tile_wall", (1, 1, .97), .18, 0, 1.0), enamel=(None, (.90, .88, .80), .2, 0, 1.1), copper=(None, (.80, .37, .20), .3, .8, .9), silver=(None, (.80, .80, .78), .24, .85, 1.0), baize=("fabric", (.05, .32, .15), .95, 0, .5),
         silk_green=("fabric", (.12, .33, .19), .7, 0, 1.3), silk_rose=("fabric", (.70, .30, .30), .65, 0, 1.3), trinket=("trinkets", (1, 1, 1), .5, 0, .45))
FLAT = ("marble", "parquet", "plaster", "wall_red", "wall_green", "wall_gold", "wall_blue", "wall_sage", "rug", "runner", "paper_rose", "paper_stripe", "paper_blue", "paper_leaf", "paper_nursery", "tile_floor", "tile_wall")
NORMALS = {"paper_rose", "paper_stripe", "paper_leaf", "paper_nursery", "tile_floor", "tile_wall", "wall_gold", "wall_blue", "wall_sage", "wood", "parquet", "marble", "wall_red", "wall_green", "plaster", "stone", "fabric", "masonry", "slate", "flagstone", "yew"}
OUTDOOR_ONLY = ("masonry", "slate", "flagstone", "yew", "palette", "pond_bed", "curtain", "lily")
def shader_res(path, shader, tex=(), **p):
    r = Scene(); q = {"shader": r.E("Shader", f"levels/materials/{shader}.gdshader")}; q.update({"shader_parameter/" + a: b for a, b in p.items()}); q.update({"shader_parameter/" + a: r.E("Texture2D", f"levels/textures/{f}.png") for a, f in tex}); r.nodes = ["[resource]\n" + "".join(f"{a} = {b}\n" for a, b in q.items())]; r.save(f"levels/materials/{path}.tres", '[gd_resource type="ShaderMaterial" format=3]')
def surface(path, name, lit, outdoor):
    tex, tint, rough, metal, sheen = M[name]; maps = [("albedo_tex", tex)] if tex else []; p = dict(tint="Color(%s, 1)" % ", ".join(map(str, tint)), roughness=rough, metallic=metal, sheen=sheen, use_light_tex="true" if lit else "false")
    if tex in NORMALS: maps.append(("normal_tex", tex + "_n"))
    else: p.update(normal_depth=0.0, relief=0.0)
    if lit: maps.append(("light_tex", "lightmap_grounds" if outdoor else "lightmap"))
    if outdoor: p.update(bake_range=1.6, moon_gloss={"slate": .12, "flagstone": .3, "stone": .12, "palette": .3, "iron": .4, "lily": .05}.get(name, 0.0))
    shader_res(path, "grounds" if outdoor else "manor", maps, **p)
for name in M:
    if name in OUTDOOR_ONLY: continue
    surface("v_" + name, name, False, False)
    if name in FLAT: surface("l_" + name, name, True, False)
SPECIAL = dict(l_ground=("ground", [("grass_tex", "grass"), ("grass_normal", "grass_n"), ("gravel_tex", "gravel"), ("gravel_normal", "gravel_n"), ("woods_tex", "forest_floor"), ("noise_tex", "sky_noise"), ("light_tex", "lightmap_grounds")], {}), v_foliage=("foliage", [("albedo_tex", "foliage")], dict(tint="Color(1.25, 1.16, 1.2, 1)")), v_twigs=("twigs", [("albedo_tex", "foliage")], dict(tint="Color(0.8, 0.8, 0.85, 1)", sway=.03)),
               v_bark=("bark", [("albedo_tex", "bark")], dict(sway=0.0)), v_forest=("forest", [("forest_tex", "forest")], {}), v_ridge=("ridge", [("canopy_tex", "yew"), ("noise_tex", "sky_noise")], {}), v_night_sky=("night_sky", [("noise_tex", "sky_noise")], {}), v_water=("water", [("noise_tex", "sky_noise")], dict(probe_origin=V(out["pond_box"][0], out["water"] + .9, out["pond_box"][1]))),
               v_fish=("fish", [], dict(pond="Vector4(%s)" % ", ".join(map(str, out["pond_box"])))), v_glass=("glass", [], {}))
for name in out["materials"]:
    if name in SPECIAL: sh, tx, p = SPECIAL[name]; shader_res("g" + name, sh, tx, **p)
    else: surface("g" + name, name[2:], name[0] == "l", True)
shader_res("v_glass", "glass"); shader_res("v_contact", "contact"); shader_res("v_fir", "manor_leaf", [("albedo_tex", "foliage")], tint="Color(1.5, 1.42, 1.3, 1)", roughness=.8, sheen=.2, normal_depth=0.0, relief=0.0)
f, = [q for q in pts["fires"] if q["zone"] == "simeon"]; shader_res("v_blood", "blood", [("noise_tex", "sky_noise")], hearth=V(f["p"][0], f["p"][1] + .2, f["p"][2]), hearth_half=f"Vector2({f['w']}, 0.55)")     # máu soi lửa của lò sưởi trong phòng
def mirror(path, zone, facing):      # gương soi lại ảnh căn phòng do capture_mirror.gd chụp
    (x0, x1, y0, y1, z0, z1), = pts["bounds"][zone]; shader_res(path, "mirror", [("room_tex", "mirror_" + zone)], room_min=V(x0, y0, z0), room_max=V(x1, y1, z1), eye=V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), facing=V(*facing))
mirror("v_mirror", "pilar", (0, 0, -1)); [mirror("v_mirror_" + z, z, n) for z, n in pts["mirrors"].items()]
r = Scene(); tx = r.E("Texture2D", "levels/textures/stone.png"); r.nodes = [f"[resource]\nalbedo_color = Color(0.5, 0.37, 0.22, 1)\nalbedo_texture = {tx}\nmetallic = 0.55\nroughness = 0.55\nroughness_texture = {tx}\nemission_enabled = true\nemission = Color(0.13, 0.085, 0.045, 1)\nuv1_triplanar = true\nuv1_scale = Vector3(2, 2, 2)\n"]; r.save("levels/materials/k_keymetal.tres", '[gd_resource type="StandardMaterial3D" format=3]')
r = Scene(); r.nodes = ["[resource]\nalbedo_color = Color(0.95, 0.88, 0.72, 1)\nmetallic = 0.4\nroughness = 0.3\nemission_enabled = true\nemission = Color(0.26, 0.22, 0.16, 1)\n"]; r.save("levels/materials/k_scratch.tres", '[gd_resource type="StandardMaterial3D" format=3]')

# ---------- nhà
X, ZS, ZN, U, H, GZ, SX, SZ0 = 7, 8, -7, 4, 8.4, -3.6, 4.4, 4.6
RX, RZ0, RZ1, RH, DW, DH = 4.5, -7.2, -13.2, 7.8, .65, 2.3
h = Scene(); manor = h.E("PackedScene", "levels/manor.glb"); keymodel = h.E("PackedScene", "interaction/items/key.glb"); insp = h.E("Script", "interaction/inspectable.gd"); flick = h.E("Script", "effects/fire_light.gd")
house = h.E("Script", "levels/mansion.gd"); swing = h.E("Script", "levels/swing_door.gd"); grounds = h.E("PackedScene", "levels/grounds.glb")
pts["bounds"].update(out["bounds"])
aabb = lambda b: "AABB(%s)" % ", ".join(f"{v:.5g}" for v in (b[0], b[2], b[4], b[1] - b[0], b[3] - b[2], b[5] - b[4]))      # từ (x0, x1, y0, y1, z0, z1)
boxes_ = ", ".join(f'{aabb(b)}: &"{z}"' for z, l in pts["bounds"].items() for b in l)
names = lambda l: "PackedStringArray(%s)" % ", ".join(f'"{n}"' for n in l)
views = lambda d: "Dictionary[StringName, PackedStringArray]({%s})" % ", ".join(f'&"{z}": {names(l)}' for z, l in d.items())
WINDOWS = {**{z: ("front", "sky") for z in ("hall", "dining", "simeon", "study", "west_a", "pantry", "ballroom", "back_stairs", "guest_hall", "stephen", "poirot")}, **{z: ("garden", "fountain", "sky") for z in ("drawing", "music", "kitchen", "billiard", "nursery", "alfred", "george", "david", "harry")}, "garden": ("fountain", "sky")}   # cửa sổ mỗi khu nhìn ra đâu
STANDING = {"garden": ("facade", "drawing", "music")}
FLOORS = {**{z: "wood" for z in pts["bounds"]}, "hall": "stone", "kitchen": "stone", "bath_a": "stone", "bath_b": "stone", "garden": "grass"}   # mặt sàn mỗi khu; chỗ khác đi thì ghi ở PATCHES: (x0, x1, y0, y1, z0, z1), mặt sàn
PATCHES = [((x0, x1, y0 - .2, y0 + .3, z0, z1), "carpet") for _, x0, x1, y0, _, z0, z1 in pts["rugs"]] + [((4.95, 6.45, -.1, 4.3, -3.6, 4.7), "carpet"), ((4.4, 7, .1, 4.3, -3.6, 4.7), "wood"), ((-7, 7, 3.7, 4.9, -7, -3.5), "wood"), ((-1, 2.4, -1, .3, -24.6, -22.4), "stone"), ((-16.8, 18.4, -.4, .6, -22.7, -15.7), "stone"), ((-.45, 1.85, -2.2, 0, -37.5, -23.6), "gravel"), ((-8, 9.4, -2.2, 0, -44.2, -30.8), "gravel")]
PROPS = dict(prop_body="simeon", prop_ball_left="hall", prop_ball_right="hall", prop_ball_fallen="east", prop_balloons="drawing", prop_name_card="guest_hall")   # đồ chỉ có mặt ở một số chương, khu chứa nó
LINKS, SIGHT, DEPTH = [tuple(l) for l in pts["links"]], pts["sight"], 3      # lối đi không có cửa; khu nào thấy khu nào (manor_sight.py dò bằng tia); số cửa mở liên tiếp có thể nhìn xuyên qua
near = {z: set() for z in pts["bounds"]}
for a_, b_ in [*LINKS, *((d["a"], d["b"]) for d in pts["doors"])]: near[a_].add(b_); near[b_].add(a_)


def around(z, depth=DEPTH):
    """Các khu cách khu này không quá chừng ấy lối đi."""
    seen = edge = {z}
    for _ in range(depth): edge = {n for e in edge for n in near[e]} - seen; seen = seen | edge
    return seen - {z}


BLIND = {z: sorted(around(z) - (set(SIGHT[z]) | {"garden"} if z in SIGHT else {"passage", "hall"})) for z in pts["bounds"]}      # thông với nhau nhưng đứng ở khu đầu không bao giờ thấy khu sau
links = ", ".join('PackedStringArray("%s", "%s")' % l for l in LINKS)


def share_layers(reach=9.0, depth=DEPTH):
    """Xếp mỗi khu vào một trong 20 lớp hiển thị. Hai khu có lúc cùng được vẽ và ở trong tầm với của đèn thì phải khác lớp, để đèn phòng này không rọi sang phòng kia."""
    zones = [*pts["bounds"], *out["view_only"]]; clash = {z: set() for z in zones}
    def gap(a, b):
        if a not in pts["bounds"] or b not in pts["bounds"]: return 0.0      # cảnh ngoài trời trải khắp nơi
        return min(math.sqrt(sum(max(0, p[2 * k] - q[2 * k + 1], q[2 * k] - p[2 * k + 1]) ** 2 for k in range(3))) for p in pts["bounds"][a] for q in pts["bounds"][b])
    for z in zones:
        seen = edge = {z}
        for _ in range(depth): edge = {n for e in edge for n in near.get(e, ())} - seen - set(BLIND.get(z, ())); seen = seen | edge
        seen = seen | {w for s in seen for w in WINDOWS.get(s, ())} | set(STANDING.get(z, ()))
        for a in seen: clash[a] |= {b for b in seen if b != a and gap(a, b) < reach}
    layer = {}
    for z in sorted(zones, key=lambda z: (-len(clash[z]), z)): layer[z] = next(i for i in range(99) if i not in {layer.get(o) for o in clash[z]})
    assert max(layer.values()) < 20, "hết lớp hiển thị"; print("dùng", max(layer.values()) + 1, "lớp hiển thị cho", len(zones), "khu"); return layer


LAYER = share_layers()
h.node("GorstonHall", "Node3D", script=house, zone_boxes="Dictionary[AABB, StringName]({%s})" % boxes_, zone_layers="Dictionary[StringName, int]({%s})" % ", ".join(f'&"{z}": {i}' for z, i in LAYER.items()), blind_views=views({z: l for z, l in BLIND.items() if l}), sight_depth=DEPTH, open_links=f"Array[PackedStringArray]([{links}])", view_only_zones=names(out["view_only"]), window_views=views(WINDOWS), standing_views=views(STANDING), prop_zones="Dictionary[StringName, StringName]({%s})" % ", ".join(f'&"{a}": &"{b}"' for a, b in PROPS.items()), zone_floors="Dictionary[StringName, StringName]({%s})" % ", ".join(f'&"{a}": &"{b}"' for a, b in FLOORS.items()), floor_patches="Dictionary[AABB, StringName]({%s})" % ", ".join('%s: &"%s"' % (aabb(b), s) for b, s in PATCHES)); h.node("Manor", None, ".", inst=manor); h.node("Grounds", None, ".", inst=grounds)
h.node("Collision", "StaticBody3D", ".")
def basis(R, p): return "Transform3D(%s)" % ", ".join(f"{v:.6g}" for v in [*R[0], *R[1], *R[2], *p])
def solid(name, a, b, par="Collision"): h.node(name, "CollisionShape3D", par, transform=T([(p + q) / 2 for p, q in zip(a, b)]), shape=h.S("BoxShape3D", size=V(*[abs(q - p) for p, q in zip(a, b)])))
boxes = {}
for i, b in enumerate(pts["solids"] + out["solids"]):   # tường, sàn, đồ đạc do build_manor.py xuất ra
    k = tuple(b["s"]); boxes[k] = boxes.get(k) or h.S("BoxShape3D", size=V(*k)); h.node(f"{b['zone']}_{i}", "CollisionShape3D", "Collision", transform=basis(b["R"], b["c"]), shape=boxes[k])
l_ = out["lawn"]; h.node("Lawn", "CollisionShape3D", "Collision", transform=T((l_["x"] + (l_["w"] - 1) / 2, 0, l_["z"] + (l_["d"] - 1) / 2)), shape=h.S("HeightMapShape3D", map_width=l_["w"], map_depth=l_["d"], map_data="PackedFloat32Array(%s)" % ", ".join(f"{v:.4g}" for v in l_["y"])))
def convex(name, P): h.node(name, "CollisionShape3D", "Collision", shape=h.S("ConvexPolygonShape3D", points="PackedVector3Array(%s)" % ", ".join(f"{v:.5g}" for p in P for v in p)))
convex("Pond", [(p[0], p[1] + dy, p[2]) for p in out["pond"] for dy in (-1, 1.5)]); cx, w_, y1, z1, y0, z0 = out["ramp"]; convex("GardenSteps", [(cx + s * w_, y, z) for s in (-1, 1) for y, z in ((y1, z1), (y0, z0), (y0 - .5, z0), (y0 - .5, z1))])
h.node("Doors", "Node3D", "."); seal = h.S("StandardMaterial3D", shading_mode=0, cull_mode=2, disable_fog="true", albedo_color="Color(0.012, 0.007, 0.004, 1)")
for d in pts["doors"]:
    h.node(d["name"], "Node3D", "Doors", transform=basis(d["R"], d["p"]), script=swing, zone_a='&"%s"' % d["a"], zone_b='&"%s"' % d["b"])
    for l in d["leaves"]:
        R_ = [[sum(d["R"][k][i] * l["R"][k][j] for k in range(3)) for j in range(3)] for i in range(3)]; q = [l["p"][k] - d["p"][k] for k in range(3)]; tag = "LR"[l["side"] > 0]
        h.node(tag, "AnimatableBody3D", f"Doors/{d['name']}", transform=basis(R_, [sum(d["R"][k][i] * q[k] for k in range(3)) for i in range(3)]), sync_to_physics="false", metadata__side=float(l["side"]), metadata__width=l["w"])
        solid("Shape", (0, 0, -.03), (l["w"], l["h"], .03), f"Doors/{d['name']}/{tag}")
    wide, tall = sum(l["w"] + .008 for l in d["leaves"]), d["leaves"][0]["h"]
    h.node("Seal", "MeshInstance3D", f"Doors/{d['name']}", transform=T((0, tall / 2, 0)), cast_shadow=0, mesh=h.S("QuadMesh", size=f"Vector2({wide + .02:.4g}, {tall + .02:.4g})"), material_override=seal)   # nằm trong lòng cánh cửa, bịt các khe
[convex(f"BackStairRamp{i+1}", P) for i, P in enumerate(pts["ramps"])]
for i, x in enumerate((-6.55, -2.3, 2.3)): solid(f"Column{i+1}", (x - .25, 0, GZ - .53), (x + .25, U - .3, GZ - .03))
run = (SZ0 - GZ) / 22; rp = []
for x in (SX, X): rp += [x, 0, SZ0 + run, x, U, GZ, x, 0, GZ]
h.node("StairRamp", "CollisionShape3D", "Collision", shape=h.S("ConvexPolygonShape3D", points="PackedVector3Array(%s)" % ", ".join(f"{p:.5g}" for p in rp)))
A = math.degrees(math.atan2(U, SZ0 - GZ)); L = math.hypot(U, SZ0 - GZ)
h.node("StairRail", "CollisionShape3D", "Collision", transform=T((SX + .03, U / 2 + .55, (SZ0 + GZ) / 2), rx=A), shape=h.S("BoxShape3D", size=V(.1, 1.1, L)))
solid("StairNewel", (SX - .1, 0, SZ0), (SX + .15, 1.4, SZ0 + .22))
def round_(name, p, r, hh): h.node(name, "CollisionShape3D", "Collision", transform=T((p[0], p[1] + hh / 2, p[2])), shape=h.S("CylinderShape3D", radius=r, height=hh))
round_("Tree", (2.75, 0, -.8), 1.38, 4); round_("ArmchairA", (-4.3, 0, 2.5), .46, 1.1); round_("ArmchairB", (-4.3, 0, -.5), .46, 1.1); round_("SideTable", (-4.75, 0, 3.45), .35, .8)
solid("Clock", (4.0, 0, ZN), (4.6, 2.3, ZN + .45)); solid("Console", (-3.25, 0, ZN), (-1.95, .9, ZN + .5))
def room_solid(name, a, b): solid(name, (-11.8 - a[0], a[1], -5.2 - a[2]), (-11.8 - b[0], b[1], -5.2 - b[2]))   # toạ độ riêng của phòng Simeon, xem SIM trong build_manor.py
room_solid("Bed", (2.1, U, -11.75), (RX, U + 2.5, -9.65)); room_solid("BedTable", (3.68, U, -9.48), (4.3, U + .7, -8.9)); room_solid("FireChair", (-2.75, U, -9), (-1.95, U + 1.1, -8.2))
# Cánh cửa mở vào trong, mặt có chìa quay về phía lò sưởi
h.node("Door", "StaticBody3D", ".", transform=T((-11.8 + DW, U, -5.2 - RZ0 + .03), ry=270)); solid("LeafShape", (0, 0, -.03), (2 * DW - .02, DH, .03), "Door")
h.node("Key", "Area3D", "Door", transform=T((1.15, 1.0, -.045)), script=insp, item_id='"ev_key"', display_name='"Chìa khoá phòng Simeon"')
h.node("Model", None, "Door/Key", inst=keymodel, transform=T((0, 0, 0), ry=-90, sc=.14)); h.node("TouchShape", "CollisionShape3D", "Door/Key", transform=T((0, 0, -.05)), shape=h.S("BoxShape3D", size=V(.26, .26, .18)))
# hiệu ứng
h.node("Effects", "Node3D", ".")
noise = h.S("NoiseTexture2D", width=256, height=256, seamless="true", noise=h.S("FastNoiseLite", noise_type=3, frequency=.022, fractal_octaves=4)); fsh = h.E("Shader", "effects/fire.gdshader"); gsh = h.E("Shader", "effects/glow_point.gdshader"); msh = h.E("Shader", "effects/moonbeam.gdshader")
spark_mat = h.S("StandardMaterial3D", transparency=1, blend_mode=1, shading_mode=0, billboard_mode=3, albedo_color="Color(1, 0.5, 0.15, 1)", vertex_color_use_as_albedo="true")
ramp = h.S("GradientTexture1D", gradient=h.S("Gradient", offsets="PackedFloat32Array(0, 0.15, 0.6, 1)", colors="PackedColorArray(1, 0.8, 0.4, 0, 1, 0.7, 0.3, 1, 1, 0.35, 0.08, 0.8, 0.6, 0.1, 0, 0)"))
for z in [*pts["bounds"], *out["view_only"]]: h.node(z, "Node3D", "Effects")
spot = h.E("Script", "audio/sound_spot.gd")
def sound(name, zone, p, event, near, far): h.node(name, "AudioStreamPlayer3D", "Effects/" + zone, transform=T(p), unit_size=near, max_distance=far, script=spot, event=f'&"{event}"')   # near: nghe đủ to trong chừng này mét, far: hết nghe thấy
sound("ClockSound", "hall", (4.3, 1.6, -6.6), "clock", 2.5, 13.0); sound("WaterSound", "fountain", (out["pond_box"][0], out["water"] + .9, out["pond_box"][1]), "fountain", 4.0, 19.0)
sound("SimmerSound", "kitchen", (-12.9, 1.0, -13.0), "simmer", 2.0, 8.0); sound("DripSoundA", "bath_a", (-6.4, 4.7, -9.2), "drip", 2.0, 6.0); sound("DripSoundB", "bath_b", (11.4, 4.7, -.9), "drip", 2.0, 7.0)
h.node("prop_ball_fallen", "OmniLight3D", "Effects/east", transform=T((14.45, 5.5, -5.5)), light_color="Color(1, 0.78, 0.52, 1)", light_energy=.9, light_specular=.25, omni_range=2.6, omni_attenuation=1.2)   # đèn cùng tên với món đồ thì sáng tắt theo món đồ
for i, f in enumerate(pts["fires"]):
    p, n, w = f["p"], f["n"], f["w"]; tag = f["zone"].capitalize(); par = "Effects/" + f["zone"]; sx, sz = abs(n[2]), abs(n[0])
    for k, (dx, dz, sw, sh_, sp) in enumerate(((0, -.06, 1.7, 1.2, .62), (-.3, .04, 1.05, .85, .74), (.3, .03, 1.1, .95, .68))):
        q = (p[0] + n[0] * dz + sx * dx, p[1] - .22, p[2] + n[2] * dz + sz * dx)
        h.node(f"{tag}Fire{k+1}", "MeshInstance3D", par, transform=T(q), cast_shadow=0, mesh=h.S("QuadMesh", size=f"Vector2({sw * w:.3g}, {sh_:.3g})", center_offset=V(0, sh_ / 2, 0), material=h.S("ShaderMaterial", shader=fsh, shader_parameter__noise_tex=noise, shader_parameter__speed=sp, shader_parameter__seed=float(k * 3.7 + i * 11), shader_parameter__energy=1.7)))
    h.node(f"{tag}FireLight", "OmniLight3D", par, transform=T((p[0] + n[0] * .55, p[1] + .35, p[2] + n[2] * .55)), light_color="Color(1, 0.5, 0.2, 1)", light_energy=1.3, light_specular=.6, omni_range=8 if f["zone"] == "hall" else 6, omni_attenuation=1.4, script=flick)
    pm = h.S("ParticleProcessMaterial", emission_shape=3, emission_box_extents=V(.12 * sz + .4 * w * sx, .03, .4 * w * sz + .12 * sx), direction=V(0, 1, 0), spread=16.0, initial_velocity_min=.3, initial_velocity_max=.8, gravity=V(0, .35, 0), turbulence_enabled="true", turbulence_noise_strength=.6, turbulence_noise_scale=2.0, scale_min=.5, scale_max=1.3, color_ramp=ramp)
    sound(f"{tag}FireSound", f["zone"], (p[0], p[1] + .2, p[2]), "fire", 2.2, 9.0)
    h.node(f"{tag}Sparks", "GPUParticles3D", par, transform=T((p[0], p[1] - .1, p[2])), amount=16, lifetime=1.5, preprocess=2.0, visibility_aabb="AABB(-1, -0.5, -1, 2, 2, 2)", process_material=pm, draw_pass_1=h.S("QuadMesh", size="Vector2(0.011, 0.011)", material=spark_mat))
def multi(name, zone, P, size, **k):
    buf = []
    for p in P: buf += [1, 0, 0, p[0], 0, 1, 0, p[1], 0, 0, 1, p[2]]
    q = h.S("QuadMesh", size=f"Vector2({size}, {size})", material=h.S("ShaderMaterial", shader=gsh, **{"shader_parameter__" + a: b for a, b in k.items()}))
    h.node(name, "MultiMeshInstance3D", "Effects/" + zone, cast_shadow=0, multimesh=h.S("MultiMesh", transform_format=1, instance_count=len(P), mesh=q, buffer="PackedFloat32Array(%s)" % ", ".join(f"{v:.4g}" for v in buf)))
for z in [*pts["bounds"], *out["view_only"]]:
    P = [p for q, p in pts["flames"] + out["flames"] if q == z]
    if P: multi("Candles", z, P, .34, stretch=2.6)
    P = [p for q, p in out["glows"] if q == z]
    if P: multi("Lanterns", z, P, 1.7, stretch=1.0, sway=0.0, halo_energy=.09, halo_color="Color(1, 0.76, 0.46, 1)", core_color="Color(0, 0, 0, 1)")
multi("Village", "sky", out["villages"], 2.6, stretch=1.0, sway=0.0, halo_energy=.4, halo_color="Color(1, 0.7, 0.4, 1)", core_color="Color(1, 0.7, 0.35, 1)")
multi("TreeLights", "hall", [p for p in pts["tree"] if -X < p[0] < X], .26, stretch=1.0, sway=0.0, halo_energy=.3, core_color="Color(1, 0.78, 0.42, 1)")
sc = h.E("Script", "effects/moonbeams.gd"); h.node("Moonbeams", "MeshInstance3D", "Effects/hall", cast_shadow=0, script=sc, material_override=h.S("ShaderMaterial", shader=msh, shader_parameter__energy=.045))
soft = h.S("GradientTexture2D", width=32, height=32, fill=1, fill_from="Vector2(0.5, 0.5)", fill_to="Vector2(1, 0.5)", gradient=h.S("Gradient", colors="PackedColorArray(1, 1, 1, 1, 1, 1, 1, 0)"))
dm = h.S("ParticleProcessMaterial", emission_shape=3, emission_box_extents=V(5.5, 3, 6), direction=V(0, 0, 0), initial_velocity_max=.04, gravity=V(0, 0, 0), turbulence_enabled="true", turbulence_noise_strength=.12, turbulence_noise_scale=3.0, scale_min=.4, scale_max=1.4, color_ramp=h.S("GradientTexture1D", gradient=h.S("Gradient", offsets="PackedFloat32Array(0, 0.3, 0.7, 1)", colors="PackedColorArray(1, 0.8, 0.6, 0, 1, 0.8, 0.6, 0.35, 0.8, 0.85, 1, 0.35, 1, 1, 1, 0)")))
h.node("Dust", "GPUParticles3D", "Effects/hall", transform=T((-.5, 3, 1)), amount=110, lifetime=12.0, preprocess=12.0, visibility_aabb="AABB(-6, -4, -7, 12, 8, 14)", process_material=dm, draw_pass_1=h.S("QuadMesh", size="Vector2(0.016, 0.016)", material=h.S("StandardMaterial3D", albedo_texture=soft, distance_fade_mode=1, distance_fade_min_distance=0.8, distance_fade_max_distance=2.2, transparency=1, blend_mode=1, shading_mode=0, billboard_mode=3, vertex_color_use_as_albedo="true")))
h.node("Reflection", "ReflectionProbe", "Effects/hall", transform=T((0, H / 2, .5)), intensity=.55, size=V(14.1, H + .1, 15.1), origin_offset=V(-.5, -1.8, 1.5), box_projection="true", interior="true", ambient_mode=0, reflection_mask=1 << LAYER["hall"])
for z in ("dining", "drawing", "music", "study", "simeon", "pilar", "ballroom", "library", "billiard", "kitchen", "landing", "pantry"):
    a = pts["bounds"][z][0]; h.node("Reflection", "ReflectionProbe", "Effects/" + z, reflection_mask=1 << LAYER[z], transform=T(((a[0] + a[1]) / 2, a[2] + 1.8, (a[4] + a[5]) / 2)), intensity=.45, size=V(a[1] - a[0] + .1, 2 * max(1.85, a[3] - a[2] - 1.8), a[5] - a[4] + .1), box_projection="true", interior="true", ambient_mode=0)
a = out["pond_box"]; h.node("Reflection", "ReflectionProbe", "Effects/garden", transform=T((a[0], out["water"] + .9, a[1])), intensity=1.0, max_distance=700.0, size=V(2 * a[2] + 2, 4, 2 * a[3] + 2), interior="true", ambient_mode=0, cull_mask=(1 << 20) - 1 - (1 << LAYER["fountain"]))   # cho mặt hồ soi trời, nhà và rừng
haze = h.S("StandardMaterial3D", albedo_texture=soft, albedo_color="Color(0.2, 0.25, 0.34, 1)", transparency=1, shading_mode=0, billboard_mode=3, vertex_color_use_as_albedo="true", disable_fog="true")
for i, p in enumerate(out["smokes"]):
    pm = h.S("ParticleProcessMaterial", emission_shape=1, emission_sphere_radius=.12, direction=V(.25, 1, -.1), spread=6.0, initial_velocity_min=.5, initial_velocity_max=.75, gravity=V(.07, .02, -.03), angle_max=360.0, turbulence_enabled="true", turbulence_noise_strength=.5, turbulence_noise_scale=3.0, scale_curve=h.S("CurveTexture", curve=h.S("Curve", _limits="[0.0, 1.0, 0.0, 1.0]", _data="[Vector2(0, 0.14), 0.0, 1.0, 0, 0, Vector2(1, 1), 0.7, 0.0, 0, 0]", point_count=2)), color_ramp=h.S("GradientTexture1D", gradient=h.S("Gradient", offsets="PackedFloat32Array(0, 0.3, 1)", colors="PackedColorArray(1, 1, 1, 0, 1, 1, 1, 0.12, 1, 1, 1, 0)")))
    h.node(f"Smoke{i+1}", "GPUParticles3D", "Effects/facade", transform=T(p), amount=22, lifetime=9.0, preprocess=9.0, visibility_aabb="AABB(-3, -1, -4, 9, 10, 8)", process_material=pm, draw_pass_1=h.S("QuadMesh", size="Vector2(3.4, 3.4)", material=haze))
for i, q in enumerate(pts["plates"]): h.node(q.get("prop") or f"Plate{i+1}", "Label3D", "Effects/" + q["zone"], transform=basis(q["R"], q["p"]), pixel_size=.0008, text='"%s"' % q["text"], font_size=34 if len(q["text"]) < 15 else 26, outline_size=0, modulate="Color(0.12, 0.06, 0.03, 1)", double_sided="false", texture_filter=5, visibility_range_end=9.0)
h.save("levels/gorston_hall.tscn")

# ---------- Poirot
p = Scene(); sc = p.E("Script", "player/player.gd"); cfg = p.E("Resource", "config/control_config.tres")
p.node("Player", "CharacterBody3D", floor_snap_length=.35, script=sc, config=cfg); p.node("CollisionShape3D", "CollisionShape3D", ".", transform=T((0, .85, 0)), shape=p.S("CapsuleShape3D", radius=.3, height=1.7)); p.node("Camera3D", "Camera3D", ".", transform=T((0, 1.62, 0)), fov=62.0, near=.05, far=620.0); p.save("player/player.tscn")
