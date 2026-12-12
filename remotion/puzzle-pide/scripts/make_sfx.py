"""Synthesize every sound effect of the video (no samples, no licences): numpy only.

python3 scripts/make_sfx.py  ->  public/sfx/*.wav (48 kHz, 16-bit, stereo)

Each sound is shaped with envelopes, FFT filters and a short room reverb so it sits softly
under the ambient bed. Highs are rolled off (gentle mix, nothing grating).
"""
import os
import wave

import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "sfx")
rng = np.random.default_rng(7)


# ---------- helpers ----------
def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def spectral(x, fn):
    """Filter by multiplying the spectrum with fn(freqs)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * fn(f), len(x))


def lp(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))


def hp(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bp(x, lo, hi, order=2):
    return lp(hp(x, lo, order), hi, order)


def sweep_bp(x, f_start, f_end, q=2.0):
    """Time-varying resonant band-pass (state-variable filter)."""
    n = len(x)
    fc = np.geomspace(f_start, f_end, n)
    y = np.zeros(n)
    low = band = 0.0
    damp = 1 / q
    for i in range(n):
        f = 2 * np.sin(np.pi * min(fc[i], SR / 6) / SR)
        high = x[i] - low - damp * band
        band += f * high
        low += f * band
        y[i] = band
    return y


def adsr(n, a, d, s, r, sustain_len=None):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = n - a_n - d_n - r_n if sustain_len is None else int(sustain_len * SR)
    s_n = max(s_n, 0)
    e = np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False) ** 2,
        np.linspace(1, s, d_n, endpoint=False),
        np.full(s_n, s),
        np.linspace(s, 0, r_n) ** 2,
    ])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def exp_dec(n, tau, attack=0.002):
    t = np.arange(n) / SR
    a = np.clip(t / attack, 0, 1) if attack > 0 else 1
    return a * np.exp(-t / tau)


def tone(freq, dur, phase=0.0):
    """freq may be a scalar or an array (glide)."""
    n = int(dur * SR)
    f = np.full(n, freq) if np.isscalar(freq) else np.asarray(freq)[:n]
    return np.sin(2 * np.pi * np.cumsum(f) / SR + phase)


def reverb(x, size=0.6, mix=0.18, damp=4500):
    n_ir = int(size * SR)
    ir = rng.standard_normal(n_ir) * np.exp(-np.arange(n_ir) / SR / (size / 5))
    ir = lp(ir, damp)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n_ir
    wet = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    dry = np.pad(x, (0, n_ir))
    return (1 - mix) * dry + mix * wet * 0.6


def fade_tail(x, ms=8):
    n = int(ms / 1000 * SR)
    x = x.copy()
    x[:min(n // 4, len(x))] *= np.linspace(0, 1, min(n // 4, len(x)))
    x[-n:] *= np.linspace(1, 0, n)
    return x


def trim_silence(x, thresh=1e-4):
    idx = np.where(np.abs(x) > thresh)[0]
    return x[: idx[-1] + int(0.02 * SR)] if len(idx) else x


def save(name, x, peak=-3.0, pan=0.0, width=0.0):
    """pan -1..1 (constant power); width adds a tiny Haas offset for space."""
    if x.ndim == 1:
        x = trim_silence(x)
        x = fade_tail(x)
        theta = (pan + 1) * np.pi / 4
        l, r = x * np.cos(theta), x * np.sin(theta)
        if width > 0:
            d = int(width * SR)
            r = np.concatenate([np.zeros(d), r[:-d]]) * 0.9 + r * 0.1
        x = np.stack([l, r], 1) * np.sqrt(2)
    m = np.max(np.abs(x)) or 1
    x = x / m * 10 ** (peak / 20)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def place(buf, x, at):
    i = int(at * SR)
    end = min(len(buf), i + len(x))
    buf[i:end] += x[: end - i]
    return buf


# ---------- sounds ----------
def pop():  # piece pops out of the head
    d = 0.22
    f = np.geomspace(260, 880, int(d * SR))
    x = tone(f, d) * exp_dec(int(d * SR), 0.05, 0.004)
    x += 0.25 * tone(f * 2, d) * exp_dec(int(d * SR), 0.025, 0.004)
    return reverb(lp(x, 3500), 0.4, 0.15)


def whoosh(d=0.6, f0=350, f1=1600, q=1.4):
    x = sweep_bp(noise(d), f0, f1, q) * adsr(int(d * SR), d * 0.55, 0.0, 1, d * 0.45)
    return reverb(lp(x, 4500), 0.5, 0.2)


def wood_click(freqs=(1150, 2300, 3300), tau=0.018, body=170):
    d = 0.25
    n = int(d * SR)
    x = sum(tone(f, d) * exp_dec(n, tau * (1 - k * 0.25), 0.0005) / (k + 1)
            for k, f in enumerate(freqs))
    x += 0.6 * bp(noise(d), 1200, 4000) * exp_dec(n, 0.004, 0.0003)
    x += 0.8 * tone(body, d) * exp_dec(n, 0.035, 0.001)
    return lp(x, 6500)


def click_soft():  # piece settles inside the thought cloud
    return reverb(wood_click((900, 1800, 2600), 0.014, 210) * 0.8, 0.35, 0.2)


def snap():  # puzzle pieces lock: double transient "tık"
    a = wood_click((1500, 2900, 4000), 0.012, 190)
    x = np.zeros(int(0.3 * SR))
    place(x, a * 0.55, 0.0)
    place(x, a, 0.011)
    return reverb(x, 0.35, 0.14)


def snap_final():  # the last piece: bigger, warmer lock with a low thump
    x = np.zeros(int(1.2 * SR))
    a = wood_click((1300, 2600, 3700), 0.016, 150)
    place(x, a * 0.5, 0.0)
    place(x, a * 1.0, 0.014)
    d = 0.5
    thump = tone(np.geomspace(140, 70, int(d * SR)), d) * exp_dec(int(d * SR), 0.09, 0.002)
    place(x, thump * 1.3, 0.012)
    return reverb(x, 0.9, 0.22)


def bell(freq, d=3.0, tau=1.1):
    n = int(d * SR)
    partials = [(1, 1.0, 1.0), (2.0, 0.45, 0.6), (2.76, 0.25, 0.45), (4.07, 0.12, 0.3), (5.4, 0.05, 0.2)]
    x = sum(a * tone(freq * r, d, k) * exp_dec(n, tau * td, 0.003) for k, (r, a, td) in enumerate(partials))
    return lp(x, 7000)


def chime():  # golden burst: a soft major-9 bell cluster + shimmer
    d = 3.6
    x = np.zeros(int(d * SR))
    for k, f in enumerate([523.25, 659.25, 783.99, 987.77, 1174.66]):
        place(x, bell(f, d - 0.3, 1.2) * (0.9 - k * 0.1), 0.045 * k)
    # shimmer: tiny high glints, rolled off
    for k in range(9):
        f = rng.uniform(1800, 3000)
        g = tone(f, 0.5) * exp_dec(int(0.5 * SR), 0.12, 0.005) * 0.12
        place(x, g, 0.08 + k * 0.11)
    return reverb(lp(x, 6000), 1.4, 0.3)


def boing():  # "almost" - pieces bounce back
    d = 0.55
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 420 * np.exp(-t * 1.6) * (1 + 0.06 * np.sin(2 * np.pi * 11 * t)) + 160
    x = tone(f, d) * exp_dec(n, 0.18, 0.004)
    x += 0.2 * tone(f * 2, d) * exp_dec(n, 0.08, 0.004)
    return reverb(lp(x, 3000), 0.4, 0.15)


def clunk():  # wrong fit
    d = 0.4
    n = int(d * SR)
    x = tone(np.geomspace(150, 95, n), d) * exp_dec(n, 0.07, 0.001)
    x += 0.5 * lp(noise(d), 900) * exp_dec(n, 0.03, 0.001)
    x += 0.25 * tone(410, d) * exp_dec(n, 0.05, 0.001)
    return reverb(x, 0.4, 0.15)


def scatter():
    x = whoosh(0.9, 1800, 300, 1.2)
    return x


def breath(inhale=True):
    d = 2.6
    x = sweep_bp(noise(d), 500 if inhale else 1200, 1200 if inhale else 450, 0.8)
    env = np.sin(np.pi * np.linspace(0, 1, int(d * SR))) ** 1.6
    return lp(x * env, 3000)


def birds():
    x = np.zeros(int(2.6 * SR))
    at = 0.05
    for g in range(4):
        for k in range(rng.integers(2, 4)):
            d = rng.uniform(0.06, 0.11)
            n = int(d * SR)
            t = np.arange(n) / SR
            base = rng.uniform(2600, 3400)
            f = base + 900 * np.sin(np.pi * t / d) * (1 if k % 2 else -0.6)
            c = tone(f, d) * np.sin(np.pi * t / d) ** 2
            place(x, c * rng.uniform(0.6, 1.0), at)
            at += d + rng.uniform(0.02, 0.05)
        at += rng.uniform(0.25, 0.45)
    return reverb(lp(x, 5200), 0.8, 0.3)


def thud(f=95):
    d = 0.3
    n = int(d * SR)
    x = tone(np.geomspace(f * 1.6, f, n), d) * exp_dec(n, 0.06, 0.002)
    x += 0.35 * lp(noise(d), 700) * exp_dec(n, 0.02, 0.001)
    return reverb(x, 0.3, 0.12)


def knead():  # soft dough pushes
    d = 0.35
    n = int(d * SR)
    x = lp(noise(d), 600) * adsr(n, 0.03, 0.08, 0.3, 0.2)
    x += 0.6 * tone(np.geomspace(120, 80, n), d) * exp_dec(n, 0.07, 0.01)
    return x


def chop():
    a = wood_click((850, 1700, 2500), 0.02, 130)
    x = np.zeros(int(0.3 * SR))
    place(x, bp(noise(0.05), 2000, 5000) * exp_dec(int(0.05 * SR), 0.008, 0.0005) * 0.4, 0.0)
    place(x, a, 0.012)
    return reverb(x, 0.3, 0.12)


def beep():  # pedestrian signal (waiting)
    d = 0.14
    n = int(d * SR)
    x = tone(880, d) * adsr(n, 0.008, 0.02, 0.8, 0.05)
    x += 0.2 * tone(1760, d) * adsr(n, 0.008, 0.02, 0.5, 0.05)
    return reverb(lp(x, 4000), 0.4, 0.15)


def green():  # signal turns green: rising two-note chirp
    x = np.zeros(int(1.0 * SR))
    for k, f in enumerate([659.25, 987.77]):
        d = 0.35
        n = int(d * SR)
        place(x, bell(f, d, 0.12) * adsr(n, 0.005, 0.1, 0.7, 0.2), 0.14 * k)
    return reverb(x, 0.5, 0.2)


def car():  # passes left -> right (stereo)
    d = 2.4
    n = int(d * SR)
    t = np.arange(n) / SR
    prox = np.exp(-((t - d / 2) / 0.45) ** 2)
    hum = lp(tone(85 + 25 * np.tanh((d / 2 - t) * 3), d) + 0.4 * tone(170 + 50 * np.tanh((d / 2 - t) * 3), d), 500)
    road = bp(noise(d), 200, 1800)
    x = (0.7 * hum + 0.5 * road) * (0.08 + prox)
    pan = np.clip((t - d / 2) / (d / 2), -1, 1)
    th = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(th), x * np.sin(th)], 1)


def bubble():
    x = np.zeros(int(1.6 * SR))
    at = 0.0
    for k in range(6):
        d = rng.uniform(0.07, 0.12)
        n = int(d * SR)
        f = np.geomspace(rng.uniform(180, 260), rng.uniform(420, 600), n)
        place(x, tone(f, d) * np.sin(np.pi * np.arange(n) / n) * rng.uniform(0.5, 1), at)
        at += rng.uniform(0.15, 0.3)
    return reverb(lp(x, 2500), 0.4, 0.2)


def tick():
    return wood_click((2100, 3200), 0.006, 600) * 0.6


def oven():  # door opens: low thunk + metal ring
    d = 1.2
    n = int(d * SR)
    x = tone(np.geomspace(110, 80, n), d) * exp_dec(n, 0.08, 0.002)
    x += 0.25 * (tone(310, d) + 0.6 * tone(467, d) + 0.3 * tone(782, d)) * exp_dec(n, 0.35, 0.002)
    x += 0.3 * lp(noise(d), 1200) * exp_dec(n, 0.04, 0.001)
    return reverb(x, 0.6, 0.2)


def steam():
    d = 2.2
    n = int(d * SR)
    x = bp(noise(d), 900, 3800) * adsr(n, 0.25, 0.4, 0.6, 1.2)
    x *= 1 + 0.25 * np.sin(2 * np.pi * 3.3 * np.arange(n) / SR)
    return x


def ding():
    return reverb(bell(1318.5, 1.6, 0.5), 0.7, 0.25)


def crunch():
    x = np.zeros(int(1.4 * SR))
    for k in range(3):
        at = 0.05 + k * 0.42
        for j in range(5):
            d = 0.03
            b = bp(noise(d), 700, 3200) * exp_dec(int(d * SR), 0.008, 0.001) * rng.uniform(0.4, 1)
            place(x, b, at + j * rng.uniform(0.015, 0.03))
    return reverb(x, 0.3, 0.12)


def chalk():
    d = 1.3
    n = int(d * SR)
    x = bp(noise(d), 1200, 3500)
    t = np.arange(n) / SR
    strokes = (np.sin(2 * np.pi * 2.4 * t) > -0.2).astype(float)
    strokes = lp(strokes, 40)
    grain = 0.6 + 0.4 * (rng.random(n) > 0.6)
    return x * strokes * grain * adsr(n, 0.05, 0.1, 0.8, 0.2) * 0.6


def market():  # distant murmur
    d = 6.0
    n = int(d * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(7):
        f0 = rng.uniform(250, 700)
        v = bp(noise(d), f0, f0 * 2.2)
        am = 0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(2.5, 5.5) * t + rng.uniform(0, 6)) ** 2
        x += v * am
    x = lp(x, 1600) * adsr(n, 0.6, 0.0, 1, 1.2)
    return reverb(x, 0.8, 0.3)


def swell():  # soft pad for the ending (C maj7, slow attack)
    d = 4.2
    n = int(d * SR)
    x = np.zeros(n)
    for f in [130.81, 196.0, 261.63, 329.63, 493.88]:
        for det in (-0.6, 0.6):
            x += tone(f + det, d) + 0.25 * tone(2 * (f + det), d)
    x = lp(x, 2200) * adsr(n, 1.4, 0.4, 0.8, 2.0)
    return reverb(x, 1.5, 0.3)


def tap():  # impatient foot tap
    return thud(120) * 0.9


def main():
    save("pop", pop(), -4)
    save("whoosh", whoosh(), -6, width=0.012)
    save("click_soft", click_soft(), -6)
    save("snap", snap(), -3)
    save("snap_final", snap_final(), -1.5)
    save("chime", chime(), -3, width=0.015)
    save("boing", boing(), -6)
    save("clunk", clunk(), -4)
    save("scatter", scatter(), -5, width=0.012)
    save("breath_in", breath(True), -14, width=0.01)
    save("breath_out", breath(False), -14, width=0.01)
    save("birds", birds(), -12, pan=-0.3, width=0.01)
    save("tap", tap(), -6)
    save("knead", knead(), -6)
    save("chop", chop(), -5)
    save("beep", beep(), -9)
    save("green", green(), -5)
    save("car", car(), -10)
    save("bubble", bubble(), -8)
    save("tick", tick(), -10)
    save("oven", oven(), -6)
    save("steam", steam(), -16, width=0.012)
    save("ding", ding(), -6)
    save("crunch", crunch(), -8)
    save("chalk", chalk(), -15)
    save("market", market(), -14, width=0.015)
    save("swell", swell(), -8, width=0.015)
    print("ok:", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
