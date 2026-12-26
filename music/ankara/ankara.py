"""Ankara oyun havası: saz, darbuka and whistle. Original tune, free to use.

Usage: python ankara.py out_dir --vcsl PATH [--bpm 116] [--stems]     (needs numpy, scipy, ffmpeg)
Recordings: VCSL by Versilian Studios, CC0 (github.com/sgossner/VCSL). Darbuka, bass drum, claps, woodblock and
tambourine are real; the saz is a real strumstick (long neck, steel strings) bent to bağlama frets, with a thin
modelled string on top for the plectrum's edge. The whistle and the bass are modelled.
Notation: one token per 16th. A..G = scale degree, ' = octave up, "," = octave down, - = hold, . = rest.
"""
import argparse, re, subprocess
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


def saz_note(st, dur, vel, hammer=False):
    """One course: two unison strings a few cents apart plus the octave string underneath."""
    f = KARAR * 2 ** (st / 12); ring = dur + .05; sk = .012 if hammer else 0
    y = BANK.pluck(f * 2 ** (2 / 1200), ring, vel, sk) + .7 * BANK.pluck(f * 2 ** (-3 / 1200), ring, vel, sk + .001, 1)
    if f / 2 > 135: y += .4 * BANK.pluck(f / 2, ring, vel, sk)
    edge = string(f, ring, 1, 1.5, .75, hammer=hammer); y += 1.1 * filt(edge, "high", 1500)[:len(y)]
    if not hammer:                                 # tezene click on the strings and the wooden top
        k = int(.011 * SR); y[:k] += .8 * filt(rng.normal(size=k), "high", 2300) * np.exp(-np.arange(k) / (.002 * SR))
    r = int(.045 * SR); y[-r:] *= np.linspace(1, 0, r) ** 2; n = 90 if hammer else 25; y[:n] *= np.linspace(0, 1, n)
    return y * vel * (.75 if hammer else 1)


def fade(y, k=2500):
    y[-k:] *= np.linspace(1, 0, k); return y


def dum(): return BANK.hit("dum", .94)
def tek(): return BANK.hit("tek", 1.04)
def ka(): return BANK.hit("ka", 1.1)
def slap(): return BANK.hit("tek", 1.22)
def davul(): return BANK.hit("davul")
def kasik(): return BANK.hit("kasik", rng.choice([1.0, 1.07]))
def zil(): return BANK.hit("zil", 1.1)
def clap(): return BANK.hit("clap")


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
                        put("dem", v * fade(BANK.pluck(KARAR * 2 ** (d / 12), .34, .5)), t + .004 * o)
        if name.startswith("giris"):                              # açış: rolling tremolo on the open strings
            tot = nb * 16; sub = tot * 2
            for r in range(sub):
                v = (.25 + .3 * r / sub) if name == "giris" else .55 + .4 * r / sub
                for o, d in enumerate((-12, -5, 0)): put("dem", v * fade(BANK.pluck(KARAR * 2 ** (d / 12), .3, .5)), t0 + r * step / 2 + .003 * o + J(.002), .9)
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
    "saz": (-17.5, -.08, .16, .14), "dem": (-26, .3, .2, 0), "darbuka": (-15.5, .06, .12, 0), "davul": (-15.5, 0, .04, 0),
    "kasik": (-29, -.45, .15, 0), "zil": (-32, .5, .1, 0), "alkis": (-27, .25, .3, 0), "bas": (-20.5, 0, 0, 0), "islik": (-20.5, .1, .34, .16)}


def mix(tr, bpm):
    # electro-bağlama: body and pick-up colour, then gentle drive
    s = tr["saz"]; s = filt(s, "high", 130); s = s + .6 * filt(s, "band", [330, 620], 1) + 2.2 * filt(s, "band", [2000, 5200], 1) + 1.2 * filt(s, "high", 5200, 1)
    s /= np.sqrt((s[s != 0] ** 2).mean()); tr["saz"] = filt(np.tanh(.75 * s), "low", 9500, 1)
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
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--vcsl", required=True, help="folder of the VCSL checkout"); ap.add_argument("--bpm", type=float, default=116); ap.add_argument("--stems", action="store_true")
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
