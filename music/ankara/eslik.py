"""Darbuka accompaniment for a real performance: follows the player's own beat and never alters a note.

Usage: python eslik.py recording out.mp3 --kit FOLDER [--form 6,0-] [--voice singer.wav] [--tempo 0.55] [--meter 10] [--solo d.mp3]
--form is the shape of the piece, comma separated: a number is that many bars of darbuka alone; "17-78" is that stretch of the recording
in seconds, moved to the nearest bar lines ("17-" goes to the end). A stretch can say what it is and how its phrases run:
"56-74:saz:5+5+4" (soz = verse, nakarat = chorus, saz = instrumental). Without that, --voice (the singer alone, from ayir.py) tells
sung bars from instrumental ones and phrases are taken as four bars.
The recording has to be in 2/4, 4/4 or 10/8 (3+3+2+2) with a fairly steady pulse; a change of tempo is given as a map, 0:0.634,30:0.622.
A recording that already has a rhythm box or a drum goes through ayir.py first.
"""
import argparse, itertools, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import stft
import darbuka
from ankara import SR, filt, reverb, write

HOP = 256; FR = SR / HOP
BANDS = [80, 125, 200, 315, 500, 800, 1250, 2000, 3150, 5000, 8000, 12500]
TONE = [-23, -16.3, -4.6, -10.8, -7.2, -9, -11.3, -12.7, -11.4, -17.9, -21.1]   # dB per band of the saz in v8, the sound the creator approved


def load(p, ch=1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).astype(float); return y if ch == 1 else y.reshape(-1, ch).T


def onsets(y, lo=0, hi=SR, win=2048):
    _, _, Z = stft(y, SR, nperseg=win, noverlap=win - HOP); f = np.fft.rfftfreq(win, 1 / SR); M = np.log1p(60 * np.abs(Z[(f >= lo) & (f < hi)]) / np.abs(Z).max())
    o = np.maximum(0, np.diff(M, axis=1)).mean(0); o = np.maximum(0, o - np.convolve(o, np.ones(80) / 80, "same")); return o / o.std()


def tone(y, much=.6, top=10):
    """Moves a dull phone recording part of the way to the approved saz tone; zero phase, at most `top` dB up and 5 down."""
    P = (np.abs(np.fft.rfft(y, axis=1)) ** 2).sum(0); f = np.fft.rfftfreq(y.shape[1], 1 / SR); r = 10 * np.log10([P[(f >= a) & (f < c)].sum() for a, c in zip(BANDS, BANDS[1:])]); r -= 10 * np.log10((10 ** (r / 10)).sum())
    g = np.clip(much * (np.array(TONE) - r), -5, top); g = np.convolve(np.pad(g, 1, "edge"), [.25, .5, .25], "valid"); mid = np.sqrt(np.array(BANDS[:-1]) * BANDS[1:])
    return np.fft.irfft(np.fft.rfft(y, axis=1) * 10 ** (np.interp(np.log(np.maximum(f, 1)), np.log(mid), g) / 20), y.shape[1], axis=1), g


def beat_length(o):
    s = o - o.mean(); a = np.correlate(s, s, "full")[len(s) - 1:]; L = np.arange(int(.45 * FR), int(.8 * FR))
    at = lambda x: a[np.round(x).astype(int)]
    return L[int(np.argmax(at(L) + at(2 * L) + .5 * at(L / 2) + .5 * at(4 * L)))] / FR


def follow(o, tempo, end, tight=400):
    """Beat times under a tempo map [(from second, beat length)]: dynamic programming (Ellis 2007) in one pass over the whole piece.
    Tracking the stretches one by one and joining them lost a beat at every join."""
    n = min(len(o), int(end * FR)); s = np.convolve(o[:n], np.hanning(7) / 3.5, "same"); D, B = s.copy(), -np.ones(n, int)
    per = np.array([p for _, p in tempo])[np.searchsorted([t for t, _ in tempo], np.arange(n) / FR, "right") - 1] * FR
    lag = np.arange(int(per.min() * .6), int(per.max() * 1.6)); pen = {p: -tight * np.log(lag / p) ** 2 for p in set(per)}
    for i in range(lag[-1] + 1, n):
        c = D[i - lag] + pen[per[i]]; k = c.argmax(); D[i] = s[i] + c[k]; B[i] = i - lag[k]
    i = n - int(per[-1]) + int(np.argmax(D[-int(per[-1]):])); out = [i]
    while B[i] > 0: i = B[i]; out.append(i)
    return np.array(out[::-1]) / FR


def settle(o, g, n):
    """Moves an even grid onto the player's own feel: first how late or early he plays each of the n places on average (one player puts
    every beat 20 ms late), then half way to each stroke he really plays, so that düm and saz do not flam."""
    i = np.array([i for i in range(3, len(o) - 3) if o[i] == o[i - 3:i + 4].max() and o[i] > 2]); l, c, r = o[i - 1], o[i], o[i + 1]; t = (i + .5 * (l - r) / (l - 2 * c + r - 1e-9)) / FR
    j = np.abs(g[:, None] - t).argmin(0); e = t - g[j]; ok = np.abs(e) < .35 * np.diff(g).mean(); mine = [e[ok & (j % n == k)] for k in range(n)]
    late = np.array([np.median(x) if len(x) > .15 * len(g) / n else np.nan for x in mine]); late = np.where(np.isnan(late), np.nanmean([np.roll(late, 1), np.roll(late, -1)], 0), late); late = np.nan_to_num(late)
    g = g + late[np.arange(len(g)) % n]
    for k in np.argsort(c):
        if abs(t[k] - g[j[k]]) < .035: g[j[k]] += .5 * (t[k] - g[j[k]])
    return np.maximum.accumulate(g), 1000 * late


def bar_line(y, o, g, M):
    """Index in the grid of the first bar line. In 2/4 the düm belongs on the low-string stroke, and the 16th after it is the one the
    saz leaves empty: both rhythm boxes and the SymbTr scores we compared agree. The loudest treble stroke is the off-beat, not the beat."""
    at = lambda q, t: q[max(0, int(t * FR) - 2):int(t * FR) + 3].max(initial=0); s = np.array([at(o, t) for t in g])
    if M == 10: return max(range(10), key=lambda p: sum(w * s[p + k::10].mean() for k, w in ((0, 1), (3, .7), (6, .9), (8, .8))))
    low = onsets(y, 60, 250, 1024); m = [np.array([v[k::4].mean() for k in range(4)]) for v in (s, np.array([at(low, t) for t in g]))]; a, b = (v / v.mean() for v in m)
    p = max(range(4), key=lambda p: a[p] - a[(p + 1) % 4] + .7 * a[(p + 2) % 4] + b[p] - b[(p + 2) % 4])
    _, _, Z = stft(y, SR, nperseg=8192, noverlap=8192 - 1024); f = np.fft.rfftfreq(8192, 1 / SR); u = (f > 120) & (f < 1300); C = np.zeros((12, Z.shape[1])); np.add.at(C, np.round(12 * np.log2(f[u] / 220)).astype(int) % 12, np.abs(Z[u]) ** .6)
    q = (g[p::4] * SR / 1024).astype(int); X = np.array([C[:, i:max(i + 1, j)].mean(1) for i, j in zip(q, q[1:])]); X /= np.linalg.norm(X, axis=1, keepdims=True); d = 1 - (X[1:] * X[:-1]).sum(1)
    return p + (4 if d[0::2].mean() > d[1::2].mean() else 0)          # the harmony moves on the bar line


def sung(v, g, M):
    """Which bars the singer sings in; shouts of one or two bars do not count."""
    r = np.array([10 * np.log10((v[int(a * SR):int(b * SR) + 1] ** 2).mean() + 1e-12) for a, b in zip(g[::M], g[M::M])]); on = r > np.percentile(r, 90) - 11
    for want, least in ((True, 3), (False, 2)):
        b = 0
        while b < len(on):
            e = b
            while e < len(on) and on[e] == on[b]: e += 1
            if on[b] == want and e - b < least and 0 < b and e < len(on): on[b:e] = not want
            b = e
    return on


def shape(form, g, M, voice, fail):
    """--form as [(kind, phrases, first, last)], first and last being places in the 16th grid g (None for darbuka alone).
    A labelled stretch snaps to the beat: in the recordings an instrumental may start one beat late, and then its last bar has three."""
    beat = 4 if M == 8 else M; spot = lambda t, step: step * int(np.abs(g[::step] - t).argmin()); cut = lambda n: ([n % 4] if n % 4 else []) + [4] * (n // 4); out = []
    for x in form.split(","):
        r, kind, ph = (x + "::").split(":")[:3]
        if "-" not in r: out.append(("solo", [int(r)], None, None)); continue
        step = beat if kind else M; p, e = r.split("-"); p, e = spot(float(p), step), spot(float(e) if e else g[-1], step)
        if kind:
            n = (e - p) // M; ph = [int(k) for k in ph.split("+")] if ph else cut(n)
            if sum(ph) != n: fail(f"{x}: that stretch has {n} bars, the phrases {sum(ph)}")
            out.append((kind, ph, p, e)); continue
        for v, q in itertools.groupby(range(p // M, e // M), lambda m: voice[m]): q = list(q); out.append(("soz" if v else "saz", cut(len(q)), M * q[0], M * q[-1] + M))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("out"); ap.add_argument("--kit", required=True, help="folder for the darbuka strokes, filled on first use")
    ap.add_argument("--form", default="6,0-"); ap.add_argument("--voice"); ap.add_argument("--meter", type=int, choices=(8, 10), default=8, help="8 = 2/4 in 16ths, 10 = 10/8 (3+3+2+2) in 8ths")
    ap.add_argument("--tempo", help="beat length in s, or a map: 0:0.546,22:0.442"); ap.add_argument("--bar", type=int, help="grid index of the first bar line (default: measured)")
    ap.add_argument("--level", type=float, default=0, help="darbuka level against the recording, dB"); ap.add_argument("--match", type=float, default=0, help="0-1: how far to move the recording to the approved tone")
    ap.add_argument("--style", default="ankara", choices=["ankara", *darbuka.STYLES]); ap.add_argument("--tune", type=float, default=1.2); ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--ring", type=float, default=.3, help="seconds the recording rings on after its last bar line"); ap.add_argument("--solo", help="also write the darbuka alone to this file")
    a = ap.parse_args(); rng = np.random.default_rng(a.seed); M = a.meter; sub = 4 if M == 8 else 2; Y = load(a.rec, 2); y = Y.mean(0); o = onsets(y)
    tempo = [(0, float(a.tempo) if a.tempo else beat_length(o))] if ":" not in (a.tempo or "") else [tuple(map(float, x.split(":"))) for x in a.tempo.split(",")]
    b = follow(o, tempo, len(y) / SR); g = np.interp(np.arange((len(b) - 1) * sub + 1), np.arange(len(b)) * sub, b); g = g[a.bar if a.bar is not None else bar_line(y, o, g, M):]; step = np.diff(g[:4 * M]).mean()
    while g[0] - M * step > -.01: g = np.concatenate([g[0] + step * np.arange(-M, 0), g])      # bars before the first tracked beat
    g, late = settle(o, g, 4 if M == 8 else M); print("the player's own timing, ms behind an even grid:", late.round())
    g = np.maximum(g[:(len(g) - 1) // (4 if M == 8 else M) * (4 if M == 8 else M) + 1], 0); whole = g[:(len(g) - 1) // M * M + 1]
    form = shape(a.form, g, M, sung(load(a.voice)[:len(y)], whole, M) if a.voice else np.zeros(len(g), bool), ap.error)
    if a.match: Y, eq = tone(Y, a.match); print("tone, dB per band:", eq.round(1))
    at = lambda t, w=2: o[max(0, int(t * FR) - w):int(t * FR) + w + 1].max(initial=0); rms = lambda x: np.sqrt((x ** 2).mean()); bars, pieces, cur = [], [], .05      # bars = (times in the piece, saz accents, loudness)
    for q, (kind, ph, p, e) in enumerate(form):
        if kind == "solo":
            sides = [form[i][k] for i, k in ((q - 1, 3), (q + 1, 2)) if 0 <= i < len(form) and form[i][k] is not None]; unit = np.mean([np.diff(g[max(0, s - 32):s + 33]).mean() for s in sides])
            for _ in range(ph[0]): bars.append((cur + unit * np.arange(M + 1), np.zeros(M), None)); cur += unit * M
            continue
        if pieces and pieces[-1][1] == g[p]: pieces[-1][1] = g[e]
        else: pieces.append([g[p], g[e], cur])
        edge = [p + M * m for m in range(sum(ph))] + [e]
        for i, j in zip(edge, edge[1:]): bars.append((g[i:j + 1] - g[p] + cur, np.array([at(t) for t in g[i:j]]), rms(y[int(g[i] * SR):int(g[j] * SR)])))
        cur += g[e] - g[p]
    unit = np.diff(bars[-1][0]).mean(); mid = np.median([r for *_, r in bars if r]); n = int((cur + max(2.0, a.ring + .5)) * SR); d = np.zeros(n); rec = np.zeros((2, n))
    for t0, t1, c in pieces:                                      # cut just before the stroke; the end of a stretch rings on under the darbuka
        ring = a.ring if t1 == pieces[-1][1] else .3; lead = min(c, t0 if t0 < M * step else .012); i, w = int((t0 - lead) * SR), int((c - lead) * SR); x = Y[:, i:int((t1 + ring) * SR)].copy()
        k = int(.008 * SR); x[:, :k] *= np.linspace(0, 1, k); k = min(int(ring * SR), x.shape[1]); x[:, -k:] *= np.linspace(1, 0, k) ** 2; x = x[:, :n - w]; rec[:, w:w + x.shape[1]] += x
    pk = [i for i in range(2, len(o) - 2) if o[i] == o[i - 2:i + 3].max() and o[i] > 2]; err = [np.abs(g - i / FR).min() for i in pk]
    print(f"{Path(a.out).name}: {60 / np.median(np.diff(b[:20])):.0f} -> {60 / np.median(np.diff(b[-20:])):.0f} bpm, {len(bars)} bars, first bar line {g[0]:.2f}s, strong strokes off the grid: median {1000 * np.median(err):.0f} ms (chance {250 * unit:.0f}), length {cur:.0f}s")
    player = darbuka.Player(a.kit, rng, a.tune)

    def put(x, t):
        i = max(0, int(t * SR)); x = x[:n - i]; d[i:i + len(x)] += x
    acc = [x for _, x, _ in bars]; loud = [(r / mid) ** .4 if r else 1.0 for *_, r in bars]
    if a.style == "ankara" and M == 8: plan = [(p, w * np.clip(l, .88, 1.1), s) for (p, w, s), l in zip(darbuka.arrange_song([f[:2] for f in form], acc, a.seed), loud)]
    else:
        lead = form[0][1][0] if form[0][0] == "solo" else 0; intro = darbuka.INTRO if M == 8 else darbuka.TEN["INTRO"]
        plan = [(p, 1.0, q == lead - 1) for q, p in enumerate((intro[:lead - 1] + intro[-1:]) if lead else [])] + darbuka.arrange(np.array([x[-M:] for x in acc[lead:]]), np.array(loud[lead:]), "oyun")
    for (pat, power, swell), (t, _, _) in zip(plan, bars): player.bar(put, pat, t, power, swell)
    player.bar(put, "D", [cur, cur + unit], 1.1)
    d = d + .25 * filt(d, "band", [80, 130], 1) + .5 * filt(d, "band", [2500, 7000], 1); on = np.zeros(n, bool)
    for t0, t1, c in pieces: on[int(c * SR):int((c + t1 - t0) * SR)] = True
    rec = np.array([filt(x, "high", 80) for x in rec]); d = np.tanh(.12 * d / rms(d[on])) / .12; rec /= rms(rec[:, on]); d *= 10 ** (a.level / 20) / rms(d[on]); d = np.array([d, d]) + .13 * reverb(d, .7, 3); rec = rec + .06 * reverb(rec.mean(0), .7, 4)
    k = 0
    for kind, ph, *_ in form:                                     # balance of every section, to see that the singer is not covered
        i, j = int(bars[k][0][0] * SR), int(bars[k + sum(ph) - 1][0][-1] * SR); k += sum(ph)
        print(f"   {i / SR:5.0f}s {kind:8s}{'+'.join(map(str, ph)):20s} " + ("" if kind == "solo" else f"darbuka {20 * np.log10(rms(d[:, i:j]) / rms(rec[:, i:j])):+.1f} dB"))
    for x, dest in ((rec + d, a.out), (d, a.solo)):
        if dest:
            tmp = Path(dest).with_suffix(".tmp.wav"); gain = -14.5 - 20 * np.log10(rms(x)); write(tmp, x)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.72:attack=2:release=60:level=false", "-ar", "44100", "-b:a", "256k", dest], check=True); tmp.unlink()
