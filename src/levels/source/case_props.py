"""Hiện trường và đồ vật của vụ án: đống đồ đổ, vết máu, thi thể phủ khăn, két mở, cửa bị phá, phòng Pilar.
Bố trí theo CASE-01.md mục 3 (cơ quan) và mục 5 (vật chứng)."""
from manor_kit import *
import manor_kit as kit

rng = np.random.default_rng(24)


def lay(f, floor, pts):
    """Hạ hoặc nâng khung f để điểm thấp nhất của pts chạm sàn ở độ cao floor."""
    f.o[1] += floor - f.p(np.asarray(pts, float))[:, 1].min(); return f


def ringpts(r, y, n=24): return [(r * math.cos(a), y, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def corners(a, b): return [(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]


def sherd(f, prof, mat, a0, a1, seg=10):
    """Mảnh đồ gốm tròn: chỉ có phần góc a0..a1, thấy được cả mặt trong."""
    pr, ns = strip_normals(prof)
    for s, dr in ((1, 0), (-1, .005)):
        P, NN, UV, F = [], [], [], []; an = np.radians(np.linspace(a0, a1, seg + 1))
        for i in range(len(pr) - 1):
            for e in (0, 1):
                r, y = pr[i + e]; nr, ny = ns[i][e]; r = max(r - dr, 1e-4)
                for a in an: P.append((r * math.cos(a), y, -r * math.sin(a))); NN.append((s * nr * math.cos(a), s * ny, -s * nr * math.sin(a))); UV.append((y, a))
            k = len(P) - 2 * (seg + 1)
            for q in range(seg): c = (k + q, k + q + 1, k + seg + 2 + q, k + seg + 1 + q); F.append(c if s > 0 else c[::-1])
        add(mat, f, P, NN, UV, F)


def shards(f, mat, n, rx, rz, size, thick=.004):
    """Mảnh vỡ nhỏ rải trong hình bầu dục."""
    for _ in range(n):
        a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random()); k = rng.integers(3, 6); t = np.sort(rng.uniform(0, 2 * math.pi, k)); r = size * rng.uniform(.4, 1, k); g = f.at(rx * d * math.cos(a), thick, rz * d * math.sin(a), ry=rng.uniform(0, 360), rx=rng.uniform(-9, 9), rz=rng.uniform(-9, 9))
        if np.ptp(t) > 2.2: prism(g, list(zip(r * np.cos(t), r * np.sin(t))), 0, thick, mat)


def pool(f, blobs, drops=(), mat="blood", h=.0035):
    """Vũng máu loang: hợp của vài hình tròn, viền gợn, kèm giọt bắn. blobs: (x, z, bán kính)."""
    B = np.array(blobs, float); c = B[:, :2].mean(0); n = 96; out = []; ph = rng.uniform(0, 6, 5)
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        d = np.array((math.cos(t), math.sin(t))); r = 0
        for x, z, q in B:
            e = np.array((x, z)) - c; m = e @ d; k = q * q - (e @ e - m * m)
            if k > 0: r = max(r, m + math.sqrt(k))
        out.append(r)
    out = np.array(out); out = np.array([np.mean(np.take(out, range(i - 3, i + 4), mode="wrap")) for i in range(n)]); th = np.linspace(0, 2 * math.pi, n, endpoint=False); out *= 1 + .045 * np.sin(5 * th + ph[0]) + .035 * np.sin(9 * th + ph[1]) + .02 * np.sin(17 * th + ph[2])
    R = np.linspace(0, 1, 9); P, NN, UV, F = [], [], [], []
    for i, a in enumerate(R):
        for t, r in zip(th, out): edge = max(0, (a - .9) / .1); P.append((c[0] + math.cos(t) * r * a, h * (1 - edge ** 2) + .0004, c[1] + math.sin(t) * r * a)); q = norm((math.cos(t) * edge * .8, 1, math.sin(t) * edge * .8)); NN.append(q); UV.append((a, t))
    for i in range(len(R) - 1):
        for j in range(n): k = (j + 1) % n; F.append((i * n + j, i * n + k, i * n + n + k, i * n + n + j))
    add(mat, f, P, NN, UV, F)
    for x, z, r in drops: lathe(f.at(x, 0, z), [(r, .0004), (r * .85, h * .7), (1e-4, h)], mat, 12)


def shroud(f, length=1.74):
    """Người nằm ngửa dưới khăn trắng, đầu ở phía +x. Chiều cao khăn tính bằng cách căng vải trên các khối thân người."""
    nx, nz = 84, 46; X_, Z_ = np.meshgrid(np.linspace(-1.12, 1.10, nx), np.linspace(-.56, .56, nz), indexing="ij"); H_ = np.zeros_like(X_)
    def blob(cx, cz, rx, rz, h): q = 1 - ((X_ - cx) / rx) ** 2 - ((Z_ - cz) / rz) ** 2; H_[:] = np.maximum(H_, h * np.sqrt(np.clip(q, 0, 1)))
    k = length / 1.74; blob(.74 * k, .02, .15, .10, .23); blob(.40 * k, 0, .30, .22, .23); blob(.10 * k, 0, .30, .19, .20); blob(-.12 * k, 0, .22, .19, .17)
    for s in (-1, 1): blob(-.45 * k, s * .10, .42, .085, .13); blob(-.80 * k, s * .11, .14, .06, .21); blob(.18 * k, s * .27, .40, .06, .10)
    C = H_.copy()
    for _ in range(170): A = (np.pad(C, 1, mode="edge")[2:, 1:-1] + np.pad(C, 1, mode="edge")[:-2, 1:-1] + np.pad(C, 1, mode="edge")[1:-1, 2:] + np.pad(C, 1, mode="edge")[1:-1, :-2]) / 4 - .0011; C = np.maximum(np.maximum(H_, A), 0)
    # nếp vải: toả từ người ra mép khăn
    far = np.clip(1 - C / .12, 0, 1); an = np.arctan2(Z_, X_ * .5); C = C + .006 + far * (.012 * np.abs(np.sin(an * 11 + X_ * 5)) + .010 * np.abs(np.sin(X_ * 13 + Z_ * 6 + 1))) + .006 * np.sin(X_ * 21 + Z_ * 9) * np.clip(C / .1, 0, 1); edge = 1 - .045 * np.sin(X_ * 7 + 1) * (np.abs(Z_) / .56) ** 2; Zz = Z_ * edge + .02 * np.sin(X_ * 5); Xx = X_ * (1 - .03 * np.sin(Z_ * 9) * (np.abs(X_) / 1.1) ** 2)
    G = np.stack((Xx, C, Zz), -1); n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); n /= np.linalg.norm(n, axis=2, keepdims=True); q = lambda i, j: i * nz + j
    add("bedding", f, G, n, np.stack((X_ * 2.2, Z_ * 2.2), -1), [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(nx - 1) for j in range(nz - 1)])


def books(f, L):
    for x, z, ry, s, m, open_ in L:
        g = f.at(x, 0, z, ry=ry)
        if open_:
            for k in (-1, 1): q = g.at(0, .004, 0, rz=k * 7); box(q, (0 if k > 0 else -.13, 0, -.1), (.13 if k > 0 else 0, .016, .1), "bedding", .004); box(q, (0 if k > 0 else -.137, -.004, -.106), (.137 if k > 0 else 0, .001, .106), m, .002)
        else: box(g, (-.075 * s, 0, -.11 * s), (.075 * s, .035 * s, .11 * s), m, .004); box(g, (-.07 * s, .004, -.112 * s), (.077 * s, .031 * s, .106 * s), "bedding", .003)


def heap(f):
    """Đồ đạc đổ dồn về phía +z (cửa sổ hở), như bị kéo cùng một lúc. Gốc ở sàn, giữa đống đồ."""
    y = f.o[1]; top = [(.27, 0), (.285, .035), (.09, .09), (.055, .18), (.08, .33), (.06, .5), (.10, .655), (.60, .69), (.622, .715), (.60, .74), (1e-4, .74)]
    t = lay(f.at(-.10, 0, -.10, ry=8, rx=60.7), y, ringpts(.622, .715) + ringpts(.285, .035)); lathe(t, top, "wood", 36)
    a = lay(f.at(.92, 0, -.28, ry=192, rx=-84), y, corners((-.43, 0, -.42), (.43, 1.18, .4))); armchair(a, "velvet")
    c = lay(f.at(-.98, 0, .12, ry=164, rx=-83), y, corners((-.235, 0, -.24), (.235, 1.04, .23))); chair(c)
    c = lay(f.at(.30, 0, .92, ry=70, rz=88), y, corners((-.235, 0, -.24), (.235, 1.04, .23))); chair(c)
    # đèn sứ lớn: chụp đèn lăn, thân vỡ
    g = lay(f.at(-.62, 0, .86, ry=25, rx=78), y, ringpts(.20, 0) + ringpts(.125, .24)); lathe(g, [(.20, 0), (.205, .004), (.13, .236), (.125, .24)], "shade", 28); lathe(g, [(.12, .238), (.197, .003)], "shade", 28)
    g = lay(f.at(-.98, 0, .82, ry=60, rx=82), y, ringpts(.11, .1)); sherd(g, [(.07, 0), (.075, .02), (.05, .05), (.10, .13), (.115, .20), (.10, .26)], "dial", 20, 250); shards(f.at(-.85, 0, .75), "dial", 16, .32, .26, .05)
    # bình sứ Nhật lớn: vỡ làm hai mảnh to và nhiều mảnh nhỏ
    pv = [(.11, 0), (.12, .02), (.17, .16), (.20, .30), (.18, .42), (.11, .50), (.10, .54), (.14, .58)]; g = lay(f.at(-.42, 0, .42, ry=-35, rx=86), y, ringpts(.20, .30)); sherd(g, pv, "silk_blue", -10, 205, 16); g = lay(f.at(.02, 0, .62, ry=130, rx=95), y, ringpts(.19, .28)); sherd(g, pv[1:5], "silk_blue", 30, 130, 8); shards(f.at(-.2, 0, .6), "silk_blue", 20, .42, .32, .055); shards(f.at(-.1, 0, .5), "dial", 7, .3, .25, .05)
    # bình rượu, hai ly, chặn giấy, tượng đồng
    g = lay(f.at(.42, 0, .42, ry=-60, rx=88), y, ringpts(.07, .08)); sherd(g, [(.05, 0), (.07, .02), (.072, .11), (.03, .18), (.022, .21)], "silk_gold", 0, 262, 14); shards(f.at(.45, 0, .5), "statue", 14, .22, .2, .03); ball(f.at(.62, .036, .30), .036, "statue", 16)
    g = lay(f.at(.10, 0, 1.18, ry=40, rx=86), y, ringpts(.06, 0) + ringpts(.05, .2)); lathe(g, [(.062, 0), (.062, .03), (.03, .045), (.034, .10), (.052, .16), (.05, .21), (.024, .245), (.03, .27), (.028, .30), (1e-4, .325)], "brass", 18)
    books(f, ((-.30, .98, 20, 1, "leather", 0), (-.10, .78, 75, .9, "velvet", 1), (.52, .74, -40, 1, "carpet", 0), (.76, .52, 15, .85, "leather", 1), (-.72, .38, 110, 1.05, "carpet", 0), (.18, .30, -15, .95, "leather", 0), (-1.22, .58, 50, .9, "velvet", 0)))
    solid(f, (-1.15, 0, -.55), (1.4, .75, 1.05))


def open_safe(f):
    """Két sắt mở toang, bên trong trống không."""
    for a, b in (((-.3, .04, -.28), (-.255, .92, .28)), ((.255, .04, -.28), (.3, .92, .28)), ((-.3, .04, -.28), (.3, .10, .28)), ((-.3, .87, -.28), (.3, .92, .28)), ((-.3, .04, -.28), (.3, .92, -.23))): box(f, a, b, "iron", .008)
    box(f, (-.255, .46, -.23), (.255, .475, .20), "iron", .004); [box(f, (-.32, y, -.3), (.32, y + .05, .31), "brass", .01) for y in (0, .9)]; solid(f, (-.3, 0, -.28), (.3, .95, .3))
    d = f.at(-.262, 0, .285, ry=-112); box(d, (0, .1, -.02), (.51, .87, .035), "iron", .012); lathe(d.at(.32, .56, .035, rx=90), [(.062, 0), (.062, .012), (.045, .018), (.04, .04), (1e-4, .042)], "brass", 24); box(d.at(.13, .56, .05, rz=-25), (-.012, -.075, 0), (.012, .075, .022), "brass", .006); [box(d, (.47, y, -.012), (.535, y + .05, .012), "brass", .005) for y in (.25, .5, .72)]
    [cyl(f.at(-.262, y, .29), .014, 0, .1, "brass", 8) for y in (.2, .68)]


def splinters(f, n, w, h):
    """Dằm gỗ và vết nứt quanh ổ khoá bị phá."""
    for _ in range(n):
        g = f.at(rng.uniform(-w, w), rng.uniform(-h, h), .001, rz=rng.normal(0, 14), rx=rng.uniform(-24, 4)); l = rng.uniform(.02, .075); b = rng.uniform(.0012, .0034); prism(g.at(rx=90), [(-b, 0), (b * .6, -l * .3), (b, l * .5), (0, l)], 0, .0022, "splinter")
    for x, y, l, a in ((0, .04, .30, 4), (-.016, -.06, .22, -6), (.012, -.02, .26, 1)): block(f.at(x, y, .0004, rz=a), (-.0014, -l / 2, 0), (.0014, l / 2, .0008), "scuff")   # vết nứt


def cord_marks(f, y):
    """Hai rãnh dây hằn trên bậu cửa sổ, chạy từ trong ra khe hở."""
    for x, a in ((-.045, 3), (.052, -4)):
        g = f.at(x, y, -.09, ry=a); block(g, (-.0032, 0, -.13), (.0032, .0011, .17), "scuff"); block(g, (-.0065, 0, -.13), (.0065, .0006, .17), "splinter")


def wash_stand(f):
    """Tủ rửa mặt mặt đá: chậu, bình nước và túi đựng bọt biển màu hồng bị cắt một góc."""
    cabinet(f, .42, .78, .46); box(f, (-.47, .775, 0), (.47, .805, .52), "marble", .008); box(f, (-.47, .80, 0), (.47, 1.0, .025), "marble", .006)
    lathe(f.at(-.10, .805, .26), [(.07, 0), (.08, .015), (.15, .06), (.19, .105), (.20, .11), (.185, .105), (.14, .06), (.06, .02), (1e-4, .018)], "dial", 28); vase(f.at(-.10, .823, .25), .62, "dial"); cloth(f.at(.40, 0, .54), -.0, .16, .30, .76, .008, 2, "bedding", None, 16, 6)
    bag = f.at(.27, .805, .27, ry=-20); sponge_bag(bag, 1.0)


def sponge_bag(f, k=1.0, mat="rubber"):
    """Túi cao su hồng, miệng dúm, một góc đáy bị cắt mất."""
    nx, ny = 26, 18; G = np.zeros((2, nx + 1, ny + 1, 3)); w, h = .085 * k, .15 * k
    for s in (0, 1):
        for i in range(nx + 1):
            for j in range(ny + 1):
                u, v = i / nx * 2 - 1, j / ny; hw = w * (1 - .55 * max(0, v - .72) / .28); x = u * hw; y = h * v; bulge = .034 * k * math.sqrt(max(0, 1 - u * u)) * math.sin(math.pi * min(1, v * 1.15 + .02)) ** .7; cut = max(0, (x - w * .30) / (w * .70)) * h * .42
                y = max(y, cut) if v < .5 else y; G[s, i, j] = (x, y, (1 if s else -1) * (bulge + .002 * k + .003 * k * math.sin(u * 14) * max(0, v - .6)))
    for s in (0, 1):
        g = G[s]; n = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1)); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; n = n if s else -n; q = lambda i, j: i * (ny + 1) + j; F = [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(nx) for j in range(ny)]; add(mat, f, g, n, g[..., :2] * 5, F if s else [c[::-1] for c in F])
    tube(f, [(-w * .5, h * .80, .012 * k), (0, h * .79, .028 * k), (w * .5, h * .80, .012 * k), (w * .62, h * .60, .02 * k), (w * .55, h * .42, .034 * k)], .0022 * k, "bedding", 6)


def stone_ball(f, r=.15, n=12):
    """Quả cầu đá: khối vuông thổi tròn, để vân đá không bị túm ở hai cực."""
    t = np.tan(np.linspace(-math.pi / 4, math.pi / 4, n + 1)); q = lambda i, j: i * (n + 1) + j
    for a, b in ((0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)):
        P = np.zeros((n + 1, n + 1, 3)); P[..., a] = b; P[..., (a + 1) % 3] = t[:, None] * b; P[..., (a + 2) % 3] = t[None, :]; N = P / np.linalg.norm(P, axis=2, keepdims=True); uv = np.dstack(np.meshgrid(t * r * 1.6 + a * .37, t * r * 1.6 + b * .21, indexing="ij")); add("stone", f, N * r + (0, r, 0), N, uv, [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(n) for j in range(n)])


def ball_stand(f): box(f, (-.17, 0, -.17), (.17, .08, .17), "marble", .012); lathe(f, [(.13, .08), (.12, .12), (.07, .15), (.075, .40), (.11, .44), (.12, .47), (.09, .475), (1e-4, .465)], "stone", 22); solid(f, (-.17, 0, -.17), (.17, .8, .17))


def balloon(f, r, mat, limp=1.0, floor=None):
    """Quả bóng bay, cuống ở gốc khung, thân dọc theo +y. floor: độ cao mặt sàn mà quả bóng nằm lên."""
    prof = [(1e-4, -.12 * r), (.10 * r, -.11 * r), (.055 * r, -.02 * r), (.07 * r, .05 * r)] + [(r * math.sin(a) * (1 - .10 * math.cos(a)), r * (1.16 - 1.12 * math.cos(a)) * limp) for a in np.linspace(.16, math.pi, 13)]
    if floor is not None: lay(f, floor, [p for x, y in prof for p in ringpts(x, y)])
    lathe(f, [(max(x, 1e-4), y) for x, y in prof], mat, 22)


def balloon_box(f):
    """Hộp đồ trang trí Giáng sinh: quả châu, pháo giấy, người tuyết và ba quả bóng bay đã thổi."""
    for a, b in (((-.20, 0, -.14), (.20, .012, .14)), ((-.20, 0, -.14), (-.19, .13, .14)), ((.19, 0, -.14), (.20, .13, .14)), ((-.20, 0, -.14), (.20, .13, -.13)), ((-.20, 0, .13), (.20, .13, .14))): box(f, a, b, "silk_gold", .003)
    for i in range(15): ball(f.at(rng.uniform(-.15, .15), .05 + .055 * rng.random(), rng.uniform(-.10, .10)), rng.uniform(.026, .036), ("bauble", "brass", "bauble_blue", "gilt")[i % 4], 12)
    for x, z, ry in ((-.08, .02, 25), (.07, -.04, -35)): c = f.at(x, .135, z, ry=ry, rz=90); cyl(c, .017, -.055, .055, "velvet", 10); [cyl(c, .021, s - .014, s + .014, "brass", 10) for s in (-.062, .062)]
    m = f.at(.13, .125, .05); ball(m.at(0, .03), .034, "bedding", 12); ball(m.at(0, .078), .023, "bedding", 12); cyl(m.at(0, .095), .016, 0, .024, "ebony", 10)
    balloon(f.at(-.02, .13, -.03, rx=-24, rz=16), .125, "rubber"); balloon(f.at(.34, -.795, .46, rz=-82, ry=15), .105, "bauble_blue", floor=f.o[1] - .9); balloon(f.at(-.24, -.89, .42, rx=70, ry=-30), .13, "bauble", floor=f.o[1] - .9)


def small_bed(f):
    """Giường đơn đầu cong, gốc ở giữa đầu giường, chân giường về +z."""
    box(f, (-.52, .22, 0), (.52, .36, 2.0), "wood", .02); box(f, (-.49, .34, .05), (.49, .56, 1.95), "bedding", .06); box(f, (-.515, .42, .55), (.515, .60, 1.98), "silk_gold", .05); box(f.at(0, .55, .08, rx=-16), (-.36, 0, 0), (.36, .13, .38), "bedding", .06)
    for z, h in ((0, 1.12), (1.98, .74)):
        box(f, (-.5, .3, z - .02), (.5, h - .1, z + .02), "wood", .012); mould(f.at(0, h - .1, z - .02), [(-.01, 0), (.05, .0), (.055, .03), (.02, .05), (-.01, .05)], -.52, .52, "wood")
        for x in (-.5, .5): lathe(f.at(x, 0, z), [(.028, 0), (.035, .06), (.026, .12), (.034, h - .1), (.022, h - .04), (.042, h + .03), (.03, h + .08), (1e-4, h + .1)], "wood", 12)
    solid(f, (-.54, 0, -.03), (.54, .62, 2.02))


def dressing_table(f):
    """Bàn trang điểm có gương bầu dục, lưng áp tường."""
    rect_table(f.at(0, 0, .28), .55, .26, .74); g = f.at(0, .74, .10); [lathe(g.at(x), [(.02, 0), (.026, .03), (.014, .08), (.016, .62), (.028, .66), (1e-4, .70)], "wood", 10) for x in (-.36, .36)]; m = g.at(0, .42, .02, rx=-6)
    out = [(.29 * math.cos(a), .36 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]; tube(m, [(x, y, 0) for x, y in out + out[:2]], .018, "gilt", 8); add("mirror", m, [(0, 0, .002)] + [(x, y, .002) for x, y in out], [(0, 0, 1)] * 41, [(.5, .5)] + [(.5 + x, .5 + y) for x, y in out], [(0, i + 1, (i + 1) % 40 + 1) for i in range(40)])
    lathe(f.at(-.32, .74, .30), [(.03, 0), (.035, .01), (.035, .06), (.012, .075), (.014, .10), (1e-4, .11)], "silk_gold", 14); lathe(f.at(-.22, .74, .22), [(.045, 0), (.05, .02), (.045, .04), (1e-4, .045)], "silk_blue", 16); box(f.at(.18, .74, .34, ry=25), (-.03, 0, -.09), (.03, .02, .09), "brass", .008)


def wardrobe(f, w=.62, h=2.05):
    box(f, (-w, .1, 0), (w, h, .55), "wood", .02); box(f, (-w - .04, h, 0), (w + .04, h + .09, .6), "wood", .025); box(f, (-w - .03, 0, 0), (w + .03, .12, .58), "wood", .015); solid(f, (-w, 0, 0), (w, h, .58))
    for s in (-1, 1): a, b = sorted((s * .015, s * (w - .05))); box(f, (a, .2, .54), (b, h - .08, .575), "wood", .012); box(f, (a + .09, .32, .565), (b - .09, 1.0, .59), "wood", .02); box(f, (a + .09, 1.12, .565), (b - .09, h - .2, .59), "wood", .02); knob(f.at(s * .06, 1.06, .575))


def suitcase(f):
    box(f, (-.30, 0, -.20), (.30, .19, .20), "leather", .025); box(f, (-.305, .088, -.205), (.305, .102, .205), "brass", .003); [box(f, (x - .03, .06, .195), (x + .03, .13, .212), "brass", .004) for x in (-.18, .18)]; tube(f, [(-.07, .10, .20), (-.06, .13, .235), (.06, .13, .235), (.07, .10, .20)], .010, "leather", 8)


def drawn_curtains(f, w, y0, y1, mat):
    """Rèm kéo kín, che hết cửa sổ."""
    cyl(f.at(-w - .1, y1 + .03, .12, rz=-90), .02, 0, 2 * w + .2, "brass"); [ball(f.at(s * (w + .12), y1 + .03, .12), .04, "brass") for s in (-1, 1)]; cloth(f.at(0, 0, .12), -w, .03, y0, y1, .05, 7, mat, None, 80, 6); cloth(f.at(0, 0, .13), -.03, w, y0, y1, .05, 7, mat, None, 80, 6)


def probes(points):
    """Điểm đo sáng cho nhân vật: mỗi điểm là một khối nhỏ sáu mặt, nướng cùng căn nhà."""
    keep = kit.ZONE, kit.XF; zone("probe"); r = .012
    for p in points:
        P, NN, F = [], [], []
        for k in range(6):
            ax, s = k // 2, 1 - 2 * (k % 2); n = np.zeros(3); n[ax] = s; u = np.roll(n, 1); v = np.cross(n, u); c = len(P); P += [n * r + (u * a + v * b) * r for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; NN += [n] * 4; F.append((c, c + 1, c + 2, c + 3))
        add("probe", Fr(p), P, NN, np.zeros((24, 2)), F)
    kit.ZONE, kit.XF = keep
