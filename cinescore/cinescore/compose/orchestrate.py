"""Instrument table: sounding ranges, families, roles and General MIDI programs.

Roles: melody (can carry the motif), counter (counter-melody), pad (harmony), bass, color.
Phase 2 adds role assignment, doublings and per-section density on top of this table.
"""
from __future__ import annotations

from dataclasses import dataclass

from .theory import note_name, parse_note


@dataclass(frozen=True)
class Instrument:
    name: str
    low: int  # lowest playable sounding MIDI note
    high: int  # highest playable sounding MIDI note
    family: str
    roles: tuple[str, ...]
    gm: int  # General MIDI program (0-based) for the SF2 fallback; -1 = GM drum channel
    tags: tuple[str, ...] = ()  # extra tags a brief can put in `avoid`, beyond the family
    pitched: bool = True
    stand_in: str = ""  # what it imitates in a Turkish dizi palette

    @property
    def range_str(self) -> str:
        return f"{note_name(self.low)}–{note_name(self.high)}"

    @property
    def avoid_tags(self) -> set[str]:
        return {self.family, *self.tags}


def _i(name: str, low: str, high: str, family: str, roles: str, gm: int, tags: tuple[str, ...] = (),
       pitched: bool = True, stand_in: str = "") -> Instrument:
    return Instrument(name, parse_note(low), parse_note(high), family, tuple(roles.split()), gm, tags,
                      pitched, stand_in)


INSTRUMENTS: dict[str, Instrument] = {i.name: i for i in [
    _i("piano", "A0", "C8", "keys", "melody counter pad bass color", 0),
    _i("epiano", "E1", "G7", "keys", "pad color melody", 4),
    _i("celesta", "C4", "C8", "keys", "color melody", 8),
    _i("glockenspiel", "G5", "C8", "percussion", "color", 9, ("mallets",)),
    _i("harp", "C1", "G7", "plucked", "color pad bass", 46, stand_in="kanun"),
    _i("guitar_nylon", "E2", "B5", "plucked", "pad color melody", 24),
    _i("violin_solo", "G3", "E7", "strings", "melody counter", 40),
    _i("viola_solo", "C3", "E6", "strings", "counter melody", 41),
    _i("cello_solo", "C2", "A5", "strings", "melody counter bass", 42),
    _i("contrabass", "E1", "G4", "strings", "bass", 43),
    _i("contrabass_pizz", "E1", "G3", "strings", "bass", 45, ("pizz",)),
    _i("strings", "E1", "C7", "strings", "pad melody counter bass", 48),
    _i("flute", "C4", "C7", "woodwinds", "melody counter color", 73, stand_in="ney"),
    _i("oboe", "Bb3", "A6", "woodwinds", "melody counter", 68, stand_in="duduk"),
    _i("english_horn", "E3", "C6", "woodwinds", "melody counter", 69, stand_in="duduk/ney"),
    _i("clarinet", "D3", "Bb6", "woodwinds", "melody counter pad", 71),
    _i("bassoon", "Bb1", "E5", "woodwinds", "bass counter", 70),
    _i("horn", "B1", "F5", "brass", "melody counter pad", 60),
    _i("trumpet", "E3", "C6", "brass", "melody color", 56),
    _i("trombone", "E2", "F5", "brass", "pad bass", 57),
    _i("tuba", "D1", "F4", "brass", "bass", 58),
    _i("timpani", "D2", "C4", "percussion", "bass color", 47),
    _i("frame_drum", "C2", "C2", "percussion", "color", -1, ("drums",), pitched=False, stand_in="bendir/def"),
    _i("choir_ooh", "E2", "C6", "vocals", "pad", 52),
    _i("synth_pad", "C2", "C7", "synth", "pad", 89),
]}

AVOID_TAGS: list[str] = sorted({t for inst in INSTRUMENTS.values() for t in inst.avoid_tags})
MELODY_VOICES: list[str] = [n for n, inst in INSTRUMENTS.items() if "melody" in inst.roles]

# ---- roles in the arrangement ----------------------------------------------------------------
# Where a melody sits comfortably (MIDI note the line centres on).
MELODY_CENTER = {
    "piano": 72, "epiano": 67, "celesta": 84, "guitar_nylon": 64, "violin_solo": 74, "viola_solo": 64,
    "cello_solo": 57, "strings": 74, "flute": 79, "oboe": 72, "english_horn": 64, "clarinet": 67,
    "horn": 62, "trumpet": 70,
}
# The instrument preferred as the cue's solo voice (first one present in the palette wins).
SOLO_PREFERENCE = ["cello_solo", "violin_solo", "english_horn", "oboe", "viola_solo", "flute", "clarinet",
                   "horn", "trumpet", "guitar_nylon", "celesta", "epiano", "piano", "strings"]
# What an instrument does when it is not carrying the melody, and from which intensity on.
ACCOMPANIMENT = {
    "piano": ("arp", 0.0), "epiano": ("arp", 0.0), "guitar_nylon": ("arp", 0.0), "harp": ("harp", 0.3),
    "strings": ("strings", 0.3), "horn": ("brass_pad", 0.6), "trumpet": ("brass_pad", 0.75),
    "trombone": ("brass_pad", 0.6), "tuba": ("bass", 0.6), "contrabass": ("bass", 0.45),
    "contrabass_pizz": ("pizz_bass", 0.0),
    "bassoon": ("bass", 0.45), "timpani": ("timpani", 0.7), "frame_drum": ("drum", 0.4),
    "choir_ooh": ("pad", 0.35), "synth_pad": ("pad", 0.35), "clarinet": ("pad", 0.4),
    "celesta": ("echo", 0.0), "glockenspiel": ("echo", 0.0), "cello_solo": ("counter", 0.45),
    "viola_solo": ("counter", 0.5), "violin_solo": ("counter", 0.55), "flute": ("counter", 0.55),
    "oboe": ("counter", 0.55), "english_horn": ("counter", 0.5),
}
# Solo voices that double a strings melody an octave lower at high intensity.
LOW_DOUBLERS = {"cello_solo", "viola_solo", "horn", "english_horn", "clarinet", "bassoon"}


def pick_solo(palette: list[str]) -> str:
    return next((n for n in SOLO_PREFERENCE if n in palette), palette[0])


def melody_carrier(palette: list[str], solo: str, intensity: float) -> str:
    """Low intensity: piano introduces the motif; middle: the solo voice; peak: strings take it."""
    if intensity < 0.35 and "piano" in palette and solo != "piano":
        return "piano"
    if intensity >= 0.7 and "strings" in palette:
        return "strings"
    return solo


def fit_range(pitches: list[int], inst: Instrument) -> tuple[list[int], int]:
    """Move a phrase by octaves into the instrument's range; fold single notes if it still doesn't fit.
    Returns (pitches, octave shift applied)."""
    if not pitches:
        return pitches, 0
    shift = 0
    while max(pitches) + shift > inst.high and min(pitches) + shift - 12 >= inst.low:
        shift -= 12
    while min(pitches) + shift < inst.low and max(pitches) + shift + 12 <= inst.high:
        shift += 12
    out = []
    for p in pitches:
        q = p + shift
        while q > inst.high:
            q -= 12
        while q < inst.low:
            q += 12
        out.append(q)
    return out, shift
