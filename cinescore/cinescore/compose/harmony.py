"""Chord progressions per feel, chord building in any key, and voice leading.

Progression tokens: degree[:mods][/bass]
  degree  1–7 (scale degree of the key) or b2 (major chord a semitone above the tonic)
  mods    M force major, m force minor, sus2, sus4, add9, 7 (diatonic 7th), maj7 — comma separated
  /bass   3 or 5: put the chord's third or fifth in the bass (inversion)
Diminished/augmented triads that a mode produces (e.g. in makam scales) get a perfect fifth instead,
so no chord ever sounds broken by accident.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

from .theory import Key

MAJOR_FAMILY = {"major", "lydian", "mixolydian"}

PROGRESSIONS: dict[str, dict[str, list[str]]] = {
    "minor": {
        "calm": ["1:add9", "6:maj7", "1:add9", "6:maj7"],
        "fragile": ["1:sus2", "6", "3", "7"],
        "grief": ["1", "4", "6", "5:M"],
        "longing": ["1", "6:add9", "4", "5:sus4"],
        "nostalgia": ["3:maj7", "6:maj7", "1:add9", "7"],
        "warmth": ["3:add9", "6", "1", "7"],
        "mystery": ["1:sus2", "7:sus2", "6:sus2", "4:sus2"],
        "tension": ["1", "5:m/3", "4:m/3", "5:M"],
        "dread": ["1", "b2", "1", "b2"],
        "hope": ["6", "7", "1", "3"],
        "rise": ["4", "6", "7", "5:M"],
        "triumph": ["3", "6", "7", "3"],
        "release": ["6:add9", "4", "1:sus2", "1"],
        "resolve": ["4", "5:M", "1", "1"],
    },
    "major": {
        "calm": ["1:add9", "4:maj7", "1:add9", "4:maj7"],
        "fragile": ["1:add9", "6", "4:maj7", "5:sus4"],
        "grief": ["6", "4", "1", "5"],
        "longing": ["1", "6", "4:m", "5:sus4"],
        "nostalgia": ["1:maj7", "3", "6:add9", "4:maj7"],
        "warmth": ["1", "5/3", "6", "4"],
        "mystery": ["1:sus2", "4:sus2", "6:sus2", "5:sus4"],
        "tension": ["6", "5/3", "4/3", "3:M"],
        "dread": ["6:sus2", "4", "6", "3:M"],
        "hope": ["4", "5", "6", "1"],
        "rise": ["4", "5", "6", "5"],
        "triumph": ["1", "4", "5", "1"],
        "release": ["4:add9", "1/3", "4", "1"],
        "resolve": ["4", "5", "1", "1"],
    },
}


@dataclass(frozen=True)
class Chord:
    token: str
    root: int  # pitch class
    tones: tuple[int, ...]  # pitch classes: root, third (or sus), fifth, then colours
    bass: int  # pitch class in the bass

    @property
    def essential(self) -> tuple[int, ...]:
        return self.tones[:2]


def family(key: Key) -> str:
    return "major" if key.mode in MAJOR_FAMILY else "minor"


def build_chord(key: Key, token: str) -> Chord:
    body, _, bass_pos = token.partition("/")
    deg_txt, _, mods_txt = body.partition(":")
    mods = {m for m in mods_txt.split(",") if m}
    scale = key.pitch_classes
    if deg_txt == "b2":
        root = (key.pc + 1) % 12
        third, fifth, seventh = (root + 4) % 12, (root + 7) % 12, (root + 11) % 12
    else:
        d = int(deg_txt) - 1
        root, third, fifth, seventh = scale[d], scale[(d + 2) % 7], scale[(d + 4) % 7], scale[(d + 6) % 7]
    if "M" in mods:
        third = (root + 4) % 12
    if "m" in mods:
        third = (root + 3) % 12
    if (fifth - root) % 12 != 7:
        fifth = (root + 7) % 12
    if (third - root) % 12 not in (3, 4):
        third = (root + 3) % 12 if (third - root) % 12 < 3 else (root + 4) % 12
    if "sus2" in mods:
        third = (root + 2) % 12
    if "sus4" in mods:
        third = (root + 5) % 12
    tones = [root, third, fifth]
    if "7" in mods:
        tones.append(seventh)
    if "maj7" in mods:
        tones.append((root + 11) % 12)
    if "add9" in mods:
        tones.append((root + 2) % 12)
    bass = {"3": third, "5": fifth}.get(bass_pos, root)
    return Chord(token, root, tuple(dict.fromkeys(tones)), bass)


def progression(key: Key, feel: str) -> list[str]:
    return PROGRESSIONS[family(key)][feel]


def nearest(pc: int, target: int, low: int, high: int) -> int:
    """Pitch with pitch class pc nearest to target, inside [low, high]."""
    cands = [p for p in range(low, high + 1) if p % 12 == pc]
    return min(cands, key=lambda p: (abs(p - target), p)) if cands else max(low, min(high, target))


def voice_bass(chord: Chord, prev: int | None, low: int = 38, high: int = 55) -> int:
    return nearest(chord.bass, prev if prev is not None else (low + high) // 2, low, high)


def voice_chord(chord: Chord, prev: list[int] | None, bass: int, n: int = 4, low: int = 50,
                high: int = 77, prev_bass: int | None = None) -> list[int]:
    """Upper voices for a chord: smooth (least total motion), essential tones present, no parallel
    fifths/octaves between bass and top voice, spacing ≤ an octave between neighbours."""
    pool = [p for p in range(max(low, bass + 3), high + 1) if p % 12 in chord.tones]
    best: tuple[float, list[int]] | None = None
    for combo in itertools.combinations(pool, n):
        pcs = {p % 12 for p in combo}
        if not set(chord.essential) <= pcs:
            continue
        if any(b - a > 12 for a, b in zip(combo, combo[1:])):
            continue
        if any(b - a < 2 for a, b in zip(combo, combo[1:])):  # avoid clusters
            continue
        if prev:
            cost = sum(abs(a - b) for a, b in zip(combo, prev)) + abs(len(combo) - len(prev)) * 3
            if prev_bass is not None:
                was, now = (prev[-1] - prev_bass) % 12, (combo[-1] - bass) % 12
                same_dir = (combo[-1] - prev[-1]) * (bass - prev_bass) > 0
                if was == now and now in (0, 7) and same_dir:
                    cost += 50
        else:
            cost = abs(sum(combo) / n - (low + high) / 2)
        cost += 0.3 * (combo[-1] - combo[0])  # prefer compact voicings
        if len(pcs) < min(n, len(chord.tones)):
            cost += 4  # prefer all colours present
        if best is None or cost < best[0]:
            best = (cost, list(combo))
    if best is None:  # very narrow range: fall back to the essential tones
        return sorted(nearest(pc, (low + high) // 2, low, high) for pc in chord.essential)
    return best[1]
