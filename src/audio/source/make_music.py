"""Phổ và phối nhạc nền. Chạy: python make_music.py <thư mục ra> [tên...]
title_theme: "God Rest Ye Merry, Gentlemen" (dân ca Anh, đã hết bản quyền); epilogue_theme: "Silent Night" (Gruber, 1818, đã hết bản quyền).
story_theme, house_theme, inquiry_theme, finale_theme, dead_march: viết riêng cho trò chơi này. Bản nào cũng lặp vòng không có mối nối."""
import multiprocessing, os, sys
import numpy as np
from synth import R, Score, band, bow, celesta, hz, level, piano, pluck, reed, room, save, timpani

CHORDS = {"Em": "E G B", "C": "C E G", "Am": "A C E", "B": "B D# F#", "B7": "B D# F# A", "G": "G B D", "D": "D F# A", "Dm": "D F A", "E7": "E G# B D", "F": "F A C", "Bb": "Bb D F", "G7": "G B D F", "Dm6": "D F A B", "Go": "G# B D F", "E": "E G# B"}


def tones(chord, low, count):
    """Các nốt của hợp âm xếp từ thấp lên cao, bắt đầu không thấp hơn nốt low."""
    names = CHORDS[chord].split(); base = hz(low); out = []
    for o in range(1, 8): out += [(hz(n + str(o)), n + str(o)) for n in names if hz(n + str(o)) >= base * .999]
    return [n for _, n in sorted(out)[:count]]


def line(score, notes, start, beat, play, gain, pan=0.0, gap=.96):
    """Một bè: chuỗi (nốt hoặc "-", số phách)."""
    at = start
    for n, d in notes:
        if n != "-": score.add(play(hz(n), d * beat * gap), at * beat, gain, pan)
        at += d
    return at


def up(notes, k): return [(n if n == "-" else n[:-1] + str(int(n[-1]) + k), d) for n, d in notes]


def title_theme():
    beat = 60 / 74; bars = 22; s = Score(bars * 4 * beat, 6); rng = np.random.default_rng(1)
    first = [("E4", 1), ("E4", 1), ("B4", 1), ("B4", 1), ("A4", 1), ("G4", 1), ("F#4", 1), ("E4", 1), ("D4", 1), ("E4", 1), ("F#4", 1), ("G4", 1), ("A4", 1), ("B4", 3)]
    third = [("B4", 1), ("C5", 1), ("A4", 1), ("B4", 1), ("C5", 1), ("D5", 1), ("E5", 1), ("B4", 1), ("A4", 1), ("G4", 1), ("E4", 1), ("F#4", 1), ("G4", 1), ("A4", 2)]
    glad = [("G4", 1), ("A4", 1), ("B4", 2), ("C5", 1), ("B4", 1), ("B4", 1), ("A4", 1), ("G4", 1), ("F#4", 1), ("E4", 2), ("G4", .5), ("F#4", .5), ("E4", 1), ("A4", 2), ("G4", 1), ("A4", 1), ("B4", 1), ("C5", 1), ("D5", 1), ("E5", 1), ("B4", 1), ("A4", 1), ("G4", 1), ("F#4", 1), ("E4", 3)]
    harmony = ["Em", "Em", "Em", "Em", "C", "B", "Em", "Em", "C", "B", "Am", "G", "Em", "D", "G", "B7", "Em", "D", "G", "B7", "Em", "Em"]
    bells, wind, violins = (lambda f, d: celesta(f, max(1.6, d * 2.2), .5)), (lambda f, d: reed(f, d, .5)), (lambda f, d: bow(f, d, .5, attack=.16, release=.5, color=3400, seed=4))
    line(s, up(first, 1), 7, beat, bells, .30, .18); line(s, first, 23, beat, wind, .24, -.22); line(s, up(first, 1), 23, beat, bells, .10, .35)
    line(s, third, 39, beat, violins, .30, -.12); line(s, up(third, 1), 39, beat, bells, .10, .3)
    line(s, glad, 54, beat, violins, .32, -.10); line(s, up(glad[13:], 1), 68, beat, bells, .09, .3)
    for b, c in enumerate(harmony):
        t = b * 4 * beat; low = tones(c, "E2", 1)[0]; soft = .7 if b < 6 else 1.0
        s.add(bow(hz(low), 4 * beat * .97, .5, attack=.5, release=.9, color=900, seed=b), t, .26 * soft, .25); s.add(pluck(hz(low), 2.4, .6, .25, rng), t, .20 * soft, .2); s.add(pluck(hz(low), 2.0, .5, .2, rng), t + 2 * beat, .12 * soft, .2)
        for i, n in enumerate(tones(c, "G3", 3)): s.add(bow(hz(n), 4 * beat * .96, .4, attack=.7, release=1.0, color=1700, seed=b * 5 + i), t, .075 * soft, -.45 + .45 * i)
        if b >= 5:
            for i, n in enumerate((tones(c, "B2", 5) + tones(c, "B2", 5)[3:0:-1])[:8]): s.add(pluck(hz(n), 1.8, .5, .45, rng), t + i * beat / 2 + rng.uniform(0, .008), .085 if b < 14 else .11, -.35 + .09 * i)
    for t, n, g in ((0, "E6", .10), (1.5, "B5", .08), (4, "G6", .07), (5.5, "F#6", .07)): s.add(celesta(hz(n), 3.2, .5), t * beat, g, .4)
    s.add(timpani(hz("E2"), 2.4, .5, rng), 0, .16); s.add(timpani(hz("D2"), 2.4, .5, rng), 52 * beat, .16); s.add(timpani(hz("B1"), 2.4, .5, rng), 76 * beat, .18); s.add(timpani(hz("E2"), 2.6, .5, rng), 80 * beat, .16)
    return s.loop(room(2.6, .5, 11), .30), -20.5


def story_theme():
    """Điệu van-xơ giọng La thứ, ngờ vực mà hóm hỉnh."""
    beat = 60 / 100; bars = 34; s = Score(bars * 3 * beat, 6); rng = np.random.default_rng(2)
    a = [("E5", 2), ("C5", 1), ("B4", 1), ("C5", 1), ("E5", 1), ("D5", 2), ("A4", 1), ("F5", 1.5), ("E5", .5), ("D5", 1), ("B4", 2), ("G#4", 1), ("E5", 1), ("D5", 1), ("B4", 1), ("C5", 2), ("A4", 1), ("-", 1), ("A4", .5), ("B4", .5), ("C5", .5), ("D5", .5)]
    b = [("E5", 2), ("A5", 1), ("G5", 1), ("F5", 1), ("C5", 1), ("D5", 2), ("F5", 1), ("F5", 1), ("D5", 1), ("Bb4", 1), ("G#4", 1), ("B4", 1), ("D5", 1), ("E5", 1.5), ("F5", .5), ("D5", 1), ("C5", 1), ("B4", .5), ("G#4", .5), ("A4", 1), ("A4", 3)]
    c = [("G4", 1), ("C5", 1), ("E5", 1), ("G5", 2), ("E5", 1), ("F5", 1), ("D5", 1), ("B4", 1), ("F5", 2), ("D5", 1), ("E5", 1), ("C5", 1), ("A4", 1), ("A5", 2), ("F5", 1), ("D5", 1), ("F5", 1), ("G#5", 1), ("E5", 3)]
    harmony = ["Am", "Am"] + ["Am", "Am", "Dm", "Dm", "E7", "E7", "Am", "Am"] + ["Am", "F", "Dm", "Bb", "E7", "E7", "Am", "Am"] + ["C", "C", "G7", "G7", "Am", "F", "Go", "E7"] + ["Am", "F", "Dm", "Bb", "E7", "E7", "Am", "Am"]
    solo, strings, keys = (lambda f, d: reed(f / 2, d, .55)), (lambda f, d: bow(f, d, .5, attack=.12, release=.4, color=3600, seed=9)), (lambda f, d: piano(f, d, .55, rng))
    line(s, a, 6, beat, solo, .34, -.18); line(s, b, 30, beat, solo, .32, -.18); line(s, b, 30, beat, strings, .10, .3); line(s, c, 54, beat, strings, .27, .16); line(s, c, 54, beat, keys, .13, 0); line(s, b, 78, beat, solo, .30, -.18); line(s, up(b, 1), 78, beat, lambda f, d: celesta(f, 1.6, .5), .10, .4)
    for i, h in enumerate(harmony):
        t = i * 3 * beat; root = tones(h, "E2" if i % 2 == 0 else "A2", 1)[0]; s.add(pluck(hz(root), 1.8, .7, .22, rng), t, .30, .12); s.add(piano(hz(root), 1.2, .4, rng), t, .20, .05)
        for k in (1, 2): [s.add(piano(hz(n), .30, .34 if k == 1 else .28, rng, .7), t + k * beat + rng.uniform(0, .006), .15, -.1 + .1 * j) for j, n in enumerate(tones(h, "A3", 3))]
        if 18 <= i < 26: [s.add(bow(hz(n), 3 * beat * .95, .4, attack=.4, release=.6, color=1500, seed=i * 3 + j), t, .07, -.4 + .4 * j) for j, n in enumerate(tones(h, "C4", 3))]
        if i % 8 == 1: s.add(celesta(hz("E6"), 2.4, .4), t + 2 * beat, .10, .45); s.add(celesta(hz("F6"), 2.4, .4), t + 2.5 * beat, .08, .45)
    return s.loop(room(1.7, .5, 12), .20), -21.0


def house_theme():
    """Khi đi lại trong nhà: rất thưa, như căn nhà đang nín thở."""
    rng = np.random.default_rng(19); part = 8.0; plan = ["Am", "F", "Dm", "E", "C", "Bb", "Dm6", "E7", "Am", "Dm"]; s = Score(part * len(plan), 8)
    for i, h in enumerate(plan):
        t = i * part; s.add(bow(hz(tones(h, "A1", 1)[0]) * (2 if hz(tones(h, "A1", 1)[0]) < 60 else 1), part * .98, .4, attack=2.4, release=2.6, color=520, seed=i), t, .22, 0)
        [s.add(bow(hz(n), part * .95, .35, attack=2.8, release=2.8, color=1000, seed=i * 4 + j, vib=.002), t + .2 * j, .055, -.5 + .5 * j) for j, n in enumerate(tones(h, "E3", 3))]
        at = t + rng.uniform(.4, 1.0); scale = tones(h, "E4", 7)
        while at < t + part - .8: s.add(piano(hz(scale[rng.integers(0, len(scale))]), 2.6, rng.uniform(.22, .42), rng), at, .24, rng.uniform(-.4, .4)); at += rng.choice((1.1, 1.6, 2.2, 2.9))
        if i % 3 == 1: s.add(celesta(hz("E5"), 3.4, .4), t + 5.0, .10, .5); s.add(celesta(hz("F5"), 3.4, .36), t + 5.7, .09, .5)
    return s.loop(room(3.4, .6, 13), .42), -25.0


def inquiry_theme():
    """Khi đi hỏi chuyện từng người: bè trầm gảy bước đều, kèn clarinet dò dẫm một câu hỏi nhắc lại từ story_theme."""
    beat = 60 / 76; bars = 24; s = Score(bars * 4 * beat, 6); rng = np.random.default_rng(41)
    harmony = ["Am", "Am", "Dm", "E7", "Am", "F", "Dm6", "E7", "C", "G", "Am", "E7", "F", "Dm", "Bb", "E7", "Am", "Am", "Dm", "E7", "F", "Dm6", "E7", "Am"]
    ask = [("-", 4), ("E4", 1.5), ("C4", .5), ("B3", 1), ("C4", 1), ("-", 1), ("D4", 1), ("F4", 1.5), ("E4", .5), ("G#3", 3), ("-", 1), ("-", 2), ("A3", .5), ("B3", .5), ("C4", .5), ("D4", .5), ("F4", 2), ("E4", 1), ("C4", 1), ("B3", 1.5), ("D4", .5), ("F4", 1), ("D4", 1), ("E4", 3), ("-", 1)]
    reply = [("G5", 2), ("E5", 1), ("C5", 1), ("D5", 2), ("B4", 2), ("C5", 1.5), ("D5", .5), ("E5", 1), ("C5", 1), ("B4", 3), ("-", 1), ("A4", 1), ("C5", 1), ("F5", 2), ("E5", 1), ("D5", 1), ("A4", 2), ("Bb4", 1.5), ("D5", .5), ("F5", 1), ("D5", 1), ("E5", 3), ("-", 1)]
    line(s, ask, 0, beat, lambda f, d: reed(f, d, .5, attack=.08), .26, -.2); line(s, reply, 32, beat, lambda f, d: bow(f, d, .4, attack=.3, release=.7, color=2300, seed=43), .13, .25); line(s, up(reply, 1), 32, beat, lambda f, d: celesta(f, max(1.6, d * 2), .4), .06, .4)
    line(s, ask[:19], 64, beat, lambda f, d: reed(f, d, .5, attack=.08), .22, -.2)
    for b, h in enumerate(harmony):
        t = b * 4 * beat; low = tones(h, "E2", 3); walk = [low[0], low[1], low[2], low[1]]
        [s.add(pluck(hz(n), 1.3, .6, .20, rng), t + k * beat + rng.uniform(0, .008), .25 if k == 0 else .16, .1) for k, n in enumerate(walk) if not (b % 4 == 3 and k == 3)]
        [s.add(pluck(hz(n), .7, .4, .35, rng), t + (k + .5) * beat + rng.uniform(0, .01), .060, -.35 + .2 * j) for k in (1, 3) for j, n in enumerate(tones(h, "A3", 3))]
        [s.add(bow(hz(n), 4 * beat * .95, .35, attack=1.2, release=1.2, color=900, seed=b * 3 + j, vib=.002), t, .050, -.4 + .4 * j) for j, n in enumerate(tones(h, "E3", 3))]
        if b % 8 == 7: s.add(celesta(hz("E6"), 2.6, .4), t + 3 * beat, .08, .45); s.add(celesta(hz("F6"), 2.6, .4), t + 3.5 * beat, .06, .45)
    return s.loop(room(2.4, .55, 18), .28), -24.0


def finale_theme():
    """Mọi người có mặt: nhịp tim, dây đàn bè trầm nhích từng bước."""
    beat = 60 / 63; bars = 12; s = Score(bars * 4 * beat, 6); rng = np.random.default_rng(23); roots = ["E2", "E2", "F2", "E2", "D2", "E2", "F2", "G2", "F2", "E2", "D#2", "E2"]; upper = [("B4", 4), ("C5", 4), ("C5", 4), ("B4", 4), ("A4", 4), ("G#4", 4), ("A4", 4), ("B4", 4), ("C5", 4), ("B4", 4), ("A4", 4), ("G#4", 4)]
    for b, r in enumerate(roots):
        t = b * 4 * beat; [s.add(bow(hz(r), beat * .42, .6, attack=.03, release=.22, color=1300, seed=b * 8 + k), t + k * beat, .30 if k % 2 == 0 else .20, .15) for k in range(4)]; s.add(bow(hz(r) * 1, 4 * beat, .4, attack=1.0, release=1.0, color=420, seed=b), t, .16, 0)
        for k in (0, 2): s.add(timpani(hz("E2") * .8, 1.0, .5, rng), t + k * beat, .17); s.add(timpani(hz("E2") * .8, .9, .4, rng), t + k * beat + .26, .10)
        for k in range(8): s.add(pluck(1500 if k % 2 else 1240, .12, .3, .8, rng), t + k * beat / 2, .030, -.5)
    line(s, upper, 0, beat, lambda f, d: bow(f, d, .4, attack=.9, release=1.0, color=2600, seed=31, tremolo=7.5), .085, -.35); line(s, up(upper, 1), 0, beat, lambda f, d: bow(f, d, .4, attack=1.4, release=1.0, color=3200, seed=37, tremolo=8.2), .030, .4)
    line(s, [("-", 8), ("F3", 2), ("G3", 1), ("F3", 1), ("E3", 4), ("-", 8), ("A3", 2), ("G3", 1), ("F3", 1), ("G3", 3), ("G3", 1), ("F3", 4), ("E3", 4)], 0, beat, lambda f, d: reed(f, d, .55, attack=.09), .24, -.15)
    return s.loop(room(2.2, .6, 14), .26), -23.0


def epilogue_theme():
    beat = 60 / 84; bars = 26; s = Score(bars * 3 * beat, 6); rng = np.random.default_rng(5)
    song = [("G4", 1.5), ("A4", .5), ("G4", 1), ("E4", 3)] * 2 + [("D5", 2), ("D5", 1), ("B4", 3), ("C5", 2), ("C5", 1), ("G4", 3)] + [("A4", 2), ("A4", 1), ("C5", 1.5), ("B4", .5), ("A4", 1), ("G4", 1.5), ("A4", .5), ("G4", 1), ("E4", 3)] * 2 + [("D5", 2), ("D5", 1), ("F5", 1.5), ("D5", .5), ("B4", 1), ("C5", 3), ("E5", 3), ("C5", 1.5), ("G4", .5), ("E4", 1), ("G4", 1.5), ("F4", .5), ("D4", 1), ("C4", 6)]
    harmony = ["C"] + ["C"] * 4 + ["G7", "G7", "C", "C"] + ["F", "F", "C", "C"] * 2 + ["G7", "G7", "C", "Am", "C", "G7", "C", "C"] + ["C"]; half, rest = song[:23], song[23:]; n = sum(d for _, d in half)
    line(s, up(half, 1), 3, beat, lambda f, d: celesta(f, max(1.6, d * 1.8), .5), .30, .12); line(s, rest, 3 + n, beat, lambda f, d: bow(f, d, .5, attack=.14, release=.5, color=3300, seed=2), .27, -.1); line(s, up(rest, 1), 3 + n, beat, lambda f, d: celesta(f, 2.0, .5), .12, .25)
    for i, h in enumerate(harmony[:bars]):
        t = i * 3 * beat; s.add(bow(hz(tones(h, "E2", 1)[0]), 3 * beat * .97, .4, attack=.5, release=.8, color=700, seed=i), t, .20, .1); [s.add(bow(hz(q), 3 * beat * .95, .35, attack=.6, release=.8, color=1500, seed=i * 3 + j), t, .055, -.45 + .45 * j) for j, q in enumerate(tones(h, "E3", 3))]; k = tones(h, "C3", 5); [s.add(pluck(hz(k[j]), 2.0, .5, .4, rng), t + q * beat / 2, .13, -.3 + .1 * q) for q, j in enumerate((0, 2, 3, 4, 3, 2))]
    return s.loop(room(2.6, .45, 15), .30), -20.5


def dead_march():
    """Khúc tang lễ David đàn trong phòng nhạc, nghe vọng qua mấy lớp tường. Viết theo lối hành khúc tang lễ thời Handel: giọng trưởng, nhịp chấm dôi, hợp âm khối."""
    beat = 60 / 45; s = Score(8 * 4 * beat, 6); rng = np.random.default_rng(29)
    tune = [("C5", 2), ("C5", .75), ("C5", .25), ("C5", 1), ("B4", 2), ("B4", .75), ("C5", .25), ("D5", 1), ("C5", 1.5), ("B4", .5), ("A4", 1.5), ("G4", .5), ("G4", 3), ("-", 1), ("E5", 2), ("E5", .75), ("D5", .25), ("C5", 1), ("D5", 2), ("D5", .75), ("C5", .25), ("B4", 1), ("C5", 1), ("B4", 1), ("A4", 2), ("G4", 3), ("-", 1)]
    chords = ["C", "C", "G", "G", "Am", "F", "G", "G", "Am", "Am", "Dm", "G", "Am", "E7", "Am", "Am", "G", "G"]; spans = [2, 2, 2, 2, 2, 2, 3, 1, 2, 2, 2, 2, 1, 1, 1, 1, 3, 1]; at = 0
    line(s, tune, 0, beat, lambda f, d: piano(f, d + .5, .62, rng, .7), .42, .1, 1.0)
    for h, d in zip(chords, spans):
        [s.add(piano(hz(n), d * beat + .3, .42, rng, .8), at * beat + .012 * j, .20, -.15 + .1 * j) for j, n in enumerate(tones(h, "E3", 3))]; at += d
    for b, (one, three) in enumerate([("C", "G"), ("G", "G"), ("A", "F"), ("G", "G"), ("A", "A"), ("D", "G"), ("A", "A"), ("G", "G")]):
        for k, n in ((0, one), (2, three)): [s.add(piano(hz(n + o), 2 * beat, v, rng, .8), (b * 4 + k) * beat, g, -.3) for o, v, g in (("1", .6, .38), ("2", .5, .30))]
        if b in (3, 7): [s.add(piano(hz("G1"), beat, v, rng, .9), (b * 4 + q) * beat, .30, -.3) for q, v in ((2.75, .35), (3, .5), (3.75, .35))]
    y = s.loop(room(3.2, .75, 16, .03), .62); n = len(y); return np.stack([band(np.tile(y[:, c], 2), 55, 1050, 2)[n:] for c in range(2)], 1), -23.0


THEMES = dict(title_theme=title_theme, story_theme=story_theme, house_theme=house_theme, inquiry_theme=inquiry_theme, finale_theme=finale_theme, epilogue_theme=epilogue_theme, dead_march=dead_march)


def render(job): out, name = job; y, rms = THEMES[name](); save(os.path.join(out, name + ".ogg"), level(y, rms, -1.5), 4)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    with multiprocessing.Pool(3) as pool: pool.map(render, [(sys.argv[1], n) for n in sys.argv[2:] or THEMES], chunksize=1)
