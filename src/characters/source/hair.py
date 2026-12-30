"""Tóc và ria kiểu thập niên 1930, mọc từng sợi theo dòng chải trên da đầu.

Toạ độ theo đơn vị của people_kit (10 cm), y hướng lên, mặt nhìn về +z. Hướng trên đầu viết bằng
(az, el) độ: az 0 là trước mặt, 90 là tai trái của nhân vật (+x); el 90 là đỉnh đầu.
"""
import math
import numpy as np
import bpy                                    # mathutils nằm trong bpy
from mathutils.bvhtree import BVHTree


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def angles(d): return np.degrees(np.arctan2(d[..., 0], d[..., 2])), np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1)))


def heading(az, el): a, e = np.radians(az), np.radians(el); return np.stack((np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)), -1)


class Skull:
    """Bán kính hộp sọ theo từng hướng, tính từ tâm sọ. Tai được san phẳng để tóc nằm êm."""

    def __init__(self, B, faces, eye):
        self.C = np.array((0, eye[1] + .25, eye[2] - .95)); self.tree = BVHTree.FromPolygons(B.tolist(), [list(f) for f in faces]); self.eye = eye
        self.az, self.el = np.arange(-180, 181, 3), np.arange(-75, 91, 3); R = np.zeros((len(self.el), len(self.az)))
        for i, e in enumerate(self.el):
            for j, a in enumerate(self.az):
                d = heading(a, e); h = self.tree.ray_cast((self.C + d * 3).tolist(), (-d).tolist(), 3); R[i, j] = np.linalg.norm(np.array(h[0]) - self.C) if h[0] else .9
        self.ears = R.copy(); a = np.abs(self.az)
        for i, e in enumerate(self.el):
            if -40 < e < 20:
                for s in (-1, 1):
                    m = (self.az * s > 68) & (self.az * s < 118); x = self.az[m] * s; R[i, m] = np.interp(x, (66, 120), (R[i, np.argmin(abs(self.az - 66 * s))], R[i, np.argmin(abs(self.az - 120 * s))]))
        for _ in range(2): R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4; R[:, 1:-1] = (R[:, :-2] + 2 * R[:, 1:-1] + R[:, 2:]) / 4
        self.R = R

    def radius(self, d, ears=False):
        a, e = angles(d); e = np.maximum(e, -48); x = (a + 180) / 3; y = np.clip((e + 75) / 3, 0, len(self.el) - 1.001); x = np.clip(x, 0, len(self.az) - 1.001); i, j = y.astype(int), x.astype(int); u, v = x - j, y - i; M = self.ears if ears else self.R
        return (M[i, j] * (1 - u) + M[i, j + 1] * u) * (1 - v) + (M[i + 1, j] * (1 - u) + M[i + 1, j + 1] * u) * v

    def surface(self, x, y):
        """Điểm trên mặt nhìn thẳng từ phía trước tại (x, y)."""
        h = self.tree.ray_cast((x, y, 4), (0, 0, -1), 8); return np.array(h[0]) if h[0] else None


# đường chân tóc: (az, el) thấp nhất còn tóc
MAN = ((0, 26.5), (13, 27.5), (25, 30), (35, 29), (43, 23), (49, 14), (54, 5), (59, -4), (65, -13), (71, -24), (80, -24), (83, 6), (94, 15), (101, 12), (106, -4), (112, -22), (122, -38), (150, -46), (180, -49))
RECEDED = ((0, 30), (12, 32), (23, 38), (33, 38), (42, 29), (49, 17), (55, 6), (60, -4), (66, -13), (71, -23), (80, -23), (83, 6), (94, 15), (101, 12), (106, -4), (112, -22), (122, -38), (150, -46), (180, -49))
BALD = ((0, 95), (52, 95), (57, 28), (62, 8), (66, -8), (71, -22), (80, -22), (83, 6), (94, 15), (101, 12), (106, -4), (112, -22), (122, -38), (150, -46), (180, -49))
WOMAN = ((0, 32), (18, 32), (31, 29), (43, 21), (54, 13), (63, 2), (70, -7), (80, -7), (84, 5), (94, 12), (101, 9), (106, -6), (112, -22), (122, -38), (150, -46), (180, -48))


SOFT = ((0, 26), (12, 26.5), (26, 25), (38, 20), (47, 12), (54, 2), (60, -8), (66, -16), (74, -20), (82, -16), (88, 2), (94, 9), (101, 6), (106, -6), (112, -22), (122, -38), (150, -46), (180, -48))


def roots(skull, line, n, rng, soft=5, crown=None):
    """Chân tóc rải đều trên vùng có tóc. crown: (el, độ thưa) làm hói đỉnh đầu."""
    ka, ke = np.array(line, float).T; out = []; have = 0
    while have < n:
        d = unit(rng.normal(size=(n * 2, 3))); a, e = angles(d); lim = np.interp(np.abs(a), ka, ke) + 1.5 * np.sin(a * .35) + .8 * np.sin(a * .9 + 1); p = step(-soft * .3, soft, e - lim)
        if crown: p = p * (1 - crown[1] * step(crown[0] - 14, crown[0], e))
        d = d[rng.random(len(d)) < p * (skull.radius(d) / 1.1) ** 2]; out.append(d); have += len(d)
    return np.concatenate(out)[:n]


def comb(skull, d0, flow, length, lift, seg, rng, wave=None, hull=None, stiff=.012):
    """Kéo từng sợi đi theo dòng chải flow(p, d, d0, s). lift(d, d0, s, u): độ dày tóc trên da đầu, u là lớp của sợi (0 sát da, 1 ngoài cùng)."""
    n = len(d0); C = skull.C; u = rng.random(n); P = np.zeros((n, seg + 1, 3)); p = C + d0 * (skull.radius(d0)[:, None] - .01); P[:, 0] = p; L = length(d0) * (1 + .22 * (rng.random(n) - .5)); h = L / seg; s = np.zeros(n); rad = np.linalg.norm(p - C, axis=1)
    for k in range(seg):
        d = unit(p - C); v = flow(p, d, d0, s); v = unit(v - d * (v * d).sum(1, keepdims=True)); p = p + v * h[:, None]; s = s + h; d = unit(p - C); want = skull.radius(d) + .012 + lift(d, d0, s, u)
        if hull is not None: want = np.maximum(want, hull(d, s, u))
        rad = rad + (want - rad) * .55; p = C + d * rad[:, None]; q = p
        if wave: side = np.cross(d, v); w = wave(d, d0, s, u); q = p + side * w[0][:, None] + d * w[1][:, None]
        P[:, k + 1] = q
    return P, u


def clump(P, rng, groups=700, pull=.55, start=.25):
    """Gom sợi thành lọn mảnh, càng về ngọn càng chụm."""
    n, m, _ = P.shape; g = rng.choice(n, min(groups, n), replace=False); near = np.zeros(n, int); mid = m // 2; key = np.concatenate((P[:, 0], P[:, mid] * .7), 1)
    for i in range(0, n, 2000): near[i:i + 2000] = ((key[i:i + 2000, None] - key[g][None]) ** 2).sum(2).argmin(1)
    k = pull * step(start, 1, np.linspace(0, 1, m))[None, :, None] * (.6 + .8 * rng.random((n, 1, 1))); return P * (1 - k) + P[g[near]] * k


def locks(P, rng, big=240, fine=900, pull=(.42, .42)):
    """Hai cỡ lọn chồng nhau: lọn lớn cho thấy nếp chải khi đứng xa, lọn mảnh cho mép tóc hết phẳng."""
    return clump(clump(P, rng, big, pull[0], .10), rng, fine, pull[1])


def frizz(P, rng, size=.008):
    n, m, _ = P.shape; s = np.linspace(0, 1, m)[None, :, None]; a, b = rng.normal(size=(2, n, 1, 3)); f = rng.uniform(4, 11, (n, 1, 1)); return P + size * s ** .7 * (a * np.sin(f * s) + b * (1 - np.cos(f * s * .7)))


# ---------------------------------------------------------------- các kiểu tóc

def groomed(skull, rng, n=26000, part=.32, back=.7, line=MAN, top=1.05, sides=.42, body=.10, quiff=.06, crown=None, fall=0.0):
    """Tóc nam rẽ ngôi hoặc chải ngược, vuốt sáp. part=None là chải ngược ra sau; fall > 0 cho mớ tóc rủ xuống trán."""
    d0 = roots(skull, line, n, rng, crown=crown); a0, e0 = angles(d0); up = step(30, 58, e0); px = part if part is not None else 0

    def flow(p, d, d0, s):
        x, y, z = d.T; t = step(.45, .8, y); bk = step(.25, .75, -z); o = np.ones(len(p)); sg = np.sign(d0[:, 0] - px)
        if part is None: top_v = np.stack((d[:, 0] * .35, 0 * o, -o), 1)
        else: top_v = np.stack((sg * step(0, .04, np.abs(d0[:, 0] - px)), -.05 * o, -back * o), 1)
        if fall: f = fall * step(.35, .7, d0[:, 2]) * step(.3, -.2, d0[:, 0] - px) * step(.2, .7, s); top_v = top_v + np.stack((0 * o, -.6 * f, 1.9 * f), 1)
        side_v = np.stack((0 * o, -.42 * o - .35 * step(.1, -.3, y), -o), 1); down = np.stack((-.25 * x, -o, 0 * o), 1); low = side_v * (1 - bk)[:, None] + down * bk[:, None]
        return top_v * t[:, None] + low * (1 - t)[:, None]

    def length(d): u = step(30, 58, angles(d)[1]); lo = sides * (1 - .55 * step(0, -30, angles(d)[1])); return lo + (top - lo) * u

    def lift(d, d0, s, u): t = step(.3, .8, d0[:, 1]); front = step(.35, .75, d0[:, 2]) * t; full = (.055 + (body - .055) * t) * (.35 + .65 * u) + quiff * front * (1 - .6 * step(.3, 1, s)); return full * (1 - np.exp(-s / (.10 + .10 * t)))
    P, u = comb(skull, d0, flow, length, lift, 14, rng); return frizz(locks(P, rng), rng, .009)


def waved(skull, rng, n=30000, part=.30, line=SOFT, drop=-32, body=.19, wave=.075, wavelength=.66, face=66, curl=1.0, tuck=0.0):
    """Tóc nữ rẽ ngôi, uốn sóng kiểu Marcel, ngọn cuộn vào ở ngang hàm. drop: độ thấp của ngọn; face: mép tóc hai bên mặt."""
    d0 = roots(skull, line, n, rng, soft=4); sg = np.where(d0[:, 0] > part, 1.0, -1.0)

    def flow(p, d, d0, s):
        x, y, z = d.T; o = np.ones(len(p)); az, el = angles(d); t = step(.5, .88, y); bk = step(110, 150, np.abs(az)); out = np.stack((sg, -.1 * o, -.34 * o), 1); edge = step(face + 14, face - 4, np.abs(az)) * step(38, 12, el)
        dn = np.stack((0 * o, -o, 0 * o), 1) + np.stack((sg * z, 0 * o, -sg * x), 1) * (edge * 1.5 + tuck * step(20, -20, el) * (1 - bk))[:, None]; dn = dn + np.stack((-.2 * x, 0 * o, 0 * o), 1) * bk[:, None]; return out * t[:, None] + dn * (1 - t)[:, None]

    def length(d):
        a, e = angles(d); return np.clip(np.radians(e - drop) * .98 + .14, .2, 2.2)

    def lift(d, d0, s, u):
        az, el = angles(d); low = step(30, -20, el); full = body * (.25 + .75 * u) * (.62 + .55 * low) * (1 - .35 * step(.55, .95, d[:, 1])); under = curl * step(drop + 20, drop, el) * .16 * (.4 + .6 * u); return (full - under) * (1 - np.exp(-s / .16))

    def wav(d, d0, s, u):
        az, el = angles(d); reach = np.where(np.abs(d[:, 0] - part) < 2, np.arccos(np.clip(d[:, 1], -1, 1)), 0); ph = 2 * math.pi * reach / wavelength + .5 * np.sin(np.radians(az) * 2 + 1); k = step(.2, .6, s) * wave; return k * np.sin(ph), k * .85 * np.cos(ph)
    P, u = comb(skull, d0, flow, length, lift, 26, rng, wave=wav); return frizz(locks(P, rng, 300, 1100, (.40, .45)), rng, .009)


def drawn_back(skull, rng, n=28000, part=0.0, line=SOFT, knot=(0, -.42, -.98), size=.42, body=.075, loose=.0, bun=9000, drape=.75, wave=.030):
    """Tóc nữ rẽ giữa, chải ra sau, búi thấp ở gáy."""
    d0 = roots(skull, line, n, rng, soft=4); sg = np.where(d0[:, 0] > part, 1.0, -1.0); K = skull.C + np.array(knot)

    def flow(p, d, d0, s):
        o = np.ones(len(p)); x, y, z = d.T; t = step(.55, .9, y) * step(.5, .1, np.abs(x - part)); out = np.stack((sg, -.2 * o, -.35 * o), 1); g = unit(K - p); r = np.maximum(np.hypot(x, z), .2); around = np.stack((sg * z / r, -(.10 + .55 * step(.0, .8, y) + drape * step(-.12, .30, y)) * o, -sg * x / r), 1)
        near = step(75, 135, np.abs(angles(d)[0])); low = around * (1 - near)[:, None] + g * near[:, None]; return out * t[:, None] + low * (1 - t)[:, None]

    def length(d): return np.maximum(np.linalg.norm(skull.C + d * .9 - K, axis=1) * 1.12, .12)

    def lift(d, d0, s, u): return body * (.3 + .7 * u) * (1 - np.exp(-s / .12)) * (1 + .5 * step(.2, -.2, d[:, 1]) * step(.6, 0, d[:, 2]))

    def wav(d, d0, s, u): ph = 2 * math.pi * np.arccos(np.clip(d[:, 1], -1, 1)) / .58 + .6 * np.sin(np.radians(angles(d)[0]) * 2); k = step(.2, .6, s) * wave * step(150, 95, np.abs(angles(d)[0])); return k * np.sin(ph), k * .6 * np.cos(ph)
    P, u = comb(skull, d0, flow, length, lift, 18, rng, wave=wav); P = frizz(clump(P, rng, 800, .5), rng, .006 + loose)
    m = bun; t = rng.random(m) * 2 * math.pi; q = rng.random(m) * 2 * math.pi; r = size * (.42 + .1 * rng.random(m)); w = size * .52 * np.sqrt(rng.random(m)) * 1.0; S = np.linspace(0, 1, 19)[None] * (1.3 + rng.random((m, 1))) + t[:, None]; tw = q[:, None] + S * 1.6
    cx = (r[:, None] + w[:, None] * np.cos(tw)); B = np.stack((cx * np.cos(S) * 1.12, cx * np.sin(S) * .92, w[:, None] * np.sin(tw) * .9 - .02), -1); return np.concatenate((P, frizz(B, rng, .008) + K + np.array((0, 0, -.06))))


def moustache(skull, rng, band, n=3400, width=.245, thick=.05, droop=.6, long=.12, spread=1.0):
    """Ria mép: mọc từ dưới mũi tới sát mép môi trên, tẽ sang hai bên từ rãnh nhân trung, thuôn dần về khoé miệng.
    band: (mép trên, mép dưới) của vùng nhân trung."""
    top, low = band; top -= .012; low += .012
    x = (rng.random(n) * 2 - 1); x = np.sign(x) * np.abs(x) ** .85 * width; f = np.abs(x) / width; f = f * f; y = low + (top - low) * rng.random(n) * (1 - .55 * f) - .075 * f * f; seg = 7; P = np.zeros((n, seg + 1, 3)); sg = np.sign(x); L = long * (.55 + .6 * rng.random(n)) * (.65 + .5 * np.sqrt(f)); u = rng.random(n)
    dx, dy = sg * (.55 + .75 * f) * spread, -(droop + .25 * (1 - f)) * (.7 + .5 * rng.random(n)); q = np.hypot(dx, dy); dx, dy = dx / q, dy / q; full = thick * (.45 + .55 * step(0, .05, np.abs(x))) * (1 - .55 * f)
    for k in range(seg + 1):
        t = k / seg; a, b = x + dx * L * t, y + dy * L * t - .012 * t * t; z = np.array([skull.surface(i, j)[2] for i, j in zip(a, b)]); P[:, k] = np.stack((a, b, z - .006 + full * (.25 + .75 * u) * math.sin(min(1, t * 1.6) * math.pi * .5) * (1 - .45 * t)), 1)
    return frizz(clump(P, rng, 210, .38), rng, .010)


# ---------------------------------------------------------------- đưa vào Blender

def hair_object(P, name, material, radius=.00011, scale=.1, tip=.35):
    """Đối tượng sợi cho Cycles; P theo đơn vị people_kit, đổi sang mét và trục Blender."""
    n, m, _ = P.shape; Q = P.reshape(-1, 3) * scale; Q = np.stack((Q[:, 0], -Q[:, 2], Q[:, 1]), 1); cu = bpy.data.hair_curves.new(name); cu.add_curves([m] * n); cu.points.foreach_set("position", Q.astype(np.float32).ravel())
    r = radius * (1 - (1 - tip) * np.linspace(0, 1, m) ** 2.2); cu.points.foreach_set("radius", np.tile(r, n).astype(np.float32)); o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(material); return o


def hair_material(name, melanin, red=.5, grey=0.0, rough=.28, coat=.0):
    """Màu tóc theo sắc tố: 0 trắng, 0.1 bạch kim, 0.35 vàng, 0.6 hạt dẻ, 1 đen. grey: tỉ lệ sợi bạc."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    def strand(k, r):
        h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "MELANIN"
        for a, b in (("Melanin", k), ("Melanin Redness", r), ("Roughness", rough), ("Radial Roughness", rough + .12), ("Coat", coat), ("Random Color", .25), ("Random Roughness", .2)):
            if a in h.inputs: h.inputs[a].default_value = b
        return h
    a = strand(melanin, red)
    if grey: b = strand(.045, .3); info = nt.nodes.new("ShaderNodeHairInfo"); c = nt.nodes.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = grey; nt.links.new(info.outputs["Random"], c.inputs[0]); mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(c.outputs[0], mx.inputs[0]); nt.links.new(a.outputs[0], mx.inputs[1]); nt.links.new(b.outputs[0], mx.inputs[2]); a = mx
    nt.links.new(a.outputs[0], out.inputs["Surface"]); return m
