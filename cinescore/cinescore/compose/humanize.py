"""Make the score breathe like players: timing spread, legato overlap, velocity variety."""
from __future__ import annotations

import random

LEGATO_INSTRUMENTS = {"strings", "cello_solo", "violin_solo", "viola_solo", "contrabass", "flute", "oboe",
                      "english_horn", "clarinet", "bassoon", "horn", "trumpet", "trombone", "tuba", "choir_ooh"}


def humanize(notes: list, rng: random.Random, bpm_at, legato: bool, lead: bool = False) -> None:
    """In place. notes: objects with pitch/start/dur/vel in beats.
    Timing ±8–15 ms (lead lines lean a touch late), legato overlap ~30 ms, no two equal velocities in a row."""
    notes.sort(key=lambda n: (n.start, n.pitch))
    for i, n in enumerate(notes):
        spb = 60.0 / bpm_at(n.start)  # seconds per beat here
        jitter_ms = max(-15.0, min(15.0, rng.gauss(4.0 if lead else 0.0, 6.0)))
        n.start = max(0.0, n.start + jitter_ms / 1000 / spb)
        if legato:
            nxt = next((m for m in notes[i + 1:] if m.start > n.start + 0.01), None)
            if nxt is not None and abs(nxt.start - (n.start + n.dur)) < 0.08:
                n.dur += 0.03 / spb
    # Velocity variety in the order the notes will actually sound (after the timing spread).
    notes.sort(key=lambda n: (round(n.start * 480), n.pitch))
    for prev, n in zip(notes, notes[1:]):
        if n.vel == prev.vel:
            n.vel = max(1, min(127, n.vel + (3 if n.vel < 64 else -3)))
