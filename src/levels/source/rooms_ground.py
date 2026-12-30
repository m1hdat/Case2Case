"""Các phòng mở thêm ở tầng trệt: phòng quản gia, phòng gia nhân, bếp, phòng bi-a, thư viện, phòng khiêu vũ, cầu thang sau và kho đồ Giáng sinh.
Sơ đồ ở CASE-01.md mục 2. Cửa nối với các phòng cũ do build_manor.py đặt; góc nhìn và chỗ đứng của người trong nhà đã chừa sẵn."""
from manor_kit import *
import manor_kit as kit
from case_props import *
from fittings import *

DOOR_H, LOW = 2.35, 3.7       # cao cửa, trần tầng trệt
SERVICE_H = 2.2               # cửa khu gia nhân thấp hơn
P = "pal_"


def pantry():
    """Phòng quản gia cạnh phòng ăn: chỗ Tressilian lau bạc và ngồi nghỉ."""
    r = room("pantry", -13.3, -7.3, -1.3, 1.7, 0, 3.0, "paper_stripe", S=[("pass", -12.5, .5, DOOR_H)], W=[("win", .2, .45, 1.1, 2.3, None)])
    stone_sink(r("N", -11.15), .5); dresser(r("N", -8.45), .95); painting(r("N", -10.05), 0, 2.15, .26, .34)
    c = r("S", -9.5); cabinet(c, 1.25, .92, .5); tray(c.at(-.75, .92, .26)); candelabra(c.at(.95, .92, .25), 12); fruit_bowl(c.at(.45, .92, .27))
    for x, k in ((-.18, 1.0), (.13, .8)): shell(c.at(x, .92, .26), [(.13 * k, .10 * k, 0), (.135 * k, .105 * k, .02), (.12 * k, .09 * k, .07 * k), (.07 * k, .05 * k, .105 * k), (.012, .012, .118 * k), (.016, .016, .135 * k), (1e-3, 1e-3, .145 * k)], "silver", 26)      # nắp bạc đậy thức ăn
    s_ = c.at(0, 1.48); [box(s_, (-1.1, y, 0), (1.1, y + .03, .22), "wood", .008) for y in (0, .38)]; jars(s_.at(0, .03), 1.05, 12, 5, .22); [decanter(s_.at(x, .41, .11), m) for x, m in ((-.9, "silk_gold"), (-.72, "velvet"), (-.54, "silk_gold"))]; [lathe(s_.at(-.3 + .1 * i, .41, .11), [(.026, 0), (.004, .006), (.004, .055), (.026, .08), (.03, .115), (.026, .13)], "statue", 11) for i in range(12)]
    armchair(W0.at(-12.72, 0, -.72, ry=52)); solid(W0, (-13.1, 0, -1.1), (-12.35, 1.1, -.35)); t = W0.at(-12.0, 0, -.42); side_table(t, .2, .6); teapot(t.at(-.04, .6, -.03, ry=30), "silver"); cup(t.at(.1, .6, .09)); box(W0.at(-12.55, .50, -.60, ry=60), (-.14, 0, -.10), (.14, .006, .10), "dial", .001)
    rug(-10.2, 0, .25, 1.3, 2.4, 90); pendant(W0.at(-10.6, 3.0, .25), .62, 104); sconce(r("E", -.62), 0, 1.95, 13); pegs(r("E", .9), .42, ((-.18, "ebony", .98, 1), (.2, "bedding", .8, -2)))


def servants():
    """Phòng ăn của gia nhân: bàn dài, bảng chuông gọi, máy thu thanh."""
    r = room("servants", -13.4, -7.2, -10.3, -7.3, 0, 3.3, "plaster", dado=1.25, E=[("pass", -7.95, .45, SERVICE_H)], N=[("pass", -8.4, .45, SERVICE_H)], W=[("gap", -8.8, 1.01)])
    fireplace(r("W", -8.8), .5, .95, None, 130); [stocking(r("W", -8.8 + x, 1.22, .50), m, .8) for x, m in ((-.42, "velvet"), (-.14, P + "green"), (.14, "velvet"), (.42, P + "blue"))]; painting(r("W", -8.8), 0, 2.0, .42, .3); candle_row(r("W", -8.8, 1.39, .3), (-.75, .75), 5)
    t = W0.at(-10.55, 0, -8.85); rect_table(t, 1.2, .40, .74, P + "pinewood")
    for x in (-.8, 0, .8): chair(t.at(x, 0, -.70), "leather"); chair(t.at(x, 0, .70, ry=180 + 9 * x), "leather"); solid(t, (x - .25, 0, -.95), (x + .25, 1, -.45)); solid(t, (x - .25, 0, .45), (x + .25, 1, .95))
    teapot(t.at(-.1, .74, .02, ry=20)); [cup(t.at(x, .74, z)) for x, z in ((-.85, .22), (-.75, -.2), (.1, -.24), (.05, .24), (.8, -.2))]; [cracker(t.at(x, .77, z, ry=a), P + m) for x, z, a, m in ((.45, .05, 30, "red"), (.95, .12, -50, "green"), (-.5, .04, 75, "gold"))]; fruit_bowl(t.at(.62, .74, -.02), .8)
    bell_board(r("N", -11.2, 2.4), 9); wreath(r("N", -11.2, 1.72), .2, .06); c = r("S", -10.9); cabinet(c, .7, .9, .42); wireless(c.at(.2, .9, .06)); jars(c.at(-.4, .9, .06), .26, 3, 9, .17); pegs(r("S", -9.05), .8, ((-.5, "tweed", 1.0, 1), (0, "bedding", .82, -1), (.45, "wool", 1.1, 2))); basket(r("S", -8.42, 0, .22))
    pendant(W0.at(-10.55, 3.3, -8.85), .95, 74); sconce(r("E", -9.4), 0, 1.95, 12)


def kitchen():
    """Bếp lò gang đang đỏ lửa, bữa tiệc Giáng sinh dở dang trên bàn. Cửa sau cài then từ bên trong."""
    r = room("kitchen", -13.4, -7.2, -15.3, -10.6, 0, 3.3, "plaster", floor="tile_floor", dado=1.4, panel="tile", S=[("pass", -8.4, .45, SERVICE_H)], N=[("win", -11.6, .6, 1.0, 2.8, None), ("gap", -10.15, .67), ("win", -8.7, .6, 1.0, 2.8, None)], W=[("gap", -13.0, 1.33)])
    cooking_range(r("W", -13.0)); dresser(r("E", -12.75), .95); stone_sink(r("N", -8.62), .62); kitchen_table(W0.at(-10.25, 0, -12.95)); hung_larder(W0.at(-10.25, 3.3, -12.95), 1.15)
    g = r("N", -10.15); door(g, 0, .48, SERVICE_H); [(box(g, (-.44, y, .045), (.02, y + .05, .07), "iron", .006), box(g, (-.50, y - .02, .02), (-.42, y + .07, .08), "iron", .006), ball(g.at(-.12, y + .025, .09), .018, "iron", 8)) for y in (.55, 1.72)]; box(g, (-.56, 1.14, .055), (.56, 1.24, .10), "wood", .01); [box(g, (s * .53 - .03, 1.10, .0), (s * .53 + .03, 1.28, .12), "iron", .006) for s in (-1, 1)]; box(g, (-.48, 0, .06), (.48, .015, .36), P + "straw", .004)     # then, chốt và thanh chặn
    for x, m in ((-11.6, P + "red"), (-8.7, P + "red")): w = r("N", x); cloth(w.at(0, 0, .09), -.68, .68, 2.42, 2.93, .02, 9, m, None, 60, 3); cyl(w.at(-.74, 2.94, .09, rz=-90), .010, 0, 1.48, "brass", 8)      # rèm ngắn; bậu cửa có bình và nến
    candle_row(r("N", -11.6, 1.0, -.08), (-.35, .38), 6); vase(r("N", -11.6, 1.0, -.08), .55, "copper"); s = r("S", -11.35); [box(s, (-1.35, y, 0), (1.35, y + .03, .26), "wood", .008) for y in (1.5, 1.92, 2.34)]; [jars(s.at(0, y + .03, .02), 1.3, 14, k, .24) for k, y in enumerate((1.5, 1.92, 2.34))]; cabinet(s, 1.3, .9, .48); jars(s.at(.55, .9, .1), .6, 5, 11, .3); basket(s.at(-.7, .9, .26), .19, .13, (P + "orange", P + "brick", P + "orange"))
    crate(W0.at(-12.95, 0, -10.98, ry=6), .24, .2, .22, ((P + "straw", P + "roast"), .045, 24)); crate(r("E", -11.2, 0, .3).at(ry=90), .26, .2, .2, (P + "orange", .045, 26)); bucket(r("E", -14.75, 0, .3)); broom(r("E", -14.35, 0, .12)); pendant(W0.at(-11.35, 3.3, -11.75), .85, 66); pendant(W0.at(-9.3, 3.3, -14.1), .85, 66)


def billiard():
    """Phòng bi-a: giấy dán lá xanh sẫm, đèn ba chao, sừng nai."""
    r = room("billiard", 13.3, 18.0, -15.3, -8.5, 0, LOW, "paper_leaf", W=[("pass", -11.9, .58, DOOR_H)], N=[("win", 14.45, .7, .4, 3.0, "velvet", .3), ("win", 17.0, .6, .4, 3.0, "velvet", .3)], E=[("gap", -11.9, 1.26)])
    billiard_table(W0.at(15.65, 0, -11.9)); table_light(W0.at(15.65, LOW, -11.9), 96, 1.45); rug(15.65, 0, -11.9, 3.0, 4.6)
    fireplace(r("E", -11.9), .75, 1.1, None, 200); painting(r("E", -11.9), 0, 2.45, .62, .44); garland(r("E", -11.9), -1.1, 1.1, 1.50, .6, 4); candle_row(r("E", -11.9, 1.54, .3), (-.8, -.6, .7), 5)
    cue_rack(r("S", 16.2)); antlers(r("S", 15.05, 2.55), 1.15); sofa(r("S", 14.75, 0, .52), "leather", .72); antlers(r("W", -9.75, 2.4), .9); antlers(r("W", -14.1, 2.5), 1.0)
    c = r("W", -14.0); cabinet(c, .62, .9, .42); tray(c.at(-.2, .9, .22)); humidor(c.at(.32, .9, .2)); armchair(W0.at(17.3, 0, -9.35, ry=-140)); solid(W0, (16.9, 0, -9.75), (17.7, 1.1, -8.95)); t = W0.at(17.45, 0, -10.2); side_table(t, .2, .58); decanter(t.at(.02, .58)); palm(W0.at(13.74, 0, -10.25), .9)
    for sd, x in (("E", -9.6), ("E", -14.2), ("W", -10.75), ("S", 13.9)): sconce(r(sd, x), 0, 2.05, 13)


def humidor(f): box(f, (-.14, 0, -.09), (.14, .10, .09), "wood", .01); box(f, (-.145, .075, -.095), (.145, .115, .095), "wood", .012); box(f, (-.015, .055, .088), (.015, .09, .098), "brass", .003)


def library():
    """Thư viện: sách kín bốn tường, thang leo, lò sưởi, hai ghế da."""
    r = room("library", 7.3, 13.6, -8.2, -1.9, 0, LOW, "wall_green", dado=1.1, W=[("pass", -5.5, .58, DOOR_H)], N=[("pass", 12.2, .5, DOOR_H)], S=[("gap", 10.45, 1.24)])
    for sd, c in (("N", 8.66), ("N", 10.43), ("S", 8.24), ("S", 12.64), ("E", -7.0), ("E", -5.15), ("E", -3.3), ("W", -7.22), ("W", -3.62)): bookcase(r(sd, c, 0, .06), 2.96)
    fireplace(r("S", 10.45), .72, 1.12, None, 210); painting(r("S", 10.45), 0, 2.5, .66, .46); garland(r("S", 10.45), -1.1, 1.1, 1.52, .6, 4); clock_small(r("S", 10.45, 1.56, .26)); candle_row(r("S", 10.45, 1.56, .28), (-.8, .8), 6)
    ladder(r("E", -4.55, 0, .42), 2.7); rug(10.45, 0, -4.35, 2.4, 3.8, 90); armchair(W0.at(9.45, 0, -3.72, ry=-28)); armchair(W0.at(11.45, 0, -3.72, ry=28)); [solid(W0, (x - .42, 0, -4.12), (x + .42, 1.1, -3.3)) for x in (9.45, 11.45)]; t = W0.at(10.45, 0, -3.62); side_table(t, .25, .56); books(t.at(0, .56), ((-.05, .02, 30, .9, "leather", 0), (.08, -.06, -20, .8, "velvet", 0)))
    d = W0.at(10.3, 0, -5.95); rect_table(d, .95, .5, .77); green_lamp(d.at(-.55, .77, -.05), 34); green_lamp(d.at(.55, .77, -.05), 34); books(d.at(0, .77), ((0, .12, 6, 1.5, "leather", 1), (-.32, .25, 25, 1, "velvet", 0), (.34, .28, -15, 1, "carpet", 0), (.30, .30, 12, .9, "leather", 0))); chair(d.at(-.2, 0, .74, ry=172), "leather"); chair(d.at(.25, 0, -.76, ry=8), "leather"); solid(d, (-.45, 0, .5), (.05, 1, 1.0)); solid(d, (0, 0, -1.0), (.5, 1, -.5))
    globe(W0.at(8.05, 0, -4.55)); chandelier(W0.at(10.45, LOW, -5.0), .42, 6, .62, 74)


def ballroom():
    """Phòng khiêu vũ: tường kẻ sọc kem, trụ vàng, ba tấm gương, máy hát ở đầu xa. Đêm án mạng Stephen Farr bật đĩa nhạc ở đây."""
    r = room("ballroom", 7.3, 17.9, -1.6, 8.0, 0, LOW, "paper_stripe", dado=.85, panel="plaster", W=[("pass", 6.35, 1.0, 2.6), ("gap", 1.55, 1.42)], E=[("pass", -.3, .5, SERVICE_H)], S=[("win", x, .85, .4, 3.0, "silk_gold", .42) for x in (9.35, 12.6, 15.85)])
    ceiling_frame(7.3, 17.9, -1.6, 8.0, LOW, .7); [(ceiling_rose(x, LOW, 3.2, .5), chandelier(W0.at(x, LOW, 3.2), .62, 12, .52, 150)) for x in (10.1, 15.1)]
    fireplace(r("W", 1.55), .92, 1.2, None, 250); painting(r("W", 1.55), 0, 2.52, .85, .52); garland(r("W", 1.55), -1.35, 1.35, 1.60, .6, 5); candelabra(r("W", .55, 1.64, .28), 12); candelabra(r("W", 2.55, 1.64, .28), 12)
    for x in (9.55, 12.6, 15.65): g = r("N", x, 1.98); looking_glass(g, .62, 1.0); holly(g.at(0, 1.16, .07), 1.5)
    for sd, c in (("N", 7.62), ("N", 11.07), ("N", 14.13), ("N", 17.42), ("S", 7.62), ("S", 10.98), ("S", 14.22), ("S", 17.55), ("E", 1.3), ("E", 7.5), ("W", -1.25), ("W", 4.35)): pilaster(r(sd, c), LOW - .36)
    for sd, c in (("N", 8.12), ("N", 11.6), ("N", 13.6), ("N", 17.0), ("E", 4.9), ("W", 3.95)): sconce(r(sd, c), 0, 2.05, 12)
    for c in (1.95, 2.55, 4.75, 5.35): q = r("E", c, 0, .36); chair(q, "silk_gold"); solid(q, (-.25, 0, -.28), (.25, 1, .25))
    q = r("E", 3.38); cabinet(q, .42, .78, .5); gramophone(q.at(0, .78, .26)); t = r("E", 4.12, 0, .32); side_table(t, .22, .55); records(t.at(0, .55))
    b = r("E", 6.7, 0, .52); rect_table(b, .72, .34, .76, "bedding"); cloth(b.at(0, 0, .34), -.72, .72, .06, .745, .02, 12, "bedding", None, 60, 4); lathe(b.at(0, .76), [(.09, 0), (.10, .012), (.04, .035), (.05, .05), (.15, .10), (.185, .17), (.18, .172), (.14, .11), (1e-4, .09)], "silver", 28); lathe(b.at(0, .76), [(.168, .145), (1e-4, .146)], "velvet", 24); [lathe(b.at(x, .76, z), [(.026, 0), (.004, .006), (.004, .055), (.026, .08), (.03, .115), (.026, .13)], "statue", 11) for x, z in ((.32, -.1), (.42, .02), (.33, .14), (.52, -.08), (.52, .12), (.62, .03))]; fruit_bowl(b.at(-.48, .76, -.02), .95)
    for x, z in ((7.95, -.95), (7.95, 3.45), (17.42, .85)): palm(W0.at(x, 0, z), 1.05, "brass")
    top = LOW - .30
    for a, b_ in (((7.6, top, -1.3), (10.1, top + .12, 3.2)), ((7.6, top, 7.7), (10.1, top + .12, 3.2)), ((10.1, top + .12, 3.2), (15.1, top + .12, 3.2)), ((15.1, top + .12, 3.2), (17.6, top, -1.3)), ((15.1, top + .12, 3.2), (17.6, top, 7.7)), ((12.6, top, -1.35), (12.6, top, 7.75))): paper_chain(W0, a, b_, .42)
    mistletoe(W0.at(12.6, LOW, 3.2), 1.3); s = r("N", 12.6, 0, .02); [bench(r("N", x, 0, .28), .6) for x in (9.55, 15.65)]; cabinet(s, .6, .8, .4); vase(s.at(0, .8, .2), .9, "silk_blue")


def back_stairs():
    """Cầu thang sau: từ sảnh nhỏ cạnh phòng khiêu vũ lên cuối hành lang phòng khách nghỉ. Cửa hông cài then từ bên trong."""
    x0, x1, foot, za, zb, zc, lob = 14.2, 21.2, 19.9, -3.1, -1.9, 1.0, 18.2; n = 20; run, rise = (foot - 14.6) / n, U / n; top = U + 3.3
    zone("back_stairs", (x0, x1, 0, top, za, zb)); bounds["back_stairs"].append((lob, x1, 0, LOW, zb, zc)); solid(W0, (lob, -.3, za), (x1, 0, zc)); solid(W0, (lob, LOW, zb), (x1, LOW + .2, zc)); solid(W0, (x0, top, za), (x1, top + .2, zb))
    flat(up((lob + x1) / 2, 0, (za + zc) / 2), (lob - x1) / 2, (x1 - lob) / 2, (za - zc) / 2, (zc - za) / 2, "parquet"); flat(down((lob + x1) / 2, LOW, (zb + zc) / 2), (lob - x1) / 2, (x1 - lob) / 2, (zb - zc) / 2, (zc - zb) / 2, "plaster"); flat(down((x0 + x1) / 2, top, (za + zb) / 2), (x0 - x1) / 2, (x1 - x0) / 2, (za - zb) / 2, (zb - za) / 2, "plaster")
    N = wall_frame((x0, 0, za), (0, 0, 1)); wall(N, x1 - x0, 0, top, "plaster", [], wains=False, passes=[(20.55 - .45 - x0, 20.55 + .45 - x0, 0, SERVICE_H)], cornice=False, lap=.004); wainscot(N, foot - x0 + .03, 20.55 - .45 - .17 - x0, 1.1)
    S = wall_frame((lob, 0, zb), (0, 0, -1)); wall(S, lob - x0, 0, top, "plaster", wains=False, cornice=False, lap=.004); S2 = wall_frame((x1, LOW, zb), (0, 0, -1)); wall(S2, x1 - lob, 0, top - LOW, "plaster", wains=False, cornice=False, lap=.004); box(W0, (lob, LOW - .16, zb - .05), (x1, LOW + .06, zb + .09), "wood", .012)
    W = wall_frame((x0, 0, zb), (1, 0, 0)); wall(W, zb - za, 0, top, "plaster", passes=[(.6 - .43, .6 + .43, U, U + 2.3)], wains=False, cornice=False, lap=.004)
    E = wall_frame((x1, 0, za), (-1, 0, 0)); wall(E, zb - za, 0, top, "plaster", [(.3, .9, 4.7, 6.45)], wains=False, cornice=False, lap=.004); window(E, .6, 4.7, 6.45, .3, curtains=False, sky=26); e = E.at(zb - za); wall(e, zc - zb, 0, LOW, "plaster", gaps=[(1.0, 2.44)], h=1.1, lap=.004); wainscot(E, 0, zb - za, 1.1)
    g = e.at(1.72); door(g, 0, .48, SERVICE_H); [(box(g, (-.44, y, .045), (.02, y + .05, .07), "iron", .006), box(g, (-.50, y - .02, .02), (-.42, y + .07, .08), "iron", .006), ball(g.at(-.12, y + .025, .09), .018, "iron", 8)) for y in (.55, 1.72)]; [ring(g.at(.30 - .035 * i, 1.32 - .02 * math.sin(i * .6), .055, rx=90 * (i % 2)), .02, .005, "iron", 12, 5) for i in range(12)]     # cửa hông: hai chốt và dây xích
    s = wall_frame((x1, 0, zc), (0, 0, -1)); wall(s, x1 - lob, 0, LOW, "plaster", h=1.1, lap=.004); w = wall_frame((lob, 0, zc), (1, 0, 0)); wall(w, zc - zb, 0, LOW, "plaster", gaps=[(1.3 - .67, 1.3 + .67)], passes=[(.8, 1.8, 0, SERVICE_H)], h=1.1, lap=.004)
    # bậc gỗ trơ, hông cầu thang, tay vịn
    for i in range(n):
        xb = foot - run * i; y = rise * (i + 1); box(W0, (xb - run - .02, y - rise, za), (xb, y - .03, zb), "wood", .003); box(W0, (xb - run, y - .035, za), (xb + .03, y, zb + (.03 if xb > lob else 0)), "wood", .01)
        if xb > lob + .02:
            for k in range(2): xx = xb - run * (.25 + .5 * k); baluster(W0.at(xx, y, zb - .03), .86 + rise * (.25 + .5 * k) - rise * .5)
            pane(W0.at(0, 0, zb + .002), max(lob, xb - run), xb, 0, y - .03, 0, "wood", 3, (xb, 0, xb + run, y))
    box(W0, (x0, U - .3, za), (foot - run * n + .02, U, zb), "wood", .006); d = norm((-(foot - 14.6), U, 0)); rail = Fr((foot, .92, zb - .03), np.column_stack([d, np.cross((0, 0, 1), d) * (-1 if np.cross((0, 0, 1), d)[1] < 0 else 1), (0, 0, 0)])); rail.R[:, 2] = np.cross(rail.R[:, 0], rail.R[:, 1]); handrail(rail, (foot - lob) / (foot - 14.6) * math.hypot(foot - 14.6, U)); newel(W0.at(foot + .08, 0, zb - .03), 1.25); solid(W0, (lob, 0, zb - .06), (foot + .1, 2.6, zb + .02))
    L = math.hypot(foot - 14.6, U); q = Fr((foot, 1.0, za + .075), rail.R); tube(q, [(.05, 0, 0), (L - .1, 0, 0)], .024, "wood", 10, True); [tube(q.at(L * k), [(0, 0, 0), (0, -.06, 0), (0, -.08, -.07 * np.sign(rail.R[2, 2]))], .008, "brass", 6) for k in (.08, .3, .52, .74, .95)]
    ramps.append([(xx, yy, zz) for zz in (za, zb) for xx, yy in ((foot + run, 0), (14.6, U), (14.6, 0))]); solid(W0, (x0 - .3, U - .3, za), (14.62, U, zb))
    # đồ ở chân cầu thang
    pegs(s.at(1.9), .8, ((-.5, "tweed", 1.05, 1), (.05, "wool", 1.0, -2), (.5, "leather", .95, 1))); [boot(s.at(1.3 + .16 * i + .05 * (i % 2), 0, .22, ry=4 * i), 1) for i in range(6)]; umbrella_stand(s.at(2.72, 0, .25)); broom(e.at(2.68, 0, .10), -5); bucket(e.at(2.5, 0, .34)); log_basket(e.at(.45, 0, .34)); sconce(N, 4.6, 2.35 + .6, 40); sconce(s, .75, 1.95, 26); sconce(N, .9, U + 1.75, 26); lantern_hook(W0.at(20.6, LOW, -.45), 60)


def boot(f, k=1.0):
    """Chiếc ủng cao su để ở cửa hông."""
    tube(f, [(0, .33, -.02), (0, .20, -.025), (0, .08, -.02), (0, .045, .03)], [.052, .046, .043, .040], "ebony", 11); tube(f, [(0, .042, -.05), (0, .042, .03), (0, .038, .12), (0, .034, .17)], [.034, .040, .042, .028], "ebony", 10, True)


def lantern_hook(f, power=46):
    """Đèn bão treo ở hành lang gia nhân."""
    cyl(f.at(0, -.8), .004, 0, .8, "iron", 5); q = f.at(0, -1.16); lathe(q, [(.075, 0), (.08, .012), (.06, .05), (.045, .06)], "iron", 16); lathe(q, [(.045, .06), (.07, .12), (.065, .19), (.04, .23)], "shade", 16); lathe(q, [(.045, .23), (.05, .25), (.03, .30), (1e-4, .32)], "iron", 14); [tube(q, [(s * .078, .01, 0), (s * .09, .15, 0), (s * .05, .29, 0), (0, .36, 0)], .005, "iron", 5) for s in (-1, 1)]; lamp(q, 0, -.06, 0, power); lamp(q, 0, .42, 0, power / 5)


def store():
    """Kho đồ Giáng sinh: thùng cam, pháo giấy, quả châu, cây thông nhỏ treo quà cho gia nhân."""
    r = room("store", 15.6, 21.2, -8.2, -3.4, 0, 3.0, "plaster", dado=.5, S=[("pass", 20.55, .45, SERVICE_H)])
    for sd, c, w, k in (("N", 17.2, 1.45, 0), ("W", -5.85, 1.5, 1)):
        for j, q in enumerate(shelves(r(sd, c), w, (.42, .98, 1.54, 2.10), .36)):
            m = (j + k) % 4
            if m == 0: [crate(q.at(x, 0, .19), .24, .15, .16, f_) for x, f_ in zip(np.linspace(-w + .3, w - .3, 4), ((P + "orange", .042, 18), (("bauble", "brass", P + "blue"), .04, 18), (P + "roast", .02, 40), (("brass", "gilt"), .042, 18)))]
            elif m == 1: jars(q.at(0, 0, .06), w - .05, 14, 20 + j + k, .26)
            elif m == 2: [cracker(q.at(x, .03 + .055 * l, .11 + .075 * b), P + ("red", "green", "gold")[(a + b + l) % 3]) for a, x in enumerate(np.linspace(-w + .2, w - .2, 7)) for b in range(3) for l in range(2)]
            else: [snowman(q.at(x, 0, .13 + .09 * (i % 2)), 1.35) for i, x in enumerate(np.linspace(-w + .18, .1, 7))]; [gift(q.at(x, 0, .18, ry=12 * i), .2, .13, .17, p_, rb) for i, (x, p_, rb) in enumerate(((.45, "silk_green", P + "gold"), (.75, "velvet", "brass"), (1.08, P + "navy", P + "white")))]
    tree(W0.at(19.35, 0, -7.25), 2.0, .62, 110, 3); gifts(W0.at(19.35, 0, -7.25), ((-.55, .45, .24, 15, "velvet", "brass"), (.1, .62, .2, 40, "silk_green", P + "gold"), (.55, .35, .26, -20, P + "navy", P + "white"), (-.15, .82, .16, 70, "silk_gold", P + "red"))); solid(W0, (18.95, 0, -7.65), (19.75, 2, -6.85)); t = W0.at(17.6, 0, -5.55); rect_table(t, .7, .38, .76, P + "pinewood"); basket(t.at(-.42, .76, .02), .15, .12, ("bauble", "brass", "bauble_blue"), False); [box(t.at(.05, .76, .02, ry=a), (-.16, 0, -.11), (.16, .004, .11), P + m, .001) for a, m in ((8, "gold"), (-14, "red"), (28, "green"))]; paper_chain(t, (.2, .80, .1), (.62, .79, -.15), .02); lathe(t.at(.45, .76, .18), [(.03, 0), (.032, .04), (.02, .05), (1e-4, .05)], P + "teal", 12)
    trunk(r("E", -6.9, 0, .32)); trunk(r("E", -6.9, .51, .30, ).at(ry=3), "carpet"); crate(r("E", -5.65, 0, .35).at(ry=90), .3, .24, .26, (("bauble", P + "gold", P + "green"), .05, 22)); ladder(r("S", 18.2, 0, .02), 2.2, .19); wreath(r("S", 17.0, 1.6), .28); paper_chain(W0, (15.9, 2.75, -7.9), (20.9, 2.75, -3.7), .5); lantern_hook(W0.at(18.6, 3.0, -5.4), 104); pegs(r("S", 19.2), .35, ((0, "bedding", .8, 1),))


def build():
    for make in (pantry, servants, kitchen, billiard, library, ballroom, back_stairs, store): make()
