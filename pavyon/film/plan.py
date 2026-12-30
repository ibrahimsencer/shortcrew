"""Picks the best take of every line, trims it, and lays the film out in time.

python plan.py VOICE_DIR   (takes/ID_SEED.wav in it; needs faster-whisper, numpy, soundfile, scipy) -> timeline.json and VOICE_DIR/pick/ID.wav
"""
import difflib, json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from faster_whisper import WhisperModel

V = Path(sys.argv[1]); HERE = Path(__file__).parent; (V / "pick").mkdir(exist_ok=True); FPS = 30
WHO = dict(k="kemal", v="banka", a="anons", r="riza", n="nermin")
SPOKEN = {l.split("|")[0]: l.rstrip("\n").split("|", 6)[6] for l in (HERE / "lines.txt").read_text().splitlines() if l.strip()}
SHOWN = {"Pavyon Kart": "Pavyon Card", "nalbur yazar": "“nalbur” yazar"}
FORCE = json.loads((HERE / "force.json").read_text()) if (HERE / "force.json").exists() else {}
# scene: lead-in, [(line, gap before it)], time left after the last line
FILM = [("roportaj", .5, [("k1", 0)], .6), ("canlandirma", 1.3, [("v1", 0), ("k2", 1.0), ("k3", .9)], 1.9), ("kart", .7, [("v2", 0)], 1.4), ("puan", .3, [("v3", 0), ("v4", 1.0), ("v5", 1.0)], 2.0),
        ("saat", .6, [("v6", 0)], 2.9), ("sahne", .5, [("v7", 0), ("a1", .6), ("k4", .8), ("a2", .7)], .55 + 9.8), ("riza", .5, [("v8", 0), ("r1", 1.1), ("k5", .8), ("k6", 2.4)], 1.1),
        ("uygulama", .5, [("v11", 0)], 8.6), ("ekstre", .5, [("v9", 0)], .6), ("mutfak", 1.9, [("n1", 0), ("k7", .8), ("n2", 1.4)], 4.3), ("final", .7, [("k8", 0)], 3.7), ("paket", .7, [("v10", 0)], 2.6), ("ara", 3.9, [], 0)]
norm = lambda s: re.sub(r"[^a-zçğıöşü0-9 ]", "", s.replace("İ", "i").replace("I", "ı").lower()).replace("paviyon", "pavyon").replace("20", "yirmi").replace("40 000", "kırk bin").replace("40000", "kırk bin").replace("40 bin", "kırk bin").replace("100 ", "yüz ").replace("1000 ", "bin ").replace("5e", "beşe")

m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4); cache = V / "heard.json"; heard = json.loads(cache.read_text()) if cache.exists() else {}
def hear(f):
    if f.stem not in heard:
        a, sr = sf.read(f); s, _ = m.transcribe(resample_poly(a, 2, 3).astype(np.float32), language="tr", word_timestamps=True, beam_size=5)
        out = []
        for w in (w for g in s for w in g.words):                       # "Türkiye" + "'nin" is one word
            if out and not w.word.startswith(" "): out[-1] = (out[-1][0] + w.word.strip(), out[-1][1], round(w.end, 2))
            else: out.append((w.word.strip(), round(w.start, 2), round(w.end, 2)))
        heard[f.stem] = out
    return heard[f.stem]
def trim(a, sr, pad=.05):
    e = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, "same")); on = np.flatnonzero(e > .02 * e.max() + .002); i, j = max(0, on[0] - int(pad * sr)), min(len(a), on[-1] + int(pad * 2 * sr)); return a[i:j], i / sr

lines = {}
for k, text in SPOKEN.items():
    best = None
    for f in sorted((V / "takes").glob(f"{k}_*.wav")):
        w = hear(f); n = len(text.split()); a, sr = sf.read(f)
        full = difflib.SequenceMatcher(None, norm(text), norm(" ".join(x[0] for x in w))).ratio()
        if len(w) > n and full < .93 and difflib.SequenceMatcher(None, norm(text), norm(" ".join(x[0] for x in w[:n]))).ratio() > .85: w = w[:n]      # the model sometimes mumbles on after the line
        c, z = int((w[-1][2] + .3) * sr), int(w[-1][2] * sr); lvl = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, "same"))
        if c < len(a) and lvl[c - 480:c + 480].max() > .006: c = z + int(np.argmin(lvl[z:c]))                                            # still sounding: cut at the quietest point after the last word
        a = a[:c]; r = difflib.SequenceMatcher(None, norm(text), norm(" ".join(x[0] for x in w))).ratio(); t, off = trim(a, sr); score = r - .02 * abs(len(t) / sr / max(.5, len(text) / 14) - 1) + (9 if FORCE.get(k) == f.stem else 0)
        print(f"{f.stem:7} {r:.2f} {len(t) / sr:4.1f}s {' '.join(x[0] for x in w)}")
        if best is None or score > best[0]: best = (score, f.stem, t, off, w, sr)
    if not best: print("NO TAKE", k); continue
    _, stem, t, off, w, sr = best; t = t * (.1 / np.sqrt((t[np.abs(t) > .02] ** 2).mean())); t[:240] *= np.linspace(0, 1, 240); t[-960:] *= np.linspace(1, 0, 960); sf.write(V / "pick" / f"{k}.wav", t, sr)
    n = int(sr / FPS); amp = np.sqrt([(t[i:i + n] ** 2).mean() for i in range(0, len(t), n)]); amp = np.convolve(amp / amp.max(), [.2, .6, .2], "same")
    lines[k] = dict(id=k, who=WHO[k[0]], dur=round(len(t) / sr, 3), amp=[round(float(x), 2) for x in amp], words=[(a, b - off, c - off) for a, b, c in w], take=stem)
cache.write_text(json.dumps(heard, ensure_ascii=False))

def captions(l, text):
    """Short captions, broken at punctuation, timed on the words Whisper heard when the count agrees, by length otherwise."""
    for a, b in SHOWN.items(): text = text.replace(a, b)
    ws = text.split(); at = [x[1] for x in l["words"]] if len(l["words"]) == len(ws) else list(np.array([0, *np.cumsum([len(x) + 1 for x in ws])[:-1]]) / len(text) * l["dur"]); out, cur = [], []
    for i, x in enumerate(ws):
        cur.append(i); rest = next((k for k in range(i, len(ws)) if ws[k][-1] in ".!?:"), len(ws) - 1); size = len(" ".join(ws[cur[0]:rest + 1]))
        if i == rest or (size > 44 and len(" ".join(ws[j] for j in cur)) >= size / 2): out.append((cur, " ".join(ws[j] for j in cur))); cur = []
    return [dict(a=max(0, float(at[c[0]]) - .03), text=s) for c, s in out]

scenes, T = [], 0
for name, lead, seq, tail in FILM:
    t, ls, caps = lead, [], []
    for k, gap in seq:
        t += gap; l = lines[k]; c = captions(l, SPOKEN[k])
        for i, x in enumerate(c): caps.append(dict(a=round(t + x["a"], 2), b=round(t + (c[i + 1]["a"] if i + 1 < len(c) else l["dur"] + .25), 2), text=x["text"]))
        ls.append({**{q: v for q, v in l.items() if q != "words"}, "start": round(t, 3), "words": [(a, round(t + b, 2)) for a, b, _ in l["words"]]}); t += l["dur"]
    dur = round((t + tail) * FPS) / FPS; scenes.append(dict(id=name, start=round(T, 4), dur=dur, lines=ls, caps=caps)); T += dur
(HERE / "timeline.json").write_text(json.dumps(dict(dur=T, scenes=scenes), ensure_ascii=False, indent=0)); print("film", round(T, 1), "s;", ", ".join(f"{s['id']} {s['dur']:.1f}" for s in scenes))
