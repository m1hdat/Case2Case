"""Vẽ các mảnh phẳng của giao diện: cuốn sổ mở, thẻ giấy, bảng nút, danh thiếp, viền ảnh, con dấu, chữ tên truyện. Cần numpy, scipy, Pillow.
  python make_ui_art.py <thư mục src/ui/art> [món...]      Đồ vật có khối (hồ sơ, đồng hồ, lịch...) ở make_desk.py."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
from scipy import ndimage as nd
OUT = sys.argv[1]; rng = np.random.default_rng(1938)


def noise(h, w, size):
    g = nd.zoom(rng.normal(size=(int(h / size) + 4, int(w / size) + 4)), size, order=3)[:h, :w]; return (g - g.mean()) / g.std()


def paper(h, w, base=(.905, .845, .715)):
    """Giấy cũ: ố vàng loang, sợi giấy mảnh, vài đốm nâu."""
    a = np.ones((h, w, 3)) * base; tone = .020 * noise(h, w, 130) + .012 * noise(h, w, 37) + .008 * noise(h, w, 6) + .010 * nd.gaussian_filter(rng.normal(size=(h, w)), (.4, 2.2)); a *= (1 + tone)[..., None]
    stain = np.clip(noise(h, w, 190) - .9, 0, 1)[..., None]; a *= 1 - stain * (.05, .09, .17); spots = nd.gaussian_filter((rng.random((h, w)) > .99994).astype(float), 1.7); spots = np.clip(spots / max(spots.max(), 1e-9) * 1.4, 0, 1)[..., None] * .28; return a * (1 - spots * (.4, .6, .8))


def rounded(h, w, r):
    """Khoảng cách có dấu tới mép hình chữ nhật bo góc, dương ở trong."""
    y, x = np.mgrid[0:h, 0:w] + .5; dx = np.minimum(x, w - x); dy = np.minimum(y, h - y); c = np.where((dx < r) & (dy < r), r - np.hypot(r - dx, r - dy), np.minimum(dx, dy)); return c


def book(w=1240, h=684, edge=17):
    d = rounded(h, w, 20); y, x = np.mgrid[0:h, 0:w]; leather = np.array((.165, .062, .045)) * (1 + .11 * noise(h, w, 3) + .10 * noise(h, w, 24))[..., None] * (1 + .5 * np.exp(-((d - 5) / 2.2) ** 2))[..., None]
    stitch = (np.abs(d - 9.5) < 1.1) & (((x + y) % 13) < 8); leather[stitch] = (.55, .38, .19)
    page = paper(h, w); q = d - edge; c = np.abs(x - w / 2); fold = 1 - .46 * np.exp(-(c / 15) ** 1.2) - .16 * np.exp(-(c / 70) ** 1.4) + .035 * np.exp(-((c - 120) / 70) ** 2); page *= fold[..., None]; rim = 1 - .20 * np.exp(-np.clip(q, 0, None) / 13); page *= rim[..., None] * (1, .97, .92) + (1 - rim[..., None]) * .0
    for k in range(3): page[(np.abs(q - 1.5 - 2.4 * k) < .6)] *= .80       # mép các trang bên dưới
    a = np.where((q > 0)[..., None], page, leather); alpha = np.clip(d + .5, 0, 1); im = np.dstack((np.clip(a, 0, 1), alpha)); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, "book.png"))


def card(name, n=96, base=(.955, .915, .82), edge=(.47, .33, .19)):
    d = rounded(n, n, 9); a = paper(n, n, base); a = np.where((d < 2.0)[..., None], np.array(edge) * (1 + .05 * noise(n, n, 5))[..., None], a); a *= (1 - .10 * np.exp(-np.clip(d - 2, 0, None) / 5))[..., None]; Image.fromarray((np.dstack((np.clip(a, 0, 1), np.clip(d + .5, 0, 1))) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name))


def divider(w=360, h=26):
    """Hoa văn ngăn cách: hai nét vuốt và một hình thoi, màu trắng để nhuộm trong game."""
    s = 4; y, x = np.mgrid[0:h * s, 0:w * s] / s; u = np.abs(x - w / 2); v = np.abs(y - h / 2); a = np.clip(1.5 * (1.1 * np.clip(1 - u / (w / 2), 0, 1) ** .7 - v) + .3, 0, 1) * (u > 17); a = np.maximum(a, np.clip((6.5 - u - v) * 1.4, 0, 1)); a = np.maximum(a, np.clip((3.4 - np.abs(u - 14) - v) * 1.4, 0, 1))
    a = a.reshape(h, s, w, s).mean((1, 3)); Image.fromarray((np.dstack((np.ones((h, w, 3)), a)) * 255).astype(np.uint8)).save(os.path.join(OUT, "divider.png"))


def notched(n, m, r, s=4):
    """Khoảng cách có dấu tới mép tấm vuông khoét bốn góc kiểu vé (cung lõm bán kính r), lề m. Tính ở cỡ gấp s lần."""
    y, x = (np.mgrid[0:n * s, 0:n * s] + .5) / s; dx, dy = np.minimum(x, n - x) - m, np.minimum(y, n - y) - m; return np.minimum(np.minimum(dx, dy), np.hypot(dx, dy) - r)


def save(name, rgb, alpha): Image.fromarray((np.dstack((np.clip(rgb, 0, 1), np.clip(alpha, 0, 1))) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name))


def shrink(a, s=4): h, w = a.shape[:2]; return a.reshape(h // s, s, w // s, s, *a.shape[2:]).mean((1, 3))


def plate(name, fill, line, alpha=.93, glow=0.0, n=72):
    """Bảng nút sơn mài khoét góc, hai đường chỉ vàng. Dùng cắt chín mảnh, lề 24."""
    d = notched(n, 3, 9); q = notched(n, 7.5, 9); y = np.linspace(0, 1, n * 4)[:, None]; body = np.clip(d * 4 + .5, 0, 1); rgb = np.ones((*d.shape, 3)) * fill * (1.22 - .44 * y)[..., None]; rgb += np.array((1, .78, .42)) * (glow * np.exp(-np.clip(d, 0, None) / 7))[..., None]
    for e, w, k in ((d, 1.5, 1.0), (q, .8, .62)): on = np.clip((w / 2 + .35 - np.abs(e - w / 2)) * 3, 0, 1) * k; rgb = rgb * (1 - on[..., None]) + np.array(line) * on[..., None] * (1.12 - .24 * y)[..., None]
    shade = np.exp(-(np.clip(-d, 0, None) / 1.6) ** 2) * .55; a = np.maximum(body * alpha, shade * (1 - body)); rgb *= body[..., None]; save(name, shrink(rgb * a[..., None]) / np.maximum(shrink(a), 1e-3)[..., None], shrink(a))


def mark(name="menu_mark.png", w=128, h=64):
    """Vệt sáng và hình thoi vàng đứng trước dòng đang chọn ở màn chính. Cắt chín mảnh: trái 40, phải 40."""
    y, x = np.mgrid[0:h * 4, 0:w * 4] / 4.0; a = .26 * np.exp(-((x - 30) / 70) ** 2) * (x > 26) * np.clip(1 - np.abs(y - h / 2) / (h / 2), 0, 1) ** .6; rgb = np.ones((*a.shape, 3)) * (.86, .62, .28); u, v = np.abs(x - 15), np.abs(y - h / 2); g = np.maximum(np.clip((7.5 - u - v) * 1.6, 0, 1), 0) - np.clip((4.2 - u - v) * 1.6, 0, 1) * .85; rgb = np.where((g > .02)[..., None], np.array((.98, .80, .46)), rgb); a = np.maximum(a, g); save(name, shrink(rgb * a[..., None]) / np.maximum(shrink(a), 1e-3)[..., None], shrink(a))


def sheet(name, n=112, base=(.945, .915, .845), rule=(.40, .30, .20), inset=9, shadow=10, lines=((0, 1.1), (3.2, .5)), corner=2.0):
    """Tấm bìa có bóng đổ mềm, viền chỉ in chìm: danh thiếp, tờ khai. Lề trong suốt = shadow."""
    s = 4; y, x = (np.mgrid[0:n * s, 0:n * s] + .5) / s; m = shadow; d = np.minimum(np.minimum(x, n - x), np.minimum(y, n - y)) - m; dx, dy = np.minimum(x, n - x) - m, np.minimum(y, n - y) - m; near = (dx < corner) & (dy < corner); d = np.where(near, corner - np.hypot(corner - dx, corner - dy), d); body = np.clip(d * s + .5, 0, 1)
    rgb = paper(n * s, n * s, base); rgb *= (1.02 - .05 * (y / n))[..., None]; rgb *= (1 - .10 * np.exp(-np.clip(d, 0, None) / 1.4))[..., None]
    for at, w in lines: on = np.clip((w / 2 + .3 - np.abs(d - inset - at)) * 3, 0, 1) * .85; rgb = rgb * (1 - on[..., None]) + np.array(rule) * on[..., None]
    sh = np.zeros((n * s, n * s)); sh[int((m + 2) * s):int((n - m + 3) * s), int((m + 1) * s):int((n - m + 2) * s)] = 1; sh = nd.gaussian_filter(sh, m * s / 3.2) * .62; a = body + sh * (1 - body); rgb *= (body / np.maximum(a, 1e-4))[..., None]; save(name, shrink(rgb * a[..., None]) / np.maximum(shrink(a), 1e-3)[..., None], shrink(a))


def stamp(name="stamp.png", w=160, h=96):
    """Khung con dấu cao su mòn, để nhuộm màu trong game. Cắt chín mảnh, lề 22."""
    s = 3; H, W = h * s, w * s; y, x = (np.mgrid[0:H, 0:W] + .5) / s; d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) - 5; a = np.clip((1.9 - np.abs(d - 2)) * 2, 0, 1) + np.clip((.7 - np.abs(d - 7)) * 2, 0, 1) * .8; worn = np.clip(1.15 - .55 * np.clip(noise(H, W, 5), 0, 2) - .3 * np.clip(noise(H, W, 19), 0, 2), .12, 1); save(name, np.ones((h, w, 3)), shrink(a * worn, s))


def logo(name, lines, w=1000, h=520):
    """Tên truyện: chữ in hoa dát vàng, khắc một nét chìm giữa thân chữ, hai vạch và hình thoi kẹp chữ nhỏ ở giữa."""
    F = os.path.join(OUT, "..", "fonts", "playfair.ttf"); s = 2; big = Image.new("L", (w * s, h * s), 0); d = ImageDraw.Draw(big); y = 0

    def spaced(text, size, weight, track, top):
        f = ImageFont.truetype(F, size * s); f.set_variation_by_axes([weight]); x = 8 * s
        for ch in text: d.text((x, top * s), ch, 255, f); x += f.getlength(ch) + track * s
        return (x - track * s) / s
    for text, size, weight, track, top in lines:
        end = spaced(text, size, weight, track, top)
        if size < 60: y0 = (top + size * .72) * s; L = 300 * s; d.line([(end + 26) * s, y0, (end + 26) * s + L, y0], 255, 3 * s // 2); c = (end + 26) * s + L + 14 * s; d.polygon([(c - 7 * s, y0), (c, y0 - 7 * s), (c + 7 * s, y0), (c, y0 + 7 * s)], 255)
    a = np.asarray(big, np.float32) / 255; depth = nd.distance_transform_edt(a > .5); H, W = a.shape; yy = np.linspace(0, 1, H)[:, None]; band = .5 + .5 * np.sin(yy * 21 + np.linspace(0, 1, W)[None, :] * 2.4); gold = np.array((.93, .70, .34))[None, None] * (.74 + .42 * band)[..., None]
    gy, gx = np.gradient(nd.gaussian_filter(np.minimum(depth, 7), 1.0)); gold *= (1 - .42 * (gx * .55 + gy * .8))[..., None]; engraved = np.exp(-((depth - 13) / 2.0) ** 2) * (nd.maximum_filter(depth, 41) > 17); gold *= (1 - .55 * engraved)[..., None]; gold *= (1 + .018 * noise(H, W, 6) + .05 * noise(H, W, 60))[..., None]
    sh = nd.gaussian_filter(np.roll(a, (5 * s, 4 * s), (0, 1)), 5 * s) * .85; A = a + sh * (1 - a); rgb = np.clip(gold, 0, 1) * (a / np.maximum(A, 1e-4))[..., None]; save(name + ".png", shrink(rgb * A[..., None], s) / np.maximum(shrink(A, s), 1e-3)[..., None], shrink(A, s)); im = Image.open(os.path.join(OUT, name + ".png")); im = im.crop(im.getbbox()); os.remove(os.path.join(OUT, name + ".png")); im.save(os.path.join(OUT, name + ".webp"), quality=92, method=6); print(name, im.size)


JOBS = {
    "book": book, "divider": divider, "mark": mark, "stamp": stamp,
    "cards": lambda: (card("card.png"), card("card_gold.png", base=(.985, .90, .66), edge=(.72, .47, .13)), card("card_dark.png", base=(.17, .10, .075), edge=(.62, .46, .25))),
    "plates": lambda: (plate("plate.png", (.062, .036, .028), (.80, .60, .30)), plate("plate_hover.png", (.125, .066, .042), (.96, .76, .42), .96, .05), plate("plate_pressed.png", (.27, .145, .065), (1.0, .86, .56), .98, .10), plate("plate_off.png", (.055, .042, .036), (.42, .34, .24), .62)),
    "sheets": lambda: (sheet("visiting_card.png"), sheet("photo_edge.png", base=(.925, .895, .825), lines=(), corner=1.0), sheet("slip.png", base=(.935, .890, .780), lines=(), corner=1.5), sheet("slip_gold.png", base=(.985, .885, .620), lines=(), corner=1.5)),
    "logo": lambda: (logo("logo_vi", (("ÁN MẠNG", 150, 760, 5, -14), ("đêm", 58, 560, 2, 168), ("GIÁNG SINH", 124, 760, 3, 226))), logo("logo_en", (("MURDER", 160, 760, 5, -24), ("on", 58, 560, 2, 160), ("CHRISTMAS", 116, 760, 3, 222), ("EVE", 116, 760, 3, 346)))),
}
for job in sys.argv[2:] or JOBS: JOBS[job]()
print("xong")
