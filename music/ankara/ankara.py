"""Ankara oyun havası: saz, darbuka and whistle. Original tune, free to use.

Usage: python ankara.py out_dir --vcsl PATH [--bpm 116] [--stems]     (needs numpy, scipy, ffmpeg)
Recordings: VCSL by Versilian Studios, CC0 (github.com/sgossner/VCSL). Darbuka, bass drum, claps, woodblock and
tambourine are real; the elektro saz is a modelled steel string through a pick-up, drive and phaser, with a real
strumstick (long neck, steel strings) under it. The whistle and the bass are modelled.
Rhythm: straight 2/4, DÜM-tek DÜM-tek. Never maksum (D T . T D . T .): that is what made the first versions sound Arabic.
Measured on ten previews of the reference artists (Dec 2026): 74-96 BPM, 8-17 strokes a second, little exact repetition.
So held notes are kept rolling with the plectrum, the drum is ornamented at random and the tempo breathes.
Notation: one token per 16th. A..G = scale degree, ' = octave up, "," = octave down, - = hold, . = rest.
"""
import argparse, re, subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 44100
rng = np.random.default_rng(7)
KARAR = 233.08  # karar si bemol, where Ankaralı Namık's recordings sit
# Minor with the bağlama's slightly low second and sixth, as measured on Sincanlı Mustafa and Emrah Tezcan previews.
DEG = dict(A=0, B=1.75, C=3, D=5, E=7, F=8.1, G=10)


def warp(t):
    """Live tempo: the band breathes about 2 % around the beat instead of sitting on a grid."""
    return t + .045 * np.sin(2 * np.pi * t / 19) + .012 * np.sin(2 * np.pi * t / 7.3 + 1)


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


class Bank:
    """VCSL recordings, trimmed to their attack and peak-normalised."""
    def __init__(self, root):
        self.root = Path(root); self.turn = 0
        g = lambda pat: [self.load(p) for p in sorted(self.root.glob(pat))]
        drums = "Membranophones/Struck Membranophones/"; idio = "Idiophones/Struck Idiophones/"
        self.hits = {"dum": g(drums + "Darbuka/Darbuka_1_hit_vl2*"), "tek": g(drums + "Darbuka/Darbuka_2_hit_vl2*"),
                     "tek_soft": g(drums + "Darbuka/Darbuka_2_hit_vl1*"), "ka": g(drums + "Darbuka/Darbuka_3_hit_vl2*"),
                     "davul": g(drums + "Bass Drum 1/*v5*"), "clap": g(idio + "Claps/Clap_rr*"),
                     "kasik": g(idio + "Woodblock/wood_click2*"), "zil": g(idio + "Tambourine 1/Tamb1_Hit_v2*")}
        name = dict(zip(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"], range(12)))
        self.saz = {2: {}, 3: {}}
        for p in sorted(self.root.glob("Chordophones/Composite Chordophones/Strumstick/**/*_vl[23]_*.wav")):
            m = re.search(r"Str(\d)_Main_([A-G]#?)(\d)_vl(\d)", p.name); midi = name[m[2]] + 12 * (int(m[3]) + 2)
            y = self.load(p, 1.6); f = self.tune(y, 440 * 2 ** ((midi - 69) / 12))
            self.saz[int(m[4])].setdefault(midi, (f, y / np.sqrt((y[:6000] ** 2).mean())))
        assert all(self.hits.values()) and all(self.saz.values()), f"VCSL recordings missing under {root}"

    @staticmethod
    def load(p, dur=1.2):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        y = np.frombuffer(raw, np.float32).astype(float); i = max(0, int(np.argmax(np.abs(y) > .08 * np.abs(y).max())) - 40)
        y = y[i:i + int(dur * SR)].copy(); y[-400:] *= np.linspace(1, 0, 400); y[:30] *= np.linspace(0, 1, 30)
        return y / np.abs(y).max()

    @staticmethod
    def tune(y, f):
        """Measured fundamental: median over the harmonics that stand out near their expected place."""
        F = np.abs(np.fft.rfft(y[2000:46000] * np.hanning(len(y[2000:46000])), 1 << 19)); fr = np.fft.rfftfreq(1 << 19, 1 / SR); est = []
        for h in range(1, 5):
            m = (fr > f * h * .965) & (fr < f * h * 1.035); k = F[m].argmax()
            if F[m][k] > .08 * F.max(): est.append(fr[m][k] / h)
        return float(np.median(est))

    def hit(self, kind, speed=1.0):
        self.turn += 1; y = self.hits[kind][self.turn % len(self.hits[kind])]
        speed *= 1 + rng.normal(0, .006)
        return np.interp(np.arange(0, len(y) - 1, speed), np.arange(len(y)), y)

    def pluck(self, f, dur, vel, skip=0, off=0):
        """Nearest recorded fret resampled to f; `off` picks the next fret over, so doubled strings differ."""
        lay = self.saz[3 if vel > .62 else 2]; ks = sorted(lay, key=lambda k: abs(np.log2(lay[k][0] / f)))
        fs, y = lay[ks[off]]; pos = np.arange(int(dur * SR)) * f / fs + skip * SR
        out = np.interp(pos, np.arange(len(y)), y, right=0)
        return out


BANK = None


def saz_note(st, dur, vel, hammer=False, slide=0.0):
    """Elektro bağlama course: paired steel strings and an octave string at the pick-up; `slide` = semitones gliding in."""
    f = KARAR * 2 ** (st / 12); ring = dur + .03; n = int(SR * ring)
    y = string(f * 2 ** (2.5 / 1200), ring * 1.2 + .02, 1, 2.4, .86, .09, hammer) + .85 * string(f * 2 ** (-3 / 1200), ring * 1.2 + .02, 1, 2.0, .8, .12, hammer)
    y += .5 * string(f / 2, ring * 1.2 + .02, 1, 2.0, .7, .15, hammer)
    y /= np.sqrt((y[:4000] ** 2).mean())
    t = np.arange(n) / SR; cents = -slide * np.exp(-t / .022) if slide else np.zeros(n)
    if dur > .4: cents = cents + .22 * np.clip((t - .18) / .15, 0, 1) * np.sin(2 * np.pi * 5.8 * t)
    y = np.interp(np.cumsum(2 ** (cents / 12)), np.arange(len(y)), y, right=0)
    y += .45 * BANK.pluck(f, ring, vel, .012 if hammer else 0)[:n]
    if not hammer:
        k = int(.009 * SR); y[:k] += 1.1 * filt(rng.normal(size=k), "high", 2500) * np.exp(-np.arange(k) / (.0016 * SR))
    r = int(.028 * SR); y[-r:] *= np.linspace(1, 0, r) ** 2; k = 90 if hammer else 25; y[:k] *= np.linspace(0, 1, k)
    return y * vel * (.8 if hammer else 1)


def phaser(x, rate=.35, depth=.55):
    """Four swept all-pass stages: the pavyon elektro saz colour."""
    out = np.zeros_like(x); z = [np.zeros(1) for _ in range(4)]; B = 256
    for i in range(0, len(x), B):
        fc = 700 * 2 ** (1.3 * np.sin(2 * np.pi * rate * i / SR)); c = (np.tan(np.pi * fc / SR) - 1) / (np.tan(np.pi * fc / SR) + 1)
        b = x[i:i + B]
        for q in range(4): b, z[q] = lfilter([c, 1], [1, c], b, zi=z[q])
        out[i:i + B] = b
    return x + depth * out


def fade(y, k=2500):
    y[-k:] *= np.linspace(1, 0, k); return y


def dry(y, ms):
    return y * np.exp(-np.arange(len(y)) / (ms * SR / 1000))


def dum(): return dry(BANK.hit("dum", .74), 95)
def tek(): return dry(BANK.hit("tek", 1.12), 60)
def ka(): return dry(BANK.hit("tek_soft", 1.2), 30)
def slap(): return BANK.hit("tek", 1.22)
def davul(): return BANK.hit("davul")
def kasik(): return BANK.hit("kasik", rng.choice([1.0, 1.07]))
def zil(): return BANK.hit("zil", 1.1)
def clap(): return BANK.hit("clap")


# ---------- score ----------
A = """E - E E E F E D D - D D D E D C | C - C C C D C B A - A G, A - - -
E - E E G - E D D - D D F - D C | C D C B A B C D C B A G, A - - -"""
B = """A' - A' A' G - A' G E - E G E D E - | G - G G F - G F D - D F D C D -
E - E E D - E D C - C D C B C D | E D C B C B A G, A - A A A - - -"""
C = """A - . A - . A - C - D - E - - - | G E G E D - E D C D C B A - - -
A - . A - . A - C - D - E - - - | G F E D E D C B A - A A A - - -"""
W1 = """E - - - G - E - D - - - - - . . | D - - - E - D - C - - - - - . .
C - - C D - C - B - - - D - C B | A - - - - - - - . . . . . . . ."""
W2 = """A' - - - G - A' - G E - - - - . . | G - - - F - G - E - - - - - . .
E - E - D - E - D C - - C - B - | A - - - - - - - . . . . . . . ."""
FILL = """. . . . . . . . . . . . D E D C | . . . . . . . . . . . . C D C B
. . . . . . . . . . . . . . . . | . . . . A - A A C D C B A - A -"""
END = "A' - A' G E - E D C - C B A - A G, | A - - - A' - - - A - - - - - - -"
R = dict(A="A G A A A G A A", B="A A G G A F E A", C="A A G A A A E A", W="A G G A F G A A")

bars = lambda s: [b.split() for b in s.replace("\n", "|").split("|")]
SECTIONS = [  # name, saz, whistle, groove, bass roots per half bar, intensity
    ("giris", None, None, "roll", None, .8), ("A", A, None, "full", "A", .95), ("B", B, None, "full", "B", 1),
    ("W", FILL, W1, "full", "W", .85), ("solo", None, None, "solo", None, 1), ("C", C, None, "stop", "C", 1),
    ("A", A, None, "full", "A", 1), ("W", FILL, W1, "full", "W", .9), ("W", FILL, W2, "party", "W", 1),
    ("B", B, None, "party", "B", 1), ("C", C, None, "stop", "C", 1), ("B", B, B, "party", "B", 1), ("son", END, None, "end", None, 1)]
NBARS = {"giris": 1, "son": 2, "solo": 8}

# Two 2/4 bars per string. D=düm T=tek k=ka(ghost) S=slap
GROOVE = {"light": ["D.TkD.TkD.TkD.Tk", "D.TkD.TkD.TkDkTT"],
          "full": ["D.TkDkTkD.TkDkTk", "D.TkDkTkD.TkDDT.", "DkTkD.TkDkTkD.Tk", "D.TkDkTkDkTTDTTT"],
          "stop": ["D..D..D.D.D.S.kk", "D.TkDkTkDkTkD.TT"],
          "solo": ["D.TkD.TkD.TkD.Tk", "DkTTDkTTDkTTSkTT", "D.STkTD.STkTDDS.", "TTDTTDTTDTTDTTSS",
                   "D...S...D.D.S...", "DTkDTkDTkDTkDTkT", "DDTkSSTkDDTkSSTk", "TkTkTkTkSSSSDDS."],
          "roll": ["D...D...TTTTTTTT"], "end": ["D.TkDkTkD.TkDkTT", "D...S...D......."]}
GROOVE["party"] = GROOVE["full"]
SOLO_ROLL = [16, 12, 16, 8, 4, 16, 12, 8]            # where each solo bar turns into a roll
KASIK = "x.xxx.xxx.xxx.xx"                           # the spoons play the plectrum's rhythm: tın-tırı tın-tırı

def notes(bar_list):
    """(start16, len16, token) with holds merged across bar lines."""
    out = []
    for i, tok in enumerate(t for b in bar_list for t in b):
        if tok == "-" and out and out[-1][2]: out[-1][1] += 1
        elif tok == ".": out.append([i, 1, None])
        elif tok != "-": out.append([i, 1, tok])
    return [n for n in out if n[2]]


def whistle(phrase, step, n, t0=0.0):
    """Continuous sine with glides, late vibrato, breath noise and tongued attacks."""
    f = np.zeros(n); amp = np.zeros(n); t = np.arange(n) / SR; end_prev = -1; last = None
    for s, l, tok in phrase:
        i, j = (min(n, max(0, int((warp(t0 + q * step) - warp(t0)) * SR))) for q in (s, s + l))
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
    tr = {k: np.zeros(n) for k in ("saz", "saz2", "dem", "darbuka", "davul", "kasik", "zil", "alkis", "bas", "islik")}

    def put(track, y, t, g=1.0):
        i = max(0, int(warp(t) * SR)); y = y[:max(0, n - i)]; tr[track][i:i + len(y)] += y * g

    swing = lambda k: step * (k + (.10 if k % 2 else 0))
    for start, nb, name, saz, w, gr, roots, inten in plan:
        t0 = start * 16 * step; J = lambda s=.005: rng.normal(0, s)
        if saz:
            ns = notes(bars(saz)); busy = name != "W"
            for q, (s, l, tok) in enumerate(ns):
                t = t0 + swing(s) + J(); st = semis(tok); dur = l * step
                v = inten * (1 if s % 4 == 0 else .74 if s % 2 == 0 else .6) * rng.uniform(.92, 1.06)
                nxt = ns[q + 1][2] if q + 1 < len(ns) else None
                if l >= 2 and busy and rng.random() < .3:          # grace note hammered into the main one
                    up = {"A": 2, "B": 3, "C": 5, "D": 7, "E": 8, "F": 10, "G": 12}[tok[0]] - DEG[tok[0]] + st
                    put("saz", saz_note(up, .045, v * .8), t); put("saz", saz_note(st, step - .04, v, True), t + .042, 1.35)
                    for r in range(1, l): put("saz", saz_note(st, step, v * rng.uniform(.55, .75)), t + r * step)
                elif busy or l > 1:                                 # tarama: the plectrum never stops on a held note
                    put("saz", saz_note(st, step, v, slide=2 if l >= 2 and rng.random() < .4 else 0), t)
                    for r in range(1, l):
                        g = v * (.62 + .1 * (r % 2 == 0)) * rng.uniform(.85, 1.1)
                        if l >= 3 and rng.random() < .55:              # çırpma: two 32nds
                            put("saz", saz_note(st, step / 2, g), t + r * step); put("saz", saz_note(st, step / 2, g * .8), t + (r + .5) * step)
                        else: put("saz", saz_note(st, step, g), t + r * step)
                    if l == 1 and rng.random() < .14: put("saz", saz_note(st, step / 2, v * .75, True), t + step / 2)
                else: put("saz", saz_note(st, dur, v), t)
                if busy: put("saz2", saz_note(st, dur * .9, v), t + rng.uniform(.004, .016))   # a second player, slightly late
                if busy and s % 4 in (0, 3):                       # open strings brushed with the tune
                    for o, d in enumerate((-12, -5, 0) if s % 8 == 0 else (-5, 0)):
                        put("dem", v * fade(BANK.pluck(KARAR * 2 ** (d / 12), .34, .5)), t + .004 * o)
        if name.startswith("giris"):                              # açış: rolling tremolo on the open strings
            tot = nb * 16; sub = tot * 2
            for r in range(sub):
                v = (.25 + .3 * r / sub) if name == "giris" else .55 + .4 * r / sub
                for o, d in enumerate((-12, -5, 0)): put("dem", v * fade(BANK.pluck(KARAR * 2 ** (d / 12), .3, .5)), t0 + r * step / 2 + .003 * o + J(.002), .9)
        if w:
            ph = notes(bars(w)); ln = min(n - int(t0 * SR), int((nb * 16 * step + .1) * SR))
            put("islik", whistle(ph, step, ln, t0), t0, .6 if gr == "party" else 1)
        hits = {"D": (dum, 1.0), "T": (tek, .75), "k": (ka, .34), "S": (slap, .85)}
        if gr != "none":
            for b in range(nb):
                pat = GROOVE[gr][b % len(GROOVE[gr])] if gr in ("roll", "end", "solo") else GROOVE[gr][rng.integers(len(GROOVE[gr]))]
                roll = {"solo": SOLO_ROLL[b % len(SOLO_ROLL)], "roll": 8, "end": 16}.get(gr, 12 if b == nb - 1 else 14 if rng.random() < .4 else 16)
                for k, c in enumerate(pat):
                    t = t0 + b * 16 * step + swing(k)
                    if k >= roll:                                   # 32nd finger roll swelling into the next bar
                        x = (k - roll) / (16 - roll)
                        for h in (0, .5): put("darbuka", (tek if (k + h * 2) % 2 == 0 else ka)(), t + h * step + J(.002), (.35 + .55 * x) * rng.uniform(.85, 1.1))
                        c = "."
                    elif c in ".k" and rng.random() < (.6 if gr == "solo" else .38): put("darbuka", ka(), t + step / 2 + J(.002), .24 * rng.uniform(.7, 1.3))
                    if c in hits:
                        fn, g = hits[c]; g *= (.65 + .35 * inten) * rng.uniform(.86, 1.08) * (1.12 if k % 8 == 0 else 1)
                        put("darbuka", fn(), t + J(.0022), g)
                    if gr in ("full", "party", "solo") and k % 4 == 0: put("davul", dry(davul(), 90), t, .8 if k % 8 == 0 else .6)
                    if gr in ("full", "party") and k % 2 == 0: put("zil", zil(), t + J(), .5 if k % 4 == 2 else .22)
                    if gr in ("light", "full", "party", "stop", "solo", "end") and (KASIK[k] == "x" or rng.random() < .25) and rng.random() > .06: put("kasik", kasik(), t + J(), .7 if k % 4 == 0 else .42)
                    if gr in ("party", "solo") and k % 4 == 2: put("alkis", clap(), t + J(.004), .8)
        if roots:
            for h, r in enumerate(R[roots].split()):
                f = KARAR / 4 * (2 if k in (2, 3) else 1) * 2 ** ((DEG[r] if DEG[r] < 8 else DEG[r] - 12) / 12)
                for k, l, g in ((0, 2, 1), (2, 1, .6), (3, 1, .5), (4, 2, .95), (6, 2, .7)):
                    y = string(f, l * step + .03, 1, 1.4, .1, .3); y = filt(y, "low", 700); y[-600:] *= np.linspace(1, 0, 600)
                    y[:60] *= np.linspace(0, 1, 60); put("bas", y, t0 + (h * 8 + k) * step, g * inten)
    return tr


MIX = {  # target active RMS in dB, pan, reverb send, delay send
    "saz": (-15.5, 0, .10, .10), "saz2": (-23, .55, .12, 0), "dem": (-25, -.5, .15, 0), "darbuka": (-16, -.05, .06, 0), "davul": (-16, 0, .03, 0),
    "kasik": (-23, -.4, .08, 0), "zil": (-31, .5, .08, 0), "alkis": (-24, .25, .2, 0), "bas": (-18, 0, 0, 0), "islik": (-21, .1, .25, .14)}


def mix(tr, bpm):
    for k in ("saz", "saz2"):                         # pick-up resonance, drive, phaser, small amp speaker
        x = filt(tr[k], "high", 170); x = x + 1.2 * filt(x, "band", [2300, 4300], 1) + .9 * filt(x, "band", [380, 900], 1)
        x /= np.sqrt((x[x != 0] ** 2).mean()); tr[k] = filt(phaser(np.tanh(1.1 * x), .35 if k == "saz" else .27), "low", 5600, 2)
    d = tr["darbuka"]; tr["darbuka"] = np.tanh(1.3 * (d + 2.4 * filt(d, "band", [2200, 9000], 1) - .25 * filt(d, "band", [120, 170], 1)))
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
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--vcsl", required=True, help="folder of the VCSL checkout"); ap.add_argument("--bpm", type=float, default=89); ap.add_argument("--stems", action="store_true")
    a = ap.parse_args(); o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
    BANK = Bank(a.vcsl)
    st = mix(render(a.bpm), a.bpm); m = sum(st.values())
    write(o / "ham.wav", m)
    if a.stems:
        for k, v in st.items(): write(o / f"kanal_{k}.wav", v)
    gain = -13.5 - 20 * np.log10(np.sqrt((m ** 2).mean()))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", o / "ham.wav", "-af",
        f"volume={gain:.2f}dB,acompressor=threshold=-15dB:ratio=1.8:attack=25:release=180,alimiter=limit=0.85:attack=4:release=60:level=false",
        "-ar", "44100", "-b:a", "256k", o / "ankara_havasi.mp3"], check=True)
