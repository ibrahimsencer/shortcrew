"""Intensity over time, and how it turns into velocities and expression (CC11/CC1) curves.

Intensity drives density, register and dynamics together: one curve, read by every part.
"""
from __future__ import annotations

import math
import random
from bisect import bisect_right
from typing import Callable

# How far above/below the bar's dynamic level each kind of part sits (velocity units).
ROLE_VELOCITY = {"melody": 10, "double": 2, "counter": 0, "pad": -8, "arp": -6, "bass": -2, "harp": -4,
                 "color": -10, "drum": -8, "brass_pad": -6, "timpani": 0}
SUSTAINED = {"melody", "double", "counter", "pad", "bass", "brass_pad"}


def intensity_curve(points: list[tuple[float, float]], end: float) -> Callable[[float], float]:
    """points: (bar position, intensity), sorted. Each value holds for the first 60% of its span, then
    eases (smoothstep) into the next one: sections keep their character and still breathe into the next."""
    xs = [p[0] for p in points]

    def at(bar: float) -> float:
        i = max(0, bisect_right(xs, bar) - 1)
        x0, v0 = points[i]
        if i + 1 >= len(points):
            return v0
        x1, v1 = points[i + 1]
        t = (bar - x0) / max(1e-9, x1 - x0)
        if t <= 0.6:
            return v0
        u = (t - 0.6) / 0.4
        return v0 + (v1 - v0) * (u * u * (3 - 2 * u))

    return at


def velocity(intensity: float, role: str, rng: random.Random, accent: bool = False) -> int:
    v = 34 + 72 * intensity + ROLE_VELOCITY.get(role, 0) + (5 if accent else 0) + rng.uniform(-4, 4)
    return int(max(18, min(124, round(v))))


def expression(intensity: float, bar_fraction: float, sustained: bool) -> int:
    """CC11 value: follows intensity; sustained parts also swell gently inside each bar."""
    if not sustained:
        return 112
    swell = 6 * math.sin(math.pi * bar_fraction)
    return int(max(30, min(127, round(46 + 78 * intensity ** 0.85 + swell))))


EXPR_STEP = 0.125  # beats between CC points: fine enough that no step is audible


def phrase_expression(notes: list, intensity_at: Callable[[float], float], end_beat: float,
                      sustained: bool) -> list[tuple[float, int]]:
    """Smooth CC11 curve that follows the notes, the way a player bows: each held note (or chord) leans
    in, blooms to ~40% of its length and relaxes before the next one (messa di voce); short notes ride
    the phrase. Between notes it eases back instead of jumping. Returns (beat, value) points."""
    def base(beat: float) -> float:
        return 46 + 78 * intensity_at(beat) ** 0.85

    if not sustained:
        return [(0.0, 112)]
    onsets = sorted({round(n.start, 3) for n in notes})
    pts: list[tuple[float, int]] = []
    last = None
    k = 0
    beat = 0.0
    while beat <= end_beat + 1e-9:
        while k + 1 < len(onsets) and onsets[k + 1] <= beat:
            k += 1
        shape = 0.0
        if onsets and onsets[k] <= beat:
            s = onsets[k]
            e = onsets[k + 1] if k + 1 < len(onsets) else end_beat
            span = max(0.25, e - s)
            t = (beat - s) / span
            depth = min(1.0, span / 4.0)  # long notes breathe fully, quick ones barely
            # lean in (-), bloom (+) around 40%, relax (-) into the next note
            shape = depth * (12 * math.sin(math.pi * min(1.0, t / 0.8)) - 7 * (1 - min(1.0, t / 0.15)) - 4 * max(0.0, (t - 0.8) / 0.2))
        v = int(max(28, min(127, round(base(beat) + shape))))
        if v != last:
            pts.append((round(beat, 4), v))
            last = v
        beat += EXPR_STEP
    return pts
