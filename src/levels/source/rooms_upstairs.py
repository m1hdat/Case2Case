"""Các phòng mở thêm ở tầng trên: đầu cầu thang (kín, đứng dưới sảnh không thấy cửa phòng ngủ), phòng trẻ con bỏ không, các phòng ngủ có phòng tắm, hành lang khách và phòng của Poirot.
Sơ đồ ở CASE-01.md mục 2. Cửa sổ tầng trên phía vườn đặt khớp với mặt sau nhà trong build_grounds.py."""
from manor_kit import *
import manor_kit as kit
from case_props import *
from fittings import *

DOOR_H, SERVICE, TALL = 2.35, 2.2, 3.3      # cao cửa phòng, cửa phòng tắm, trần tầng trên
W0_, W1_ = .95, 2.95          # bậu và đỉnh cửa sổ phía vườn
P = "pal_"


def rear(*xs, w=.62, cm="velvet", ext=.42): return [("win", x, w, W0_, W1_, cm, ext) for x in xs]


def stand_by(f, x, z, h=.62): f_ = f.at(x, 0, z); side_table(f_, .22, h); return f_.at(0, h)


def landing():
    """Đầu cầu thang chính. Tường phía sảnh xây kín, chỉ chừa lối vòm: ai chạy lên đây mới biết tiếng thét từ hướng nào."""
    r = room("landing", -7, 7, -7, -3.9, U, TALL, "wall_red", N=[("pass", -2.1, .5, DOOR_H), ("pass", 2.1, .5, DOOR_H)], W=[("arch", -5.5, 1.0, 2.25, .45)], E=[("pass", -5.5, 1.0, 2.5)], S=[("arch", 5.7, 1.22, 2.35, .5)])
    vault(r("S", 5.7), 1.22, 2.35, .5); vault(r("W", -5.5), 1.0, 2.25, .45, back=True); portiere(r("W", -5.5), 1.0, 2.98)
    rug(-.4, U, -5.45, 1.3, 11.6, 90, "runner", (1, 8)); [plate(r("N", x, 1.55), t) for x, t in ((-1.17, "Alfred và Lydia"), (3.03, "George và Magdalene"))]
    painting(r("N", 0), 0, 1.98, .82, .6); painting(r("N", -5.0), 0, 2.0, .62, .46); painting(r("N", 5.3), 0, 2.0, .62, .78); painting(r("S", -5.2), 0, 2.0, .6, .45); painting(r("S", -1.6), 0, 2.0, .85, .62); painting(r("S", 2.5), 0, 2.0, .48, .6)
    for sd, x in (("N", -3.6), ("N", 1.32), ("N", 4.12), ("S", -3.4), ("S", .55), ("S", 3.9)): sconce(r(sd, x), 0, 2.08, 13)
    c = r("S", -1.6); cabinet(c, .85, .86, .38); vase(c.at(0, .86, .19), .85, "silk_blue"); candelabra(c.at(-.62, .86, .19), 9); candelabra(c.at(.62, .86, .19), 9); bench(r("N", -5.0, 0, .26), .7); trunk(r("S", 2.5, 0, .3)); garland(r("N", 0), -.95, .95, 2.78, .06, 3)
    chandelier(W0.at(-2.4, U + TALL, -5.45), .24, 4, .3, 40); chandelier(W0.at(3.2, U + TALL, -5.45), .24, 4, .3, 40)


def nursery():
    """Phòng trẻ con của Alfred, David, George và Harry ngày bé, bỏ không từ lâu: đồ phủ khăn trắng, một ngọn nến, nhà búp bê làm y như Gorston Hall."""
    r = room("nursery", -13.4, -7.5, -15.3, -6.9, U, TALL, "paper_nursery", dado=.9, panel="plaster", S=[("pass", -9.5, .5, DOOR_H)], N=rear(-11.6, -8.75, cm="silk_blue", ext=.4))
    rocking_horse(W0.at(-10.1, U, -13.6, ry=-68), 1.12); d = W0.at(-12.55, U, -10.6, ry=90); rect_table(d, .62, .32, .56, P + "pinewood"); doll_house(d.at(0, .56)); candle(W0.at(-12.42, U + .582, -11.12), .10, .014, 30); lamp(d, 0, .8, .55, 9); candle_row(r("N", -8.75, W0_, -.08), (.05,), 14)
    cot(r("E", -13.4, 0, .5)); dust_sheet(W0.at(-8.35, U, -9.9, ry=-64), .72, .74, ((-.34, .34, -.32, .36, .50), (-.36, .36, -.42, -.22, 1.12)), 4); dust_sheet(r("W", -8.0, 0, .46), .82, .44, ((-.62, .62, -.30, .28, 1.62),), 9); shelf = r("W", -13.35); s = shelves(shelf, .62, (.34, .72, 1.10), .28, "plaster")
    [doll(s[2].at(-.42 + .27 * i, 0, .13), m, 1.15) for i, m in enumerate(("silk_rose", P + "navy", P + "green", P + "red"))]; teddy(s[1].at(-.3, 0, .14, ry=14), .9); [box(s[1].at(.02 + .06 * i, 0, .13), (-.02, 0, -.09), (.02, .22 - .02 * (i % 3), .09), m, .003) for i, m in enumerate((P + "red", P + "teal", P + "gold", P + "navy", P + "brick", P + "green"))]; blocks_and_ball(W0.at(-10.95, U, -11.9, ry=24)); basket(s[0].at(0, 0, .14), .13, .11, (P + "red", P + "blue", P + "gold"))
    lathe(W0.at(-9.35, U, -11.6), [(1e-4, 0), (.012, .01), (.075, .055), (.082, .07), (.05, .085), (.012, .09), (.010, .14), (1e-4, .145)], P + "red", 18)       # con quay
    rug(-10.5, U, -11.4, 2.0, 3.0, 0); chair(W0.at(-9.0, U, -14.4, ry=172), "silk_blue"); solid(W0, (-9.25, U, -14.65), (-8.75, U + 1, -14.15)); trunk(r("S", -12.3, 0, .34)); painting(r("E", -9.5), 0, 1.85, .36, .46); painting(r("W", -10.6), 0, 2.0, .34, .26); [painting(r("E", z), 0, 1.75, .2, .26) for z in (-12.0, -11.3)]


def alfred():
    """Phòng của Alfred và Lydia: phòng thay đồ, phòng ngủ giấy dán lá, bàn vẽ mẫu vườn của Lydia."""
    r = room("alfred", -4.5, -1.2, -9.9, -7.3, U, TALL, "paper_leaf", S=[("pass", -2.1, .5, DOOR_H)], W=[("pass", -8.6, .42, SERVICE)], N=[("arch", -2.85, 1.1, 2.25, .4)])
    wardrobe(r("E", -8.75, 0, .02), .72); wardrobe(r("S", -3.7, 0, .02), .55); sconce(r("E", -9.65), 0, 2.0, 10); rug(-2.7, U, -8.65, 1.4, 2.3); chandelier(W0.at(-2.85, U + TALL, -8.6), .2, 3, .3, 34)
    r = room("alfred", -7.2, -1.2, -15.3, -10.2, U, TALL, "paper_leaf", S=[("arch", -2.85, 1.1, 2.25, .4)], N=rear(-5.8, -2.9), E=[("gap", -12.9, 1.21)])
    vault(r("S", -2.85), 1.1, 2.25, .4); double_bed(r("W", -12.55, 0, .03), "silk_green", "wood", "velvet"); [night_stand(r("W", z, 0, .02), 20) for z in (-13.85, -11.25)]
    fireplace(r("E", -12.9), .7, 1.1, None, 190); painting(r("E", -12.9), 0, 2.4, .56, .4); candle_row(r("E", -12.9, 1.54, .3), (-.8, .8), 5); clock_small(r("E", -12.9, 1.54, .26)); armchair(W0.at(-2.35, U, -11.35, ry=-118), "silk_green"); solid(W0, (-2.75, U, -11.75), (-1.95, U + 1.1, -10.95))
    t = r("N", -4.35, 0, .42); rect_table(t, .62, .34, .75); box(t.at(-.1, .75, 0, ry=6), (-.30, 0, -.2), (.30, .004, .2), "dial", .001); [ball(t.at(-.28 + .13 * i, .757, -.06 + .05 * (i % 3)), .022, P + m, 8, .5) for i, m in enumerate(("green", "teal", "green", "gold"))]; [box(t.at(.36 + .015 * i, .75, .05 - .05 * i, ry=20 * i), (-.035, 0, -.05), (.035, .006, .05), P + m, .001) for i, m in enumerate(("red", "gold", "blue"))]; lathe(t.at(.48, .75, -.16), [(.035, 0), (.045, .06), (.04, .065), (1e-4, .05)], P + "brick", 14); tube(t.at(.48, .81, -.16), [(0, 0, 0), (.01, .07, .01), (-.01, .13, 0)], [.006, .012, .004], P + "green", 6); chair(t.at(0, 0, .66, ry=176), "silk_green"); solid(t, (-.25, 0, .42), (.25, 1, .92))      # mô hình vườn thu nhỏ đang phác
    c = r("S", -5.75); cabinet(c, .62, .92, .44); painting(c, 0, 1.95, .5, .38); vase(c.at(-.3, .92, .2), .8, "dial"); [holly(c.at(-.3 + dx, 1.22, .2 + dz, rx=-40, ry=a), .8) for dx, dz, a in ((0, .03, 0), (.05, -.03, 80), (-.05, -.02, 200))]; box(c.at(.3, .92, .22, ry=12), (-.14, 0, -.09), (.14, .09, .09), "leather", .01)
    rug(-4.2, U, -12.6, 2.4, 3.4, 90); sconce(r("S", -4.65), 0, 2.0, 11); sconce(r("E", -14.75), 0, 2.0, 11); chandelier(W0.at(-4.2, U + TALL, -12.7), .3, 5, .35, 56)


def bath_a():
    """Phòng tắm riêng của Alfred và Lydia."""
    r = room("bath_a", -7.2, -4.8, -9.9, -7.3, U, 3.0, "plaster", floor="tile_floor", dado=1.5, panel="tile", E=[("pass", -8.6, .42, SERVICE)])
    bath_tub(r("W", -8.55, 0, .48)); basin(r("S", -5.5)); radiator(r("N", -5.45), 8); towels(W0.at(-5.45, U, -9.35), .28); pendant(W0.at(-5.75, U + 3.0, -8.6), .5, 58, r=.16); sconce(r("S", -6.05), 0, 2.0, 7); box(r("N", -6.65, 0, .19), (-.16, .40, -.13), (.16, .44, .13), P + "white", .01); [cyl(r("N", -6.65 + a, 0, .19 + b), .012, 0, .41, P + "white", 8) for a in (-.12, .12) for b in (-.09, .09)]
    box(W0.at(-6.0, U, -8.55), (-.30, 0, -.42), (.30, .016, .42), "bedding", .007)


def george():
    """Phòng của George và Magdalene: màn lụa hồng, bàn phấn, áo quần đắt tiền; bàn giấy của ngài nghị sĩ."""
    r = room("george", -.9, 6.2, -15.3, -7.3, U, TALL, "paper_rose", dado=.95, panel="plaster", S=[("pass", 2.1, .5, DOOR_H)], N=rear(.7, 4.3, cm="silk_rose"), E=[("gap", -11.6, 1.26)])
    double_bed(r("W", -12.2, 0, .03), "silk_rose", "silk_rose", "silk_rose", "silk_gold", .9); [night_stand(r("W", z, 0, .02), 22) for z in (-13.6, -10.8)]; vanity(r("N", 2.5, 0, .02)); chair(r("N", 2.5, 0, .95).at(ry=180), "silk_rose"); solid(r("N", 2.5, 0, .95), (-.25, 0, -.25), (.25, 1, .25)); [candelabra(r("N", 2.5 + x, .74, .16), 7) for x in (-.5, .5)]
    fireplace(r("E", -11.6), .75, 1.12, None, 220); painting(r("E", -11.6), 0, 2.45, .62, .44); garland(r("E", -11.6), -1.1, 1.1, 1.52, .6, 4); sofa(W0.at(3.75, U, -11.6, ry=90), "silk_rose", .62); screen(W0.at(.35, U, -8.15, ry=-24), "silk_rose"); wardrobe(r("W", -9.0, 0, .02), .78); wardrobe(r("S", .05, 0, .02), .62)
    d = desk(r("S", 4.65, 0, .52)); green_lamp(d.at(-.5, .784, .1), 26); [box(d.at(.1 + .02 * i, .785 + .006 * i, .1, ry=9 * i), (-.11, 0, -.15), (.11, .005, .15), "dial", .001) for i in range(5)]; armchair(d.at(0, 0, .82, ry=180)); solid(d, (-.42, 0, .45), (.42, 1.1, 1.2)); trunk(r("E", -14.4, 0, .32)); suitcase(r("E", -14.4, .505, .3).at(ry=5)); [hatbox(r("E", -13.55, y, .3), k, m) for y, k, m in ((0, .24, "silk_rose"), (.24, .20, "silk_gold"), (.44, .17, P + "white"))]
    rug(2.6, U, -11.7, 3.2, 5.0, 90); painting(r("S", 3.35), 0, 2.0, .36, .46); painting(r("E", -8.9), 0, 1.95, .5, .38); sconce(r("E", -9.9), 0, 2.0, 12); sconce(r("S", 1.13), 0, 2.0, 11); chandelier(W0.at(2.4, U + TALL, -11.6), .38, 7, .35, 78)


def hatbox(f, r, m): lathe(f, [(1e-4, .002), (r * .96, .002), (r, .01), (r, r * .62), (r * 1.04, r * .62), (r * 1.04, r * .84), (r * .98, r * .87), (1e-4, r * .87)], m, 24); lathe(f, [(r * 1.045, r * .70), (r * 1.055, r * .72), (r * 1.055, r * .76), (r * 1.045, r * .78)], "silk_gold", 24)


def david():
    """Phòng của David và Hilda: giá vẽ, bút lông, giỏ len của Hilda."""
    r = room("david", 6.5, 11.9, -15.3, -7.3, U, TALL, "paper_stripe", S=[("pass", 9.6, .5, DOOR_H)], N=[*rear(8.0, cm="silk_blue"), *rear(11.05, cm="silk_blue", ext=.18)], W=[("gap", -11.4, 1.16)])
    double_bed(r("E", -11.7, 0, .03), "silk_blue", throw="silk_gold"); [night_stand(r("E", z, 0, .02), 20) for z in (-13.0, -10.4)]; fireplace(r("W", -11.4), .65, 1.05, None, 180); painting(r("W", -11.4), 0, 2.35, .5, .38); [stocking(r("W", -11.4 + x, 1.33, .49), m, .8) for x, m in ((-.2, "velvet"), (.2, P + "blue"))]
    easel(W0.at(7.45, U, -13.9, ry=38)); t = W0.at(8.35, U, -14.35); side_table(t, .22, .66); vase(t.at(.05, .66, -.05), .42, "dial"); [tube(t.at(.05, .80, -.05), [(0, 0, 0), (.03 * math.cos(a), .10, .03 * math.sin(a)), (.05 * math.cos(a), .19, .05 * math.sin(a))], [.003, .003, .006], P + "pinewood", 5) for a in (0, 1.3, 2.7, 4.2)]; shell(t.at(-.09, .66, .08), [(.09, .07, 0), (.10, .08, .006), (1e-3, 1e-3, .008)], P + "pinewood", 20); [ball(t.at(-.09 + .05 * math.cos(a), .669, .08 + .04 * math.sin(a)), .013, P + m, 7, .5) for a, m in zip(np.linspace(0, 5.2, 6), ("red", "gold", "blue", "green", "white", "brick"))]
    armchair(W0.at(8.2, U, -9.75, ry=-122), "silk_blue"); solid(W0, (7.8, U, -10.15), (8.6, U + 1.1, -9.35)); basket(W0.at(8.85, U, -9.35)); [tube(W0.at(8.85, U + .16, -9.35), [(s * .02, 0, 0), (s * .11, .17, .05)], .004, "silver", 5) for s in (-1, 1)]; wardrobe(r("W", -8.22, 0, .02), .74); c = r("E", -8.2); cabinet(c, .62, .92, .44); painting(c, 0, 1.9, .3, .4); table_lamp(c.at(-.35, .92, .2), 22); books(c.at(.25, .92, .22), ((0, 0, 20, 1, "leather", 0), (.02, .02, -10, .8, "silk_blue", 0)))
    rug(9.0, U, -11.6, 2.4, 3.4, 90); sconce(r("S", 8.4), 0, 2.0, 11); sconce(r("W", -13.2), 0, 2.0, 11); painting(r("S", 7.35), 0, 1.95, .38, .5); chandelier(W0.at(9.2, U + TALL, -11.4), .3, 5, .35, 54)


def harry():
    """Phòng của Harry: rương dán nhãn các hãng tàu, túi gậy golf, khay rượu."""
    r = room("harry", 12.2, 16.0, -8.2, -6.9, U, TALL, "paper_blue", S=[("pass", 13.0, .5, DOOR_H)], N=[("arch", 14.1, 1.5, 2.25, .45)]); golf_bag(r("E", -7.2, 0, .22)); pegs(r("S", 14.9), .55, ((-.25, "tweed", 1.0, 1), (.22, "leather", .95, -1))); sconce(r("E", -7.75), 0, 2.0, 11)
    r = room("harry", 12.2, 18.0, -15.3, -8.5, U, TALL, "paper_blue", S=[("arch", 14.1, 1.5, 2.25, .45)], N=rear(14.4, 17.0, cm="silk_gold"), W=[("gap", -11.7, 1.16)]); vault(r("S", 14.1), 1.5, 2.25, .45)
    double_bed(r("E", -11.9, 0, .03), "velvet", throw="silk_gold"); [night_stand(r("E", z, 0, .02), 20) for z in (-13.2, -10.6)]; fireplace(r("W", -11.7), .65, 1.05, None, 190); antlers(r("W", -11.7, 2.35), .8); candle_row(r("W", -11.7, 1.49, .3), (-.7, .7), 5)
    labelled_trunk(W0.at(15.35, U, -12.1, ry=-90)); labelled_trunk(r("N", 12.95, 0, .36)); suitcase(r("N", 12.95, .505, .34).at(ry=-8)); armchair(W0.at(13.7, U, -10.1, ry=-150)); solid(W0, (13.3, U, -10.5), (14.1, U + 1.1, -9.7)); t = stand_by(W0.at(0, U), 13.05, -10.15, .58); tray(t.at(ry=30), .19, .13); wardrobe(r("S", 16.9, 0, .02), .72); c = r("N", 15.7); cabinet(c, .42, .88, .42); globe_small(c.at(.1, .88, .2)); hat(c.at(-.22, .88, .2), "tweed")
    rug(15.1, U, -11.8, 2.4, 3.4, 90); painting(r("W", -9.3), 0, 1.95, .34, .44); painting(r("W", -14.1), 0, 1.95, .4, .3); sconce(r("E", -9.3), 0, 2.0, 11); chandelier(W0.at(14.9, U + TALL, -11.8), .3, 5, .35, 54)


def globe_small(f): lathe(f, [(.06, 0), (.065, .01), (.02, .025), (.012, .05), (1e-4, .05)], "wood", 14); ball(f.at(0, .145), .09, "silk_blue", 18); ring(f.at(0, .145, 0, rx=90, rz=20), .098, .004, "brass", 26, 5)


def guest_hall():
    """Hành lang khách: hẹp, dài, tối; cuối hành lang là cửa sổ trăng. Thông xuống cầu thang sau."""
    r = room("guest_hall", 12.5, 13.9, -4.1, 8.0, U, TALL, "wall_red", N=[("arch", 13.2, .5, 2.1, .3)], S=[("win", 13.2, .42, .8, 2.7, "velvet", .16)], W=[("pass", -1.3, .45, DOOR_H), ("pass", 2.6, .5, DOOR_H)], E=[("pass", -2.5, .43, 2.3), ("pass", 2.95, .5, DOOR_H)])
    vault(r("N", 13.2), .5, 2.1, .3); rug(13.2, U, 1.9, .9, 10.4, 0, "runner", (1, 9)); [plate(r(sd, c, 1.55), t) for sd, c, t in (("W", 3.52, "Stephen Farr"), ("E", 3.87, ""))]; zone("prop_name_card"); q = r("E", 3.87, 1.55); box(q, (-.146, -.031, .0128), (.146, .031, .0145), "dial", .0005); plates[-1].update(text="Hercule Poirot", prop="prop_name_card"); zone("guest_hall")      # thẻ tên của Poirot chỉ có từ khi ông ở lại
    for sd, c, w, h in (("W", .7, .34, .44), ("E", .4, .42, .32), ("W", 5.3, .42, .32), ("E", 6.0, .34, .44)): painting(r(sd, c), 0, 1.95, w, h)
    for sd, c, e in (("E", -.75, 24), ("W", 4.35, 24), ("E", 5.0, 18), ("W", -2.9, 16)): sconce(r(sd, c), 0, 2.05, e)
    c = r("S", 13.2, .74, .10); candle_row(c, (-.24,), 9); t = r("E", 7.0, 0, .2); box(t, (-.3, .74, -.18), (.3, .77, .12), "wood", .01); [lathe(t.at(a, 0, b), [(.016, 0), (.022, .05), (.014, .1), (.024, .6), (.024, .74)], "wood", 9) for a in (-.25, .25) for b in (-.14, .08)]; vase(t.at(0, .77, -.03), .7, "silk_blue"); solid(t, (-.3, 0, -.2), (.3, .8, .13))


def bath_b():
    """Phòng tắm chung của khách."""
    r = room("bath_b", 8.7, 12.2, -4.1, -.3, U, 3.0, "plaster", floor="tile_floor", dado=1.5, panel="tile", E=[("pass", -1.3, .45, DOOR_H)])
    bath_tub(r("W", -2.5, 0, .50)); basin(r("S", 10.45)); radiator(r("N", 10.4), 9); towels(W0.at(11.45, U, -3.6), .30); cabinet(r("S", 9.35), .35, .85, .36); jars(r("S", 9.35, .85, .04), .3, 4, 31, .16); screen(W0.at(10.35, U, -3.0, ry=62), "bedding"); pendant(W0.at(10.7, U + 3.0, -2.0), .5, 66, r=.17); sconce(r("S", 11.15), 0, 2.0, 8); box(W0.at(9.98, U, -1.7), (-.32, 0, -.45), (.32, .016, .45), P + "teal", .007)


def stephen():
    """Phòng của Stephen Farr: hành lý của người từ Nam Phi sang."""
    r = room("stephen", 7.3, 12.2, 0, 8, U, TALL, "paper_stripe", E=[("pass", 2.6, .5, DOOR_H)], S=[("win", 9.75, .95, .8, 2.9, "silk_green")], W=[("gap", 4.0, 1.16)])
    double_bed(r("N", 9.6, 0, .03), "silk_green", throw=P + "straw"); [night_stand(r("N", x, 0, .02), 20) for x in (8.3, 10.9)]; fireplace(r("W", 4.0), .65, 1.05, None, 180); painting(r("W", 4.0), 0, 2.35, .52, .38); armchair(W0.at(8.6, U, 5.55, ry=150)); solid(W0, (8.2, U, 5.15), (9.0, U + 1.1, 5.95)); t = stand_by(W0.at(0, U), 9.35, 5.95, .58); books(t, ((-.03, 0, 20, .9, "leather", 0), (.0, .0, -8, .7, "velvet", 0)))
    labelled_trunk(r("E", 5.2, 0, .32)); suitcase(r("E", 5.2, .505, .3).at(ry=6)); hat(r("E", 5.2, .70, .3), "tweed"); wardrobe(r("E", .95, 0, .02), .7); c = r("S", 11.55, 0, .30); side_table(c, .24, .66); globe_small(c.at(0, .66)); painting(r("E", 6.7), 0, 1.95, .5, .38); painting(r("W", 1.6), 0, 1.95, .4, .5); rug(9.6, U, 3.7, 2.4, 3.4, 0); sconce(r("E", 4.0), 0, 2.0, 11); sconce(r("W", 6.4), 0, 2.0, 11); chandelier(W0.at(9.7, U + TALL, 3.8), .3, 5, .35, 54)


def poirot():
    """Phòng dành cho Poirot: mọi thứ cân đối tuyệt đối, có lò sưởi hơi nước, bộ đồ chăm ria mép xếp thẳng hàng."""
    r = room("poirot", 14.2, 19.6, 1.0, 8.0, U, TALL, "paper_blue", W=[("pass", 2.95, .5, DOOR_H)], S=[("win", 15.55, .6, .8, 2.8, "silk_gold"), ("win", 18.25, .6, .8, 2.8, "silk_gold")])
    double_bed(r("E", 4.5, 0, .03), "silk_blue", "silk_blue", "silk_blue", "silk_gold"); [night_stand(r("E", 4.5 + s * 1.3, 0, .02), 24) for s in (-1, 1)]; [painting(r("E", 4.5 + s * 2.15), 0, 1.95, .32, .42) for s in (-1, 1)]
    d = r("S", 16.9, 0, .46); rect_table(d, .62, .36, .76); looking_glass_on(d.at(0, .76, -.16)); grooming(d.at(0, .76, .15)); [candle_row(d.at(s * .46, .76, -.12), (0,), 7) for s in (-1, 1)]; chair(d.at(0, 0, .72, ry=180), "silk_blue"); solid(d, (-.25, 0, .47), (.25, 1, .97)); radiator(r("N", 16.9), 13); painting(r("N", 16.9), 0, 1.95, .7, .5); [cabinet(r("N", 16.9 + s * 1.75), .5, .9, .42) for s in (-1, 1)]; [vase(r("N", 16.9 + s * 1.75, .9, .2), .8, "dial") for s in (-1, 1)]
    wardrobe(r("W", 5.6, 0, .02), .74); suitcase(r("W", 7.0, 0, .3)); hat(r("W", 7.0, .19, .3), "ebony"); [armchair(W0.at(16.9 + s * .95, U, 3.05, ry=-s * 28), "silk_gold") for s in (-1, 1)]; [solid(W0, (16.9 + s * .95 - .42, U, 2.63), (16.9 + s * .95 + .42, U + 1.1, 3.47)) for s in (-1, 1)]; t = stand_by(W0.at(0, U), 16.9, 2.75, .58); teapot(t.at(0, 0, -.06), "silver"); cup(t.at(.10, 0, .08)); rug(16.9, U, 4.6, 2.4, 3.4, 0)
    [sconce(r("N", 16.9 + s * 1.05), 0, 2.05, 11) for s in (-1, 1)]; chandelier(W0.at(16.9, U + TALL, 4.5), .32, 6, .35, 60)


def looking_glass_on(f):
    """Gương nhỏ đứng trên bàn."""
    lathe(f, [(.09, 0), (.095, .01), (.03, .02), (.014, .04), (.014, .13), (1e-4, .13)], "brass", 18); looking_glass(f.at(0, .33, -.01), .15, .19, True)


def build():
    for make in (landing, nursery, alfred, bath_a, george, david, harry, guest_hall, bath_b, stephen, poirot): make()
