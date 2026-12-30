"""Phòng chụp chân dung: đưa một người của make_people.py vào Blender với da, mắt, tóc, quần áo và đèn."""
import math, os
import numpy as np
import bpy
from mathutils import Vector
import people_kit as pk
from people_kit import SCALE, Cloth, Rig, base_vertices, macro, norm, read_obj, rot, target
import hair


def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene


def turn(P): return np.column_stack((P[:, 0], -P[:, 2], P[:, 1]))


def mesh(name, V, T, F, mat, subdiv=0, crease=False):
    """Lưới có uv; V theo đơn vị people_kit."""
    used = np.unique(np.concatenate([f[1] for f in F])); new = np.full(len(V), -1); new[used] = np.arange(len(used)); me = bpy.data.meshes.new(name); me.from_pydata((turn(V[used]) * SCALE).tolist(), [], [new[f[1]].tolist() for f in F]); uv = me.uv_layers.new(name="UV"); uv.data.foreach_set("uv", np.concatenate([T[f[2]] for f in F]).ravel())
    me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    if crease:                      # mép vải giữ thẳng, không bị làm tròn
        n = np.zeros(len(me.edges), int); np.add.at(n, [l.edge_index for l in me.loops], 1); me.attributes.new("crease_edge", "FLOAT", "EDGE").data.foreach_set("value", (n == 1).astype(np.float32))
    if subdiv: m = o.modifiers.new("sub", "SUBSURF"); m.levels = m.render_levels = subdiv
    return o


class Nodes:
    """Viết nhanh cây nút vật liệu."""

    def __init__(self, name): self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.p = self.t.nodes["Principled BSDF"]
    def add(self, kind, **kw):
        n = self.t.nodes.new(kind)
        for k, v in kw.items():
            if hasattr(n, k): setattr(n, k, v)
            else: n.inputs[k.replace("_", " ")].default_value = v
        return n
    def link(self, a, b, key=None): self.t.links.new(a, b if key is None else b.inputs[key])
    def image(self, path, data=False):
        n = self.add("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True)
        if data: n.image.colorspace_settings.name = "Non-Color"
        return n
    def mul(self, a, color, mode="MULTIPLY", f=1.0): n = self.add("ShaderNodeMix", data_type="RGBA", blend_type=mode); n.inputs["Factor"].default_value = f; self.link(a, n.inputs["A"]); n.inputs["B"].default_value = (*color, 1); return n.outputs["Result"]


def skin_material(tex, tint=(1, 1, 1), sat=1.0, gloss=.44):
    n = Nodes("skin"); t = n.image(tex); c = n.add("ShaderNodeHueSaturation", Saturation=sat); n.link(t.outputs[0], c, "Color"); n.link(n.mul(c.outputs[0], tint), n.p, "Base Color"); co = n.add("ShaderNodeTexCoord"); pores = n.add("ShaderNodeTexVoronoi", Scale=1500.0); n.link(co.outputs["Object"], pores, "Vector"); grain = n.add("ShaderNodeTexNoise", Scale=260.0, Detail=4.0); n.link(co.outputs["Object"], grain, "Vector")
    b1 = n.add("ShaderNodeBump", Strength=.10, Distance=.0006); n.link(pores.outputs["Distance"], b1, "Height"); b2 = n.add("ShaderNodeBump", Strength=.16, Distance=.0008); n.link(grain.outputs[0], b2, "Height"); n.link(b1.outputs[0], b2, "Normal"); b3 = n.add("ShaderNodeBump", Strength=.30, Distance=.0022); n.link(t.outputs[0], b3, "Height"); n.link(b2.outputs[0], b3, "Normal"); n.link(b3.outputs[0], n.p, "Normal")
    r = n.add("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = gloss - .06; r.inputs["To Max"].default_value = gloss + .1; n.link(grain.outputs[0], r, "Value"); n.link(r.outputs[0], n.p, "Roughness")
    n.p.inputs["Subsurface Weight"].default_value = .22; n.p.inputs["Subsurface Radius"].default_value = (1, .32, .16); n.p.inputs["Subsurface Scale"].default_value = .009; n.p.inputs["Specular IOR Level"].default_value = .42; return n.m


def card_material(tex, tint=(1, 1, 1), rough=.6, flat=False):
    """flat: lấy đúng màu tint, ảnh chỉ cho hình dạng sợi."""
    n = Nodes("card"); t = n.image(tex)
    if flat: n.p.inputs["Base Color"].default_value = (*tint, 1)
    else: n.link(n.mul(t.outputs[0], tint), n.p, "Base Color")
    n.link(t.outputs[1], n.p, "Alpha"); n.p.inputs["Roughness"].default_value = rough; return n.m


def eye_material(tex, tint=(1, 1, 1), sat=.55):
    n = Nodes("eye"); t = n.image(tex); c = n.add("ShaderNodeHueSaturation", Saturation=sat, Value=.85); n.link(t.outputs[0], c, "Color"); n.link(n.mul(c.outputs[0], tint), n.p, "Base Color"); n.p.inputs["Roughness"].default_value = .25; n.p.inputs["Subsurface Weight"].default_value = .1; n.p.inputs["Subsurface Scale"].default_value = .003; return n.m


def cornea_material():
    """Lớp giác mạc trong suốt, chỉ thêm đốm sáng ướt."""
    n = Nodes("cornea"); f = n.add("ShaderNodeFresnel", IOR=1.45); a = n.add("ShaderNodeBsdfTransparent"); g = n.add("ShaderNodeBsdfGlossy", Roughness=.03); x = n.add("ShaderNodeMixShader"); n.link(f.outputs[0], x, 0); n.link(a.outputs[0], x, 1); n.link(g.outputs[0], x, 2); n.link(x.outputs[0], n.t.nodes["Material Output"], "Surface"); return n.m


def eyes(P, cloth, tex, tint=(1, 1, 1), sat=.55):
    """Nhãn cầu và giác mạc. Trong tệp gốc giác mạc được trải uv vào góc trong suốt của ảnh."""
    clear = [bool(np.all((cloth.T[f[2], 0] > .85) & (cloth.T[f[2], 1] < .15))) for f in cloth.F]; mesh("eye", P, cloth.T, [f for f, c in zip(cloth.F, clear) if not c], eye_material(tex, tint, sat), 1); mesh("cornea", P, cloth.T, [f for f, c in zip(cloth.F, clear) if c], cornea_material(), 1)


def cloth_material(tex, bump=None, nrm=None, rough=.82, sheen=.25, sheen_tint=(1, 1, 1), folds=0.0):
    """folds: độ sâu của nếp vải rủ dọc, cho phần áo may thêm vốn phẳng lì."""
    n = Nodes("cloth"); t = n.image(tex); n.link(t.outputs[0], n.p, "Base Color"); co = n.add("ShaderNodeTexCoord"); w = n.add("ShaderNodeTexNoise", Scale=900.0, Detail=2.0); n.link(co.outputs["Object"], w, "Vector"); b = n.add("ShaderNodeBump", Strength=.22, Distance=.0008); n.link(w.outputs[0], b, "Height")
    if bump: i = n.image(bump, True); b2 = n.add("ShaderNodeBump", Strength=.6, Distance=.004); n.link(i.outputs[0], b2, "Height"); n.link(b2.outputs[0], b, "Normal")
    if nrm: i = n.image(nrm, True); q = n.add("ShaderNodeNormalMap", Strength=1.0); n.link(i.outputs[0], q, "Color"); n.link(q.outputs[0], b, "Normal")
    if folds: f = n.add("ShaderNodeMapping"); f.inputs["Scale"].default_value = (17, 17, 2.6); n.link(co.outputs["Object"], f, "Vector"); g = n.add("ShaderNodeTexNoise", Scale=1.0, Detail=2.0); n.link(f.outputs[0], g, "Vector"); b3 = n.add("ShaderNodeBump", Strength=folds, Distance=.016); n.link(g.outputs[0], b3, "Height"); n.link(b3.outputs[0], b, "Normal")
    n.link(b.outputs[0], n.p, "Normal"); n.p.inputs["Roughness"].default_value = rough; n.p.inputs["Sheen Weight"].default_value = sheen; n.p.inputs["Sheen Tint"].default_value = (*sheen_tint, 1); n.p.inputs["Specular IOR Level"].default_value = .3; return n.m


def aim(o, a, b): o.location = a; o.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler()


def area(p, t, size, energy, color): l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = energy; l.color = color; o = bpy.data.objects.new("a", l); bpy.context.scene.collection.objects.link(o); aim(o, p, t); return o


def lights(h, k=1.0):
    """Ánh đèn bàn trong phòng tối: đèn chính ấm từ trên cao bên trái, đèn phụ lạnh rất nhẹ, một vệt viền mảnh sau vai."""
    area((-1.35, -1.25, h + .95), (0, 0, h - .06), .55, 34 * k, (1, .86, .70)); area((1.6, -1.5, h - .05), (0, 0, h - .1), 1.8, 5.5 * k, (.66, .78, 1)); area((1.15, 1.15, h + .55), (0, 0, h - .05), .5, 15 * k, (1, .84, .66)); area((-1.2, 1.3, h + .35), (0, 0, h - .1), .5, 8 * k, (.72, .82, 1)); area((-.25, -2.1, h + .28), (0, 0, h), .30, 6.5 * k, (1, .95, .88))
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.040, .036, .036, 1)


def shoot(path, size, samples=64, exposure=.3, transparent=True):
    sc = bpy.context.scene; r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; r.resolution_x, r.resolution_y = size; r.film_transparent = transparent; r.image_settings.color_mode = "RGBA" if transparent else "RGB"; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = exposure; r.filepath = path; bpy.ops.render.render(write_still=True)
