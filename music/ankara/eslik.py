"""Darbuka accompaniment for a real performance: follows the player's own beat and never alters a note.

Usage: python eslik.py recording.mp3 out.mp3 --vcsl PATH --turenst PATH [--beat 0.55] [--intro 8] [--level -1]
The recording has to be in 2/4 or 4/4 with a fairly steady pulse. --beat is the beat length in seconds (default: measured).
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import stft
import ankara
from ankara import SR, GROOVE, KASIK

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
    ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("out"); ap.add_argument("--vcsl", required=True); ap.add_argument("--turenst", required=True)
    ap.add_argument("--beat", type=float); ap.add_argument("--intro", type=int, default=8, help="beats of darbuka alone before the player"); ap.add_argument("--level", type=float, default=-1, help="darbuka level against the recording, dB")
    a = ap.parse_args(); rng = ankara.rng; ankara.warp = lambda t: t; ankara.BANK = ankara.Bank(a.vcsl, a.turenst)
    y = load(a.rec); o = onsets(y); per = a.beat or beat_length(o); b = track(o, per * FR)
    acc = np.array([o[max(0, int(t * FR) - 2):int(t * FR) + 3].max() for t in b]); ph = int(np.argmax([acc[k::2].mean() for k in (0, 1)])); b = b[ph:]
    first = np.median(np.diff(b[:9])); shift = a.intro * first - b[0] + .05; shift = max(shift, 0)
    grid = np.concatenate([b[0] - first * np.arange(a.intro, 0, -1), b]) + shift              # beat times in the output
    st16 = np.interp(np.arange(0, (len(grid) - 1) * 4), np.arange(len(grid)) * 4, grid)
    d = np.diff(b); on = np.array([i for i in range(2, len(o) - 2) if o[i] == o[i - 2:i + 3].max() and o[i] > 2]) / FR + shift
    err = np.array([np.abs(st16 - t).min() for t in on if st16[0] < t < st16[-1]])
    print(f"beat {per:.3f}s = {60 / per:.1f} bpm, {len(b)} beats, spread {1000 * d.std():.0f} ms, strokes off the 16th grid: median {1000 * np.median(err):.0f} ms of {250 * per:.0f}")
    n = len(y) + int((shift + 1.5) * SR); tr = {k: np.zeros(n) for k in ("darbuka", "davul", "kasik")}

    def put(k, x, t, g):
        i = max(0, int(t * SR)); x = x[:max(0, n - i)]; tr[k][i:i + len(x)] += g * x
    hits = {"D": (ankara.dum, 1.), "T": (ankara.tek, .72), "k": (ankara.ka, .34), "S": (ankara.slap, .85)}
    for i, t in enumerate(st16[:-4]):
        bar, k = divmod(i, 16); solo = i < a.intro * 4; step = st16[i + 1] - t
        pat = (GROOVE["solo"] if solo else GROOVE["full"])[bar % 2 if bar % 4 != 3 else rng.integers(4)]; c = pat[k]
        if bar % 4 == 3 and k >= 12 or solo and i >= a.intro * 4 - 6:                    # finger roll into the next phrase
            for h in (0, .5): put("darbuka", (ankara.tek if h == 0 else ankara.ka)(), t + h * step, .4 + .1 * (k % 4))
        elif c in hits: put("darbuka", hits[c][0](), t + rng.normal(0, .002), hits[c][1] * rng.uniform(.86, 1.08))
        if k % 4 == 0 and not solo: put("davul", ankara.dry(ankara.davul(), 90), t, .8 if k % 8 == 0 else .55)
        if KASIK[k] == "x" and not solo: put("kasik", ankara.kasik(), t + rng.normal(0, .003), .6 if k % 4 == 0 else .35)
    put("darbuka", ankara.dum(), st16[-4], 1.)
    d = tr["darbuka"]; tr["darbuka"] = np.tanh(1.3 * (d + 2.4 * ankara.filt(d, "band", [2200, 9000], 1)))
    rms = lambda x: np.sqrt((x[int(a.intro * per * SR):] ** 2).mean())
    rec = np.zeros(n); i = int(shift * SR); rec[i:i + len(y)] = ankara.filt(y, "high", 95); rec /= rms(rec)
    room = lambda x, w: np.array([x, x]) + w * ankara.reverb(x, .6, 3)
    m = room(rec, .06) + sum(room(tr[k] / rms(tr[k]) * 10 ** ((a.level + g) / 20), .08) for k, g in (("darbuka", 0), ("davul", -5), ("kasik", -11)))
    tmp = Path(a.out).with_suffix(".tmp.wav"); ankara.write(tmp, m / np.abs(m).max() * .9)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", "loudnorm=I=-13:TP=-1.2:LRA=9", "-ar", "44100", "-b:a", "256k", a.out], check=True); tmp.unlink()
