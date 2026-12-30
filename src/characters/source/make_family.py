"""Vẽ ba bức chân dung gia đình treo ở hành lang cửa vườn: Jennifer, Simeon thời trẻ, Adelaide (từ trái sang).
Chạy: python make_family.py <thư mục ảnh> <ảnh ra, 1536x672>. Ảnh vào: <thư mục ảnh>/<mã>/<mã>_calm.png do make_people.py portrait tạo ra.
Mắt xanh của hai người phụ nữ là một manh mối (Pilar mắt nâu) nên được giữ xanh qua lớp véc-ni vàng."""
import io, os, sys
import numpy as np
from PIL import Image
import paint

SIZE = (512, 672)
# mã, màu nền, độ phóng, dời lên, giữ mắt xanh
SITTERS = (("jennifer", (.12, .10, .075), 1.28, .10, True), ("young_simeon", (.105, .070, .045), 1.22, .06, False), ("adelaide", (.085, .095, .095), 1.24, .08, True))


def blue_eyes(path):
    """Ảnh gốc với tròng mắt xanh đậm hơn: chỉ đụng điểm xanh hẳn ở nửa trên khuôn hình."""
    a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255; h, w = a.shape[:2]; a = a.copy(); r, g, b = a[..., 0], a[..., 1], a[..., 2]; k = np.clip((b - r - .015) * 14, 0, 1) * np.clip((b + g + r) * 2.2, 0, 1); k[int(h * .40):] = 0; k[:int(h * .22)] = 0
    a[..., :3] = np.clip(a[..., :3] + k[..., None] * np.array((-.05, .03, .20)) * np.clip(.25 + a[..., 2:3], 0, 1), 0, 1); f = io.BytesIO(); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(f, "PNG"); f.seek(0); return f


def main(src, out):
    rng = np.random.default_rng(38); sheet = np.zeros((SIZE[1], SIZE[0] * len(SITTERS), 3), np.float32)
    for i, (who, color, zoom, top, blue) in enumerate(SITTERS): p = os.path.join(src, who, who + "_calm.png"); sheet[:, i * SIZE[0]:(i + 1) * SIZE[0]] = paint.portrait(blue_eyes(p) if blue else p, SIZE, rng, color, zoom, top)
    paint.save(out, sheet)


if __name__ == "__main__": main(*sys.argv[1:3])
