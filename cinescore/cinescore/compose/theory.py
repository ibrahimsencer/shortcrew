"""Pitch names, keys and modes, including Turkish makam approximated in 12-TET.

Makam approximation (1 koma ≈ 22.6 cents; each degree is rounded to the nearest semitone, so the
microtonal colour is lost and the flavour has to come from melodic contour and orchestration):

- hicaz:    D E♭ F♯ G A B♭ C   Hicaz tetrachord 5+12+5 koma: 2nd ≈ 113¢ → minor 2nd, 3rd ≈ 385¢ → major 3rd.
- kurdi:    D E♭ F  G A B♭ C   Kürdi tetrachord 4+9+9 koma: 2nd ≈ 90¢ → minor 2nd (= Phrygian in 12-TET).
- nihavent: D E  F  G A B♭ C♯  Bûselik pentachord + Hicaz tetrachord on the 5th (= harmonic minor in 12-TET).
- ussak:    D E  F  G A B♭ C   Uşşak tetrachord 8+5+9 koma: 2nd ≈ 181¢ → rounds to a whole tone, so in
                               12-TET it equals natural minor; the slightly low 2nd (segâh) is lost.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

MODES: dict[str, tuple[int, ...]] = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "harmonic_minor": (0, 2, 3, 5, 7, 8, 11),
    "melodic_minor": (0, 2, 3, 5, 7, 9, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "hicaz": (0, 1, 4, 5, 7, 8, 10),
    "kurdi": (0, 1, 3, 5, 7, 8, 10),
    "nihavent": (0, 2, 3, 5, 7, 8, 11),
    "ussak": (0, 2, 3, 5, 7, 8, 10),
}
MAKAMS = {"hicaz", "kurdi", "nihavent", "ussak"}
MODE_ALIASES = {
    "ionian": "major", "maj": "major", "aeolian": "minor", "min": "minor", "natural_minor": "minor",
    "harmonic": "harmonic_minor", "melodic": "melodic_minor", "hijaz": "hicaz", "nihavend": "nihavent",
}

_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_SHARP_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
# Turkish letters -> ASCII, so "minör", "kürdi", "uşşak" work.
TR_ASCII = str.maketrans("şŞıİüÜöÖçÇğĞâÂîÎûÛ", "sSiIuUoOcCgGaAiIuU")
_NOTE_HELP = "Use C, C#/Db, D, D#/Eb, E, F, F#/Gb, G, G#/Ab, A, A#/Bb, B (♯/♭ also fine)"


def _clean(text: str) -> str:
    s = str(text).strip().replace("♭", "b").replace("♯", "#")
    # "E-flat major", "F sharp minor" -> "Eb major", "F# minor"
    s = re.sub(r"^([A-Ga-g])[\s-]*(flat|sharp)\b",
               lambda m: m.group(1) + ("b" if m.group(2).lower() == "flat" else "#"), s, flags=re.I)
    return s


def parse_pitch_class(name: str) -> tuple[str, int]:
    """'Bb' -> ('Bb', 10). Raises ValueError with a readable message."""
    s = _clean(name)
    if not s or s[0].upper() not in _BASE or s[1:] not in ("", "#", "b", "##", "bb"):
        raise ValueError(f"'{name}' is not a note name. {_NOTE_HELP}")
    letter, acc = s[0].upper(), s[1:]
    return letter + acc, (_BASE[letter] + acc.count("#") - acc.count("b")) % 12


def parse_note(name: str) -> int:
    """Scientific pitch: 'C4' -> 60, 'A0' -> 21, 'Bb3' -> 58."""
    m = re.fullmatch(r"([A-Ga-g])(#{1,2}|b{1,2})?(-?\d)", _clean(name))
    if not m:
        raise ValueError(f"'{name}' is not a note like C4 or Bb3")
    letter, acc, octave = m.group(1).upper(), m.group(2) or "", int(m.group(3))
    return (octave + 1) * 12 + _BASE[letter] + acc.count("#") - acc.count("b")


def note_name(midi: int) -> str:
    return f"{_SHARP_NAMES[midi % 12]}{midi // 12 - 1}"


@dataclass(frozen=True)
class Key:
    tonic: str
    pc: int
    mode: str

    @property
    def intervals(self) -> tuple[int, ...]:
        return MODES[self.mode]

    @property
    def pitch_classes(self) -> tuple[int, ...]:
        return tuple((self.pc + i) % 12 for i in self.intervals)

    @property
    def is_makam(self) -> bool:
        return self.mode in MAKAMS

    def __str__(self) -> str:
        return f"{self.tonic} {self.mode}"


def _mode_name(text: str) -> str:
    return re.sub(r"[\s-]+", "_", text.strip().translate(TR_ASCII).lower())


def parse_key(text: str) -> Key:
    """'D minor', 'd minör', 'Bb dorian', 'D hicaz', 'E-flat major', 'Dm' -> Key."""
    raw = str(text).strip()
    s = _clean(raw)
    short = re.fullmatch(r"([A-Ga-g][#b]?)m", s)
    if short:
        tonic, pc = parse_pitch_class(short.group(1))
        return Key(tonic, pc, "minor")
    parts = s.split(None, 1)
    if len(parts) < 2:
        raise ValueError(f"'{raw}' needs a tonic and a mode, e.g. 'D minor' or 'D hicaz'")
    tonic, pc = parse_pitch_class(parts[0])
    mode = _mode_name(parts[1])
    mode = MODE_ALIASES.get(mode, mode)
    if mode not in MODES:
        close = difflib.get_close_matches(mode, [*MODES, *MODE_ALIASES], n=1, cutoff=0.6)
        hint = f" Did you mean '{MODE_ALIASES.get(close[0], close[0])}'?" if close else ""
        raise ValueError(f"unknown mode '{parts[1]}' in '{raw}'.{hint} Known: {', '.join(MODES)}")
    return Key(tonic, pc, mode)
