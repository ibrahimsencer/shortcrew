"""The motif: 4 notes that rule the cue, and the ways a composer varies it.

A motif is a list of scale-degree offsets (relative to its first note) plus durations in beats.
Shapes and rhythms are a curated, singable set; the seed picks one of each.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

SHAPES: list[tuple[int, ...]] = [
    (0, 2, 1, -1),   # up a third, two steps down
    (0, -1, 0, 3),   # neighbour dip, then a reaching leap
    (0, 4, 3, 2),    # leap of a fifth, falling back by step (longing)
    (0, 1, 2, -2),   # rising steps, falling third
    (0, 3, 2, 0),    # leap up, step, return home
    (0, -2, -1, 1),  # falls, then climbs past the start
]
RHYTHMS: list[tuple[float, ...]] = [
    (1.5, 0.5, 1.0, 1.0),
    (1.0, 0.5, 0.5, 2.0),
    (0.5, 0.5, 1.0, 2.0),
    (2.0, 0.5, 0.5, 1.0),
    (1.0, 1.0, 0.5, 1.5),
]


@dataclass(frozen=True)
class Motif:
    steps: tuple[int, ...]
    rhythm: tuple[float, ...]

    @property
    def contour(self) -> tuple[int, ...]:
        return tuple((b > a) - (b < a) for a, b in zip(self.steps, self.steps[1:]))

    def as_dict(self) -> dict:
        return {"steps": list(self.steps), "rhythm": list(self.rhythm), "contour": list(self.contour)}


def make_motif(rng: random.Random) -> Motif:
    return Motif(rng.choice(SHAPES), rng.choice(RHYTHMS))


# Variation ops: each returns (degree offsets, durations) relative to the phrase's first note.
def statement(m: Motif) -> tuple[list[int], list[float]]:
    return list(m.steps), list(m.rhythm)


def sequence(m: Motif, shift: int) -> tuple[list[int], list[float]]:
    return [s + shift for s in m.steps], list(m.rhythm)


def inversion(m: Motif) -> tuple[list[int], list[float]]:
    return [-s for s in m.steps], list(m.rhythm)


def augmentation(m: Motif, factor: float = 2.0) -> tuple[list[int], list[float]]:
    return list(m.steps), [d * factor for d in m.rhythm]


def fragmentation(m: Motif) -> tuple[list[int], list[float]]:
    """First two notes, twice (the second time a step higher), then a held note."""
    a, b = m.steps[:2]
    return [a, b, a + 1, b + 1], [0.75, 0.75, 0.5, 2.0]


def answer(m: Motif) -> tuple[list[int], list[float]]:
    """Inverted motif with the last note shortened, so the phrase breathes."""
    steps, rhythm = inversion(m)
    rhythm[-1] = max(0.5, rhythm[-1] - 0.5)
    return steps, rhythm
