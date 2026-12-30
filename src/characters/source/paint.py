"""Biến ảnh chụp nhân vật thành tranh: nền tối, nét cọ theo khối, vân toan, lớp véc-ni cũ. Cần numpy, scipy, Pillow.
Dùng cho ba bức chân dung gia đình trong hành lang cửa vườn và các tranh kể chuyện."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd


def load(path):
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255; return a[..., :3], a[..., 3:]


def save(path, a, **k): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path, **k)


def noise(shape, size, rng):
    """Nhiễu mịn, trung bình 0, lệch chuẩn 1."""
    h, w = shape; g = nd.zoom(rng.normal(size=(int(h / size) + 4, int(w / size) + 4)), size, order=3)[:h, :w]; return (g - g.mean()) / g.std()


def kuwahara(a, r):
    """Lọc Kuwahara: mảng màu phẳng như nhát cọ, mép vẫn sắc."""
    best, out = np.full(a.shape[:2], 1e9), np.zeros_like(a); n = r + 1; o = r / 2; L = a @ (.3, .59, .11)
    for sy in (-1, 1):
        for sx in (-1, 1):
            sh = (int(round(sy * o)), int(round(sx * o))); box = lambda q: nd.shift(nd.uniform_filter(q, n, mode="nearest"), sh, order=0, mode="nearest"); m = box(L); v = box(L * L) - m * m; k = v < best; best = np.where(k, v, best)
            for c in range(3): out[..., c] = np.where(k, box(a[..., c]), out[..., c])
    return out


def strokes(a, rng, length=14, size=1.6):
    """Vân cọ chạy dọc theo khối: tích phân nhiễu theo hướng ít đổi sáng nhất."""
    L = nd.gaussian_filter(a @ (.3, .59, .11), 1.5); gy, gx = np.gradient(L); J = [nd.gaussian_filter(q, 7) for q in (gx * gx, gx * gy, gy * gy)]; th = .5 * np.arctan2(2 * J[1], J[0] - J[2]) + np.pi / 2; flat = np.exp(-(J[0] + J[2]) * 4e3); th = th * (1 - flat) + flat * (noise(L.shape, 90, rng) * .5 + .9)
    n = nd.gaussian_filter(rng.normal(size=L.shape), size); h, w = L.shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); s = np.zeros_like(L); c, d = np.cos(th), np.sin(th)
    for k in range(-length, length + 1): s += nd.map_coordinates(n, (Y + d * k, X + c * k), order=1, mode="nearest")
    return (s - s.mean()) / s.std()


def backdrop(shape, rng, color=(.105, .082, .055), glow=(.40, .36), warm=1.0):
    """Nền tối kiểu tranh cũ, sáng nhẹ sau vai."""
    h, w = shape; Y, X = np.mgrid[0:h, 0:w]; r = np.hypot((X / w - glow[0]) * 1.0, (Y / h - glow[1]) * 1.15); g = np.exp(-(r / .48) ** 2)[..., None]; a = np.array(color) * (.38 + 1.25 * g) * (1 + .16 * noise(shape, 46, rng) + .10 * noise(shape, 17, rng))[..., None]; return np.clip(a * (warm, 1, 1 / warm), 0, 1)


def oil(a, rng, r=2, relief=.034, varnish=.55, crackle=.22, keep=.42):
    """Áp chất sơn dầu lên ảnh RGB. r: cỡ mảng màu; keep: phần chi tiết gốc giữ lại."""
    q = kuwahara(kuwahara(a, r), r); q = (1 - keep) * q + keep * a; s = strokes(q, rng); L = (q @ (.3, .59, .11))[..., None]; q = q * (1 + relief * s[..., None] * (1.3 - L)); lit = np.gradient(nd.gaussian_filter(s, .8), axis=0) - np.gradient(nd.gaussian_filter(s, .8), axis=1); q += (lit * .012)[..., None]
    h, w = L.shape[:2]; Y, X = np.mgrid[0:h, 0:w]; q *= (1 + .022 * np.sin(X * 2.1) * np.sin(Y * 2.1))[..., None]
    if crackle:
        n = 1100; P = rng.uniform(0, 1, (n, 2)) * (h, w); from scipy.spatial import cKDTree; W = np.stack((Y + 5 * noise((h, w), 14, rng), X + 5 * noise((h, w), 14, rng)), -1).reshape(-1, 2); d, _ = cKDTree(P).query(W, k=2); e = (d[:, 1] - d[:, 0]).reshape(h, w); q *= (1 - crackle * .32 * np.exp(-(e / .8) ** 2) * np.clip(.5 + .6 * noise((h, w), 60, rng), 0, 1))[..., None]
    yellow = np.array((1.03, .975, .80)); q = q * (1 - varnish) + (q * yellow) * varnish; v = np.hypot((X / w - .5) * 1.1, (Y / h - .48)); return np.clip(q * (1 - .55 * np.clip(v - .38, 0, 1) ** 1.3)[..., None], 0, 1)


def portrait(path, size, rng, color=(.105, .082, .055), zoom=1.0, top=.0):
    """Chân dung sơn dầu cỡ size từ ảnh chụp nền trong suốt."""
    a, m = load(path); w, h = size; k = max(w / a.shape[1], h / a.shape[0]) * zoom; big = lambda q: np.asarray(Image.fromarray((np.dstack((q[0], q[1])) * 255).astype(np.uint8)).resize((round(a.shape[1] * k), round(a.shape[0] * k)), Image.LANCZOS), np.float32) / 255; q = big((a, m)); y = round((q.shape[0] - h) * top); x = (q.shape[1] - w) // 2; q = q[y:y + h, x:x + w]
    m = q[..., 3:]; soft = nd.gaussian_filter(m[..., 0], 3)[..., None]; b = backdrop((h, w), rng, color); b *= 1 - .35 * nd.gaussian_filter(m[..., 0], 26)[..., None] * (1 - soft); return oil(q[..., :3] * m + b * (1 - m), rng)
