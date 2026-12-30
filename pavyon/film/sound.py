"""The film's sound: voices, room tones, effects made from numpy, and music.

python sound.py VOICE_DIR SAZ_DIR OUT.wav   (SAZ_DIR has v8.mp3 and darb.mp3 from music/ankara's eslik.py, see README)
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve

SR = 48000; HERE = Path(__file__).parent; V, SAZ, OUT = map(Path, sys.argv[1:4]); T = json.loads((HERE / "timeline.json").read_text()); rng = np.random.default_rng(4)
N = int((T["dur"] + .2) * SR); bus = {k: np.zeros((N, 2)) for k in ("voice", "fx", "music", "room")}
S = {s["id"]: s for s in T["scenes"]}; L = {l["id"]: (s["start"] + l["start"], l["dur"]) for s in T["scenes"] for l in s["lines"]}; end = lambda k: sum(L[k])
db = lambda x: 10 ** (x / 20); tt = lambda d: np.arange(int(d * SR)) / SR; noise = lambda d: rng.standard_normal(int(d * SR)); filt = lambda x, kind, f, o=2: sosfilt(butter(o, f, kind, fs=SR, output="sos"), x, axis=0)
def load(p, a=0, d=None): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), *(["-t", str(d)] if d else []), "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
def fade(x, i=.01, o=.05): x = x.copy(); a, b = int(i * SR), int(o * SR); x[:a] = (x[:a].T * np.linspace(0, 1, a)).T; x[len(x) - b:] = (x[len(x) - b:].T * np.linspace(1, 0, b) ** 1.5).T; return x
def put(b, x, t, g=0, pan=0):
    if x.ndim == 1: x = np.stack([x * min(1, 1 - pan), x * min(1, 1 + pan)], 1)
    i = int(t * SR); x = x[max(0, -i):]; i = max(0, i); x = x[:N - i]; bus[b][i:i + len(x)] += x * db(g)
def hall(x, d=1.1, wet=.25): ir = np.stack([noise(d), noise(d)], 1) * np.exp(-tt(d) * 5.5 / d)[:, None]; ir = filt(filt(ir, "low", 4200), "high", 250); ir /= np.sqrt((ir ** 2).sum(0)); x = x if x.ndim == 2 else np.stack([x, x], 1); return np.pad(x, ((0, len(ir)), (0, 0))) + wet * np.stack([fftconvolve(np.pad(x[:, c], (0, 1)), ir[:, c]) for c in (0, 1)], 1)

# ---- effects
hit = lambda f, tau, d=.6: np.sin(2 * np.pi * f * tt(d)) * np.exp(-tt(d) / tau)
pop = lambda f=420: np.sin(2 * np.pi * np.cumsum(f * (1 + 1.6 * np.exp(-tt(.12) * 60))) / SR) * np.exp(-tt(.12) * 34)
click = lambda f=2600, tau=.006: filt(noise(.06), "band", [f * .6, min(f * 1.5, 20000)]) * np.exp(-tt(.06) / tau) * 1.6
beep = lambda f, d: fade(.5 * np.sin(2 * np.pi * f * tt(d)) + .12 * np.sin(6 * np.pi * f * tt(d)), .004, .02)
whoosh = lambda d=.45, lo=400, hi=2600: filt(noise(d), "band", [lo, hi]) * np.sin(np.pi * tt(d) / d) ** 2
def paper(d, rate=34):                                              # a receipt printer: ratchet, motor and the hiss of the paper
    x = .10 * filt(noise(d), "band", [1500, 6500]); t = 0
    while t < d - .05: c = click(1700 + 500 * rng.random(), .005) * (.5 + .3 * rng.random()); i = int(t * SR); c = c[:len(x) - i]; x[i:i + len(c)] += c; t += 1 / rate
    return fade(x + .05 * np.sign(np.sin(2 * np.pi * 96 * tt(d)))[:len(x)] * .5, .02, .08)
def shimmer(d): x = np.zeros(int((d + .4) * SR)); [x.__setitem__(slice(i, i + len(c)), x[i:i + len(c)] + c) for i, c in ((int(d * k / 260 * SR), hit(3800 + 5200 * rng.random(), .03, .15) * (.04 + .10 * rng.random())) for k in range(260))]; return x
chord = lambda fs, tau=1.2, d=3: sum(hit(f, tau, d) + .35 * hit(2 * f, tau * .5, d) + .12 * hit(3 * f, tau * .3, d) for f in fs) / len(fs)
crunch = lambda: sum(np.pad(filt(noise(.05), "band", [900, 5200]) * np.exp(-tt(.05) * 60), (1920 * k, 14400 - 1920 * k)) for k in range(4))
clap = lambda: filt(noise(.09), "band", [900, 3400]) * np.exp(-tt(.09) * 55)
def crowd(d): x = np.zeros((int(d * SR) + SR, 2)); [(lambda i, c, p: x.__setitem__(slice(i, i + len(c)), x[i:i + len(c)] + np.stack([c * (1 - p), c * p], 1)))(int(rng.random() * d * SR), clap() * (.3 + .7 * rng.random()), rng.random()) for _ in range(int(d * 75))]; return fade(x, .15, .9)

# ---- voices
for k, (t, d) in L.items():
    a, sr = sf.read(V / "pick" / f"{k}.wav"); x = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a); x = filt(x, "high", 85 if k[0] != "r" else 60); x = x + .35 * filt(x, "high", 3000, 1)
    if k[0] == "a": x = np.tanh(filt(filt(x, "high", 260), "low", 5200) * 4) / 3.6; x = hall(x, 1.5, .5); put("voice", np.pad(x, ((int(.19 * SR), 0), (0, 0))) * .28, t); g = 1
    elif k[0] == "v": x = hall(x, .5, .06); g = 1
    else: x = hall(x, .35 if k[0] != "r" else .8, .10); g = 1 if k != "k4" else -2
    put("voice", x, t, g)

# ---- rooms and effects, scene by scene
at = lambda s, t=0: S[s]["start"] + t
hum = lambda d, f=50: (sum(np.sin(2 * np.pi * f * k * tt(d) + k) / k ** 1.3 for k in (1, 2, 3, 4, 6)) * .03 + .02 * filt(noise(d), "low", 400))
for s in ("roportaj", "final"): put("room", fade(filt(noise(S[s]["dur"]), "low", 500), .1, .1), at(s), -31); put("room", fade(hum(S[s]["dur"], 100), .1, .1), at(s), -20)
c = at("canlandirma"); cut = L["k2"][0] - .25; d = S["canlandirma"]["dur"]
put("fx", whoosh(), c + .35, -16); put("fx", hit(150, .05), c + .8, -9); put("fx", paper(cut - c - 1.2, 24), c + 1.15, -23); put("fx", paper(c + d - cut, 46), cut, -20)
put("room", fade(filt(noise(d), "band", [300, 5000]) * .5, .05, .05), c, -36)
for _ in range(int(d * 6)): put("fx", click(3500, .0015), c + rng.random() * d, -26 - 8 * rng.random())                                  # old film crackle
k = at("kart"); wave = next(b for a, b in S["kart"]["lines"][0]["words"] if a.lower().replace("ü", "u").startswith("turk")) if any(a.lower().replace("ü", "u").startswith("turk") for a, _ in S["kart"]["lines"][0]["words"]) else 3
put("fx", shimmer(1.9), k + wave + .1, -7); put("fx", whoosh(1.4, 300, 1800), k + wave + 1.0, -17); put("fx", chord([220, 277.2, 329.6, 440]), k + wave + 2.6, -11)
p = at("puan"); b, cc = L["v4"][0] - .25, L["v5"][0] - .25
for i in range(22): put("fx", click(1900 + 40 * i, .004), p + .3 + 1.35 * (i / 22) ** .8, -20)
put("fx", pop(300), p + 2.0, -5); put("fx", hit(170, .06), p + 2.0, -10); put("fx", chord([523, 659], .5, 1), p + 2.05, -17)
for i in range(30): put("fx", pop(500 + 700 * rng.random()), b + .12 + i * .013, -22)
put("fx", whoosh(.4), b + .35, -16); put("fx", chord([587, 740], .5, 1), b + .75, -17)
e = at("puan") + S["puan"]["dur"] - cc; put("fx", fade(filt(noise(e), "low", 180) * 1.3 + .1 * np.sin(2 * np.pi * 62 * tt(e)) * (1 + .3 * np.sin(2 * np.pi * 11 * tt(e))), .4, .15), cc, -17)
for f in (392, 523): put("fx", beep(f, .28), cc + e - 1.15, -24)                                                                            # the bus sounds its horn
w = end("v6"); put("fx", whoosh(.5), at("saat", .6), -19); put("fx", beep(1870, .11), w + .1, -13); put("fx", beep(1870, .11), w + .27, -13); put("fx", whoosh(.4), w + .95, -16); put("fx", click(3200, .008), w + 1.45, -6); put("fx", click(2200, .012), w + 1.58, -6); put("fx", whoosh(.5), w + 1.65, -14); put("fx", beep(700, .22), w + 2.2, -16)
put("fx", crowd(1.5), end("a1") - .1, -19)
for i in (0, 1): put("fx", hit(120, .05), L["a2"][0] + 1.5 + .2 * i, -5); put("fx", click(1500, .02), L["a2"][0] + 1.5 + .2 * i, -9)
r = at("riza"); put("room", fade(filt(noise(S["riza"]["dur"]), "low", 260), .2, .2), r, -24); put("fx", hit(52, .35, 1.6), L["v8"][0] + 2.3, -4); put("fx", hit(48, .5, 2), end("k5") + .35, -6)
inside = filt(load(SAZ / "v8.mp3", 26.43, S["riza"]["dur"]), "low", 210, 4); put("music", fade(inside, .3, .5), r, -10)                       # the same tune through the wall
ap = at("uygulama"); ae = end("v11"); ac = ae + 5                                                                               # three messages, then a knock
for i in range(3): put("fx", beep(1318, .09), ae + .4 + 1.6 * i, -13); put("fx", beep(1760, .16), ae + .5 + 1.6 * i, -13); put("fx", filt(np.sign(np.sin(2 * np.pi * 155 * tt(.28))), "low", 500) * .2, ae + .4 + 1.6 * i, -12)
nt = ap + S["uygulama"]["dur"] - ac; put("room", fade(filt(noise(nt), "low", 300), .02, .1), ac, -25); put("room", fade(np.sin(2 * np.pi * 4300 * tt(nt)) * (np.sin(2 * np.pi * 21 * tt(nt)) > 0) * (np.sin(2 * np.pi * .9 * tt(nt)) > .2) * .02, .02, .1), ac, -8)
for i in range(3): put("fx", hall(hit(105, .05) + np.pad(click(800, .015), (0, len(tt(.6)) - len(tt(.06)))), .4, .2), ac + .75 + .28 * i, -2)
q = at("ekstre"); put("fx", whoosh(.6), q + .5, -15)
for i in range(8): put("fx", click(1400, .010), L["v9"][0] + 1.7 + .16 * i, -9); put("fx", hit(190, .03, .2), L["v9"][0] + 1.7 + .16 * i, -15)
put("fx", hit(110, .07), end("v9") - .8, -5)
m = at("mutfak"); md = S["mutfak"]["dur"]; put("room", fade(hum(md), .02, .1), m, -9)
for i in range(int(md)): put("fx", click(2300 if i % 2 else 1900, .004), m + .5 + i, -23)
f = at("final"); fe = end("k8"); put("fx", pop(700), L["k8"][0] + 2.3, -9); [put("fx", crunch(), fe + 1.45 + .37 * i, -13) for i in range(4)]
put("fx", hit(110, .07), at("paket") + next((b for a, b in S["paket"]["lines"][0]["words"] if a.lower().startswith("batt")), 2.2) + .75, -6)
a = at("ara"); put("room", fade(filt(noise(3.9), "low", 240), .05, .3), a, -27); put("fx", paper(1.8, 40), a + .5, -19); put("fx", hit(95, .09), a + 2.35, -7)

# ---- music
def bed(name, t, d, g, start=0, o=.5): put("music", fade(load(HERE.parent.parent / "music" / f"{name}.m4a", start, d), .25, o), t, g)
bed("dark_violin", c, d, -8, 2, .25); bed("playful_classical", at("kart"), at("sahne") - at("kart"), -8, 0, .3); bed("playful_classical", ap, ac - ap, -8, 8, .02); bed("playful_classical", at("ekstre"), S["ekstre"]["dur"], -8, 16, .06)
t0 = at("sahne"); stop = L["k4"][0] - .35; intro = load(SAZ / "darb.mp3", .05, stop - t0); put("music", fade(intro, .02, .03), t0, -11); put("music", fade(load(SAZ / "v8.mp3", 15.56, 9.95), .004, .5), end("a2") + .55, -1.5)   # he plays from a phrase start
bed("sparse_piano", at("final"), S["final"]["dur"], -11, 0, .6); pk = at("paket"); put("music", fade(load(SAZ / "v8.mp3", 35.18, S["paket"]["dur"] + .1), .02, .5), pk, -14)
fin = load(SAZ / "darb.mp3", 15.56 + 8 * 1.0889, 1.2); put("music", fade(fin, .002, .3), a + 2.35, -5)

voice = bus["voice"]; env = np.sqrt(sosfiltfilt(butter(1, 3, fs=SR, output="sos"), (voice ** 2).mean(1)).clip(0)); duck = 1 - .55 * np.clip(env / .03, 0, 1); mix = voice * 1.5 + bus["fx"] * .62 + bus["room"] + bus["music"] * duck[:, None]
tmp = OUT.with_suffix(".raw.wav"); sf.write(tmp, mix / max(1, np.abs(mix).max()), SR, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=160,loudnorm=I=-14.5:TP=-1.5:LRA=11,aresample=48000", "-ar", "48000", OUT], check=True); tmp.unlink()
for k in S: x = mix[int(S[k]["start"] * SR):int((S[k]["start"] + S[k]["dur"]) * SR)]; print(f"{k:12} {20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9):6.1f} dB  music {20 * np.log10(np.sqrt((bus['music'][int(S[k]['start'] * SR):int((S[k]['start'] + S[k]['dur']) * SR)] ** 2).mean()) + 1e-9):6.1f}")
