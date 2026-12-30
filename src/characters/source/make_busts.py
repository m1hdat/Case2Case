"""Đổi ảnh chụp nhân vật (nền trong suốt) thành chân dung bán thân cho màn hình nói chuyện:
nét cọ nhẹ, giữ nền trong suốt, viền sạch. Chạy: python make_busts.py <thư mục ảnh> <thư mục ra> [mã người...]
Ảnh vào: <thư mục ảnh>/<mã>/<mã>_<nét mặt>.png, do make_people.py portrait tạo ra."""
import sys, os, glob, zlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from paint import load, kuwahara, strokes


def bust(path):
    a, m = load(path); rng = np.random.default_rng(zlib.crc32(os.path.basename(path).encode()))
    # Màu dưới phần trong suốt phải kéo dài ra ngoài mép, nếu không nét cọ sẽ hút màu đen vào viền.
    solid = m[..., 0] > .9; idx = nd.distance_transform_edt(~solid, return_distances=False, return_indices=True); a = a * m + a[idx[0], idx[1]] * (1 - m)
    q = .60 * a + .40 * kuwahara(a, 2); s = strokes(q, rng, length=11, size=1.3); L = (q @ (.3, .59, .11))[..., None]; q = q * (1 + .020 * s[..., None] * (1.25 - L)) * (1, .992, .965)
    q = q + .10 * (q - nd.gaussian_filter(q, (3, 3, 0)))   # nét lại sau khi làm mềm
    # Vai bị khung ảnh cắt ngang: cho mờ dần ở hai mép để không thấy đường cắt thẳng.
    h, w = m.shape[:2]; x = np.arange(w) / w; edge = np.clip(np.minimum(x, 1 - x) / .085, 0, 1); edge = edge * edge * (3 - 2 * edge)
    return np.dstack((np.clip(q, 0, 1), m * edge[None, :, None]))


if __name__ == "__main__":
    src, out, only = sys.argv[1], sys.argv[2], sys.argv[3:]; os.makedirs(out, exist_ok=True)
    for d in sorted(glob.glob(os.path.join(src, "*/"))):
        p = os.path.basename(os.path.normpath(d))
        if only and p not in only: continue
        for f in ("calm", "smile", "uneasy", "angry", "sad", "shock"):
            q = os.path.join(d, f"{p}_{f}.png")
            if os.path.exists(q): Image.fromarray((bust(q) * 255 + .5).astype(np.uint8)).save(os.path.join(out, f"{p}_{f}.webp"), quality=93, method=4, exact=False)
        print(p, flush=True)
