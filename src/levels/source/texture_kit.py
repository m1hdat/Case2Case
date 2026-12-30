"""Hàm vẽ vật liệu dùng chung cho make_textures.py và make_grounds_textures.py. Cần numpy và Pillow."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
N = 1024
rng = np.random.default_rng(38)
yy, xx = np.mgrid[0:N, 0:N] / N


def noise(beta=1.6, sx=1.0, sy=1.0, n=N, low=1.0):
    """Nhiễu lặp liền mạch, 0..1. sx, sy lớn thì kéo dài theo trục đó."""
    f = np.fft.fft2(rng.standard_normal((n, n)))
    ky, kx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij")
    r = np.hypot(kx * sx, ky * sy)
    a = np.where(r < low, 0, 1 / np.maximum(r, 1) ** beta)
    v = np.fft.ifft2(f * a).real
    lo, hi = np.percentile(v, [1, 99])
    return np.clip((v - lo) / (hi - lo), 0, 1)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.array(a) * (1 - t) + np.array(b) * t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, radius):
    """Làm mờ Gauss một ảnh N x N, vẫn lặp liền mạch vì tính trong miền tần số."""
    fy, fx = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N), indexing="ij")
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * radius) ** 2 * (fx ** 2 + fy ** 2))).real


def save(name, rgb, height=None, strength=2.0):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
    if height is not None:
        h = height * strength * N / 256
        dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
        dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
        nrm = np.dstack([-dx, dy, np.ones_like(h)])
        nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
        Image.fromarray(((nrm * .5 + .5) * 255).astype(np.uint8)).save(os.path.join(OUT, name + "_n.png"))
