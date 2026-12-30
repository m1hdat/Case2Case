"""Tổng hợp mọi tiếng động của vụ án. Chạy: python make_sounds.py <thư mục ra> [tên...]
Tiếng ngắn ghi .wav cho nhạy, tiếng dài hơn một giây rưỡi và tiếng nền ghi .ogg cho nhẹ."""
import os, sys, zlib
import numpy as np
from scipy import signal as sg
from synth import R, band, bow, celesta, fade, hz, match, piano, pluck, ring, room, save, span, timpani, trim, wet

SMALL, HALL = room(.45, .7, 3, .004), room(1.9, .45, 5, .022)
SOUNDS = {}


def sound(**o):
    """Đăng ký một tiếng. loop: lặp vòng; loud: độ to nghe được của đoạn to nhất (dB)."""
    def keep(f): SOUNDS[f.__name__] = (f, o); return f
    return keep


def rng_of(name): return np.random.default_rng(zlib.crc32(name.encode()))


def place(parts, seconds):
    """Đặt các tiếng nhỏ (thời điểm, mảng, độ to) vào một băng dài."""
    y = np.zeros(int(seconds * R))
    for at, x, g in parts: i = int(at * R); m = min(len(x), len(y) - i); y[i:i + m] += x[:m] * g
    return y


def burst(rng, s, lo, hi, tau): t = span(s); return band(rng.normal(size=len(t)) * np.exp(-t / tau), lo, hi)


def modes(freqs, taus, amps, s, rng=None):
    """Vật rắn bị gõ: tổng các dao động tắt dần."""
    t = span(s); r = rng or np.random.default_rng(0); return sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) for f, d, a in zip(freqs, taus, amps)) * np.clip(t / .0006, 0, 1)


def periodic(rng, n, lo, hi, slope=0.0):
    """Nhiễu lặp vòng không mối nối: dựng thẳng trên phổ."""
    f = np.fft.rfftfreq(n, 1 / R); a = np.where((f > lo) & (f < hi), 1.0, 0) * np.maximum(f, 20) ** slope; a *= np.clip((f - lo) / (lo * .5 + 1), 0, 1) * np.clip((hi - f) / (hi * .3), 0, 1); y = np.fft.irfft(a * np.exp(1j * rng.uniform(0, 6.28, len(f))), n); return y / y.std()


def slow(rng, n, lo=1, hi=5, depth=1.0):
    """Đường biến thiên chậm, lặp vòng, trong khoảng 0..1."""
    t = np.arange(n) / n * 2 * np.pi; y = sum(rng.normal() / k ** .5 * np.sin(k * t + rng.uniform(0, 6.28)) for k in range(lo, hi + 1)); y = (y - y.min()) / (y.max() - y.min()); return 1 - depth + depth * y


# ---------------------------------------------------------------- giao diện
@sound(loud=-26)
def tap(r): return wet(place([(0, modes((420, 980, 2300), (.018, .010, .005), (1, .5, .28), .12, r), .8), (0, burst(r, .05, 1500, 6000, .004), .5)], .14), SMALL, .05)[:, 0]


@sound(loud=-22)
def paper(r): t = span(.30); e = np.exp(-((t - .07) / .05) ** 2) + .55 * np.exp(-((t - .19) / .045) ** 2); return band(r.normal(size=len(t)) * e * (.55 + .45 * np.abs(band(r.normal(size=len(t)), None, 90)) * 14).clip(0, 1.6), 1400, 8500)


@sound(loud=-20)
def page(r):
    t = span(.62); sweep = np.exp(-((t - .20) / .10) ** 2); y = band(r.normal(size=len(t)), 700, 3200) * sweep * .8 + band(r.normal(size=len(t)), 2500, 9000) * np.exp(-((t - .27) / .07) ** 2); crackle = np.zeros_like(t); [crackle.__setitem__(slice(i, i + 200), burst(r, 200 / R, 2000, 9000, .0012)[:200] * r.uniform(.3, 1)) for i in (r.uniform(.12, .48, 26) * R).astype(int)]; return y + crackle * .8 + place([(.40, burst(r, .12, 90, 700, .018), .9)], .62)


@sound(loud=-21)
def book(r): return wet(place([(0, modes((95, 170, 320), (.07, .05, .03), (1, .6, .3), .3, r), .9), (0, burst(r, .2, 200, 1800, .02), .9), (.10, page(r), .55)], .8), SMALL, .10)[:, 0]


@sound(loud=-21)
def note(r):
    """Bút chì ghi nhanh, kèm một tiếng chuông nhỏ: có manh mối mới."""
    k = []; at = .02
    for i in range(6): s = r.uniform(.045, .085); t = span(s); k.append((at, band(r.normal(size=len(t)) * np.sin(np.pi * t / s) ** .7 * (1 + .6 * np.sin(2 * np.pi * r.uniform(60, 110) * t)), 2100, 6800), r.uniform(.35, .6))); at += s + r.uniform(.012, .045)
    return wet(place([*k, (.30, celesta(hz("G5"), 1.5, .20), 1), (.40, celesta(hz("D6"), 1.5, .16), 1)], 2.0), HALL, .10)[:, 0]


@sound(loud=-20)
def discover(r): return wet(place([(i * .085, celesta(hz(n), 1.8, .30 - .02 * i), 1) for i, n in enumerate(("E5", "G5", "B5", "F#6", "B6"))] + [(.0, bow(hz("E3"), 1.0, .22, attack=.4, release=.8), 1)], 2.2), HALL, .16)[:, 0]


@sound(loud=-20)
def right(r): return wet(place([(0, celesta(hz("E5"), 1.4, .34), 1), (.13, celesta(hz("B5"), 1.6, .34), 1), (0, pluck(hz("E3"), 1.4, .32, .35), 1)], 1.8), HALL, .14)[:, 0]


@sound(loud=-22)
def wrong(r): return wet(place([(0, piano(hz("E2"), 1.0, .55), .9), (.012, piano(hz("F2"), 1.0, .5), .8), (.0, modes((70, 118), (.10, .06), (1, .5), .4, r), .4)], 1.7), HALL, .10)[:, 0]


@sound(loud=-18)
def solved(r):
    k = [(i * .055, pluck(hz(n), 2.0, .30, .5), 1) for i, n in enumerate(("E3", "B3", "E4", "G4", "B4", "E5", "G5", "B5"))] + [(.46, celesta(hz(n), 2.6, .22), 1) for n in ("E6", "G#5", "B5")] + [(.30, bow(hz(n), 1.6, .24, attack=.5, release=1.1, seed=i), 1) for i, n in enumerate(("E3", "B3", "G#4"))]; return wet(place(k, 3.6), HALL, .18)[:int(3.9 * R)]


@sound(loud=-22)
def accuse(r): return wet(place([(0, timpani(hz("E2") * .75, 2.4, .9, r), 1), (.0, piano(hz("E1"), 2.2, .8), .9), *[(.02, bow(hz(n), .5, .42, attack=.03, release=1.5, color=2200, seed=i), 1) for i, n in enumerate(("E2", "Bb2", "F3", "E3"))]], 3.0), HALL, .22)[:int(3.4 * R)]


@sound(loud=-21)
def chapter(r): return wet(place([(0, piano(hz("A1"), 3.0, .7), 1), (.01, piano(hz("E2"), 3.0, .55), .8), (.02, piano(hz("A2"), 3.0, .45), .7), (.0, timpani(55, 2.4, .5, r), .7), (.55, celesta(hz("C6"), 2.4, .16), 1), (.80, celesta(hz("B5"), 2.4, .14), 1), (.0, bow(hz("A2"), 1.8, .22, attack=.6, release=1.2), 1)], 3.8), HALL, .24)[:int(4.2 * R)]


# ---------------------------------------------------------------- đồ vật
@sound(loud=-21)
def pick_up(r): return wet(place([(0, burst(r, .22, 500, 4000, .05), .55), (.05, modes((2650, 4120, 6900), (.09, .06, .03), (.5, .35, .2), .35, r), .34)], .5), SMALL, .10)[:, 0]


@sound(loud=-25)
def put_back(r): return wet(place([(0, modes((210, 460, 1250), (.05, .03, .015), (1, .6, .3), .25, r), .7), (.0, burst(r, .1, 300, 2500, .012), .6), (.05, modes((2650, 4120), (.05, .03), (.4, .2), .2, r), .22)], .42), SMALL, .10)[:, 0]


@sound(loud=-23)
def door_open(r):
    """Tay nắm xoay, chốt nhả, bản lề kêu khẽ."""
    t = span(.75); f = 34 + 46 * (t / .75) ** .8 + 5 * np.sin(2 * np.pi * 2.3 * t); p = np.cumsum(f) / R; k = np.diff(np.floor(p), prepend=0) * r.uniform(.5, 1, len(t)); squeak = sum(ring(k, q, 26) * a for q, a in ((520, 1), (910, .8), (1480, .5), (2350, .22))) * np.sin(np.pi * t / .75) ** .8
    return wet(place([(0, modes((1350, 2300, 3700), (.02, .014, .01), (.6, .5, .3), .12, r), .5), (.05, modes((160, 340, 700), (.05, .03, .02), (1, .7, .4), .25, r), .5), (.10, squeak / np.abs(squeak).max(), .16)], .95), SMALL, .16)[:, 0]


@sound(loud=-27)
def door_close(r): return wet(place([(0, modes((88, 150, 262, 510), (.10, .07, .05, .03), (1, .8, .5, .3), .5, r), .8), (0, burst(r, .2, 120, 1500, .022), .8), (.055, modes((1200, 2150, 3400), (.02, .016, .01), (.6, .5, .3), .12, r), .35)], .8), HALL, .07)[:, 0]


@sound(loud=-22)
def door_locked(r): return wet(place([(a, x, g) for q, g in ((0, 1), (.13, .8), (.34, .9)) for a, x in ((q, modes((190, 420, 930), (.03, .02, .012), (1, .7, .5), .16, r)), (q + .012, modes((1500, 2600, 4100), (.018, .013, .008), (.5, .5, .3), .1, r)))], .7), SMALL, .14)[:, 0]


@sound(loud=-24)
def thud(r):
    """Quả cầu đá rơi xuống sàn gỗ rồi lăn một đoạn."""
    t = span(1.3); roll = band(r.normal(size=len(t)), 70, 420) * np.clip(1 - t / 1.25, 0, 1) ** 1.6 * (.6 + .4 * np.sin(2 * np.pi * np.cumsum(9 * (1 - .6 * t / 1.3)) / R)); return wet(place([(0, modes((46, 74, 131, 240), (.22, .16, .09, .05), (1, .9, .5, .3), .9, r), 1), (0, modes((310, 470, 720), (.045, .03, .02), (.8, .6, .35), .3, r), .8), (0, burst(r, .3, 60, 2600, .016), 1.3), (.24, modes((58, 96, 190), (.10, .07, .04), (1, .6, .3), .4, r), .42), (.24, burst(r, .12, 100, 1800, .010), .4), (.36, roll, .30)], 1.8), HALL, .11)[:, 0]


@sound(loud=-26)
def pop(r): return wet(place([(0, burst(r, .08, 300, 12000, .0022), 1.6), (0, modes((190, 330), (.020, .012), (1, .6), .15, r), .7)], .3), HALL, .16)[:int(1.0 * R), 0]


def smash(r, seconds=2.1):
    """Bàn ghế nặng đổ sập, sứ và thuỷ tinh vỡ."""
    k = []
    for at, g in ((0, 1), (.10, .7), (.22, .95), (.41, .6), (.55, .85), (.83, .45), (1.05, .3)):
        b = r.uniform(.8, 1.3); k += [(at, modes(np.array((62, 118, 205, 390, 760)) * b, (.12, .09, .06, .04, .02), (1, .9, .7, .5, .25), .6, r), g), (at, burst(r, .25, 90, 3200, .020), g * 1.1)]
    for at in np.sort(r.gamma(2.0, .22, 70)): k.append((min(at + .08, seconds - .2), modes(r.uniform(2300, 9000, 3), r.uniform(.012, .06, 3), (1, .7, .4), .2, r), r.uniform(.03, .16)))
    return place(k, seconds)


@sound(loud=-20)
def crash(r): return wet(smash(r), HALL, .16)[:int(3.0 * R)]


def wail(r):
    """Tiếng thét của món đồ chơi: hơi rít qua lưỡi gà cao su, vút lên rồi tụt dần, khàn đi và nghẹn lại."""
    s = 3.7; t = span(s); f = np.interp(t, (0, .16, .42, 1.0, 1.7, 2.5, 3.1, 3.5, s), (430, 760, 930, 900, 780, 560, 380, 250, 170)); wob = 1 + .018 * np.sin(2 * np.pi * 6.3 * t) * np.clip(t, 0, 1) + .012 * band(r.normal(size=len(t)), None, 14) * 60; p = np.cumsum(f * wob) / R; saw = 2 * (p % 1) - 1; saw = band(saw, None, 9000); sub = np.sign(np.sin(np.pi * p)) * np.interp(t, (0, 1.4, 2.4, s), (.02, .10, .45, .8)); gurgle = 1 - np.interp(t, (0, 1.8, 2.6, s), (0, .05, .40, .85)) * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(np.interp(t, (0, s), (31, 13))) / R)); y = np.tanh((saw + sub) * 1.6 + band(r.normal(size=len(t)), 1500, 8000) * .22)
    y = .55 * y * .35 + ring(y, 980, 2.4) + .75 * ring(y, 2150, 3.5) + .45 * ring(y, 3500, 4.5); e = np.interp(t, (0, .05, .35, 1.6, 2.6, 3.2, s), (0, .55, 1, .92, .55, .22, 0)); return y * gurgle * e / 1.6


@sound(loud=-14)
def balloon_scream(r): return wet(wail(r), HALL, .20)[:int(4.9 * R)]


@sound(loud=-13)
def poirot_scream(r):
    """Poirot hét thật to: giọng nam, nguyên âm A."""
    s = 1.75; t = span(s); f = np.interp(t, (0, .10, .35, 1.1, 1.5, s), (235, 360, 418, 402, 330, 240)) * (1 + .013 * np.sin(2 * np.pi * 5.6 * t) * np.clip(t / .4, 0, 1)) * (1 + .010 * band(r.normal(size=len(t)), None, 30) * 40); p = np.cumsum(f) / R; x = p % 1; glottis = np.where(x < .62, np.sin(np.pi * x / .62) ** 2, 0); g = np.diff(glottis, prepend=0) * 26; g *= 1 - .22 * (np.floor(p) % 2) * np.clip(t / .5, 0, 1); g += band(r.normal(size=len(t)), 1200, 6500) * .10 * (.4 + glottis)
    y = 1.0 * ring(g, 820, 7) + .72 * ring(g, 1290, 9) + .42 * ring(g, 2650, 13) + .30 * ring(g, 3550, 14) + .05 * g; e = np.interp(t, (0, .06, .3, 1.15, s), (0, .7, 1, .9, 0)); return wet(np.tanh(y * e * 1.5) * .8, HALL, .20)[:int(2.9 * R)]


@sound(loud=-16)
def murder_night(r):
    """21:15, nghe từ dưới sảnh: đồ đạc đổ sập trên gác, một khoảng lặng ngắn, rồi tiếng thét."""
    up = band(smash(r, 2.4), None, 2300); return wet(place([(0, up, 1.0), (.0, modes((38, 57, 84), (.35, .25, .16), (1, .8, .5), 1.4, r), .5), (1.95, wail(r), .60)], 6.2), HALL, .30)[:int(7.4 * R)]


@sound(loud=-17)
def door_ram(r):
    """Harry và Stephen dùng ghế dài gỗ sồi phá cửa: ba cú húc, cú cuối gỗ nứt và cửa bật."""
    hit = lambda g: place([(0, modes((52, 92, 158, 290, 470), (.16, .12, .08, .045, .03), (1, .9, .6, .4, .25), .8, r), g), (0, burst(r, .3, 80, 2600, .020), g * 1.2), (.03, modes((880, 1500), (.03, .02), (.5, .3), .2, r), g * .3)], 1.0)
    crack = place([(t, burst(r, .16, 500, 7000, .010), r.uniform(.3, .9)) for t in np.sort(r.uniform(0, .5, 16))], .8); return wet(place([(0, hit(.75), 1), (1.15, hit(.9), 1), (2.30, hit(1.1), 1), (2.32, crack, 1.0), (2.55, smash(r, 2.4)[:R], .22)], 3.9), HALL, .22)[:int(4.6 * R)]


@sound(loud=-22)
def stamp(r): return wet(place([(0, modes((86, 148, 260), (.05, .035, .02), (1, .7, .4), .25, r), .9), (0, burst(r, .1, 200, 3200, .009), 1.0), (.012, paper(r)[:int(.16 * R)], .5)], .4), SMALL, .08)[:, 0]


@sound(loud=-15)
def trap(r):
    """Cái bẫy của hung thủ chạy lại từ đầu: đồ đạc đổ, rồi quả bóng thét."""
    return wet(place([(0, smash(r, 1.9), .8), (1.15, wail(r), .7)], 5.0), HALL, .20)[:int(5.6 * R)]


@sound(loud=-18)
def telephone(r):
    """Chuông điện thoại quay số đầu thập niên 1930: reng reng, nghỉ, reng reng."""
    k = []
    for at in (0, .62, 2.6, 3.22):
        for i in range(10): b = (1080, 1335)[i % 2]; k.append((at + i * .040, modes(np.array((1, 2.41, 3.9, 5.2)) * b, (.42, .20, .10, .06), (1, .5, .35, .2), 1.2, r), .30))
    return wet(place(k, 4.9), SMALL, .12)[:int(5.0 * R)]


# ---------------------------------------------------------------- bước chân
def step(name, surface):
    def make(r):
        heel, toe = r.uniform(.92, 1.08), r.uniform(.088, .115)
        if surface == "wood": k = [(0, modes(np.array((96, 172, 330)) * heel, (.045, .030, .018), (1, .6, .3), .22, r), .8), (0, burst(r, .08, 260, 1900, .008), .7), (toe, modes(np.array((120, 235)) * heel, (.03, .02), (1, .5), .15, r), .32), (toe, burst(r, .08, 400, 2600, .007), .30), (r.uniform(.03, .16), modes((r.uniform(500, 900),), (.03,), (1,), .1, r), .05)]
        elif surface == "carpet": k = [(0, modes(np.array((74, 128)) * heel, (.050, .030), (1, .5), .22, r), .8), (0, burst(r, .16, 120, 900, .026), .6), (toe, burst(r, .16, 200, 1500, .030), .28)]
        elif surface == "stone": k = [(0, modes(np.array((150, 410, 1900, 3300)) * heel, (.025, .016, .008, .005), (.8, .6, .5, .3), .16, r), .7), (0, burst(r, .06, 900, 6500, .0045), .9), (toe, burst(r, .08, 1200, 6000, .007), .35), (toe, modes((230 * heel,), (.02,), (1,), .1, r), .22)]
        elif surface == "grass": k = [(0, modes((68 * heel, 112), (.05, .03), (1, .4), .22, r), .6), (.004, burst(r, .22, 700, 3800, .040), .42), (toe * .8, burst(r, .24, 900, 5200, .055), .34)] + [(at, burst(r, .03, 1500, 6000, .002), r.uniform(.05, .20)) for at in r.uniform(0, .22, 14)]
        else:
            k = [(0, modes((82 * heel, 140), (.045, .03), (1, .5), .2, r), .42)]
            for at in np.sort(np.r_[r.uniform(0, .10, 26), r.uniform(.08, .24, 30)]): k.append((at, burst(r, .03, r.uniform(900, 2400), r.uniform(4000, 9000), r.uniform(.0012, .005)), r.uniform(.10, .5) * (1 - at * 2.4)))
        return wet(place(k, .42), HALL if surface == "stone" else SMALL, {"wood": .10, "carpet": .04, "stone": .05, "gravel": .02, "grass": .01}[surface])[:int(.6 * R), 0]
    make.__name__ = name; return make


for s_ in ("wood", "carpet", "stone", "gravel", "grass"):
    for i_ in range(1, 5): SOUNDS[f"step_{s_}_{i_}"] = (step(f"step_{s_}_{i_}", s_), {"loud": -30})


# ---------------------------------------------------------------- ngôi nhà ban đêm: tiếng lẻ thỉnh thoảng vọng tới
def groan(r, s, slow_hz, fast_hz, woods=((310, 1), (560, .8), (930, .5), (1540, .22))):
    """Gỗ già cọt kẹt: những cú trượt rồi bám li ti dội qua thớ gỗ."""
    t = span(s); f = np.interp(t, (0, s * .35, s * .7, s), (slow_hz, fast_hz, fast_hz * .8, slow_hz * .7)) * (1 + .22 * slow(r, len(t), 3, 11)); p = np.cumsum(f) / R; k = np.diff(np.floor(p), prepend=0) * r.uniform(.3, 1, len(t))
    y = sum(ring(k, q * r.uniform(.93, 1.07), 15) * a for q, a in woods); return y / np.abs(y).max() * np.sin(np.pi * t / s) ** .7


def settle(r): return place([(0, modes((118, 187, 306, 540), (.10, .07, .05, .03), (.8, .8, .5, .3), .6, r), .5), (0, burst(r, .1, 300, 2400, .006), .4)], .8)


def creak(name, plan):
    def make(r):
        """Từng đoạn: (lúc, dài bao lâu, nhịp chậm, nhịp nhanh, to nhỏ); nhịp 0 là một tiếng gỗ dằn xuống."""
        k = [(at, groan(r, s, a, b) if a else settle(r), g) for at, s, a, b, g in plan]; return wet(band(place(k, max(at + s for at, s, *_ in plan) + .3), None, 2600), HALL, .34)[:int(4.5 * R)]
    make.__name__ = name; return make


for n_, plan_ in enumerate((((0, 1.1, 19, 44, 1),), ((0, .45, 30, 52, .8), (.62, .75, 22, 38, 1)), ((0, .8, 0, 0, 1), (.30, .60, 26, 47, .35)), ((0, .35, 34, 60, .5), (.42, .30, 30, 50, .6), (.95, .9, 16, 33, 1))), 1): SOUNDS[f"creak_{n_}"] = (creak(f"creak_{n_}", plan_), {"loud": -32})


def moan(name, s, curve):
    def make(r):
        """Gió rít qua khe cửa sổ: tiếng ồn dải rất hẹp, cao độ lên rồi xuống."""
        t = span(s); f = np.interp(t, np.linspace(0, s, len(curve)), curve) * (1 + .03 * slow(r, len(t), 4, 14)); y = np.zeros_like(t)
        for h, a in ((1, 1), (2.01, .26), (3.02, .08)): p = 2 * np.pi * np.cumsum(f * h) / R; u, v = (band(r.normal(size=len(t)), None, 16) for _ in range(2)); y += a * (u * np.cos(p) + v * np.sin(p)) / u.std()
        y += .55 * band(r.normal(size=len(t)), 120, 520); return wet(y * np.sin(np.pi * t / s) ** 1.7 * (.55 + .45 * slow(r, len(t), 2, 6)), HALL, .22)[:int((s + 1.2) * R)]
    make.__name__ = name; return make


for n_, (s_, c_) in enumerate(((4.6, (250, 330, 520, 430, 270)), (5.4, (300, 420, 380, 610, 440, 280)), (3.8, (210, 300, 370, 240))), 1): SOUNDS[f"gust_{n_}"] = (moan(f"gust_{n_}", s_, c_), {"loud": -32})


def hoot(r, s, f, quiver=0.0):
    """Một tiếng cú: gần như một nốt sáo thở, có thể rung bần bật."""
    t = span(s); p = 2 * np.pi * np.cumsum(f * np.interp(t, (0, .07, s * .75, s), (.88, 1, .985, .92))) / R; y = np.sin(p) + .11 * np.sin(2 * p) + .05 * np.sin(3 * p) + .05 * band(r.normal(size=len(t)), f * .7, f * 1.6)
    return y * np.clip(t / .07, 0, 1) * np.clip((s - t) / .16, 0, 1) * (1 - quiver * (.5 + .5 * np.sin(2 * np.pi * 12.5 * t)))


def owl(name, plan, far):
    def make(r): return wet(band(place([(at, hoot(r, s, f, q), g) for at, s, f, q, g in plan], plan[-1][0] + plan[-1][1] + .1), 250, 3200), HALL, far, .7)[:int(8 * R)]
    make.__name__ = name; return make


SOUNDS["owl_1"] = (owl("owl_1", ((0, .85, 800, 0, .9), (2.7, .14, 770, 0, .5), (3.0, 1.55, 805, .75, 1)), .55), {"loud": -33})
SOUNDS["owl_2"] = (owl("owl_2", ((0, .5, 690, 0, .7), (.95, 1.0, 705, 0, 1)), .85), {"loud": -36})


# ---------------------------------------------------------------- nền, lặp vòng
@sound(loop=True, loud=-24)
def wind(r):
    n = 16 * R; y = periodic(r, n, 90, 420, -.9) * slow(r, n, 1, 4, .75) + .55 * periodic(r, n, 300, 900, -.6) * slow(r, n, 2, 7, .92) ** 1.6 + .14 * periodic(r, n, 700, 5000, -1.0) * slow(r, n, 1, 6, .8) ** 2; z = periodic(r, n, 95, 430, -.9) * slow(r, n, 1, 4, .75); return np.stack((y + .5 * z, y - .5 * z), 1)


@sound(loop=True, loud=-30)
def fire(r):
    n = 12 * R; y = .20 * periodic(r, n, 35, 190, -.7) * slow(r, n, 3, 14, .6) + .035 * periodic(r, n, 900, 7000, -.4) * slow(r, n, 2, 9, .7)
    for at in r.uniform(0, 12, 170):
        g = r.pareto(2.2) * .10 + .03; x = burst(r, .05, r.uniform(500, 2200), r.uniform(3500, 11000), r.uniform(.0008, .006)) * min(g, 1.1); i = (int(at * R) + np.arange(len(x))) % n; y[i] += x
    for at in r.uniform(0, 12, 7): x = modes((r.uniform(110, 260), r.uniform(500, 900)), (.05, .02), (1, .5), .25, r) * .32; i = (int(at * R) + np.arange(len(x))) % n; y[i] += x
    return y


@sound(loud=-21)
def running(r):
    """Ba bốn người chạy gấp lên gác rồi dọc hành lang: tiếng chân dồn dập tới gần."""
    parts = []
    for i, (pace, first) in enumerate(((.262, .0), (.285, .13), (.24, .34), (.30, .62))):
        for k in range(int((3.1 - first) / pace)): at = first + k * pace + r.normal(0, .012); foot = step(f"step_wood_{k % 4 + 1}", "wood")(r); parts.append((max(0, at), foot[:int(.4 * R)] if foot.ndim == 1 else foot[:int(.4 * R), 0], (.35 + .65 * min(1, at / 2.6)) * r.uniform(.75, 1.15)))
    return wet(place(parts, 3.6), HALL, .16)[:int(4.0 * R)]


@sound(loop=True, loud=-31)
def clock(r):
    """Đồng hồ quả lắc trong sảnh: tích, tắc, mỗi giây một nhịp."""
    n = 8 * R; y = np.zeros(n)
    for i in range(8):
        tock = i % 2; x = wet(place([(0, modes(np.array((1750, 2620, 3900)) * (.80 if tock else 1), (.012, .009, .006), (.8, .6, .3), .1, r), .5), (0, modes(np.array((180, 305, 520)) * (.86 if tock else 1), (.07, .05, .03), (1, .7, .4), .35, r), .6), (0, burst(r, .03, 700, 4500, .0025), .5), (.038, modes((2300,), (.008,), (1,), .06, r), .10)], .5), HALL, .05)[:, 0]; j = (int(i * R + 200) + np.arange(len(x))) % n; y[j] += x
    return y


@sound(loop=True, loud=-25)
def fountain(r):
    n = 10 * R; y = .30 * periodic(r, n, 500, 6500, -.5) * slow(r, n, 4, 18, .35)
    for at in r.uniform(0, 10, 900):
        f = r.uniform(480, 2600); s = r.uniform(.012, .045); t = span(s * 4); x = np.sin(2 * np.pi * f * (t + .5 * t * t / s * .16)) * np.exp(-t / s) * np.clip(t / .001, 0, 1) * r.uniform(.05, .5) * (900 / f) ** .4; i = (int(at * R) + np.arange(len(x))) % n; y[i] += x
    return y


@sound(loop=True, loud=-35)
def drip(r):
    """Vòi nước phòng tắm nhỏ từng giọt xuống men sứ."""
    n = 13 * R; y = np.zeros(n); tiles = room(.8, .15, 7, .006)
    for at in np.cumsum((.4, 1.9, 2.2, 1.7, 2.4, 1.8, 2.1)):
        t = span(.09); f = r.uniform(820, 1050); drop = np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * np.clip(t / .05, 0, 1) ** 2)) / R) * np.exp(-t / .016) * np.clip(t / .002, 0, 1); x = wet(place([(0, burst(r, .03, 1500, 9000, .0016), .22), (.006, drop, r.uniform(.6, 1))], .2), tiles, .16)[:, 0]; i = (int(at * R) + np.arange(len(x))) % n; y[i] += x
    return y


@sound(loop=True, loud=-33)
def simmer(r):
    """Nồi nước dùng sôi lăn tăn trên bếp than."""
    n = 11 * R; y = .10 * periodic(r, n, 220, 1500, -.6) * slow(r, n, 3, 12, .5)
    for at in r.uniform(0, 11, 420):
        s = r.uniform(.010, .030); f = r.uniform(210, 720); t = span(s * 5); x = np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * t / (s * 5))) / R) * np.exp(-t / s) * np.clip(t / .002, 0, 1) * r.uniform(.05, .45); i = (int(at * R) + np.arange(len(x))) % n; y[i] += x
    return y


def main(out, only):
    os.makedirs(out, exist_ok=True)
    for n in only or SOUNDS:
        f, o = SOUNDS[n]; y = f(rng_of(n)); y = match(y if o.get("loop") else trim(y), o["loud"]); long = o.get("loop") or len(y) > 1.5 * R
        [os.remove(q) for q in (os.path.join(out, n + e) for e in (".wav", ".ogg")) if os.path.exists(q)]; save(os.path.join(out, n + (".ogg" if long else ".wav")), y, 3 if o.get("loop") else 4)


if __name__ == "__main__": main(sys.argv[1], sys.argv[2:])
