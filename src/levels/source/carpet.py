"""Hoa văn thảm Ba Tư: rug() là thảm phòng có huy chương giữa, runner() là thảm chạy dọc hành lang, lặp theo chiều dài.
Toạ độ tính từ tâm thảm, một đơn vị là bề rộng thảm. make_textures.py thêm sợi len và vết cũ."""
import math
import numpy as np
from PIL import Image
from pen import Pen, TAU, curve, polar

RED, DEEP, NAVY, IVORY = (120, 24, 28), (70, 14, 19), (23, 28, 53), (208, 188, 150)
GOLD, ROSE, BLUE, GREEN = (180, 134, 70), (186, 98, 80), (82, 110, 130), (70, 88, 62)
LENGTH = 1.76             # dài / rộng của thảm phòng
RUNNER_LENGTH = 1.04      # một nhịp thảm hành lang
FIELD = .132              # bề rộng dải viền
SUPER = 2                 # vẽ to gấp đôi rồi thu nhỏ cho mịn
BLOOMS = (((1, 8, IVORY), (.68, 8, RED), (.42, 0, GOLD), (.20, 0, NAVY)),
          ((1, 6, ROSE), (.70, 6, IVORY), (.40, 0, NAVY), (.18, 0, GOLD)),
          ((1, 8, BLUE), (.72, 8, IVORY), (.42, 0, ROSE), (.20, 0, GOLD)))


def _scallop(rx, ry, lobes, depth):
    """Hình bầu dục viền thuỳ tròn, khấc nhọn hướng vào trong."""
    a = np.linspace(0, TAU, 721)[:-1]
    r = 1 - depth + depth * np.abs(np.cos(a * lobes / 2)) ** .75
    return np.column_stack([rx * r * np.cos(a), ry * r * np.sin(a)])


def _spiral(pen, center, radius, start, way, bloom, leaves, vine=GOLD):
    """Nhánh dây leo cuộn quanh một bông hoa. Trả về đầu ngoài của nhánh và hướng đi ra."""
    t = np.linspace(0, 1, 70)
    a = start + way * t * 2.5 * math.pi
    r = radius * (1 - t) ** .75 + radius * .16
    path = np.column_stack([center[0] + r * np.cos(a), center[1] + r * np.sin(a)])
    pen.stroke(path, np.linspace(.0026, .0016, 70), vine)
    for i, k in enumerate((6, 15, 25, 36)):
        out = a[k] + way * .55
        size = radius * (.62 - .07 * i)
        root = path[k]
        pen.leaf((root, root + polar(size * .4, out - way * .3), root + polar(size * .75, out), root + polar(size, out + way * .5)), size * .20, leaves[i % len(leaves)], vine)
    pen.flower(center[0], center[1], radius * .40, bloom, turn=start)
    d = path[0] - path[3]
    return path[0], d / np.linalg.norm(d)


def _arabesque(pen, inside, box, radius, leaves, seed, sprinkle=True):
    """Rải các nhánh cuộn cách đều nhau trong vùng inside(x, y), nối chúng bằng dây, rồi điểm hoa nhỏ vào chỗ trống."""
    rng = np.random.default_rng(seed)
    centers = []
    for _ in range(9000):
        p = rng.uniform((0, 0), box)
        if inside(*p, radius * .92) and all(np.hypot(*(p - q)) > radius * 2.02 for q in centers):
            centers.append(p)
    ends = [_spiral(pen, c, radius, rng.uniform(0, TAU), 1 if i % 2 else -1, BLOOMS[i % 3], leaves) for i, c in enumerate(centers)]
    linked, rest = [0], list(range(1, len(ends)))
    while rest:
        i, j = min(((i, j) for i in linked for j in rest), key=lambda e: np.hypot(*(ends[e[0]][0] - ends[e[1]][0])))
        (p, u), (q, v) = ends[i], ends[j]
        reach = np.hypot(*(p - q)) * .45
        pen.stroke(curve((p, p + u * reach, q + v * reach, q), 30), .0022, GOLD)
        linked.append(j)
        rest.remove(j)
    small = []
    for _ in range(6000 if sprinkle else 0):
        p = rng.uniform((0, 0), box)
        if inside(*p, .014) and all(np.hypot(*(p - q)) > radius * 1.16 for q in centers) and all(np.hypot(*(p - q)) > .034 for q in small):
            small.append(p)
            pen.flower(p[0], p[1], .0125, BLOOMS[len(small) % 3][:3])
            for s in (0, 1):
                a = rng.uniform(0, TAU)
                pen.leaf((p + polar(.011, a), p + polar(.017, a), p + polar(.022, a + .2), p + polar(.027, a + .5)), .0042, leaves[s % len(leaves)])


def _bands(pen, half_x, half_y, sides_only=False):
    """Các dải viền từ mép vào trong."""
    for a, b, color in ((0, .010, DEEP), (.010, .024, RED), (.024, .045, IVORY), (.045, .049, GOLD), (.049, .111, NAVY), (.111, .115, GOLD), (.115, .128, DEEP), (.128, FIELD, IVORY)):
        end = half_y if sides_only else half_y - a
        pen.shape([(half_x - b, 0), (half_x - a, 0), (half_x - a, end), (half_x - b, end)], color)
        if not sides_only:
            pen.shape([(0, half_y - b), (half_x - a, half_y - b), (half_x - a, half_y - a), (0, half_y - a)], color)


def _border_run(pen, at, steps, step):
    """Hoa văn dọc một cạnh viền. at(s, n): điểm cách góc s theo cạnh, lệch n vào trong so với mép thảm."""
    s = np.linspace(0, steps * step, int(steps * 40))
    pen.stroke(np.array([at(v, .080 + .017 * math.cos(math.pi * v / step)) for v in s]), .0022, GOLD)
    for n in range(-1, int(steps * 4) + 1):
        v = n * step / 4
        c = np.array(at(v, .0345))
        pen.shape([c + e for e in ((.0085, 0), (0, .0085), (-.0085, 0), (0, -.0085))], RED if n % 2 else NAVY)
        if v > .04:
            c = np.array(at(v, .1215))
            pen.dot(c[0], c[1], .0034, GOLD if n % 2 else IVORY)
    for k in range(int(steps) + 1):
        for side in (-1, 1) if k else (1,):
            for lift, color in ((.55, GREEN), (-.55, BLUE)):
                p = [np.array(at(k * step + side * d, .080 + lift * e)) for d, e in ((.020, .010), (.030, .022), (.040, .030), (.050, .026))]
                pen.leaf(p, .0062, color, GOLD)
        c = at(k * step, .080)
        pen.flower(c[0], c[1], .0262, BLOOMS[0])
        c = at((k + .5) * step, .080)
        pen.flower(c[0], c[1], .0175, BLOOMS[1 + k % 2])


def _medallion(pen, rx, ry, once):
    """Huy chương giữa: viền thuỳ, vòng hoa, ngôi sao ngà và hoa thị."""
    for k, color in ((1, GOLD), (.975, DEEP), (.955, IVORY), (.940, NAVY)):
        pen.shape(_scallop(rx * k, ry * k, 16, .085), color, once)
    line = _scallop(rx * .885, ry * .885, 16, .085)
    pen.stroke(np.vstack([line, line[:2]]), .0016, GOLD, once)
    for i in range(5):
        a = TAU * i / 16
        x, y = rx * .745 * math.cos(a), ry * .745 * math.sin(a)
        out = math.atan2(math.sin(a) * rx, math.cos(a) * ry)
        for side in (-1, 1):
            for spread, size, color in ((.55, .052, BLUE), (1.25, .046, ROSE), (2.2, .040, GREEN)):
                b = out + side * spread
                pen.leaf([np.array((x, y)) + polar(r * size, b + side * e) for r, e in ((.25, 0), (.55, .1), (.8, .25), (1, .5))], .0085, color, GOLD)
        pen.flower(x, y, .030, BLOOMS[i % 2])
        b = TAU * (i + .5) / 16
        pen.flower(rx * .825 * math.cos(b), ry * .825 * math.sin(b), .0115, BLOOMS[2][:3])
    for k, color in ((1, GOLD), (.965, RED), (.925, IVORY)):
        pen.shape(_scallop(rx * .60 * k, ry * .60 * k, 8, .17), color, once)
    for i in range(3):
        a = TAU * i / 8
        x, y = rx * .43 * math.cos(a), ry * .43 * math.sin(a)
        out = math.atan2(math.sin(a) * rx, math.cos(a) * ry)
        for side in (-1, 1):
            for spread, size, color in ((.8, .046, GREEN), (1.9, .050, NAVY)):
                b = out + side * spread
                pen.leaf([np.array((x, y)) + polar(r * size, b + side * e) for r, e in ((.25, 0), (.55, .1), (.8, .3), (1, .6))], .0082, color, GOLD)
        pen.flower(x, y, .0225, ((1, 8, RED), (.70, 8, GOLD), (.42, 0, NAVY)))
    for k, color in ((1, GOLD), (.94, RED)):
        pen.shape(_scallop(rx * .285 * k, ry * .285 * k, 8, .14), color, once)
    pen.flower(0, 0, rx * .22, ((1, 12, GOLD), (.90, 12, NAVY), (.66, 8, IVORY), (.44, 8, ROSE), (.24, 0, GOLD), (.12, 0, NAVY)), once)


def rug():
    """Thảm phòng, ảnh RGB 1024 x 2048."""
    size = (1024 * SUPER, 2048 * SUPER)
    half = LENGTH / 2
    places = [(sx, sy, .5, half) for sx in (-1, 1) for sy in (-1, 1)]
    once = places[-1:]
    pen = Pen(Image.new("RGB", size, RED), places, (size[0], size[1] / LENGTH))
    fx, fy, rx, ry = .5 - FIELD, half - FIELD, .292, .455
    corner = lambda x, y: np.hypot((fx - x) / .262, (fy - y) / .345)

    def in_field(x, y, r):
        ring = np.hypot(x / (rx + r), y / (ry + r))
        pendant = x < .062 + r and y < .64 + r
        return ring > 1 and not pendant and np.hypot((fx - x) / (.262 + r), (fy - y) / (.345 + r)) > 1 and r < x < fx - r * .9 and r < y < fy - r * .9

    _arabesque(pen, in_field, (fx, fy), .050, (GREEN, IVORY, BLUE), 7)
    for k, color in ((1, GOLD), (.972, DEEP), (.95, IVORY), (.932, NAVY)):
        pen.shape(_scallop(.262 * k, .345 * k, 16, .085) + (fx, fy), color)
    _arabesque(pen, lambda x, y, r: corner(x, y) < .90 - r / .262 and x < fx - r * .8 and y < fy - r * .8, (fx, fy), .041, (BLUE, ROSE, GREEN), 11)
    for y, a, b in ((.535, .056, .070), (.628, .030, .036)):      # hai giọt treo ở đầu huy chương
        pen.stroke([(0, y - b - .03), (0, y), (0, y + b)], .003, GOLD)
        for k, color in ((1, GOLD), (.92, IVORY), (.86, NAVY)):
            pen.shape(_scallop(a * k, b * k, 8, .12) + (0, y), color)
        pen.flower(0, y, a * .62, BLOOMS[0])
    _medallion(pen, rx, ry, once)
    _bands(pen, .5, half)
    pen.shape([(.5 - .0345 + x, half - .0345 + y) for x, y in ((.0085, 0), (0, .0085), (-.0085, 0), (0, -.0085))], NAVY)
    _border_run(pen, lambda s, n: (.5 - .080 - s, half - n), 4, .10500)
    _border_run(pen, lambda s, n: (.5 - n, half - .080 - s), 7.5, .10667)
    return pen.image.resize((1024, 2048), Image.LANCZOS)


def runner():
    """Một nhịp thảm hành lang, ảnh RGB 512 x 512, lặp liền theo chiều dài."""
    size = 512 * SUPER * 2
    half = RUNNER_LENGTH / 2
    places = [(sx, sy, .5, half + k * RUNNER_LENGTH) for k in (-1, 0, 1) for sx in (-1, 1) for sy in (-1, 1)]
    once = [(1, 1, .5, half + k * RUNNER_LENGTH) for k in (-1, 0, 1)]
    pen = Pen(Image.new("RGB", (size, size), RED), places, (size, size / RUNNER_LENGTH))
    fx, rx, ry = .5 - FIELD, .265, .375
    _arabesque(pen, lambda x, y, r: np.hypot(x / (rx + r), y / (ry + r)) > 1 and r < x < fx - r * .8 and r < y < half - r * .8, (fx, half), .060, (GREEN, IVORY, BLUE), 5, sprinkle=False)
    pen.stroke([(0, ry - .02), (0, half)], .003, GOLD)
    for k, color in ((1, GOLD), (.90, IVORY), (.82, NAVY)):
        pen.shape(_scallop(.062 * k, .062 * k, 8, .12) + (0, half), color)
    pen.flower(0, half, .040, BLOOMS[0])
    _medallion(pen, rx, ry, once)
    _bands(pen, .5, half + .01, sides_only=True)
    _border_run(pen, lambda s, n: (.5 - n, half - s), 5, RUNNER_LENGTH / 10)
    return pen.image.resize((512, 512), Image.LANCZOS)
