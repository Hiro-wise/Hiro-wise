"""Procedural sound effects, synthesised from scratch (no samples, no licences).

The renderer records (time_s, kind, intensity) cues; mix() turns them into a
16-bit stereo WAV track that is muxed into the video.
"""
import wave

import numpy as np

SR = 44100
_rng = np.random.default_rng(7)


def _t(sec):
    return np.arange(int(SR * sec)) / SR


def _lowpass(x, k):
    k = max(1, int(k))
    return np.convolve(x, np.ones(k) / k, mode="same")


def _env(n, attack=0.002, decay=0.1):
    t = np.arange(n) / SR
    a = np.clip(t / attack, 0, 1)
    return a * np.exp(-t / decay)


def hit(intensity):
    t = _t(0.28)
    f = 150 + 60 * min(intensity, 3)
    sweep = np.sin(2 * np.pi * np.cumsum(f * np.exp(-t * 9) + 45) / SR)
    thump = sweep * _env(len(t), 0.001, 0.09)
    n = _rng.standard_normal(len(t))
    crack = (n - _lowpass(n, 6)) * _env(len(t), 0.0005, 0.03)
    return (0.9 * thump + 0.55 * crack) * min(1.0, 0.45 + 0.25 * intensity)


def clash(block=False):
    t = _t(0.6)
    base = 520 if block else 1250
    out = np.zeros_like(t)
    for m, a in ((1.0, 1.0), (1.51, 0.6), (2.13, 0.45), (2.76, 0.3), (3.9, 0.2)):
        out += a * np.sin(2 * np.pi * base * m * t + _rng.uniform(0, 6))
    out *= _env(len(t), 0.0005, 0.16 if block else 0.22)
    n = _rng.standard_normal(len(t)) * _env(len(t), 0.0003, 0.01)
    return 0.35 * out + 0.4 * n


def wall():
    t = _t(0.06)
    return 0.18 * np.sin(2 * np.pi * 420 * t) * _env(len(t), 0.001, 0.015)


def bump():
    t = _t(0.15)
    return 0.5 * np.sin(2 * np.pi * (110 + 80 * np.exp(-t * 30)) * t) * _env(len(t), 0.001, 0.05)


def whoosh():
    t = _t(0.35)
    n = _lowpass(_rng.standard_normal(len(t)), 8)
    shape = np.sin(np.pi * np.clip(t / 0.35, 0, 1)) ** 2
    return 0.7 * n * shape


def zap():
    t = _t(0.3)
    sq = np.sign(np.sin(2 * np.pi * (1800 - 4000 * t) * t))
    n = _rng.standard_normal(len(t))
    return (0.18 * sq + 0.25 * (n - _lowpass(n, 3))) * _env(len(t), 0.001, 0.08)


def shoot():
    t = _t(0.12)
    return 0.3 * np.sin(2 * np.pi * (900 - 2500 * t) * t) * _env(len(t), 0.0005, 0.03)


def explode():
    t = _t(0.9)
    n = _lowpass(_rng.standard_normal(len(t)), 30)
    boom = np.sin(2 * np.pi * (70 * np.exp(-t * 3) + 30) * t)
    return (1.2 * n * _env(len(t), 0.002, 0.25) + 0.8 * boom * _env(len(t), 0.002, 0.3))


def chime(freqs, step=0.07, dur=0.6):
    out = np.zeros(int(SR * (dur + step * len(freqs))))
    for i, f in enumerate(freqs):
        t = _t(dur)
        s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * _env(len(t), 0.003, 0.25)
        o = int(i * step * SR)
        out[o:o + len(s)] += 0.28 * s
    return out


def ko():
    t = _t(1.6)
    n = _lowpass(_rng.standard_normal(len(t)), 40)
    boom = np.sin(2 * np.pi * (60 * np.exp(-t * 2) + 25) * t)
    return 1.3 * (n * _env(len(t), 0.002, 0.4) + boom * _env(len(t), 0.002, 0.6))


SOUNDS = {
    "hit": hit, "clash": lambda i: clash(False), "block": lambda i: clash(True),
    "wall": lambda i: wall(), "bump": lambda i: bump(), "whoosh": lambda i: whoosh(),
    "zap": lambda i: zap(), "shoot": lambda i: shoot(), "explode": lambda i: explode(),
    "ko": lambda i: ko(), "fight": lambda i: chime([523, 659, 784, 1047]),
    "win": lambda i: chime([392, 523, 659, 784, 1047], 0.09, 0.9),
    "adapt": lambda i: chime([196, 147], 0.12, 0.3),
}


def mix(cues, duration, path):
    n = int(SR * (duration + 2))
    L = np.zeros(n)
    R = np.zeros(n)
    last = {}
    for t, kind, inten, pan in sorted(cues, key=lambda c: c[0]):
        if kind == "wall" and t - last.get(kind, -1) < 0.08:
            continue
        last[kind] = t
        s = SOUNDS[kind](inten)
        o = int(t * SR)
        if o >= n:
            continue
        s = s[: n - o]
        gl, gr = np.sqrt(0.5 - 0.4 * pan), np.sqrt(0.5 + 0.4 * pan)
        L[o:o + len(s)] += s * gl
        R[o:o + len(s)] += s * gr
    st = np.stack([L, R], 1)[: int(SR * duration)]
    st = np.tanh(st * 1.2)
    st /= max(1e-6, np.abs(st).max()) / 0.89
    data = (st * 32767).astype("<i2").tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)
