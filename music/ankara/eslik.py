"""Darbuka accompaniment for a real performance: follows the player's own beat and never alters a note.

Usage: python eslik.py recording.mp3 out.mp3 --kit FOLDER [--meter 10] [--tempo 0.55] [--start 0 --end 90] [--style kirik] [--solo d.mp3]
The recording has to be in 2/4, 4/4 or 10/8 (3+3+2+2) with a fairly steady pulse; a change of tempo is given as a map.
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import stft
import darbuka
from ankara import SR, filt, reverb, write

HOP = 256; FR = SR / HOP


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def onsets(y):
    _, _, Z = stft(y, SR, nperseg=2048, noverlap=2048 - HOP); M = np.log1p(60 * np.abs(Z) / np.abs(Z).max())
    o = np.maximum(0, np.diff(M, axis=1)).mean(0); o = np.maximum(0, o - np.convolve(o, np.ones(80) / 80, "same")); return o / o.std()


def beat_length(o):
    s = o - o.mean(); a = np.correlate(s, s, "full")[len(s) - 1:]; L = np.arange(int(.45 * FR), int(.8 * FR))
    at = lambda x: a[np.round(x).astype(int)]
    return L[int(np.argmax(at(L) + at(2 * L) + .5 * at(L / 2) + .5 * at(4 * L)))] / FR


def track(o, per, tight=400):
    """Dynamic-programming beat tracker (Ellis 2007); per in frames."""
    s = np.convolve(o, np.hanning(7) / 3.5, "same"); D, B = s.copy(), -np.ones(len(o), int); lag = np.arange(int(per * .6), int(per * 1.6)); pen = -tight * np.log(lag / per) ** 2
    for i in range(lag[-1] + 1, len(o)):
        c = D[i - lag] + pen; k = c.argmax(); D[i] = s[i] + c[k]; B[i] = i - lag[k]
    i = len(o) - int(per) + int(np.argmax(D[-int(per):])); out = [i]
    while B[i] > 0: i = B[i]; out.append(i)
    return np.array(out[::-1]) / FR


def follow(o, tempo, end):
    """Beat times under a tempo map [(from second, beat length)]; each stretch is tracked on its own and joined on a beat."""
    b = np.array([])
    for q, (t0, per) in enumerate(tempo):
        t1 = tempo[q + 1][0] if q + 1 < len(tempo) else end; x = track(o[int(t0 * FR):int(t1 * FR)], per * FR) + t0
        b = np.concatenate([b, x[x > (b[-1] + .75 * per if len(b) else -1)]])
    return b


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("out"); ap.add_argument("--kit", required=True, help="folder for the darbuka strokes, filled on first use")
    ap.add_argument("--meter", type=int, choices=(8, 10), default=8, help="8 = 2/4 in 16ths, 10 = 10/8 (3+3+2+2) in 8ths"); ap.add_argument("--tempo", help="beat length in s, or a map: 0:0.546,22:0.442")
    ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float); ap.add_argument("--intro", type=int, default=6, help="bars of darbuka alone before the player")
    ap.add_argument("--level", type=float, default=0, help="darbuka level against the recording, dB"); ap.add_argument("--style", default="oyun", choices=darbuka.STYLES); ap.add_argument("--tune", type=float, default=1.2); ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--solo", help="also write the darbuka alone to this file"); a = ap.parse_args(); rng = np.random.default_rng(a.seed); M = a.meter; sub = 4 if M == 8 else 2
    y = load(a.rec)[int(a.start * SR):int(a.end * SR) if a.end else None].copy()
    if a.end: y[-3 * SR:] *= np.linspace(1, 0, 3 * SR)
    o = onsets(y); tempo = [(0, float(a.tempo) if a.tempo else beat_length(o))] if ":" not in (a.tempo or "") else [tuple(map(float, x.split(":"))) for x in a.tempo.split(",")]
    b = follow(o, tempo, len(y) / SR); g = np.interp(np.arange((len(b) - 1) * sub + 1), np.arange(len(b)) * sub, b)
    at = lambda t, w=2: o[max(0, int(t * FR) - w):int(t * FR) + w + 1].max(initial=0); s = np.array([at(t) for t in g])
    accents = {8: ((0, 1),), 10: ((0, 1), (3, .7), (6, .9), (8, .8))}[M]; ph = max(range(0, M, 4 if M == 8 else 1), key=lambda p: sum(w * s[p + k::M].mean() for k, w in accents)); g = g[ph:]
    unit = np.median(np.diff(g[:4 * M])); lead = M * a.intro; shift = max(0, lead * unit - g[0] + .05); tail = M - (len(g) - 1) % M + M
    st = np.concatenate([g[0] - unit * np.arange(lead, 0, -1), g, g[-1] + np.median(np.diff(g[-4 * M:])) * np.arange(1, tail + 1)]) + shift
    bars = (len(st) - 1) // M; own = bars - a.intro; t = lambda m, k=0: st[M * (a.intro + m) + k] - shift
    acc = np.array([[at(t(m, k)) for k in range(M)] for m in range(own)]); env = np.array([np.sqrt((y[max(0, int(t(m) * SR)):int(t(m, M) * SR) + 1] ** 2).mean()) if t(m) < len(y) / SR - .1 else 0 for m in range(own)]); loud = (env / np.median(env[env > 0])) ** .4
    pk = [i for i in range(2, len(o) - 2) if o[i] == o[i - 2:i + 3].max() and o[i] > 2]; err = [np.abs(st - (i / FR + shift)).min() for i in pk]
    print(f"{Path(a.out).name}: {60 / np.median(np.diff(b[:20])):.0f} -> {60 / np.median(np.diff(b[-20:])):.0f} bpm, {bars} bars, player enters at {shift + g[0]:.1f}s, strong strokes off the grid: median {1000 * np.median(err):.0f} ms (chance {250 * unit:.0f})")
    n = max(len(y) + int(shift * SR), int(st[-1] * SR)) + 2 * SR; d = np.zeros(n); player = darbuka.Player(a.kit, rng, a.tune); intro = darbuka.INTRO if M == 8 else darbuka.TEN["INTRO"]

    def put(x, t):
        i = max(0, int(t * SR)); x = x[:n - i]; d[i:i + len(x)] += x
    plan = [(p, 1.0, q == a.intro - 1) for q, p in enumerate((intro[:a.intro - 1] + intro[-1:]) if a.intro else [])] + darbuka.arrange(acc, loud, a.style)
    for m, (pat, power, swell) in enumerate(plan): player.bar(put, pat, st[M * m:M * m + M + 1], power, swell)
    d = d + .25 * filt(d, "band", [80, 130], 1) + .5 * filt(d, "band", [2500, 7000], 1); act = lambda x: np.sqrt(np.mean(x[int(shift * SR):int(shift * SR) + len(y)] ** 2))
    rec = np.zeros(n); i = int(shift * SR); rec[i:i + len(y)] = filt(y, "high", 80)
    d = np.tanh(.12 * d / act(d)) / .12; rec /= act(rec); d *= 10 ** (a.level / 20) / act(d); d = np.array([d, d]) + .13 * reverb(d, .7, 3); rec = np.array([rec, rec]) + .05 * reverb(rec, .7, 4)
    for x, dest in ((rec + d, a.out), (d, a.solo)):
        if dest:
            tmp = Path(dest).with_suffix(".tmp.wav"); gain = -13.5 - 20 * np.log10(np.sqrt((x ** 2).mean())); write(tmp, x)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.87:attack=2:release=60:level=false", "-ar", "44100", "-b:a", "256k", dest], check=True); tmp.unlink()
