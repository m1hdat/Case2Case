"""Dựng phần trong nhà của Gorston Hall và nướng ánh sáng bằng Blender (module bpy 4.5).
Chạy: python build_manor.py <thư mục src/levels> [số mẫu tia]. Dụng cụ dựng hình ở manor_kit.py, ngoài trời ở build_grounds.py."""
from manor_kit import *
from manor_bake import bake_zones, export_key
from case_props import *
from fittings import *
import json, sys
import rooms_ground, rooms_upstairs, manor_sight

D1, LH_ = 2.35, U - .3        # cao cửa, trần tầng trệt


def on(side, plane, c, y=0.0):
    """Hệ trục trên mặt tường: side là tường nào của phòng (N, S, W, E), plane là toạ độ của mặt tường, c là chỗ đứng dọc theo tường. z hướng vào phòng."""
    o, n, s = dict(N=((0, y, plane), (0, 0, 1), 1), S=((0, y, plane), (0, 0, -1), -1), W=((plane, y, 0), (1, 0, 0), -1), E=((plane, y, 0), (-1, 0, 0), 1))[side]; return wall_frame(o, n).at(s * c)


def link(name, side, plane, c, w, h, a, b, y=0.0, double=False, d=.3):
    """Cửa mở được từ khu a sang khu b; side và plane là mặt tường nhìn từ khu a; d: tường dày bao nhiêu."""
    zone(a); swing_door(name, on(side, plane, c, y), w, h, a, b, d, double=double)


# ================= SẢNH: phía trước cao suốt hai tầng, phía sau nằm dưới đầu cầu thang. Tường trên xây kín, chỉ chừa lối vòm ở đỉnh cầu thang.
flat(up(0, 0, 0), -X, X, -ZS, -ZN, "marble"); flat(down(0, H, 0), -X, X, GZ, ZS, "plaster")
WIN = 1.0
wall(SOUTH, 2 * X, 0, H, "wall_red", [(x + X - WIN, x + X + WIN, 1.0, 5.4) for x in (-4.1, 4.1)] + [(X - .8, X + .8, 4.3, 6.6)], [(X - 1.17, X + 1.17), (X - 4.1 - WIN - .14, X - 4.1 + WIN + .14), (X + 4.1 - WIN - .14, X + 4.1 + WIN + .14)])
bounds["hall"] = [(-X, X, 0, LH_, ZN, GZ), (-X, X, 0, H, GZ, ZS)]; solid(W0, (-X, -.3, ZN), (X, 0, ZS)); solid(W0, (-X, H, GZ), (X, H + .3, ZS))
for x in (-4.1, 4.1): window(SOUTH, x + X, 1.0, 5.4, WIN, sky=60); wainscot(SOUTH, x + X - WIN - .14, x + X + WIN + .14, .95)
window(SOUTH, X, 4.3, 6.6, .8, curtains=False, sky=24)
g = SOUTH.at(X); architrave(g, 1.0, 2.9)
for s in (-1, 1): h_ = g.at(-1.0 if s < 0 else 0, 0, .02); leaf(h_, 1.0, 2.88); knob(g.at(s * .09, 1.15, .05)); wreath(g.at(s * .5, 1.92, .055), .25, .075)
for n_, x_ in (("left", -1.45), ("right", 1.45)): ball_stand(g.at(x_, 0, .30)); zone("prop_ball_" + n_); stone_ball(g.at(x_, .465, .30)); zone("hall")
CZ, CWD, CH = -5.5, 1.0, 2.7   # tâm z, nửa rộng, cao của lối vào hai hành lang trên
FL = ZS - GZ                   # phần tường cao hai tầng; phía sau đó trần thấp
wall(WEST, FL, 0, H, "wall_red", [], [(2.8 - .75, 2.8 + .75), (7 - 1.36, 7 + 1.36)], passes=[(2.8 - .58, 2.8 + .58, 0, D1)])
wall(WEST.at(FL), ZS - ZN - FL, 0, LH_, "wall_red", [], [(1.3 - .75, 1.3 + .75)], cornice=False, passes=[(1.3 - .58, 1.3 + .58, 0, D1)])
fireplace(WEST.at(7), 1.0, 1.3, 4.9, 330); painting(WEST.at(7, 3.45, .22), 0, 0, 1.0, .72)
wall(EAST, GZ - ZN, 0, LH_, "wall_red", [], [(1.5 - .75, 1.5 + .75)], cornice=False, passes=[(1.5 - .58, 1.5 + .58, 0, D1)])
wall(EAST.at(GZ - ZN), FL, 0, H, "wall_red", [], [(9.95 - 1.17, 9.95 + 1.17)], passes=[(9.95 - 1.0, 9.95 + 1.0, 0, 2.6)])
wall(NORTH, 2 * X, 0, LH_, "wall_red", [], [(1.2 - .75, 1.2 + .75), (7.7 - 1.17, 7.7 + 1.17)], cornice=False, passes=[(1.2 - .58, 1.2 + .58, 0, D1), (7.7 - 1.0, 7.7 + 1.0, 0, 2.6)])
for f_, l_ in ((NORTH, 2 * X), (WEST.at(FL), ZS - ZN - FL), (EAST, GZ - ZN)): mould(f_.at(0, LH_), [(p * .6, q * .6) for p, q in CORNICE], 0, l_, "plaster")
UPPER = wall_frame((-X, U, GZ), (0, 0, 1)); wall(UPPER, 2 * X, 0, H - U, "wall_red", [], [(12.7 - 1.42, 12.7 + 1.42)], passes=[(12.7 - 1.22, 12.7 + 1.22, 0, 2.85)], h=.95)
# trần ô
for z in np.linspace(GZ, ZS, 5)[1:-1]: box(W0, (-X, H - .28, z - .13), (X, H, z + .13), "wood", .03)
for x in np.linspace(-X, X, 6)[1:-1]: box(W0, (x - .11, H - .24, GZ), (x + .11, H, ZS), "wood", .03)
for x in np.linspace(-X, X, 6)[1:-1]:
    for z in np.linspace(GZ, ZS, 5)[1:-1]: lathe(W0.at(x, H - .36, z), [(1e-4, 0), (.05, .01), (.1, .05), (.13, .09)], "brass", 16)
# phần sảnh nằm dưới đầu cầu thang, có ba cột đỡ
flat(down(0, LH_, 0), -X, X, ZN, GZ, "plaster")
fas = wall_frame((-X, 0, GZ), (0, 0, 1)); box(fas, (0, U - .34, -.06), (2 * X, U - .004, .02), "wood", .006); mould(fas.at(0, U - .02), [(.02, -.12), (.05, -.1), (.06, -.05), (.1, -.03), (.1, .02), (.0, .025)], 0, X + SX, "wood"); mould(fas.at(0, U - .32), [(.0, -.04), (.05, -.03), (.06, .02), (.02, .05)], 0, X + SX, "wood"); garland(fas, .35, X + SX - .35, U - .16, .10, 8)
for x in (-6.55, -2.3, 2.3):
    c = W0.at(x, 0, GZ - .28); box(c, (-.24, 0, -.24), (.24, .14, .24), "stone", .02); box(c, (-.25, U - .5, -.25), (.25, U - .36, .25), "stone", .02)
    lathe(c, [(.22, .14), (.235, .18), (.21, .23), (.18, .25), (.2, .29), (.172, .33), (.165, 1.6), (.142, U - .74), (.165, U - .72), (.165, U - .69), (.15, U - .67), (.17, U - .6), (.225, U - .5)], "stone", 26)
box(W0, (-X, 0, ZN), (-X + .001, .001, ZN + .001), "wood")
# cầu thang
run, rise = (SZ0 - GZ) / STEPS, U / STEPS
for i in range(STEPS):
    z = SZ0 - run * i; y = rise * (i + 1); box(W0, (SX, y - rise, z - run - .02), (X, y - .035, z), "wood", .003); box(W0, (SX, y - .04, z - run), (X, y, z + .035), "wood", .012)
    box(W0, (SX + .55, y - .002, z - run + .0), (X - .55, y + .012, z + .042), "carpet", .006); box(W0, (SX + .55, y - rise, z), (X - .55, y, z + .012), "carpet", .004)
    cyl(W0.at(SX + .5, y - rise + .022, z + .02, rz=-90), .009, 0, X - SX - 1.0, "brass", 8)
    for k in range(2): zz = z - run * (.25 + .5 * k); baluster(W0.at(SX + .03, y, zz), .86 + rise * (.25 + .5 * k) - rise * .5)
A = math.degrees(math.atan2(U, SZ0 - GZ)); L = math.hypot(U, SZ0 - GZ); rail = Fr((SX + .03, .92, SZ0), np.column_stack([norm((0, U, GZ - SZ0)), norm(np.cross((1, 0, 0), (0, U, GZ - SZ0))), (1, 0, 0)])); handrail(rail, L)
newel(W0.at(SX + .03, 0, SZ0 + .1), 1.3)
newel(W0.at(SX + .03, U - .1, GZ + .07), 1.15)
WR = Fr((X, U, GZ), np.column_stack([norm((0, -U, SZ0 - GZ)), norm((0, SZ0 - GZ, U)), (-1, 0, 0)])); box(WR, (0, .02, 0), (L + .1, .34, .045), "wood", .012); tube(WR, [(.12, .95, .085), (L - .05, .95, .085)], .026, "wood", 10, True); [tube(WR.at(L * k), [(0, .95, .085), (0, .89, .07), (0, .87, 0)], .009, "brass", 6) for k in (.05, .28, .5, .72, .95)]      # ván chân và tay vịn áp tường đông
# hông cầu thang: ván dốc che đầu bậc và đỡ lan can, dưới nó là mảng tường ốp gỗ chia ô, cạnh trên chạy theo độ dốc
sf = Fr((SX - .004, 0, GZ), np.column_stack([(0, 0, 1), (0, 1, 0), (-1, 0, 0)])); LZ = SZ0 - GZ; under = lambda x, d=0.0: U * (1 - x / LZ) - d
GX = np.linspace(0, LZ, 58); PP = [(x, max(under(x, .06), 0) * q / 24, 0) for x in GX for q in range(25)]; add("wood", sf, PP, [(0, 0, 1)] * len(PP), [(p[1] / 1.3, p[0] / 1.3) for p in PP], [(25 * i + q, 25 * i + 25 + q, 25 * i + 26 + q, 25 * i + 1 + q) for i in range(57) for q in range(24)])
st = Fr((SX + .03, 0, SZ0), rail.R); box(st, (-.02, -.27, -.055), (L, .13, .035), "wood", .012, .3); box(st, (-.04, .13, -.08), (L, .168, .06), "wood", .012, .3); fm = Fr(st.p((L, 0, -.055)), st.R * np.array((-1, 1, -1)))
mould(fm, [(0, -.31), (.022, -.305), (.034, -.275), (.022, -.24), (0, -.235)], 0, L, "wood"); mould(fm, [(0, .055), (.016, .06), (.022, .085), (.014, .105), (0, .11)], 0, L, "wood"); mould(sf, SKIRT, 0, LZ, "wood")
RIM = [(0, 0), (0, .030), (.018, .036), (.038, .022), (.052, .0)]
for i in range(6):
    a = .24 + i * 1.19; b = a + 1.01; ta, tb = under(a, .46), under(b, .46)
    if tb < .62: continue
    c_ = [(a, .32), (b, .32), (b, tb), (a, ta)]; [sweep(sf, [np.array(p) + (np.array(q) - p) * e for e in np.linspace(0, 1, 5)], RIM, "wood") for p, q in zip(c_, c_[1:] + c_[:1])]
    panel(sf, [(a + .10, .42), (b - .10, .42), (b - .10, under(b - .10, .46) - .11), (a + .10, under(a + .10, .46) - .11)], 0, .02, "wood")
# mặt sau cầu thang
bk = wall_frame((SX, 0, GZ), (0, 0, -1)); bk = Fr((X, 0, GZ - .005), np.column_stack([(-1, 0, 0), (0, 1, 0), (0, 0, -1)])); flat(bk, 0, X - SX, 0, U - .3, "wall_red"); wainscot(bk, 0, X - SX)
for x, y, w, h in ((4.4, 3.9 + 2.0, .62, .8), (7.0, 3.2 + 1.4, .75, .55), (9.4, 3.6, .6, .75)): painting(EAST, x, y, w, h)
painting(WEST, 2.8, 4.3, .8, .6); painting(NORTH, 4.4, 2.35, .62, .46); painting(NORTH, 10.15, 2.35, .45, .58)
for x, w, h in ((2.2, 1.0, .74), (5.75, .74, .98), (9.3, 1.0, .74)): painting(UPPER, x, 2.42, w, h); holly(UPPER.at(x, 2.42 + h + .13, .06), 1.5)
for f_, x, y in ((UPPER, 3.95, 2.2), (UPPER, 7.55, 2.2), (NORTH, 2.6, 2.1), (NORTH, 9.25, 2.1), (NORTH, 13.35, 2.05), (EAST, 5.7, 5.4), (EAST, 11.4, 2.5), (WEST, 4.7, 2.25), (WEST, 9.3, 2.25)): sconce(f_, x, y, 19)
# đồ sảnh
RUG = [(-.2, 1.5, 1.75, 3.5)]
flat(up(-.2, .014, 1.5), -1.75, 1.75, -3.5, 3.5, "rug", uv01=True)
armchair(W0.at(-4.3, 0, 2.5, ry=-125)); armchair(W0.at(-4.3, 0, -.5, ry=-55)); round_table(W0.at(-4.75, 0, 3.45)); candle(W0.at(-4.75, .69, 3.45), .16, .016, 5)
for k in range(4): box(W0.at(-4.63, .68 + k * .034, 3.6, ry=14 * k), (-.1, 0, -.075), (.1, .032, .075), "leather" if k % 2 else "velvet", .006)
clock(NORTH.at(11.3, 0, .1))
TREE = W0.at(2.75, 0, -.8); tree(TREE, 5.4, 1.55, 250); gifts(TREE, ((-1.25, .55, .34, 12, "velvet", "brass"), (-.80, 1.15, .28, -24, "silk_green", "pal_gold"), (-.15, 1.42, .36, 8, "pal_navy", "pal_white"), (.45, 1.30, .24, 40, "silk_gold", "pal_red"), (-1.52, -.10, .26, 65, "carpet", "brass"), (-1.05, .95, .17, -50, "pal_cream", "bauble"), (.12, 1.62, .18, 25, "velvet", "pal_gold")))
garland(WEST.at(7), -1.4, 1.4, 1.69, .6, 5); [stocking(WEST.at(7 + x, 1.57, .52), m, 1.0) for x, m in ((-.95, "velvet"), (-.45, "pal_green"), (.45, "velvet"), (.95, "pal_navy"))]; gong(WEST.at(4.45, 0, .34)); holly(WEST.at(7, 4.32, .32), 1.7); mistletoe(W0.at(.7, U - .34, GZ - .02), 1.4)
for x in (-4.1, 4.1): candle_row(SOUTH.at(x + X, 1.0, -.08), (-.55, 0, .55), 7)
q = NORTH.at(4.4, 0, .1); box(q, (-.65, .78, 0), (.65, .83, .38), "wood", .015); box(q, (-.6, .64, .03), (.6, .78, .35), "wood", .01); [lathe(q.at(a, 0, b), [(.02, 0), (.028, .05), (.018, .1), (.022, .4), (.036, .6), (.036, .65)], "wood", 10) for a in (-.55, .55) for b in (.07, .31)]; lathe(q.at(0, .83, .19), [(.05, 0), (.06, .02), (.1, .12), (.11, .2), (.06, .3), (.045, .34), (.07, .38), (.06, .37), (1e-4, .3)], "dial", 20)
# đèn chùm
c = W0.at(-.2, 5.55, 1.5); cyl(c.at(0, .5), .014, 0, H - 5.55 - .5, "iron", 8); lathe(W0.at(-.2, H, 1.5), [(1e-4, -.10), (.03, -.095), (.05, -.06), (.13, -.035), (.16, -.02), (.16, .0)], "brass", 24); lathe(c, [(1e-4, -.25), (.04, -.22), (.07, -.15), (.04, -.06), (.03, 0), (.08, .08), (.1, .16), (.05, .26), (.025, .36), (.03, .5), (1e-4, .52)], "brass", 18); ring(c.at(0, .02), .78, .022, "brass", 48); ring(c.at(0, .34), .42, .016, "brass", 36)
for R_, y_, k_ in ((.78, .02, 12), (.42, .34, 6)):
    for i in range(k_):
        q = c.at(0, y_, 0, ry=360 / k_ * i); lathe(q.at(R_, .015), [(.012, 0), (.02, .02), (.04, .04), (.04, .046), (1e-4, .046)], "brass", 10); candle(q.at(R_, .065), .12, .012)
        if i % 2 == 0: cyl(q.at(0, .0, 0, rz=-90), .009, .03, R_, "brass", 6); cyl(q.at(R_, 0, 0, rz=math.degrees(math.atan2(R_, 1.0 - y_ * .9))), .005, 0, math.hypot(R_, 1.0 - y_ * .9), "brass", 5)
lamp(c, 0, .55, 0, 230); lamp(c, 0, -.5, 0, 110)
# ================= PHÒNG SIMEON (viết theo hệ trục riêng, SIM xoay và đặt vào cuối hành lang)
SIM = Fr((-11.8, 0, -5.2), np.diag([-1.0, 1.0, -1.0])); zone("simeon", (-16.3, -7.3, U, RH, 2.0, 8.0), SIM)
solid(W0, (-RX, U - .3, RZ1), (RX, U, ZN)); solid(W0, (-RX, RH, RZ1), (RX, RH + .2, RZ0))
# khung cửa phòng Simeon
flat(up(0, U, 0), -DW, DW, -ZN, -RZ0, "parquet")
for s in (-1, 1): box(W0, (s * DW, U, ZN - .005), (s * (DW + .02), U + DH, RZ0 + .005), "wood", .003)
box(W0, (-DW, U + DH, ZN - .005), (DW, U + DH + .02, RZ0 + .005), "wood", .003)
box(W0, (-DW - .06, U, RZ0 - .028), (-DW - .0005, U + DH, RZ0 + .03), "wood", .001); flat(up(0, U - .003, 0), -DW - .05, DW + .05, -ZN - .06, -RZ0 + .06, "parquet", k=.3)     # bịt khe sau bản lề và dưới ngưỡng
for s in (-1, 1): box(W0, (s * (DW + .0008), U, ZN - .012), (s * (DW + .05), U + DH, ZN + .012), "wood", .001)     # và khe giữa khuôn cửa với nẹp cửa phía hành lang
WL, WD, WH = 2 * RX, RZ0 - RZ1, RH - U
flat(up(0, U, 0), -RX, RX, -RZ0, -RZ1, "parquet"); flat(down(0, RH, 0), -RX, RX, RZ1, RZ0, "plaster")
wall(RS, WL, 0, WH, "wall_gold", [], [(RX - DW - .17, RX + DW + .17)], h=1.1, passes=[(RX - DW, RX + DW, 0, DH)]); architrave(RS.at(RX), DW, DH)
wall(RN, WL, 0, WH, "wall_gold", [(RX + q - .8, RX + q + .8, .9, 2.95) for q in (-2.2, 2.2)], [(RX + q - .94, RX + q + .94) for q in (-2.2, 2.2)], h=1.1)
for q, gp in ((-2.2, .05), (2.2, 0)): wainscot(RN, RX + q - .94, RX + q + .94, .85); window(RN, RX + q, .9, 2.95, .8, gap=gp)   # một cửa hở 5 cm, một cửa chốt
wall(RW, WD, 0, WH, "wall_gold", [], [(3 - 1.21, 3 + 1.21)], h=1.1); fireplace(RW.at(3), .85, 1.15, None, 270); painting(RW, 3, 2.55, .72, .5)
wall(RE, WD, 0, WH, "wall_gold", [], h=1.1)
flat(up(-.6, U + .014, -10.2), -1.5, 1.5, -2.1, 2.1, "rug", uv01=True)
b = Fr((RX - .1, U, -10.7), np.column_stack([(0, 0, 1), (0, 1, 0), (-1, 0, 0)]))   # đầu giường áp tường đông
box(b, (-.98, .2, 0), (.98, .42, 2.15), "wood", .02); box(b, (-.92, .4, .06), (.92, .66, 2.08), "bedding", .07); box(b, (-.95, .5, .7), (.95, .71, 2.13), "velvet", .06); box(b, (-.95, .22, 2.08), (.95, .6, 2.16), "velvet", .03)
for s in (-1, 1): box(b.at(s * .44, .62, .1, rx=-22), (-.36, 0, 0), (.36, .17, .44), "bedding", .08); box(b, (s * .93, .3, .72), (s * .99, .69, 2.1), "velvet", .025)
box(b, (-.98, .3, 0), (.98, 1.5, .07), "wood", .02); box(b, (-.8, .75, .06), (.8, 1.4, .1), "wood", .03)
for sx in (-.95, .95):
    for z_ in (.04, 2.12): lathe(b.at(sx, 0, z_), [(.05, 0), (.06, .1), (.045, .2), (.05, .6), (.034, .7), (.045, .85), (.03, 1.0), (.026, 2.2), (.04, 2.3), (.04, 2.42)], "wood", 14)
box(b, (-1.05, 2.4, -.02), (1.05, 2.52, 2.24), "wood", .025); 
for s in (-1, 1):
    side = Fr(b.p((s * 1.0, 0, 0)), np.column_stack([b.n((0, 0, 1)), b.n((0, 1, 0)), b.n((-s, 0, 0)) * (1 if s > 0 else 1)])); 
    cloth(b.at(s * .98, 0, .04, ry=-90), 0.0, .5, .12, 2.4, .045, 4, "velvet", (1.2, .1, .5), 30); cloth(b.at(s * .98, 0, 2.12, ry=-90), -.34, .02, .12, 2.4, .04, 3, "velvet", (1.2, -.05, .4), 26); cloth(b.at(s * 1.0, 0, 0, ry=-90), .0, 2.2, 2.12, 2.42, .02, 14, "velvet", None, 70, 3)
cloth(b.at(0, 0, 2.2), -1.02, 1.02, 2.12, 2.42, .02, 14, "velvet", None, 70, 3)
# bàn viết giữa hai cửa sổ, ghế, tủ sách
d = desk(W0.at(0, U, -12.35)); candle(d.at(.45, .915, -.12), .14, .014, 22); lathe(d.at(.45, .784, -.12), [(.06, 0), (.065, .012), (.02, .03), (.016, .1), (.034, .12), (1e-4, .12)], "brass", 14)
armchair(W0.at(-2.35, U, -8.6, ry=-150)); bookcase(RS.at(1.75, 0, .06))
# hiện trường (CASE-01.md mục 3 và 5). SW nhận toạ độ thật của ngôi nhà
SW = Fr((-11.8, 0, -5.2), np.diag([-1.0, 1.0, -1.0])); open_safe(W0.at(-4.08, U, -12.82, ry=35)); heap(SW.at(-9.75, U, 6.35)); wash_stand(SW.at(-16.28, U, 7.2, ry=90)); cord_marks(RN.at(RX - 2.2), .9)
pool(SW.at(-9.42, U, 4.95), ((0, 0, .50), (-.22, .34, .36), (-.30, -.30, .33), (.22, .42, .40), (.30, -.35, .46), (.05, .70, .27)), [(rng.uniform(-1.0, .3), rng.uniform(-1.1, 1.2), rng.uniform(.005, .022)) for _ in range(34)] + [(-.62, .10, .055), (-.70, .30, .035), (-.52, -.62, .045), (-.15, 1.02, .05)])
round_table(W0.at(3.95, U, -9.2), .26, .62); candle(W0.at(3.95, U + .63, -9.2), .15, .015, 28)
sconce(RS, 6.6, 2.0, 18); painting(RS, 7.6, 2.1, .4, .55)
door_leaf = Fr((-DW, U, RZ0 - .03), np.column_stack([(0, 0, -1), (0, 1, 0), (1, 0, 0)])); leaf(door_leaf, 2 * DW - .02, DH - .02, both=True); box(door_leaf, (1.1, .93, -.032), (1.2, 1.17, .032), "brass", .004); knob(door_leaf.at(1.15, 1.13, .032)); knob(door_leaf.at(1.15, 1.13, -.032, ry=180))
splinters(door_leaf.at(1.18, 1.05, .032), 18, .05, .20); splinters(door_leaf.at(1.18, 1.05, -.032, ry=180), 14, .05, .20); splinters(Fr((DW - .001, U + 1.05, (ZN + RZ0) / 2), np.column_stack([(0, 0, 1), (0, 1, 0), (-1, 0, 0)])), 16, .07, .26)
zone("prop_body", None, SIM); shroud(SW.at(-8.95, U + .004, 4.55, ry=-90)); catcher(SW.at(0, U + .0045, 0), -9.7, -7.95, 3.1, 6.0, (0, 1, 1, 1)); catcher(SW.at(0, U + .0155, 0), -10.4, -9.7, 3.1, 6.0, (1, 0, 1, 1))

# ================= CÁC PHÒNG KHÁC (sơ đồ: CASE-01.md mục 2)
# lối và cửa nối từ sảnh
zone("hall")
swing_door("dining", WEST.at(2.8), .58, D1, "hall", "dining"); swing_door("study", WEST.at(12.9), .58, D1, "hall", "study"); swing_door("passage", NORTH.at(1.2), .58, D1, "hall", "passage"); swing_door("drawing", NORTH.at(7.7), 1.0, 2.6, "hall", "drawing", double=True)
link("library", "E", X, -5.5, .58, D1, "hall", "library"); link("ballroom", "E", X, 6.35, 1.0, 2.6, "hall", "ballroom", double=True)
# chỗ treo áo sau cầu thang
chandelier(W0.at(5.75, LH_, -5.35), .44, 4, .55, 74)      # đèn treo nhỏ cho góc treo áo, nơi Magdalene từng nấp
box(bk, (.25, 1.6, .05), (2.35, 1.74, .085), "wood", .012)
for i, (m, l_, t_) in enumerate((("tweed", 1.02, 1.5), ("wool", 1.16, -1), ("velvet", 1.08, 1), ("wool", .98, -2))): coat(bk.at(.52 + i * .52, .03, .09), m, l_, t_)
box(bk, (.25, 1.88, 0), (2.35, 1.905, .3), "wood", .008); hat(bk.at(.78, 1.905, .17), "wool"); hat(bk.at(1.72, 1.905, .16, ry=25), "ebony", .17); [box(bk, (x_ - .02, 1.74, .0), (x_ + .02, 1.88, .22), "wood", .008) for x_ in (.42, 1.3, 2.18)]
solid(bk, (.2, 0, 0), (2.4, 2.0, .36)); box(bk, (.3, .3, .06), (2.3, .34, .32), "wood", .01); lathe(bk.at(2.3, 0, .55), [(.11, 0), (.12, .02), (.1, .05), (.12, .5), (.13, .52), (.115, .5), (1e-4, .1)], "brass", 18); [tube(bk.at(2.3 + dx, .1, .55 + dz), [(0, 0, 0), (dx * .6, .6, dz * .5), (dx * .9, .74, dz * .5), (dx * 1.8, .76, dz)], .012, "ebony", 7) for dx, dz in ((.04, .03), (-.05, .02), (.01, -.05))]

# ---- phòng ăn, ngay dưới phòng Simeon
r = room("dining", -16.3, -7.3, 2.0, 8.0, 0, LH_, "wall_green", E=[("pass", 5.2, .58, D1)], S=[("win", -14.0, .8, .75, 3.0, "velvet"), ("win", -9.6, .8, .75, 3.0, "velvet")], N=[("pass", -12.5, .5, D1)], W=[("gap", 5.0, 1.31)])
fireplace(r("W", 5.0), .8, 1.15, None, 230); painting(r("W", 5.0), 0, 2.55, .7, .48); garland(r("W", 5.0), -1.2, 1.2, 1.54, .6, 4)
t = W0.at(-11.9, 0, 5.1); rug(-11.9, 0, 5.1, 3.4, 6.2, 90)
box(t, (-2.15, .7, -.62), (2.15, .75, .62), "wood", .016); box(t, (-2.05, .62, -.52), (2.05, .7, .52), "wood", .01); solid(t, (-2.15, 0, -.62), (2.15, .76, .62)); box(t, (-2.17, .748, -.2), (2.17, .756, .2), "bedding", .003)
for x in (-1.45, 1.45):
    lathe(t.at(x), [(.07, .2), (.12, .24), (.07, .3), (.1, .42), (.13, .5), (.08, .58), (.12, .63)], "wood", 18); [tube(t.at(x), [(0, .28, 0), (.18 * a, .2, .3 * b), (.24 * a, .06, .42 * b), (.27 * a, .03, .47 * b)], [.05, .04, .03, .035], "wood", 10) for a in (-1, 1) for b in (-1, 1)]
for x in (-1.6, -.8, 0, .8, 1.6):
    for s in (-1, 1): k = random.uniform(-.06, .06); chair(t.at(x + k, 0, s * (.86 + abs(k)), ry=0 if s < 0 else 180)); solid(t, (x - .25, 0, s * .6), (x + .25, .95, s * 1.12))
    for s in (-1, 1): lathe(t.at(x, .75, s * .42), [(.06, .004), (.125, .012), (.13, .018), (.08, .012), (1e-4, .01)], "dial", 20); lathe(t.at(x + .17, .75, s * .33), [(.03, .002), (.004, .008), (.004, .07), (.028, .1), (.032, .14), (.027, .165)], "statue", 12)
chair(t.at(-2.55, 0, .1, ry=84)); chair(t.at(2.6, 0, -.15, ry=-100)); solid(t, (-2.8, 0, -.3), (-2.2, .95, .4)); solid(t, (2.3, 0, -.4), (2.85, .95, .2))
candelabra(t.at(-1.1, .756), 26); candelabra(t.at(1.1, .756), 26); [holly(t.at(x + .16 * math.cos(a), .762, .16 * math.sin(a), rx=-80, rz=math.degrees(a)), .9) for x in (-1.1, 1.1) for a in (.4, 2.5, 4.5)]; lathe(t.at(0, .756), [(.07, 0), (.08, .01), (.03, .04), (.03, .07), (.15, .13), (.19, .19), (.18, .19), (.05, .1), (1e-4, .1)], "brass", 24); [ball(t.at(.09 * math.cos(a), .92 + .05 * (i % 2), .09 * math.sin(a)), .045, ("bauble", "silk_gold", "pine")[i % 3], 10) for i, a in enumerate(np.linspace(0, 5.3, 6))]
s_ = r("N", -10.2); cabinet(s_, 1.0, .95, .52); painting(s_, 0, 2.05, .95, .55); candelabra(s_.at(-.75, .95, .27), 16); candelabra(s_.at(.75, .95, .27), 16); lathe(s_.at(0, .95, .27), [(.3, 0), (.32, .012), (.34, .02), (.3, .012), (1e-4, .008)], "brass", 28); [lathe(s_.at(x, .965, .25), [(.05, 0), (.06, .02), (.06, .1), (.02, .16), (.02, .2), (.03, .21), (.018, .24), (1e-4, .26)], "silk_gold", 14) for x in (-.12, .1)]
for c in (-14.2, -8.3): sconce(r("N", c), 0, 1.95, 16)
sconce(r("E", 3.2), 0, 1.95, 14); sconce(r("E", 7.2), 0, 1.95, 14); chandelier(W0.at(-11.9, LH_, 5.1), .55, 10, .75, 100)

# ---- phòng làm việc: điện thoại, bàn của Alfred
r = room("study", -13.3, -7.3, -7.0, -1.6, 0, LH_, "wall_green", dado=1.45, E=[("pass", -4.9, .58, D1)], W=[("win", -4.3, .8, .9, 2.9, "velvet")], S=[("gap", -10.3, 1.21)])
fireplace(r("S", -10.3), .7, 1.1, None, 170); painting(r("S", -10.3), 0, 2.45, .6, .42); garland(r("S", -10.3), -1.1, 1.1, 1.49, .6, 4)
for sd, c in (("S", -12.39), ("S", -8.2), ("N", -12.35), ("N", -10.55)): bookcase(r(sd, c, 0, .06), 2.96)
q = desk(W0.at(-11.35, 0, -4.4, ry=-90)); telephone(q.at(.5, .784, .0, ry=-14)); table_lamp(q.at(-.55, .784, .24), 26); armchair(W0.at(-12.35, 0, -4.4, ry=90)); solid(W0, (-12.8, 0, -4.85), (-11.9, 1.1, -3.95))
armchair(W0.at(-9.1, 0, -3.1, ry=-39)); solid(W0, (-9.55, 0, -3.5), (-8.65, 1.1, -2.7)); globe(W0.at(-8.6, 0, -6.35)); rug(-10.0, 0, -4.4, 2.3, 4.0, 90); sconce(r("E", -2.7), 0, 2.05, 12); painting(r("E", -6.3), 0, 2.1, .35, .45); painting(r("N", -8.55), 0, 2.3, .5, .36)

# ---- hành lang cửa vườn, treo chân dung
r = room("passage", -6.9, -4.7, -15.3, -7.3, 0, LH_, "wall_red", S=[("pass", -5.8, .58, D1)], N=[("pass", -5.8, .58, D1)], W=[("pass", -7.95, .45, 2.2)]); swing_door("garden", r("N", -5.8), .58, D1, "passage", "garden", back=False); [lamp(W0, x, 2.3, -16.0, 34) for x in (-7.3, -4.3)]   # hai đèn lồng ngoài cửa vườn rọi lên cánh cửa
rug(-5.8, 0, -11.3, 1.2, 7.6, 0, "runner", (1, 6)); garland(r("N", -5.8), -.78, .78, 2.74, .14, 3); wreath(r("E", -13.0, 1.75), .24, .07)
for k, (c, w, h_) in enumerate(((-9.2, .40, .52), (-11.3, .52, .678), (-13.4, .40, .52))): portrait(r("W", c), 0, 1.98, w, h_, k); lamp(r("W", c), 0, 2.72, .42, 9)   # Jennifer, Simeon thời trẻ, Adelaide
for c in (-10.3, -12.4): sconce(r("W", c), 0, 2.0, 24)
bench(r("E", -11.3, 0, .24)); painting(r("E", -11.3), 0, 2.0, .7, .5); vase(r("E", -14.4, 0, .3), 1.6, "silk_blue"); solid(r("E", -14.4, 0, .3), (-.2, 0, -.2), (.2, .6, .2)); sconce(r("E", -9.2), 0, 2.0, 24); chandelier(W0.at(-5.8, LH_, -11.3), .2, 3, .3, 40)

# ---- phòng khách xanh và vàng, cửa sổ lớn nhìn ra sân hiên
r = room("drawing", -4.4, 5.8, -15.3, -7.3, 0, LH_, "wall_blue", dado=.85, S=[("pass", .7, 1.0, 2.6)], E=[("pass", -11.9, .58, D1)], N=[("win", .7, 1.7, .4, 3.0, "silk_blue"), ("win", -2.9, .65, .4, 3.0, "silk_blue"), ("win", 4.3, .65, .4, 3.0, "silk_blue")], W=[("gap", -11.3, 1.41)])
fireplace(r("W", -11.3), .9, 1.2, None, 240); painting(r("W", -11.3), 0, 2.62, .85, .5); garland(r("W", -11.3), -1.3, 1.3, 1.59, .6, 4); candelabra(r("W", -10.2, 1.64, .28), 10); candelabra(r("W", -12.4, 1.64, .28), 10)
rug(-1.5, 0, -11.3, 2.7, 4.6, 90); sofa(W0.at(-2.2, 0, -13.05)); sofa(W0.at(-2.2, 0, -9.55, ry=180)); rect_table(W0.at(-2.2, 0, -11.3), .62, .36, .44); vase(W0.at(-2.35, .44, -11.35), .7, "silk_gold"); box(W0.at(-1.9, .44, -11.2, ry=20), (-.1, 0, -.14), (.1, .03, .14), "leather", .006)
armchair(W0.at(-.05, 0, -11.3, ry=-90), "silk_gold"); solid(W0, (-.5, 0, -11.75), (.4, 1.1, -10.85))
for x, z in ((-3.75, -13.1), (-3.75, -9.5)): side_table(W0.at(x, 0, z), .27, .6); table_lamp(W0.at(x, .6, z), 20)
g = W0.at(3.9, 0, -13.3); side_table(g, .48, .72)
for a in (20, 140, 260): chair(g.at(0, 0, 0, ry=a).at(0, 0, -.72), "silk_blue"); solid(g.at(0, 0, 0, ry=a), (-.25, 0, -.98), (.25, 1, -.45))
for i, (x, z, a) in enumerate(((.1, .15, 20), (-.18, .05, -30), (.05, -.2, 70), (.2, -.05, 5), (-.05, .28, 44))): box(g.at(x, .721, z, ry=a), (-.03, 0, -.045), (.03, .0015, .045), "dial", .0005)
g = r("E", -9.4); cabinet(g, .7, .9, .42); painting(g, 0, 1.95, .6, .5); table_lamp(g.at(-.4, .9, .22), 17); vase(g.at(.35, .9, .22), .9, "dial"); sconce(r("E", -13.6), 0, 2.0, 12)
zone("prop_balloons"); balloon_box(g.at(-.03, .9, .24, ry=6)); catcher(g.at(0, .902, 0), -.36, .30, 0, .43, (1, 1, 0, 1)); catcher(g.at(0, .003, 0), -.75, .95, .42, 1.35, (1, 1, 0, 1)); catcher(g.at(0, 0, .004, rx=90), -.55, .75, -1.45, -.9, (1, 1, 1, 0)); zone("drawing")   # chương 4: Lydia mang bóng bay và đồ trang trí ra treo
for c in (-2.6, 4.0): painting(r("S", c), 0, 2.05, .75, .55)
sconce(r("S", -1.05), 0, 2.0, 12); sconce(r("S", 2.45), 0, 2.0, 12); sofa(r("S", 4.0, 0, .55), "silk_gold", .7); chandelier(W0.at(1.2, LH_, -11.0), .6, 12, .65, 84)
swing_door("music", r("E", -11.9), .58, D1, "drawing", "music")

# ---- phòng nhạc
r = room("music", 6.1, 13.0, -15.3, -8.5, 0, LH_, "wall_sage", dado=.85, W=[("pass", -11.9, .58, D1)], N=[("win", 8.0, .75, .4, 3.0, "silk_gold"), ("win", 11.1, .75, .4, 3.0, "silk_gold")], E=[("pass", -11.9, .58, D1)], S=[("pass", 12.2, .5, D1)])
piano(W0.at(9.9, 0, -11.3, ry=62)); candelabra(W0.at(9.9, 0, -11.3, ry=62).at(.42, .963, -.12), 24); harp(W0.at(12.2, 0, -14.2, ry=-35)); rug(9.7, 0, -11.7, 2.6, 4.6, 90)
for i, x in enumerate((7.4, 8.15, 10.85)): c = r("S", x, 0, .34); chair(c, "silk_gold"); solid(c, (-.25, 0, -.28), (.25, 1, .25))
painting(r("S", 9.55), 0, 1.95, .8, .55); cabinet(r("S", 9.55), .55, .85, .4); vase(r("S", 9.55, .85, .2), .8, "silk_blue"); painting(r("W", -9.8), 0, 1.95, .5, .65); painting(r("E", -9.8), 0, 1.95, .6, .45)
for sd, c in (("W", -13.7), ("E", -13.7), ("S", 7.75), ("S", 10.9)): sconce(r(sd, c), 0, 2.05, 12)
chandelier(W0.at(9.6, LH_, -11.9), .42, 6, .55, 72)

# ---- hành lang tây tầng trên: từ sảnh, rẽ trái, qua hốc tượng, tới phòng Simeon
CH2, CX = 3.3, -11.8; zone("west_a", (-12.9, -7.3, U, U + CH2, -6.6, -4.4)); solid(W0, (-12.9, U - .3, -6.6), (-7.3, U, 1.8)); solid(W0, (-12.9, U + CH2, -6.6), (-7.3, U + CH2 + .2, 1.8))
flat(up(-10.1, U, -5.5), -2.8, 2.8, -1.1, 1.1, "parquet"); flat(down(-10.1, U + CH2, -5.5), -2.8, 2.8, -1.1, 1.1, "plaster"); rug(-10.05, U, -5.5, 1.2, 5.3, 90, "runner", (1, 4))
n_ = wall_frame((-12.9, U, -6.6), (0, 0, 1)); wall(n_, 5.6, 0, CH2, "wall_red", [], [(3.4 - .67, 3.4 + .67)], h=1.1, passes=[(3.4 - .5, 3.4 + .5, 0, D1)]); painting(n_, 1.6, 2.0, .62, .46); sconce(n_, 2.5, 2.05, 24); sconce(n_, 4.6, 2.05, 24); chandelier(W0.at(CX, U + CH2, -5.5), .2, 3, .3, 40)
wall(wall_frame((-7.3, U, -4.4), (-1, 0, 0)).at(-2.2), 2.2, 0, CH2, "wall_red", [], [(1.1 - CWD - .17, 1.1 + CWD + .17)], h=1.1, passes=[(1.1 - CWD, 1.1 + CWD, 0, CH)])
s_ = wall_frame((-7.3, U, -4.4), (0, 0, -1)); wall(s_, 3.4, 0, CH2, "wall_red", [], [], h=1.1, out=(0, 1)); painting(s_, 1.7, 2.0, .8, .55)
w_ = wall_frame((-12.9, U, 1.8), (1, 0, 0)); wall(w_.at(6.2), 2.2, 0, CH2, "wall_red", [(1.1 - .5, 1.1 + .5, .8, 2.6)], [(1.1 - .64, 1.1 + .64)], h=1.1); wainscot(w_, 7.3 - .64, 7.3 + .64, .75); window(w_, 7.3, .8, 2.6, .5, curtains=True)
zone("west_b", (-12.9, -9.4, U, U + CH2, -4.4, 1.8)); flat(up(CX, U, -1.3), -1.1, 1.1, -3.1, 3.1, "parquet"); flat(down(CX, U + CH2, -1.3), -1.1, 1.1, -3.1, 3.1, "plaster"); rug(CX, U, -1.55, 1.2, 6.6, 0, "runner", (1, 5))
wall(w_, 6.2, 0, CH2, "wall_red", [], [], h=1.1); painting(w_, 1.5, 2.0, .6, .45); painting(w_, 4.6, 2.0, .6, .45); sconce(w_, 3.05, 2.05, 30); bench(w_.at(5.15, 0, .30, ry=9))
AL = (2.5, 4.5, 0, 2.7); e_ = wall_frame((-10.7, U, -4.4), (-1, 0, 0)); wall(e_, 6.2, 0, CH2, "wall_red", [], [(AL[0] - .17, AL[1] + .17)], h=1.1, passes=[AL], out=(1, 0)); architrave(e_.at(3.5), 1.0, 2.7, "stone"); garland(e_.at(3.5), -1.15, 1.15, 3.02, .14, 3); painting(e_, 1.2, 2.0, .5, .4); sconce(e_, 5.35, 2.05, 20)
a_ = e_.at(3.5, 0, -1.2); flat(a_, -1, 1, 0, 2.7, "plaster"); flat(Fr(a_.p((0, 0, 1.2)), a_.R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)), -1, 1, 0, 1.2, "marble"); flat(Fr(a_.p((0, 2.7, 0)), a_.R @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)), -1, 1, 0, 1.2, "plaster")
for s in (-1, 1): flat(Fr(a_.p((s, 0, 0 if s > 0 else 1.2)), np.column_stack([a_.R @ (0, 0, s), a_.R @ (0, 1, 0), a_.R @ (-s, 0, 0)])), 0, 1.2, 0, 2.7, "plaster"); statue(a_.at(s * .5, 0, .60), -s * 14, mirror=s > 0)
flat(Fr(a_.p((0, -.003, 1.16)), a_.R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)), -1.02, 1.02, 0, .08, "marble", k=.3); solid(a_, (-1, 0, 0), (1, 2.7, 1.12)); skies.append((XF.p(a_.p((0, 2.55, .75))), np.array((0, -1.0, 0)), 1.6, .5, 9)); lamp(a_, 0, 2.2, 1.5, 7)
f_ = wall_frame((-10.7, U, 1.8), (0, 0, -1)); wall(f_, 2.2, 0, CH2, "wall_red", [], [(1.1 - DW - .17, 1.1 + DW + .17)], h=1.1, passes=[(1.1 - DW, 1.1 + DW, 0, DH)]); architrave(f_.at(1.1), DW, DH)

# ---- hành lang đông tầng trên: phòng khách nghỉ, phòng Pilar ở cuối
r = room("east", 7.3, 16.0, -6.6, -4.4, U, CH2, "wall_red", W=[("pass", CZ, CWD, 2.5)], E=[("pass", CZ, .58, D1)], N=[("pass", 9.6, .5, D1), ("pass", 13.0, .5, D1)], S=[("arch", 13.2, .5, 2.1, .3)])
rug(11.6, U, CZ, 1.2, 7.8, 90, "runner", (1, 6)); painting(r("N", 11.35), 0, 2.0, .55, .42); painting(r("S", 9.0), 0, 2.0, .7, .5); painting(r("S", 11.15), 0, 2.0, .45, .55); painting(r("S", 14.75), 0, 2.0, .5, .38); [plate(r("N", x, 1.55), t) for x, t in ((10.52, "David và Hilda"), (13.92, "Harry"))]
for sd, c in (("N", 8.3), ("N", 12.0), ("S", 10.15), ("N", 14.95)): sconce(r(sd, c), 0, 2.05, 22)
chandelier(W0.at(11.6, U + CH2, CZ), .2, 3, .3, 60)
g = r("N", 11.35); box(g, (-.45, .74, 0), (.45, .78, .3), "wood", .012); [lathe(g.at(a, 0, b), [(.018, 0), (.026, .05), (.018, .1), (.03, .6), (.03, .75)], "wood", 10) for a in (-.38, .38) for b in (.06, .25)]; vase(g.at(0, .78, .16), .8, "dial"); solid(g, (-.45, 0, 0), (.45, .8, .3))

g = r("E", CZ).at(.98, 1.62, .004); box(g, (-.15, -.045, 0), (.15, .045, .012), "brass", .004); box(g, (-.132, -.03, .01), (.132, .03, .0135), "dial", .001); plates.append(dict(p=g.p((0, 0, .0155)).round(4).tolist(), R=g.R.round(6).tolist(), text="Pilar Estravados", zone="east"))
zone("prop_ball_fallen"); stone_ball(W0.at(15.05, U + .012, -5.05)); catcher(W0.at(0, U + .0155, 0), 14.5, 15.5, -5.6, -4.9, (1, 1, 1, 0)); catcher(W0.at(0, U + .003, 0), 14.5, 15.5, -4.9, -4.5, (1, 1, 0, 1)); zone("east"); swing_door("pilar", r("E", CZ), .58, D1, "east", "pilar")

# ---- phòng Pilar, đầu kia của nhà (mở từ chương 3)
r = room("pilar", 16.3, 20.7, -8.2, -3.4, U, CH2, "wall_sage", W=[("pass", CZ, .58, D1)])
small_bed(r("N", 19.5, 0, .04)); side_table(r("N", 18.55, 0, .34), .23, .6); table_lamp(r("N", 18.55, .6, .34), 34); wardrobe(r("S", 17.35, 0, .02)); dressing_table(r("S", 19.35, 0, .02)); chair(r("S", 19.35, 0, 1.0).at(ry=180), "silk_gold"); solid(r("S", 19.35, 0, 1.0), (-.25, 0, -.25), (.25, 1, .25))
drawn_curtains(r("E", -5.75), .85, .12, 2.55, "silk_gold"); suitcase(r("E", -7.75, 0, .32).at(ry=12)); solid(r("E", -7.75, 0, .32), (-.33, 0, -.24), (.33, .3, .24)); rug(18.4, U, -5.5, 1.9, 2.9, 90); painting(r("N", 17.2), 0, 1.95, .42, .52); painting(r("E", -4.2), 0, 1.95, .4, .3); sconce(r("S", 18.3), 0, 2.0, 18); candelabra(r("S", 19.05, .74, .22), 9); chandelier(W0.at(18.4, U + CH2, -5.6), .2, 3, .3, 30)

# ================= CÁC PHÒNG MỞ THÊM (rooms_ground.py, rooms_upstairs.py) và cửa nối tới chúng
rooms_ground.build(); rooms_upstairs.build()
link("pantry", "N", 2.0, -12.5, .5, D1, "dining", "pantry"); link("servants", "W", -6.9, -7.95, .45, 2.2, "passage", "servants"); link("kitchen", "N", -10.3, -8.4, .45, 2.2, "servants", "kitchen")
link("billiard", "E", 13.0, -11.9, .58, D1, "music", "billiard"); link("library_north", "S", -8.5, 12.2, .5, D1, "music", "library"); link("back_stairs", "E", 17.9, -.3, .5, 2.2, "ballroom", "back_stairs"); link("store", "N", -3.1, 20.55, .45, 2.2, "back_stairs", "store")
link("alfred", "N", ZN, -2.1, .5, D1, "landing", "alfred", U); link("george", "N", ZN, 2.1, .5, D1, "landing", "george", U); link("bath_a", "W", -4.5, -8.6, .42, 2.2, "alfred", "bath_a", U); link("wing", "E", X, CZ, 1.0, 2.5, "landing", "east", U, double=True)
link("nursery", "N", -6.6, -9.5, .5, D1, "west_a", "nursery", U); link("david", "N", -6.6, 9.6, .5, D1, "east", "david", U, d=.7); link("harry", "N", -6.6, 13.0, .5, D1, "east", "harry", U)
link("bath_b", "W", 12.5, -1.3, .45, D1, "guest_hall", "bath_b", U); link("stephen", "W", 12.5, 2.6, .5, D1, "guest_hall", "stephen", U); link("poirot", "E", 13.9, 2.95, .5, D1, "guest_hall", "poirot", U)
zone("guest_hall"); opening(on("E", 13.9, -2.5, U), .43, 2.3, far="back_stairs")

# ================= TẦM NHÌN: khu nào thấy khu nào, có hở tường không
LINKS = [("hall", "landing"), ("landing", "west_a"), ("west_a", "west_b"), ("west_b", "simeon"), ("east", "guest_hall"), ("guest_hall", "back_stairs")]      # lối đi không có cửa
sight = manor_sight.look({0.0: [(-.4, 6.5)], float(U): [(0, -5.5)]}, [((5.7, 0, SZ0), (5.7, U, GZ)), ((19.9, 0, -2.5), (14.6, U, -2.5))], LINKS + [(d["a"], d["b"]) for d in doors],
                         blocked=[(1.3, 4.2, 0, 4, -2.3, .7), (SX - .3, X, 0, 3, GZ, SZ0 + .3), (14.3, 20.2, 0, 3, -3.2, -1.6), (-X, X, U, U + 2, GZ + .1, ZS), (14.7, 21.2, U, U + 2, -3.1, -1.9)], outer_doors=("garden",))

# ================= ĐIỂM ĐO SÁNG CHO NHÂN VẬT
def inside(p): return any((np.abs((np.asarray(p) - q["c"]) @ np.array(q["R"])) < np.array(q["s"]) / 2 + .04).all() for q in solids)
spots = [(z_, (x, y, z)) for z_, L_ in bounds.items() for b in L_ for y in (b[2] + 1.35,) for x in np.linspace(b[0] + .45, b[1] - .45, max(2, round((b[1] - b[0]) / 1.2))) for z in np.linspace(b[4] + .45, b[5] - .45, max(2, round((b[5] - b[4]) / 1.2))) if not inside((x, y, z))]; probes([p for _, p in spots]); print("điểm đo", len(spots))

# ================= CHÌA KHOÁ (dài khoảng 1 đơn vị, đầu chìa ở x = 0.55)
zone("key")
kx = W0.at(0, 0, 0, rz=-90)
lathe(kx, [(1e-4, -.375), (.034, -.37), (.034, -.275), (.04, -.262), (.06, -.245), (.045, -.228), (.036, -.222), (.058, -.205), (.066, -.19), (.058, -.175), (.036, -.158), (.034, -.13), (.044, -.12), (.044, -.105), (.034, -.095), (.0335, .2), (.043, .21), (.043, .225), (.034, .235), (.034, .54), (.028, .55), (1e-4, .55)], "keymetal", 28)
for a_, r_ in ((90, .085), (180, .085), (270, .085)): ring(W0.at(-.4 + .098 * math.cos(math.radians(a_)), .098 * math.sin(math.radians(a_)), 0, rx=90), r_, .021, "keymetal", 40, 10)
ring(W0.at(-.4, 0, 0, rx=90), .04, .016, "keymetal", 28, 8)
for a_ in (90, 180, 270): ball(W0.at(-.4 + .204 * math.cos(math.radians(a_)), .204 * math.sin(math.radians(a_)), 0), .026, "keymetal", 12)
box(W0, (.3, -.17, -.019), (.35, -.02, .019), "keymetal", .006); box(W0, (.385, -.17, -.019), (.45, -.02, .019), "keymetal", .006); box(W0, (.33, -.085, -.019), (.4, -.02, .019), "keymetal", .006); box(W0, (.3, -.17, -.019), (.42, -.135, .019), "keymetal", .006)
# vết xước do kìm nhỏ kẹp đầu chìa: nhiều vệt mảnh, ngắn, gần song song, dồn quanh hai phía của trụ chìa
rs_ = np.random.default_rng(1934)
for i in range(26): a_ = (0, 180)[i % 2] + rs_.normal(0, 24); l_ = rs_.uniform(.012, .046); w_ = rs_.uniform(.0005, .0011); q = W0.at(rs_.uniform(.462, .528), 0, 0, rx=-a_).at(0, 0, .0335, rz=rs_.normal(8, 9)); box(q, (-l_ / 2, -w_, -.002), (l_ / 2, w_, .0007), "scratch", .0002)

# ================= NƯỚNG VÀ XUẤT
def lights(light, aim):
    """Đèn trong nhà: lửa lò sưởi, nến, trăng và trời qua cửa sổ."""
    for p, n, pw, w, _ in fires:
        for dy, dz, e, sz in ((.05, .16, .7, .7), (.4, .5, .3, .5)):
            o = light("AREA", pw * e, (1, .40, .12), size=sz * w * 1.6, size_y=sz, shape="RECTANGLE"); aim(o, p + n * dz + np.array((0, dy, 0)), n + np.array((0, .12, 0)))
    for p, e in lamps: aim(light("POINT", e, (1, .62, .30), shadow_soft_size=.1), p)
    aim(light("SUN", 1.1, (.42, .6, 1), angle=.02), (0, 0, 0), MOON)
    for p, n, w, h, e in skies: aim(light("AREA", e, (.35, .55, 1), size=w, size_y=h, shape="RECTANGLE"), p, n)


ONLY_MAP = "map" in sys.argv[3:]      # chỉ nướng lại lightmap.png, khi hình khối và đèn không đổi
measured = bake_zones(OUT, "manor.glb", "lightmap.png", SAMPLES, lights, size=(2048, 4096), dens=28, light_range=4.0, fill=True, only_map=ONLY_MAP)
if ONLY_MAP: print("xong"); sys.exit()
export_key(os.path.join(OUT, "..", "interaction", "items", "key.glb"))
r4 = lambda p: [round(float(v), 4) for v in p]
table = {}
for (z_, p), c in zip(spots, measured): t_ = table.setdefault(z_, dict(at=[], light=[])); t_["at"] += r4(p); t_["light"] += r4(c.ravel())
json.dump(table, open(os.path.join(OUT, "light_probes.json"), "w", encoding="utf-8"))
json.dump(dict(flames=[[z_, r4(p)] for z_, p in flames], tree=[r4(p) for p in tree_lights], fires=[dict(p=r4(p), n=r4(n), w=w, zone=z_) for p, n, pw, w, z_ in fires], bounds=bounds, solids=solids, doors=doors, plates=plates, rugs=rugs, ramps=[[r4(p) for p in r] for r in ramps], mirrors=mirrors, links=LINKS, sight=sight),
          open(os.path.join(OUT, "source", "points.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("xong")
