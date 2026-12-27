"""Fit the music to the picture: each arc point gets a time (cut:N = the Nth scene cut; a percent near
a cut snaps to it), then every section gets a whole number of bars and its own tempo so that its
boundary lands exactly on that time. Tempo "auto" picks the base tempo that bends least.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

SNAP_S = 2.0           # a percent point within this of a cut snaps to the cut
MIN_SECTION_S = 2.0    # shorter sections are merged into the previous one
TEMPO_RANGE = (56, 104)


class FitError(Exception):
    pass


@dataclass
class Timing:
    times: list[float]      # section start times (s), one per kept arc point
    points: list[int]       # index of the arc point each section comes from
    bars: list[int]         # bars per section
    bpm: list[float]        # each section's tempo before phrasing (breath/ritardando) is applied
    tempo: int              # base tempo the bar counts were chosen for
    snapped: list[str]      # human notes on what snapped where
    cuts: list[float]

    def as_dict(self) -> dict:
        return asdict(self)


def arc_times(arc, duration: float, cuts: list[float]) -> tuple[list[float], list[str]]:
    times, notes = [], []
    for i, p in enumerate(arc):
        if isinstance(p.at, str):
            n = int(p.at.split(":")[1])
            if n > len(cuts):
                raise FitError(f"emotion_arc[{i}]: {p.at} asks for scene cut {n}, but the video has "
                               f"{len(cuts)} cut{'s' if len(cuts) != 1 else ''}"
                               f"{' at ' + ', '.join(f'{c:.1f}s' for c in cuts) if cuts else ''}")
            times.append(cuts[n - 1])
            continue
        t = p.at / 100 * duration
        near = min(cuts, key=lambda c: abs(c - t), default=None)
        if i > 0 and near is not None and abs(near - t) <= SNAP_S:
            notes.append(f"emotion_arc[{i}]: {p.at:g}% ({t:.1f}s) snapped to the cut at {near:.2f}s")
            t = near
        times.append(round(t, 3))
    return times, notes


def _bars_for(spans: list[float], tempo: float) -> list[int]:
    return [max(1, round(s * tempo / 240.0)) for s in spans]


def plan(arc, duration: float, cuts: list[float], tempo: int | str, preferred: int) -> Timing:
    times, notes = arc_times(arc, duration, cuts)
    kept_t, kept_i = [], []
    for i, t in enumerate(times):
        if kept_t and t <= kept_t[-1] + 1e-6:
            raise FitError(f"emotion_arc[{i}]: lands at {t:.2f}s, not after the point before it "
                           f"({kept_t[-1]:.2f}s) — check the order of cut:N and percent points")
        if kept_t and t - kept_t[-1] < MIN_SECTION_S:
            notes.append(f"emotion_arc[{i}]: only {t - kept_t[-1]:.1f}s after the previous point; merged")
            continue
        kept_t.append(t)
        kept_i.append(i)
    if duration - kept_t[-1] < MIN_SECTION_S and len(kept_t) > 1:
        notes.append(f"emotion_arc[{kept_i[-1]}]: starts {duration - kept_t[-1]:.1f}s before the end; merged")
        kept_t.pop()
        kept_i.pop()
    spans = [b - a for a, b in zip(kept_t, kept_t[1:] + [duration])]

    def cost(t: int) -> float:
        bars = _bars_for(spans, t)
        dev = max(abs(n * 240.0 / s - t) / t for n, s in zip(bars, spans))
        return dev + 0.002 * abs(t - preferred)

    base = int(tempo) if tempo != "auto" else min(range(TEMPO_RANGE[0], TEMPO_RANGE[1] + 1), key=cost)
    bars = _bars_for(spans, base)
    if sum(bars) < 4:
        bars[-1] += 4 - sum(bars)
    bpm = [round(n * 240.0 / s, 3) for n, s in zip(bars, spans)]
    return Timing(kept_t, kept_i, bars, bpm, base, notes, cuts)
