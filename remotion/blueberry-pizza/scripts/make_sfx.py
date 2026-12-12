"""Synthesize every sound of the video (no samples, no licences): numpy only.

python3 scripts/make_sfx.py  ->  public/sfx/*.wav (48 kHz, 16-bit, stereo)

Layered sounds: modal synthesis (glockenspiel, marimba, bells, wood), Karplus-Strong strings,
shaped noise (foley), FM and formant voices, and a short room reverb. Highs are rolled off.
"""
import os
import wave

import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "sfx")
rng = np.random.default_rng(11)


# ---------- helpers ----------
def T(dur):
    return np.arange(int(dur * SR)) / SR


def noise(dur):
    return rng.standard_normal(int(dur * SR))


def spectral(x, fn):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * fn(f), len(x))


def lp(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))


def hp(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bp(x, lo, hi, order=2):
    return lp(hp(x, lo, order), hi, order)


def pink(dur):
    x = noise(dur)
    return spectral(x, lambda f: 1 / np.sqrt(np.maximum(f, 20)))


def brown(dur):
    x = np.cumsum(noise(dur))
    return hp(x, 20)


def sweep_bp(x, f0, f1, q=2.0):
    n = len(x)
    fc = np.geomspace(f0, f1, n)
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


def env_exp(n, tau, attack=0.002):
    t = np.arange(n) / SR
    a = np.clip(t / attack, 0, 1) if attack > 0 else 1
    return a * np.exp(-t / tau)


def adsr(n, a, d, s, r):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = max(n - a_n - d_n - r_n, 0)
    e = np.concatenate([np.linspace(0, 1, a_n, endpoint=False) ** 2, np.linspace(1, s, d_n, endpoint=False), np.full(s_n, s), np.linspace(s, 0, r_n) ** 2])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def osc(freq, dur, phase=0.0, kind="sin"):
    n = int(dur * SR)
    f = np.full(n, freq, dtype=float) if np.isscalar(freq) else np.asarray(freq, dtype=float)[:n]
    ph = 2 * np.pi * np.cumsum(f) / SR + phase
    if kind == "sin":
        return np.sin(ph)
    if kind == "saw":  # band-limited-ish saw: few harmonics
        return sum(np.sin(ph * k) / k for k in range(1, 9)) * 0.6
    if kind == "sq":
        return sum(np.sin(ph * k) / k for k in range(1, 12, 2)) * 0.8
    if kind == "tri":
        return sum(((-1) ** ((k - 1) // 2)) * np.sin(ph * k) / k ** 2 for k in range(1, 12, 2)) * 0.9


def glide(f0, f1, dur, curve="exp"):
    n = int(dur * SR)
    return np.geomspace(f0, f1, n) if curve == "exp" else np.linspace(f0, f1, n)


def modal(f, dur, parts, strike=0.0):
    """parts: [(ratio, amp, decay_s)]; strike: noise click level."""
    t = T(dur)
    x = sum(a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t / d) for r, a, d in parts if f * r < SR / 2.5)
    if strike:
        n = int(0.006 * SR)
        x[:n] += strike * bp(noise(0.006), 1500, 6000) * np.linspace(1, 0, n)
    a = np.clip(t / 0.0015, 0, 1)
    return x * a


def glock(f, dur=1.4, bright=1.0):
    return modal(f, dur, [(1, 1, 0.9), (2.76, 0.35 * bright, 0.25), (5.4, 0.12 * bright, 0.09), (8.93, 0.05 * bright, 0.04)], strike=0.15)


def marimba(f, dur=0.8):
    return modal(f, dur, [(1, 1, 0.32), (3.93, 0.28, 0.06), (9.2, 0.06, 0.02)], strike=0.08) + 0.4 * np.sin(2 * np.pi * f * 0.5 * T(dur)) * np.exp(-T(dur) / 0.08)


def bell(f, dur=2.0):
    return modal(f, dur, [(1, 1, 1.2), (2.0, 0.5, 0.8), (2.92, 0.35, 0.5), (4.16, 0.2, 0.3), (5.43, 0.1, 0.18)], strike=0.05)


def wood(f, dur=0.35):
    return modal(f, dur, [(1, 1, 0.05), (2.7, 0.5, 0.025), (5.1, 0.2, 0.012)], strike=0.3)


def metal(f, dur=0.9):
    return modal(f, dur, [(1, 1, 0.25), (2.83, 0.7, 0.18), (5.25, 0.5, 0.12), (7.9, 0.25, 0.07), (11.3, 0.1, 0.05)], strike=0.4)


def ks(f, dur=1.5, damp=0.996, bright=0.5):
    """Karplus-Strong plucked string."""
    n = int(dur * SR)
    p = max(2, int(SR / f))
    buf = lp(rng.uniform(-1, 1, p * 4), 1500 + 4000 * bright)[:p]
    y = np.zeros(n)
    y[:p] = buf
    for i in range(p, n):
        y[i] = damp * 0.5 * (y[i - p] + y[i - p - 1 if i - p - 1 >= 0 else 0])
    return y


def thump(f0=110, f1=50, dur=0.18, tau=0.06):
    return osc(glide(f0, f1, dur), dur) * env_exp(int(dur * SR), tau, 0.001)


def click(dur=0.004, lo=1500, hi=6000):
    return bp(noise(dur), lo, hi) * np.linspace(1, 0, int(dur * SR))


def reverb(x, size=0.7, mix=0.2, damp=4500):
    n_ir = int(size * SR)
    ir = rng.standard_normal(n_ir) * np.exp(-np.arange(n_ir) / SR / (size / 5))
    ir = lp(ir, damp)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n_ir
    wet = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    return (1 - mix) * np.pad(x, (0, n_ir)) + mix * wet * 0.6


def mix(*parts):
    """mix(len_s, (x, at), (y, at) ...) -> buffer"""
    dur = parts[0]
    buf = np.zeros(int(dur * SR))
    for x, at in parts[1:]:
        i = int(at * SR)
        e = min(len(buf), i + len(x))
        if e > i:
            buf[i:e] += x[: e - i]
    return buf


def S(*xs):
    """sum arrays of different lengths (zero-padded)"""
    n = max(len(x) for x in xs)
    return sum(np.pad(x, (0, n - len(x))) for x in xs)


def norm(x):
    m = np.max(np.abs(x)) or 1
    return x / m


def trim(x, thresh=1e-4):
    idx = np.where(np.abs(x) > thresh * (np.max(np.abs(x)) or 1))[0]
    return x[: idx[-1] + int(0.02 * SR)] if len(idx) else x


def save(name, x, peak=-3.0, pan=0.0, width=0.0, keep=False, lpf=9000):
    if x.ndim == 1:
        x = lp(x, lpf)
        if not keep:
            x = trim(x)
        n = min(int(0.006 * SR), len(x) // 4)
        x = x.copy()
        x[:n // 3] *= np.linspace(0, 1, n // 3)
        x[-n:] *= np.linspace(1, 0, n)
        th = (pan + 1) * np.pi / 4
        l, r = x * np.cos(th), x * np.sin(th)
        if width > 0:
            d = int(width * SR)
            r = np.concatenate([np.zeros(d), r[:-d]]) * 0.85 + r * 0.15
        x = np.stack([l, r], 1) * np.sqrt(2)
    m = np.max(np.abs(x)) or 1
    x = x / m * 10 ** (peak / 20)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def stereo(l, r):
    n = max(len(l), len(r))
    return np.stack([np.pad(l, (0, n - len(l))), np.pad(r, (0, n - len(r)))], 1)


def pan_moving(x, p0, p1):
    th = (np.linspace(p0, p1, len(x)) + 1) * np.pi / 4
    return np.stack([x * np.cos(th), x * np.sin(th)], 1) * np.sqrt(2)


def hz(note):
    names = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
    n = names[note[0]] + (1 if "#" in note else 0)
    octv = int(note[-1])
    return 440 * 2 ** ((n + (octv - 4) * 12) / 12)


# ---------- foley & ui ----------
def s_pop():
    d = 0.09
    x = S(osc(glide(380, 1100, d), d) * env_exp(int(d * SR), 0.025, 0.001), 0.4 * click(0.003))
    save("pop", reverb(x, 0.3, 0.12), peak=-4)


def s_whoosh_s():
    d = 0.45
    x = sweep_bp(noise(d), 500, 2600, 1.4) * np.sin(np.pi * np.linspace(0, 1, int(d * SR))) ** 2
    save("whoosh_s", pan_moving(norm(x), -0.4, 0.5), peak=-6)


def s_collects():
    notes = ["G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6", "G6", "A6", "C7", "D7"]
    for k, nt in enumerate(notes):
        f = hz(nt)
        g = glock(f, 1.3, bright=0.8 if f < 1500 else 0.45)
        g2 = glock(f * 2, 0.8, 0.3) * 0.18
        bag = S(bp(noise(0.08), 150, 900) * env_exp(int(0.08 * SR), 0.02) * 0.5, thump(140, 70, 0.12, 0.03) * 0.6)
        x = mix(1.5, (bag, 0), (g, 0.012), (g2, 0.03))
        save(f"collect{k}", reverb(x, 0.9, 0.22), peak=-4, width=0.008)


def s_steps():
    for k in range(3):
        d = 0.12
        tap = bp(noise(d), 250, 1600 + 300 * k) * env_exp(int(d * SR), 0.018) * 0.7
        th = thump(110 + 15 * k, 60, d, 0.025)
        save(f"step{k}", tap + th * 0.8, peak=-8, pan=-0.15 + 0.1 * k)


def s_bite():
    d = 0.5
    parts = [1.0]
    for i in range(7):
        b = bp(noise(0.05), 900, 4200) * env_exp(int(0.05 * SR), 0.008 + rng.uniform(0, 0.01))
        parts.append((b * rng.uniform(0.5, 1), 0.01 + i * 0.016 + rng.uniform(0, 0.008)))
    crunch = mix(*parts)
    chomp = thump(170, 80, 0.2, 0.05)
    x = mix(d, (crunch, 0), (chomp, 0.0), (lp(noise(0.25), 700) * env_exp(int(0.25 * SR), 0.06) * 0.3, 0.05))
    save("bite", reverb(x, 0.4, 0.12), peak=-2)


def s_chew():
    d = 0.9
    parts = [d]
    for i in range(5):
        s = lp(noise(0.11), 650 + 80 * (i % 2)) * np.sin(np.pi * np.linspace(0, 1, int(0.11 * SR)))
        hum = osc(160 + 20 * (i % 2), 0.11) * np.sin(np.pi * np.linspace(0, 1, int(0.11 * SR))) * 0.25
        parts.append((s * 0.8 + hum, i * 0.16))
    save("chew", mix(*parts), peak=-8)


def s_sparkle():
    notes = ["C6", "E6", "G6", "C7", "E7"]
    parts = [1.8]
    for i, nt in enumerate(notes):
        parts.append((glock(hz(nt), 1.2, 0.35) * (0.8 - i * 0.08), i * 0.055))
    x = mix(*parts)
    save("sparkle", reverb(x, 1.2, 0.3), peak=-6, width=0.01)


def s_rewind():
    d = 1.4
    t = T(d)
    f = 180 * np.exp(np.linspace(0, np.log(7), len(t))) * (1 + 0.06 * np.sin(2 * np.pi * 9 * t))
    whine = osc(f, d, kind="saw")
    chop = (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * (22 + 30 * t) * t)))
    tape = bp(noise(d), 500, 3500) * 0.35
    x = (lp(whine, 2500) * 0.6 + tape) * chop * adsr(len(t), 0.05, 0.1, 0.9, 0.08)
    save("rewind", x, peak=-4, width=0.006)


def s_flash():
    d = 1.2
    up = sweep_bp(noise(0.35), 600, 4000, 1.5) * np.linspace(0, 1, int(0.35 * SR)) ** 2
    x = mix(d, (up * 0.5, 0), (bell(hz("C6"), 1.0) * 0.5, 0.3), (bell(hz("G6"), 0.8) * 0.25, 0.32))
    save("flash", reverb(x, 1.0, 0.3), peak=-6)


def s_spread():
    d = 0.4
    x = sweep_bp(noise(d), 1200, 2400, 3) * np.sin(np.pi * np.linspace(0, 1, int(d * SR)))
    save("spread", x, peak=-10, pan=0.25)


def s_notice():
    x = mix(0.9, (marimba(hz("E5"), 0.6), 0), (marimba(hz("B5"), 0.7), 0.075), (osc(glide(500, 1200, 0.05), 0.05) * env_exp(int(0.05 * SR), 0.02) * 0.3, 0))
    save("notice", reverb(x, 0.6, 0.15), peak=-4)


def s_meow():
    d = 0.75
    t = T(d)
    f = np.interp(t, [0, 0.12, 0.45, 0.75], [520, 820, 760, 480]) * (1 + 0.02 * np.sin(2 * np.pi * 6 * t))
    src = osc(f, d, kind="saw")
    x = sweep_bp(src, 800, 1300, 3) * 0.6 + bp(src, 400, 1800) * 0.5
    x = x * adsr(len(t), 0.06, 0.1, 0.8, 0.25)
    save("meow", reverb(x, 0.5, 0.15), peak=-7, pan=-0.35)


def s_squeak():
    d = 0.7
    one = lambda f0: osc(glide(f0, f0 * 1.6, 0.13), 0.13, kind="tri") * np.sin(np.pi * np.linspace(0, 1, int(0.13 * SR))) ** 0.6
    x = mix(d, (one(900), 0), (one(1000), 0.2), (one(950), 0.4))
    save("squeak", reverb(lp(x, 4000), 0.4, 0.1), peak=-8, pan=0.3)


def s_bus():
    d = 2.2
    t = T(d)
    dop = np.interp(t, [0, 0.9, 1.3, 2.2], [1.08, 1.04, 0.94, 0.92])
    eng = osc(52 * dop, d, kind="saw") + 0.5 * osc(104 * dop, d, kind="sq")
    eng = lp(eng, 380) * (1 + 0.3 * np.sin(2 * np.pi * 11 * t))
    rumble = lp(brown(d), 250) * 0.4
    tyres = bp(noise(d), 300, 1500) * 0.15
    amp = np.interp(t, [0, 0.8, 1.1, 2.2], [0.1, 1, 1, 0.05])
    x = (norm(eng) + norm(rumble) * 0.5 + norm(tyres) * 0.3) * amp
    save("bus", pan_moving(norm(x), 0.7, -0.8), peak=-4)


def s_horn():
    beep = lambda: lp(osc(440, 0.13, kind="sq") * 0.6 + osc(554, 0.13, kind="sq") * 0.6, 1800) * adsr(int(0.13 * SR), 0.005, 0.02, 0.9, 0.03)
    save("horn", reverb(mix(0.45, (beep(), 0), (beep(), 0.18)), 0.5, 0.15), peak=-8, pan=0.2)


def s_toss():
    d = 0.7
    sw = sweep_bp(noise(0.4), 300, 1400, 1.2) * np.sin(np.pi * np.linspace(0, 1, int(0.4 * SR)))
    flop = thump(140, 70, 0.2, 0.05)
    x = mix(d, (sw * 0.6, 0), (flop * 0.6, 0.38), (lp(noise(0.08), 900) * env_exp(int(0.08 * SR), 0.02) * 0.4, 0.38))
    save("toss", x, peak=-7, pan=0.35)


def s_jump():
    d = 0.3
    x = osc(glide(260, 640, d), d, kind="tri") * env_exp(int(d * SR), 0.12, 0.01) * (1 + 0.25 * np.sin(2 * np.pi * 30 * T(d)))
    save("jump", lp(x, 3000), peak=-9)


def s_splash():
    d = 1.2
    body = bp(noise(0.6), 250, 2800) * env_exp(int(0.6 * SR), 0.12, 0.004)
    drops = [d]
    for i in range(14):
        f = rng.uniform(700, 1700)
        dur = 0.06
        drops.append((osc(glide(f, f * 1.5, dur), dur) * env_exp(int(dur * SR), 0.018) * rng.uniform(0.2, 0.5), 0.05 + rng.uniform(0, 0.7)))
    x = mix(d, (body, 0), (thump(120, 60, 0.2, 0.05) * 0.6, 0), (mix(*drops), 0))
    save("splash", reverb(x, 0.5, 0.12), peak=-3, width=0.01)


def s_pluck():
    x = mix(0.3, (osc(glide(700, 320, 0.04), 0.04) * env_exp(int(0.04 * SR), 0.012), 0), (bp(noise(0.15), 1500, 4500) * env_exp(int(0.15 * SR), 0.03) * 0.25, 0.01))
    save("pluck", x, peak=-10, pan=0.3)


def s_bounce():
    d = 0.4
    x = S(thump(170, 70, d, 0.06), osc(glide(240, 200, d), d) * env_exp(int(d * SR), 0.09) * 0.5, click(0.003) * 0.3)
    save("bounce", x, peak=-6, pan=-0.3)


def s_flutter():
    d = 1.0
    t = T(d)
    x = bp(noise(d), 300, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 19 * t)) ** 3 * np.sin(np.pi * t / d)
    save("flutter", x, peak=-12, width=0.004)


def s_grass():
    d = 0.6
    x = mix(d, (thump(100, 50, 0.25, 0.07), 0), (bp(noise(0.5), 1200, 4500) * env_exp(int(0.5 * SR), 0.1) * 0.35, 0.01))
    save("grass", x, peak=-8)


def s_morph():
    d = 1.2
    t = T(d)
    f = np.geomspace(400, 1300, len(t))
    x = osc(f, d) * (1 + 0.6 * osc(f * 2.01, d)) * np.sin(np.pi * t / d) ** 1.5 * (1 + 0.3 * np.sin(2 * np.pi * 7 * t))
    x = lp(x, 4000) + 0.3 * sweep_bp(noise(d), 800, 4000, 2) * np.sin(np.pi * t / d)
    save("morph", reverb(x, 1.0, 0.35), peak=-8, width=0.012)


def s_zip():
    d = 0.5
    t = T(d)
    rate = np.interp(t, [0, d], [70, 160])
    ph = np.cumsum(rate) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    x = bp(np.convolve(pulses, np.exp(-np.arange(200) / 25), "same"), 1800, 5000) * np.sin(np.pi * t / d) ** 0.5
    save("zip", x, peak=-6)


def s_spill():
    d = 1.4
    parts = [d]
    for i in range(34):
        f = rng.uniform(1400, 3400)
        parts.append((wood(f, 0.12) * rng.uniform(0.15, 0.6), rng.uniform(0, 0.8) ** 1.6))
    whoosh = sweep_bp(noise(0.6), 400, 2000, 1.3) * np.sin(np.pi * np.linspace(0, 1, int(0.6 * SR)))
    x = mix(d, (mix(*parts), 0.02), (whoosh * 0.4, 0), (thump(120, 60, 0.2, 0.05) * 0.5, 0))
    save("spill", reverb(x, 0.5, 0.15), peak=-3, width=0.01)


def s_float():
    d = 2.2
    t = T(d)
    pad = sum(osc(hz(n) * (1 + 0.002 * i), d) for i, n in enumerate(["C5", "E5", "G5", "B5"])) * adsr(len(t), 0.5, 0.4, 0.6, 1.0)
    x = lp(pad, 3000) * 0.5 + 0.2 * mix(d, *[(glock(hz(n), 1.0, 0.3), 0.2 + i * 0.25) for i, n in enumerate(["E6", "G6", "B6", "D7"])])
    save("float", reverb(x, 1.5, 0.35), peak=-8, width=0.015)


def s_bonk(name, f, f2):
    d = 0.7
    womp = osc(glide(f2, f2 * 0.62, 0.35), 0.35, kind="tri") * env_exp(int(0.35 * SR), 0.12)
    x = mix(d, (wood(f, 0.3), 0), (wood(f * 1.5, 0.2) * 0.5, 0.004), (lp(womp, 1500) * 0.5, 0.05))
    save(name, reverb(x, 0.4, 0.12), peak=-4)


def s_sigh():
    d = 1.0
    t = T(d)
    breath = bp(noise(d), 400, 1600) * adsr(len(t), 0.08, 0.2, 0.6, 0.5)
    voice = lp(osc(glide(240, 170, d), d, kind="saw"), 900) * adsr(len(t), 0.1, 0.2, 0.35, 0.5) * 0.2
    save("sigh", breath * 0.8 + voice, peak=-9)


def s_glows():
    for k, n in enumerate(["C5", "E5", "G5", "C6"]):
        x = S(bell(hz(n), 2.2) * 0.8, glock(hz(n) * 2, 1.2, 0.3) * 0.2)
        save(f"glow{k}", reverb(x, 1.4, 0.3), peak=-6, pan=[-0.4, 0.4, -0.2, 0.2][k], width=0.008)


def s_riser():
    d = 2.1
    t = T(d)
    nz = sweep_bp(noise(d), 300, 4500, 2.5) * (t / d) ** 2
    f = np.geomspace(180, 720, len(t))
    tones = sum(osc(f * r, d, kind="saw") for r in (1, 1.5, 2.01)) * (t / d) ** 1.5
    trem = 1 + 0.4 * np.sin(2 * np.pi * (4 + 14 * (t / d) ** 2) * t)
    x = (lp(tones, 2500) * 0.4 + nz) * trem
    x[-int(0.01 * SR):] *= np.linspace(1, 0, int(0.01 * SR))
    save("riser", x, peak=-4, keep=True, width=0.01)


def s_bigclick():
    d = 2.6
    snap = bp(noise(0.02), 1800, 6000) * env_exp(int(0.02 * SR), 0.004, 0.0005)
    sub = thump(90, 38, 0.5, 0.16)
    knock = wood(420, 0.2)
    ping = S(bell(hz("G6"), 2.0) * 0.4, bell(hz("C6"), 2.2) * 0.35)
    x = mix(d, (snap * 1.2, 0), (click(0.002, 3000, 8000), 0), (sub * 1.1, 0), (knock * 0.7, 0.002), (ping, 0.01))
    save("bigclick", reverb(x, 1.6, 0.3), peak=-1, width=0.01)


def s_harp():
    notes = ["C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6"]
    parts = [2.8]
    for i, n in enumerate(notes):
        parts.append((ks(hz(n), 1.8, 0.9965, 0.4) * (0.6 + 0.04 * i), i * 0.07))
    save("harp", reverb(mix(*parts), 1.6, 0.35), peak=-4, width=0.012)


def s_shimmer():
    d = 3.0
    t = T(d)
    x = sum(osc(hz(n) * (1 + 0.003 * np.sin(2 * np.pi * 0.7 * t + i)), d) * (0.6 if i else 1) for i, n in enumerate(["G5", "B5", "D6", "F#6"]))
    x = lp(x, 4000) * adsr(len(t), 0.6, 0.5, 0.6, 1.2) * (1 + 0.25 * np.sin(2 * np.pi * 5 * t))
    save("shimmer", reverb(x, 1.8, 0.4), peak=-10, width=0.02)


def s_sniff():
    one = lambda: bp(noise(0.12), 900, 3200) * (np.linspace(0, 1, int(0.12 * SR)) ** 2) * np.exp(-np.linspace(0, 1, int(0.12 * SR)) * 2)
    x = mix(0.6, (one(), 0), (one() * 0.9, 0.17), (one() * 1.1, 0.34))
    save("sniff", x, peak=-9)


def s_stool():
    d = 0.7
    grains = np.zeros(int(0.45 * SR))
    for i in np.sort(rng.integers(0, len(grains) - 600, 30)):
        grains[i : i + 500] += np.exp(-np.arange(500) / 80) * rng.uniform(0.4, 1)
    drag = bp(grains, 250, 900) * 2
    x = mix(d, (drag, 0), (wood(220, 0.3) * 0.8, 0.48), (thump(110, 55, 0.2, 0.05) * 0.7, 0.48))
    save("stool", x, peak=-6, pan=-0.3)


def scribble(d):
    t = T(d)
    strokes = np.clip(np.sin(2 * np.pi * 6.5 * t + 2 * np.sin(2 * np.pi * 1.3 * t)), 0, 1) ** 0.7
    grain = bp(noise(d), 1800, 5200) * (0.6 + 0.4 * rng.uniform(0, 1, len(t)))
    return grain * strokes * adsr(len(t), 0.02, 0.05, 0.9, 0.05)


def s_pencil():
    save("pencil", scribble(0.95), peak=-10, pan=-0.1)
    save("pencil_s", scribble(0.62), peak=-10, pan=-0.1)


def s_roll():
    d = 1.8
    t = T(d)
    x = lp(brown(d), 500) * (0.55 + 0.45 * np.sin(2 * np.pi * 1.35 * t) ** 2) + bp(noise(d), 300, 1200) * 0.15
    save("roll", x * adsr(len(t), 0.1, 0.1, 0.9, 0.2), peak=-8)


def s_tickmark():
    tsk = bp(noise(0.06), 2000, 5000) * env_exp(int(0.06 * SR), 0.012)
    x = mix(0.8, (tsk * 0.6, 0), (glock(hz("G6"), 0.6, 0.25) * 0.3, 0.03))
    save("tickmark", reverb(x, 0.6, 0.2), peak=-9)


def s_sprinkle():
    d = 1.5
    parts = [d]
    for i in range(70):
        parts.append((bp(noise(0.012), 2000, 5500) * env_exp(int(0.012 * SR), 0.003) * rng.uniform(0.2, 1), rng.uniform(0, 1.35)))
    x = mix(*parts) * np.interp(T(d), [0, 0.1, 1.3, 1.5], [0.3, 1, 1, 0.2])
    save("sprinkle", x, peak=-11, width=0.006)


def s_plinks():
    d = 2.2
    scale = ["G5", "A5", "C6", "D6", "E6"]
    parts = [d]
    for i in range(14):
        f = hz(scale[(i * 3) % 5]) * (0.5 if i % 4 == 3 else 1)
        squish = lp(noise(0.05), 600) * env_exp(int(0.05 * SR), 0.015) * 0.3
        parts.append((S(marimba(f, 0.35) * 0.5, squish), i * 0.133))
    save("plinks", reverb(mix(*parts), 0.6, 0.18), peak=-6, width=0.008)


def s_drizzle():
    d = 1.5
    parts = [d]
    for i in range(9):
        f0 = rng.uniform(140, 260)
        dur = 0.18
        g = osc(glide(f0, f0 * 1.8, dur), dur) * np.sin(np.pi * np.linspace(0, 1, int(dur * SR))) ** 2
        parts.append((g * 0.6, i * 0.14 + rng.uniform(0, 0.04)))
    x = mix(*parts) + lp(noise(d), 500) * 0.06
    save("drizzle", reverb(x, 0.5, 0.15), peak=-9)


def s_oven():
    hinge = sweep_bp(osc(glide(900, 600, 0.3), 0.3, kind="saw"), 900, 1600, 4) * np.sin(np.pi * np.linspace(0, 1, int(0.3 * SR)))
    save("oven_open", reverb(mix(0.9, (hinge * 0.4, 0), (metal(310, 0.6) * 0.6, 0.27)), 0.5, 0.15), peak=-6, pan=0.35)
    save("oven_close", reverb(mix(0.9, (metal(240, 0.7) * 0.8, 0), (thump(100, 50, 0.2, 0.05), 0)), 0.5, 0.15), peak=-5, pan=0.35)


def s_timer():
    d = 1.1
    parts = [d]
    for i in range(9):
        parts.append((wood(2400 if i % 2 else 2000, 0.05) * 0.6, i * 0.12))
    save("timer", mix(*parts), peak=-12, pan=0.4)


def s_ding():
    x = S(bell(hz("E6"), 2.2), bell(hz("E7"), 1.2) * 0.12)
    save("ding", reverb(x, 1.2, 0.25), peak=-4, pan=0.3)


def s_sizzle():
    d = 1.4
    t = T(d)
    base = bp(noise(d), 2000, 6000) * 0.25
    crack = np.zeros(len(t))
    for i in rng.integers(0, len(t) - 300, 90):
        crack[i : i + 200] += np.exp(-np.arange(200) / 30) * rng.uniform(-1, 1)
    x = (base + bp(crack, 1500, 6000)) * adsr(len(t), 0.05, 0.2, 0.7, 0.5)
    save("sizzle", x, peak=-12, lpf=7000)


def s_tapestop():
    d = 0.75
    t = T(d)
    rate = np.exp(-np.linspace(0, 4.5, len(t)))
    chord = sum(osc(hz(n) * rate, d, kind="saw") for n in ["C4", "E4", "G4", "C5"])
    x = lp(chord, 1800) * np.interp(t, [0, 0.05, 0.6, 0.75], [0, 1, 0.6, 0])
    save("tapestop", x, peak=-5)


def s_fanfare():
    d = 2.6
    arp = ["C5", "E5", "G5", "C6"]
    parts = [d]
    for i, n in enumerate(arp):
        parts.append((glock(hz(n), 1.4, 0.6) * 0.7, i * 0.09))
    brass_n = int(1.7 * SR)
    brass = sum(osc(hz(n), 1.7, kind="saw") for n in ["C4", "E4", "G4", "C5"])
    brass = sweep_bp(lp(brass, 2400), 700, 2200, 1.2) * adsr(brass_n, 0.03, 0.3, 0.7, 0.6)
    parts.append((brass * 0.45, 0.36))
    parts.append((glock(hz("E6"), 1.6, 0.4) * 0.5 + glock(hz("G6"), 1.6, 0.3) * 0.4, 0.36))
    save("fanfare", reverb(mix(*parts), 1.3, 0.28), peak=-2, width=0.012)


def s_confetti():
    d = 1.6
    popn = bp(noise(0.05), 500, 4000) * env_exp(int(0.05 * SR), 0.01)
    parts = [d, (popn, 0), (thump(160, 60, 0.2, 0.05) * 0.8, 0)]
    for i in range(50):
        parts.append((bp(noise(0.02), 1500, 5000) * env_exp(int(0.02 * SR), 0.005) * rng.uniform(0.1, 0.4), 0.05 + rng.uniform(0, 1.3)))
    save("confetti", mix(*parts), peak=-5, width=0.012)


def s_switch():
    x = mix(0.25, (click(0.003, 2000, 7000), 0), (wood(1900, 0.06) * 0.5, 0.0), (click(0.002, 2500, 7000) * 0.6, 0.045))
    save("switch", reverb(x, 0.4, 0.15), peak=-5, pan=0.45)


def s_hmm():
    d = 0.85
    t = T(d)
    f0 = np.interp(t, [0, 0.35, 0.6, 0.85], [190, 165, 175, 260])
    src = osc(f0, d, kind="saw")
    x = (bp(src, 180, 700) * 0.9 + bp(src, 900, 1600) * 0.25) * adsr(len(t), 0.05, 0.1, 0.8, 0.12)
    save("hmm", reverb(x, 0.4, 0.12), peak=-6, pan=0.35)


def s_swell():
    d = 3.2
    t = T(d)
    x = sum(osc(hz(n), d) for n in ["C4", "G4", "D5", "E5"]) * adsr(len(t), 1.2, 0.5, 0.7, 1.2)
    save("swell", reverb(lp(x, 2500), 1.8, 0.35), peak=-8, width=0.015)


def s_snap():
    x = mix(1.2, (click(0.003), 0), (wood(900, 0.15) * 0.6, 0), (glock(hz("C6"), 1.0, 0.4) * 0.6, 0.01), (glock(hz("G6"), 0.8, 0.3) * 0.35, 0.05))
    save("snap", reverb(x, 0.8, 0.2), peak=-4)


# ---------- ambiences (15 s beds, faded in the video) ----------
def birds(d, n, lo=2200, hi=3600, level=0.25):
    parts = [d]
    for i in range(n):
        f = rng.uniform(lo, hi)
        dur = rng.uniform(0.06, 0.14)
        ch = osc(f * (1 + 0.25 * np.sin(np.linspace(0, np.pi * rng.uniform(1, 3), int(dur * SR)))), dur) * np.sin(np.pi * np.linspace(0, 1, int(dur * SR)))
        at = rng.uniform(0, d - 0.5)
        for r in range(rng.integers(1, 4)):
            parts.append((ch * level * rng.uniform(0.5, 1), at + r * dur * 1.2))
    return mix(*parts)


def amb(name, d=15.0):
    t = T(d)
    if name == "amb_morning":
        room = lp(pink(d), 600) * 0.15
        clock = mix(d, *[(wood(2600 if i % 2 else 2100, 0.04) * 0.25, 0.3 + i * 1.0) for i in range(int(d) - 1)])
        x = room + birds(d, 16, 2400, 3800, 0.2) + clock
    elif name == "amb_street":
        traffic = lp(brown(d), 300) * 0.6 + bp(pink(d), 200, 1200) * 0.12 * (1 + 0.4 * np.sin(2 * np.pi * 0.13 * t))
        cars = mix(d, *[(bp(noise(2.5), 300, 1500) * np.sin(np.pi * np.linspace(0, 1, int(2.5 * SR))) ** 2 * 0.25, a) for a in (1.0, 5.5, 10.5)])
        x = norm(traffic) * 0.5 + cars + birds(d, 4, 2600, 3400, 0.1)
    elif name == "amb_park":
        wind = lp(pink(d), 700) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t + 1)) * 0.6
        leaves = bp(noise(d), 1500, 4000) * (0.3 + 0.7 * np.clip(np.sin(2 * np.pi * 0.17 * t), 0, 1) ** 2) * 0.06
        x = norm(wind) * 0.45 + leaves + birds(d, 26, 2200, 4000, 0.2)
    elif name == "amb_night":
        room = lp(pink(d), 400) * 0.1
        cr = np.zeros(len(t))
        for c, (f, rate, ph) in enumerate([(4300, 0.8, 0.0), (4650, 1.1, 0.4)]):
            gate = (np.sin(2 * np.pi * 28 * t) > 0.2).astype(float) * (np.sin(2 * np.pi * rate * t + ph) > 0.55).astype(float)
            cr += osc(f, d) * lp(gate, 200) * (0.08 - 0.02 * c)
        owl = mix(d, (lp(osc(glide(390, 360, 0.5), 0.5, kind="tri"), 900) * adsr(int(0.5 * SR), 0.08, 0.1, 0.7, 0.2) * 0.25, 6.0),
                  (lp(osc(glide(370, 330, 0.7), 0.7, kind="tri"), 900) * adsr(int(0.7 * SR), 0.08, 0.1, 0.7, 0.3) * 0.25, 6.7))
        x = room + cr + owl
    elif name == "amb_kitchen":
        hum = (osc(60, d) + 0.5 * osc(120, d) + 0.25 * osc(180, d)) * 0.05 * (1 + 0.05 * np.sin(2 * np.pi * 0.3 * t))
        room = lp(pink(d), 500) * 0.12
        clock = mix(d, *[(wood(2600 if i % 2 else 2100, 0.04) * 0.18, 0.5 + i * 1.0) for i in range(int(d) - 1)])
        x = hum + room + clock
    save(name, x, peak=-6, keep=True, width=0.012)


if __name__ == "__main__":
    for fn in [s_pop, s_whoosh_s, s_collects, s_steps, s_bite, s_chew, s_sparkle, s_rewind, s_flash, s_spread, s_notice, s_meow, s_squeak, s_bus, s_horn, s_toss,
               s_jump, s_splash, s_pluck, s_bounce, s_flutter, s_grass, s_morph, s_zip, s_spill, s_float, s_sigh, s_glows, s_riser, s_bigclick, s_harp, s_shimmer,
               s_sniff, s_stool, s_pencil, s_roll, s_tickmark, s_sprinkle, s_plinks, s_drizzle, s_oven, s_timer, s_ding, s_sizzle, s_tapestop, s_fanfare, s_confetti,
               s_switch, s_hmm, s_swell, s_snap]:
        fn()
    s_bonk("bonk", 520, 330)
    s_bonk("bonk2", 440, 280)
    d = 0.45
    grains = np.zeros(int(d * SR))
    for i in np.sort(rng.integers(0, len(grains) - 800, 45)):
        grains[i : i + 400] += np.exp(-np.arange(400) / 60) * rng.uniform(0.4, 1)
    chair = bp(grains, 300, 1200) * 2 * adsr(len(grains), 0.02, 0.05, 0.8, 0.12)
    save("chair", mix(0.6, (chair, 0), (wood(260, 0.2) * 0.6, 0.38)), peak=-8)
    for a in ["amb_morning", "amb_street", "amb_park", "amb_night", "amb_kitchen"]:
        amb(a)
    print(len(os.listdir(OUT)), "files in", os.path.normpath(OUT))
