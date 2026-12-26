"""A darbuka player: one real drum, natural ring, wide dynamics, written phrases.

Strokes: "Doumbek" by pjcohen, freesound.org, CC BY 4.0 (credit needed). Fetched once into the kit folder.
What a real player taught us (Eren Ergen, 2/4 nim sofyan, measured only, his recordings are non-commercial and not used):
düm rings near 120 Hz, tek near 800-1100 Hz, and the small fingers between them are 10-15 dB softer than the main strokes.
Tokens, one per 16th, 8 per 2/4 bar: D düm, T tek, K ka, S tokat (slap), P snap; lower case = soft; g = ghost finger;
r = two soft 32nds, R = two loud 32nds, . = rest.
"""
import subprocess, urllib.request
from pathlib import Path
import numpy as np
from ankara import SR, filt

USER = 394391
KIT = dict(D=(413807, 413806, 413805), T=(413777, 413780, 413779), K=(413797, 413785), S=(413781,), P=(413782 + 1, 413778), M=(413804, 413782))
LIGHT = ["D.tkd.tk", "D.trd.Tk", "D.tkdgtr", "DgTkd.Tr"]
MAIN = ["DrTkDgTr", "DrTkDDTk", "D.TDkDT.", "DrTkDgTk"]
HOT = ["DkTrDDTr", "DrSkrDSk", "D.SDkDS.", "DDTkrDTr"]
ROLLING = ["DkkTkkDT", "DrTrDrTr", "DkkDkkSk", "DrTkTDDT"]
FILLS = ["TrTrDDS.", "RRRRD.S.", "TkkTkkDD", "S.DrS.DD", "DTkDTkDS", "rrRRRRD."]
INTRO = ["D..D..S.", "DkkTkkDT", "DrTrDrSr", "D.SDrDS.", "TkkTkkTk", "rrrrRRRR"]
DRIVE = ["DkTkDrTk", "DDTkDkTr", "DkTDkTDk", "DrTkDDSk"]
STYLES = {  # order of the 8-bar phrases, so that two songs do not get the same drummer's plan
    "oyun": [LIGHT, MAIN, HOT, MAIN, ROLLING, HOT], "kirik": [MAIN, LIGHT, ROLLING, MAIN, DRIVE, HOT], "hizli": [LIGHT, DRIVE, HOT, ROLLING, DRIVE, HOT]}
# 10/8 = 3+3+2+2, one token per eighth
TEN = dict(LIGHT=["D.td.tD.t.", "D.tdgtD.tr", "DgtdrtD.T.", "D.tdgtDgtk"], MAIN=["DgTDrTDgTr", "DrTkrTD.Tk", "DrTDgTDDTr", "DgTkkTDrTk"],
           HOT=["DrTDkTDkSr", "DkTrkTDDSk", "DkSDkSDrSr", "DrTDrTDkTR"], ROLLING=["DkkDkkDkTk", "DkkTkkDTDT", "DrrDrrDrTr", "DkkSkkDkSk"],
           FILLS=["TkkTkkTrSS", "rrrRRRD.S.", "S.DS.DDTDT", "DkkDkkRRRR"], INTRO=["D..D..D.S.", "D.tD.tDgTr", "DkkTkkDkTk", "DrTDrTDkSr", "TkkTkkTkTk", "rrrrrrRRRR"])
GAIN = dict(D=1.0, T=.8, K=.66, S=.95, P=.6)


class Player:
    def __init__(self, folder, rng, tune=1.2):
        self.rng, self.tune, self.last = rng, tune, {}; Path(folder).mkdir(parents=True, exist_ok=True)
        self.kit = {k: [self.load(Path(folder), i) for i in ids] for k, ids in KIT.items()}

    @staticmethod
    def load(folder, i):
        p = folder / f"{i}.mp3"
        if not p.exists():
            r = urllib.request.Request(f"https://cdn.freesound.org/previews/{i // 1000}/{i}_{USER}-hq.mp3", headers={"User-Agent": "Mozilla/5.0"}); p.write_bytes(urllib.request.urlopen(r, timeout=30).read())
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        y = np.frombuffer(raw, np.float32).astype(float); k = max(0, int(np.argmax(np.abs(y) > .12 * np.abs(y).max())) - 30); y = y[k:].copy()
        y[:20] *= np.linspace(0, 1, 20); y[-800:] *= np.linspace(1, 0, 800); return y / np.abs(y).max()

    def stroke(self, kind, v):
        """Another take than last time, a hair of tuning drift, and a softer finger is also a duller one."""
        pool = self.kit[kind]; k = self.rng.integers(len(pool))
        if len(pool) > 1 and k == self.last.get(kind): k = (k + 1) % len(pool)
        self.last[kind] = k; y = pool[k]; y = np.interp(np.arange(0, len(y) - 1, self.tune * (1 + self.rng.normal(0, .007))), np.arange(len(y)), y)
        return (filt(y, "low", 1500 + 9000 * v, 1) if v < .75 else y) * v

    def bar(self, put, pattern, times, power=1.0, swell=False):
        """times = one more than the tokens (the last one starts the next bar)."""
        r = self.rng
        for k, c in enumerate(pattern):
            t, step = times[k], times[k + 1] - times[k]; g = power * r.uniform(.9, 1.08) * (1.08 if k % 4 == 0 else 1) * (.7 + .4 * k / 7 if swell else 1); j = r.normal(0, .0025)
            if c in GAIN: put(self.stroke(c, g * GAIN[c]), t + j)
            elif c.upper() in GAIN: put(self.stroke(c.upper(), g * GAIN[c.upper()] * (.42 if c == "d" else .3)), t + j)
            elif c == "g": put(self.stroke("M", g * .13), t + j)
            elif c in "rR":
                a = .2 if c == "r" else .55
                put(self.stroke("K", g * a * .85), t + j); put(self.stroke("T", g * a * r.uniform(.95, 1.2)), t + step / 2 + r.normal(0, .002))


def unison(acc, n=8):
    """A bar struck together with the player: his three strongest strokes become düm and tokat, fingers fill the rest."""
    top = set(np.argsort(-acc)[:3]); return "".join("D" if k == 0 else ("S" if k % 2 == 0 else "D") if k in top else ("r" if k % 2 else "g") for k in range(n))


def arrange(accents, loud, style="oyun"):
    """One pattern and power per 2/4 bar, in 8-bar phrases that build, breathe and answer the player."""
    out = []; n = len(accents); ten = accents.shape[1] == 10; fills = TEN["FILLS"] if ten else FILLS; q = 6 if ten else 4
    cycle = [TEN[k] for k in ("LIGHT", "MAIN", "HOT", "MAIN", "ROLLING", "HOT")] if ten else STYLES[style]
    for b in range(n):
        ph, k = divmod(b, 8); bank = cycle[ph % len(cycle)]; power = (.8 if bank in (LIGHT, TEN["LIGHT"]) else .92 if bank in (MAIN, TEN["MAIN"]) else 1.0) * np.clip(loud[b], .85, 1.12)
        if b == n - 1: pat = "D" + "." * (2 * q - 1 if not ten else 9)
        elif b == n - 2: pat = "R" * accents.shape[1]
        elif k == 7: pat = fills[ph % len(fills)]
        elif k == 3 and ph % 2 == 1: pat = unison(accents[b], accents.shape[1])
        elif k == 3: pat = bank[2][:q] + "TrRR"
        elif accents[b][q:].max() < .35 * accents[b].max() and k > 1: pat = bank[0][:q] + "DrSr"          # he holds a note: answer him
        else: pat = bank[(0, 1, 0, 0, 0, 1, 2)[k]] if k != 4 else bank[3]
        out.append((pat, power, k in (3, 7)))
    return out
