"""Fidayda, the traditional (anonymous) Ankara oyun havası, on recorded bağlama and darbuka.

Usage: python fidayda.py out_dir --vcsl PATH --turenst PATH --symbtr PATH [--bpm 92] [--stems]
The tune is read note by note from the SymbTr score (github.com/MTG/SymbTr, M. K. Karaosmanoğlu, CC BY-NC-SA 4.0).
The score stays in its own checkout and is not copied here: its licence is non-commercial.
What our own invented tunes lacked and this has: a half-tone above the final (re, mi flat), the sixth natural going up and
flat coming down, and the saz striking between the beats in bars 8-15.
"""
import argparse
from fractions import Fraction
from pathlib import Path
import ankara

SCORE = "txt/ferahnuma--turku--sofyan--fidayda--ankara.txt"
KARAR_NOTE = 2 + 12 * 4                               # D4 is the final
LETTER = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
UP = {0: 1, 1: 3, 3: 5, 5: 7, 7: 8, 8: 10, 9: 10, 10: 12, 4: 5, 11: 12, 2: 3, 6: 7}   # next fret in this scale


def pitch(name):
    """SymbTr name such as B4b5 or F5#4 -> semitones above the final. One comma flat (B4b1) is played natural."""
    comma = int(name[3:] or 0) * (1 if name[2:3] == "#" else -1)
    return LETTER[name[0]] + 12 * int(name[1]) - KARAR_NOTE + (0 if abs(comma) < 3 else 1 if comma > 0 else -1)


def read_score(path):
    """{bar: [(start16, len16, semitone, grace)]}; a written bar is one 4/4 = two 2/4."""
    rows = [r.rstrip("\n").split("\t") for r in open(path, encoding="utf-8-sig")]; col = {h: i for i, h in enumerate(rows[0])}
    pos, out, grace = Fraction(0), {}, None
    for r in rows[1:]:
        name, num, den = r[col["NotaAE"]], int(r[col["Pay"]]), int(r[col["Payda"]])
        if r[col["Kod"]] == "51": continue
        if num == 0: grace = pitch(name) if name[1:2].isdigit() else None; continue
        if name[1:2].isdigit(): out.setdefault(int(pos), []).append((float(pos % 1 * 16), float(Fraction(num, den) * 16), pitch(name), grace))
        pos += Fraction(num, den); grace = None
    return out


def roots(bars):
    """Bass per half bar: the final, its fourth, third or seventh, whichever the melody leans on."""
    out = []
    for b in bars:
        for h in (0, 8):
            w = {r: sum(l * (1.0 if (st - r) % 12 == 0 else .7 if (st - r) % 12 == 7 else .4 if (st - r) % 12 in (3, 4) else 0)
                        for s, l, st, _ in b if h <= s < h + 8) + (.8 if r == 0 else 0) for r in (0, 3, 5, -2)}
            out.append(max(w, key=w.get))
    return out


def build(score):
    form = [("acis", 0, 4, "acis", .8), ("nakarat", 4, 8, "full", .95), ("hop", 8, 16, "full", .95), ("soz", 16, 25, "full", 1),
            ("fidayda", 42, 50, "party", 1), ("solo", None, 6, "solo", 1), ("ara", 50, 60, "full", 1), ("fidayda", 42, 50, "party", 1),
            ("nakarat", 4, 8, "party", 1), ("son", 3, 4, "end", 1)]
    sections, nbars = [], {}
    for i, (name, a, b, groove, inten) in enumerate(form):
        key = name if name in ("acis", "solo", "son") else f"{name}{i}"
        if a is None:                                 # darbuka solo: the saz only marks the final every second bar
            part, bs = [(16 * k + s, l, 0, None) for k in range(0, b, 2) for s, l in ((0, 2), (2, 1), (3, 1), (4, 2))], None; nbars[key] = b
        else:
            bs = [score[k] for k in range(a, b)]; part = [(16 * k + s, l, st, g) for k, x in enumerate(bs) for s, l, st, g in x]; nbars[key] = b - a
        sections.append((key, part, groove, None if name in ("acis", "solo", "son") else roots(bs), inten))
    return sections, nbars


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out")
    for k in ("vcsl", "turenst", "symbtr"): ap.add_argument(f"--{k}", required=True, help=f"folder of the {k} checkout")
    ap.add_argument("--bpm", type=float, default=92); ap.add_argument("--karar", type=float, default=196.0, help="pitch of the final in Hz")
    ap.add_argument("--stems", action="store_true"); a = ap.parse_args()
    o = Path(a.out); o.mkdir(parents=True, exist_ok=True)
    ankara.KARAR = a.karar; ankara.BANK = ankara.Bank(a.vcsl, a.turenst)
    sections, nbars = build(read_score(Path(a.symbtr) / SCORE))
    ankara.finish(ankara.render(a.bpm, sections, nbars, UP), a.bpm, o, "fidayda", a.stems)
