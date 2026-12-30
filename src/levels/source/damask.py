"""Hoa văn giấy dán tường kiểu damask cổ: lưới ogee, quả dứa ở giữa, lá ô rô hai bên. make_textures.py dùng để tô màu cho từng phòng."""
import math
import numpy as np
from PIL import Image
from pen import Pen, TAU, curve, polar

Q = 2048      # cạnh ảnh của một ô lặp; mỗi ô có hai mô-típ so le
_WHOLE = [(x, y) for x in (-1, 0, 1, 2) for y in (-1, 0, 1, 2)]
_CENTERS = _WHOLE + [(x + .5, y + .5) for x, y in _WHOLE]
ONCE = [(1, -1, x, y) for x, y in _CENTERS]                      # in so le, trục y hướng lên
BOTH = ONCE + [(-1, -1, x, y) for x, y in _CENTERS]              # thêm bản đối xứng gương


def _acanthus(pen, points, size, lobes):
    """Lá ô rô: gân chính cong, thuỳ lá hai bên nhỏ dần về ngọn."""
    c = curve(points, 60)
    d = np.gradient(c, axis=0)
    for i in range(lobes):
        u = i / lobes
        k = int(3 + 52 * u)
        length = size * (1 - .55 * u) * (.70 + .30 * math.sin(math.pi * min(1, (i + 1) / 2.4)))
        for side in (-1, 1):
            a = math.atan2(d[k][1], d[k][0]) + side * math.radians(60 - 20 * u)
            b = a - side * math.radians(46)
            p1 = c[k] + polar(length * .45, a)
            p2 = p1 + polar(length * .38, (a + b) / 2)
            lobe = curve((c[k], p1, p2, p2 + polar(length * .32, b)), 16)
            t = np.linspace(0, 1, 16)
            pen.stroke(lobe, length * .215 * np.sin(np.pi * (t * .9 + .1)) ** .7, 255)
            pen.stroke(lobe[2:-5], .0016, 70)
    t = np.linspace(0, 1, 60)
    pen.stroke(c, size * .12 * (1 - t) ** .6 + .0030, 255)
    pen.stroke(c[:-8], np.linspace(.0040, .0010, 52), 50)


def _lattice(pen):
    """Khung ogee: dải viền có chuỗi hạt, lá nhỏ ôm theo, hoa thị ở chỗ giao nhau."""
    edge = lambda y: .25 * (1 + np.cos(TAU * y))
    y = np.linspace(-.5, .5, 121)
    line = np.column_stack([edge(y), y])
    pen.stroke(line, .0125, 190)
    pen.stroke(line, .0070, 40)
    for v in np.arange(-13, 14) / 27:
        pen.dot(edge(v), v, .0052, 215)
    for v, size in ((-.34, .085), (-.24, .075), (.20, .075), (.31, .085)):
        root = np.array((edge(v), v))
        a = math.atan2(1, -.25 * TAU * math.sin(TAU * v))
        for side in (-1, 1):
            b = a + side * .75
            pen.leaf((root, root + polar(size * .4, b), root + polar(size * .8, b), root + polar(size * 1.15, a + side * .35)), .0125, 205, 70)
    for a in np.arange(10) * TAU / 10:
        pen.leaf([(r * math.cos(a), .5 + r * math.sin(a)) for r in (0, .02, .036, .054)], .0115, 235)
    pen.dot(0, .5, .017, 60)
    pen.dot(0, .5, .0115, 245)


def _pineapple(pen):
    a = np.linspace(0, TAU, 80)
    body = np.column_stack([.098 * np.cos(a) * (1 - .16 * np.sin(a)), .022 + .128 * np.sin(a)])
    pen.shape(body * (1.13, 1.10) - (0, .002), 40, ONCE)
    pen.shape(body, 250, ONCE)
    arc = np.linspace(math.pi, TAU, 14)
    for j in range(7):
        y = -.078 + .034 * j
        half = .098 * math.sqrt(1 - ((y - .022) / .128) ** 2) * .86
        for x in (np.arange(-3, 4) + .5 * (j % 2)) * .036:
            if abs(x) < half:
                pen.stroke(np.column_stack([x + .0165 * np.cos(arc), y + .020 * np.sin(arc)]), .0026, 70, ONCE)
                pen.dot(x, y - .004, .0040, 70, ONCE)
    for x, size, lean in ((0, .125, 0), (.030, .115, .035), (.056, .095, .075)):
        pen.leaf(((x * .7, .125), (x * 1.1, .155), (x * 1.3 + lean * .4, .125 + size * .75), (x + lean, .125 + size)), .0185, 255, 60)


def draw():
    """Ảnh xám Q x Q: 0 là nền, 255 là hoa văn."""
    pen = Pen(Image.new("L", (Q, Q), 0), BOTH, (Q, Q))
    _lattice(pen)
    _acanthus(pen, ((0, -.33), (.10, -.37), (.25, -.25), (.300, -.085)), .098, 9)
    _acanthus(pen, ((0, -.26), (.10, -.26), (.215, -.09), (.205, .125)), .086, 9)
    _acanthus(pen, ((0, -.32), (.055, -.38), (.13, -.41), (.175, -.350)), .050, 5)
    pen.leaf(((.01, -.17), (.10, -.12), (.145, .04), (.105, .205)), .026, 255, 60)
    pen.leaf(((0, -.34), (.02, -.37), (.03, -.41), (0, -.445)), .016, 255)
    pen.stroke(np.column_stack([np.zeros(20), np.linspace(-.44, -.12, 20)]), np.linspace(.005, .012, 20), 255, ONCE)
    for x, y, size in ((0, -.155, .10), (.035, -.15, .095), (.068, -.135, .085)):
        pen.leaf(((x * .4, y - .03), (x * 1.2, y), (x * 1.75, y + size * .5), (x * 1.55, y + size)), .024, 255, 60)
    _pineapple(pen)
    for x, y in ((0, .285), (.040, .272), (.155, .245), (.262, .055)):
        pen.dot(x, y, .0085, 235)
    for c in (((.115, .19), (.175, .27), (.205, .20), (.165, .175)), ((.06, .245), (.09, .33), (.135, .30), (.115, .262))):
        pen.stroke(curve(c, 30), np.linspace(.0062, .0030, 30), 225)
    return pen.image
