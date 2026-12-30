"""Nhạc cụ và công cụ âm thanh tổng hợp bằng số học: không dùng mẫu thu của ai. Cần numpy, scipy; ffmpeg để nén OGG.
Mọi hàm nhạc cụ trả về mảng một kênh, 44100 mẫu mỗi giây, biên độ khoảng -1..1."""
import os, subprocess, tempfile, wave
import numpy as np
from scipy import signal as sg

R = 44100
NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """Tần số của nốt viết kiểu "A4", "F#3", "Bb2"."""
    k = NOTES[name[0]] + name.count("#") - name[1:].count("b"); return 440.0 * 2 ** ((k + 12 * (int(name[-1]) + 1) - 69) / 12)


def span(s): return np.arange(int(round(s * R))) / R


def band(x, lo=None, hi=None, order=2):
    """Lọc dải; bỏ trống một đầu thì thành lọc thấp hoặc cao."""
    if lo and hi: return sg.sosfilt(sg.butter(order, [lo, hi], "band", fs=R, output="sos"), x)
    return sg.sosfilt(sg.butter(order, lo or hi, "high" if lo else "low", fs=R, output="sos"), x)


def ring(x, f, q):
    """Bộ cộng hưởng tại tần số f, độ ngân q."""
    b, a = sg.iirpeak(min(f, R * .45), q, fs=R); return sg.lfilter(b, a, x)


def fade(x, a=.002, r=.01):
    """Vuốt hai đầu cho khỏi lụp bụp."""
    x = x.copy(); n, m = min(len(x), int(a * R)), min(len(x), int(r * R))
    if n: x[:n] *= np.linspace(0, 1, n)
    if m: x[-m:] *= np.linspace(1, 0, m)
    return x


# ---------------------------------------------------------------- nhạc cụ

def piano(f, s, v=.6, rng=None, felt=.55):
    """Dương cầm bọc nỉ: hoạ âm hơi lệch, tắt dần hai tốc độ, tiếng búa mềm."""
    rng = rng or np.random.default_rng(int(f * 10)); t = span(s + .5); y = np.zeros_like(t); B = 3.2e-4 * (f / 220) ** 1.3; tau = 3.4 * (220 / f) ** .55; top = 7000 * (1 - .55 * felt) * (.55 + .75 * v)
    for n in range(1, 40):
        q = n * f * np.sqrt(1 + B * n * n)
        if q > min(top * 1.8, 15000): break
        a = n ** -1.05 * np.exp(-(q / top) ** 1.6) * abs(np.sin(np.pi * n * .121) + .12) * 1.5; d = tau / (1 + .30 * (n - 1)); p = rng.uniform(0, 6.28)
        y += a * (.72 * np.exp(-t / (d * .32)) + .28 * np.exp(-t / d)) * (np.sin(2 * np.pi * q * t + p) + .6 * np.sin(2 * np.pi * q * (1 + 4e-4 * rng.uniform(.4, 1)) * t + p + .6))
    knock = band(rng.normal(size=len(t)) * np.exp(-t / .009), 70, 900 + 1400 * v) * .22 * v; y = y * .42 + knock; off = t > s; y[off] *= np.exp(-(t[off] - s) / .11); y *= np.clip(t / .0025, 0, 1); return fade(y * v)


def celesta(f, s=2.5, v=.5):
    """Celesta / hộp nhạc: thanh thép gõ nhẹ."""
    t = span(s); y = np.zeros_like(t)
    for k, a, d in ((1, 1, 1.3), (2.0, .10, .8), (3.01, .16, .42), (6.05, .07, .16), (9.8, .035, .07)):
        if k * f < 16000: y += a * np.exp(-t / (d * (880 / f) ** .35)) * np.sin(2 * np.pi * k * f * t)
    return fade(y * v * np.clip(t / .0012, 0, 1), .001, s * .45)


def pluck(f, s=2.2, v=.6, bright=.5, rng=None):
    """Dây gảy (đàn hạc, pizzicato): thuật toán Karplus-Strong."""
    rng = rng or np.random.default_rng(int(f * 7)); n = int(R * s); N = R / f - .5; k = int(N); g = np.exp(-6.9 / (f * s * 1.15)); x = np.zeros(n); e = rng.uniform(-1, 1, k + 1); e = band(e, None, min(1200 + 9000 * bright, 18000), 1); x[:k + 1] = e - np.roll(e, k // 6 + 1) * .7
    a = np.zeros(k + 2); a[0] = 1; w = N - k; a[k] = -g * (1 - w) * .5 - g * w * 0; a[k] = -g * .5 * (1 - w) - g * .5 * w; a[k + 1] = -g * .5; y = sg.lfilter([1], a, x); y = band(y, 40); return fade(y / max(1e-6, np.abs(y).max()) * v, .001, .12)


def bow(f, s, v=.5, voices=7, attack=.35, release=.5, color=2600, seed=0, tremolo=0, vib=.0035):
    """Dàn dây kéo: nhiều sóng răng cưa hơi lệch nhau, rung nhẹ, lọc qua thùng đàn."""
    rng = np.random.default_rng(seed + int(f * 13)); t = span(s + release); y = np.zeros_like(t); H = int(min(9000, R * .4) / f); ph = np.arange(4096) / 4096; table = sum(np.sin(2 * np.pi * n * ph) / n * np.exp(-n * f / 6500) for n in range(1, max(2, H)))
    for i in range(voices):
        r = rng.uniform(4.6, 5.9); drift = 1 + rng.normal(0, .0016) + vib * np.clip(t / .6, 0, 1) * np.sin(2 * np.pi * r * t + rng.uniform(0, 6.3)); p = np.cumsum(f * drift) / R + rng.uniform(); y += np.interp(p % 1, ph, table, period=1) * (1 + .10 * np.sin(2 * np.pi * rng.uniform(.2, .6) * t + i))
    y = y / voices ** .75; y = band(y, None, color, 2) + .35 * ring(y, 290, 3) + .22 * ring(y, 720, 4); y = band(y, max(38, f * .6)); e = np.clip(t / attack, 0, 1) ** 1.4 * np.where(t > s, np.exp(-(t - s) / (release * .32)), 1)
    if tremolo: e = e * (1 - .45 * (.5 + .5 * np.sin(2 * np.pi * tremolo * t)))
    return fade(y * e * v * .5, .002, .05)


def reed(f, s, v=.5, attack=.05, release=.16, seed=0):
    """Clarinet: hoạ âm lẻ, hơi thở nhẹ."""
    rng = np.random.default_rng(seed + int(f)); t = span(s + release); d = 1 + .0028 * np.clip((t - .35) / .5, 0, 1) * np.sin(2 * np.pi * 5.0 * t); p = 2 * np.pi * np.cumsum(f * d) / R; y = sum(a * np.sin(n * p) for n, a in ((1, 1), (2, .05), (3, .42), (4, .04), (5, .20), (7, .09), (9, .035)) if n * f < 9000); y += band(rng.normal(size=len(t)), 900, 4000) * .012; e = np.clip(t / attack, 0, 1) * np.where(t > s, np.exp(-(t - s) / (release * .35)), 1) * (1 - .15 * np.exp(-t / .2)); return fade(band(y * e, None, 3400, 1) * v * .55, .002, .03)


def timpani(f=65, s=2.2, v=.8, rng=None):
    rng = rng or np.random.default_rng(int(f)); t = span(s); y = sum(a * np.exp(-t / d) * np.sin(2 * np.pi * f * k * t * (1 + .012 * np.exp(-t / .05))) for k, a, d in ((1, 1, .75), (1.5, .55, .5), (1.99, .35, .36), (2.44, .2, .25))); return fade((y * .6 + band(rng.normal(size=len(t)) * np.exp(-t / .02), 60, 700) * .7) * v, .001, .1)


# ---------------------------------------------------------------- không gian, trộn

def room(seconds=2.0, dark=.5, seed=1, predelay=.018, early=True):
    """Đáp ứng xung hai kênh của một căn phòng tưởng tượng."""
    rng = np.random.default_rng(seed); n = int(R * seconds * 1.2); t = np.arange(n) / R; out = []
    for c in range(2):
        w = rng.normal(size=n); y = sum(band(w, lo, hi, 2) * 10 ** (-3 * t / (seconds * k)) for lo, hi, k in ((60, 400, 1.0), (400, 2200, .85 - .2 * dark), (2200, 9000, .55 - .35 * dark))); y *= np.clip(t / .02, 0, 1)
        if early:
            for d in rng.uniform(.006, .07, 9): y[int(d * R)] += rng.choice((-1, 1)) * 14 * np.exp(-d / .04)
        out.append(np.concatenate((np.zeros(int(predelay * R)), y)))
    a = np.stack(out, 1); return a / np.sqrt((a ** 2).sum(0).mean())


def wet(x, ir, amount=.25, dry=1.0):
    """Thêm tiếng vang; vào một hoặc hai kênh, ra hai kênh."""
    x = np.stack((x, x), 1) if x.ndim == 1 else x; n = len(x) + len(ir) - 1; y = np.zeros((n, 2)); y[:len(x)] = x * dry
    for c in range(2): y[:, c] += sg.fftconvolve(x[:, c], ir[:, c]) * amount
    return y


class Score:
    """Bản phối: đặt từng nốt vào thời điểm, độ lớn và vị trí trái phải."""

    def __init__(self, seconds, tail=5.0): self.n = int(round(seconds * R)); self.y = np.zeros((self.n + int(tail * R), 2))

    def add(self, x, at, gain=1.0, pan=0.0):
        i = int(round(at * R)); m = min(len(x), len(self.y) - i)
        if m <= 0: return
        a = (pan + 1) * np.pi / 4; self.y[i:i + m, 0] += x[:m] * gain * np.cos(a); self.y[i:i + m, 1] += x[:m] * gain * np.sin(a)

    def loop(self, ir=None, amount=.3):
        """Khép vòng: phần ngân ở cuối cộng ngược về đầu nên lặp lại không nghe thấy mối nối."""
        y = wet(self.y, ir, amount) if ir is not None else self.y; out = np.zeros((self.n, 2))
        for i in range(0, len(y), self.n): part = y[i:i + self.n]; out[:len(part)] += part
        return out


def level(y, rms_db=-20.0, peak_db=-1.0):
    """Đưa về độ to mong muốn, chặn đỉnh thật mềm."""
    y = y * 10 ** (rms_db / 20) / max(1e-9, np.sqrt((y ** 2).mean())); lim = 10 ** (peak_db / 20); k = np.abs(y).max() / lim
    return np.tanh(y / lim * 1.05) / np.tanh(max(1.05, k * 1.05)) * lim if k > 1 else y


def loudness(y, seconds=.2):
    """Độ to tai người nghe được (cân trọng số A) của đoạn to nhất, tính bằng dB."""
    m = y.mean(1) if y.ndim == 2 else y; n = len(m); q = np.fft.rfftfreq(n, 1 / R) ** 2; w = min(n, int(seconds * R))
    a = np.fft.irfft(np.fft.rfft(m) * 1.2589 * 12194 ** 2 * q ** 2 / ((q + 20.6 ** 2) * np.sqrt((q + 107.7 ** 2) * (q + 737.9 ** 2)) * (q + 12194 ** 2)), n)
    c = np.concatenate([[0], np.cumsum(a * a)]); return 10 * np.log10(max(1e-12, (c[w:] - c[:-w]).max() / w))


def match(y, loud, peak_db=-2.0):
    """Đưa về độ to nghe được mong muốn; đỉnh vượt trần thì nén mềm thay vì cắt cụt."""
    lim = 10 ** (peak_db / 20)
    for _ in range(5): y = y * 10 ** ((loud - loudness(y)) / 20) / lim; a = np.abs(y); y = np.where(a > .5, np.sign(y) * (.5 + .5 * np.tanh((a - .5) / .5)), y) * lim
    return y


def trim(y, below_db=-56.0, tail=.05):
    """Cắt phần đuôi đã tắt hẳn rồi vuốt cho êm."""
    a = np.abs(y).max(1) if y.ndim == 2 else np.abs(y); loud = np.where(a > a.max() * 10 ** (below_db / 20))[0]; y = y[:min(len(y), loud[-1] + int(tail * R))]
    return np.stack([fade(c, 0, tail) for c in y.T], 1) if y.ndim == 2 else fade(y, 0, tail)


def save(path, y, quality=None):
    """Ghi .wav; nếu đường dẫn là .ogg thì nén bằng ffmpeg."""
    y = np.clip(y, -1, 1); d = (y * 32767 + np.random.default_rng(0).uniform(-.5, .5, y.shape)).round().clip(-32768, 32767).astype("<i2"); target = path if path.endswith(".wav") else tempfile.mktemp(".wav")
    with wave.open(target, "wb") as w: w.setnchannels(1 if y.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(R); w.writeframes(d.tobytes())
    if target != path: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", target, "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", str(quality or 4), path], check=True); os.remove(target)
    print(f"{os.path.basename(path):24s} {len(y) / R:6.2f} s  {os.path.getsize(path) // 1024:5d} KB  đỉnh {20 * np.log10(np.abs(y).max() + 1e-9):6.1f} dB  trung bình {10 * np.log10((y ** 2).mean() + 1e-12):6.1f} dB", flush=True)
