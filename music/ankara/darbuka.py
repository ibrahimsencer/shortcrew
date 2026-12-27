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
STYLES = {"oyun": [LIGHT, MAIN, HOT, MAIN, ROLLING, HOT]}   # order of the 8-bar phrases (v8, approved; rendered at commit 5512d74)
# Ankara: the skeleton is what the rhythm boxes of two wedding recordings play, "düm . tı kı düm . tek ." and "düm . . ka düm . tek .";
# the saz leaves the 16th after each beat empty, so the small fingers go there. One groove is held for a whole phrase, then comes a fill.
VERSE = [["D.tkd.t.", "Dgtkd.tk", "D.tkd.t.", "D..kd.tk"], ["DgtkD.t.", "D.tkDrt.", "DgtkD.tk", "D..KD.t."],     # a line, its repeat,
         ["DrtkD.T.", "D..KDrtk", "DrtkD.Tk", "D.TkDrT."]]                                                      # and on the way to the chorus
LEVELS = [["DrTkDgTk", "D.TkDrT.", "DrTkDgTr", "DrT.DgTk"], ["DrTkDrSk", "D..KDrTk", "DrSkrDSk", "DrTkDDSk"],     # groove, show,
          ["D..KD..K", "DrTkDrSk", "D..KDrTk", "DrSkD..K"], ["DkTkDkTk", "DrTrDrTk", "DkTkDrSr", "DkkTkkDT"],     # 3+1 push, run,
          ["DrTrDrSr", "DkSkDkSk", "DDTkDDSk", "DrSrDrTr"]]                                                      # everything
ANSWERS = ["D.tkdrSr", "D.tkD.S.", "Dgtkrrrr", "D.S.drtk", "D.tkdkkt"]     # under the voice, at the end of a line
TURNS = ["TrTrDDS.", "DkkDkkSS", "RRRRD.S.", "S.DrS.DD", "D.SrD.Sr", "DgSkrDSk", "DrSDrrSD"]
TO_SINGER = ["DrTrD.S.", "S.S.D...", "TkkTkkD.", "D.S...S.", "DkS.D.S."]   # a fill that stops: the voice comes in alone
TO_SAZ = ["TkTkRRRR", "DTkDTkRR", "S.DrRRRR", "D.SkrrRR", "DkSkRRRR"]     # a fill that pushes on
ENDINGS = ["DTkDTkS.", "DkkTkkD.", "D.S.DDS.", "DrS.DrS."]
SOLOS = [["D.tkD.t.", "DgTkDrT.", "DkkTkkDT", "DrSkrDS.", "TkTrTkTr", "rrrrRRRR"],
         ["D..kD.T.", "D..kDrT.", "DkkDkkT.", "DrTkTrS.", "DTkDTkDT", "rrRRRRRR"],
         INTRO[:4] + ["D.tkD.T.", "DrTkDrTk"] + INTRO[4:]]              # eight bars: the approved intro with the groove in the middle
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


def fit(bank, acc, used):
    """The fill whose loud strokes fall where the saz strikes in this bar, but not one of the last two that were played."""
    loud = lambda p: [GAIN.get(c, 0 if c == "." else .55 if c == "R" else .25) for c in p]; fresh = [p for p in bank if p not in used[-2:]] or bank
    best = max(fresh, key=lambda p: np.corrcoef(loud(p), acc)[0, 1]); used.append(best); return best


def arrange_song(parts, accents, seed=0):
    """parts = [(kind, [bars in each phrase])]; kind: solo (darbuka alone), soz (verse), nakarat (chorus) or saz (instrumental).
    Holds back under the verse, opens up in the chorus, grows through the instrumental, goes one level up each time a part comes back
    and closes every phrase together with the saz.
    One (pattern, power, swell) per bar."""
    out, used, solos, seen = [], [], seed, dict(soz=0, nakarat=0, saz=0)
    for i, (kind, phrases) in enumerate(parts):
        after, size, m = parts[i + 1][0] if i + 1 < len(parts) else None, sum(phrases), 0
        for j, length in enumerate(phrases):
            for k in range(length):
                acc = accents[len(out)]; more = "DrTk" * (len(acc) // 4 - 2); acc = acc[-8:]; end, close = k == length - 1, m == size - 1; m += 1
                if kind == "solo": line = SOLOS[2] if size > 6 else SOLOS[solos % 2]; bar = (line[-1] if close else line[(m - 1) % (len(line) - 1)], 1.15, m > size - 2)
                elif close: bar = (fit(ENDINGS if after is None else TO_SINGER if after == "soz" else TO_SAZ, acc, used), 1.0, True)
                elif kind == "soz": bar = (fit(ANSWERS, acc, used) if end else VERSE[2 if len(phrases) > 2 and 3 * j >= 2 * len(phrases) else j % 2][k % 4], .8 + .02 * min(j, 5), end)
                elif kind == "nakarat": bar = (fit(TURNS, acc, used) if end else LEVELS[min(seen[kind], 2)][k % 4], .9 + .03 * min(j, 3), end)
                else:
                    bank = LEVELS[min(3 * j // len(phrases) + min(seen[kind], 2), 4)]; held = k > 1 and acc[4:].max() < .35 * acc.max()
                    pat = fit(TURNS, acc, used) if end else unison(acc) if k == 2 and j == len(phrases) - 1 else bank[0][:4] + "DrSr" if held else bank[(0, 1, 0, 2)[k % 4]]; bar = (pat, .95 + .1 * m / size, end)
                out.append((more + bar[0],) + bar[1:])                    # a bar of three beats keeps the groove for one, then plays its fill
        solos += kind == "solo"
        if kind in seen and (after != kind): seen[kind] += 1
    return out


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
