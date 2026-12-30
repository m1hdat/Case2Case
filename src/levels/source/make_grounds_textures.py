"""Sinh vật liệu ngoài trời: cỏ, sỏi, đá lát, gạch đỏ, ngói đá, giậu thuỷ tùng, vỏ cây, nền rừng, mây, lá súng.
Chạy: python make_grounds_textures.py <thư mục ra>. Cần numpy và Pillow."""
import paving
from texture_kit import *


def cells(n, jitter=.9, seed=1):
    """Ô Voronoi lặp liền mạch: khoảng cách tới tâm gần nhất, gần nhì, và số riêng của ô."""
    r = np.random.default_rng(seed); px, py, idv = r.random((n, n)) * jitter, r.random((n, n)) * jitter, r.random((n, n)); X, Y = xx * n, yy * n; i, j = np.floor(X).astype(int), np.floor(Y).astype(int)
    d1 = np.full(X.shape, 9.0); d2 = d1.copy(); who = np.zeros(X.shape)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            u, v = (i + a) % n, (j + b) % n; d = np.hypot(i + a + px[v, u] - X, j + b + py[v, u] - Y); near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); who = np.where(near, idv[v, u], who); d1 = np.where(near, d, d1)
    return d1, d2, who


def strokes(base, count, length, width, colors, spread=.5, angle=-math.pi / 2, k=(.6, 1.3)):
    """Rắc nhiều nét ngắn (lá cỏ, lá kim), lặp liền mạch. Trả về ảnh màu và độ cao."""
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); hm = Image.new("L", (N, N), 90); d, h = ImageDraw.Draw(im), ImageDraw.Draw(hm)
    for q in range(count):
        x, y = rng.random(2) * N; a = angle + rng.normal(0, spread); L = length * rng.uniform(.6, 1.3); c = np.array(colors[rng.integers(len(colors))]) * rng.uniform(*k) * (.55 + .45 * q / count); v = int(80 + 150 * q / count * rng.uniform(.6, 1))
        for ox in ((0,) if L < x < N - L else (-N, 0, N)):
            for oy in ((0,) if L < y < N - L else (-N, 0, N)): p = (x + ox, y + oy, x + ox + math.cos(a) * L, y + oy + math.sin(a) * L); d.line(p, fill=tuple(int(min(255, e)) for e in c), width=width); h.line(p, fill=v, width=width)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.5))).astype(float), np.asarray(hm.filter(ImageFilter.GaussianBlur(.8))) / 255.0


# Cỏ đêm có sương giá: đầu lá bạc
g, h = strokes(mix((26, 34, 20), (44, 52, 30), noise(1.4)), 52000, 17, 2, ((62, 82, 44), (74, 92, 54), (86, 98, 62), (120, 124, 92), (138, 152, 138)), .7)
save("grass", g * (.75 + .5 * noise(1.8))[..., None], h, .5)

# Nền rừng: lá kim, lá khô, rêu
moss = smooth(.55, .75, noise(1.7))
g, h = strokes(mix((40, 32, 24), (38, 46, 26), moss), 30000, 15, 2, ((92, 66, 42), (74, 52, 34), (112, 84, 54), (60, 66, 40)), 3.0)
save("forest_floor", g * (.7 + .5 * noise(1.6))[..., None], h, .5)

# Sỏi: từng viên tròn chồng lên nhau
def pebbles(sizes, seed):
    """Rải sỏi, lặp liền mạch. sizes: (số viên, bán kính nhỏ nhất, lớn nhất) theo điểm ảnh. Trả về độ cao và số riêng của viên."""
    r = np.random.default_rng(seed); H, T = np.zeros((N, N)), np.zeros((N, N))
    for count, lo, hi in sizes:
        for _ in range(count):
            a = r.uniform(lo, hi); b = a * r.uniform(.62, .95); turn = r.uniform(0, math.pi); cx, cy = r.random(2) * N; ca, sa = math.cos(turn), math.sin(turn); R = int(a) + 2
            xs, ys = np.arange(int(cx) - R, int(cx) + R + 1), np.arange(int(cy) - R, int(cy) + R + 1); dx, dy = xs[None] - cx, ys[:, None] - cy
            d = np.abs((dx * ca + dy * sa) / a) ** 2.4 + np.abs((dy * ca - dx * sa) / b) ** 2.4; top = np.where(d < 1, r.uniform(1, 6) + .75 * b * np.sqrt(np.clip(1 - d, 0, 1)), 0)
            spot = np.ix_(ys % N, xs % N); here = H[spot]; higher = top > here; H[spot] = np.where(higher, top, here); T[spot] = np.where(higher, r.random(), T[spot])
    return H / H.max(), T


h, who = pebbles(((17000, 3.5, 7), (5600, 7, 12), (420, 12, 16)), 7); kind = np.modf(who * 17.3)[0]
c = mix((112, 102, 88), (178, 166, 146), who); c = np.where((kind > .88)[..., None], mix((184, 178, 166), (206, 200, 188), who), c); c = np.where((kind < .13)[..., None], mix((78, 74, 70), (104, 98, 92), who), c); c = np.where(((kind > .13) & (kind < .22))[..., None], mix((116, 99, 84), (144, 122, 103), who), c)
grit = noise(.7); c = np.where((h > 0)[..., None], c, mix((84, 76, 64), (128, 116, 98), grit)); deep = smooth(-.18, .12, h - blur(h, 7)); save("gravel", c * (.36 + .64 * deep)[..., None] * (.85 + .35 * grit)[..., None], h, .9)

# Đá lát sân hiên: phiến chữ nhật to nhỏ xen nhau, khe có rêu và cỏ
owner = paving.slabs(); o = np.asarray(Image.fromarray(owner.astype(np.int32)).resize((N, N), Image.NEAREST)); wob = [(noise(1.5) - .5) * 9 for _ in range(2)]; iy, ix = np.mgrid[0:N, 0:N]; o = o[np.floor(iy + wob[0]).astype(int) % N, np.floor(ix + wob[1]).astype(int) % N]
gap = np.zeros((N, N), bool)
for a in (0, 1):
    for s in (1, -1): gap |= np.roll(o, s, a) != o
joint = smooth(.10, .26, blur(gap, 5)); tone = np.random.default_rng(12).random(owner.max() + 1)[o]; st = np.clip(noise(1.2) * .7 + noise(.6) * .3, 0, 1); lichen = smooth(.72, .84, noise(1.1))
c = mix((104, 98, 88), (158, 148, 130), np.clip(st * .6 + tone * .55, 0, 1)); c = c * (1 - .22 * lichen[..., None]) + np.array((36, 38, 26)) * lichen[..., None] * .6; c = mix(c, mix((26, 30, 16), (52, 58, 30), noise(.6)), joint)
save("flagstone", c, (1 - joint) * .8 + st * .15 + tone * .05, .45)

# Gạch đỏ xây kiểu Flemish: viên dài xen viên ngang
U_, C_ = 8, 36; row = np.floor(yy * C_).astype(int); v = yy * C_ - row; u = xx * U_ + (row % 2) * .5; col = np.floor(u).astype(int) % U_; f = u % 1; head = f > 2 / 3; a = np.where(head, (f - 2 / 3) * 3 * .5, f * 1.5); L_ = np.where(head, .5, 1.0); wx = np.minimum(a, L_ - a) * 225; wy = np.minimum(v, 1 - v) * 75; wob = (noise(1.0) - .5) * 5
ed = np.minimum(wx, wy) + wob; brick = smooth(4.2, 6.6, ed); ident = np.modf(np.abs(np.sin((row * 57 + col * 131 + head * 17) * 12.9898) * 43758.5453))[0]; grit = noise(.6); soot = noise(2.0)
c = mix((96, 38, 28), (158, 74, 50), np.clip(ident * .75 + grit * .3, 0, 1)); c = np.where((ident > .9)[..., None], c * .55, c); c = mix(mix((112, 104, 90), (150, 142, 124), grit), c, brick) * (.72 + .4 * soot)[..., None]
save("masonry", c, brick * .8 + grit * .2, .3)

# Ngói đá đen
R_, W_ = 10, 8; row = np.floor(yy * R_).astype(int); v = yy * R_ - row; u = xx * W_ + (row % 2) * .5; col = np.floor(u).astype(int) % W_; f = u % 1; ident = np.modf(np.abs(np.sin((row * 31 + col * 77) * 12.9898) * 43758.5453))[0]; side = smooth(.0, .035, np.minimum(f, 1 - f)); low = smooth(0, .10, 1 - v + (ident - .5) * .06); st = noise(1.0, 1, 3)
save("slate", mix((44, 50, 60), (92, 98, 108), np.clip(ident * .6 + st * .5, 0, 1)) * (.3 + .7 * side * low)[..., None] * (.8 + .3 * noise(1.8))[..., None], side * low * (.35 + .5 * v + ident * .15) + st * .08, .6)

# Giậu thuỷ tùng cắt phẳng
d1, d2, who = cells(30, .9, 5); clump = np.clip(1 - d1, 0, 1)
g, h = strokes(mix((8, 14, 8), (20, 32, 16), clump), 42000, 13, 3, ((34, 58, 30), (44, 70, 36), (58, 84, 44), (72, 96, 58)), 1.4, k=(.55, 1.35))
save("yew", g * (.45 + .75 * clump)[..., None], h * .6 + clump * .5, .5)

# Vỏ cây (u chạy dọc thân) và mây
fis = np.abs(np.sin((yy * 9 + noise(1.7, 6, 1) * 2.4) * np.pi)); save("bark", mix((34, 28, 24), (112, 98, 84), np.clip(fis * .7 + noise(.8, 4, 1) * .4, 0, 1)), None)
n = 512; Image.fromarray((np.dstack([noise(1.75, n=n), noise(1.35, n=n), noise(.9, n=n)]) * 255).astype(np.uint8)).save(os.path.join(OUT, "sky_noise.png"))

# Lá súng nhìn từ trên: gân toả từ cuống, mép đỏ nâu
n = 256; v, u = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; d, a = np.hypot(u, v), np.arctan2(v, u); mottle = noise(1.4, n=n); vein = smooth(.80, 1.0, np.abs(np.cos(a * 9 + (mottle - .5) * 1.2))) * smooth(.04, .2, d) * smooth(1.0, .55, d)
c = mix((52, 74, 34), (86, 108, 50), np.clip(mottle * .8 + .25 * d, 0, 1)); c = mix(c, (126, 140, 78), vein * .55); c = mix(c, (104, 62, 40), smooth(.80, 1.0, d) * .75); Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "lily.png")); print("xong")
