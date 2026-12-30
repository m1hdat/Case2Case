"""Cách xếp đá lát sân hiên, dùng chung cho ảnh đá (make_grounds_textures.py) và cây con ở khe đá (build_grounds.py)."""
import numpy as np

CELLS = 12      # một ô ảnh chia thành 12 x 12 ô nhỏ
# Phiến nằm vắt qua mép ảnh để khi lặp lại không lộ đường thẳng: (hàng, cột, rộng, cao)
_ACROSS_EDGE = ((1, 11, 3, 2), (4, 10, 4, 3), (8, 11, 2, 2), (11, 3, 2, 3), (10, 6, 3, 3))


def slabs(seed=12):
    """Lưới CELLS x CELLS, mỗi ô mang số của phiến đá phủ lên nó. Lặp liền mạch."""
    m = CELLS
    r = np.random.default_rng(seed)
    owner = -np.ones((m, m), int)
    count = 0

    def cells(j, i, w, h):
        return [((j + b) % m, (i + a) % m) for a in range(w) for b in range(h)]

    for j, i, w, h in _ACROSS_EDGE:
        for q in cells(j, i, w, h):
            owner[q] = count
        count += 1
    for j in range(m):
        for i in range(m):
            if owner[j, i] >= 0:
                continue
            for w, h in ((r.integers(2, 5), r.integers(2, 4)), (3, 2), (2, 2), (2, 1), (1, 2), (1, 1)):
                fit = cells(j, i, w, h)
                if all(owner[q] < 0 for q in fit):
                    break
            for q in fit:
                owner[q] = count
            count += 1
    return owner


def crossings(owner):
    """Những góc có từ ba phiến gặp nhau, toạ độ 0..1 trong ảnh (ngang, dọc tính từ trên xuống)."""
    m = CELLS
    return [(i / m, j / m) for j in range(m) for i in range(m)
            if len({owner[(j - b) % m, (i - a) % m] for a in (0, 1) for b in (0, 1)}) >= 3]
