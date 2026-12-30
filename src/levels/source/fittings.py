"""Đồ đạc của các phòng mở thêm (phòng ngủ, phòng tắm, bếp, khiêu vũ, bi-a, phòng trẻ con) và đồ trang trí Giáng sinh.
Dựng bằng manor_kit.py. Gốc mỗi món ở mặt sàn hoặc chỗ gắn vào tường, lưng quay về z = 0, mặt trước nhìn ra +z."""
from manor_kit import *
import manor_kit as kit

rng = np.random.default_rng(31)
# Màu đồ nhỏ, cùng thứ tự với TRINKETS trong make_room_textures.py
PALETTE.update({n: i for i, n in enumerate(("orange", "red", "green", "blue", "gold", "cream", "roast", "pudding", "pink", "teal", "black", "white", "pinewood", "brick", "navy", "straw"))})
kit.PALETTE_MAT = "trinket"
TILE.update(paper_rose=1.25, paper_stripe=1.1, paper_blue=1.1, paper_leaf=1.3, paper_nursery=1.3, tile_floor=1.2, tile_wall=.6, enamel=1.0, baize=.5, silk_green=.5, silk_rose=.5)
COL.update(paper_rose=(.42, .33, .24), paper_stripe=(.30, .27, .18), paper_blue=(.20, .24, .30), paper_leaf=(.13, .19, .12), paper_nursery=(.33, .30, .22), tile_floor=(.30, .28, .24), tile_wall=(.55, .53, .47), enamel=(.62, .60, .55), copper=(.42, .16, .08), silver=(.45, .45, .44), baize=(.02, .12, .05),
           silk_green=(.04, .12, .07), silk_rose=(.33, .13, .13), trinket=(.28, .20, .13))


# ---------- dụng cụ
def panel(f, outline, z0, z1, mat):
    """Tấm có đường viền tuỳ ý trong mặt phẳng xy, dày từ z0 tới z1."""
    o = [q for i, q in enumerate(outline) if math.dist(q, outline[i - 1]) > 1e-6]; prism(f.at(rx=90), [(x, -y) for x, y in o], z0, z1, mat)


def sweep(f, path, prof, mat, seg=1.0):
    """Gờ chỉ chạy theo đường cong trong mặt phẳng xy. path: các điểm (x, y); prof: (cách đường về bên trái hướng đi, nhô ra z)."""
    c = np.asarray(path, float); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); n = np.column_stack([-d[:, 1], d[:, 0]]); pr, ns = strip_normals(prof); m = len(c); t = TILE.get(mat, 1.0); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; P, NN, UV, F = [], [], [], []
    for i in range(len(pr) - 1):
        b = len(P)
        for e in (0, 1):
            (o, z), (no, nz) = pr[i + e], ns[i][e]
            for k in range(m): P.append((*(c[k] + n[k] * o), z)); NN.append((*(n[k] * no), nz)); UV.append((l[k] / t, (o + z) / t))
        F += [(b + k, b + m + k, b + m + k + 1, b + k + 1) for k in range(m - 1)]
    add(mat, f, P, NN, UV, F)


def shell(f, rows, mat, seg=28, power=1.0):
    """Vỏ tròn hoặc bầu dục. rows: (bán trục x, bán trục z, cao); đi từ dưới lên là mặt ngoài, đi từ trên xuống là mặt trong lòng. power nhỏ hơn 1 thì vuông vức hơn."""
    rows = np.asarray(rows, float); a = np.linspace(0, 2 * math.pi, seg + 1); c, s = (np.sign(q) * np.abs(q) ** power for q in (np.cos(a), np.sin(a))); G = np.stack([np.stack([np.outer(rows[:, 0], c), np.repeat(rows[:, 2:3], seg + 1, 1), -np.outer(rows[:, 1], s)], -1)], 0)[0]
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); n[:, 0] = n[:, -1] = n[:, 0] + n[:, -1]; n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; q = lambda i, j: i * (seg + 1) + j
    F = [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(len(rows) - 1) for j in range(seg)]; add(mat, f, G, n, G[..., :2] / TILE.get(mat, 1.0), F)


def rim(f, w, h, r, mat, seg=9, z=.018):
    """Vành tròn mặt cắt r chạy kín quanh hình bầu dục nửa rộng w, nửa cao h."""
    t = np.linspace(0, 2 * math.pi, 49); b = np.linspace(0, 2 * math.pi, seg + 1); c = np.column_stack([w * np.cos(t), h * np.sin(t)]); n = np.column_stack([np.cos(t) / w, np.sin(t) / h]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    N = np.dstack([np.outer(n[:, 0], np.cos(b)), np.outer(n[:, 1], np.cos(b)), np.tile(np.sin(b), (49, 1))]); P = N * r + np.dstack([np.tile(c[:, :1], (1, seg + 1)), np.tile(c[:, 1:], (1, seg + 1)), np.full((49, seg + 1), z)]); q = lambda i, j: i * (seg + 1) + j
    add(mat, f, P, N, np.dstack(np.meshgrid(t, b / 6, indexing="ij")), [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(48) for j in range(seg)])


def plate(g, text):
    """Thẻ tên trong khung đồng cạnh cửa phòng."""
    box(g, (-.17, -.05, 0), (.17, .05, .012), "brass", .004); box(g, (-.15, -.034, .01), (.15, .034, .0135), "dial", .001); plates.append(dict(p=XF.p(g.p((0, 0, .0155))).round(4).tolist(), R=(XF.R @ g.R).round(6).tolist(), text=text, zone=kit.ZONE))


def ceiling_rose(x, y, z, r=.42):
    """Hoa thị thạch cao quanh chỗ treo đèn chùm."""
    f = down(x, y, z).at(rx=90); lathe(W0.at(x, y, z, rx=180), [(r, 0), (r, .012), (r * .93, .028), (r * .86, .018), (r * .74, .022), (r * .70, .036), (r * .62, .030), (r * .40, .022), (r * .34, .046), (r * .22, .058), (1e-4, .06)], "plaster", 32)


def ceiling_frame(x0, x1, z0, z1, y, inset=.55):
    """Khung gờ thạch cao chạy quanh trần."""
    for k in (inset, inset + .16):
        a, b, c, d = x0 + k, x1 - k, z0 + k, z1 - k
        for p, q in (((a, c), (b, c + .05)), ((a, d - .05), (b, d)), ((a, c), (a + .05, d)), ((b - .05, c), (b, d))): box(W0, (p[0], y - .03, p[1]), (q[0], y + .004, q[1]), "plaster", .012, .8)


def looking_glass(f, w, h, oval=False, frame=True):
    """Gương treo tường, nửa rộng w, nửa cao h. Mặt gương soi lại ảnh căn phòng chụp sẵn, xem mirrors và capture_mirror.gd."""
    mirrors.setdefault(kit.ZONE, XF.n(f.n((0, 0, 1))).round(4).tolist()); mat = "mirror_" + kit.ZONE
    if oval:
        out = [(w * math.cos(a), h * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 44, endpoint=False)]; add(mat, f, [(0, 0, .022)] + [(x, y, .022) for x, y in out], [(0, 0, 1)] * 45, [(.5, .5)] + [(.5 + .29 * x / w, .5 + .36 * y / h) for x, y in out], [(0, i + 1, (i + 1) % 44 + 1) for i in range(44)])
        if frame: rim(f, w * 1.02, h * 1.02, .022, "gilt"); rim(f, w * 1.10, h * 1.08, .012, "gilt", 7, .014)
        return
    pane(f, -w, w, -h, h, .034, mat, 2, (.21, .14, .79, .86))
    if frame: gilt_frame(f, w, h, min(1.1, max(.6, .5 + .5 * min(w, h))))


mirrors = {}      # khu -> hướng nhìn của gương trong khu


# ---------- cửa vòm và rèm
def vault(g, w, h, rise, d=.3, wall_mat=None, floor="parquet", trim="wood", back=True):
    """Lối đi có vòm cong xuyên tường. g ở giữa mép dưới, z hướng vào phía trước; h: cao chân vòm, rise: phần vòm cong cao thêm. Lỗ trên tường là hình chữ nhật cao h + rise."""
    a = np.linspace(0, math.pi, 25); arc = np.column_stack([w * np.cos(a), h + rise * np.sin(a)]); path = np.vstack([[(w, 0), (w, h * .33), (w, h * .66)], arc, [(-w, h * .66), (-w, h * .33), (-w, 0)]]); m = len(path); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nn = np.column_stack([-t[:, 1], t[:, 0]]); zs = np.linspace(.031, -d - (.031 if back else .004), 4)
    P = [(x, y, z) for z in zs for x, y in path]; NN = [(x, y, 0) for _ in zs for x, y in nn]; add("wood", g, P, NN, [(p[1] / 1.3, p[2] / 1.3) for p in P], [(i * m + k, i * m + k + 1, i * m + m + k + 1, i * m + m + k) for i in range(3) for k in range(m - 1)])
    flat(Fr(g.p((0, 0, 0)), g.R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)), -w, w, 0, d, floor); flat(Fr(g.p((0, -.003, .03)), g.R @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)), -w - .02, w + .02, 0, d + .08, floor, k=.3); solid(g, (-w, -.3, -d), (w, 0, 0))
    top = h + rise
    for q in (g, g.at(0, 0, -d, ry=180)) if back else (g,):
        c = [(x, y) for x, y in arc]; P = [(x, y, .03) for x, y in c] + [(x, top + .02, .03) for x, _ in c]; add(trim, q, P, [(0, 0, 1)] * 50, [(p[0] / 1.3, p[1] / 1.3) for p in P], [(k + 1, k, 25 + k, 26 + k) for k in range(24)])       # hai góc trên vòm ốp gỗ
        for s in (-1, 1):
            x0, x1 = sorted((s * w, s * (w + .19))); box(q, (x0, 0, 0), (x1, top + .02, .07), trim, .015); box(q, (x0 + .045, .3, .06), (x1 - .045, h - .06, .09), trim, .012); box(q, (x0 - .015, 0, 0), (x1 + .015, .26, .1), trim, .012); box(q, (x0 - .02, h - .04, 0), (x1 + .02, h + .05, .118), trim, .012)
            lathe(q.at(s * (w - .20), top - .17, .03, rx=90), [(.085, 0), (.09, .012), (.06, .02), (.05, .012), (.02, .02), (1e-4, .03)], trim, 18)
        sweep(q, arc[::-1], [(0, .02), (0, .085), (.03, .10), (.075, .10), (.095, .075), (.115, .07), (.125, .03)], trim); box(q, (-w - .21, top + .02, 0), (w + .21, top + .2, .08), trim, .015); mould(q.at(0, top + .2), [(.0, 0), (.1, 0), (.12, .03), (.17, .06), (.19, .1), (.0, .12)], -w - .29, w + .29, trim)
        panel(q, [(-.085, top - .20), (.085, top - .20), (.12, top + .14), (-.12, top + .14)], .02, .15, trim); lathe(q.at(0, top - .02, .15, rx=90), [(.055, 0), (.05, .015), (.02, .03), (1e-4, .034)], trim, 16)


def portiere(f, w, top, cm="velvet", floor=0.0, tie=1.25):
    """Rèm nhung hai bên lối đi, buộc gọn, có diềm võng phía trên. f sát tường, ở giữa lối."""
    cyl(f.at(-w - .42, top, .16, rz=-90), .024, 0, 2 * w + .84, "brass"); [ball(f.at(s * (w + .44), top, .16), .05, "brass") for s in (-1, 1)]
    for s in (-1, 1): x0, x1 = sorted((s * (w + .38), s * (w - .16))); cloth(f.at(0, 0, .16), x0, x1, floor + .02, top - .03, .05, 6, cm, (floor + tie, s * (w + .28), .6)); tube(f, [(s * (w + .36), floor + tie + .06, .06), (s * (w + .28), floor + tie - .04, .26), (s * (w + .14), floor + tie + .02, .22)], .016, "silk_gold", 7); lathe(f.at(s * (w + .30), floor + tie - .30, .25), [(.004, 0), (.03, .0), (.026, .14), (.014, .18), (.02, .21), (1e-4, .24)], "silk_gold", 12)
    n = max(3, round((2 * w + .7) / .62)); hw = (w + .37) / n
    for i in range(n):
        c = -w - .37 + hw * (2 * i + 1); G = np.zeros((15, 7, 3))
        for a in range(15):
            for q in range(7): u = a / 14 * 2 - 1; v = q / 6; G[a, q] = (c + u * hw, top + .03 - .44 * (1 - u * u * .72) * v, .26 + .035 * math.sin(v * 9) * (1 - u * u))
        nn = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); nn /= -np.linalg.norm(nn, axis=2, keepdims=True) + 1e-9; add(cm, f, G, nn, G[..., :2] * 6, [(a * 7 + q, a * 7 + q + 1, a * 7 + 8 + q, a * 7 + 7 + q) for a in range(14) for q in range(6)])


# ---------- phòng ngủ
def double_bed(f, spread="silk_blue", head="wood", canopy=None, throw="silk_gold", w=.8):
    """Giường đôi, đầu giường áp tường. canopy: vải màn nửa đình màn treo trên đầu giường."""
    box(f, (-w - .02, .2, .02), (w + .02, .36, 2.05), "wood", .02); box(f, (-w + .03, .34, .06), (w - .03, .60, 2.0), "bedding", .07); box(f, (-w - .01, .44, .80), (w + .01, .655, 2.06), spread, .06); box(f, (-w, .60, .62), (w, .675, .88), "bedding", .03)
    for s in (-1, 1): box(f, (s * (w - .005), .16, .82), (s * (w + .035), .62, 2.04), spread, .02, .3); [box(f.at(s * w * .5, .60 + k * .075, .13 + k * .05, rx=-24), (-.33, 0, 0), (.33, .15, .42), "bedding", .075, .3) for k in (0, 1)]
    box(f, (-w, .16, 2.02), (w, .62, 2.075), spread, .02, .3); box(f, (-w * .82, .645, 1.42), (w * .82, .75, 1.95), throw, .05, .3)
    a = np.linspace(math.pi, 0, 19); arch = lambda y0, y1, top: [(-w - .03, y0), (-w - .03, y1)] + [((w + .03) * math.cos(t) * .98, y1 + (top - y1) * math.sin(t)) for t in a] + [(w + .03, y1), (w + .03, y0)]
    if head == "wood":
        panel(f, arch(.25, 1.12, 1.46), -.0, .055, "wood"); panel(f, [(x * .86, .62 + (y - .25) * .66) for x, y in arch(.25, 1.12, 1.46)], .05, .075, "wood"); sweep(f, [((w + .05) * math.cos(t), 1.12 + .36 * math.sin(t)) for t in a[::-1]], [(-.02, .02), (-.02, .09), (.02, .10), (.05, .08), (.05, .0)], "wood"); panel(f.at(0, 0, 2.06), arch(.16, .72, .92), 0, .05, "wood"); sweep(f.at(0, 0, 2.06), [((w + .05) * math.cos(t), .72 + .22 * math.sin(t)) for t in a[::-1]], [(-.02, -.02), (-.02, .06), (.02, .07), (.04, .05), (.04, -.02)], "wood")
        for s in (-1, 1): [lathe(f.at(s * (w + .05), 0, z), [(.032, 0), (.042, .05), (.030, .11), (.044, .2), (.034, h - .2), (.046, h - .08), (.026, h - .02), (.05, h + .05), (.036, h + .11), (1e-4, h + .135)], "wood", 14) for z, h in ((.03, 1.14), (2.08, .74))]
    else:       # đầu giường bọc vải chần múi
        panel(f, arch(.25, 1.22, 1.62), 0, .05, "gilt"); panel(f, [(x * .945, .27 + (y - .25) * .962) for x, y in arch(.25, 1.22, 1.62)], .04, .062, head); r = .145
        for j in range(8):
            for i in range(-5, 6):
                x, y = (i + .5 * (j % 2)) * .155, .66 + j * .115
                if abs(x) < w - .04 and y < 1.22 + .36 * math.sqrt(max(0, 1 - (x / (w - .02)) ** 2)) - .06: box(f.at(x, y, .045, rz=45), (-r * .46, -r * .46, 0), (r * .46, r * .46, .055), head, .05, 9)
        [lathe(f.at(s * (w - .06), 0, 2.0), [(.03, 0), (.045, .06), (.03, .1), (.05, .18)], "gilt", 12) for s in (-1, 1)]
    if canopy:
        box(f, (-w - .1, 2.42, 0), (w + .1, 2.54, .54), "wood", .02); box(f, (-w - .14, 2.53, 0), (w + .14, 2.585, .59), "wood", .02); box(f, (-w - .18, 2.575, 0), (w + .18, 2.62, .63), "wood", .02); cloth(f.at(0, 0, .05), -w, w, .7, 2.42, .022, 13, canopy, None, 80, 6); cloth(f.at(0, 0, .52), -w - .08, w + .08, 2.18, 2.44, .018, 16, canopy, None, 90, 3); [cloth(f.at(s * (w + .05), 0, .04, ry=-90), 0, .46, .1, 2.42, .035, 4, canopy, (1.15, .08, .55), 30) for s in (-1, 1)]
    solid(f, (-w - .1, 0, -.02), (w + .1, .72, 2.12))


def night_stand(f, power=24, h=.62):
    """Tủ đầu giường có đèn và quyển sách."""
    box(f, (-.22, .08, 0), (.22, h - .03, .36), "wood", .012); box(f, (-.25, h - .035, -.0), (.25, h, .39), "wood", .012); box(f, (-.18, h - .2, .35), (.18, h - .07, .375), "wood", .01); knob(f.at(0, h - .135, .37)); box(f, (-.18, .14, .35), (.18, h - .23, .372), "wood", .012); [box(f, (s * .19 - .025, 0, .03), (s * .19 + .025, .09, .33), "wood", .008) for s in (-1, 1)]; solid(f, (-.25, 0, 0), (.25, h, .39))
    if power: table_lamp(f.at(-.04, h, .17), power)
    box(f.at(.13, h, .27, ry=rng.uniform(-25, 25)), (-.055, 0, -.08), (.055, .025, .08), ("leather", "velvet", "silk_blue")[int(rng.integers(3))], .004)


def vanity(f, cm="silk_rose"):
    """Bàn phấn ba gương phủ váy lụa, lọ nước hoa, hộp phấn, chuỗi hạt."""
    box(f, (-.62, .70, 0), (.62, .74, .46), "wood", .014); cloth(f.at(0, 0, .44), -.6, .6, .02, .70, .022, 13, cm, None, 90, 5); [cloth(f.at(s * .6, 0, .02, ry=-90), 0, .42, .02, .70, .018, 5, cm, None, 34, 5) for s in (-1, 1)]; solid(f, (-.62, 0, 0), (.62, .75, .5)); m = f.at(0, 1.12, .10); looking_glass(m, .24, .32, True)
    for x, r, h, c in ((-.44, .035, .12, "silk_gold"), (-.34, .028, .09, "pal_pink"), (.36, .03, .14, "silk_blue"), (.46, .04, .08, "pal_white")): lathe(f.at(x, .74, .24 + .06 * math.sin(x * 9)), [(r, 0), (r * 1.1, h * .3), (r * .9, h * .62), (r * .35, h * .7), (r * .5, h * .86), (1e-4, h)], c, 14)
    lathe(f.at(.18, .74, .32), [(.055, 0), (.06, .015), (.055, .035), (.012, .042), (.014, .055), (1e-4, .06)], "pal_cream", 18); tube(f, [(-.18 + .07 * math.cos(a) * (1 + .3 * math.sin(3 * a)), .746, .33 + .05 * math.sin(a)) for a in np.linspace(0, 6.4, 26)], .006, "pal_white", 6); box(f.at(-.02, .74, .37, ry=12), (-.10, 0, -.028), (.10, .014, .028), "silver", .006)


def screen(f, cm="silk_green"):
    """Bình phong ba cánh gấp khúc."""
    x, z, a = -.72, 0, 28
    for i in range(3):
        g = f.at(x, 0, z, ry=(a if i % 2 else -a)); [box(g, (p, 0, -.018), (p + .04, 1.72, .018), "wood", .008) for p in (0, .44)]; [box(g, (.03, y, -.015), (.45, y + .05, .015), "wood", .008) for y in (.12, .62, 1.62)]; box(g, (.035, .16, -.006), (.445, .63, .006), "wood", .004); cloth(g, .04, .44, .66, 1.63, .006, 6, cm, None, 30, 4)
        panel(g, [(.0, 1.655), (.48, 1.655), (.48, 1.71), (.40, 1.79), (.24, 1.84), (.08, 1.79), (0, 1.71)], -.015, .015, "wood"); q = g.p((.48, 0, 0)) - f.o; q = f.R.T @ q; x, z = q[0], q[2]
    solid(f, (-.75, 0, -.3), (.62, 1.7, .3))


def trunk(f, m="leather"):
    """Rương đi biển bọc da, nẹp gỗ, khoá đồng."""
    box(f, (-.44, .03, -.25), (.44, .34, .25), m, .02); box(f, (-.45, .345, -.26), (.45, .50, .26), m, .05); [box(f, (x - .025, .02, -.262), (x + .025, .505, .264), "wood", .008) for x in (-.3, 0, .3)]; box(f, (-.455, .325, -.263), (.455, .352, .263), "brass", .003); [box(f, (x - .035, .27, .25), (x + .035, .38, .275), "brass", .005) for x in (-.15, .15)]; [box(f, (a - .03, b, c - .03), (a + .03, b + .06, c + .03), "brass", .008) for a in (-.43, .43) for b in (.02, .29) for c in (-.24, .24)]; solid(f, (-.46, 0, -.27), (.46, .5, .27))


def towels(f, w=.32):
    """Giá khăn gỗ có hai khăn vắt."""
    for s in (-1, 1): lathe(f.at(s * w), [(.02, 0), (.026, .05), (.016, .1), (.02, .78), (.03, .82), (1e-4, .86)], "wood", 10); box(f, (s * w - .015, 0, -.13), (s * w + .015, .04, .13), "wood", .008)
    for y in (.45, .76): cyl(f.at(-w, y, 0, rz=-90), .011, 0, 2 * w, "wood", 8)
    for x, y, h, c in ((-.10, .765, .36, "bedding"), (.14, .455, .26, "pal_teal")): cloth(f.at(0, 0, .018), x - .13, x + .13, y - h, y + .01, .005, 3, c, None, 20, 6); cloth(f.at(0, 0, -.018), x - .13, x + .13, y - h * .8, y + .01, .005, 3, c, None, 20, 6); box(f, (x - .13, y - .002, -.018), (x + .13, y + .018, .018), c, .008)


def radiator(f, n=9):
    """Lò sưởi hơi nước bằng gang: thứ Poirot thích hơn mọi lò sưởi củi."""
    for i in range(n):
        x = (i - (n - 1) / 2) * .075
        for z in (.07, .15): lathe(f.at(x, .08, z), [(.012, 0), (.030, .03), (.026, .08), (.024, .52), (.030, .57), (.012, .61), (1e-4, .612)], "silver", 9)
        for y in (.13, .63): cyl(f.at(x, y, .02, rx=90), .024, 0, .18, "silver", 9)
    for s in (-1, 1): box(f, (s * (n - 1) * .0375 - .02, 0, .05), (s * (n - 1) * .0375 + .02, .1, .17), "silver", .01)
    tube(f, [((n - 1) * .0375 + .03, .13, .11), ((n - 1) * .0375 + .12, .13, .11), ((n - 1) * .0375 + .13, .02, .11), ((n - 1) * .0375 + .13, -.02, .11)], .014, "silver", 8); solid(f, (-n * .0375 - .02, 0, 0), (n * .0375 + .02, .72, .22))


# ---------- phòng tắm
def bath_tub(f):
    """Bồn tắm gang chân vuốt, thành cuộn, vòi đồng. Dài theo trục x."""
    for rows in (([(.50, .24, .15), (.66, .30, .165), (.76, .34, .24), (.80, .365, .40), (.82, .375, .56), (.835, .385, .585), (.875, .425, .60), (.885, .435, .615), (.875, .425, .632), (.845, .395, .636), (.815, .368, .625)]), ([(.815, .368, .625), (.80, .355, .58), (.775, .335, .40), (.70, .29, .24), (.55, .22, .195), (1e-3, 1e-3, .19)])): shell(f, rows, "enamel", 36, .82)
    for sx in (-1, 1):
        for sz in (-1, 1): tube(f, [(sx * .56, .24, sz * .22), (sx * .64, .17, sz * .29), (sx * .62, .08, sz * .30), (sx * .66, .03, sz * .33)], [.05, .04, .025, .032], "brass", 8); ball(f.at(sx * .665, .028, sz * .335), .034, "brass", 10, .8)
    g = f.at(.90, 0, 0); [tube(g, [(.06, 0, z), (.06, .64, z), (.03, .72, z), (-.03, .73, z)], .012, "brass", 8) for z in (-.08, .08)]; tube(g, [(.0, .73, 0), (-.08, .75, 0), (-.13, .72, 0), (-.135, .68, 0)], [.018, .018, .017, .02], "brass", 10); cyl(g.at(0, .73, -.13, rx=90), .017, 0, .26, "brass", 10)
    for z in (-.13, .13): q = g.at(0, .76, z); [box(q.at(ry=a), (-.032, 0, -.006), (.032, .012, .006), "brass", .005) for a in (0, 90)]
    box(f, (-.12, .63, -.42), (.12, .65, .42), "wood", .006); box(f.at(0, .65, .12, ry=14), (-.04, 0, -.028), (.04, .024, .028), "pal_pink", .012); lathe(f.at(.02, .65, -.15), [(.03, 0), (.045, .03), (.04, .06), (1e-4, .065)], "pal_straw", 12); solid(f, (-.9, 0, -.45), (.98, .66, .45))


def basin(f):
    """Chậu rửa mặt chân đứng, hai vòi, gương bầu dục, kệ kính, cốc và chổi cạo."""
    lathe(f.at(0, 0, .22), [(.17, 0), (.175, .03), (.12, .06), (.085, .14), (.08, .5), (.10, .62), (.14, .68)], "enamel", 22)
    for rows in (([(.12, .09, .66), (.24, .17, .70), (.31, .23, .77), (.325, .245, .82), (.33, .25, .835)]), ([(.33, .25, .835), (.30, .22, .84), (.27, .19, .82), (.22, .15, .75), (.10, .07, .715), (1e-3, 1e-3, .71)])): shell(f.at(0, 0, .27), rows, "enamel", 30, .72)
    box(f, (-.33, .80, .0), (.33, .845, .13), "enamel", .015); [(lathe(f.at(s * .16, .845, .075), [(.02, 0), (.022, .01), (.012, .025), (.012, .06), (.02, .066), (1e-4, .075)], "silver", 12), tube(f, [(s * .16, .885, .075), (s * .15, .89, .13), (s * .145, .87, .155)], .009, "silver", 8)) for s in (-1, 1)]; looking_glass(f.at(0, 1.52), .27, .36, True)
    box(f, (-.30, 1.03, 0), (.30, 1.045, .12), "enamel", .004); lathe(f.at(-.18, 1.045, .06), [(.028, 0), (.032, .08), (.03, .085), (1e-4, .02)], "pal_white", 14); tube(f, [(-.185, 1.06, .06), (-.20, 1.17, .06)], .005, "pal_blue", 6); lathe(f.at(.10, 1.045, .06), [(.022, 0), (.026, .02), (.014, .035), (.02, .05), (.024, .085), (1e-4, .09)], "pal_straw", 12); lathe(f.at(.21, 1.045, .06), [(.02, 0), (.022, .05), (.012, .07), (.014, .09), (1e-4, .095)], "silk_blue", 12); solid(f, (-.34, 0, 0), (.34, .86, .52))


# ---------- bếp và khu gia nhân
def pan(f, r=.12, mat="copper"):
    """Chảo đồng treo úp vào tường: móc ở gốc khung, lòng chảo phía dưới."""
    g = f.at(0, -r - .245, 0, rx=90); lathe(g, [(1e-4, .012), (r * .86, .012), (r * .92, .02), (r, .075), (r * 1.03, .078), (r * .98, .07)], mat, 22); box(f, (-.014, -.265, .05), (.014, -.018, .062), "iron", .004); ring(f.at(0, -.004, .056, rx=90), .018, .005, "iron", 14, 5)


def cooking_range(f, w=.95):
    """Bếp lò gang đốt than trong hốc ống khói ốp gạch, có lửa sau cửa lò, nồi trên mặt bếp, dãy chảo đồng treo trên."""
    for s in (-1, 1): a, b = sorted((s * (w + .04), s * (w + .34))); box(f, (a, 0, 0), (b, 1.96, .62), "stone", .02)
    box(f, (-w - .4, 1.96, 0), (w + .4, 2.12, .72), "wood", .02); flat(f.at(0, 0, .012), -w - .04, w + .04, 0, 1.96, "tile_wall", k=.6); box(f, (-w, .06, .03), (w, .84, .60), "iron", .015); box(f, (-w - .02, .84, .02), (w + .02, .88, .66), "iron", .012); box(f, (-w + .02, 0, .1), (w - .02, .07, .56), "iron", .01)
    for x, h0, h1, q in ((-.62, .20, .76, .26), (.62, .20, .76, .26)): box(f, (x - q, h0, .595), (x + q, h1, .63), "iron", .02); box(f, (x - q + .05, h0 + .05, .62), (x + q - .05, h1 - .05, .64), "iron", .012); tube(f, [(x - q + .09, h1 - .03, .64), (x - q + .09, h1 - .03, .68), (x + q - .09, h1 - .03, .68), (x + q - .09, h1 - .03, .64)], .009, "brass", 7)
    box(f, (-.30, .16, .595), (.30, .30, .625), "iron", .012); [box(f, (-.28 + i * .07, .32, .60), (-.255 + i * .07, .72, .625), "iron", .006) for i in range(9)]; box(f, (-.31, .72, .595), (.31, .78, .63), "iron", .012); pane(f, -.29, .29, .32, .72, .56, "brick", 3); cyl(f.at(-w - .02, .80, .72, rz=-90), .014, 0, 2 * w + .04, "brass", 10); [cyl(f.at(x, .80, .62, rx=90), .01, 0, .10, "brass", 8) for x in (-w + .1, 0, w - .1)]
    for x, z in ((-.62, .24), (-.18, .24), (.24, .24), (.66, .24), (-.4, .48), (.45, .48)): lathe(f.at(x, .88, z), [(.13, 0), (.13, .006), (.11, .008), (.05, .007), (1e-4, .009)], "iron", 20)
    for x, r, h, m in ((-.62, .13, .20, "copper"), (.24, .15, .24, "copper"), (.66, .10, .13, "iron")): lathe(f.at(x, .888, .24), [(r * .95, 0), (r, .02), (r, h), (r * 1.05, h + .008), (r * 1.03, h + .02), (r * .6, h + .045), (.02, h + .055), (.022, h + .075), (1e-4, h + .085)], m, 24); [tube(f, [(x + s * r, .888 + h * .72, .24), (x + s * (r + .045), .888 + h * .74, .24), (x + s * (r + .045), .888 + h * .56, .24), (x + s * r, .888 + h * .54, .24)], .008, "brass", 7) for s in (-1, 1)]
    lathe(f.at(-.18, .888, .26), [(.09, 0), (.12, .03), (.125, .08), (.08, .15), (.045, .165), (.02, .18), (.022, .2), (1e-4, .21)], "copper", 22); tube(f, [(-.09, .95, .28), (-.02, 1.0, .30), (.02, 1.06, .31)], [.025, .018, .012], "copper", 9); tube(f, [(-.26, 1.03, .26), (-.24, 1.14, .26), (-.12, 1.14, .26), (-.10, 1.03, .26)], .008, "wood", 7)
    cyl(f.at(-w, 1.78, .098, rz=-90), .009, 0, 2 * w, "brass", 8); [pan(f.at(-w + .18 + i * .31, 1.768, .045), r) for i, r in enumerate((.10, .13, .15, .13, .11, .09))]
    for i, x in enumerate(np.linspace(-w - .2, w + .2, 9)): lathe(f.at(x, 2.12, .34 + .05 * (i % 2)), [(.05, 0), (.06, .02), (.06, .14 + .02 * (i % 3)), (.045, .17 + .02 * (i % 3)), (.052, .19 + .02 * (i % 3)), (1e-4, .20 + .02 * (i % 3))], ("pal_cream", "copper", "pal_teal")[i % 3], 14)
    fires.append((XF.p(f.p((0, .46, .52))), XF.n(f.n((0, 0, 1))), 120, .42, kit.ZONE)); solid(f, (-w - .4, 0, 0), (w + .4, 2.1, .66))


def dresser(f, w=.95):
    """Tủ bát lớn: đĩa sứ dựng thành hàng, ca treo móc, ngăn kéo dưới."""
    cabinet(f, w, .92, .5); box(f, (-w, .92, 0), (w, 2.22, .03), "wood", .01); [box(f, (s * (w - .02) - .02, .92, 0), (s * (w - .02) + .02, 2.24, .26), "wood", .01) for s in (-1, 1)]; box(f, (-w, 2.19, .0), (w, 2.245, .26), "wood", .008); mould(f.at(0, 2.22), [(.24, 0), (.28, .03), (.32, .09), (0, .11)], -w - .02, w + .02, "wood")
    for j, y in enumerate((1.18, 1.52, 1.86)):
        box(f, (-w, y, .02), (w, y + .025, .24), "wood", .008); n = 7 - (j == 2); [lathe(f.at(-w + .16 + (2 * w - .32) * (i + .5 * (j % 2) * 0) / (n - 1), y + .025 + .112, .075, rx=78), [(.055, .0), (.06, .006), (.105, .016), (.112, .02), (.10, .016), (.05, .008), (1e-4, .008)], ("dial", "silk_blue", "dial")[(i + j) % 3] if j != 1 else "dial", 20) for i in range(n)]
        for i in range(8): q = f.at(-w + .16 + (2 * w - .32) * i / 7, y - .012, .19); ring(q.at(0, -.012, 0, rx=90), .012, .003, "brass", 10, 4); lathe(q.at(0, -.095), [(.022, 0), (.034, .012), (.036, .065), (.034, .066), (1e-4, .012)], ("pal_white", "pal_blue")[i % 2], 12)
    [lathe(f.at(x, .92, .28), [(r * .6, 0), (r, h * .35), (r * .9, h * .7), (r * .5, h), (r * .55, h * 1.04), (1e-4, h * .95)], m, 18) for x, r, h, m in ((-.7, .10, .22, "dial"), (-.42, .07, .15, "copper"), (.68, .11, .18, "silk_blue"), (.40, .06, .20, "silver"))]


def stone_sink(f, w=.62):
    """Bồn rửa đá, hai vòi đồng, giá úp đĩa bằng gỗ."""
    [box(f, (s * (w - .12) - .1, 0, .06), (s * (w - .12) + .1, .60, .48), "stone", .015) for s in (-1, 1)]; g = f.at(0, 0, .30); [shell(g, rows, "enamel", 44, .22) for rows in (([(1e-3, 1e-3, .60), (w - .03, .24, .60), (w - .005, .262, .62), (w, .267, .66), (w, .267, .84), (w - .01, .258, .858), (w - .03, .240, .862)]), ([(w - .03, .240, .862), (w - .05, .220, .855), (w - .055, .214, .84), (w - .062, .206, .70), (w - .09, .18, .678), (1e-3, 1e-3, .672)]))]
    for s in (-1, 1): tube(f, [(s * .14, 1.12, 0), (s * .14, 1.12, .12), (s * .14, 1.06, .16)], .013, "brass", 8); [box(f.at(s * .14, 1.15, .07, ry=a), (-.032, 0, -.006), (.032, .012, .006), "brass", .004) for a in (0, 90)]
    box(f, (w + .02, .80, .04), (w + .72, .84, .54), "pal_pinewood", .01); [box(f, (w + .08 + i * .075, .84, .08), (w + .092 + i * .075, .97, .10), "pal_pinewood", .003) for i in range(8)]; [lathe(f.at(w + .115 + i * .075, .95, .20, ry=90, rx=82), [(.05, 0), (.10, .012), (.105, .016), (.05, .006), (1e-4, .006)], "dial", 18) for i in range(6)]; solid(f, (-w, 0, 0), (w + .74, .9, .56))


def kitchen_table(f):
    """Bàn bếp gỗ thông lớn bày dở bữa tiệc: gà tây, bánh pudding, bánh nhân, trứng, rau củ, cây cán bột."""
    rect_table(f, 1.25, .52, .78, "pal_pinewood"); y = .78; g = f.at(-.62, y, .05, ry=12)
    shell(g, [(.10, .08, .0), (.26, .18, .012), (.30, .21, .025), (.27, .19, .022), (1e-3, 1e-3, .014)], "silver", 28); shell(g, [(.10, .08, .02), (.19, .13, .06), (.20, .135, .11), (.15, .10, .165), (.06, .05, .185), (1e-3, 1e-3, .188)], "pal_roast", 24)
    for s in (-1, 1): tube(g, [(.08, .09, s * .11), (.17, .10, s * .12), (.24, .13, s * .08), (.27, .135, s * .06)], [.055, .045, .018, .02], "pal_roast", 10, True); tube(g, [(-.10, .11, s * .12), (-.02, .13, s * .15), (.04, .10, s * .14)], [.03, .028, .015], "pal_roast", 8, True)
    for a in np.linspace(0, 6, 9): ball(g.at(.245 * math.cos(a), .035, .17 * math.sin(a)), .022, ("pal_orange", "pal_green", "pal_straw")[int(a) % 3], 8)
    q = f.at(.06, y, -.18); lathe(q, [(.10, 0), (.15, .01), (.16, .016), (1e-4, .014)], "dial", 22); shell(q, [(.09, .09, .014), (.125, .125, .05), (.12, .12, .11), (.07, .07, .155), (1e-3, 1e-3, .165)], "pal_pudding", 22); shell(q, [(.06, .06, .152), (.085, .085, .138), (.07, .07, .16), (1e-3, 1e-3, .172)], "pal_cream", 16); holly(q.at(0, .175, 0, rx=-70), .55)
    q = f.at(.52, y, .14, ry=-8); box(q, (-.24, 0, -.15), (.24, .015, .15), "iron", .006); [lathe(q.at(-.17 + .113 * i, .015, -.08 + .155 * j), [(.034, 0), (.046, .022), (.05, .026), (.03, .036), (1e-4, .036)], "pal_straw", 12) for i in range(4) for j in range(2)]
    q = f.at(.98, y, -.14); shell(q, [(.08, .08, 0), (.15, .15, .06), (.18, .18, .11), (.185, .185, .112), (.17, .17, .10), (.10, .10, .03), (1e-3, 1e-3, .025)], "pal_cream", 24); [ball(q.at(.06 * math.cos(a), .07 + .02 * (i % 2), .06 * math.sin(a)), .034, "dial", 9, 1.2) for i, a in enumerate(np.linspace(0, 5.2, 6))]
    q = f.at(.02, y + .028, .28, ry=20); cyl(q.at(-.17, 0, 0, rz=-90), .028, 0, .34, "pal_pinewood", 12); [cyl(q.at(s * .17, 0, 0, rz=-s * 90), .013, 0, .08, "pal_pinewood", 8) for s in (-1, 1)]; shell(f.at(.10, y, .24), [(.16, .11, .001), (.12, .08, .004), (1e-3, 1e-3, .005)], "pal_white", 18, 1)
    for x, z, a in ((1.02, .30, 30), (1.10, .26, -10), (.93, .33, 80)): tube(f.at(x, y + .02, z, ry=a), [(-.07, 0, 0), (0, 0, 0), (.09, .004, 0)], [.02, .017, .004], "pal_orange", 8, True); tube(f.at(x, y + .02, z, ry=a), [(-.07, 0, 0), (-.11, .015, .01), (-.14, .02, -.01)], .005, "pal_green", 5)
    ball(f.at(-1.08, y + .075, -.26), .085, "pal_green", 12, .9); ball(f.at(-1.02, y + .035, -.02), .042, "pal_straw", 10); ball(f.at(-1.12, y + .035, .05), .04, "pal_straw", 10)


def jars(f, w, n, seed=0, tall=.2):
    """Một hàng lọ, hộp, chai trên kệ dài 2w."""
    r = np.random.default_rng(seed); x = -w + .05
    while x < w - .06:
        q = r.uniform(.035, .06); h = r.uniform(.5, 1) * tall; m = ("pal_cream", "silk_gold", "pal_teal", "copper", "pal_green", "dial", "pal_brick", "silk_blue")[r.integers(8)]; x += q
        if r.random() < .22: box(f, (x - q, 0, .06), (x + q, h * .8, .06 + 2 * q), ("pal_red", "pal_navy", "pal_gold")[r.integers(3)], .004)
        else: lathe(f.at(x, 0, .11), [(q, 0), (q * 1.05, .01), (q, h * .72), (q * .6, h * .82), (q * .62, h * .92), (q * .7, h * .93), (1e-4, h)], m, 13)
        x += q + r.uniform(.008, .03)


def shelves(f, w, ys, d=.3, mat="wood"):
    """Kệ hở áp tường: các tầng ở độ cao ys. Trả về khung của từng tầng để bày đồ."""
    [box(f, (s * w - .02, 0, 0), (s * w + .02, ys[-1] + .06, d), mat, .008) for s in (-1, 1)]; [box(f, (-w, y - .025, 0), (w, y, d), mat, .006) for y in ys]; solid(f, (-w - .02, 0, 0), (w + .02, ys[-1], d)); return [f.at(0, y) for y in ys]


def bell_board(f, n=9):
    """Bảng chuông gọi gia nhân: mỗi chuông một phòng, treo trên lò xo thép."""
    box(f, (-.09 * n - .06, -.17, 0), (.09 * n + .06, .17, .025), "wood", .012)
    for i in range(n):
        x = (i - (n - 1) / 2) * .18; tube(f, [(x, -.02, .02), (x - .035, .05, .05), (x + .005, .10, .075), (x + .05, .06, .08), (x + .035, .01, .08)], .005, "iron", 6); lathe(f.at(x + .035, -.055, .08), [(.032, 0), (.028, .01), (.018, .035), (.012, .05), (1e-4, .055)], "brass", 14); ball(f.at(x + .035, -.058, .08), .008, "iron", 6); box(f, (x - .06, -.145, .024), (x + .06, -.105, .028), "dial", .002)


def crate(f, w=.26, d=.2, h=.2, fill=None):
    """Thùng gỗ thưa; fill: ("màu", cỡ, số quả)."""
    for z in (-d, d - .012): [box(f, (-w, y, z), (w, y + h * .36, z + .012), "pal_pinewood", .003) for y in (.01, h * .56)]
    for x in (-w, w - .012): [box(f, (x, y, -d + .013), (x + .012, y + h * .36, d - .013), "pal_pinewood", .003) for y in (.01, h * .56)]
    [box(f, (sx * (w - .028) - .014, .012, sz * (d - .028) - .014), (sx * (w - .028) + .014, h + .012, sz * (d - .028) + .014), "pal_pinewood", .003) for sx in (-1, 1) for sz in (-1, 1)]; box(f, (-w, 0, -d), (w, .012, d), "pal_pinewood", .003)
    if fill:
        m, r, n = fill; [ball(f.at(rng.uniform(-w + r, w - r), h - r * rng.uniform(.2, 1.1), rng.uniform(-d + r, d - r)), r, m if isinstance(m, str) else m[i % len(m)], 9) for i in range(n)]; box(f, (-w + .015, .012, -d + .015), (w - .015, h - r * 1.6, d - .015), m if isinstance(m, str) else m[0], .01)


# ---------- phòng khiêu vũ, phòng bi-a
def gramophone(f):
    """Máy hát tay quay có loa hoa đồng, đĩa đang nằm trên mâm."""
    box(f, (-.23, 0, -.21), (.23, .05, .21), "wood", .012); box(f, (-.20, .05, -.18), (.20, .17, .18), "wood", .012); box(f, (-.22, .165, -.20), (.22, .19, .20), "wood", .01); lathe(f.at(0, .19, .03), [(.145, 0), (.15, .008), (.145, .014), (1e-4, .014)], "velvet", 28); lathe(f.at(0, .204, .03), [(.142, 0), (.142, .003), (.05, .0035), (.046, .004), (.044, .0042), (1e-4, .0042)], "ebony", 32); lathe(f.at(0, .2082, .03), [(.045, 0), (1e-4, .0006)], "pal_red", 18); ball(f.at(0, .214, .03), .006, "brass", 8)
    tube(f, [(.24, .11, .03), (.30, .11, .03), (.30, .05, .06), (.35, .05, .06)], .007, "brass", 7); ball(f.at(.355, .05, .06), .016, "wood", 8)
    P = np.array([(0, .20, -.17), (0, .30, -.19), (0, .42, -.19), (0, .54, -.15), (0, .64, -.06), (0, .71, .06), (0, .755, .17), (0, .785, .265), (0, .80, .33)]); t = np.linspace(0, 1, 26); s = np.linspace(0, 1, len(P)); C = np.column_stack([np.interp(t, s, P[:, k]) for k in range(3)])
    for _ in range(3): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
    T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); R_ = .016 + .245 * t ** 3.4; a = np.linspace(0, 2 * math.pi, 49); side = np.array((1.0, 0, 0))
    for inner in (False, True):
        G = np.zeros((26, 49, 3))
        for i in range(26): up_ = np.cross(T_[i], side); lobe = 1 + .10 * t[i] ** 5 * np.cos(8 * a); G[i] = C[i] + (R_[i] - .003 * inner) * lobe[:, None] * (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up_) + T_[i] * (.02 * t[i] ** 8 * np.cos(8 * a))[:, None]
        n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); n[:, 0] = n[:, -1] = n[:, 0] + n[:, -1]; n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; out = (G - C[:, None]); n *= np.sign((n * out).sum(2, keepdims=True)) * (-1 if inner else 1); q = lambda i, j: i * 49 + j
        add("brass", f, G, n, G[..., :2] * 2, [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j))[::-1 if inner else 1] for i in range(25) for j in range(48)])
    tube(f, [(0, .22, -.17), (.05, .235, -.12), (.075, .23, -.04), (.07, .222, .0)], [.014, .011, .009, .009], "brass", 9); lathe(f.at(.07, .212, .005, rz=78), [(.024, -.008), (.026, 0), (.024, .008), (1e-4, .009)], "silver", 16)


def records(f, n=9):
    """Chồng đĩa hát trong bao giấy."""
    for i in range(n): box(f.at(rng.uniform(-.02, .02), i * .006, rng.uniform(-.02, .02), ry=rng.uniform(-14, 14)), (-.135, 0, -.135), (.135, .005, .135), ("pal_cream", "pal_straw", "pal_navy", "pal_brick")[i % 4], .001)
    lathe(f.at(.05, n * .006, .03), [(.128, 0), (.128, .003), (1e-4, .004)], "ebony", 28); lathe(f.at(.05, n * .006 + .0035, .03), [(.042, 0), (1e-4, .0006)], "pal_gold", 16)


def billiard_table(f):
    """Bàn bi-a phủ nỉ xanh, dài theo trục z, bi đang bày dở, gậy gác trên thành bàn."""
    a, b, y = .66, 1.32, .84
    for x in (-a + .1, a - .1):
        for z in (-b + .14, 0, b - .14): lathe(f.at(x, 0, z), [(.055, 0), (.075, .04), (.05, .1), (.085, .22), (.10, .36), (.07, .5), (.055, .54), (.095, .58), (.095, .66)], "wood", 18)
    box(f, (-a, .62, -b), (a, .82, b), "wood", .02); box(f, (-a + .02, .80, -b + .02), (a - .02, y, b - .02), "baize", .006, .3)
    for s in (-1, 1):
        for z0, z1 in ((-b + .14, -.09), (.09, b - .14)): box(f, (s * (a - .055), y - .01, z0), (s * (a - .005), y + .045, z1), "baize", .012); box(f, (s * (a - .01), y - .03, z0 - .03), (s * (a + .10), y + .055, z1 + .03), "wood", .02)
        box(f, (-a + .12, y - .01, s * (b - .055)), (a - .12, y + .045, s * (b - .005)), "baize", .012); box(f, (-a + .09, y - .03, s * (b - .01)), (a - .09, y + .055, s * (b + .10)), "wood", .02)
        for z in (-1, 0, 1): q = f.at(s * (a + .015 if z == 0 else a - .01), y, z * (b - .01)); ring(q.at(0, .045), .062, .014, "brass", 22, 6); lathe(q, [(.03, -.16), (.055, -.10), (.062, .0), (.062, .04)], "ebony", 16)
    r = .026; [ball(f.at((j - i / 2) * r * 2.04, y + r, -.62 - i * r * 1.78), r, "pal_red", 12) for i in range(5) for j in range(i + 1)]; [ball(f.at(x, y + r, z), r, m, 12) for x, z, m in ((.12, .72, "pal_white"), (-.24, .35, "pal_gold"), (.31, .10, "pal_black"), (.0, -.42, "pal_pink"), (-.05, .05, "pal_blue"))]
    tube(f, [(.52, y + .05, 1.36), (.36, y + .062, .62), (.20, y + .075, -.12)], [.015, .011, .006], "pal_pinewood", 8); box(f.at(-.70, y + .055, .3), (-.015, 0, -.015), (.015, .028, .015), "pal_blue", .003); solid(f, (-a - .1, 0, -b - .1), (a + .1, .92, b + .1))


def table_light(f, power=60, drop=1.35):
    """Đèn ba chao xanh treo trên bàn bi-a, dài theo trục z. f đặt ở trần."""
    [cyl(f.at(0, -drop, z), .008, 0, drop, "brass", 6) for z in (-.5, .5)]; cyl(f.at(0, -drop, -.92, rx=90), .014, 0, 1.84, "brass", 9)
    for z in (-.75, 0, .75): q = f.at(0, -drop - .22, z); lathe(q, [(.20, 0), (.205, .004), (.15, .09), (.06, .16), (.03, .22), (1e-4, .22)], "silk_green", 26); lathe(q, [(.05, .155), (.145, .088), (.197, .002)], "shade", 26); lamp(q, 0, -.06, 0, power / 3); lamp(q, 0, .30, 0, power / 14)


def cue_rack(f, n=6):
    """Giá gậy bi-a và bảng ghi điểm."""
    [box(f, (-.42, y, 0), (.42, y + .07, .07), "wood", .01) for y in (.55, 1.35)]; box(f, (-.42, .30, 0), (.42, .34, .12), "wood", .01); [tube(f, [(-.35 + .14 * i, .34, .06), (-.35 + .14 * i, 1.0, .06), (-.35 + .14 * i, 1.72, .06)], [.015, .011, .006], "pal_pinewood", 8) for i in range(n)]
    g = f.at(.95, 1.35); box(g, (-.38, -.22, 0), (.38, .22, .03), "wood", .012); [(box(g, (-.33, y - .055, .028), (.33, y + .055, .034), "dial", .002), box(g, (-.33 + .11 * k, y - .07, .03), (-.30 + .11 * k, y + .07, .046), "brass", .004)) for y, k in ((.09, 2), (-.09, 4))]


def antlers(f, k=1.0):
    """Sừng nai gắn trên khiên gỗ."""
    panel(f, [(-.14 * k, .16 * k), (.14 * k, .16 * k), (.15 * k, -.02 * k), (.08 * k, -.17 * k), (0, -.24 * k), (-.08 * k, -.17 * k), (-.15 * k, -.02 * k)], 0, .03, "wood"); ball(f.at(0, .02 * k, .05), .05 * k, "dial", 12, .8)
    for s in (-1, 1):
        main = [(s * .03 * k, .05 * k, .06), (s * .13 * k, .16 * k, .12), (s * .27 * k, .30 * k, .15), (s * .33 * k, .50 * k, .13), (s * .28 * k, .70 * k, .10)]; tube(f, main, [.022 * k, .02 * k, .017 * k, .013 * k, .004], "pal_straw", 8)
        for i, d in ((1, (.02, .16, .14)), (2, (.14, .15, .08)), (3, (.13, .13, .06))): p = np.array(main[i]); q = np.array((s * d[0], d[1], d[2])) * k; tube(f, [p, p + q * .55, p + q], [.015 * k, .010 * k, .003], "pal_straw", 7)


def palm(f, k=1.0, pot="copper"):
    """Chậu cọ cảnh lá xoè."""
    lathe(f, [(.15 * k, 0), (.17 * k, .03), (.21 * k, .22 * k), (.23 * k, .30 * k), (.245 * k, .32 * k), (.21 * k, .30 * k), (1e-4, .28 * k)], pot, 22); solid(f, (-.2 * k, 0, -.2 * k), (.2 * k, .9, .2 * k))
    for i in range(13):
        a, rise, L = i * 2.4 + rng.uniform(-.2, .2), rng.uniform(.75, 1.25) * k, rng.uniform(.42, .7) * k; t = np.linspace(0, 1, 11); d = np.array((math.cos(a), 0, math.sin(a))); C = np.outer(t ** 1.3 * L, d) + np.outer(rise * np.sin(t * 1.9) / math.sin(1.45), (0, 1, 0)) + (0, .28 * k, 0); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); s = np.cross(T_, (0, 1, 0)); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9; tube(f, C, np.linspace(.010, .003, 11) * k, "pal_green", 5); P, NN, UV, F = [], [], [], []
        for j in range(3, 11):
            for w in (-1, 1):
                for e in (0, .5): c = C[j] - T_[j] * e * .06 * k; l_ = .23 * k * math.sin(math.pi * min(.97, (j - e) / 11)) + .05 * k; tip = c + s[j] * w * l_ * .8 + T_[j] * l_ * .6 - (0, l_ * .28, 0); n = norm(np.cross(tip - c, T_[j]) * w); n = n if n[1] > 0 else -n; b = len(P); P += [c, c + T_[j] * .022 * k, tip]; NN += [n] * 3; UV += [(0, 0)] * 3; F.append((b, b + 1, b + 2))
        add("pal_green", f, P, NN, UV, F)


def pilaster(f, h, mat="plaster", proud=.05):
    """Trụ dẹt có rãnh áp tường. proud: nhô thêm bao nhiêu để đứng trước ốp chân tường."""
    p = proud; box(f, (-.17, 0, 0), (.17, .22, .09 + p), mat, .012); box(f, (-.14, .2, 0), (.14, h - .3, .06 + p), mat, .01); [box(f, (x - .012, .34, .05 + p), (x + .012, h - .42, .072 + p), mat, .01) for x in (-.09, -.03, .03, .09)]; box(f, (-.16, h - .32, 0), (.16, h - .27, .08 + p), mat, .01); box(f, (-.125, h - .28, 0), (.125, h - .12, .055 + p), mat, .008); box(f, (-.19, h - .14, 0), (.19, h - .02, .11 + p), mat, .012)
    for s in (-1, 1): lathe(f.at(s * .13, h - .20, .05 + p, rx=90), [(.065, 0), (.065, .03), (.045, .04), (.035, .03), (.015, .04), (1e-4, .045)], mat, 18)


# ---------- phòng trẻ con
def rocking_horse(f, k=1.0):
    """Ngựa gỗ bập bênh sơn xám đốm, yên đỏ, bờm đen."""
    f = Fr(f.o, f.R * k); body = [(-.40, .60, 0), (-.34, .62, 0), (-.18, .605, 0), (.02, .595, 0), (.18, .615, 0), (.29, .63, 0), (.34, .62, 0)]; tube(f, body, [.03, .115, .135, .13, .135, .115, .04], "dial", 18, True); tube(f, [(.17, .60, 0), (.23, .68, 0), (.31, .81, 0), (.36, .94, 0), (.38, 1.0, 0)], [.10, .112, .088, .068, .06], "dial", 16, True); tube(f, [(.35, 1.015, 0), (.385, 1.015, 0), (.43, .995, 0), (.50, .945, 0), (.56, .90, 0), (.60, .872, 0)], [.045, .066, .072, .058, .047, .040], "dial", 16, True)
    for s in (-1, 1):
        lathe(f.at(.345, 1.06, s * .04, rz=8, rx=s * 10), [(.02, 0), (.022, .03), (1e-4, .085)], "dial", 8); ball(f.at(.455, .995, s * .052), .013, "ebony", 9); ball(f.at(.585, .885, s * .032), .008, "pal_brick", 6)
        for x, dx in ((.24, .26), (-.27, -.24)): tube(f, [(x, .58, s * .075), (x + dx * .35, .43, s * .11), (x + dx * .72, .27, s * .125), (x + dx, .125, s * .135)], [.062, .040, .026, .022], "dial", 10, True); ball(f.at(x + dx, .115, s * .135), .032, "ebony", 9, .8)
        t = np.linspace(-1, 1, 23); tube(f, np.column_stack([t * .78, .045 + .20 * t ** 2 * np.abs(t) ** .4, np.full(23, s * .165)]), .022, "pal_red", 8, True)
    for x in (-.5, .5, 0): cyl(f.at(x, .06 + .22 * (x / .78) ** 2 * 1.2, -.18, rx=90), .017, 0, .36, "pal_gold", 9)
    box(f, (-.14, .715, -.105), (.10, .755, .105), "velvet", .03); box(f, (-.16, .74, -.09), (-.11, .82, .09), "velvet", .025); [tube(f, [(-.02, .72, s * .12), (-.02, .60, s * .145), (-.02, .47, s * .15)], .007, "leather", 6) for s in (-1, 1)]; [ring(f.at(-.02, .45, s * .15), .028, .006, "brass", 14, 5) for s in (-1, 1)]; tube(f, [(.56, .90, .05), (.42, .92, .085), (.20, .82, .06), (.12, .78, 0), (.20, .82, -.06), (.42, .92, -.085), (.56, .90, -.05)], .006, "leather", 6)
    for i in range(12): u = i / 11; p = np.array((.215 + .15 * u - .05 * (1 - u), .80 + .27 * u, 0)); tube(f, [p, p + (-.05, .02, .02 * (-1) ** i), p + (-.085, -.06, .04 * (-1) ** i)], [.018, .015, .003], "ebony", 6)
    tube(f, [(-.40, .64, 0), (-.50, .66, 0), (-.56, .52, .01), (-.55, .36, .0), (-.58, .27, .01)], [.018, .036, .040, .026, .004], "ebony", 9); solid(f, (-.62, 0, -.2), (.62, .9, .2))


def doll_house(f):
    """Nhà búp bê làm y như Gorston Hall: gạch đỏ, mái đen, cửa sổ sáng đèn."""
    side_w, h, d = .52, .56, .17; box(f, (-side_w, 0, -d), (side_w, h, d), "pal_brick", .004); [box(f, (-side_w - .01, y, -d - .01), (side_w + .01, y + .016, d + .01), "pal_cream", .003) for y in (0, h * .5, h - .01)]
    prism(f.at(0, h, 0, rz=0).at(rz=90, ry=0).at(0, side_w + .03, 0), [(0, -d - .03), (.24, 0), (0, d + .03)], -2 * side_w - .06, 0, "pal_navy"); [box(f, (x - .045, h + .06, -.03), (x + .045, h + .34, .03), "pal_brick", .003) for x in (-.36, .36)]
    for i in range(6):
        for y in (.07, .35):
            x = -.43 + .172 * i
            if y < .2 and i in (2, 3): continue
            box(f, (x - .040, y, d - .002), (x + .040, y + .145, d + .006), "pal_cream", .002); box(f, (x - .032, y + .008, d + .004), (x + .032, y + .137, d + .0075), "shade" if (i * 3 + (y > .2)) % 4 else "pal_navy", .001); box(f, (x - .003, y + .008, d + .006), (x + .003, y + .137, d + .009), "pal_cream", .001); box(f, (x - .032, y + .070, d + .006), (x + .032, y + .076, d + .009), "pal_cream", .001)
    box(f, (-.055, .015, d - .002), (.055, .205, d + .012), "pal_cream", .003); box(f, (-.042, .015, d + .008), (.042, .19, d + .016), "pal_green", .003); ball(f.at(.028, .10, d + .018), .005, "brass", 6); [box(f, (-.09, 0, d + .02 * i), (.09, .024 - .008 * i, d + .02 * (i + 1)), "pal_cream", .002) for i in range(3)]; ring(f.at(0, .145, d + .018, rx=90), .018, .005, "pine", 14, 5)


def doll(f, m, k=1.0):
    """Búp bê gỗ nhỏ ngồi thẳng lưng."""
    f = Fr(f.o, f.R * k); lathe(f, [(.05, 0), (.052, .02), (.036, .08), (.024, .13), (.012, .14)], m, 14); ball(f.at(0, .172), .032, "pal_cream", 14); ball(f.at(0, .184, -.006), .034, ("pal_pudding", "pal_straw", "pal_black")[int(rng.integers(3))], 12, .8); [ball(f.at(s * .012, .176, .030), .0035, "pal_black", 6) for s in (-1, 1)]; [tube(f, [(s * .026, .115, 0), (s * .048, .08, .02), (s * .044, .05, .05)], .010, m, 7, True) for s in (-1, 1)]; [tube(f, [(s * .02, .018, .03), (s * .024, .016, .09)], .013, "pal_white", 7, True) for s in (-1, 1)]


def blocks_and_ball(f):
    """Khối gỗ xếp hình, quả bóng sọc, đoàn tàu gỗ."""
    for x, y, z, a, c in ((0, 0, 0, 10, "red"), (.085, 0, .03, -20, "blue"), (.04, .075, .012, 30, "gold"), (-.12, 0, .09, 50, "green"), (.20, 0, -.08, 5, "cream"), (.02, 0, .17, 70, "gold")): box(f.at(x, y, z, ry=a), (-.036, 0, -.036), (.036, .072, .036), "pal_" + c, .006)
    q = f.at(-.42, 0, -.05); [lathe(q.at(0, .11, 0, rz=24), [(max(.11 * math.sin(a), 1e-4), -.11 * math.cos(a)) for a in np.linspace(i * math.pi / 6, (i + 1) * math.pi / 6, 5)], ("pal_red", "pal_cream")[i % 2], 20) for i in range(6)]
    for i, c in enumerate(("black", "red", "blue", "green")):
        q = f.at(.42 + .19 * i, 0, .22 - .03 * i, ry=-9); box(q, (-.08, .035, -.045), (.08, .055, .045), "pal_pinewood", .004); [cyl(q.at(x, .028, z - .008, rx=90), .026, 0, .016, "pal_black", 12) for x in (-.05, .05) for z in (-.05, .05)]
        if i == 0: cyl(q.at(-.02, .095, 0, rz=90).at(0, -.02, 0), .036, -.04, .06, "pal_black", 14); box(q, (.02, .055, -.042), (.08, .15, .042), "pal_red", .005); lathe(q.at(-.055, .125), [(.012, 0), (.012, .035), (.02, .045), (1e-4, .046)], "pal_gold", 10)
        else: box(q, (-.075, .055, -.042), (.075, .10, .042), "pal_" + c, .005)


def teddy(f, k=1.0):
    """Gấu bông cũ."""
    f = Fr(f.o, f.R * k); ball(f.at(0, .11), .085, "tweed", 14, 1.15); ball(f.at(0, .245, .01), .066, "tweed", 14); ball(f.at(0, .232, .066), .03, "pal_straw", 10); ball(f.at(0, .240, .094), .009, "pal_black", 8)
    for s in (-1, 1): ball(f.at(s * .05, .295), .024, "tweed", 10); ball(f.at(s * .024, .262, .062), .0075, "pal_black", 7); tube(f, [(s * .07, .16, .02), (s * .11, .11, .05), (s * .10, .07, .08)], [.032, .03, .026], "tweed", 10, True); tube(f, [(s * .05, .05, .04), (s * .075, .04, .11), (s * .08, .045, .15)], [.04, .036, .034], "tweed", 10, True)


# ---------- Giáng sinh
def needles(f, C, r=.088, thin=.30):
    """Các vành lá thông xếp gối lên nhau dọc theo đường C."""
    C = np.asarray(C, float); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); k = 9; P, NN, UV, F = [], [], [], []; ref = np.array((0, 0, 1.0))
    for i in range(len(C)):
        u = np.cross(ref, T_[i]); u /= np.linalg.norm(u) + 1e-9; v = np.cross(T_[i], u); o = random.random() * 6; b = len(P); P.append(C[i] - T_[i] * .02); NN.append(v); UV.append((.5, .5))
        for q in range(2 * k): a = math.pi * q / k + o; e = u * math.cos(a) + v * math.sin(a); tip = q % 2; rr = r * (random.uniform(.8, 1.15) if tip else thin); P.append(C[i] + e * rr + T_[i] * (random.uniform(.04, .07) if tip else .01)); NN.append(norm(e + T_[i] * .3)); UV.append((rr * 6, a))
        F += [(b, b + 1 + (q + 1) % (2 * k), b + 1 + q) for q in range(2 * k)]
    add("pine", f, P, NN, UV, F)


def wreath(f, R=.26, r=.075, ribbon="bauble"):
    """Vòng lá treo cửa: lá thông, quả ô rô, quả châu, nơ đỏ."""
    n = int(2 * math.pi * R / .024); needles(f.at(0, 0, r * .7), [(R * math.sin(a), R * math.cos(a), 0) for a in np.linspace(0, 2 * math.pi, n)], r)
    for i in range(14): a = i * 2 * math.pi / 14 + .2; ball(f.at(R * math.sin(a) * (1 + .12 * (-1) ** i), R * math.cos(a) * (1 + .12 * (-1) ** i), r * 1.45), .015 if i % 3 else .026, "bauble" if i % 3 else "brass", 9)
    bow(f.at(0, -R - .01, r * 1.7), 1.9, ribbon)


def holly(f, k=1.0):
    """Nhánh ô rô: lá răng cưa xoè ra và chùm quả đỏ."""
    for a, l in ((90, 1), (38, .9), (142, .9), (-8, .8), (188, .8)):
        t = np.linspace(0, 1, 9); w = .034 * np.sin(math.pi * np.clip(t * .92 + .06, 0, 1)) * (1 + .55 * (np.arange(9) % 2)); mid = np.column_stack([t * .125 * l, 0 * t, .012 + .018 * np.sin(t * 3)]); P = np.vstack([mid, mid + np.column_stack([0 * t, w, .010 * np.ones(9)]), mid + np.column_stack([0 * t, -w, .010 * np.ones(9)])]) * k; g = f.at(rz=a)
        add("pine", g, P, np.vstack([np.tile((0, 0, 1.0), (9, 1)), np.tile(norm((0, -.5, 1)), (9, 1)), np.tile(norm((0, .5, 1)), (9, 1))]), P[:, :2] * 6, [(i, i + 1, 10 + i, 9 + i) for i in range(8)] + [(i + 1, i, 18 + i, 19 + i) for i in range(8)])
    [ball(f.at(x * k, y * k, .026 * k), .0125 * k, "bauble", 8) for x, y in ((0, .008), (.018, -.008), (-.016, -.010))]


def mistletoe(f, k=1.0):
    """Chùm tầm gửi treo trần: lá xanh nhạt từng đôi, quả trắng, nơ đỏ."""
    cyl(f.at(0, -.18 * k), .003, 0, .18 * k, "velvet", 5); bow(f.at(0, -.16 * k, .012), 1.5 * k)
    for i in range(22):
        a, l = i * 2.4, rng.uniform(.10, .24) * k; q = np.array((math.cos(a) * l * .62, -.20 * k - l * .75, math.sin(a) * l * .62)); tube(f, [(0, -.18 * k, 0), q * (.5, .75, .5), q], .0035 * k, "pal_green", 4)
        for s in (-1, 1): d = norm((math.cos(a + s * .8), -.55, math.sin(a + s * .8))) * .075 * k; w = norm(np.cross(d, (0, 1, 0))) * .014 * k; n = norm(np.cross(w, d)); n = n if n[1] > 0 else -n; add("pal_green", f, [q, q + d * .55 + w, q + d, q + d * .55 - w], [n] * 4, [(0, 0)] * 4, [(0, 1, 2, 3)])
        ball(f.at(*(q + (0, -.006, 0))), .0085 * k, "pal_white", 7)


def gift(f, w=.3, h=.2, d=.24, paper="velvet", ribbon="brass"):
    """Hộp quà buộc ruy băng, có nơ."""
    box(f, (-w / 2, 0, -d / 2), (w / 2, h, d / 2), paper, .008); box(f, (-.017, 0, -d / 2 - .003), (.017, h + .003, d / 2 + .003), ribbon, .002); box(f, (-w / 2 - .003, 0, -.017), (w / 2 + .003, h + .003, .017), ribbon, .002); bow(f.at(0, h + .012, 0, rx=-72), 1.15, "bauble" if ribbon != "bauble" else "brass")


def gifts(f, spots):
    """Đống quà: (x, z, cỡ, xoay, giấy, ruy băng)."""
    for x, z, s, a, m, rb in spots: gift(f.at(x, 0, z, ry=a), s, s * .66, s * .82, m, rb)


def stocking(f, m="velvet", k=1.0):
    """Tất Giáng sinh treo lò sưởi."""
    panel(f, [(x * k, y * k) for x, y in ((-.05, 0), (.05, 0), (.052, -.14), (.062, -.19), (.13, -.215), (.15, -.25), (.13, -.285), (.04, -.29), (-.03, -.27), (-.055, -.21))], .012, .06 * k, m); box(f, (-.062 * k, -.045 * k, .006), (.062 * k, .012 * k, .068 * k), "bedding", .012); ring(f.at(-.04 * k, .025 * k, .03, rx=90), .014 * k, .003, "brass", 10, 4); box(f.at(.012 * k, .0, .036, rz=-12), (-.018 * k, 0, -.012), (.018 * k, .055 * k, .012), "pal_gold", .003)


def paper_chain(f, p, q, sag=.35, colors=("pal_red", "pal_gold", "pal_green")):
    """Dây xích giấy màu võng giữa hai điểm, mỗi mắt là một vòng giấy lồng vào mắt bên cạnh."""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p) * (1 + 2 * (sag / max(np.linalg.norm(q - p), .1)) ** 2); n = int(L / .062); t = np.linspace(0, 1, n + 1); C = p + np.outer(t, q - p) - np.outer(4 * sag * t * (1 - t), (0, 1, 0)); a = np.linspace(0, 2 * math.pi, 9)
    for m in range(len(colors)):
        P, NN, F = [], [], []
        for i in range(m, n, len(colors)):
            c, d = (C[i] + C[i + 1]) / 2, norm(C[i + 1] - C[i]); s = norm(np.cross(d, (0, 1, 0))); u = np.cross(s, d); s, u = (s, u) if i % 2 else (u, s); b = len(P)
            for w in (-.011, .011):
                for e in a: o = d * math.cos(e) * .041 + s * math.sin(e) * .030; P.append(c + o + u * w); NN.append(norm(o))
            F += [(b + j, b + j + 1, b + 10 + j, b + 9 + j) for j in range(8)]
        add(colors[m], f, P, NN, np.zeros((len(P), 2)), F)


def cracker(f, m="pal_red"):
    """Pháo giấy Giáng sinh, nằm dọc trục x."""
    g = f.at(rz=90); lathe(g, [(.030, -.13), (.028, -.125), (.010, -.085), (.021, -.07), (.022, .07), (.010, .085), (.028, .125), (.030, .13)], m, 12); [lathe(g, [(.0225, s * .05 - .008), (.0225, s * .05 + .008)], "pal_gold", 12) for s in (-1, 1)]


def snowman(f, k=1.0):
    """Người tuyết nhỏ bằng bông rắc nhũ (đồ trang trí, ngoài trời không có tuyết)."""
    ball(f.at(0, .035 * k), .04 * k, "bedding", 12); ball(f.at(0, .092 * k), .027 * k, "bedding", 12); cyl(f.at(0, .114 * k), .020 * k, 0, .004 * k, "pal_black", 12); cyl(f.at(0, .114 * k), .014 * k, 0, .028 * k, "pal_black", 12); ball(f.at(0, .092 * k, .028 * k), .005 * k, "pal_orange", 6); [ball(f.at(s * .010 * k, .100 * k, .025 * k), .003 * k, "pal_black", 5) for s in (-1, 1)]


def candle_row(f, xs, power=4):
    """Nến trong đĩa đồng đặt trên bậu cửa hoặc mặt lò sưởi."""
    for i, x in enumerate(xs): lathe(f.at(x, 0, .0), [(.045, 0), (.05, .006), (.02, .012), (.016, .02), (1e-4, .02)], "brass", 14); candle(f.at(x, .022, 0), .10 + .03 * (i % 3), .013, power)


def fruit_bowl(f, k=1.0):
    """Bát cam quýt và quả hạch."""
    lathe(f, [(.07 * k, 0), (.075 * k, .012), (.03 * k, .03), (.12 * k, .06), (.17 * k, .11), (.165 * k, .112), (.10 * k, .06), (1e-4, .05)], "silver", 24); [ball(f.at(.085 * k * math.cos(a) * (i < 6), (.115 if i < 6 else .165) * k, .085 * k * math.sin(a) * (i < 6)), .042 * k, "pal_orange", 11) for i, a in enumerate(np.linspace(0, 6.28, 7))]; [ball(f.at(.13 * k * math.cos(a), .12 * k, .13 * k * math.sin(a)), .016 * k, "pal_roast", 7) for a in np.linspace(.4, 6.0, 7)]


def decanter(f, m="silk_gold"):
    lathe(f, [(.055, 0), (.065, .015), (.062, .10), (.03, .15), (.017, .18), (.017, .215), (.026, .222), (.012, .23), (.026, .25), (.02, .28), (1e-4, .29)], m, 18)


def tray(f, w=.24, d=.16):
    """Khay bạc đựng bình rượu và ly."""
    shell(f, [(w * .9, d * .9, 0), (w, d, .012), (w * .97, d * .97, .013), (w * .86, d * .86, .006), (1e-3, 1e-3, .005)], "silver", 28, .8); decanter(f.at(-.08, .006, -.02)); decanter(f.at(.04, .006, -.05), "velvet"); [lathe(f.at(x, .006, z), [(.026, 0), (.004, .006), (.004, .055), (.026, .08), (.03, .115), (.026, .13)], "statue", 12) for x, z in ((.13, .03), (.06, .07), (-.02, .08))]


# ---------- đồ lặt vặt cho từng phòng
def gong(f):
    """Cồng đồng gọi mọi người ăn tối."""
    for s in (-1, 1): lathe(f.at(s * .42), [(.05, 0), (.055, .03), (.03, .06), (.022, .12), (.034, .3), (.02, .5), (.024, .95), (.036, 1.0), (.02, 1.03), (1e-4, 1.1)], "wood", 14); box(f, (s * .42 - .03, 0, -.2), (s * .42 + .03, .045, .2), "wood", .015)
    cyl(f.at(-.46, .96, 0, rz=-90), .022, 0, .92, "wood", 12); cyl(f.at(-.42, .12, 0, rz=-90), .014, 0, .84, "wood", 10); g = f.at(0, .58, -.012, rx=90); lathe(g, [(1e-4, -.03), (.06, -.026), (.09, -.008), (.25, 0), (.29, .008), (.295, .04), (.285, .045), (.275, .014), (.10, .010), (.07, .03), (1e-4, .034)], "gilt", 36); [tube(f, [(s * .16, .95, 0), (s * .18, .82, 0)], .006, "silk_gold", 5) for s in (-1, 1)]
    q = f.at(.34, .15, .06, rz=9); cyl(q, .012, 0, .34, "wood", 8); ball(q.at(0, .37), .045, "leather", 12, .8); solid(f, (-.48, 0, -.2), (.48, 1.05, .2))


def pendant(f, drop=.9, power=60, mat="enamel", r=.2):
    """Đèn treo có chao tráng men. f đặt ở trần."""
    cyl(f.at(0, -drop), .006, 0, drop, "iron", 5); lathe(f.at(0, -.03), [(1e-4, 0), (.05, .01), (.06, .03)], "brass", 14); q = f.at(0, -drop - .16); lathe(q, [(r, 0), (r * 1.03, .006), (r * .8, .06), (r * .35, .12), (.03, .16), (1e-4, .17)], mat, 24); lathe(q, [(.05, .115), (r * .78, .056), (r * .98, .002)], "shade", 24); ball(q.at(0, .045), .035, "shade", 10); lamp(q, 0, -.05, 0, power); lamp(q, 0, .32, 0, power * .1)


def ladder(f, h=2.5, w=.21):
    """Thang gỗ dựa vào kệ sách ở phía -z."""
    g = f.at(0, 0, .72, rx=-15); [box(g, (s * w - .022, 0, -.03), (s * w + .022, h, .03), "wood", .008) for s in (-1, 1)]; [box(g, (-w, .28 + i * .30, -.045), (w, .305 + i * .30, .05), "wood", .006) for i in range(int((h - .3) / .3))]; solid(f, (-w, 0, 0), (w, 1.9, .75))


def easel(f, w=.42, h=.32):
    """Giá vẽ có bức tranh đang đặt lên."""
    for s in (-1, 1): tube(f, [(s * .34, 0, .10), (s * .05, 1.72, -.06)], .017, "pal_pinewood", 7)
    tube(f, [(0, 0, -.52), (0, 1.55, -.07)], .016, "pal_pinewood", 7); box(f, (-.30, .84, .02), (.30, .875, .13), "pal_pinewood", .006); g = f.at(0, .885 + h + .09, .045, rx=-6); painting(g, 0, 0, w, h); solid(f, (-.4, 0, -.5), (.4, 1.6, .15))


def dust_sheet(f, hx, hz, blocks, seed=0, n=46):
    """Đồ đạc phủ khăn trắng: vải căng trên các khối (x0, x1, z0, z1, cao), rủ xuống tới sàn thành nếp."""
    r = np.random.default_rng(seed); X_, Z_ = np.meshgrid(np.linspace(-hx, hx, n), np.linspace(-hz, hz, n), indexing="ij"); H_ = np.zeros_like(X_); cell = 2 * max(hx, hz) / n
    for x0, x1, z0, z1, h in blocks: H_ = np.maximum(H_, h * ((X_ >= x0) & (X_ <= x1) & (Z_ >= z0) & (Z_ <= z1)))
    C = H_.copy()
    for _ in range(260): P = np.pad(C, 1, mode="edge"); C = np.maximum(np.maximum(H_, (P[2:, 1:-1] + P[:-2, 1:-1] + P[1:-1, 2:] + P[1:-1, :-2]) / 4 - .17 * cell), 0)
    a = np.arctan2(Z_, X_); low = np.clip(1 - C / (H_.max() * .85), 0, 1); k = r.uniform(0, 6, 3); fold = low * (.032 * np.abs(np.sin(a * 8 + k[0])) + .018 * np.sin(a * 17 + k[1])); C = np.where(C > .004, C + fold * np.clip(C / .1, 0, 1), .006 + .012 * np.abs(np.sin(X_ * 9 + Z_ * 7 + k[2]))); out = 1 + .05 * low * np.sin(a * 8 + k[0]); keep = (C > .02) | (np.hypot(X_ / hx, Z_ / hz) < .96)
    G = np.stack((X_ * out, C, Z_ * out), -1); m = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); m /= np.linalg.norm(m, axis=2, keepdims=True); q = lambda i, j: i * n + j
    add("bedding", f, G, m, np.stack((X_ * 2.2, Z_ * 2.2), -1), [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(n - 1) for j in range(n - 1) if keep[i, j] and keep[i + 1, j + 1]]); solid(f, (min(b[0] for b in blocks), 0, min(b[2] for b in blocks)), (max(b[1] for b in blocks), max(b[4] for b in blocks), max(b[3] for b in blocks)))


def basket(f, r=.17, h=.17, balls=("bauble", "silk_blue", "silk_gold"), handle=True):
    """Giỏ mây; balls: các cuộn len trong giỏ."""
    lathe(f, [(1e-4, .008), (r * .78, .008), (r * .8, 0), (r, h * .8), (r * 1.06, h), (r * .98, h), (r * .9, h * .7), (1e-4, h * .3)], "pal_straw", 20)
    if handle: tube(f, [(r * math.cos(a), h + r * 1.05 * math.sin(a), 0) for a in np.linspace(0, math.pi, 11)], .011, "pal_straw", 6)
    for i, m in enumerate(balls): a = i * 2.1; ball(f.at(r * .45 * math.cos(a), h * .86, r * .45 * math.sin(a)), r * .40, m, 11)


def teapot(f, mat="dial"):
    lathe(f, [(.05, 0), (.055, .008), (.085, .05), (.088, .085), (.06, .125), (.035, .135), (.04, .14), (.012, .155), (.016, .17), (1e-4, .175)], mat, 20); tube(f, [(.075, .055, 0), (.12, .075, 0), (.135, .12, 0), (.155, .135, 0)], [.022, .015, .011, .012], mat, 8); tube(f, [(-.075, .11, 0), (-.13, .12, 0), (-.135, .07, 0), (-.08, .05, 0)], .009, mat, 7)


def cup(f, mat="dial"): lathe(f, [(.03, 0), (.075, .010), (.078, .014), (.03, .010), (.022, .016), (.036, .035), (.042, .065), (.039, .064), (.028, .03), (1e-4, .026)], mat, 16); tube(f, [(.038, .055, 0), (.062, .054, 0), (.058, .032, 0), (.034, .03, 0)], .005, mat, 5)


def pegs(f, w, items):
    """Thanh móc áo; items: (x, vải, dài áo, nghiêng)."""
    box(f, (-w, 1.60, .02), (w, 1.74, .055), "wood", .012); [coat(f.at(x, .03, .06), m, l, t) for x, m, l, t in items]; n = max(2, round(w / .16)); [tube(f, [(x, 1.68, .05), (x, 1.665, .10), (x, 1.70, .115)], .007, "brass", 6) for x in np.linspace(-w + .1, w - .1, n)]


def hung_larder(f, w, power=0):
    """Giàn treo dưới trần bếp: bó thảo mộc, chuỗi tỏi, giò hun khói. f đặt ở trần."""
    for z in (-.18, .18): cyl(f.at(-w, -.62, z, rz=-90), .014, 0, 2 * w, "iron", 8)
    for x in (-w + .12, w - .12): [cyl(f.at(x, -.62, z), .006, 0, .62, "iron", 5) for z in (-.18, .18)]; box(f, (x - .012, -.632, -.19), (x + .012, -.61, .19), "iron", .003)
    for i, x in enumerate(np.linspace(-w + .22, w - .22, 7)):
        z = (-.18, .18)[i % 2]; q = f.at(x, -.64, z, ry=i * 50)
        if i % 3 == 0: lathe(q.at(0, -.46), [(.03, 0), (.085, .06), (.10, .14), (.07, .26), (.028, .36), (.022, .42), (.03, .45), (1e-4, .46)], "pal_roast", 14); cyl(q.at(0, -.01), .003, 0, .02, "bedding", 4)
        elif i % 3 == 1:
            for k in range(11): a, t = k * 2.4, .03 + k * .031; ball(q.at(.026 * math.cos(a), -t - .02, .026 * math.sin(a)), .026, "pal_cream", 8, .85)
        else:
            for k in range(15): a, s = k * 2.4, rng.uniform(.03, .085); tube(q, [(0, 0, 0), (s * .25 * math.cos(a), -.12, s * .25 * math.sin(a)), (s * math.cos(a), -rng.uniform(.26, .36), s * math.sin(a))], [.003, .006, .011], ("pal_green", "pal_teal")[k % 4 == 0], 5)


def golf_bag(f):
    lathe(f, [(.10, 0), (.115, .02), (.105, .3), (.115, .78), (.125, .8), (.105, .8), (1e-4, .5)], "leather", 18); [ring(f.at(0, y), .112, .008, "brass", 20, 5) for y in (.12, .66)]
    for i, (x, z, h) in enumerate(((.03, .02, 1.12), (-.05, .03, 1.05), (.0, -.05, 1.16), (.06, -.02, 1.0), (-.04, -.04, 1.09))): cyl(f.at(x, .4, z, rz=-x * 60, rx=z * 60), .006, 0, h - .4, "silver", 6); box(f.at(x, .4, z, rz=-x * 60, rx=z * 60).at(.02, h - .41, 0, rz=18, ry=i * 40), (-.035, -.02, -.014), (.045, .02, .014), "silver" if i % 2 else "wood", .008)
    solid(f, (-.12, 0, -.12), (.12, .8, .12))


def cot(f):
    """Nôi trẻ con có chấn song và màn trắng."""
    for x in (-.55, .55): [lathe(f.at(x, 0, z), [(.022, 0), (.028, .05), (.02, .1), (.024, .92), (.034, .95), (.02, .99), (1e-4, 1.02)], "enamel", 10) for z in (-.32, .32)]
    for z in (-.32, .32): [cyl(f.at(-.55, y, z, rz=-90), .015, 0, 1.1, "enamel", 8) for y in (.42, .88)]; [cyl(f.at(x, .42, z), .007, 0, .46, "enamel", 6) for x in np.linspace(-.45, .45, 9)]
    for x in (-.55, .55): [cyl(f.at(x, y, -.32, rx=90), .015, 0, .64, "enamel", 8) for y in (.42, .88)]; [cyl(f.at(x, .42, z), .007, 0, .46, "enamel", 6) for z in np.linspace(-.22, .22, 5)]
    box(f, (-.53, .40, -.30), (.53, .52, .30), "bedding", .04); box(f, (-.50, .50, -.22), (-.22, .58, .22), "bedding", .035); box(f, (-.15, .50, -.29), (.52, .545, .29), "silk_rose", .02); cyl(f.at(-.57, .9, 0), .012, 0, 1.25, "brass", 8); ring(f.at(-.42, 2.12, 0), .16, .008, "brass", 22, 6)
    for s in (-1, 1):
        G = np.zeros((26, 12, 3))
        for i in range(26):
            for j in range(12): t, v = i / 25, j / 11; a = math.pi * (t - .5); top = np.array((-.42 + .16 * math.cos(a), 2.12, s * .16 * (math.sin(a) + 1) * .5)); end = np.array((-.62 + .98 * t, .62 - .10 * math.sin(t * 9), s * (.40 - .06 * t))); k = v ** 1.5; G[i, j] = top * (1 - k) + end * k + np.array((0, 0, s * .018 * math.sin(t * 40) * v))
        n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; w = 1 if n[..., 2].mean() * s > 0 else -1; add("bedding", f, G, n * w, G[..., :2] * 3, [(i * 12 + j, i * 12 + 12 + j, i * 12 + 13 + j, i * 12 + 1 + j)[::w] for i in range(25) for j in range(11)])
    solid(f, (-.58, 0, -.36), (.58, 1.0, .36))


def umbrella_stand(f):
    lathe(f, [(.11, 0), (.12, .02), (.1, .05), (.12, .5), (.13, .52), (.115, .5), (1e-4, .1)], "brass", 18); [tube(f.at(dx, .1, dz), [(0, 0, 0), (dx * .6, .6, dz * .5), (dx * .9, .74, dz * .5), (dx * 1.8, .76, dz)], .012, "ebony", 7) for dx, dz in ((.04, .03), (-.05, .02), (.01, -.05))]


def broom(f, tilt=-9): g = f.at(rx=tilt); cyl(g.at(0, .16), .013, 0, 1.3, "pal_pinewood", 8); lathe(g, [(.10, 0), (.085, .08), (.035, .17), (.02, .2)], "pal_straw", 12)


def bucket(f, mat="silver"): lathe(f, [(1e-4, .012), (.10, .012), (.105, 0), (.14, .25), (.148, .255), (.135, .25), (.10, .03), (1e-4, .03)], mat, 20); tube(f, [(.14 * math.cos(a), .25 + .10 * math.sin(a), .03) for a in np.linspace(0, math.pi, 9)], .004, "iron", 5)


def wireless(f):
    """Máy thu thanh vỏ gỗ mặt vòm, mặt số sáng đèn."""
    a = np.linspace(0, math.pi, 13); panel(f, [(-.17, 0), (-.17, .20)] + [(-.17 * math.cos(q), .20 + .15 * math.sin(q)) for q in a] + [(.17, .20), (.17, 0)], 0, .2, "wood"); lathe(f.at(0, .215, .2, rx=90), [(.105, 0), (.10, .008), (1e-4, .004)], "silk_gold", 22); [box(f, (x - .006, .12, .2), (x + .006, .31, .212), "wood", .003) for x in (-.05, 0, .05)]; box(f, (-.05, .055, .2), (.05, .095, .206), "shade", .002); [lathe(f.at(x, .072, .2, rx=90), [(.02, 0), (.018, .018), (1e-4, .02)], "ebony", 12) for x in (-.11, .11)]


def log_basket(f): basket(f, .24, .24, (), True); [cyl(f.at(x, y, -.26, rx=90, ry=a), .045, 0, .5, "brick", 8) for x, y, a in ((-.08, .20, 4), (.08, .21, -6), (0, .28, 3))]


def grooming(f):
    """Bộ đồ chăm ria mép xếp ngay ngắn trên khay: lược, bàn chải, kẹp uốn, lọ sáp."""
    shell(f, [(.17, .10, 0), (.185, .115, .012), (.18, .11, .013), (.16, .09, .006), (1e-3, 1e-3, .005)], "silver", 28, .5); lathe(f.at(-.11, .006, 0), [(.024, 0), (.026, .02), (.022, .028), (1e-4, .032)], "enamel", 16); box(f, (-.05, .006, -.055), (-.035, .012, .055), "ebony", .002); box(f, (-.005, .006, -.06), (.020, .018, .06), "wood", .005); [box(f, (.065 + s * .008 - .003, .006, -.06), (.065 + s * .008 + .003, .012, .06), "silver", .002) for s in (-1, 1)]; box(f, (.105, .006, -.055), (.135, .014, .055), "bedding", .004)


def green_lamp(f, power=26):
    """Đèn bàn làm việc chao kính xanh."""
    lathe(f, [(.075, 0), (.08, .012), (.025, .025), (.012, .05), (.012, .30), (1e-4, .31)], "brass", 18); q = f.at(0, .33, .05); shell(q, [(.135, .075, 0), (.13, .07, .02), (.10, .05, .055), (.05, .02, .07), (1e-3, 1e-3, .072)], "silk_green", 24); shell(q, [(.05, .02, .062), (.10, .045, .05), (.13, .07, .004)], "shade", 24); lamp(q, 0, -.05, .02, power); lamp(q, 0, .16, 0, power * .15)


def poster_label(f, w, h, mat): box(f, (-w, -h, 0), (w, h, .002), mat, .001)


def labelled_trunk(f):
    """Rương dán nhãn các hãng tàu, của người đi nhiều."""
    trunk(f); [poster_label(f.at(x, y, z, ry=ry, rx=rx, rz=rz), w, h, m) for x, y, z, ry, rx, rz, w, h, m in ((-.22, .19, .2505, 0, 0, 8, .055, .035, "pal_gold"), (.03, .15, .2505, 0, 0, -12, .04, .04, "pal_teal"), (.24, .20, .2505, 0, 0, 5, .05, .03, "pal_red"), (.10, .5005, .02, 0, -90, 14, .06, .04, "pal_cream"), (-.18, .5005, -.06, 0, -90, -20, .05, .035, "pal_blue"))]


def clock_small(f):
    """Đồng hồ để mặt lò sưởi."""
    a = np.linspace(0, math.pi, 13); panel(f, [(-.15, 0), (-.15, .05), (-.10, .06), (-.10, .16)] + [(-.10 * math.cos(q), .16 + .10 * math.sin(q)) for q in a] + [(.10, .16), (.10, .06), (.15, .05), (.15, 0)], 0, .11, "ebony"); lathe(f.at(0, .16, .11, rx=90), [(.075, 0), (.075, .008), (.068, .012), (.066, .004), (1e-4, .005)], "brass", 26); lathe(f.at(0, .16, .112, rx=90), [(.066, .004), (1e-4, .006)], "dial", 26)
    for t, l, w in ((60, .048, .004), (305, .034, .006)): box(f.at(0, .16, .1195, rz=-t), (-w / 2, -.008, 0), (w / 2, l, .002), "iron", .0006)
