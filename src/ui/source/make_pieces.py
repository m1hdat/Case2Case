"""Làm ảnh vật chứng cho sổ tay, thẻ bằng chứng và màn hình manh mối (src/ui/pictures/pieces/<mã mảnh>.webp).
Chạy: python make_pieces.py <thư mục ảnh chụp> <thư mục chân dung gốc> <thư mục giấy tờ> <ảnh bộ ria> <thư mục ra> [mã...]
  ảnh chụp: <mã>.png chụp trong game (cảnh, tranh treo tường, vật đang cầm); pond.png là cảnh bên hồ dùng cho make_story.py
  chân dung gốc: <người>/<người>_calm.png do make_people.py portrait tạo ra. Cần numpy, scipy, Pillow."""
import os, sys, zlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(ROOT, "characters", "source"))
import paint

PAPER = np.array((.93, .885, .79))
# cảnh: vùng cắt theo tỉ lệ ảnh (trái, trên, phải, dưới), hệ số sáng, gam, cỡ ảnh ra nếu không phải khổ ngang
UPRIGHT = (424, 520)
SCENES = {
    "ev_furniture": ((.12, .0, 1, .88), 1.12, .90), "ev_blood": ((.06, .06, .92, .92), 1.05, .92), "ev_window": ((.06, .06, .98, .98), 1.25, .85), "ev_safe": ((.0, .08, .92, 1), 1.05, .92),
    "ob_statues": ((.06, .0, .94, .88), 1.12, .92), "ev_scream_test": ((.05, .10, .95, 1), 1.10, .90), "ev_ball": ((.18, .16, .90, .88), 1.25, .82), "ob_pond": ((.285, .22, .72, .87), 1.10, .95),
    "ev_portrait": ((.25, .03, .75, .97), 1.05, .95, UPRIGHT), "ob_jennifer": ((.26, .07, .72, .93), 1.05, .95, UPRIGHT),
}
ITEMS = {"ev_key": (.40, .50, .92), "ev_fake": (.47, .47, .95), "ev_sponge": (.45, .52, .92), "ev_pebbles": (.55, .51, .88)}      # vật: tâm ngang, tâm dọc, cạnh khung so với chiều cao ảnh
# mặt người: các chân dung xếp cạnh nhau
FACES = {
    "ob_harry": ["harry_smile"], "ob_stephen": ["stephen_uneasy"], "ob_sugden": ["sugden_calm"], "ob_sugden_laugh": ["sugden_smile"],
    "ev_gestures": ["harry_calm", "stephen_calm", "sugden_calm"], "st_family_diamonds": ["alfred_calm", "lydia_calm", "george_calm", "magdalene_calm"], "ev_screams": ["alfred_sad", "lydia_uneasy", "david_sad", "hilda_uneasy", "harry_calm"],
}
FRAMED = {"portrait_simeon": "young_simeon", "portrait_moustache": "young_simeon_moustache"}
DOCUMENTS = ("ev_exchange", "ev_station_call", "ev_telegram", "ev_passport", "ev_exchange_en", "ev_station_call_en", "ev_telegram_en")


def seed(name): return np.random.default_rng(zlib.crc32(name.encode()))


def printed(a, name, border=11):
    """Ảnh dán trong sổ: viền giấy ngà, bốn góc hơi sẫm."""
    h, w = a.shape[:2]; rng = seed(name); H, W = h + 2 * border, w + 2 * border; p = np.ones((H, W, 3)) * PAPER * (1 + .02 * paint.noise((H, W), 40, rng) + .012 * paint.noise((H, W), 6, rng))[..., None]; p[border:-border, border:-border] = a; e = np.zeros((H, W)); e[border:-border, border:-border] = 1; line = np.clip(nd.gaussian_filter(e, 1.4) * (1 - e) * 2.2, 0, 1)[..., None]; return p * (1 - .45 * line)


def scene(name, src, box, gain, gamma, size=(640, 426)):
    im = Image.open(os.path.join(src, name.replace("ob_pond", "pond") + ".png")).convert("RGB"); x0, y0, x1, y1 = (c * s for c, s in zip(box, im.size * 2)); want = size[0] / size[1]; w, h = x1 - x0, y1 - y0
    if w / h > want: d = (w - h * want) / 2; x0, x1 = x0 + d, x1 - d
    else: d = (h - w / want) / 2; y0, y1 = y0 + d, y1 - d
    a = np.asarray(im.resize(size, Image.LANCZOS, (x0, y0, x1, y1)), np.float32) / 255; a = np.clip(a * gain, 0, 1) ** gamma; return printed(paint.oil(a, seed(name), r=1, relief=.02, varnish=.12, crackle=0, keep=.62), name)


def item(name, src, at, size=(560, 420)):
    im = Image.open(os.path.join(src, name + ".png")).convert("RGB"); W, H = im.size; h = H * at[2]; w = h * size[0] / size[1]; x, y = W * at[0], H * at[1]; a = np.asarray(im.resize(size, Image.LANCZOS, (max(0, x - w / 2), max(0, y - h / 2), min(W, x + w / 2), min(H, y + h / 2))), np.float32) / 255
    b = paint.backdrop((size[1], size[0]), seed(name), (.20, .145, .10), (.5, .5)); return printed(paint.oil(np.clip(1 - (1 - a) * (1 - b * .75), 0, 1) ** .92, seed(name), r=1, relief=.016, varnish=.10, crackle=0, keep=.72), name)


def faces(name, who):
    """Một hay nhiều khuôn mặt cạnh nhau trên nền tối."""
    n = len(who); h, w = {1: (420, 420), 3: (420, 640), 4: (372, 700), 5: (330, 760)}[n]; a = paint.backdrop((h, w), seed(name), (.19, .15, .115), (.5, .42)).astype(np.float32); step = w / n; tall = 640 if n == 1 else round(step * (2.15 if n > 3 else 2.05))
    for i, q in enumerate(who):
        im = Image.open(os.path.join(ROOT, "characters", "portraits", q + ".webp")).convert("RGBA"); im = im.resize((round(im.width * tall / im.height), tall), Image.LANCZOS); p = np.asarray(im, np.float32) / 255; x = np.linspace(-1, 1, p.shape[1]); p[..., 3] *= np.clip((1 - np.abs(x)) / .12, 0, 1)[None, :]
        c = p[..., 3][:round(tall * .5)].sum(0); mid = (c * np.arange(len(c))).sum() / c.sum(); top = np.argmax(p[..., 3].max(1) > .5); x0 = round(step * (i + .5) - mid); y0 = round((34 if n == 1 else 74) - top); ys, xs = np.arange(max(0, y0), min(h, y0 + tall)), np.arange(max(0, x0), min(w, x0 + p.shape[1])); part = p[ys[0] - y0:ys[-1] - y0 + 1, xs[0] - x0:xs[-1] - x0 + 1]
        s = nd.gaussian_filter(part[..., 3], 9)[..., None]; g = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; a[g] = a[g] * (1 - .5 * s) * (1 - part[..., 3:]) + part[..., :3] * part[..., 3:]
    return printed(np.clip(a, 0, 1), name)


def framed(who, src, inner=(396, 520), rim=54):
    """Tranh chân dung trong khung mạ vàng, nền trong suốt để đặt lên màn hình manh mối."""
    a = paint.portrait(os.path.join(src, who, who + "_calm.png"), inner, np.random.default_rng(38), (.105, .070, .045), 1.22, .06); w, h = inner; W, H = w + 2 * rim, h + 2 * rim; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); d = np.minimum(np.minimum(X, W - 1 - X), np.minimum(Y, H - 1 - Y)); side = np.argmin(np.stack((X, W - 1 - X, Y, H - 1 - Y)), 0); along = np.where(side < 2, Y, X); u = np.clip(d / rim, 0, 1)
    # biên dạng khung: gờ ngoài, lòng máng có hoa văn chìm, gờ trong
    z = .55 * np.exp(-((u - .12) / .09) ** 2) + .40 * np.exp(-((u - .88) / .07) ** 2) + .18 * np.sin(np.pi * np.clip((u - .22) / .56, 0, 1)); leafy = np.abs(np.sin(along / 11.5 + 2.4 * np.sin(u * 9))) * np.exp(-((u - .50) / .17) ** 2) * .16; z = nd.gaussian_filter(z + leafy, 1.0) * 26; gy, gx = np.gradient(z); n = np.stack((-gx, -gy, np.ones_like(z)), -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); L = np.array((-.45, -.62, .64)); lit = np.clip(n @ (L / np.linalg.norm(L)), 0, 1); shine = np.clip(n @ np.array((-.24, -.36, .90)), 0, 1) ** 26
    rng = np.random.default_rng(7); wear = 1 + .10 * paint.noise((H, W), 24, rng) + .05 * paint.noise((H, W), 4, rng); gold = np.array((.62, .42, .155)) * (.22 + 1.05 * lit)[..., None] * wear[..., None] + np.array((1.0, .84, .50)) * (shine * .42)[..., None]; out = np.clip(gold, 0, 1); out[rim:-rim, rim:-rim] = a; e = np.minimum(np.minimum(X - rim, W - 1 - rim - X), np.minimum(Y - rim, H - 1 - rim - Y)); inside = e >= 0; out[inside] *= (1 - .55 * np.exp(-e[inside] / 7))[:, None]; return out


def main(shots, busts, docs, moustache, out, only):
    os.makedirs(out, exist_ok=True); jobs = {}
    for n, v in SCENES.items(): jobs[n] = lambda n=n, v=v: scene(n, shots, *v)
    for n, v in ITEMS.items(): jobs[n] = lambda n=n, v=v: item(n, shots, v)
    for n, v in FACES.items(): jobs[n] = lambda n=n, v=v: faces(n, v)
    for n, v in FRAMED.items(): jobs[n] = lambda v=v: framed(v, busts)
    for n in DOCUMENTS: jobs[n] = lambda n=n: np.asarray(Image.open(os.path.join(docs, n + ".webp")).convert("RGBA").resize((780, 525), Image.LANCZOS), np.float32) / 255

    def lip():
        """Bộ ria giả trên tấm bìa của tiệm tạp hoá."""
        im = Image.open(moustache).convert("RGBA"); im = im.crop(im.getbbox()); w = 420; im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); m = np.asarray(im, np.float32) / 255; h_, w_ = 380, 540; rng = seed("ev_moustache"); a = np.ones((h_, w_, 3)) * np.array((.80, .70, .52)) * (1 + .03 * paint.noise((h_, w_), 60, rng) + .015 * paint.noise((h_, w_), 5, rng))[..., None]; y, x = (h_ - m.shape[0]) // 2, (w_ - w) // 2; al = np.zeros((h_, w_)); al[y:y + m.shape[0], x:x + w] = m[..., 3]; a *= (1 - .55 * nd.gaussian_filter(np.roll(al, (9, 6), (0, 1)), 7))[..., None]; c = np.zeros((h_, w_, 3)); c[y:y + m.shape[0], x:x + w] = m[..., :3]; a = a * (1 - al[..., None]) + c * al[..., None]; return printed(np.clip(a, 0, 1), "ev_moustache")
    jobs["ev_moustache"] = lip
    for n in only or jobs:
        a = jobs[n](); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); p = os.path.join(out, n + ".webp"); im.save(p, quality=90, method=6); print(n, im.size, os.path.getsize(p) // 1024, "KB", flush=True)


if __name__ == "__main__": main(*sys.argv[1:6], sys.argv[6:])
