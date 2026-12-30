"""Vẽ tranh kể chuyện: ảnh chụp cảnh dựng trong game + chân dung nhân vật, chỉnh sáng rồi phủ chất sơn dầu.
Chạy: python make_story.py <thư mục ảnh cảnh> <thư mục ra> [tên tranh...]. Cần numpy, scipy, Pillow."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(ROOT, "characters", "source"))
import paint, make_busts

SIZE = (1600, 900)
# Mỗi tranh: cảnh nền; mờ: độ nhoè nền; sáng: hệ số sáng; gam: < 1 làm sáng vùng tối; ám: màu nhân cả tranh; tối: độ tối góc
# cắt: phần ảnh nền được dùng (trái, trên, phải, dưới); fade: độ dài phần chân dung tan vào nền ở đáy
# người: [(chân dung, vị trí ngang 0..1, cao so với khung, lật, màu ánh sáng)]
PICTURES = {
    "title": dict(bg="title", gain=1.25, gamma=.86, keep=.72, dark=.35),
    "simeon": dict(bg="fire_simeon", blur=5, gain=.78, dark=.6, people=[("simeon_calm", .36, 1.02, False, (1.06, .90, .72))]),
    "johnson": dict(bg="study", blur=4, gain=.85, dark=.55, people=[("johnson_calm", .66, 1.0, False, (1.05, .88, .70))]),
    "pond": dict(bg="pond", gain=1.16, gamma=.94, tint=(1.05, 1.0, .93), keep=.45, dark=.30),
    "pond_harry": dict(bg="pond_back", crop=(.25, 0, 1, .75), blur=6, fade=.02, gain=1.10, gamma=.95, tint=(1.03, 1.0, .95), dark=.35, people=[("pilar_fond", .655, .90, False, (.95, 1.0, 1.05)), ("harry_laugh", .37, 1.0, False, (.93, 1.0, 1.05))]),
    "evening": dict(bg="evening", gain=1.5, gamma=.80, tint=(1.06, .94, 1.02), dark=.4),
    "telegram": dict(bg="telegram", gain=1.0, dark=.5), "telegram_en": dict(bg="telegram_en", gain=1.0, dark=.5),
    "village": dict(bg="village", gain=1.0, dark=.5),
    "conchita": dict(bg="hall_tree", blur=4, gain=.95, gamma=.9, dark=.5, people=[("stephen_smile", .62, .98, False, (1.03, .90, .76)), ("pilar_smile", .36, .92, False, (1.03, .92, .80))]),
    "brothers": dict(bg="hall_door", blur=4, gain=.95, gamma=.9, dark=.5, people=[("alfred_calm", .34, .94, True, (1.03, .90, .76)), ("harry_smile", .64, .98, False, (1.03, .90, .76))]),
    "terrace": dict(bg="terrace", gain=1.16, gamma=.94, tint=(1.05, 1.0, .93), keep=.45, dark=.30),
    "lost": dict(bg="lost", gain=.95, gamma=.9, tint=(.86, .92, 1.06), dark=1.0),
}


def load(path, crop=(0, 0, 1, 1)):
    im = Image.open(path).convert("RGB"); return np.asarray(im.resize(SIZE, Image.LANCZOS, tuple(c * s for c, s in zip(crop, im.size * 2))), np.float32) / 255


def bust(name, height, flip, raw, fade):
    """Chân dung nền trong suốt (nét mặt riêng cho tranh thì nằm trong thư mục ảnh cảnh), mép khung ảnh gốc mờ dần để không lộ vết cắt."""
    own = os.path.join(raw, name + ".png"); im = Image.fromarray((make_busts.bust(own) * 255 + .5).astype(np.uint8)) if os.path.exists(own) else Image.open(os.path.join(ROOT, "characters", "portraits", name + ".webp")).convert("RGBA"); h = round(SIZE[1] * height); im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255; w = a.shape[1]; x = np.linspace(0, 1, w); y = np.linspace(0, 1, h); a = a.copy(); a[..., 3] *= (np.clip(x / .10, 0, 1) * np.clip((1 - x) / .10, 0, 1))[None, :] ** .8 * np.clip((1.02 - y) / fade, 0, 1)[:, None] ** .7; return a[:, ::-1] if flip else a


def put(a, raw, fade, name, at, height, flip, light):
    b = bust(name, height, flip, raw, fade); h, w = b.shape[:2]; W, H = SIZE; x0 = round(W * at - w / 2); y0 = H - h + round(H * .02); m = np.zeros((H, W, 1), np.float32); c = np.zeros((H, W, 3), np.float32)
    ys, xs = slice(max(0, y0), H), slice(max(0, x0), min(W, x0 + w)); part = b[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]; m[ys, xs] = part[..., 3:]; c[ys, xs] = part[..., :3]
    shade = nd.gaussian_filter(np.roll(m[..., 0], 14, 1), 26)[..., None]; a = a * (1 - .55 * shade); warm = np.linspace(1.10, .86, W)[None, :, None]; return a * (1 - m) + c * np.array(light, np.float32) * warm * m


def finish(a, p, seed):
    """Chỉnh sáng, tối bốn góc, phủ chất sơn."""
    rng = np.random.default_rng(seed); W, H = SIZE; Y, X = np.mgrid[0:H, 0:W]; v = np.hypot((X / W - .5) * 1.15, (Y / H - .42) * 1.0); a = a * np.array(p.get("tint", (1, 1, 1)), np.float32); a = np.clip(a * (1 - p.get("dark", .5) * np.clip(v - .28, 0, 1) ** 1.25)[..., None], 0, 1); q = paint.oil(a, rng, r=2, relief=.026, varnish=.16, crackle=0, keep=p.get("keep", .5)); L = q @ np.array((.3, .59, .11)); return np.clip(L[..., None] + (q - L[..., None]) * 1.06, 0, 1)


def make(name, raw, out):
    p = PICTURES[name]; a = load(os.path.join(raw, p["bg"] + ".png"), p.get("crop", (0, 0, 1, 1)))
    if p.get("blur"): a = nd.gaussian_filter(a, (p["blur"], p["blur"], 0))
    a = np.clip(a * p.get("gain", 1), 0, 1) ** p.get("gamma", 1)
    for who in p.get("people", []): a = put(a, raw, p.get("fade", .22), *who)
    paint.save(os.path.join(out, name + ".webp"), finish(a, p, sum(map(ord, name))), quality=88, method=6); print(name, os.path.getsize(os.path.join(out, name + ".webp")) // 1024, "KB", flush=True)


if __name__ == "__main__":
    raw, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    for n in sys.argv[3:] or PICTURES:
        if os.path.exists(os.path.join(raw, PICTURES[n]["bg"] + ".png")): make(n, raw, out)
        else: print("thiếu ảnh cảnh cho", n)
