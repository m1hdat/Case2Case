"""Bút vẽ hoa văn dùng chung cho damask.py (giấy dán tường) và carpet.py (thảm): đường cong, lá, hoa, tự in bản đối xứng."""
import math
import numpy as np
from PIL import ImageDraw

TAU = 2 * math.pi


def curve(points, n=26):
    """Đường cong Bézier bậc ba qua bốn điểm điều khiển."""
    t = np.linspace(0, 1, n)[:, None]
    p = np.asarray(points, float)
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]


def polar(r, a):
    return np.array((math.cos(a) * r, math.sin(a) * r))


class Pen:
    """Vẽ đa giác lên ảnh. places: các phép (lật x, lật y, dời x, dời y) mà mỗi hình được in lại; scale: số điểm ảnh cho một đơn vị."""

    def __init__(self, image, places, scale):
        self.image = image
        self.canvas = ImageDraw.Draw(image)
        self.places = places
        self.scale = np.asarray(scale, float)

    def shape(self, points, color, places=None):
        size = self.image.size
        for sx, sy, ox, oy in places or self.places:
            q = (np.asarray(points) * (sx, sy) + (ox, oy)) * self.scale
            if (q.max(0) > 0).all() and (q.min(0) < size).all():
                self.canvas.polygon([tuple(a) for a in q], fill=color)

    def stroke(self, points, width, color, places=None):
        """Nét có bề rộng thay đổi; width là nửa bề rộng, một số hoặc một dãy."""
        c = np.asarray(points, float)
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        n = np.column_stack([-d[:, 1], d[:, 0]]) * np.broadcast_to(width, len(c))[:, None]
        self.shape(np.vstack([c + n, (c - n)[::-1]]), color, places)

    def dot(self, x, y, r, color, places=None):
        a = np.linspace(0, TAU, 40)
        self.shape(np.column_stack([x + r * np.cos(a), y + r * np.sin(a)]), color, places)

    def leaf(self, points, width, color, vein=None, places=None):
        """Lá thuôn chạy theo đường Bézier, có thể kèm gân."""
        c = curve(points)
        t = np.linspace(0, 1, len(c))
        self.stroke(c, width * np.sin(np.pi * (t * .94 + .06)) ** .75 * (1.12 - .5 * t), color, places)
        if vein is not None:
            self.stroke(c[1:-5], np.linspace(width * .14, width * .04, len(c) - 6), vein, places)

    def flower(self, x, y, r, rings, places=None, turn=0.0):
        """Hoa nhìn thẳng. rings: (tỉ lệ bán kính, số cánh, màu) từ ngoài vào trong; số cánh 0 là hình tròn."""
        a = np.linspace(0, TAU, 145)
        for k, petals, color in rings:
            rr = r * k * (1 if not petals else .80 + .20 * np.abs(np.cos((a - turn) * petals / 2)) ** .6)
            self.shape(np.column_stack([x + rr * np.cos(a), y + rr * np.sin(a)]), color, places)
