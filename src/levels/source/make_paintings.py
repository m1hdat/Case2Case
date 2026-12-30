"""Vẽ tám bức tranh treo tường kiểu sơn dầu xưa, xếp chung vào paintings.png (không dùng ảnh ngoài).
Chạy: python make_paintings.py <thư mục ra>. Cần numpy và Pillow. manor_kit.py lấy chỗ từng bức từ WIDE và TALL."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ATLAS = 2048
# (x, y, rộng, cao) của từng bức trong ảnh chung
WIDE = [(0, 0, 1024, 682), (1024, 0, 1024, 682), (0, 682, 1024, 682), (1024, 682, 1024, 682)]
TALL = [(512 * i, 1364, 512, 684) for i in range(4)]


# ---------- dụng cụ
class Scene:
    """Khung vẽ: toạ độ tính theo chiều cao tranh, y đi xuống, màu 0..1."""

    def __init__(self, w, h, seed):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        self.y, self.x = np.mgrid[0:h, 0:w] / h
        self.wide = w / h
        self.img = np.zeros((h, w, 3))

    def noise(self, beta=1.6, sx=1.0, sy=1.0, low=1.0):
        """Nhiễu 0..1. sx, sy: độ mau theo từng trục, nhỏ hơn 1 thì kéo dài theo trục đó."""
        f = np.fft.rfft2(self.rng.standard_normal((self.h, self.w)))
        ky, kx = np.meshgrid(np.fft.fftfreq(self.h) * self.h, np.fft.rfftfreq(self.w) * self.w / self.wide, indexing="ij")
        r = np.hypot(kx / sx, ky / sy)
        v = np.fft.irfft2(f * np.where(r < low, 0, 1 / np.maximum(r, 1) ** beta), s=(self.h, self.w))
        lo, hi = np.percentile(v, [1, 99])
        return np.clip((v - lo) / (hi - lo), 0, 1)

    def line(self, rough=1.7, peaks=0.0):
        """Đường gồ ghề 0..1 theo chiều ngang. peaks > 0 thì nhọn như đỉnh núi."""
        k = np.arange(self.w // 2 + 1)
        wave = lambda: np.fft.irfft(np.fft.rfft(self.rng.standard_normal(self.w)) * np.where(k < 1, 0, 1 / np.maximum(k, 1) ** rough), self.w)
        v = wave()
        v /= v.std()
        if peaks:
            n = wave()
            v = v * (1 - peaks) - peaks * 2.2 * np.abs(n / n.std())
        return (v - v.min()) / (v.max() - v.min())

    def sky(self, stops):
        ys, cs = zip(*stops)
        self.img = np.stack([np.interp(self.y, ys, [c[k] for c in cs]) for k in range(3)], -1)

    def over(self, mask, color):
        m = np.clip(mask, 0, 1)[..., None]
        self.img = self.img * (1 - m) + np.asarray(color) * m

    def shapes(self, draw, color, soft=0.0, light=None):
        """Tô các hình do draw(ảnh, tỉ lệ) vẽ ra; vẽ to gấp đôi rồi thu lại cho mịn."""
        k = 2 * self.h
        im = Image.new("L", (2 * self.w, 2 * self.h))
        draw(ImageDraw.Draw(im), k)
        m = np.asarray(im.resize((self.w, self.h), Image.BOX).filter(ImageFilter.GaussianBlur(soft * self.h)), float) / 255
        self.over(m, color if light is None else np.asarray(color) + np.asarray(light(m))[..., None] * .5)
        return m


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def soft(a, r):
    """Làm mờ Gauss, dùng được cho ảnh xám lẫn ảnh màu."""
    n = int(3 * r) + 1
    k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r))
    k /= k.sum()
    for axis in (0, 1):
        p = np.pad(a, [(n, n) if i == axis else (0, 0) for i in range(a.ndim)], mode="edge")
        a = sum(k[i] * np.take(p, range(i, a.shape[axis] + i), axis=axis) for i in range(2 * n + 1))
    return a


def oil(s, sizes=(17, 9, 4.5), detail=.055):
    """Tô lại bằng nét cọ: lớp lót cọ to, rồi cọ nhỏ dần ở chỗ còn sai nhiều. Nét đi dọc theo hình khối."""
    img, rng = np.clip(s.img, 0, 1), s.rng
    to8 = lambda c: tuple(int(v) for v in np.clip(np.asarray(c) * 255, 0, 255))
    out = Image.fromarray((soft(img, sizes[0] * .7) * 255).astype(np.uint8))
    drift = s.noise(2.2) * 2 * math.pi
    for level, r in enumerate(sizes):
        ref = soft(img, r * .38)
        gy, gx = np.gradient(soft(ref.mean(2), r * .55))
        strong = ramp(.0006, .003, np.hypot(gx, gy))
        angle = np.where(strong > .35, np.arctan2(gy, gx) + math.pi / 2, .35 * np.sin(drift))
        wrong = soft(np.abs(np.asarray(out, float) / 255 - ref).sum(2), r * .4)
        step = r * .58
        gx_, gy_ = np.meshgrid(np.arange(0, s.w, step), np.arange(0, s.h, step))
        at = np.column_stack([gx_.ravel(), gy_.ravel()]) + rng.uniform(-step / 2, step / 2, (gx_.size, 2))
        at = np.clip(at, 0, (s.w - 1, s.h - 1))
        rng.shuffle(at)
        d = ImageDraw.Draw(out)
        for x, y in at:
            i, j = int(y), int(x)
            if level and wrong[i, j] < detail:
                continue
            a = angle[i, j] + rng.normal(0, .16)
            c = ref[i, j] * (1 + rng.normal(0, .05)) + rng.normal(0, .010, 3)
            half = r * rng.uniform(.7, 1.7)
            u, v, q = math.cos(a), math.sin(a), r * .5
            x0, y0, x1, y1 = x - u * half, y - v * half, x + u * half, y + v * half
            fill = to8(c)
            d.line((x0, y0, x1, y1), fill=fill, width=max(1, round(r)))
            for ex, ey in ((x0, y0), (x1, y1)):
                d.ellipse((ex - q, ey - q, ex + q, ey + q), fill=fill)
            if r > 4:                                                              # sợi cọ: mép sáng, mép tối
                for off, k in ((-.34, 1.09), (.10, .95), (.36, .90)):
                    d.line((x0 - v * r * off, y0 + u * r * off, x1 - v * r * off, y1 + u * r * off), fill=to8(c * k), width=1)
    p = np.asarray(out, float) / 255
    lum = p.mean(2)
    p = p + (.45 * (lum - soft(lum, 1.6)))[..., None]                              # sơn đắp nổi
    weave = .5 + .25 * np.sin(np.arange(s.w) * 2.1)[None] + .25 * np.sin(np.arange(s.h) * 2.1)[:, None]
    p *= (.975 + .04 * weave)[..., None]
    edge = np.minimum(np.minimum(s.x, s.wide - s.x), np.minimum(s.y, 1 - s.y))
    p *= (.80 + .20 * ramp(0, .22, edge))[..., None]                               # mép tranh ám khói
    return np.clip(p * np.array((1.0, .955, .85)) * (.93 + .12 * s.noise(2.0))[..., None], 0, 1)   # dầu bóng ngả vàng


def ridge(s, base, height, color, haze, depth=.25, rough=1.45, grain=.10, peaks=0.0):
    """Một lớp núi: tối ở sống núi, nhạt dần vào sương ở chân."""
    top = base - height * s.line(rough, peaks)
    t = ramp(0, depth, s.y - top[None])
    c = np.asarray(color) * (1 - t[..., None]) + np.asarray(haze) * t[..., None]
    s.over(ramp(-.002, .002, s.y - top[None]), c * (1 + grain * (s.noise(1.2, .6, 1.5) - .5))[..., None])
    return top


def pine(d, k, x, y, h, rng, lean=.0):
    """Cây thông: thân mảnh, các tầng cành so le rủ xuống."""
    d.line((x * k, y * k, (x + lean * h) * k, (y - h) * k), fill=255, width=max(1, int(h * k * .022)))
    n = max(6, int(h * 60))
    for i in range(n):
        t = i / n
        cy, w = y - h * (.10 + .90 * t), h * .235 * (1 - t) ** .85 * rng.uniform(.72, 1.15)
        cx = x + lean * h * t
        for side in (-1, 1):
            w2, drop = w * rng.uniform(.75, 1.1), h * .055 * (1.15 - t)
            d.polygon([(cx * k, (cy - h * .035) * k), ((cx + side * w2) * k, (cy + drop) * k), ((cx + side * w2 * .55) * k, (cy + drop * .55) * k), (cx * k, (cy + h * .035) * k)], fill=255)


def clouds(s, lo, hi, dark, bright, beta=1.9, sun=(0, -1), stretch=1.8):
    """Mây có khối: phía hướng về nguồn sáng thì sáng lên."""
    n = s.noise(beta, 1 / stretch, stretch ** .5)
    m = ramp(lo, hi, n)
    n2 = soft(n, 6)
    gy, gx = np.gradient(n2)
    lit = np.clip(.5 + 34 * (gx * sun[0] + gy * sun[1]) * -1, 0, 1)
    s.over(m, np.asarray(dark) * (1 - lit[..., None]) + np.asarray(bright) * lit[..., None])
    return m


def mirror(s, level, dark=.72, tint=(.9, .97, 1.0), wave=.010):
    """Mặt nước từ mức level trở xuống soi cảnh phía trên."""
    n = s.noise(1.1, .22, 3.2) - .5
    depth = s.y - level
    src = level - depth * .92 + n * wave * (1 + depth * 9)
    sx = s.x + (s.noise(1.2, .3, 3) - .5) * depth * .10
    i, j = np.clip(src * s.h, 0, s.h - 1).astype(int), np.clip(sx * s.h, 0, s.w - 1).astype(int)
    s.over(ramp(-.001, .001, depth), s.img[i, j] * dark * np.array(tint) + np.clip(n - .30, 0, 1)[..., None] * .55 * s.img[int(level * s.h) - 20].mean(0))


# ---------- tranh ngang
def sunset(s):
    """Hoàng hôn trên dãy núi, thông ở tiền cảnh."""
    s.sky([(0, (.16, .19, .27)), (.22, (.33, .29, .33)), (.40, (.72, .45, .29)), (.52, (.96, .72, .40)), (1, (.95, .74, .45))])
    sun = np.hypot(s.x - .98, s.y - .50)
    s.img += (np.exp(-(sun / .16) ** 2) * .30 + np.exp(-(sun / .42) ** 2) * .12)[..., None] * np.array((1, .78, .45))
    clouds(s, .52, .74, (.34, .24, .27), (1.0, .66, .38), 1.8, (.1, 1), 3.2)
    s.over(ramp(.030, .026, sun), (1, .93, .70))
    ridge(s, .60, .25, (.47, .36, .38), (.88, .62, .42), .20, peaks=.65)
    ridge(s, .68, .20, (.34, .27, .30), (.72, .50, .38), .20, peaks=.4)
    ridge(s, .77, .17, (.22, .19, .22), (.48, .35, .30), .20)
    top = ridge(s, .90, .16, (.10, .10, .11), (.17, .14, .12), .30, 1.5)
    s.shapes(lambda d, k: [pine(d, k, x, top[int(x * s.h)] + .03, s.rng.uniform(.07, .16), s.rng) for x in np.sort(s.rng.uniform(.01, s.wide - .02, 34))], (.075, .075, .085))
    s.shapes(lambda d, k: [pine(d, k, x, 1.02, h, s.rng) for x, h in ((.07, .62), (.17, .44), (.27, .30), (1.40, .40), (1.47, .55))], (.035, .038, .045))


def lake(s):
    """Hồ giữa rừng thông lúc rạng sáng, một chiếc thuyền con."""
    s.sky([(0, (.42, .52, .60)), (.25, (.66, .70, .68)), (.46, (.95, .84, .66)), (1, (.95, .84, .66))])
    clouds(s, .50, .80, (.58, .60, .62), (.98, .88, .74), 2.0, (.5, .8), 3.5)
    ridge(s, .52, .34, (.50, .57, .63), (.86, .81, .71), .22, peaks=.7)
    ridge(s, .54, .16, (.38, .47, .50), (.80, .78, .68), .14)
    far = lambda d, k: [pine(d, k, x, .575, s.rng.uniform(.06, .12), s.rng) for x in np.linspace(0, s.wide, 60) + s.rng.uniform(-.01, .01, 60)]
    s.shapes(far, (.33, .42, .40), .0012)
    s.over(np.exp(-((s.y - .555) / .035) ** 2) * .55 * s.noise(1.6, .4, 2), (.93, .88, .76))
    s.shapes(lambda d, k: [pine(d, k, x, .60, h, s.rng) for x, h in zip(np.r_[s.rng.uniform(-.02, .42, 20), s.rng.uniform(1.14, 1.52, 17)], s.rng.uniform(.09, .30, 37))], (.13, .20, .17))
    s.shapes(lambda d, k: [pine(d, k, x, .605, h, s.rng) for x, h in ((.03, .52), (.12, .44), (.22, .33), (1.33, .36), (1.43, .47))], (.07, .11, .10))
    mirror(s, .605)
    s.over(np.exp(-((s.y - .608) / .005) ** 2) * .40 * s.noise(1.3, .3, 2), (.93, .88, .76))
    boat = lambda d, k: (d.polygon([(a * k, b * k) for a, b in ((.80, .742), (.835, .762), (.945, .762), (.985, .738), (.965, .775), (.94, .786), (.845, .786), (.82, .775))], fill=255), d.ellipse((.872 * k, .682 * k, .892 * k, .704 * k), fill=255),
                         d.polygon([(a * k, b * k) for a, b in ((.868, .766), (.866, .716), (.882, .702), (.900, .716), (.905, .766))], fill=255), d.line((.89 * k, .73 * k, .985 * k, .80 * k), fill=255, width=int(.004 * k)))
    s.over(np.exp(-((s.x - .89) / .085) ** 2 - ((s.y - .815) / .026) ** 2) * .55, (.10, .13, .13))
    s.shapes(boat, (.11, .09, .08))
    s.shapes(lambda d, k: [d.line((x * k, 1.01 * k, (x + s.rng.normal(0, .025)) * k, (1.01 - h) * k), fill=255, width=2) for x, h in zip(np.r_[s.rng.uniform(0, .55, 160), s.rng.uniform(1.25, 1.5, 60)], s.rng.uniform(.03, .15, 220))], (.10, .12, .07))


def storm(s):
    """Thuyền buồm lớn trong cơn bão, một khoảng trời sáng sau lưng."""
    s.sky([(0, (.12, .15, .17)), (.3, (.27, .32, .33)), (.62, (.62, .60, .49)), (1, (.62, .60, .49))])
    glow = np.exp(-((s.x - .60) / .42) ** 2 - ((s.y - .42) / .24) ** 2)
    s.img += glow[..., None] * np.array((.42, .36, .20))
    clouds(s, .44, .72, (.13, .16, .18), (.62, .58, .47), 1.75, (.2, .7), 1.8)
    clouds(s, .62, .84, (.09, .11, .13), (.42, .42, .37), 1.9, (.2, .7), 1.5)
    sea = lambda base, amp, color, crest, seed: _wave(s, base, amp, color, crest, seed)
    sea(.60, .012, (.20, .27, .27), (.62, .62, .52), 1)
    sea(.645, .024, (.16, .23, .24), (.62, .64, .56), 2)
    ship(s, .64, .70, .50, math.radians(-7))
    sea(.70, .040, (.12, .19, .20), (.68, .70, .62), 3)
    sea(.80, .055, (.085, .145, .155), (.72, .74, .67), 4)
    sea(.92, .070, (.05, .095, .105), (.70, .73, .67), 5)


def _wave(s, base, amp, color, crest, seed):
    x = s.x[0]
    r = np.random.default_rng(seed)
    f, p = 5.2 / (1 + 14 * amp), r.uniform(0, 6)
    u = x * f + .35 * np.sin(x * f * .7 + p * 2) + p
    top = base - amp * (1 - np.abs(np.sin(u * math.pi / 1.6))) ** 1.4 - amp * .28 * s.line(1.4)
    depth = s.y - top[None]
    body = np.asarray(color) * (1 + .55 * (s.noise(1.3, .35, 1.8) - .5))[..., None] + np.asarray(crest) * (.34 * np.exp(-np.clip(depth, 0, 1) / (amp * .55 + .004)))[..., None]
    s.over(ramp(-.0015, .0015, depth), body)
    foam = np.exp(-(np.clip(depth, 0, 1) / (amp * .16 + .0022)) ** 1.3) * (depth > -.001) * ramp(.42, .68, s.noise(1.0, .6, 2.2))
    s.over(foam * .85, np.asarray(crest) * 1.2)
    s.over(ramp(.74, .92, s.noise(1.0, .3, 3.0)) * ramp(0, amp * 1.6, depth) * .30, crest)


def ship(s, cx, cy, size, tilt):
    ct, st = math.cos(tilt), math.sin(tilt)
    at = lambda x, y: (cx + size * (x * ct - y * st), cy + size * (x * st + y * ct))
    pts = lambda k, q: [(a * k, b * k) for a, b in (at(*v) for v in q)]
    rope = lambda d, k: [d.line(pts(k, q), fill=255, width=max(1, int(w * size * k))) for q, w in ROPES]
    s.shapes(rope, (.13, .11, .09))
    for row in SAILS:
        for (x0, x1, y0, y1, puff) in row:
            n = np.linspace(0, 1, 9)
            quad = [(x0 + (x1 - x0) * t, y0 + .010 * math.sin(math.pi * t)) for t in n] + [(x1 + .010 + puff * math.sin(math.pi * t) * .55, y0 + (y1 - y0) * t) for t in n] + [(x1 + .012 - (x1 - x0 + .024) * t, y1 - .026 * math.sin(math.pi * t)) for t in n] + [(x0 - .012 + puff * math.sin(math.pi * t) * .35, y1 + (y0 - y1) * t) for t in n]
            shade = .70 + .25 * (x0 + .5)
            m = s.shapes(lambda d, k: d.polygon(pts(k, quad), fill=255), np.array((.86, .79, .62)) * shade)
            c = at((x0 + x1) / 2 - .02, y0 + (y1 - y0) * .75)
            s.over(m * np.exp(-((s.x - c[0]) / (size * (x1 - x0) * .55)) ** 2 - ((s.y - c[1]) / (size * (y1 - y0) * .5)) ** 2) * .45, (.40, .36, .30))
    s.shapes(lambda d, k: [d.polygon(pts(k, q), fill=255) for q in (((.50, -.20), (.80, -.30), (.52, -.62)), ((.50, -.16), (.68, -.22), (.51, -.44)))], (.74, .67, .52))
    s.shapes(lambda d, k: d.polygon(pts(k, HULL), fill=255), (.16, .10, .07))
    s.shapes(lambda d, k: d.line(pts(k, ((-.56, -.075), (-.3, -.035), (.2, -.03), (.53, -.085))), fill=255, width=int(.022 * size * k)), (.74, .62, .38))
    s.shapes(lambda d, k: [d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])], fill=255) for p, q in (pts(k, ((x - .010, -.052), (x + .010, -.028))) for x in np.linspace(-.42, .40, 10))], (.08, .05, .04))
    s.shapes(lambda d, k: [d.polygon(pts(k, ((x, -y), (x - .15, -y - .015), (x - .10, -y + .012), (x - .16, -y + .035), (x, -y + .035))), fill=255) for x, y in ((-.30, .93), (.02, 1.08), (.33, .95))], (.56, .16, .12))


HULL = [(-.62, -.17), (-.60, -.02), (-.54, .07), (.38, .08), (.50, .00), (.58, -.13), (.50, -.11), (.20, -.06), (-.28, -.065), (-.36, -.12), (-.50, -.14)]
SAILS = [[(x - .115 * k, x + .115 * k, y0, y1, .05) for y0, y1, k in rows] for x, rows in ((-.30, ((-.84, -.66, .62), (-.65, -.42, .88), (-.41, -.17, 1.0))), (.02, ((-.98, -.79, .66), (-.78, -.50, .98), (-.49, -.16, 1.18))), (.33, ((-.86, -.68, .62), (-.67, -.43, .90), (-.42, -.17, 1.04))))]
ROPES = [([(x, 0), (x, -h)], .016) for x, h in ((-.30, .94), (.02, 1.09), (.33, .96))] + [([(.50, -.10), (.86, -.30)], .014)] + [([(x, -h), (x + a, -.06)], .003) for x, h in ((-.30, .9), (.02, 1.05), (.33, .92)) for a in (-.16, -.10, .10, .16)] + [([(.33, -.92), (.86, -.30)], .003), ([(.02, -1.05), (.33, -.70)], .003), ([(-.30, -.9), (.02, -.72)], .003)]


def autumn(s):
    """Đường làng mùa thu, mái nhà tranh sáng đèn."""
    s.sky([(0, (.47, .55, .60)), (.28, (.76, .74, .66)), (.50, (.96, .84, .60)), (1, (.9, .8, .6))])
    clouds(s, .50, .78, (.62, .60, .58), (1.0, .90, .72), 2.0, (.6, .7), 2.4)
    ridge(s, .55, .13, (.52, .53, .52), (.80, .72, .55), .10, peaks=.4)
    ridge(s, .60, .07, (.44, .42, .30), (.70, .58, .34), .10, 2.0)
    ground = np.stack([np.interp(s.y, (.57, .72, 1), v) for v in ((.70, .52, .30), (.57, .42, .25), (.27, .20, .13))], -1)
    s.over(ramp(.572, .580, s.y + .008 * s.noise(2)), ground * (1 + .5 * (s.noise(1.1, .5, 2.4) - .5))[..., None])
    t = np.clip((s.y - .575) / .425, 0, 1)
    mid, half = .83 + .10 * np.sin(t * 4.4) * (1 - t) - .16 * t ** 1.5, .010 + .29 * t ** 1.35
    lane = ramp(1.0, .82, np.abs(s.x - mid) / half + .10 * (s.noise(1.3) - .5))
    s.over(lane * (s.y > .575), np.stack([np.interp(t, (0, 1), v) for v in ((.86, .56), (.74, .44), (.54, .31))], -1) * (1 + .4 * (s.noise(1.0, .4, 2.6) - .5))[..., None])
    s.over(np.exp(-((np.abs(s.x - mid) / half - .45) / .10) ** 2) * (s.y > .59) * .35, (.36, .27, .18))
    cot = lambda q: (lambda d, k: d.polygon([(a * k, b * k) for a, b in q], fill=255))
    s.shapes(cot(((1.02, .645), (1.02, .555), (1.245, .555), (1.245, .645))), (.80, .72, .58))
    s.shapes(cot(((1.17, .645), (1.17, .555), (1.245, .555), (1.245, .645))), (.58, .50, .40))
    s.shapes(cot(((.995, .562), (1.045, .482), (1.215, .482), (1.27, .562))), (.42, .30, .19))
    s.shapes(lambda d, k: d.rectangle((1.175 * k, .445 * k, 1.200 * k, .50 * k), fill=255), (.50, .32, .25))
    s.shapes(lambda d, k: [d.rectangle((x * k, .583 * k, (x + .024) * k, .612 * k), fill=255) for x in (1.045, 1.125)], (1.0, .78, .36))
    s.shapes(lambda d, k: d.rectangle((1.084 * k, .588 * k, 1.107 * k, .645 * k), fill=255), (.30, .20, .13))
    smoke = np.exp(-((s.x - 1.19 - .05 * np.sin((.45 - s.y) * 13) - .16 * (.45 - s.y)) / (.010 + .09 * np.clip(.45 - s.y, 0, 1))) ** 2) * ramp(.12, .36, s.y) * (s.y < .447)
    s.over(smoke * .42, (.90, .88, .84))
    for x, y, h, tone in ((1.44, .70, .56, 0), (.30, .635, .34, 1), (.475, .60, .22, 2), (.03, .80, .82, 0), (.66, .585, .13, 1)):
        tree(s, x, y, h, tone)
    s.shapes(lambda d, k: [d.line((x * k, (.70 + .30 * (.52 - x)) * k, x * k, (.645 + .22 * (.52 - x)) * k), fill=255, width=int(k * (.004 + .008 * (.52 - x)))) for x in np.linspace(.12, .52, 9)] + [d.line((.10 * k, (.75 + o) * k, .53 * k, (.655 + o * .5) * k), fill=255, width=int(k * .004)) for o in (.0, .035)], (.26, .19, .13))
    fall = s.rng.uniform((0, .72), (s.wide, 1), (900, 2))
    for tone, c in enumerate(((.80, .42, .14), (.66, .25, .10), (.86, .62, .22))):
        s.shapes(lambda d, k: [d.ellipse(((a - r) * k, (b - r * .5) * k, (a + r) * k, (b + r * .5) * k), fill=255) for (a, b), r in zip(fall[tone::3], .002 + .006 * (fall[tone::3, 1] - .7))], c)


def tree(s, x, y, h, tone):
    """Cây lá vàng: thân chẻ nhánh, tán gồm nhiều cụm lá có phía sáng phía tối."""
    r = s.rng

    def branch(d, k, a, b, ang, l, w):
        e, f = a + math.sin(ang) * l, b - math.cos(ang) * l
        d.line((a * k, b * k, e * k, f * k), fill=255, width=max(1, int(w * k)))
        if l > h * .045:
            for q in (-1, 1):
                branch(d, k, e, f, ang + q * r.uniform(.25, .60), l * r.uniform(.62, .80), w * .62)

    s.shapes(lambda d, k: branch(d, k, x, y, r.uniform(-.06, .06), h * .33, h * .055), (.17, .12, .09))
    leaf = np.array(((.52, .26, .12), (.62, .44, .17), (.57, .33, .14))[tone])
    n = int(240 + 900 * h)
    a, q = r.uniform(0, 2 * math.pi, n), np.sqrt(r.uniform(0, 1, n))
    px, py = x + np.cos(a) * q * h * .40 * (1 + .18 * np.sin(a * 5)), y - h * .70 + np.sin(a) * q * h * .32 * (1 + .15 * np.cos(a * 4))
    light = (px - x) / (h * .4) * .35 - (py - (y - h * .70)) / (h * .32) * .65
    order = np.argsort(light + r.normal(0, .35, n))
    for part, shade in zip(np.array_split(order, 5), (.36, .62, .90, 1.22, 1.55)):
        s.shapes(lambda d, k: [d.ellipse(((px[i] - m) * k, (py[i] - m * .8) * k, (px[i] + m) * k, (py[i] + m * .8) * k), fill=255) for i, m in zip(part, h * r.uniform(.012, .042, len(part)))], np.clip(leaf * shade, 0, 1))


# ---------- tranh dọc
def flowers(s):
    """Tĩnh vật bình hoa trên nền tối."""
    r, w = s.rng, s.wide
    s.sky([(0, (.10, .075, .055)), (1, (.13, .09, .06))])
    s.img += (np.exp(-((s.x - w * .40) / .34) ** 2 - ((s.y - .42) / .36) ** 2) * .16)[..., None] * np.array((1, .80, .52))
    s.img *= (1 + .35 * (s.noise(1.8) - .5))[..., None]
    s.over(ramp(.835, .842, s.y), np.stack([np.interp(s.y, (.84, 1), v) for v in ((.36, .15), (.22, .09), (.13, .055))], -1) * (1 + .5 * (s.noise(1.2, .3, 3) - .5))[..., None])
    s.over(np.exp(-((s.x - w * .60) / .20) ** 2 - ((s.y - .905) / .028) ** 2) * .75, (.05, .035, .025))
    cx = w * .5
    prof_y, prof_r = (.56, .585, .62, .69, .76, .83, .868, .885), (.075, .062, .070, .118, .135, .105, .068, .074)
    rad = np.interp(s.y, prof_y, prof_r)
    u = (s.x - cx) / rad
    m = ramp(1.0, .97, np.abs(u)) * (s.y > .56) * (s.y < .887)
    lit = np.clip(.95 - .75 * (u + .35) ** 2 - .25 * np.clip(u, 0, 1), .06, 1)
    pattern = ramp(.35, .7, np.sin(np.arcsin(np.clip(u, -1, 1)) * 5 + 3 * np.sin(s.y * 55)) * np.sin(s.y * 88)) * (s.y > .63) * (s.y < .83)
    s.over(m, (np.array((.74, .77, .76)) * (1 - pattern[..., None]) + np.array((.16, .25, .47)) * pattern[..., None]) * lit[..., None])
    s.over(m * np.exp(-((u + .46) / .10) ** 2 - ((s.y - .70) / .055) ** 2) * .85, (1, .98, .92))
    for _ in range(150):                                                           # lá
        a, l = r.uniform(-math.pi, math.pi), r.uniform(.10, .33)
        x, y = cx + math.sin(a) * l * .82, .37 - math.cos(a) * l * .85
        if y < .60:
            petal(s, x, y, r.uniform(.035, .075), r.uniform(.012, .022), a + r.normal(0, .5), np.array((.17, .25, .12)) * r.uniform(.45, 1.35))
    blooms = [(0, .33, .098, 0), (-.16, .37, .080, 1), (.165, .40, .082, 2), (-.075, .20, .076, 3), (.10, .225, .078, 1), (.02, .49, .070, 2), (-.20, .245, .056, 2), (.215, .285, .055, 0), (-.13, .505, .056, 0), (.15, .53, .050, 3), (.005, .105, .054, 2), (-.235, .455, .044, 3), (.135, .115, .040, 3), (-.125, .095, .036, 1)]
    for x, y, q, kind in sorted(blooms, key=lambda b: -abs(b[0]) - abs(b[1] - .33)):
        bloom(s, cx + x, y, q, kind)
    for x, y, q in ((cx - .23, .905, .030), (cx + .20, .930, .024), (cx + .26, .895, .018)):
        petal(s, x, y, q, q * .55, r.uniform(0, 3), np.array((.86, .52, .46)))


def petal(s, x, y, length, half, angle, color):
    t = np.linspace(0, 2 * math.pi, 22)
    a, b = np.cos(t) * length, np.sin(t) * half * (1 - .25 * np.cos(t))
    c, q = math.cos(angle - math.pi / 2), math.sin(angle - math.pi / 2)
    box = (slice(max(0, int((y - length) * s.h) - 3), int((y + length) * s.h) + 4), slice(max(0, int((x - length) * s.h) - 3), int((x + length) * s.h) + 4))
    u, v = (s.x[box] - x) * c + (s.y[box] - y) * q, -(s.x[box] - x) * q + (s.y[box] - y) * c
    d = np.hypot(u / length, v / half)
    m = ramp(1.06, .92, d)[..., None]
    shade = (1.10 - .45 * d ** 2 - .30 * (v / half) * np.sign(q if abs(q) > .01 else 1) * .6)[..., None]
    s.img[box] = s.img[box] * (1 - m) + np.clip(np.asarray(color) * shade, 0, 1) * m


def bloom(s, x, y, size, kind):
    """Một đoá hoa: nhiều vòng cánh, vòng ngoài tối, vòng trong sáng dần."""
    r = s.rng
    color = np.array(((.90, .58, .54), (.93, .86, .74), (.74, .16, .14), (.92, .66, .26))[kind])
    s.over(np.exp(-(np.hypot(s.x - x - size * .15, s.y - y - size * .2) / (size * 1.15)) ** 2) * .55, (.05, .04, .03))
    for ring in range(5):
        k = 1 - ring * .20
        n = (11, 9, 8, 6, 4)[ring]
        off = r.uniform(0, 6)
        for i in range(n):
            a = off + i * 2 * math.pi / n + r.normal(0, .10)
            up = -math.cos(a) * .10 - math.sin(a) * .06
            tone = .52 + .13 * ring + up + r.normal(0, .03)
            petal(s, x + math.sin(a) * size * k * .52, y - math.cos(a) * size * k * .50, size * .46 * (k * .7 + .3), size * .30 * (k * .6 + .4), a, np.clip(color * tone * 1.25, 0, 1))
    if kind in (1, 3):
        petal(s, x, y, size * .17, size * .15, 0, np.array((.52, .33, .10)))


def tower(s):
    """Phế tích tháp canh trên vách đá dưới trăng."""
    r, w = s.rng, s.wide
    s.sky([(0, (.055, .085, .12)), (.45, (.17, .24, .27)), (.75, (.33, .38, .36)), (1, (.2, .24, .24))])
    moon = np.hypot(s.x - w * .70, s.y - .22)
    s.img += (np.exp(-(moon / .10) ** 2) * .34 + np.exp(-(moon / .30) ** 2) * .24)[..., None] * np.array((.92, .95, .82))
    s.over(ramp(.050, .046, moon), np.array((.97, .96, .84)) * (.90 + .14 * s.noise(1.6))[..., None])
    n = s.noise(1.8, .55, 1.6)
    lit = np.exp(-(moon / .26) ** 2)[..., None]
    s.over(ramp(.50, .78, n) * .85, np.array((.12, .16, .19)) * (1 - lit) + np.array((.74, .77, .68)) * lit)
    ridge(s, .74, .12, (.17, .22, .24), (.36, .41, .39), .12)
    ridge(s, .80, .09, (.12, .16, .17), (.32, .37, .35), .12)
    crag = lambda x: .985 - .40 * np.exp(-((x - w * .36) / .26) ** 2) - .05 * np.exp(-((x - w * .62) / .07) ** 2) - .04 * np.exp(-((x - w * .12) / .06) ** 2)
    top = crag(s.x[0]) - .035 * s.line(1.3) + .015
    rock = s.noise(1.15, 1.7, .6)
    s.over(ramp(-.002, .002, s.y - top[None]), (np.array((.050, .060, .066)) + np.array((.22, .25, .22)) * (ramp(.55, .95, rock) * ramp(.30, 0, s.y - top[None]))[..., None]))
    bx, by = w * .36, .60
    P = lambda k, q: [((bx + a) * k, (by + b) * k) for a, b in q]
    body = [(-.105, .05), (-.098, -.27), (-.088, -.30), (-.070, -.285), (-.062, -.325), (-.040, -.335), (-.030, -.300), (-.008, -.292), (.004, -.245), (.024, -.235), (.034, -.190), (.052, -.180), (.060, -.150), (.082, -.140), (.090, .05)]
    s.shapes(lambda d, k: d.polygon(P(k, body), fill=255), (.085, .098, .105))
    s.shapes(lambda d, k: d.polygon(P(k, [(.028, .05), (.030, -.185), (.052, -.180), (.060, -.150), (.082, -.140), (.090, .05)]), fill=255), (.27, .30, .28))
    s.shapes(lambda d, k: d.polygon(P(k, [(.090, .05), (.092, -.055), (.112, -.075), (.135, -.050), (.150, -.058), (.172, -.018), (.185, .06)]), fill=255), (.13, .15, .155))
    lancet = lambda d, k: [(d.rectangle([*P(k, [(x - q, y)])[0], *P(k, [(x + q, y + 4.2 * q)])[0]], fill=255), d.polygon(P(k, [(x - q, y), (x - q * .7, y - q * 1.1), (x, y - q * 2.0), (x + q * .7, y - q * 1.1), (x + q, y)]), fill=255)) for x, y, q in ((-.040, -.215, .013), (-.046, -.105, .015))]
    s.shapes(lancet, (.36, .42, .40))
    joints = (np.abs(((s.y * 62) % 1) - .5) > .43) | (np.abs(((s.x * 34 + .5 * (np.floor(s.y * 62) % 2)) % 1) - .5) > .46)
    s.over(joints * (np.abs(s.x - bx) < .10) * (s.y > by - .25) * (s.y < by + .03) * .28, (.03, .035, .04))
    s.over(np.exp(-((s.y - .86 - .05 * (s.noise(1.8, .4, 1.5) - .5)) / .065) ** 2) * s.noise(1.7, .35, 1.8) * .75, (.50, .55, .52))

    def bare(d, k, x, y, a, l, q):
        e, f = x + math.sin(a) * l, y - math.cos(a) * l
        d.line((x * k, y * k, e * k, f * k), fill=255, width=max(1, int(q * k)))
        if l > .012:
            for t in (-1, 1):
                bare(d, k, e, f, a + t * r.uniform(.2, .62) + .05, l * r.uniform(.62, .82), q * .66)

    s.shapes(lambda d, k: (bare(d, k, w * .86, .99, -.16, .135, .017), bare(d, k, w * .08, .93, .12, .075, .010)), (.030, .036, .042))
    s.shapes(lambda d, k: [d.line([((x - q) * k, (y - q * .45) * k), (x * k, y * k), ((x + q) * k, (y - q * .5) * k)], fill=255, width=2) for x, y, q in ((.47, .33, .012), (.50, .355, .009), (.44, .37, .008), (.53, .30, .007))], (.05, .06, .07))


def waterfall(s):
    """Thác nước đổ giữa hai vách núi."""
    r, w = s.rng, s.wide
    s.sky([(0, (.50, .57, .60)), (.30, (.86, .80, .66)), (1, (.86, .80, .66))])
    clouds(s, .46, .76, (.56, .58, .60), (1.0, .92, .76), 1.9, (.5, .8), 1.8)
    ridge(s, .34, .18, (.52, .58, .60), (.80, .78, .68), .14)
    rock = s.noise(1.2, 2.4, .55)
    band = s.noise(1.5, .35, 2.4)
    fall_x = w * .52
    for side, edge, top_y, base in ((-1, .13, .22, (.27, .24, .20)), (1, .12, .16, (.36, .30, .23))):
        wall = fall_x + side * (edge * (.55 + .75 * s.y ** 1.4) + .045 * (soft(rock, 8) - .5))
        top = top_y + .05 * s.line(1.6) + .10 * np.exp(-np.abs(s.x[0] - fall_x) / .10)
        m = ramp(0, .004, (s.x - wall) * side) * ramp(-.002, .003, s.y - top[None])
        face = np.asarray(base) * (.45 + 1.15 * rock * (.55 + .6 * band))[..., None] * (1.25 - .75 * s.y)[..., None]
        s.over(m, face)
        s.over(m * ramp(.05, .0, s.y - top[None]) * .8, (.24, .27, .13))
    back = (np.abs(s.x - fall_x) < .15) * ramp(.30, .31, s.y)
    s.over(back * (s.img.mean(2) > .5), np.array((.17, .16, .14)) * (.6 + .9 * rock)[..., None])
    lip = .285
    half = .036 + .030 * (s.y - lip) + .012 * (s.noise(1.4, 2.5, .35) - .5)
    streak = s.noise(1.0, 3.2, .16)
    water = ramp(1.0, .72, np.abs(s.x - fall_x - .010 * np.sin(s.y * 11)) / half) * ramp(lip, lip + .012, s.y) * (s.y < .84)
    s.over(water * (.72 + .28 * streak), np.array((.80, .85, .85)) * (.72 + .36 * streak)[..., None])
    s.over(ramp(.815, .825, s.y), np.array((.17, .24, .24)) * (1 + .9 * (s.noise(1.1, .3, 2.8) - .45))[..., None] + (np.exp(-((s.x - fall_x) / .10) ** 2) * ramp(1.0, .82, s.y) * .34)[..., None])
    mist = np.exp(-((s.x - fall_x) / .19) ** 2 - ((s.y - .80) / .085) ** 2) * (.45 + .6 * s.noise(1.9))
    s.over(mist, (.86, .88, .85))
    s.shapes(lambda d, k: [pine(d, k, x, y, h, r) for x, y, h in ((.05, .27, .15), (.11, .255, .20), (.165, .27, .13), (.20, .29, .10), (.55, .20, .13), (.60, .185, .19), (.66, .19, .15), (.71, .19, .21), (.505, .235, .08))], (.12, .16, .11))
    s.shapes(lambda d, k: [d.ellipse(((x - q) * k, (y - q * .55) * k, (x + q) * k, (y + q * .62) * k), fill=255) for x, y, q in ((.10, .90, .075), (.22, .955, .070), (.02, .97, .09), (.60, .90, .055), (.70, .945, .085), (.52, .985, .050))], (.115, .105, .09))
    s.shapes(lambda d, k: [d.ellipse(((x - q) * k, (y - q * .4) * k, (x + q * .7) * k, (y + q * .1) * k), fill=255) for x, y, q in ((.095, .882, .050), (.215, .938, .046), (.60, .886, .036), (.70, .925, .055))], (.36, .33, .26), .004)
    s.shapes(lambda d, k: [pine(d, k, x, 1.03, h, r) for x, h in ((-.005, .42), (.075, .27), (.745, .36))], (.055, .070, .055))


def stag(s):
    """Hươu đực đứng trên sườn đồi trong sương sớm."""
    r, w = s.rng, s.wide
    s.sky([(0, (.36, .41, .45)), (.30, (.70, .66, .58)), (.52, (.93, .80, .58)), (1, (.9, .78, .56))])
    clouds(s, .46, .76, (.42, .43, .45), (.98, .84, .62), 1.9, (.4, .8), 2.0)
    ridge(s, .58, .34, (.42, .44, .47), (.80, .71, .55), .24, peaks=.6)
    ridge(s, .64, .16, (.33, .34, .34), (.74, .65, .49), .16)
    s.over(np.exp(-((s.y - .60) / .05) ** 2) * s.noise(1.7, .3, 2.0) * .8, (.92, .83, .66))
    top = .785 - .075 * np.exp(-((s.x[0] - w * .50) / .25) ** 2) + .012 * s.line(1.4)
    heath = s.noise(1.05, .7, 1.4)
    s.over(ramp(-.002, .002, s.y - top[None]), (np.array((.24, .17, .10)) + np.array((.26, .16, .10)) * heath[..., None]) * (1.15 - .85 * ramp(0, .25, s.y - top[None]))[..., None])
    bx, by, z = w * .485, .725, .40
    P = lambda k, q: [((bx + a * z) * k, (by + b * z) * k) for a, b in q]
    body = [(-.40, -.60), (-.30, -.665), (-.12, -.655), (.05, -.665), (.17, -.70), (.245, -.80), (.295, -.915), (.335, -.965), (.395, -.975), (.455, -.930), (.520, -.905), (.530, -.880), (.505, -.862), (.440, -.862), (.405, -.838), (.375, -.76), (.335, -.64), (.290, -.52), (.225, -.445), (.10, -.415), (-.08, -.405), (-.22, -.425), (-.34, -.42), (-.425, -.47), (-.435, -.55)]
    legs = [[(-.42, -.52), (-.33, -.42), (-.355, -.27), (-.335, -.20), (-.345, .0), (-.385, .0), (-.375, -.20), (-.405, -.285), (-.395, -.38)], [(-.30, -.46), (-.21, -.42), (-.255, -.25), (-.225, -.19), (-.245, .02), (-.285, .02), (-.265, -.18), (-.300, -.26)],
            [(.13, -.46), (.235, -.45), (.205, -.24), (.205, -.02), (.170, -.02), (.165, -.24)], [(.20, -.48), (.30, -.50), (.285, -.27), (.300, .02), (.262, .02), (.245, -.26)]]
    far, near = np.array((.20, .13, .085)), np.array((.30, .19, .115))
    for q, c in ((legs[0], far), (legs[2], far)):
        s.shapes(lambda d, k: d.polygon(P(k, q), fill=255), c)
    m = s.shapes(lambda d, k: [d.polygon(P(k, q), fill=255) for q in (body, legs[1], legs[3], [(-.42, -.60), (-.47, -.56), (-.455, -.47), (-.42, -.50)], [(.325, -.955), (.255, -.985), (.225, -.965), (.275, -.930), (.33, -.925)])], near)
    m = soft(m, 1.0)
    gy, gx = np.gradient(soft(m, 5))
    s.over(np.clip((gy * .9 - gx * .5) * 26, 0, 1) * m * .85, (.86, .62, .36))
    s.over(np.clip(-gy * 26, 0, 1) * m * .55, (.12, .08, .055))
    s.over(m * np.exp(-((s.x - bx - .325 * z) / .035) ** 2 - ((s.y - by + .68 * z) / .055) ** 2) * .5, (.20, .13, .085))

    def antler(d, k, side):
        base = (.345 + side * .012, -.965)
        beam = [(0, 0), (-.045 + side * .03, -.11), (-.055 + side * .10, -.22), (-.005 + side * .15, -.32), (.05 + side * .17, -.39)]
        q = [(base[0] + a, base[1] + b) for a, b in beam]
        for i, (a, b) in enumerate(zip(q, q[1:])):
            d.line(P(k, (a, b)), fill=255, width=max(2, int((.024 - .004 * i) * z * k)))
        for i, (dx, dy) in ((0, (.13, -.055)), (1, (.12, -.085)), (2, (.10, -.105)), (3, (-.05, -.11)), (4, (.07, -.07)), (4, (-.005, -.085))):
            d.line(P(k, (q[i], (q[i][0] + dx * .5, q[i][1] + dy * .35), (q[i][0] + dx, q[i][1] + dy))), fill=255, width=max(2, int(.013 * z * k)))

    s.shapes(lambda d, k: antler(d, k, -1), (.27, .20, .14))
    s.shapes(lambda d, k: antler(d, k, 1), (.42, .31, .20))
    s.shapes(lambda d, k: d.ellipse([*P(k, [(.398, -.940)])[0], *P(k, [(.418, -.918)])[0]], fill=255), (.05, .035, .03))
    blades = r.uniform((0, -.005), (w, .25), (900, 2))
    for part, c in zip(np.array_split(blades, 3), ((.42, .28, .15), (.28, .17, .13), (.17, .11, .08))):
        s.shapes(lambda d, k: [d.line((x * k, (top[int(x * s.h)] + y + .012) * k, (x + r.normal(0, .008)) * k, (top[int(x * s.h)] + y - r.uniform(.006, .030) * (1 + 4 * y)) * k), fill=255, width=2) for x, y in part], c)
    s.over(np.exp(-((s.y - .74 - .04 * (s.noise(1.8, .4, 1.5) - .5)) / .030) ** 2) * s.noise(1.6, .35, 2.0) * .42, (.90, .80, .62))


PICTURES = [*zip(WIDE, (sunset, lake, storm, autumn)), *zip(TALL, (flowers, tower, waterfall, stag))]


def paint(number):
    (_, _, w, h), draw = PICTURES[number]
    s = Scene(w, h, 1938 + number)
    draw(s)
    return oil(s) if w > h else oil(s, (11, 6, 3.4))


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    atlas = np.zeros((ATLAS, ATLAS, 3))
    with ProcessPoolExecutor() as pool:
        for ((x, y, w, h), _), picture in zip(PICTURES, pool.map(paint, range(len(PICTURES)))):
            atlas[y:y + h, x:x + w] = picture
    Image.fromarray((atlas * 255 + .5).astype(np.uint8)).save(os.path.join(sys.argv[1], "paintings.png"))
