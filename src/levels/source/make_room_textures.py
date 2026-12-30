"""Giấy dán tường phòng ngủ, gạch bếp và phòng tắm, bảng màu đồ nhỏ cho các phòng mở thêm của Gorston Hall.
Tự vẽ bằng pen.py, không dùng ảnh ngoài. Chạy: python make_room_textures.py <thư mục ra>. Cần numpy và Pillow."""
from texture_kit import *
from pen import Pen, TAU, curve, polar

Q = 2048
WHOLE = [(1, 1, x, y) for x in (-1, 0, 1) for y in (-1, 0, 1)]
# Màu đồ nhỏ, theo đúng thứ tự PALETTE trong fittings.py
TRINKETS = ((214, 112, 34), (172, 30, 34), (30, 92, 48), (40, 74, 140), (206, 160, 66), (226, 212, 180), (138, 74, 34), (54, 28, 18),
            (206, 120, 128), (56, 128, 124), (22, 21, 22), (236, 234, 226), (176, 128, 76), (128, 52, 38), (26, 34, 62), (198, 170, 104))


def paper(name, draw, relief=.12, age=.16):
    """Tờ giấy vẽ ở cỡ lớn rồi thu nhỏ, thêm thớ giấy và vệt ố của năm tháng."""
    c = np.asarray(draw().resize((N, N), Image.LANCZOS)).astype(float)
    weave, old = noise(.35), noise(2.0)
    c = c * (.88 + .12 * weave + age * (old - .5))[..., None]
    lum = c.mean(2)
    save(name, c, (lum - lum.min()) / (np.ptp(lum) + 1e-6) * .4 + weave * .12, relief)


def rose():
    """Hoa hồng leo thành từng khóm trên nền kem, cho phòng George và Magdalene."""
    pen = Pen(Image.new("RGB", (Q, Q), (206, 184, 164)), WHOLE, (Q, Q))
    leaf, dark, vine = (92, 108, 74), (66, 82, 56), (112, 104, 74)
    for ox, oy, turn in ((.25, .25, 0), (.75, .75, 1)):
        side = -1 if turn else 1
        spot = lambda x, y: (ox + side * x, oy + y)
        vines = [curve([spot(*p) for p in q], 60) for q in (((-.20, .30), (-.14, .10), (.14, .02), (.06, -.26)), ((.0, .06), (.12, .10), (.20, .16), (.17, .26)))]
        for line, w in zip(vines, (.0045, .0034)):
            pen.stroke(line, np.linspace(w, .0016, 60), vine)
        for i, k, way, s in ((0, 6, 1, .075), (0, 13, -1, .085), (0, 33, 1, .085), (0, 40, -1, .080), (0, 47, 1, .070), (0, 54, -1, .060), (1, 16, -1, .070), (1, 26, 1, .080), (1, 38, -1, .070), (1, 48, 1, .055)):
            r, d = vines[i][k], vines[i][k + 1] - vines[i][k - 1]
            a = math.atan2(d[1], d[0]) + way * .85
            pen.leaf((r, r + polar(s * .4, a + way * .3), r + polar(s * .8, a + .1), r + polar(s, a - way * .25)), s * .23, leaf, dark)
        for x, y, s, base in ((-.015, .035, .098, (176, 74, 82)), (.165, .265, .068, (190, 100, 100)), (.055, -.275, .058, (184, 88, 92)), (-.195, .295, .052, (198, 122, 116))):
            cx, cy = spot(x, y)
            deep, light = tuple(int(v * .62) for v in base), tuple(min(255, int(v * 1.24)) for v in base)
            pen.flower(cx, cy, s, ((1, 6, base), (.84, 5, light), (.66, 5, base), (.50, 4, light), (.34, 3, base), (.18, 0, deep)), turn=x * 9)
            for k in range(5):
                a = k * TAU / 5 + y * 7
                pen.stroke(np.array([(cx + s * .3 * math.cos(a + t) * (1 + .5 * t), cy + s * .3 * math.sin(a + t) * (1 + .5 * t)) for t in np.linspace(0, 1.2, 14)]), s * .018, deep)
    for x, y in rng.uniform(0, 1, (90, 2)):
        pen.dot(x, y, .0022, (184, 158, 134))
    return pen.image


def stripe():
    """Kẻ sọc kiểu Nhiếp chính, giữa mỗi sọc đậm có dây nguyệt quế. Màu trung tính để đổi sắc theo từng phòng."""
    pen = Pen(Image.new("RGB", (Q, Q), (206, 200, 184)), WHOLE, (Q, Q))
    n = 4
    for i in range(n):
        x = (i + .5) / n
        pen.shape([(x - .055, 0), (x + .055, 0), (x + .055, 1), (x - .055, 1)], (164, 158, 142))
        for d in (-.055, .055):
            pen.shape([(x + d - .003, 0), (x + d + .003, 0), (x + d + .003, 1), (x + d - .003, 1)], (122, 112, 92))
        pen.stroke(np.array([(x + .004 * math.sin(t * TAU * 4), t) for t in np.linspace(-.01, 1.01, 120)]), .0014, (112, 106, 84))
        for k in range(16):
            y = k / 16
            for s in (-1, 1):
                r = np.array((x, y + (.03 if s > 0 else 0)))
                pen.leaf((r, r + polar(.016, -1.1 if s > 0 else math.pi + 1.1), r + polar(.034, -1.0 if s > 0 else math.pi + 1.0), r + polar(.048, -.8 if s > 0 else math.pi + .8)), .0075, (118, 116, 92), (150, 146, 122))
            pen.dot(x, y + .012, .0042, (140, 92, 70))
    return pen.image


def leaf():
    """Cành liễu đan nhau, màu xám xanh và vàng nhạt, cho phòng Alfred và Lydia."""
    pen = Pen(Image.new("RGB", (Q, Q), (74, 88, 84)), WHOLE, (Q, Q))
    r = np.random.default_rng(12)
    tones = ((132, 142, 118), (158, 158, 124), (112, 128, 108), (176, 166, 120))
    for k in range(12):
        x = (k + r.uniform(-.2, .2)) / 12
        sway, ph = r.uniform(.012, .035), r.uniform(0, 6)
        line = np.array([(x + sway * math.sin(t * TAU + ph) + .010 * math.sin(3 * t * TAU + ph), t) for t in np.linspace(-.02, 1.02, 150)])
        pen.stroke(line, .0022, (116, 108, 80))
        for i in range(4, 146, 7):
            side = 1 if (i // 7) % 2 else -1
            a = math.pi / 2 + side * r.uniform(.45, .9)
            s = r.uniform(.055, .085)
            p = line[i]
            pen.leaf((p, p + polar(s * .35, a + side * .25), p + polar(s * .75, a), p + polar(s, a - side * .3)), s * .125, tones[r.integers(4)], (96, 104, 84))
    return pen.image


def nursery():
    """Giấy phòng trẻ con đã bạc màu: ngựa gỗ, trống, ngôi sao, tàu hoả rải so le."""
    pen = Pen(Image.new("RGB", (Q, Q), (188, 180, 152)), WHOLE, (Q, Q))
    ink, red, blue, gold = (106, 98, 84), (150, 84, 72), (98, 112, 124), (168, 142, 88)

    def horse(x, y, s):
        body = np.array([(-.34, .02), (-.30, -.12), (-.10, -.16), (.10, -.14), (.24, -.30), (.30, -.44), (.36, -.46), (.38, -.40), (.50, -.30), (.47, -.24), (.36, -.28), (.32, -.10), (.28, .04), (.10, .08), (-.16, .08)])
        pen.shape(body * s + (x, y), red)
        for a, b in ((-.28, -.38), (-.18, -.10), (.14, .06), (.24, .36)):
            pen.stroke(np.array([(a, .02), ((a + b) / 2, .18), (b, .34)]) * s + (x, y), .030 * s, red)
        pen.stroke(np.array([(-.34, -.04), (-.46, .02), (-.48, .16)]) * s + (x, y), .032 * s, ink)
        pen.stroke(np.array([(.62 * math.cos(t), .02 + .44 * math.sin(t)) for t in np.linspace(.55, math.pi - .55, 26)]) * s + (x, y + .06 * s), .024 * s, ink)

    def star(x, y, s, c):
        pen.shape([(x + s * (1 if k % 2 == 0 else .42) * math.sin(k * math.pi / 5), y - s * (1 if k % 2 == 0 else .42) * math.cos(k * math.pi / 5)) for k in range(10)], c)

    def drum(x, y, s):
        pen.shape(np.array([(-.3, -.2), (.3, -.2), (.3, .22), (-.3, .22)]) * s + (x, y), blue)
        for v in (-.2, .22):
            pen.shape(np.array([(.32 * math.cos(t), .08 * math.sin(t)) for t in np.linspace(0, TAU, 30)]) * s + (x, y + v * s), gold)
        for k in range(5):
            a = -.28 + .14 * k
            pen.stroke(np.array([(a, -.16), (a + .07, .18)]) * s + (x, y), .012 * s, gold)
            pen.stroke(np.array([(a + .07, .18), (a + .14, -.16)]) * s + (x, y), .012 * s, gold) if k < 4 else None

    def train(x, y, s):
        for a, b, u, v, c in ((-.42, -.04, -.10, .16, blue), (-.04, .34, -.02, .16, red), (-.40, -.14, -.32, -.10, blue), (.20, .28, -.20, -.02, ink)):
            pen.shape(np.array([(a, u), (b, u), (b, v), (a, v)]) * s + (x, y), c)
        for a in (-.32, -.14, .06, .26):
            pen.dot(x + a * s, y + .20 * s, .075 * s, ink)
            pen.dot(x + a * s, y + .20 * s, .035 * s, gold)
    for i, (x, y) in enumerate(((.125, .125), (.375, .375), (.625, .125), (.875, .375), (.125, .625), (.375, .875), (.625, .625), (.875, .875))):
        (horse, drum, train, horse, train, horse, horse, drum)[i](x, y, .17)
        star(x + .125, y + (.0 if i % 2 else .01), .017, gold)
        star(x, y + .125, .012, ink)
    return pen.image


def tiles(name, n, inks, grout, pick, bevel=.03, strength=.5, wide=1):
    """Gạch lát n ô mỗi cạnh (wide: gạch dài gấp mấy lần cao, xếp so le). pick(i, j) chọn màu trong inks."""
    v = np.floor(yy * n * wide).astype(int)
    u_ = xx * n + (v % 2) * .5 * (wide > 1)
    u = np.floor(u_).astype(int) % n
    fx, fy = u_ % 1, (yy * n * wide) % 1
    e = np.minimum(np.minimum(fx, 1 - fx) * wide, np.minimum(fy, 1 - fy))
    joint = smooth(.012 * wide ** .5, bevel, e)
    tone = np.modf(np.abs(np.sin((u * 37 + v * 101) * 12.9898) * 43758.5453))[0]
    base = np.array(inks, float)[pick(u, v)]
    c = base * (.92 + .12 * tone + .06 * (noise(1.6) - .5))[..., None]
    save(name, c * joint[..., None] + np.array(grout) * (1 - joint)[..., None], joint + .08 * noise(1.8), strength)


paper("paper_rose", rose)
paper("paper_stripe", stripe)
paper("paper_leaf", leaf)
paper("paper_nursery", nursery, age=.34)
tiles("tile_floor", 4, ((214, 206, 188), (34, 46, 44)), (58, 52, 46), lambda i, j: (i + j) % 2, .03, .35)
tiles("tile_wall", 4, ((214, 214, 204), (206, 208, 198)), (96, 92, 84), lambda i, j: (i * 3 + j) % 2, .10, .5, wide=2)
Image.fromarray(np.repeat(np.repeat(np.array([TRINKETS], np.uint8), 8, 0), 8, 1)).save(os.path.join(OUT, "trinkets.png"))
