"""Sinh vật liệu trong nhà cho Gorston Hall (không dùng ảnh ngoài, không vướng bản quyền).
Chạy: python make_textures.py <thư mục ra>. Cần numpy và Pillow. Giấy dán tường vẽ trong damask.py, thảm vẽ trong carpet.py; ngoài trời: make_grounds_textures.py."""
from texture_kit import *
import carpet
from damask import draw as draw_damask

# Gỗ óc chó: vân chạy theo trục U
grain = noise(1.1, 14, 1)
fine = noise(.7, 40, 1)
rings = .5 + .5 * np.sin((yy * 9 + noise(2.2, 5, 1) * 2.6) * 2 * np.pi)
w = np.clip(.45 * grain + .25 * fine + .3 * rings, 0, 1)
save("wood", mix((52, 27, 15), (124, 72, 41), w), w, .35)

# Sàn gỗ xương cá
n = 4
X, Y = xx * 2 * n, yy * 2 * n
i, j = np.floor(X).astype(int), np.floor(Y).astype(int)
r = (i - j) % (2 * n)
hor = r < n
sx_, sy_ = np.where(hor, i - r, i), np.where(hor, j, j - (2 * n - 1 - r))
along = np.where(hor, X - sx_, Y - sy_)
across = np.where(hor, Y - sy_, X - sx_)
ident = (sx_ % (2 * n)) * 37 + (sy_ % (2 * n)) * 101 + hor * 13
tone = np.modf(np.abs(np.sin(ident * 12.9898) * 43758.5453))[0]
edge = np.minimum(np.minimum(along, n - along), np.minimum(across, 1 - across))
g2 = np.where(hor, np.roll(w, 211, 0), np.roll(w, 97, 0).T)
seam = smooth(0, .035, edge)
save("parquet", mix((46, 24, 13), (138, 84, 47), np.clip(g2 * .65 + tone * .35, 0, 1)) * (.35 + .65 * seam)[..., None], seam * .5 + g2 * .12, .5)

# Đá cẩm thạch ca-rô
cx, cy = np.floor(xx * 2), np.floor(yy * 2)
dark = (cx + cy) % 2
warp = noise(1.9)
vein = 1 - np.abs(np.sin((xx * 2 + yy * 2 + warp * 3.2) * np.pi * 2))
vein2 = 1 - np.abs(np.sin((xx * 3 - yy * 2 + noise(1.8) * 3.5) * np.pi * 2))
vv = np.clip(vein ** 9 * .8 + vein2 ** 14 * .6, 0, 1)
cloud = noise(1.5)
light_c = mix((188, 176, 158), (222, 212, 196), cloud) * (1 - .3 * vv[..., None])
dark_c = mix((24, 23, 25), (46, 42, 42), cloud) + 80 * (vv * .8)[..., None]
fx, fy = (xx * 2) % 1, (yy * 2) % 1
e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
s = smooth(.002, .009, e)
save("marble", np.where(dark[..., None] > 0, dark_c, light_c) * (.4 + .6 * s)[..., None], s, .25)


# Giấy dán tường hoa văn damask: ảnh gồm 2 x 2 ô lặp
pattern = np.tile(np.asarray(draw_damask().resize((N // 2, N // 2), Image.LANCZOS)) / 255.0, (2, 2))


def damask(name, base, hi):
    weave = noise(.35)
    age = noise(2.0)
    c = mix(base, hi, pattern * .9) * (.82 + .2 * weave + .12 * (age - .5))[..., None]
    save(name, c, pattern * .5 + weave * .15, .22)


damask("wall_red", (84, 24, 26), (114, 41, 37))
damask("wall_green", (32, 50, 42), (52, 72, 56))
damask("wall_gold", (84, 58, 28), (150, 112, 54))
damask("wall_blue", (30, 44, 82), (128, 106, 66))
damask("wall_sage", (104, 110, 96), (138, 140, 118))

# Thạch cao, đá, vải
p = noise(1.4)
save("plaster", mix((150, 136, 114), (186, 172, 148), p), noise(1.0), .12)
st = np.clip(noise(1.2) * .7 + noise(.6) * .3, 0, 1)
save("stone", mix((104, 94, 82), (170, 156, 138), st), st, .5)
fb = .5 + .25 * np.sin(xx * 2 * np.pi * 128) + .25 * np.sin(yy * 2 * np.pi * 128)
fb = np.clip(fb * .5 + noise(.5) * .3 + noise(1.8) * .3, 0, 1)
save("fabric", mix((150, 150, 150), (255, 255, 255), fb), fb, .25)


def woven(image, name):
    """Thêm sợi len, vệt màu không đều theo chiều dệt và chỗ mòn lên hình vẽ thảm."""
    c = np.asarray(image).astype(float)
    h, w = c.shape[:2]
    fibre = np.vstack([noise(.45, n=w)] * (h // w))
    worn = np.vstack([noise(2.0, n=w)] * (h // w))
    streak = np.vstack([noise(1.1, 24, 1, n=w)] * (h // w))
    c = mix(c, c.mean(2, keepdims=True), .10 + .10 * worn) * (.70 + .30 * fibre + .14 * worn + .10 * streak)[..., None]
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.5)).save(os.path.join(OUT, name + ".png"))


# Thảm Ba Tư 1024 x 2048 và thảm chạy dọc hành lang 512 x 512
woven(carpet.rug(), "rug")
woven(carpet.runner(), "runner")
