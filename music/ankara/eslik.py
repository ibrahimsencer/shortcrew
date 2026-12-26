"""Darbuka accompaniment for a real performance: follows the player's own beat and never alters a note.

Usage: python eslik.py recording.mp3 out.mp3 --kit FOLDER [--beat 0.55] [--intro 6] [--level 0] [--solo darbuka.mp3]
The recording has to be in 2/4 or 4/4 with a fairly steady pulse. --beat is the beat length in seconds (default: measured).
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


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("out"); ap.add_argument("--kit", required=True, help="folder for the darbuka strokes, filled on first use")
    ap.add_argument("--beat", type=float); ap.add_argument("--intro", type=int, default=6, help="2/4 bars of darbuka alone before the player"); ap.add_argument("--level", type=float, default=0, help="darbuka level against the recording, dB")
    ap.add_argument("--solo", help="also write the darbuka alone to this file"); a = ap.parse_args(); rng = np.random.default_rng(11)
    y = load(a.rec); o = onsets(y); per = a.beat or beat_length(o); b = track(o, per * FR)
    at = lambda t, w=2: o[max(0, int(t * FR) - w):int(t * FR) + w + 1].max(initial=0)
    acc = np.array([at(t) for t in b]); b = b[int(np.argmax([acc[k::2].mean() for k in (0, 1)])):]
    first = np.median(np.diff(b[:9])); lead = 2 * a.intro; shift = max(0, lead * first - b[0] + .05)
    grid = np.concatenate([b[0] - first * np.arange(lead, 0, -1), b, [b[-1] + first]]) + shift; st16 = np.interp(np.arange((len(grid) - 1) * 4 + 1), np.arange(len(grid)) * 4, grid)
    bars = (len(st16) - 1) // 8; own = bars - a.intro
    acc = np.array([[at(st16[8 * (a.intro + m) + k] - shift) for k in range(8)] for m in range(own)])
    env = np.array([np.sqrt((y[max(0, int((st16[8 * (a.intro + m)] - shift) * SR)):int((st16[8 * (a.intro + m) + 8] - shift) * SR) + 1] ** 2).mean()) for m in range(own)]); loud = (env / np.median(env)) ** .4
    err = [np.abs(st16 - (i / FR + shift)).min() for i in range(2, len(o) - 2) if o[i] == o[i - 2:i + 3].max() and o[i] > 2]
    print(f"{60 / per:.1f} bpm, {bars} bars, strokes off the 16th grid: median {1000 * np.median(err):.0f} ms")
    n = max(len(y) + int(shift * SR), int(st16[-1] * SR)) + 2 * SR; d = np.zeros(n); player = darbuka.Player(a.kit, rng)

    def put(x, t):
        i = max(0, int(t * SR)); x = x[:n - i]; d[i:i + len(x)] += x
    plan = [(darbuka.INTRO[m % 6] if a.intro >= 6 or m < a.intro - 1 else darbuka.INTRO[-1], 1.0, m == a.intro - 1) for m in range(a.intro)] + darbuka.arrange(acc, loud)
    for m, (pat, power, swell) in enumerate(plan): player.bar(put, pat, st16[8 * m:8 * m + 9], power, swell)
    d = d + .25 * filt(d, "band", [80, 130], 1) + .5 * filt(d, "band", [2500, 7000], 1); act = lambda x: np.sqrt(np.mean(x[int(shift * SR):int(shift * SR) + len(y)] ** 2))
    rec = np.zeros(n); i = int(shift * SR); rec[i:i + len(y)] = filt(y, "high", 80)
    d = np.tanh(.12 * d / act(d)) / .12; rec /= act(rec); d *= 10 ** (a.level / 20) / act(d); d = np.array([d, d]) + .13 * reverb(d, .7, 3); rec = np.array([rec, rec]) + .05 * reverb(rec, .7, 4)
    for x, dest in ((rec + d, a.out), (d, a.solo)):
        if dest:
            tmp = Path(dest).with_suffix(".tmp.wav"); gain = -13.5 - 20 * np.log10(np.sqrt((x ** 2).mean())); write(tmp, x)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.87:attack=2:release=60:level=false", "-ar", "44100", "-b:a", "256k", dest], check=True); tmp.unlink()
