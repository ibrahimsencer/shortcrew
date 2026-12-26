"""Ankara oyun havası: physically modelled bağlama, darbuka and whistle. Original tune, free to use.

Usage: python ankara.py out_dir [--bpm 116] [--stems]     (needs numpy, scipy, ffmpeg)
Notation: one token per 16th. A..G = scale degree, ' = octave up, "," = octave down, - = hold, . = rest.
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 44100
rng = np.random.default_rng(7)
KARAR = 220.0  # bağlama karar (la)
# Hüseyni: B is the bağlama's "si bemol 2" fret, between B flat and B natural. H = karcığar's flat fifth.
DEG = dict(A=0, B=1.55, C=3, D=5, H=6.1, E=7, F=8.75, G=10)


def semis(tok):
    s = DEG[tok[0]] + 12 * tok.count("'") - 12 * tok.count(",")
    return s


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)


# ---------- instruments ----------
def string(f, dur, vel, t60=2.2, bright=0.5, pick=0.13, hammer=False):
    """Karplus-Strong string: a pick burst in a delay loop with frequency-dependent damping."""
    n = int(SR * dur)
    a = 0.5 - 0.38 * bright                       # loop low-pass amount
    total = SR / f - a
    N = int(total - 1); d = total - N             # d in [1,2): third-order Lagrange delay
    h = np.array([np.prod([(d - m) / (k - m) for m in range(4) if m != k]) for k in range(4)])
    loop = np.convolve(h, [1 - a, a]) * 10 ** (-3 / (t60 * f))
    P = int(SR / f)
    ex = rng.uniform(-1, 1, P)
    ex = filt(ex, "low", min(16000, (1500 if hammer else 3200) + 7500 * vel), 1)
    ex -= np.roll(ex, max(1, int(P * pick)))      # plucking point comb
    y = np.zeros(n + 8); m = min(P, n); y[:m] = (ex - ex.mean())[:m]
    L = len(loop)
    for i in range(N, n, N):                      # the delay is longer than a block, so blocks vectorise
        j = min(i + N, n); past = np.concatenate([np.zeros(max(0, L - 1 - (i - N))), y[max(0, i - N - L + 1):j - N]])
        y[i:j] += np.convolve(past, loop, "valid")
    y = y[:n]
    return y * vel * (0.55 if hammer else 1)


def saz_note(st, dur, vel, hammer=False, slide=0.0):
    """One course: two unison strings a few cents apart plus the octave string underneath."""
    f = KARAR * 2 ** (st / 12)
    ring = dur + 0.05
    y = string(f * 2 ** (2.2 / 1200), ring, vel, 1.7, 0.72, hammer=hammer)
    y += 0.85 * string(f * 2 ** (-2.6 / 1200), ring, vel, 1.4, 0.66, 0.16, hammer)
    y += 0.42 * string(f / 2, ring, vel, 1.6, 0.5, 0.2, hammer)
    if not hammer:                                 # tezene click on the strings and the wooden top
        k = int(0.011 * SR)
        y[:k] += 0.16 * vel * filt(rng.normal(size=k), "high", 2300) * np.exp(-np.arange(k) / (0.0022 * SR))
    r = int(0.045 * SR); y[-r:] *= np.linspace(1, 0, r) ** 2
    y[:20] *= np.linspace(0, 1, 20)
    return y


def drum(modes, noise, dur, drop=0.0):
    t = np.arange(int(SR * dur)) / SR
    y = np.zeros_like(t)
    for f, a, dec in modes:
        f *= 1 + rng.normal(0, 0.006)
        ph = 2 * np.pi * f * (t + drop * 0.018 * (1 - np.exp(-t / 0.018)))
        y += a * rng.uniform(0.85, 1.15) * np.sin(ph) * np.exp(-t / dec)
    lo, hi, a, dec = noise
    y += a * filt(rng.normal(size=len(t)), "band", [lo, hi]) * np.exp(-t / dec)
    y[:12] *= np.linspace(0, 1, 12); y[-200:] *= np.linspace(1, 0, 200)
    return y


def dum(): return drum([(88, .85, .15), (172, .55, .10), (246, .34, .07), (395, .12, .035)], (300, 2500, .35, .006), .55, .55)
def tek(): return drum([(392, .42, .055), (623, .40, .05), (905, .34, .045), (1240, .28, .035), (1850, .2, .025), (2700, .12, .018)], (1800, 9000, .75, .010), .3, .05)
def ka(): return drum([(405, .3, .035), (650, .26, .03), (960, .2, .025), (1400, .14, .02)], (1500, 7000, .5, .007), .2, .05)
def slap(): return drum([(310, .5, .03), (560, .4, .025), (1100, .3, .015)], (900, 8000, 1.5, .016), .25, .1)
def davul(): return drum([(54, 1.0, .20), (108, .35, .08)], (150, 1500, .25, .008), .6, .9)
def kasik(): return drum([(1950, .5, .012), (2860, .45, .010), (4100, .25, .007)], (2500, 9000, .35, .004), .09)
def zil(): return drum([(5300, .2, .05), (7100, .2, .06), (8900, .16, .05)], (6000, 14000, .55, .04), .2)


def clap():
    y = np.zeros(int(.25 * SR))
    for _ in range(5):
        o = int(rng.uniform(0, .022) * SR); s = drum([], (900 + rng.uniform(-200, 300), 4200, 1, .014), .15)
        y[o:o + len(s)] += s * rng.uniform(.4, .8)
    return y


# ---------- score ----------
A = """E - E F G F E - D - D E F E D - | C - C D E D C - B C D C B A A -
E E A' A' G F E - D D G G F E D - | C D E D C B C B A B C B A - A A"""
B = """A' - - A' - G A' - G F E F G - - - | G - - G - F G - F E D E F - E -
E - - E - D E - D C B C D - - - | C D E D C B A B A - A A A - - -"""
D = """D D H D C D H - F H D H D C D - | G - G F H F H D D H D C D - - -
A' - G A' G F H - F F H D H D C - | C D H D C B C B A B C B A - A -"""
W1 = """E - - - - - D E F - E - D - - - | D - - - C - D - E - - - - - - .
C - - - - - B C D - C - B - - - | B - C - B - A - A - - - - - - ."""
W2 = """A' - - - - - G A' B' - A' - G - - - | G - - - F - G - E - - - - - - .
E - F - E - D - C - D - C - B - | A - B - C - B - A - - - - - - ."""
FILL = """. . . . . . . . . . . . . . . . | . . . . . . . . . . E F G F E D
. . . . . . . . . . . . . . . . | . . . . . . . . . . A B C B A G,"""
INTRO_W = """E - - - - - - - D E F E D - - - | C - - - D C B - A - - - - - - ."""
END = "A' - A' G F E D C B - A - A - - -"
R = dict(A="A A A D A A A A", B="A G G F E D A A", D="D D G D A F D A", W="A D D A A G G A")

bars = lambda s: [b.split() for b in s.replace("\n", "|").split("|")]
SECTIONS = [  # name, saz, whistle, groove, bass roots per half bar, intensity
    ("giris", None, INTRO_W, "none", None, .5), ("giris2", None, None, "roll", None, .7),
    ("A", A, None, "light", "A", .8), ("A", A, None, "full", "A", .95),
    ("B", B, None, "full", "B", 1), ("B", B, None, "full", "B", 1),
    ("W", FILL, W1, "light", "W", .7), ("W", FILL, W2, "light", "W", .8),
    ("solo", None, None, "solo", None, 1),
    ("D", D, None, "full", "D", .95), ("D", D, None, "full", "D", 1),
    ("W", FILL, W1, "full", "W", .85), ("W", FILL, W2, "full", "W", .95),
    ("B", B, B, "party", "B", 1), ("B", B, B, "party", "B", 1), ("son", END, END, "end", None, 1)]
NBARS = {"giris": 2, "giris2": 1, "son": 2}

# Darbuka: D=düm T=tek k=ka(ghost) S=slap
GROOVE = {"light": ["D.kkT.k.DkkkT.k.", "D.kkT.k.DkkkT.kk"],
          "full": ["D.TkT.TkDkTkT.kk", "D.TkTkT.DkTkTkTk", "D.TkT.TkDkTkT.kk", "D.TkDkT.D.SkTTTT"],
          "solo": ["D.TkSkTkD.TkS.TT", "DDTkSkTkDTTkSTTT", "DkkTkkTkkTkkSkTk", "TTTTTTTTSSDDS..."],
          "roll": ["D...S...TTTTTTTT"], "end": ["D.STTkTkD.D.D...", "................"]}
GROOVE["party"] = GROOVE["full"]


def notes(bar_list):
    """(start16, len16, token) with holds merged across bar lines."""
    out = []
    for i, tok in enumerate(t for b in bar_list for t in b):
        if tok == "-" and out and out[-1][2]: out[-1][1] += 1
        elif tok == ".": out.append([i, 1, None])
        elif tok != "-": out.append([i, 1, tok])
    return [n for n in out if n[2]]


def whistle(phrase, step, n):
    """Continuous sine with glides, late vibrato, breath noise and tongued attacks."""
    f = np.zeros(n); amp = np.zeros(n); t = np.arange(n) / SR; end_prev = -1; last = None
    for s, l, tok in phrase:
        i, j = int(s * step * SR), min(n, int((s + l) * step * SR))
        st = semis(tok); hz = 2 * KARAR * 2 * 2 ** (st / 12); loc = np.arange(j - i) / SR
        frm = hz * 2 ** (-1.4 / 12) if (last is None or s != end_prev) else last
        g = hz * (frm / hz) ** np.exp(-loc / (.020 if l > 2 else .010))
        if l >= 4:                                  # çarpma: quick flick to the upper neighbour
            g *= 2 ** (1.7 / 12 * np.exp(-((loc - .055) / .016) ** 2))
        vib = np.clip((loc - .16) / .25, 0, 1) * .0105
        f[i:j] = g * (1 + vib * np.sin(2 * np.pi * (5.4 + .3 * np.sin(1.3 * t[i:j])) * loc))
        e = np.minimum(1, loc / .022 + (.45 if s == end_prev else 0)) * (1 - .22 * np.clip(loc / 1.2, 0, 1))
        k = min(len(e), int(.05 * SR)); e[-k:] *= np.linspace(1, .5, k); amp[i:j] = e
        end_prev, last = s + l, hz
    idx = np.flatnonzero(f)
    if not len(idx): return np.zeros(n)
    f = np.interp(np.arange(n), idx, f[idx])
    amp = filt(amp, "low", 45, 1)
    f *= 1 + .0016 * filt(rng.normal(size=n), "low", 9, 1) * 40
    ph = 2 * np.pi * np.cumsum(f) / SR
    air = filt(rng.normal(size=n), "low", 260, 2) * 7
    y = np.sin(ph) * (1 + .22 * air * .5) + .035 * np.sin(2 * ph) + .012 * np.sin(3 * ph)
    y += .09 * air * np.cos(ph) + .018 * filt(rng.normal(size=n), "band", [1500, 6500])
    return y * amp


def reverb(x, t60, seed, pre=.012, hf=5200):
    r = np.random.default_rng(seed); n = int(t60 * SR); out = []
    for c in range(2):
        ir = r.normal(size=n) * 10 ** (-3 * np.arange(n) / n); ir = filt(filt(ir, "low", hf, 1), "high", 220, 1)
        ir = np.concatenate([np.zeros(int(pre * SR)), ir]); ir /= np.sqrt((ir ** 2).sum())
        out.append(fftconvolve(x[c] if x.ndim > 1 else x, ir)[:x.shape[-1]])
    return np.array(out)


def render(bpm):
    step = 60 / bpm / 4
    plan = []; pos = 0
    for name, saz, w, gr, roots, inten in SECTIONS:
        nb = NBARS.get(name, 4); plan.append((pos, nb, name, saz, w, gr, roots, inten)); pos += nb
    n = int((pos * 16 * step + 2.5) * SR)
    tr = {k: np.zeros(n) for k in ("saz", "dem", "darbuka", "davul", "kasik", "zil", "alkis", "bas", "islik")}

    def put(track, y, t, g=1.0):
        i = max(0, int(t * SR)); y = y[:max(0, n - i)]; tr[track][i:i + len(y)] += y * g

    swing = lambda k: step * (k + (.10 if k % 2 else 0))
    for start, nb, name, saz, w, gr, roots, inten in plan:
        t0 = start * 16 * step; J = lambda s=.003: rng.normal(0, s)
        if saz:
            ns = notes(bars(saz)); busy = name != "W"
            for q, (s, l, tok) in enumerate(ns):
                t = t0 + swing(s) + J(); st = semis(tok); dur = l * step
                v = inten * (1 if s % 4 == 0 else .74 if s % 2 == 0 else .6) * rng.uniform(.92, 1.06)
                nxt = ns[q + 1][2] if q + 1 < len(ns) else None
                if l >= 2 and busy and rng.random() < .5:          # grace note hammered into the main one
                    up = {"A": 1.55, "B": 3, "C": 5, "D": 7, "H": 8.75, "E": 8.75, "F": 10, "G": 12}[tok[0]] - DEG[tok[0]] + st
                    put("saz", saz_note(up, .045, v * .8), t); put("saz", saz_note(st, dur - .04, v, True), t + .042, 1.35)
                elif l >= 3 and busy:                              # held notes are re-struck, as on a real bağlama
                    for r in range(l): put("saz", saz_note(st, step, v * (1 if r == 0 else .5 + .08 * r)), t + r * step)
                else: put("saz", saz_note(st, dur, v), t)
                if busy and s % 4 in (0, 3):                       # open strings brushed with the tune
                    for o, d in enumerate((-12, -5, 0) if s % 8 == 0 else (-5, 0)):
                        put("dem", string(KARAR * 2 ** (d / 12), .34, .5 * v, .8, .55), t + .004 * o)
        if name.startswith("giris"):                              # açış: rolling tremolo on the open strings
            tot = nb * 16; sub = tot * 2
            for r in range(sub):
                v = (.25 + .3 * r / sub) if name == "giris" else .55 + .4 * r / sub
                for o, d in enumerate((-12, -5, 0)): put("dem", string(KARAR * 2 ** (d / 12), .3, v, .9, .6), t0 + r * step / 2 + .003 * o + J(.002), .9)
        if w:
            ph = notes(bars(w)); ln = min(n - int(t0 * SR), int((nb * 16 * step + .1) * SR))
            put("islik", whistle(ph, step, ln), t0, .6 if gr == "party" else 1)
        hits = {"D": (dum, 1.0), "T": (tek, .75), "k": (ka, .34), "S": (slap, .85)}
        if gr != "none":
            for b in range(nb):
                pat = GROOVE[gr][b % len(GROOVE[gr])]
                for k, c in enumerate(pat):
                    t = t0 + b * 16 * step + swing(k)
                    if c in hits:
                        fn, g = hits[c]; g *= (.65 + .35 * inten) * rng.uniform(.86, 1.08) * (1.12 if k % 8 == 0 else 1)
                        if gr in ("roll",) and k >= 8: g *= .5 + .07 * (k - 8)
                        put("darbuka", fn(), t + J(.0022), g)
                    if gr in ("full", "party", "solo") and k in (0, 8, 11)[: 3 if gr == "party" else 2]: put("davul", davul(), t, .8 if k != 11 else .5)
                    if gr in ("full", "party") and k % 2 == 0: put("zil", zil(), t + J(), .5 if k % 4 == 2 else .22)
                    if gr in ("light", "full", "party") and k in (0, 3, 6, 8, 10, 12, 14, 15): put("kasik", kasik(), t + J(), .7 if k % 4 == 0 else .42)
                    if gr in ("party", "solo") and k in (4, 12): put("alkis", clap(), t + J(.004), .8)
        if roots:
            for h, r in enumerate(R[roots].split()):
                f = KARAR / 4 * 2 ** ((DEG[r] if DEG[r] < 8 else DEG[r] - 12) / 12)
                for k, l, g in ((0, 3, 1), (3, 1, .55), (6, 2, .75)):
                    y = string(f, l * step + .03, 1, 1.4, .1, .3); y = filt(y, "low", 700); y[-600:] *= np.linspace(1, 0, 600)
                    y[:60] *= np.linspace(0, 1, 60); put("bas", y, t0 + (h * 8 + k) * step, g * inten)
    return tr


MIX = {  # target active RMS in dB, pan, reverb send, delay send
    "saz": (-17.5, -.08, .16, .14), "dem": (-26, .3, .2, 0), "darbuka": (-15.5, .06, .12, 0), "davul": (-22, 0, .04, 0),
    "kasik": (-32, -.45, .15, 0), "zil": (-36, .5, .1, 0), "alkis": (-30, .25, .3, 0), "bas": (-21.5, 0, 0, 0), "islik": (-20.5, .1, .34, .16)}


def mix(tr, bpm):
    # electro-bağlama: body and pick-up colour, then gentle drive
    s = tr["saz"]; s = filt(s, "high", 130); s = s + .6 * filt(s, "band", [330, 620], 1) + .7 * filt(s, "band", [170, 290], 1) + .5 * filt(s, "band", [2100, 3900], 1)
    s /= np.sqrt((s[s != 0] ** 2).mean()); tr["saz"] = filt(np.tanh(.75 * s), "low", 9500, 1)
    d = tr["darbuka"]; tr["darbuka"] = np.tanh(1.6 * d) / 1.6
    out = {}
    for k, x in tr.items():
        db, pan, rv, dl = MIX[k]; c = np.cumsum(x ** 2)[::441]; win = (c[10:] - c[:-10]) / 4410
        act = win[win > win.max() * .02].mean(); x = x * 10 ** (db / 20) / np.sqrt(act)
        a = (pan + 1) * np.pi / 4; st = np.array([x * np.cos(a), x * np.sin(a)]) * np.sqrt(2)
        if dl:
            for r in range(1, 4):
                o = int(r * .75 * 60 / bpm * SR); e = np.zeros_like(st); e[r % 2, o:] = filt(x, "low", 3200, 1)[:-o] * dl * .55 ** (r - 1) * 1.4; st = st + e
        if rv: st = st + reverb(st, 1.5 if k == "islik" else .8, 3, .025 if k == "islik" else .01) * rv * 1.6
        out[k] = st
    return out


def write(path, y):
    wavfile.write(path, SR, y.T.astype(np.float32))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--bpm", type=float, default=116); ap.add_argument("--stems", action="store_true")
    a = ap.parse_args(); o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
    st = mix(render(a.bpm), a.bpm); m = sum(st.values())
    write(o / "ham.wav", m)
    if a.stems:
        for k, v in st.items(): write(o / f"kanal_{k}.wav", v)
    gain = -13.5 - 20 * np.log10(np.sqrt((m ** 2).mean()))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", o / "ham.wav", "-af",
        f"volume={gain:.2f}dB,acompressor=threshold=-15dB:ratio=1.8:attack=25:release=180,alimiter=limit=0.85:attack=4:release=60:level=false",
        "-ar", "44100", "-b:a", "256k", o / "ankara_havasi.mp3"], check=True)
