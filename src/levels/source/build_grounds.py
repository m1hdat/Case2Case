"""Dựng cảnh ngoài trời của Gorston Hall và nướng ánh trăng: mặt sau nhà, sân hiên, vườn, hồ nước, rừng, núi, sân trước.
Nhà và vườn theo tiểu thuyết (CASE-01.md mục 2); nhà nằm trên núi, rừng bao quanh là [GAME].
Chạy: python build_grounds.py <thư mục src/levels> [số mẫu tia]. Cần ảnh từ make_grounds_textures.py và make_foliage.py."""
import json
import manor_kit
from manor_kit import *
from manor_bake import bake_zones, PROXY
import paving
import trees

rng = np.random.default_rng(1224)
TILE.update(masonry=2.7, slate=2.4, flagstone=3.2, yew=1.1, stone=1.6, sand=1.0)
COL.update(masonry=(.2, .08, .055), slate=(.07, .08, .09), flagstone=(.27, .25, .21), yew=(.025, .045, .02), ground=(.07, .08, .045), palette=(.3, .27, .2), pond_bed=(.03, .04, .035), curtain=(.3, .22, .14))
PALETTE.update({n: i for i, n in enumerate(("sand", "snow", "ice", "tin", "pink", "sea", "clay", "black", "white", "red", "soil", "yellow", "cactus", "moss", "rock", "mirror"))})
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))

# ---------- kích thước chung
FZ, FX0, FX1 = -15.72, -13.72, 18.2        # mặt gạch phía sau và hai đầu nhà
TY, TZ, TX0, TX1 = -.02, -22.4, -16.8, 18.4   # sân hiên: cao độ, mép ngoài, hai đầu
SX_, SW = .7, 1.7                          # tâm và nửa rộng bậc xuống vườn, thẳng cửa sổ lớn phòng khách
LAWN, LOW = -.78, -1.08                    # cao độ bãi cỏ trên và quanh hồ
PX, PZ, PA, PB = .7, -37.5, 6.4, 4.4       # hồ nước: tâm, hai bán trục
WATER = LOW - .1
YARD = -.36                                # sân trước
EDGE_W, EDGE_E, EDGE_N = -17.4, 19.0, -49.6   # ranh giới đi lại trong vườn
TO_MOON = norm(-np.array(MOON))


def rough(x, z): return np.sin(x * .31 + 1.3) * np.cos(z * .27) + .5 * np.sin(x * .73 + z * .6) + .25 * np.sin(x * 1.7 - z * 1.3)


def ground_y(x, z):
    """Độ cao mặt đất: vườn phẳng, sau vườn dốc xuống thung lũng, trước nhà dốc lên núi."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    side = np.maximum(np.maximum(EDGE_W - x, x - EDGE_E), 0); down = np.maximum(EDGE_N - 1 - z, 0)
    rear = LAWN + (LOW - LAWN) * smooth(23.5, 32, -z) + .09 * side * smooth(0, 5, side) + .4 * rough(x, z) * smooth(1, 9, side + down) - .3 * down - .0035 * down ** 2
    d = np.maximum(np.maximum(z - 27, np.abs(x) - 25), 0); front = YARD + .12 * d + .0012 * d ** 2 + .45 * rough(x, z) * smooth(2, 10, d)
    w = smooth(-17, -7, z); return rear * (1 - w) + front * w


def moonlit(P):
    """1 khi trăng chiếu tới, 0 khi bị nhà che (mép mềm nhờ lấy vài tia)."""
    P = np.asarray(P, float); hit = np.zeros(len(P))
    for j in range(5):
        d = norm(TO_MOON + np.array(((j - 2) * .02, (j % 2) * .02, 0))); s = np.zeros(len(P), bool)
        for a, b in (((FX0, -2, FZ), (FX1, 8.4, 8.3)), ((FX0 + 1.5, 8.4, FZ + 1.8), (FX1 - 1.5, 10.4, 6)), ((FX0 + 3.5, 10.4, FZ + 4), (FX1 - 3.5, 12.4, 4))):
            t0, t1 = (np.array(a) - P) / d, (np.array(b) - P) / d; n, f = np.minimum(t0, t1).max(1), np.maximum(t0, t1).min(1); s |= (f > np.maximum(n, .02))
        hit += s
    return 1 - hit / 5


def pond_d(x, z):
    """Khoảng cách gần đúng tới mép hồ, âm khi ở trong hồ."""
    r = np.hypot((x - PX) / PA, (z - PZ) / PB); return (r - 1) * np.hypot(x - PX, z - PZ) / np.maximum(r, .05)


# ---------- dụng cụ ngoài trời
def grid(f, G, mat, uv, flip=False):
    """Lưới cong từ mảng (m, n, 3); pháp tuyến tính từ độ dốc."""
    G = np.asarray(G, float); n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; m, k = G.shape[:2]
    if flip: n = -n
    F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1)[::-1 if flip else 1] for i in range(m - 1) for j in range(k - 1)]; add(mat, f, G, n, uv, F)


def hedge(x0, z0, x1, z1, w=.9, h=2.3, solid_h=3.0):
    """Giậu thuỷ tùng cắt phẳng, mặt hơi gồ ghề như cắt tay."""
    L = math.hypot(x1 - x0, z1 - z0); d = np.array((x1 - x0, 0, z1 - z0)) / L; s = np.array((-d[2], 0, d[0])); q = w / 2; r = .14; C = [(-q * 1.06, -.12), (-q * 1.05, h * .25), (-q * 1.02, h * .5), (-q, h * .75), (-q, h - r), (-q + r * .35, h - r * .3), (-q + r, h), (0, h + .02), (q - r, h), (q - r * .35, h - r * .3), (q, h - r), (q, h * .75), (q * 1.02, h * .5), (q * 1.05, h * .25), (q * 1.06, -.12)]; n = max(3, int(L / .32)); G = np.zeros((n + 1, len(C), 3)); UV = np.zeros((n + 1, len(C), 2)); per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    for i in range(n + 1):
        u = L * i / n; p = np.array((x0, 0, z0)) + d * u; y = float(ground_y(p[0], p[2])) if p[2] < TZ else TY
        for j, (a, b) in enumerate(C): b_ = b if j not in (0, len(C) - 1) else b - .2; k = .035 * math.sin(u * 2.3 + j) + rng.normal(0, .016); G[i, j] = p + s * (a + k * np.sign(a)) + (0, y + b_ + (.02 * math.sin(u * 1.7) if b > h * .9 else 0) + rng.normal(0, .008), 0); UV[i, j] = (u / TILE["yew"], per[j] / TILE["yew"])
    grid(W0, G, "yew", UV, flip=True)
    for i, u in ((0, 0), (n, L)): c = G[i].mean(0); k = len(C); add("yew", W0, np.vstack([G[i], [c]]), np.tile(d * (1 if i else -1), (k + 1, 1)), np.vstack([UV[i], UV[i].mean(0)]), [((j, j + 1, k) if i else (j + 1, j, k)) for j in range(k - 1)])
    a = math.degrees(math.atan2(-d[2], d[0])); f = W0.at((x0 + x1) / 2, TY - 1.3, (z0 + z1) / 2, ry=a); solid(f, (-L / 2, 0, -q), (L / 2, solid_h + 1.3, q))


def topiary(x, z, prof, seg=26):
    """Thuỷ tùng tỉa tròn xoay. prof: (bán kính, cao)."""
    y0 = float(ground_y(x, z)); pr = np.array(prof, float); t = np.linspace(0, len(pr) - 1, 20); R = np.interp(t, range(len(pr)), pr[:, 0]); H_ = np.interp(t, range(len(pr)), pr[:, 1]); G = np.zeros((20, seg + 1, 3)); UV = np.zeros((20, seg + 1, 2)); jit = rng.normal(0, .014, (20, seg + 1)); jit[:, -1] = jit[:, 0]
    for i in range(20):
        for k in range(seg + 1): a = 2 * math.pi * k / seg; r = R[i] * (1 + jit[i, k] * 2) if R[i] > .02 else R[i]; G[i, k] = (x + r * math.cos(a), y0 + H_[i] + jit[i, k], z - r * math.sin(a)); UV[i, k] = (a * max(pr[:, 0]) / 1.1, H_[i] / 1.1)
    grid(W0, G, "yew", UV, flip=True); r = max(pr[:, 0]); solid(W0, (x - r * .7, y0 - .5, z - r * .7), (x + r * .7, y0 + 2.4, z + r * .7))


glows = []   # đèn lồng: quầng sáng lớn


def lantern(f, power=30, k=1.0):
    """Đèn lồng sắt có nến, đặt trên trụ hoặc giá."""
    q = .13 * k; box(f, (-q * 1.15, 0, -q * 1.15), (q * 1.15, .04 * k, q * 1.15), "iron", .008); box(f, (-q * 1.1, .4 * k, -q * 1.1), (q * 1.1, .43 * k, q * 1.1), "iron", .008)
    for a in (-1, 1):
        for b in (-1, 1): box(f.at(a * q * .95, .04 * k, b * q * .95, rx=-b * 2, rz=a * 2), (-.009, 0, -.009), (.009, .37 * k, .009), "iron", .003, 1)
    lathe(f.at(0, .43 * k), [(q * 1.5, 0), (q * 1.1, .05 * k), (q * .5, .13 * k), (q * .42, .17 * k), (q * .5, .19 * k), (.012, .23 * k), (.02, .26 * k), (1e-4, .28 * k)], "iron", 12); candle(f.at(0, .06 * k), .13 * k, .02, power); glows.append((manor_kit.ZONE, XF.p(f.p((0, .24 * k, 0)))))




def urn(f, k=1.0, plant=True):
    lathe(f, [(a * k, b * k) for a, b in ((.17, 0), (.18, .04), (.09, .08), (.07, .15), (.12, .2), (.25, .3), (.3, .45), (.28, .52), (.36, .58), (.36, .62), (.27, .6), (1e-4, .55))], "stone", 20)
    if plant: ball(f.at(0, .66 * k), .27 * k, "yew", 14, .8)


def pier(f, h, w=.24, cap=True):
    box(f, (-w - .05, 0, -w - .05), (w + .05, .14, w + .05), "stone", .02); box(f, (-w, .1, -w), (w, h, w), "stone", .02)
    if cap: box(f, (-w - .06, h, -w - .06), (w + .06, h + .09, w + .06), "stone", .025); box(f, (-w + .02, h + .08, -w + .02), (w - .02, h + .15, w - .02), "stone", .02)


def balustrade(x0, x1, z, y, h=.92, ends=(True, True)):
    """Lan can đá tiện dọc trục x. Trả về x của các trụ."""
    f = W0.at(0, y, z); box(f, (x0, 0, -.15), (x1, .16, .15), "stone", .02, .6); box(f, (x0, h - .16, -.17), (x1, h, .17), "stone", .03, .6); n = max(1, round((x1 - x0) / 3.4)); solid(f, (x0, -1, -.17), (x1, 2.2, .17)); posts = [x0 + (x1 - x0) * i / n for i in range(n + 1) if (i > 0 or ends[0]) and (i < n or ends[1])]
    for x in posts: pier(f.at(x), h - .02)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n + .32, x0 + (x1 - x0) * (i + 1) / n - .32; m = round((b - a) / .27)
        for k in range(m): lathe(f.at(a + (b - a) * (k + .5) / m, .15), [(.075, 0), (.075, .05), (.04, .09), (.085, .24), (.08, .3), (.04, .47), (.06, .54), (.075, .56), (.075, .61)], "stone", 8)
    return posts


def kerb(P, w, h, mat="stone", gap=.02, y=None):
    """Hàng đá viền theo đường khép kín hoặc hở (x, z)."""
    P = np.asarray(P, float)
    for a, b in zip(P, P[1:]):
        c = (a + b) / 2; L = np.linalg.norm(b - a); yy = float(ground_y(*c)) if y is None else y; box(W0.at(c[0], yy, c[1], ry=math.degrees(math.atan2(-(b - a)[1], (b - a)[0]))), (-L / 2 + gap / 2, -.2, -w / 2), (L / 2 - gap / 2, h + rng.uniform(-.008, .008), w / 2), mat, .025, 2)


oval = lambda d, n: [(PX + (PA + d) * math.cos(a), PZ + (PB + d) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n + 1)]


def card(x, z, h, face, kind, moon, hue):
    """Cây ở xa: tấm ảnh chụp từ cây 3D, quay về phía người chơi đứng."""
    y = float(ground_y(x, z)) - .25; d = np.array((face[0] - x, 0, face[1] - z)); d /= np.linalg.norm(d); s = np.array((d[2], 0, -d[0])) * h * .2575 * (1 if rng.random() < .5 else -1); u0 = kind / 4 + .004; u1 = (kind + 1) / 4 - .004
    P = [np.array((x, y, z)) - s, np.array((x, y, z)) + s, np.array((x, y + h * 1.03, z)) + s, np.array((x, y + h * 1.03, z)) - s]; tint[0] = lambda _: np.array([(a, moon, hue, 1) for a in (.3, .3, 1, 1)]); add("forest", W0, P, [d] * 4, [(u0, 0.003), (u1, 0.003), (u1, .997), (u0, .997)], [(0, 1, 2, 3)]); tint[0] = None


def scatter(n, box_, ok, gap, tries=60):
    """Rải điểm ngẫu nhiên không quá sát nhau."""
    out = []
    for _ in range(n * tries):
        p = (rng.uniform(*box_[0]), rng.uniform(*box_[1]))
        if ok(*p) and all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > gap * gap for q in out): out.append(p)
        if len(out) >= n: break
    return out


def fir(x, z, h, seed, spread=.25, dense=1.0):
    f = W0.at(x, float(ground_y(x, z)), z, ry=seed * 47); trees.fir(f, h, seed, spread, dense, shade=moonlit); keep = manor_kit.ZONE; zone(PROXY)
    for i in range(6): t = .06 + .15 * i; lathe(f.at(0, h * t), [(h * spread * (1 - t) * .8, 0), (h * spread * (1 - t) * .35, h * .14), (1e-3, h * .2)], "yew", 9)
    zone(keep)


def old_tree(x, z, h, seed, thick=1.0, full=1.0):
    f = W0.at(x, float(ground_y(x, z)), z); trees.bare_tree(f, h, seed, shade=moonlit, thick=thick, full=full); keep = manor_kit.ZONE; zone(PROXY); trees.bare_tree(f, h, seed, twigs=False, thick=thick, full=full); zone(keep); solid(f, (-.35, -.5, -.35), (.35, 3, .35))


# ================= MẶT SAU NHÀ: nhà gạch đỏ, hai cánh đầu hồi nhô ra, gác mái, ban công đá trên cửa phòng khách
# Phía này khuất trăng, nên dáng mái in trên nền trời và những ô cửa sáng đèn là thứ nhìn rõ nhất.
zone("facade")
BK = wall_frame((FX1, 0, FZ), (0, 0, -1)); fx = lambda x: FX1 - x; EAVE = 8.3
BAY = .78                                  # cánh đầu hồi nhô ra bao nhiêu, đủ để vượt qua mép mái chính
bays = ((-12.95, -7.35), (13.0, FX1))
real = [(.7, 1.7, .4, 3.0), (-2.9, .65, .4, 3.0), (4.3, .65, .4, 3.0), (8.0, .75, .4, 3.0), (11.1, .75, .4, 3.0)]
# cửa sổ giả là phòng nhỏ có rèm và đèn; số cuối là độ sáng đèn (0: tắt đèn, dưới 5: chỉ có một ngọn nến)
fake = [(-11.6, .6, 1.0, 2.8, 26), (-8.7, .6, 1.0, 2.8, 20), (14.4, .75, .4, 3.0, 13), (16.8, .6, .4, 3.0, 9)] + [(x, .62, 4.95, 6.95, e) for x, e in ((-11.6, 0), (-8.7, 3), (-5.8, 10), (-2.9, 22), (.7, 15), (4.3, 13), (8.0, 14), (11.1, 0), (14.4, 17), (16.8, 0))]
DOOR_W, DOOR_H = .6, 2.37
BACK = -10.15                              # cửa bếp, cài then từ bên trong


def out_by(x): return BAY if any(a < x < b for a, b in bays) else 0.0


def on_wall(x): return BK.at(fx(x), 0, out_by(x))


def stone(f, a, b): block(f, np.minimum(a, b), np.maximum(a, b), "stone")   # đá xây phẳng, ít đỉnh


def reveal(g, w, y0, y1, d, mat="stone"):
    """Bốn mặt trong của lỗ cửa, từ mặt gạch vào tới kính."""
    for s in (-1, 1): box(g, (s * w, y0, -d), (s * (w + .02), y1, .0), mat, .004, .8)
    box(g, (-w, y1, -d), (w, y1 + .02, 0), mat, .004, .8); box(g, (-w, y0 - .02, -d), (w, y0, 0), mat, .004, .8)


def surround(g, w, y0, y1, sill=True):
    """Khung đá quanh cửa sổ: bệ, lanh tô có đá khoá, hai bên đá so le."""
    if sill: box(g, (-w - .16, y0 - .14, -.02), (w + .16, y0 - .004, .11), "stone", .015, .8)
    box(g, (-w - .16, y1 + .004, -.02), (w + .16, y1 + .28, .035), "stone", .012, .8); box(g, (-.12, y1 - .02, 0), (.12, y1 + .34, .07), "stone", .015); n = max(4, round((y1 - y0) / .32))
    for i in range(n):
        for s in (-1, 1): a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n; stone(g, (s * (w + .004), a + .004, -.02), (s * (w + (.24 if i % 2 else .14)), b - .004, .03))


def sash(g, w, y0, y1, z):
    """Khung kính sơn trắng, hai cánh trượt."""
    for a, c, e in (((-w, y0), (-w + .06, y1), 0), ((w - .06, y0), (w, y1), 0), ((-w, y0), (w, y0 + .08), .002), ((-w, y1 - .06), (w, y1), .002), ((-w, (y0 + y1) / 2 - .03), (w, (y0 + y1) / 2 + .03), -.002)): box(g, (a[0], a[1], z + e), (c[0], c[1], z + .05 - e), "plaster", .008, 1)
    for x in (-w / 3, w / 3): box(g, (x - .012, y0, z + .01), (x + .012, y1, z + .04), "plaster", .004, 1)
    for y in (y0 + (y1 - y0) * .25, y0 + (y1 - y0) * .75): box(g, (-w, y - .012, z + .012), (w, y + .012, z + .038), "plaster", .004, 1)


for x, w, a, b in real:
    g = BK.at(fx(x)); surround(g, w, a, b); reveal(g, w, a, b, .14); zone(PROXY); nx, ny = max(3, round(2 * w / .62)), 4
    for i in range(1, nx): q = -w + 2 * w * i / nx; block(g, (q - .02, a, -.2), (q + .02, b, -.16), "wood")
    for i in range(1, ny): q = a + (b - a) * i / ny; block(g, (-w, q - .02, -.2), (w, q + .02, -.16), "wood")
    for s in (-1, 1): block(g, tuple(sorted((s * w, s * (w - .34)))[:1]) + (a, -.62), tuple(sorted((s * w, s * (w - .34)))[1:]) + (b, -.55), "velvet")
    zone("facade")
def false_room(g, w, a, b, power, wall_mat, D=1.5, curtain="curtain"):
    """Căn phòng nhỏ sau cửa sổ giả: bốn vách, rèm, đèn bàn; có đèn thì thêm một ngọn nến Giáng sinh trên bậu."""
    pane(g, -w, w, a, b, -.2, "glass", 1); sash(g, w, a, b, -.19); ww = w + .5; y0, y1 = a - .5, b + .3
    for P0, U_, V_ in (((-ww, y0, -D), (2 * ww, 0, 0), (0, y1 - y0, 0)), ((-ww, y0, -.24), (0, 0, .24 - D), (0, y1 - y0, 0)), ((ww, y0, -D), (0, 0, D - .24), (0, y1 - y0, 0)), ((-ww, y1, -D), (2 * ww, 0, 0), (0, 0, D - .24)), ((-ww, y0, -.24), (2 * ww, 0, 0), (0, 0, .24 - D))):
        P0, U_, V_ = map(np.array, (P0, U_, V_)); t = np.linspace(0, 1, 5); G = P0 + t[:, None, None] * U_ + t[None, :, None] * V_; grid(g, G, wall_mat, np.dstack(np.meshgrid(t * 2, t * 2, indexing="ij")))
    k = .42 if power else .8
    for s in (-1, 1): q0, q1 = sorted((s * (w + .08), s * w * (1 - k))); cloth(g.at(0, 0, -.34), q0, q1, a - .1, b + .1, .035, 5, curtain, None, 26, 5)
    if power > 5: lamp(g, .2, (a + b) / 2 + .35, -.95, power); lathe(g.at(.2, (a + b) / 2 - .1, -1.1), [(.13, 0), (.14, .01), (.09, .2), (.085, .2)], "shade", 16); lamp(g, 0, (a + b) / 2, .35, power * .05)
    if power: candle(g.at(0, a + .02, -.27), .13, .013, 0 if power > 5 else power)


for x, w, a, b, power in fake: g = on_wall(x); surround(g, w, a, b); reveal(g, w, a, b, .22); false_room(g, w, a, b, power, "wall_sage" if x > 0 else "wall_gold")


def stretch(x0, x1, out_, holes, ends=(True, True)):
    """Một đoạn tường gạch từ x0 tới x1, nhô ra out_ mét: chân đá, gờ giữa hai tầng, gờ mái và đá góc. holes: lỗ cửa theo toạ độ nhà."""
    f = BK.at(0, 0, out_); u0, u1 = fx(x1), fx(x0); flat(f, u0, u1, -.3, EAVE, "masonry", [(fx(x) - w, fx(x) + w, a, b) for x, w, a, b in holes], k=.9); low = sorted((fx(x) - w - .2, fx(x) + w + .2) for x, w, a, b in holes if a < .24); u = u0
    for a, b in [*low, (u1, u1)]: box(f, (u, -.3, 0), (a, .24, .07), "stone", .02, .7) if a - u > .1 else None; u = b
    box(f, (u0, 3.78, 0), (u1, 3.98, .07), "stone", .02, .7); mould(f.at(0, EAVE), [(0, -.3), (.05, -.28), (.07, -.2), (.14, -.12), (.22, -.06), (.24, 0)], u0, u1, "stone", .8)
    for end, s, there in ((u0, 1, ends[0]), (u1, -1, ends[1])):
        for i in range(23 if there else 0): a, b = sorted((end - s * .03, end + s * (.52 if i % 2 else .34))); stone(f, (a, .24 + i * .335, -.02), (b, .57 + i * .335, .035))


openings = [(x, w, a, b) for x, w, a, b, *_ in real + fake] + [(-5.8, DOOR_W, TY, DOOR_H), (BACK, .46, TY, 2.12)]
within = lambda x0, x1: [h for h in openings if x0 < h[0] < x1]
stretch(FX0, bays[0][0], 0, [], (False, True)); stretch(bays[0][1], bays[1][0], 0, within(bays[0][1], bays[1][0]), (False, False)); [stretch(*b, BAY, within(*b)) for b in bays]
for x in (FX0,): [stone(BK, (fx(x) - (.52 if i % 2 else .34), .24 + i * .335, -.02), (fx(x) + .03, .57 + i * .335, .035)) for i in range(23)]


def slope_wall(f, P, mat, k=.8):
    """Mặt phẳng nhiều cạnh lồi dùng lightmap, P là các đỉnh (x, y) ngược chiều kim đồng hồ trong hệ trục f."""
    P = np.asarray(P, float); lo = P.min(0); size = P.max(0) - lo; isl = len(islands); islands.append((size[0], size[1], k)); T_ = TILE[mat]
    for i in range(1, len(P) - 1, 2): q = [P[0], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]]; quads.append((mat, [XF.p(f.p((*c, 0))) for c in q], XF.n(f.n((0, 0, 1))), [tuple(c / T_) for c in q], isl, [tuple(c - lo) for c in q], manor_kit.ZONE))


def roof(A, B, C, D, m, n, mat="slate"):
    """Mái: AB là mép dưới, DC là nóc."""
    A, B, C, D = (np.array(v, float) for v in (A, B, C, D)); u, v = np.linspace(0, 1, m + 1), np.linspace(0, 1, n + 1); G = np.zeros((m + 1, n + 1, 3)); UV = np.zeros((m + 1, n + 1, 2)); ax = norm(B - A); up_ = (C + D - A - B) / 2; S_ = np.linalg.norm(up_ - ax * (up_ @ ax))
    for i in range(m + 1):
        for j in range(n + 1): p = A + (B - A) * u[i]; q = D + (C - D) * u[i]; G[i, j] = p + (q - p) * v[j]; UV[i, j] = ((G[i, j] - A) @ ax / TILE["slate"], -v[j] * S_ / TILE["slate"])
    grid(W0, G, mat, UV, flip=False)


OV, RY, RZ = .6, 12.7, -9.4; e0, e1, r0, r1 = FX0 - OV, FX1 + OV, FX0 + 5.6, FX1 - 5.6; ez, ey = FZ - OV, EAVE + .06; slope = math.hypot(RY - ey, RZ - ez)
roof_z = lambda y: ez + (RZ - ez) * (y - ey) / (RY - ey)      # mái chính ở độ cao y nằm ở z nào


def gabled(x0, x1, rise=3.5, power=0):
    """Cánh nhà có đầu hồi dốc: hai vách bên, tường tam giác viền đá, cửa gác mái, quả cầu đá trên đỉnh, mái hai dốc cắm vào mái chính."""
    c, hw, z = (x0 + x1) / 2, (x1 - x0) / 2, FZ - BAY; g = BK.at(fx(c), 0, BAY); top = EAVE + rise; al = math.atan2(rise, hw); wy0, wy1, wh = EAVE + .62, EAVE + 1.72, .36
    for x, n in ((x0, -1), (x1, 1)):
        side = wall_frame((x, 0, z if n < 0 else FZ), (n, 0, 0)); corner = 0 if n < 0 else BAY; flat(side, 0, BAY, -.6, EAVE, "masonry", k=.6); box(side, (0, 3.78, 0), (BAY, 3.98, .07), "stone", .02)
        for i in range(23): a, b = sorted((corner, corner - n * (.34 if i % 2 else .22))); stone(side, (a, .24 + i * .335, -.02), (b, .57 + i * .335, .035))
    edge = lambda y: hw * (top - y) / rise      # nửa bề ngang tường tam giác ở độ cao y
    slope_wall(g, [(-hw, EAVE), (hw, EAVE), (edge(wy0), wy0), (-edge(wy0), wy0)], "masonry"); slope_wall(g, [(-edge(wy1), wy1), (edge(wy1), wy1), (0, top)], "masonry")
    slope_wall(g, [(-edge(wy0), wy0), (-wh, wy0), (-wh, wy1), (-edge(wy1), wy1)], "masonry"); slope_wall(g, [(wh, wy0), (edge(wy0), wy0), (edge(wy1), wy1), (wh, wy1)], "masonry")
    surround(g, wh, wy0, wy1); reveal(g, wh, wy0, wy1, .22); false_room(g, wh, wy0, wy1, power, "plaster", 1.0)
    for s in (-1, 1):      # diềm đá chạy dọc hai mép dốc, chân diềm kê trên đá đỡ
        q = Fr(g.p((s * (hw + .06), EAVE - .02, 0)), g.R @ np.column_stack([(-s * math.cos(al), math.sin(al), 0), (s * math.sin(al), math.cos(al), 0), (0, 0, -s)])); a, b = sorted((-s * .10, s * .34)); box(q, (-.1, -.02, a), (math.hypot(hw, rise) + .09, .17, b), "stone", .02, .7); box(g, (s * hw - .2, EAVE - .22, -.2), (s * hw + .2, EAVE + .12, .16), "stone", .03)
    f = g.at(0, top + .06, -.1); box(f, (-.17, -.12, -.17), (.17, .2, .17), "stone", .02); lathe(f.at(0, .2), [(.13, 0), (.14, .04), (.07, .08), (.06, .16)], "stone", 14); ball(f.at(0, .50), .17, "stone", 16); lathe(f.at(0, .64), [(.05, 0), (.03, .05), (.012, .26), (1e-4, .28)], "stone", 10)
    ry, zf, zb = top - .16, z + .16, roof_z(top - .16) + .25; ye = EAVE - .10; w_ = hw + .02
    roof((c - w_, ye, zf), (c - w_, ye, roof_z(ye) + .4), (c, ry, zb), (c, ry, zf), 10, 5); roof((c + w_, ye, roof_z(ye) + .4), (c + w_, ye, zf), (c, ry, zf), (c, ry, zb), 10, 5); tube(W0, [(c, ry + .03, zf), (c, ry + .03, zb)], .09, "slate", 7)
    solid(W0, (x0 - .02, -1, z - .02), (x1 + .02, 4, FZ + .1))


gabled(*bays[0], 3.55, 7); gabled(*bays[1], 3.4, 0)


def dormer(x, power=0):
    """Cửa sổ gác mái có mái dốc nhỏ, phòng của người hầu."""
    y0, zf = 9.15, roof_z(9.15) - .05; g = wall_frame((x, y0, zf), (0, 0, -1)); w, h, k = .66, 1.32, .34
    for s in (-1, 1): a, b = sorted((s * k, s * w)); box(g, (a, -.3, -.1), (b, h, .0), "plaster", .01); box(g, (s * w - .05, -.3, -2.6), (s * w + .05, h, -.02), "slate", .01, .8)
    box(g, (-k, -.3, -.1), (k, .22, .0), "plaster", .01); box(g, (-k, 1.12, -.1), (k, h, .0), "plaster", .01); box(g, (-k - .08, .16, -.02), (k + .08, .24, .09), "stone", .012); false_room(g.at(0, 0, .1), k, .24, 1.12, power, "plaster", 1.1)
    for s in (-1, 1): box(g, (s * k - .035, .22, -.02), (s * k + .035, 1.14, .03), "plaster", .008)
    ry = y0 + h + .74; zb = roof_z(ry) + .2; tri = [(-w - .14, h - .05), (w + .14, h - .05), (0, h + .72)]; P = [(a, b, .02) for a, b in tri]; add("plaster", g, P, [(0, 0, 1)] * 3, [(a / 3, b / 3) for a, b in tri], [(0, 1, 2)])
    ye, zk = y0 + h - .08, roof_z(y0 + h - .08) + .3; W_ = w + .2; roof((x - W_, ye, zf - .16), (x - W_, ye, zk), (x, ry, zb), (x, ry, zf - .16), 5, 3); roof((x + W_, ye, zk), (x + W_, ye, zf - .16), (x, ry, zf - .16), (x, ry, zb), 5, 3); tube(W0, [(x, ry + .02, zf - .18), (x, ry + .02, zb)], .05, "slate", 6)
    for s in (-1, 1): tube(W0, [(x + s * W_, ye - .02, zf - .15), (x, ry - .03, zf - .15)], .045, "plaster", 6)


[dormer(x, e) for x, e in ((-2.5, 0), (2.8, 8), (8.1, 0))]


def balcony(x, w, y=3.66):
    """Ban công đá trên cửa lớn của phòng khách."""
    g = on_wall(x).at(0, y); box(g, (-w, 0, -.02), (w, .17, .92), "stone", .025, .6); box(g, (-w + .08, -.08, 0), (w - .08, .01, .84), "stone", .02, .6); h = .78
    for k in np.linspace(-w + .25, w - .25, 4): tube(g.at(k), [(0, -.62, .06), (0, -.52, .20), (0, -.26, .30), (0, -.10, .52), (0, -.06, .74)], [.09, .10, .09, .085, .075], "stone", 9, True)
    for a, b in (((-w, .81), (w, .92)),): box(g, (a[0], .17, a[1] - .06), (b[0], .27, b[1] + .0), "stone", .015, .6); box(g, (a[0], h, a[1] - .06), (b[0], h + .11, b[1] + .03), "stone", .02, .6)
    for s in (-1, 1): box(g, (s * w - s * .16, .17, 0), (s * w, .27, .84), "stone", .015); box(g, (s * w - s * .18, h, 0), (s * w + s * .02, h + .11, .84), "stone", .02); [box(g, (s * w - s * .22, .17, z_), (s * w + s * .02, h + .16, z_ + .22), "stone", .02) for z_ in (.72, .0)]; [lathe(g.at(s * (w - .09), .27, z_), [(.05, 0), (.03, .06), (.06, .18), (.03, .36), (.05, .51)], "stone", 8) for z_ in (.34, .55)]
    for k in np.linspace(-w + .38, w - .38, round((2 * w - .7) / .24) + 1): lathe(g.at(k, .27, .83), [(.055, 0), (.032, .06), (.066, .18), (.032, .36), (.055, .51)], "stone", 8)
    garland(g, -w + .1, w - .1, h - .02, .99, 6)


balcony(.7, 2.35)


def ivy(x, w, h, seed, lean=0.0):
    """Dây thường xuân bò từ chân tường lên: mảng lá dày ở gốc, thưa và loe thành từng nhánh ở trên."""
    r_ = np.random.default_rng(seed); K = r_.uniform(1.2, 4.6, (7, 2)); ph = r_.uniform(0, 6.3, 7); u = np.linspace(-w, w, max(12, int(w * 24))); v = np.linspace(-.1, h, int(h * 11)); U_, V_ = np.meshgrid(u, v, indexing="ij"); wave_ = sum(np.sin(a * U_ + b * V_ + p) for (a, b), p in zip(K, ph)) / 3.2; fine = r_.normal(0, .16, U_.shape)
    body = 1.15 - np.abs(U_ - lean * (np.clip(V_, 0, h) / h) ** 1.4 * w) / (w * (1 - .45 * V_ / h)) - (np.clip(V_, 0, h) / h) ** 2.2 * .9 + .62 * wave_ + fine; m = np.clip(body, 0, 1) ** .55; Z = -.035 + m * (.12 + .07 * np.sin(5 * U_ + 7 * V_ + ph[0])) + .02 * r_.random(U_.shape); G = np.dstack([U_, V_, Z]); g = on_wall(x); n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; c = len(v)
    F = [(i * c + j, (i + 1) * c + j, (i + 1) * c + j + 1, i * c + j + 1) for i in range(len(u) - 1) for j in range(c - 1) if m[i:i + 2, j:j + 2].max() > .02]; add("yew", g, G, n, G[..., :2] / TILE["yew"], F)


for x, w, h, s_, l_ in ((-13.33, .36, 7.2, 3, 0), (-12.35, .42, 5.4, 5, .5), (-3.95, .30, 6.6, 8, -.3), (2.95, .28, 4.9, 13, .4), (6.2, .55, 7.4, 21, .2), (12.55, .42, 7.0, 34, -.4), (15.55, .42, 3.6, 55, 0), (17.85, .30, 6.2, 60, -.6)): ivy(x, w, h, s_, l_)
g = on_wall(BACK); surround(g, .46, TY, 2.12, sill=False); reveal(g, .46, TY, 2.12, .2); [box(g, (-.46 + .184 * i + .004, 0, -.2), (-.46 + .184 * (i + 1) - .004, 2.12, -.15), "wood", .006) for i in range(5)]; [box(g, (-.44, y, -.152), (.40, y + .07, -.135), "iron", .006) for y in (.35, 1.65)]; ring(g.at(.34, 1.02, -.13, rx=90), .05, .009, "iron", 16, 6); box(g, (-.72, -.2, 0), (.72, .0, .42), "stone", .03, .6)      # cửa bếp, then cài phía trong
for s in (-1, 1): q = on_wall(.7).at(s * 2.62, 0, 0); tube(q, [(0, 2.35, 0), (0, 2.33, .16), (0, 2.45, .25), (0, 2.57, .26)], .014, "iron", 7); lantern(q.at(0, 2.55, .26), 30, .8)
zone("garden")      # khung đá cửa vườn thuộc về vườn để đứng trong hành lang nhìn ra vẫn thấy
g = BK.at(fx(-5.8)); reveal(g, DOOR_W, TY, DOOR_H, .27); box(g, (-DOOR_W, -.2, -.42), (DOOR_W, -.001, .02), "stone", .01, .4)
for s in (-1, 1): box(g, (s * .577, 0, -.265), (s * .61, DOOR_H, -.112), "wood", .004)
box(g, (-.6, 2.345, -.265), (.6, DOOR_H + .01, -.112), "wood", .004)
surround(g, DOOR_W, TY, DOOR_H, sill=False); box(g, (-1.15, -.2, 0), (1.15, .0, .55), "stone", .03, .6); mould(g.at(0, DOOR_H + .3), [(0, 0), (.1, .02), (.16, .08), (.3, .12), (.32, .18), (0, .26)], -1.25, 1.25, "stone")
zone("facade")
for s in (-1, 1): box(g, (s * 1.12 - .06, DOOR_H - .12, 0), (s * 1.12 + .06, DOOR_H + .32, .22), "stone", .03); q = g.at(s * 1.24, 2.0, .26); tube(g.at(s * 1.24, 0, 0), [(0, 1.8, 0), (0, 1.78, .16), (0, 1.9, .25), (0, 2.02, .26)], .014, "iron", 7); lantern(q, 34, .8)
# hai đầu hồi và mái đá đen, máng nước, ống khói
for f, L in ((wall_frame((FX0, 0, FZ), (-1, 0, 0)), 9.0), (wall_frame((FX1, 0, FZ + 9), (1, 0, 0)), 9.0)): flat(f, 0, L, -.6, EAVE, "masonry", k=.3)
roof((e1, ey, ez), (e0, ey, ez), (r0, RY, RZ), (r1, RY, RZ), 40, 8); roof((e0, ey, ez), (e0, ey, -3.2), (r0, RY, RZ), (r0, RY, RZ), 10, 6); roof((e1, ey, -3.2), (e1, ey, ez), (r1, RY, RZ), (r1, RY, RZ), 10, 6)
tube(W0, [(e0, ey, ez), ((e0 + r0) / 2, (ey + RY) / 2 + .03, (ez + RZ) / 2), (r0, RY + .03, RZ), (0, RY + .05, RZ), (r1, RY + .03, RZ), ((e1 + r1) / 2, (ey + RY) / 2 + .03, (ez + RZ) / 2), (e1, ey, ez)], .1, "slate", 7)
flat(Fr((e0, EAVE + .02, ez), np.column_stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)])), 0, e1 - e0, 0, OV + .02, "plaster", k=.4); box(W0, (e0, EAVE, ez - .02), (e1, EAVE + .12, ez + .03), "wood", .01, .8); [tube(W0, [(x, EAVE + .1, ez - .08) for x in np.linspace(a, b, 8)], .075, "iron", 8) for a, b in ((e0, bays[0][0]), (bays[0][1], bays[1][0]))]
for x in (-7.05, 6.2, 12.7): tube(W0, [(x, EAVE + .05, ez - .08), (x, EAVE - .15, ez), (x, EAVE - .5, FZ - .1), (x, 4, FZ - .1), (x, TY, FZ - .1)], .05, "iron", 8)
smokes = []
for x, z, w, base, top in ((-4.6, -11.2, .85, 10.6, 14.9), (12.1, -11.4, .7, 10.3, 14.4), (-12.4, -10.9, .7, 9.6, 14.0), (5.4, -9.6, .85, 11.4, 14.9), (16.9, -11.6, .6, 9.4, 13.8)):
    f = W0.at(x, 0, z); box(f, (-w, base, -.42), (w, top, .42), "masonry", .015); box(f, (-w - .07, top - .5, -.49), (w + .07, top - .36, .49), "stone", .02); box(f, (-w - .1, top, -.52), (w + .1, top + .16, .52), "stone", .03)
    for i in range(3): lathe(f.at(-w * .62 + w * .62 * i, top + .14), [(.13, 0), (.14, .08), (.1, .14), (.11, .42), (.14, .45), (.14, .5), (.1, .5), (.09, .3)], "pal_clay", 12)
    if x > -11: smokes.append((x, top + .75, z))
# va chạm mặt sau nhà
for a, b in ((FX0 - .2, -5.8 - .6), (-5.8 + .6, FX1 + .2)): solid(W0, (a, -1, FZ - .02), (b, 4, FZ + .1))
solid(W0, (-6.5, 2.35, FZ), (-5.1, 4, FZ + .12))
# khối nhà che trăng lúc nướng
zone(PROXY)
for a, b in (((FX0, -1, 8.2), (FX1, 8.4, 8.3)), ((FX0, -1, FZ + .3), (FX0 + .1, 8.4, 8.3)), ((FX1 - .1, -1, FZ + .3), (FX1, 8.4, 8.3)), ((FX0, 8.38, FZ + .2), (FX1, 8.44, 8.3))): block(W0, a, b, "wood")
roof((e0, ey, -3.2), (e1, ey, -3.2), (r1, RY, RZ), (r0, RY, RZ), 2, 2)

# ================= SÂN HIÊN chạy suốt chiều dài nhà
zone("garden", (EDGE_W, EDGE_E, -2.2, 6, EDGE_N, FZ))
WING = .55      # sân hiên và tường chắn kéo thêm hai đầu cho chạm vào giậu
flat(up((TX0 + TX1) / 2, TY, (TZ + FZ) / 2), -(TX1 - TX0) / 2 - WING, (TX1 - TX0) / 2 + WING, -(FZ - TZ) / 2 - .15, (FZ - TZ) / 2 + .2, "flagstone"); solid(W0, (TX0 - 1, TY - 1.2, TZ - .3), (TX1 + 1, TY, FZ + .2))
posts = []
for a, b in ((TX0, SX_ - SW), (SX_ + SW, TX1)):
    a_, b_ = a - WING * (a == TX0), b + WING * (b == TX1); box(W0, (a_, LAWN - .5, TZ - .32), (b_, TY - .1, TZ - .05), "masonry", .01, .6); box(W0, (a_, TY - .12, TZ - .4), (b_, TY + .012, TZ + .16), "stone", .025, .6); posts += balustrade(a + .25, b - .25, TZ - .08, TY)
for a, b in ((TX0 - WING, TX0 + .1), (TX1 - .1, TX1 + WING)): box(W0, (a, TY, TZ - .24), (b, TY + .8, TZ + .08), "stone", .025, .6)
RISE = (TY - LAWN) / 5
for i in range(5): box(W0, (SX_ - SW - .1, TY - RISE * (i + 1) - .3, TZ - .3 - .38 * (i + 1)), (SX_ + SW + .1, TY - RISE * i - (.0 if i else .004), TZ - (.28 if i else .14) - .38 * i), "stone", .02, .5)
for s in (-1, 1):
    x = SX_ + s * (SW + .32); box(W0, (x - .245, LAWN - .3, TZ - 2.5), (x + .245, TY - .28, TZ - .4), "stone", .03, .5); solid(W0, (x - .3, LAWN - 1, TZ - 2.55), (x + .3, 1.6, TZ)); pier(W0.at(x, LAWN - .1, TZ - 2.5), 1.15, .26); lantern(W0.at(x, LAWN + 1.18, TZ - 2.5), 46, 1.15)
for x in (-13.35, -6.6, 7.5, 14.65): urn(W0.at(min(posts, key=lambda p: abs(p - x)), TY + 1.03, TZ - .08), .8)     # chậu đứng trên trụ gần nhất

# Sáu chậu đá vườn thu nhỏ của Lydia. Đi từ cửa vườn: sa mạc, vườn Ý, Bắc Cực, vườn Nhật, Biển Chết (đang làm dở); Piana ở đầu kia
SINK = .52


def sink(x, z=-20.35, ry=0):
    f = W0.at(x, TY, z, ry=ry); q = .62
    for s in (-1, 1): box(f, (s * .34 - .13, 0, -.45), (s * .34 + .13, .14, .45), "stone", .02)
    box(f, (-q + .03, .126, -q + .03), (q - .03, .3, q - .03), "stone", .02)
    for s in (-1, 1): box(f, (s * q, .12, -q), (s * (q - .1), .6, q), "stone", .025); box(f, (-q + .08, .123, s * (q - .004)), (q - .08, .597, s * (q - .1)), "stone", .025)
    solid(f, (-q, 0, -q), (q, .62, q)); return f.at(0, SINK)


def soil(f, mat, bump=.02, seed=0, high=None):
    """Mặt đất trong chậu; high(x, z) thêm đồi."""
    t = np.linspace(-.52, .52, 15); G = np.zeros((15, 15, 3))
    for i, x in enumerate(t):
        for j, z in enumerate(t): G[i, j] = (x, bump * (math.sin(x * 9 + seed) * math.cos(z * 7 + seed * 2) + .4 * math.sin(x * 21 + z * 17)) + (high(x, z) if high else 0), z)
    grid(f, G, mat, np.zeros((15, 15, 2)), flip=True)


def pebbles(f, pts, r, mat, seg=6):
    for x, z in pts: k = r * rng.uniform(.6, 1.3); ball(f.at(x, k * .35, z, ry=rng.uniform(0, 360)), k, mat, seg, rng.uniform(.55, .85))


f = sink(-3.6); soil(f, "pal_sand", .022, 1)
for x, z in ((-.3, -.22), (-.2, -.32), (-.36, -.36)):
    tube(f, [(x, 0, z), (x + .015, .1, z), (x + .04, .2, z)], [.012, .009, .008], "pal_rock", 6)
    for a in np.linspace(0, 5.4, 7): tube(f, [(x + .04, .2, z), (x + .04 + .06 * math.cos(a), .225, z + .06 * math.sin(a)), (x + .04 + .11 * math.cos(a), .185, z + .11 * math.sin(a))], [.007, .011, .002], "pal_tin", 4)
for i in range(4):
    c = f.at(-.18 + i * .16, .02, .12 + .03 * math.sin(i), ry=8); ball(c.at(0, .062), .03, "pal_clay", 8, .8); ball(c.at(0, .088), .014, "pal_clay", 6); tube(c, [(.025, .065, 0), (.045, .07, 0), (.05, .1, 0), (.068, .1, 0)], [.011, .009, .008, .007], "pal_clay", 5); [block(c, (a - .003, 0, b - .003), (a + .003, .05, b + .003), "pal_clay") for a in (-.018, .018) for b in (-.012, .012)]
for x in (-.32, .43): cone = f.at(x, .015, .16); lathe(cone, [(.022, 0), (.014, .05), (.008, .07)], "pal_white", 8); ball(cone.at(0, .08), .011, "pal_clay", 6)
for x, z, s in ((.28, -.3, .09), (.4, -.2, .07), (.18, -.38, .06)): block(f, (x - s, 0, z - s * .8), (x + s, s * 1.3, z + s * .8), "pal_clay"); block(f, (x - s * .2, 0, z + s * .8), (x + s * .2, s * .7, z + s * .82), "pal_black")

f = sink(4.6); soil(f, "pal_sand", .004)
for a in (-1, 1):
    for b in (-1, 1):
        q = f.at(a * .27, 0, b * .27)
        for s in (-1, 1): block(q, (-.19, 0, s * .17), (.19, .05, s * .19), "pal_tin"); block(q, (s * .17, 0, -.17), (s * .19, .05, .17), "pal_tin")
        for i in range(5):
            for j in range(5): ball(q.at(-.12 + i * .06, .028, -.12 + j * .06), .017, ("pal_red", "pal_yellow", "pal_white", "pal_pink")[(i + j + a + b) % 4], 6)
        lathe(q.at(.0, .0, .0), [(.02, 0), (.012, .05), (.018, .11), (1e-3, .16)], "pal_tin", 7)
lathe(f, [(.07, 0), (.07, .03), (.02, .035), (.02, .09), (.05, .11), (.05, .12), (1e-4, .11)], "pal_white", 14)

f = sink(8.2); soil(f, "pal_snow", .02, 3, lambda x, z: .1 * math.exp(-((x + .25) ** 2 + (z + .3) ** 2) / .03) + .07 * math.exp(-((x - .3) ** 2 + (z + .35) ** 2) / .02))
for i in range(11): a = rng.uniform(0, 6.28); r = rng.uniform(.05, .36); q = f.at(.05 + r * math.cos(a), .02, .15 + r * .7 * math.sin(a), ry=rng.uniform(0, 90), rx=rng.uniform(-14, 14)); s = rng.uniform(.03, .075); prism(q, [(s * math.cos(t) * rng.uniform(.7, 1.1), s * math.sin(t) * rng.uniform(.7, 1.1)) for t in np.linspace(0, 5.2, 6)], 0, s * rng.uniform(.8, 1.9), "pal_ice")
for i, (x, z, r_) in enumerate(((-.3, .1, 20), (-.24, .17, -15), (-.35, .22, 40), (-.17, .06, 10), (.36, -.08, -40), (.3, -.13, -60), (.42, .02, -90))):
    q = f.at(x, .025, z, ry=r_); lathe(q, [(.014, 0), (.024, .02), (.023, .045), (.013, .064)], "pal_black", 9); ball(q.at(0, .072), .0145, "pal_black", 8); ball(q.at(0, .034, .009), .018, "pal_white", 8, 1.35); lathe(q.at(0, .071, .012, rx=90), [(.004, 0), (.001, .014)], "pal_yellow", 5); [ball(q.at(s * .009, .002, .008), .007, "pal_yellow", 5, .4) for s in (-1, 1)]

f = sink(11.8); soil(f, "pal_moss", .014, 5, lambda x, z: .05 * math.exp(-((x + .3) ** 2 + (z + .25) ** 2) / .03))
prism(f.at(0, .012), [(.32 * math.cos(a) * (1 + .25 * math.sin(a * 2)), .05 + .2 * math.sin(a)) for a in np.linspace(0, 6.0, 20)], 0, .012, "pal_mirror"); pebbles(f, [(.36 * math.cos(a) * (1 + .25 * math.sin(a * 2)), .05 + .235 * math.sin(a)) for a in np.linspace(0, 6.1, 26)], .022, "pal_rock")
for s in (-1, 1): tube(f, [(.02 + .02 * s, .03, -.2 + .0), (.02 + .035 * s, .11, -.06), (.02 + .035 * s, .125, .05), (.02 + .035 * s, .11, .16), (.02 + .02 * s, .03, .3)], .008, "pal_red", 6)
for i in range(9): t = i / 8; block(f, (-.012, .03 + .085 * math.sin(math.pi * t), -.18 + .46 * t - .02), (.052, .038 + .085 * math.sin(math.pi * t), -.18 + .46 * t + .02), "pal_red")
for x, z, s in ((-.34, -.28, 1), (.36, -.3, .8)):
    tube(f, [(x, .02, z), (x + .03 * s, .08 * s, z), (x - .02 * s, .14 * s, z + .02), (x + .04 * s, .2 * s, z)], [.016, .012, .01, .006], "pal_clay", 6); [ball(f.at(x + a * s, b * s, z + c * s), .055 * s, "pal_tin", 8, .5) for a, b, c in ((.05, .21, 0), (-.05, .16, .04), (.09, .17, -.04), (0, .24, .02))]
q = f.at(.4, .02, .3); [block(q, (-a, y0, -a), (a, y1, a), "pal_rock") for a, y0, y1 in ((.035, 0, .02), (.012, .02, .06), (.03, .06, .09), (.045, .09, .102), (.012, .102, .125))]

f = sink(15.2); soil(f, "pal_soil", .008, 7); prism(f.at(.02, .012, -.02), [(.34 * math.cos(a) * (1 + .12 * math.sin(3 * a)), .27 * math.sin(a)) for a in np.linspace(0, 6.0, 22)], 0, .014, "pal_sea")
pebbles(f, [(.38 * math.cos(a) * (1 + .12 * math.sin(3 * a)) + rng.normal(0, .015), .31 * math.sin(a) + rng.normal(0, .015)) for a in np.linspace(0, 3.4, 60)], .012, "pal_white", 5); pebbles(f, [(.42 * math.cos(a), -.02 + .38 * math.sin(a)) for a in np.linspace(3.3, 6.2, 15)], .055, "pal_rock", 8); pebbles(f, [(.34 * math.cos(a), -.06 + .38 * math.sin(a)) for a in np.linspace(3.6, 5.9, 9)], .04, "pal_rock", 7)
for i, (x, z) in enumerate(((.05, .33), (.10, .30), (.155, .325), (.02, .29), (.085, .355), (.20, .285), (-.03, .345), (.135, .275))): ball(f.at(x, .017, z, ry=41 * i, rx=11 * i), (.013, .011, .0125, .010)[i % 4], "pal_ice", 5, .78)   # kim cương thô lẫn trong sỏi, giấu ở đây từ đêm 24/12
for x, z, h_ in ((-.4, -.12, .1), (-.35, -.18, .07), (.43, .1, .08)): lathe(f.at(x, .01, z), [(.012, 0), (.022, h_ * .4), (.02, h_ * .8), (1e-3, h_)], "pal_cactus", 8); tube(f, [(x + .015, h_ * .5, z), (x + .04, h_ * .55, z), (x + .042, h_ * .85, z)], .008, "pal_cactus", 6)
q = W0.at(16.35, TY, -20.1, ry=25)     # rổ đáy phẳng, bay và túi sỏi của Lydia
lathe(q, [(.16, 0), (.21, .1), (.22, .11), (.2, .105), (.15, .015), (1e-4, .012)], "pal_sand", 20); tube(q, [(-.2, .1, 0), (-.14, .26, 0), (0, .32, 0), (.14, .26, 0), (.2, .1, 0)], .009, "pal_sand", 6); ball(q.at(-.03, .08, .02), .1, "bedding", 12, .8); box(q.at(.08, .1, -.03, rz=30), (-.012, 0, -.012), (.012, .16, .012), "pal_clay", .004); box(q.at(.42, .012, .1, ry=40), (-.05, 0, -.03), (.05, .006, .03), "iron", .002)

f = sink(-10.4); soil(f, "pal_sea", .006, 9)
for i in range(17): a = rng.uniform(-.5, .5); d_ = rng.uniform(0, 1); s = rng.uniform(.06, .13) * (1.25 - d_ * .6); q = f.at(a, -.02, -.44 + .34 * d_, ry=rng.uniform(0, 180), rx=rng.uniform(-12, 12)); lathe(q, [(s, 0), (s * rng.uniform(.75, .95), s * .8), (s * rng.uniform(.45, .7), s * rng.uniform(1.5, 2.2)), (1e-3, s * 2.5)], "pal_pink", 7)
pebbles(f, [(rng.uniform(-.48, .48), rng.uniform(-.08, .02)) for _ in range(24)], .02, "pal_pink")

# ================= BÃI CỎ, LỐI SỎI, HỒ NƯỚC
ring_w = 2.3; path_w = 1.15


def garden_paint(x, z):
    side = np.maximum(EDGE_W + .6 - x, x - EDGE_E + .6); d = pond_d(x, z); path = np.minimum(path_w - np.abs(x - SX_), np.minimum(-23.6 - z, z - PZ))
    gravel = np.maximum(smooth(-.25, .25, path), smooth(.25, -.25, d - ring_w)); woods = np.maximum(smooth(-1.6, .4, side + .5 * rough(x * 2, z * 2)), smooth(1.2, -.6, z - EDGE_N + .4 * rough(x * 2, z)))
    return np.column_stack([gravel, woods, np.zeros(len(x)), np.ones(len(x))])


gx, gz = np.linspace(-18.4, 20, 78), np.linspace(-51, -22.6, 58); under = lambda x, z: FX0 - .5 < x < FX1 + .5 and z > -22.6 or (TX0 < x < TX1 and -22.6 < z < FZ)
terrain("ground", gx, gz, ground_y, garden_paint, k=.45, skip=lambda x, z: pond_d(x, z) < 1.2)
cx = np.r_[np.linspace(-66, -18.4, 17), np.linspace(-18.4, 20, 12)[1:], np.linspace(20, 68, 17)[1:]]; cz = np.r_[np.linspace(-116, -51, 22), np.linspace(-51, -22.6, 9)[1:], np.linspace(-22.6, -7, 6)[1:]]
terrain("ground", cx, cz, ground_y, garden_paint, k=.075, skip=lambda x, z: -18.4 < x < 20 and -51 < z < -22.6 or under(x, z))
# vòng sỏi quanh hồ: lưới tròn riêng cho mép gọn
an, ds = np.linspace(0, 2 * math.pi, 73), np.linspace(-.05, ring_w, 5); P = np.array([[(PX + (PA + d) * math.cos(a), LOW + .015, PZ + (PB + d) * math.sin(a)) for d in ds] for a in an]); Lp = 2 * math.pi * math.sqrt((PA ** 2 + PB ** 2) / 2); isl = len(islands); islands.append((Lp, ring_w + .05, .45)); q = lambda i, j: i * 5 + j
grids.append(dict(zone="garden", mat="ground", P=P.reshape(-1, 3), N=np.tile((0, 1.0, 0), (P.shape[0] * 5, 1)), UV=P[..., [0, 2]].reshape(-1, 2), loc=np.array([(Lp * i / 72, d - ds[0]) for i in range(73) for d in ds]), F=[(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(72) for j in range(4)], isl=isl, C=np.tile((1.0, 0, 0, 1), (P.shape[0] * 5, 1))))
kerb(oval(.0, 42), .52, .13, y=LOW); G = np.array([[(PX + (PA + d) * math.cos(a), LOW + .116, PZ + (PB + d) * math.sin(a)) for d in (-.25, 0, .25)] for a in np.linspace(0, 2 * math.pi, 43)]); grid(W0, G, "stone", G[..., [0, 2]] / TILE["stone"])     # vữa giữa các tảng đá
kerb(oval(ring_w + .08, 64), .16, .07, y=LOW)
for s in (-1, 1): kerb([(SX_ + s * (path_w + .08), z) for z in np.linspace(-24.9, PZ + PB + ring_w + .15, 11)], .16, .06)
rr = np.linspace(1, 0, 9); G = np.array([[(PX + PA * r * math.cos(a), LOW - .02 - .75 * (1 - r ** 3.2), PZ + PB * r * math.sin(a)) for r in rr] for a in np.linspace(0, 2 * math.pi, 49)]); grid(W0, G, "pond_bed", G[..., [0, 2]] / 1.6, flip=True)
G = np.array([[(PX + (PA - .1) * r * math.cos(a), WATER, PZ + (PB - .1) * r * math.sin(a)) for r in np.linspace(1, 0, 6)] for a in np.linspace(0, 2 * math.pi, 49)]); grid(W0, G, "water", G[..., [0, 2]], flip=True)
zone("fountain"); f = W0.at(PX, LOW - .8, PZ); lathe(f, [(.62, 0), (.62, .6), (.55, .72), (.4, .78), (.22, .9), (.17, 1.15), (.24, 1.3), (.3, 1.36), (.7, 1.52), (.98, 1.72), (1.0, 1.78), (.93, 1.78), (.6, 1.62), (.2, 1.6), (.12, 1.7), (.09, 1.95), (.16, 2.05), (.3, 2.12), (.4, 2.24), (.36, 2.24), (.1, 2.18), (.05, 2.35), (.09, 2.45), (1e-4, 2.55)], "stone", 30); zone("garden")     # vòi phun là khu riêng để ảnh soi của hồ chụp xuyên qua nó
for i, (q, w, e, o_) in enumerate(np.vstack([rng.random((17, 4)), np.random.default_rng(6).random((13, 4))])):   # lá súng còn sót mùa đông, mọc thành cụm
    c = i % 6; a = c * 1.05 + .5 + (q - .5) * .62; r = (.58, .80, .68, .84, .62, .76)[c] + (w - .5) * .20; x, z, s = PX + PA * r * math.cos(a), PZ + PB * r * math.sin(a), .13 + .17 * e; y = WATER + .008 + i * .0012; t = np.linspace(.13, 6.15, 25) + 6.28 * o_
    add("lily", W0, [(x, y, z)] + [(x + s * math.cos(b), y + .006 * math.sin(b * 3 + i), z - s * math.sin(b)) for b in t], [(0, 1, 0)] * 26, [(.5, .5)] + [(.5 + .5 * math.cos(b), .5 + .5 * math.sin(b)) for b in t], [(0, k, k + 1) for k in range(1, 25)])
# cá vàng: hình cá nằm ở gốc quỹ đạo, shader cho bơi. Màu đỉnh = (pha, bán kính, màu, tốc độ), UV = hình cá nhìn từ trên.
# Pháp tuyến không dùng để tính sáng mà báo chỗ trên thân: x = lệch về hông, z = vây và đuôi.
BODY = ((0, .012, 0), (.04, .055, 0), (.12, .095, 0), (.25, .112, 0), (.4, .105, 0), (.55, .08, 0), (.68, .05, 0), (.78, .028, .1), (.84, .032, .5), (.92, .09, 1), (1, .13, 1))   # (dọc thân, nửa bề ngang, độ mỏng)
for i, (q, w, tone, sp, e) in enumerate(np.vstack([rng.random((11, 5)), np.random.default_rng(5).random((15, 5))])):
    ph, rad, sp, L = (i / 26 + (q - .5) * .05) % 1, .50 + .39 * w, .3 + .7 * sp, .30 + .2 * e; a = ph * 2 * math.pi; o = np.array((PX + PA * rad * math.cos(a), WATER - .05 - .06 * q, PZ + PB * rad * math.sin(a))); P, UV, NN, F = [], [], [], []
    for t, wd, thin in BODY:
        for s in (-1, 0, 1): P.append(o + (0, (.05 * L if s == 0 and t < .8 else 0), 0)); UV.append(((.5 - (.94 if t == 1 and s == 0 else t)) * L, s * wd * L)); NN.append(norm(np.array((s * .9, 1, thin))))
    F = [(3 * k + e_, 3 * k + 3 + e_, 3 * k + 4 + e_, 3 * k + 1 + e_) for k in range(len(BODY) - 1) for e_ in (0, 1)]
    for s in (-1, 1):   # vây ngực
        F.append((len(P), len(P) + 1, len(P) + 2)); P += [o] * 3; UV += [((.5 - t) * L, s * wd * L) for t, wd in ((.24, .10), (.36, .10), (.43, .23))]; NN += [norm(np.array((s * .5, 1, 1.0)))] * 3
    tint[0] = lambda P_: np.tile((ph, rad, tone, sp), (len(P_), 1)); add("fish", W0, P, NN, UV, F); tint[0] = None
# ghế đá, đèn bên hồ
for x, z, ry in ((PX - 4.6, PZ - PB - 1.35, 24), (PX + 4.9, PZ - PB - 1.2, -26)):
    f = W0.at(x, LOW, z, ry=ry); box(f, (-.95, .4, -.24), (.95, .5, .24), "stone", .03, .5); [box(f, (s * .65 - .12, 0, -.19), (s * .65 + .12, .42, .19), "stone", .03) for s in (-1, 1)]; solid(f, (-.95, 0, -.26), (.95, .55, .26))
for x, z in ((PX - PA - 1.0, PZ + PB * .72 + .6), (PX + PA + 1.0, PZ + PB * .72 + .6), (PX - 2.1, PZ - PB - 2.7), (PX + 2.1, PZ - PB - 2.7)):
    y = float(ground_y(x, z)); lathe(W0.at(x, y - .1, z), [(.2, 0), (.2, .12), (.12, .18), (.085, .3), (.07, 1.15), (.11, 1.22), (.17, 1.28), (.17, 1.34), (1e-4, 1.34)], "stone", 14); lantern(W0.at(x, y + 1.24, z), 52, 1.1); solid(W0, (x - .2, y - .5, z - .2), (x + .2, y + 1.8, z + .2))

# giậu, cây tỉa, ranh giới
hedge(EDGE_W - .2, FZ + .4, EDGE_W - .2, -35.2); hedge(EDGE_E + .2, FZ + .4, EDGE_E + .2, -35.2); hedge(EDGE_W - .4, FZ + .55, FX0 + .1, FZ + .55, 1.0); hedge(FX1 - .1, FZ + .55, EDGE_E + .4, FZ + .55, 1.0)
hedge(EDGE_W, EDGE_N, -5.4, EDGE_N, .9, 1.0); hedge(6.8, EDGE_N, EDGE_E, EDGE_N, .9, 1.0); balustrade(-4.9, 6.3, EDGE_N, LOW)
for x in (EDGE_W - .4, EDGE_E + .4): solid(W0, (x - .3, -3, EDGE_N - 1), (x + .3, 3, -35))
cone = [(.02, .02), (.8, .05), (.86, .25), (.62, 1.1), (.3, 2.1), (.12, 2.6), (.02, 2.75)]
for x in (SX_ - 4.6, SX_ + 4.6):
    for z in (-26.4, -31.0): topiary(x, z, cone)
dome = [(.02, 0), (.5, .02), (.66, .25), (.68, .5), (.5, .82), (.25, .98), (.02, 1.03)]
for x, z in ((-9.6, -24.6), (11.0, -24.6), (-15.6, -24.6), (17.0, -24.6), (PX - 9.8, PZ + 2.6), (PX + 9.8, PZ + 2.6)): topiary(x, z, dome)

# cây quanh vườn
old_tree(-12.2, -33.2, 13.5, 8, 1.2); old_tree(14.6, -42.0, 12.0, 21, 1.1); seed = 40
near = [(-20.6, -18.5, 12), (-22.8, -23.6, 14.5), (-20.4, -28.8, 11), (-23.4, -33.4, 15), (-19.8, -38.0, 12.5), (-22.6, -42.6, 14), (-18.9, -46.6, 10.5), (-21.5, -51.8, 13), (-15.4, -53.2, 11.5), (-11.0, -55.6, 9.5),
        (22.3, -19.0, 13), (24.6, -24.8, 15), (22.0, -30.2, 11.5), (25.0, -35.4, 14), (21.6, -39.6, 12), (24.0, -45.0, 14.5), (20.6, -50.2, 11), (16.4, -53.8, 12.5), (12.0, -55.0, 9.0)]
for x, z, h_ in near: seed += 1; fir(x, z, h_, seed, rng.uniform(.21, .27))
for x, z, h_ in ((-18.8, -36.6, 2.6), (-18.6, -41.4, 3.4), (-18.4, -44.2, 1.9), (20.2, -37.0, 2.8), (20.4, -42.6, 2.2), (20.0, -47.4, 3.2), (-8.2, -52.6, 2.4), (9.2, -52.2, 2.8), (-13.2, -51.2, 2.0), (14.4, -51.0, 1.8)): seed += 1; fir(x, z, h_, seed, .36, .5)


def valley(x, z, h_):
    """Chừa khoảng trống giữa vườn nhìn xuống thung lũng: ngọn cây phải thấp hơn tầm mắt."""
    gap = 9 + .22 * (-50 - z)
    if abs(x - 1) > gap: return h_
    return min(h_, .5 - .1 * (-48 - z) - float(ground_y(x, z)))


for x, z in scatter(270, ((-64, 66), (-112, -8)), lambda x, z: x < -24.5 or x > 26.5 or z < -57, 3.3):
    h_ = valley(x, z, rng.uniform(10, 16.5)); near_ = min(abs(x + 17), abs(x - 19)) if z > -50 else -50 - z
    if h_ > 3.2: card(x, z, h_, (SX_, -34), rng.choice(4, p=(.3, .28, .26, .16)), float(rng.uniform(.45, 1) * np.interp(near_, (0, 30), (1, .75))), rng.random())
for s in (-1, 1):     # rừng khép kín sau giậu ở hai đầu nhà; tán rộng nửa bên .26 chiều cao, không được đâm vào phòng
    for i in range(17):
        h_ = rng.uniform(10, 14.5); wall = -13.72 if s < 0 else 18.2 if i < 9 else 21.4      # mặt ngoài của nhà ở hàng cây này
        x = wall + s * (.2575 * h_ + .25 + (i % 9) * 2.3 + rng.uniform(0, .7)); card(x, (-11.5 if i < 9 else -7.5) + rng.uniform(-1, 1), h_, (SX_, -38), rng.choice(3), float(rng.uniform(.3, .7)), rng.random())
# cỏ cao ven lối, ven hồ, gốc cây; cây con giữa khe đá sân hiên
tint[0] = lambda P: np.column_stack([np.clip(.35 + (P[:, 1] - P[:, 1].min()) * 4, 0, 1), moonlit(P) * .5, np.full(len(P), rng.random()), np.ones(len(P))])
spots = [(SX_ + s * (path_w + .2 + abs(rng.normal(0, .12))), rng.uniform(-31, -25)) for s in (-1, 1) for _ in range(44)] + [(PX + (PA + ring_w + .22 + abs(rng.normal(0, .3))) * math.cos(a), PZ + (PB + ring_w + .22 + abs(rng.normal(0, .3))) * math.sin(a)) for a in rng.uniform(0, 6.28, 190)] + [(EDGE_W + .45 + abs(rng.normal(0, .3)), rng.uniform(-49, -24)) for _ in range(90)] + [(EDGE_E - .45 - abs(rng.normal(0, .3)), rng.uniform(-49, -24)) for _ in range(90)] + [(rng.uniform(-17, 18.5), EDGE_N + .6 + abs(rng.normal(0, .35))) for _ in range(90)] + [(rng.uniform(TX0, TX1), TZ - .5 - abs(rng.normal(0, .12))) for _ in range(90)] + [(c[0] + rng.normal(0, .7), c[1] + rng.normal(0, .7)) for c in ((-12.2, -33.2), (14.6, -42.0)) for _ in range(26)]
for x, z in spots:
    if abs(x - SX_) < path_w + .1 and z > PZ or abs(x - SX_) < SW + .7 and z > -25.2 or pond_d(x, z) < ring_w + .12: continue
    k = rng.uniform(.5, 1.15); trees.tuft(W0.at(x, float(ground_y(x, z)) - .02, z), .42 * k, .3 * k, ry=rng.uniform(0, 3))
tint[0] = None
def cushion(x, y, z, r, h, turn, phase):
    """Bụi cây thấp mọc ở khe đá: gò tròn mép không đều."""
    an = np.linspace(0, 2 * math.pi, 15); rim = r * (1 + .22 * np.sin(3 * an + 6 * phase) + .13 * np.sin(5 * an + 2 * turn)); G = np.array([[(x + R * k * math.cos(a), y + h * (1 - k ** 2.2), z + R * k * math.sin(a)) for k in (1.0, .82, .5, .08)] for a, R in zip(an, rim)])
    grid(W0, G, "yew", G[..., [0, 2]] / .45, flip=True)
slab = up((TX0 + TX1) / 2, TY, (TZ + FZ) / 2); k_ = TILE["flagstone"]      # cùng khung với mặt đá lát ở trên nên khớp với ảnh đá
joints = np.array([slab.p(((u + m) * k_, (n - v) * k_, 0))[[0, 2]] for u, v in paving.crossings(paving.slabs()) for m in range(-7, 8) for n in range(-3, 4)])
for _ in range(70):
    x, z = rng.uniform(TX0 + .5, TX1 - .5), rng.choice((rng.uniform(TZ + .3, TZ + 1.0), rng.uniform(TZ + .3, FZ - .3))); k = rng.uniform(.25, .5); turn = rng.uniform(0, 3); x, z = joints[np.argmin(np.hypot(joints[:, 0] - x, joints[:, 1] - z))]
    if TX0 + .3 < x < TX1 - .3 and TZ + .3 < z < FZ - .25: cushion(x, TY - .004, z, .19 * k, .075 * k, turn, rng.random())
    else: rng.random()

# ================= SÂN TRƯỚC, LỐI XE, CỔNG (nhìn qua cửa sổ)
zone("front")


def front_paint(x, z):
    court = np.minimum(14.5 - np.abs(x), np.minimum(z - 8, 25.5 - z)) - 2.5 * smooth(9, 14.5, np.abs(x)) * smooth(14, 25, z); ringd = np.hypot(x, z - 17.5) - 4.3; bend = .022 * np.maximum(z - 36, 0) ** 2; drive = np.minimum(2.7 - np.abs(x - bend), z - 20); gravel = np.maximum(np.minimum(smooth(-.3, .3, court), smooth(-.25, .25, ringd)), smooth(-.4, .4, drive))
    woods = np.maximum(smooth(0, 5, np.maximum(z - 27.5, np.abs(x) - 20) + 1.2 * rough(x, z)), smooth(-16.5, -22, x) * (z < 8)); return np.column_stack([gravel, woods * (1 - gravel), np.zeros(len(x)), np.ones(len(x))])


terrain("ground", np.linspace(-26, 26, 80), np.linspace(8.25, 48, 62), ground_y, front_paint, k=.35)
terrain("ground", np.r_[np.linspace(-80, -26, 19), np.linspace(-26, 26, 14)[1:], np.linspace(26, 80, 19)[1:]], np.r_[np.linspace(-15, 8.25, 9), np.linspace(8.25, 48, 12)[1:], np.linspace(48, 122, 24)[1:]], ground_y, front_paint, k=.07, skip=lambda x, z: -26 < x < 26 and 8.25 < z < 48 or FX0 - .1 < x < 26 and z < 8.25 or -16.6 < x < 26 and 1.8 < z < 8.25)
kerb([(4.3 * math.cos(a), 17.5 + 4.3 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 37)], .22, .14); pier(W0.at(0, YARD, 17.5), .85, .4); urn(W0.at(0, YARD + 1.0, 17.5), 1.5); topiary(-2.4, 17.5, dome); topiary(2.4, 17.5, dome)
for i in range(3): box(W0, (-2.3 - .3 * i, YARD - .3, 8.3), (2.3 + .3 * i, TY - .115 * i - .004, 10.0 + .36 * i), "stone", .025, .6)
for s in (-1, 1): f = W0.at(s * 2.75, YARD, 10.95); box(f, (-.34, 0, -.34), (.34, .5, .34), "stone", .03); lathe(f.at(0, .5), [(.2, 0), (.2, .05), (.12, .07)], "stone", 16); ball(f.at(0, .86), .32, "stone", 22)   # hai quả đạn đại bác bằng đá trước cửa
lamp(W0, 0, 3.1, 9.0, 70)
for s in (-1, 1):
    f = W0.at(s * 3.05, float(ground_y(3.05, 34.5)) - .1, 34.5); box(f, (-.42, 0, -.42), (.42, .3, .42), "stone", .03); box(f, (-.36, .28, -.36), (.36, 2.7, .36), "masonry", .02); box(f, (-.46, 2.68, -.46), (.46, 2.84, .46), "stone", .03); lantern(f.at(0, 2.86), 120, 1.7)
    for i in range(16): x = -s * (.42 + i * .165); y1 = 2.0 + .35 * (i / 15) ** 2; cyl(f.at(x, .12, 0), .013, 0, y1, "iron", 6); lathe(f.at(x, .12 + y1, 0), [(.013, 0), (.026, .03), (1e-4, .11)], "iron", 6)
    for y in (.3, 1.2, 1.95): a, b = sorted((-s * .38, -s * 3.02)); box(f, (a, y, -.018), (b, y + .045, .018), "iron", .006, 1)
    a, b = sorted((s * 3.4, s * 25)); y = float(ground_y(8, 34.5)); box(W0, (a, y - 1, 34.3), (b, y + 1.75, 34.7), "masonry", .015, .8); box(W0, (a, y + 1.75, 34.2), (b, y + 1.88, 34.8), "stone", .03, .8)
wing = wall_frame((-13.6, 0, 1.68), (0, 0, -1)); flat(wing, 0, 3.0, -.6, 8.4, "masonry", k=.4)     # hông cánh tây, nhìn từ phòng làm việc
old_tree(-10.4, 26.8, 14.0, 5, 1.2); old_tree(17.8, 21.5, 12.5, 33, 1.1)
for x, z, h_ in ((-20.5, 11, 12), (-22.5, 17, 15), (-20.8, 23.4, 13), (-17.4, 30, 11.5), (22.4, 13, 14), (20.8, 28.4, 12), (13.8, 38.2, 14.5), (7.0, 38.6, 11.5), (-6.8, 38.0, 12.5), (-12.4, 39.2, 15), (-20.0, -6.2, 11), (-23.5, -11.0, 14), (-21.4, 1.2, 13)): seed += 1; fir(x, z, h_, seed, rng.uniform(.21, .27))
for x, z in scatter(430, ((-78, 78), (-15, 118)), lambda x, z: ((z > 40.5 and abs(x - .022 * max(z - 36, 0) ** 2) > 4.2) or abs(x) > 26.5) and not (x > 0 and z < 8), 3.4): d = max(z - 38, abs(x) - 25, 0); card(x, z, rng.uniform(10.5, 17), (0, 2), rng.choice(4, p=(.3, .28, .26, .16)), float(rng.uniform(.5, 1)), rng.random())
tint[0] = lambda P: np.column_stack([np.clip(.35 + (P[:, 1] - P[:, 1].min()) * 4, 0, 1), np.full(len(P), .3), np.full(len(P), rng.random()), np.ones(len(P))])
for _ in range(200):
    a = rng.uniform(0, 6.28); x, z = (4.05 * math.cos(a), 17.5 + 4.05 * math.sin(a)) if rng.random() < .3 else (rng.uniform(-24, 24), rng.uniform(26.2, 33.8)); k = rng.uniform(.5, 1.3)
    if front_paint(np.array([x]), np.array([z]))[0, 0] < .3: trees.tuft(W0.at(x, float(ground_y(x, z)) - .02, z), .45 * k, .34 * k, ry=rng.uniform(0, 3))
tint[0] = None

# ================= NÚI XA VÀ VÒM TRỜI
zone("sky"); r2 = np.random.default_rng(77); PH = r2.random((3, 80)) * 6.28


def wave(a, i, lo, hi): return sum(math.sin(k * a + PH[i, k]) / k ** .85 for k in range(lo, hi)) / 1.6


villages = []     # ánh đèn ngôi làng trên sườn thung lũng
NA = 260; radii = np.array([96, 125, 155, 180, 200, 222, 255, 300, 345, 385, 415, 450, 520.]); G = np.zeros((NA + 1, len(radii), 3))
for i in range(NA + 1):
    a = 2 * math.pi * i / NA; c, s = math.cos(a), math.sin(a); fr = float(smooth(-.35, .7, s)); m = lambda lo, hi: lo + (hi - lo) * fr; n1, n2 = wave(a, 0, 2, 40), wave(a, 1, 2, 60)
    crest1, crest2 = m(-3 + 9 * n1, 58 + 13 * n1), m(52 + 24 * n2, 118 + 34 * n2); prof = np.interp(radii, (96, 125, 200, 255, 300, 415, 520), (m(-36, 9), m(-42, 20), crest1, m(-24, 48), m(-6, 60), crest2, crest2 * .5))
    if -1.98 < a - 2 * math.pi * (a > math.pi) < -1.66: villages += [(r_ * c, float(np.interp(r_, radii, prof)) + 1.2, r_ * s) for r_ in rng.uniform(178, 197, rng.integers(1, 5))]
    for j, r in enumerate(radii): G[i, j] = (r * c, prof[j] + (3.5 if r < 260 else 8) * wave(a * 1.0 + r * .013, 2, 5, 60) * .8 * (j > 1), r * s)
tint[0] = lambda P: np.ones((len(P), 4)); grid(W0, G, "ridge", G[..., [0, 2]] / 26, flip=False)
u, v = np.linspace(0, 2 * math.pi, 33), np.linspace(-.35, math.pi / 2, 14); G = np.array([[(500 * math.cos(a) * math.cos(b), 500 * math.sin(b), 500 * math.sin(a) * math.cos(b)) for b in v] for a in u]); grid(W0, G, "night_sky", np.zeros((33, 14, 2))); tint[0] = None


# ================= NƯỚNG VÀ XUẤT
def lights(light, aim):
    """Trăng, đèn lồng, và ánh đèn phòng khách, phòng nhạc hắt qua cửa sổ."""
    aim(light("SUN", 1.9, (.55, .72, 1), angle=.012), (0, 0, 0), MOON)
    for p, e in lamps: aim(light("POINT", e, (1, .58, .25), shadow_soft_size=.05), p)
    for x, y, z, w, e in ((.7, 2.9, -12.9, 2.6, 620), (.7, 1.5, -11.5, 4.5, 260), (9.5, 2.8, -13.2, 2.2, 420)): aim(light("AREA", e, (1, .6, .28), size=w, size_y=.5, shape="RECTANGLE"), (x, y, z), (0, -.16, -1))


bake_zones(OUT, "grounds.glb", "lightmap_grounds.png", SAMPLES, lights, size=(1024, 1024), dens=20, light_range=1.6, sky=(.042, .064, .112))
hx, hz = np.arange(-19, 21), np.arange(-52, -21); r4 = lambda p: [round(float(v), 4) for v in p]
json.dump(dict(flames=[[z_, r4(p)] for z_, p in flames], glows=[[z_, r4(p)] for z_, p in glows], smokes=[r4(p) for p in smokes], villages=[r4(p) for p in villages], bounds=bounds, solids=solids, view_only=["facade", "front", "sky", "fountain"], materials=sorted({"v_" + m for z_, m in verts if z_ != PROXY} | {"l_" + q[0] for q in quads} | {"l_" + g_["mat"] for g_ in grids}),
               lawn=dict(x=int(hx[0]), z=int(hz[0]), w=len(hx), d=len(hz), y=[round(float(ground_y(x, z)), 3) for z in hz for x in hx]), pond=[r4((x, LOW, z)) for x, z in oval(.2, 24)[:-1]], water=WATER, pond_box=[PX, PZ, PA, PB], ramp=[SX_, SW, TY, TZ - .28, LAWN, TZ - .3 - .38 * 5]),
          open(os.path.join(OUT, "source", "grounds.json"), "w", encoding="utf-8"), ensure_ascii=False)
from PIL import Image
Image.fromarray(np.repeat(np.repeat(np.array([[(206, 170, 104), (232, 240, 248), (98, 190, 160), (58, 120, 62), (196, 110, 108), (52, 92, 132), (172, 104, 66), (18, 18, 22), (232, 228, 218), (178, 40, 34), (104, 80, 58), (226, 180, 60), (88, 130, 80), (70, 96, 50), (120, 114, 104), (150, 180, 200)]], np.uint8), 8, 0), 8, 1)).save(os.path.join(OUT, "textures", "palette.png")); print("xong")
