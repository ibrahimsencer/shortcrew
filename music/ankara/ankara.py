"""Ankara oyun havası: real bağlama and real darbuka. Original tune, free to use.

Usage: python ankara.py out_dir --vcsl PATH --turenst PATH [--bpm 89] [--stems]     (needs numpy, scipy, ffmpeg)
Everything heard is a recording. Bağlama: Turenst Sampler by Berkant, MIT (github.com/Bereo22/turenst-sampler-plugin),
"klasik" leads and "bozlak" doubles it an octave lower like a divan sazı. Darbuka, bass drum, claps, spoons and
tambourine: VCSL by Versilian Studios, CC0 (github.com/sgossner/VCSL).
No modelled instruments: the creator heard the modelled saz and whistle as a flute and as Arabic (Dec 2026).
Rhythm: straight 2/4, DÜM-tek DÜM-tek, never maksum (D T . T D . T .). Tempered minor, no quarter tones.
Notation: one token per 16th. A..G = scale degree, ' = octave up, "," = octave down, - = hold, . = rest.
"""
import argparse, subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
rng = np.random.default_rng(7)
KARAR = 220.0  # la
DEG = dict(A=0, B=2, C=3, D=5, E=7, F=8, G=10)


def warp(t):
    """Live tempo. Eight real Fidayda recordings repeat far more exactly than our first try, so the drift is tiny."""
    return t + .010 * np.sin(2 * np.pi * t / 19) + .004 * np.sin(2 * np.pi * t / 7.3 + 1)


def semis(tok):
    s = DEG[tok[0]] + 12 * tok.count("'") - 12 * tok.count(",")
    return s


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)


# ---------- instruments ----------
class Bank:
    """Recordings, trimmed to their attack and peak-normalised."""
    def __init__(self, root, turenst):
        self.root = Path(root); self.turn = 0
        g = lambda pat: [self.load(p) for p in sorted(self.root.glob(pat))]
        drums = "Membranophones/Struck Membranophones/"; idio = "Idiophones/Struck Idiophones/"
        self.hits = {"dum": g(drums + "Darbuka/Darbuka_1_hit_vl2*"), "tek": g(drums + "Darbuka/Darbuka_2_hit_vl2*"),
                     "tek_soft": g(drums + "Darbuka/Darbuka_2_hit_vl1*"), "ka": g(drums + "Darbuka/Darbuka_3_hit_vl2*"),
                     "davul": g(drums + "Bass Drum 1/*v5*"), "clap": g(idio + "Claps/Clap_rr*"),
                     "kasik": g(idio + "Woodblock/wood_click2*"), "zil": g(idio + "Tambourine 1/Tamb1_Hit_v2*")}
        self.saz = {k: sorted(((self.pitch(y), y / np.sqrt((y[:8000] ** 2).mean())) for y in (self.load(p, 2.6) for p in
                    sorted(Path(turenst).glob(f"sounds/baglama_sounds/baglama_{k}_*.wav")))), key=lambda v: v[0]) for k in ("klasik", "bozlak")}
        assert all(self.hits.values()) and all(self.saz.values()), f"recordings missing under {root} or {turenst}"

    @staticmethod
    def load(p, dur=1.2):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        y = np.frombuffer(raw, np.float32).astype(float); i = max(0, int(np.argmax(np.abs(y) > .08 * np.abs(y).max())) - 40)
        y = y[i:i + int(dur * SR)].copy(); y[-400:] *= np.linspace(1, 0, 400); y[:30] *= np.linspace(0, 1, 30)
        return y / np.abs(y).max()

    @staticmethod
    def pitch(y):
        """Fundamental by autocorrelation; the file names of some bozlak notes are an octave off."""
        ac = np.fft.irfft(np.abs(np.fft.rfft(y[1500:31500], 1 << 17)) ** 2)[:2000]; lo = SR // 1000
        k = lo + int(np.argmax(ac[lo:SR // 90])); return SR / (k + .5 * (ac[k - 1] - ac[k + 1]) / (ac[k - 1] - 2 * ac[k] + ac[k + 1]))

    def hit(self, kind, speed=1.0):
        self.turn += 1; y = self.hits[kind][self.turn % len(self.hits[kind])]
        speed *= 1 + rng.normal(0, .006)
        return np.interp(np.arange(0, len(y) - 1, speed), np.arange(len(y)), y)

    def pluck(self, kind, f, dur, skip=0.0, slide=0.0):
        """A recorded note at pitch f. Takes one of the nearest frets at random, so repeated strokes differ; slide = semitones."""
        near = sorted(self.saz[kind], key=lambda v: abs(np.log2(v[0] / f)))[:3]
        near = [v for v in near if abs(np.log2(v[0] / f)) < 1.6 / 12] or near[:1]
        fs, y = near[rng.integers(len(near))]; t = np.arange(int(dur * SR)) / SR
        speed = f / fs * 2 ** ((-slide * np.exp(-t / .025) + rng.normal(0, .02)) / 12)
        return np.interp(np.cumsum(speed) + skip * SR, np.arange(len(y)), y, right=0)


BANK = None


def course(strokes, kind, n, octave=0, late=0.0):
    """One pair of strings: every new stroke cuts the one before, as a finger on a fret does.
    strokes: (time, semitone, velocity, how, slide) with how = "p" picked down, "u" picked up, "h" hammered."""
    out = np.zeros(n); strokes = sorted(strokes)
    for q, (t, st, v, how, slide) in enumerate(strokes):
        t0 = warp(t) + late + (abs(rng.normal(0, .004)) if late else 0)
        end = warp(strokes[q + 1][0]) + late if q + 1 < len(strokes) else t0 + 2.2
        dur = min(2.2, max(.03, end - t0)) + .018
        y = BANK.pluck(kind, KARAR * 2 ** (st / 12 + octave), dur, .03 if how == "h" else 0, slide)
        y = filt(y, "low", min(15000, (2600 if how == "h" else 4200) + 9000 * v), 1)
        if how == "u": y = y - .35 * filt(y, "low", 260, 1)      # the up-stroke is thinner
        k = 130 if how == "h" else 20; y[:k] *= np.linspace(0, 1, k); r = int(.016 * SR); y[-r:] *= np.linspace(1, 0, r)
        i = max(0, int(t0 * SR)); y = y[:max(0, n - i)]; out[i:i + len(y)] += y * v * (.8 if how == "h" else 1)
    return out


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
ACIS = """E - - - - - - - G - E - D - E - | D - - - - - C - D - C - B - G, - | A - - - - - - - A - - - A A A A"""
A = """E - E E G E E D E - E E G E D - | D - D D F D D C D - D D E D C -
C - C C E C C B C - C C D C B - | B C D C B A G, B A - A A A - A A"""
A2 = """E E E E G E D E E E E E G E D C | D D D D F D C D D D D D E D C B
C C C C E C B C C C D C B A G, B | A - A A C - B A G, - A A A - A -"""
B = """A' - A' A' A' - G A' G E G A' G - E - | G - G G G - E G E D E G E - D -
E - E E G E D E D C D E D - C - | C D E D C B A B A - A A A - A A"""
C = """A - A A . . . . C - D - E - - - | G E G E D E D C D - E - . . . .
A - A A . . . . C - D - E - - - | G G E E D D C C B B A A A - - -"""
D = """A C D E D C A - C D E G E D C - | D E G A' G E D - E - E E E - E -
A' G E G E D E D C D C B C B A G, | A - E - D C B C A - A A A - A A"""
RIFF = """A - A A A - G, B A - - - - - - - | . . . . . . . . . . . . . . . ."""
END = "A' G E G E D E D C D C B C B A G, | A - - - A - - - A - - - - - - -"
R = dict(A="A A D D C C G, A", B="A A G, G, C C G, A", C="A A D D A A E, A", D="A C D E, C G, A A")

bars = lambda s: [b.split() for b in s.replace("\n", "|").split("|")]
SECTIONS = [  # name, saz, groove, bass roots per half bar, intensity
    ("acis", ACIS, "acis", None, .8), ("A", A, "full", "A", .95), ("A", A2, "full", "A", 1), ("B", B, "party", "B", 1),
    ("solo", RIFF, "solo", None, 1), ("C", C, "stop", "C", 1), ("A", A, "full", "A", .95), ("D", D, "full", "D", 1),
    ("B", B, "party", "B", 1), ("C", C, "stop", "C", 1), ("A", A2, "party", "A", 1), ("B", B, "party", "B", 1), ("son", END, "end", None, 1)]
NBARS = {"acis": 3, "son": 2, "solo": 8}

# Two 2/4 bars per string. D=düm T=tek k=ka(ghost) S=slap
GROOVE = {"light": ["D.TkD.TkD.TkD.Tk", "D.TkD.TkD.TkDkTT"],
          "full": ["D.TkDkTkD.TkDkTk", "D.TkDkTkD.TkDDT.", "DkTkD.TkDkTkD.Tk", "D.TkDkTkDkTTDTTT"],
          "stop": ["D..D..D.D.D.S.kk", "D.TkDkTkDkTkD.TT"],
          "solo": ["D.TkD.TkD.TkD.Tk", "DkTTDkTTDkTTSkTT", "D.STkTD.STkTDDS.", "TTDTTDTTDTTDTTSS",
                   "D...S...D.D.S...", "DTkDTkDTkDTkDTkT", "DDTkSSTkDDTkSSTk", "TkTkTkTkSSSSDDS."],
          "acis": ["." * 16, "." * 16, "D...D...TTTTTTTT"], "end": ["D.TkDkTkD.TkDkTT", "D...S...D......."]}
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


def reverb(x, t60, seed, pre=.012, hf=5200):
    r = np.random.default_rng(seed); n = int(t60 * SR); out = []
    for c in range(2):
        ir = r.normal(size=n) * 10 ** (-3 * np.arange(n) / n); ir = filt(filt(ir, "low", hf, 1), "high", 220, 1)
        ir = np.concatenate([np.zeros(int(pre * SR)), ir]); ir /= np.sqrt((ir ** 2).sum())
        out.append(fftconvolve(x[c] if x.ndim > 1 else x, ir)[:x.shape[-1]])
    return np.array(out)


def render(bpm, sections=None, nbars=None, up=None, drones=(-5, 0)):
    """sections as in SECTIONS; the saz part may also be a list of (start16, len16, semitone, grace or None)."""
    sections, nbars = sections or SECTIONS, nbars or NBARS
    step = 60 / bpm / 4
    plan = []; pos = 0
    for name, saz, gr, roots, inten in sections:
        nb = nbars.get(name, 4); plan.append((pos, nb, name, saz, gr, roots, inten)); pos += nb
    n = int((pos * 16 * step + 2.5) * SR)
    tr = {k: np.zeros(n) for k in ("darbuka", "davul", "kasik", "zil", "alkis")}
    lead, drone, low, bass = [], [], [], []                # strokes per pair of strings

    def put(track, y, t, g=1.0):
        i = max(0, int(warp(t) * SR)); y = y[:max(0, n - i)]; tr[track][i:i + len(y)] += y * g

    swing = lambda k: step * (k + (.10 if k % 1 == 0 and k % 2 else 0))
    for start, nb, name, saz, gr, roots, inten in plan:
        t0 = start * 16 * step; J = lambda s=.003: rng.normal(0, s)
        if saz:
            own = isinstance(saz, str); up = up or {0: 2, 2: 3, 3: 5, 5: 7, 7: 10, 8: 10, 10: 12}
            score = [(s, l, semis(tok), None) for s, l, tok in notes(bars(saz) * (4 if name == "solo" else 1))] if own else saz
            for s, l, st, grace in score:
                t = t0 + swing(s) + J(.0025); free = name in ("acis", "son") and l >= 4
                v = inten * (1 if s % 4 == 0 else .72 if s % 2 == 0 else .6) * rng.uniform(.9, 1.08)
                lead.append((t, st, v, "p" if s % 2 == 0 or s % 1 else "u", 2 if l >= 2 and rng.random() < .3 else 0)); low.append((t, st, v, "p", 0))
                if grace is not None: lead.append((t - .045, grace, v * .8, "p", 0))       # written grace note
                elif l >= 2 and not free and rng.random() < .35:       # çarpma: flick to the next fret and back
                    d = up[st % 12] - st % 12; lead += [(t + .055, st + d, v * .8, "h", 0), (t + .105, st, v * .85, "h", 0)]
                for r in range(1, int(l)):                               # tarama: the plectrum keeps going on held notes
                    if free and r < 2: continue
                    g = v * (.5 + .4 * r / l if free else .62) * rng.uniform(.85, 1.12); tt = t0 + swing(s + r) + J(.003)
                    lead.append((tt, st, g, "u" if (s + r) % 2 else "p", 0))
                    if free or rng.random() < .5: lead.append((tt + step / 2, st, g * .8, "u", 0))
                    if r % 2 == 0: low.append((tt, st, g, "p", 0))
                if l == 1 and s % 2 and rng.random() < .12: lead.append((t + step / 2, st, v * .7, "u", 0))
                if s % 4 == 0 or l >= 2:                            # the down-stroke brushes the open strings on its way
                    for o, d in enumerate(drones): drone.append((o, t - .009 + .005 * o, d, v * rng.uniform(.7, 1), "p", 0))
        hits = {"D": (dum, 1.0), "T": (tek, .75), "k": (ka, .34), "S": (slap, .85)}
        if gr != "none":
            for b in range(nb):
                pat = GROOVE[gr][b % len(GROOVE[gr])] if gr in ("acis", "end", "solo") else GROOVE[gr][b % 2 if b % 4 != 3 else rng.integers(len(GROOVE[gr]))]
                roll = {"solo": SOLO_ROLL[b % len(SOLO_ROLL)], "acis": 8 if b == nb - 1 else 16, "end": 16}.get(gr, 12 if b == nb - 1 else 14 if b % 4 == 3 else 16)
                for k, c in enumerate(pat):
                    t = t0 + b * 16 * step + swing(k)
                    if k >= roll:                                   # 32nd finger roll swelling into the next bar
                        x = (k - roll) / (16 - roll)
                        for h in (0, .5): put("darbuka", (tek if (k + h * 2) % 2 == 0 else ka)(), t + h * step + J(.002), (.35 + .55 * x) * rng.uniform(.85, 1.1))
                        c = "."
                    elif gr != "acis" and c in ".k" and rng.random() < (.6 if gr == "solo" else .2): put("darbuka", ka(), t + step / 2 + J(.002), .24 * rng.uniform(.7, 1.3))
                    if c in hits:
                        fn, g = hits[c]; g *= (.65 + .35 * inten) * rng.uniform(.86, 1.08) * (1.12 if k % 8 == 0 else 1)
                        put("darbuka", fn(), t + J(.0022), g)
                    if gr in ("full", "party", "solo") and k % 4 == 0: put("davul", dry(davul(), 90), t, .8 if k % 8 == 0 else .6)
                    if gr in ("full", "party") and k % 2 == 0: put("zil", zil(), t + J(), .5 if k % 4 == 2 else .22)
                    if gr in ("light", "full", "party", "stop", "solo", "end") and (KASIK[k] == "x" or rng.random() < .25) and rng.random() > .06: put("kasik", kasik(), t + J(), .7 if k % 4 == 0 else .42)
                    if gr in ("party", "solo") and k % 4 == 2: put("alkis", clap(), t + J(.004), .8)
        if roots:
            for h, r in enumerate(R[roots].split() if isinstance(roots, str) else roots):
                for k, g in ((0, 1), (3, .5), (4, .9), (6, .7)): bass.append((t0 + (h * 8 + k) * step, semis(r) if isinstance(r, str) else r, g * inten, "p", 0))
    tr["saz"] = course(lead, "klasik", n); tr["divan"] = course(low, "bozlak", n, -1, .006); tr["bas"] = filt(course(bass, "bozlak", n, -1), "low", 420)
    tr["dem"] = sum(course([d[1:] for d in drone if d[0] == o], "klasik", n) for o in range(len(drones)))
    return tr


MIX = {  # target active RMS in dB, pan, reverb send, delay send
    "saz": (-13.5, 0, .10, .06), "divan": (-20, .35, .08, 0), "dem": (-23, -.35, .10, 0), "darbuka": (-16, -.05, .06, 0), "davul": (-17, 0, .03, 0),
    "kasik": (-23, -.4, .08, 0), "zil": (-31, .5, .08, 0), "alkis": (-24, .25, .2, 0), "bas": (-20, 0, 0, 0)}


def mix(tr, bpm):
    for k in ("saz", "divan", "dem"):                 # close microphone and a touch of amplifier, nothing that hides the bağlama
        x = filt(tr[k], "high", 110); x = x + .4 * filt(x, "high", 2200, 1) - .3 * filt(x, "band", [220, 420], 1)
        x /= np.sqrt((x[x != 0] ** 2).mean()); tr[k] = np.tanh(.25 * x) / .25
    d = tr["darbuka"]; tr["darbuka"] = np.tanh(1.3 * (d + 2.4 * filt(d, "band", [2200, 9000], 1) - .25 * filt(d, "band", [120, 170], 1)))
    out = {}
    for k, x in tr.items():
        db, pan, rv, dl = MIX[k]; c = np.cumsum(x ** 2)[::441]; win = (c[10:] - c[:-10]) / 4410
        act = win[win > win.max() * .02].mean(); x = x * 10 ** (db / 20) / np.sqrt(act)
        a = (pan + 1) * np.pi / 4; st = np.array([x * np.cos(a), x * np.sin(a)]) * np.sqrt(2)
        if dl:
            for r in range(1, 4):
                o = int(r * .75 * 60 / bpm * SR); e = np.zeros_like(st); e[r % 2, o:] = filt(x, "low", 3200, 1)[:-o] * dl * .55 ** (r - 1) * 1.4; st = st + e
        if rv: st = st + reverb(st, .8, 3, .01) * rv * 1.6
        out[k] = st
    return out


# Towards the median spectrum of eight commercial Fidayda previews by bağlama players (Dec 2026): less boom, more string.
TONE = "equalizer=f=175:t=o:w=1:g=-4.5,equalizer=f=900:t=o:w=1.1:g=4.5,equalizer=f=2800:t=o:w=1:g=3.5,treble=g=3:f=7500"


def write(path, y):
    wavfile.write(path, SR, y.T.astype(np.float32))


def finish(tracks, bpm, o, name, stems=False):
    """Mix, master, write name.mp3 (and one file per instrument)."""
    st = mix(tracks, bpm); m = sum(st.values())
    write(o / "ham.wav", m)
    if stems:
        for k, v in st.items(): write(o / f"kanal_{k}.wav", v)
    gain = -13.5 - 20 * np.log10(np.sqrt((m ** 2).mean()))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", o / "ham.wav", "-af",
        f"{TONE},volume={gain:.2f}dB,acompressor=threshold=-15dB:ratio=1.8:attack=25:release=180,alimiter=limit=0.85:attack=4:release=60:level=false",
        "-ar", "44100", "-b:a", "256k", o / f"{name}.mp3"], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--vcsl", required=True, help="folder of the VCSL checkout"); ap.add_argument("--turenst", required=True, help="folder of the Turenst Sampler checkout"); ap.add_argument("--bpm", type=float, default=89); ap.add_argument("--stems", action="store_true")
    a = ap.parse_args(); o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
    BANK = Bank(a.vcsl, a.turenst)
    finish(render(a.bpm), a.bpm, o, "ankara_havasi", a.stems)
