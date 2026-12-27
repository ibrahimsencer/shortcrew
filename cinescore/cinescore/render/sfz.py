"""SFZ renderer: VSCO 2 CE instruments through sfizz_render, one single-track MIDI per instrument split.

Sections are split by pitch the way an orchestrator divides a chord (contrabasses, cellos, violas,
violins). Notes no available SFZ covers are returned so the caller can render them with SF2.
"""
from __future__ import annotations

import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import mido
import numpy as np
from scipy.io import wavfile

from .. import config

RENDERER = "sfz:sfizz"
# instrument -> [(sfz name, lowest note, highest note)] — first match wins, pitch-split like an orchestra.
SFZ_MAP: dict[str, list[tuple[str, int, int]]] = {
    "piano": [("UprightPiano", 21, 108)],
    "strings": [("ContrabassSusVB", 24, 39), ("CelloEnsSusVib", 40, 54), ("ViolaEnsSusVib", 55, 63),
                ("ViolinEnsSusVib", 64, 86)],
    "cello_solo": [("CelloEnsSusVib", 36, 77)],
    "viola_solo": [("ViolaEnsSusVib", 48, 86)],
    "violin_solo": [("SViolinVib", 55, 100)],
    "contrabass": [("ContrabassSusVB", 24, 60)],
    "contrabass_pizz": [("ContrabassPizz", 24, 60)],
    "harp": [("Harp", 28, 101)],
    "horn": [("FHornSus", 33, 77)],
    "flute": [("FluteSusVib", 60, 96)],
    "oboe": [("OboeSusVib", 58, 93)],
    "english_horn": [("OboeSusVib", 52, 84)],
    "clarinet": [("ClarinetSus", 50, 94)],
    "bassoon": [("BassoonSus", 34, 76)],
    "trumpet": [("TrumpetSus", 52, 84)],
    "trombone": [("TromboneSus", 40, 77)],
    "tuba": [("TubaSus", 26, 65)],
    "timpani": [("Timpani", 38, 60)],
    "glockenspiel": [("Glockenspiel", 79, 108)],
}
_NOTE = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def library_dir() -> Path | None:
    entry = config.load_manifest()["assets"].get("vsco2_ce", {})
    p = config.asset_path(entry)
    return p if p is not None and p.is_dir() else None


def sfizz_exe() -> str | None:
    import os
    import shutil

    env = os.environ.get("CINESCORE_SFIZZ")
    if env and Path(env).exists():
        return env
    entry = config.load_manifest()["assets"].get("sfizz_render", {})
    p = config.asset_path(entry)
    if p is not None and p.is_file():
        return str(p)
    return shutil.which("sfizz_render")


def available() -> bool:
    return sfizz_exe() is not None and library_dir() is not None


@lru_cache(maxsize=None)
def sfz_range(path: Path) -> tuple[int, int] | None:
    keys = []
    for v in re.findall(r"\b(?:lokey|hikey|key)=([A-Za-z#0-9-]+)", path.read_text(encoding="latin-1")):
        v = v.lower()
        if v.lstrip("-").isdigit():
            keys.append(int(v))
        elif m := re.fullmatch(r"([a-g])(#?)(-?\d)", v):
            keys.append((int(m.group(3)) + 1) * 12 + _NOTE[m.group(1)] + (1 if m.group(2) else 0))
    return (min(keys), max(keys)) if keys else None


def splits_for(instrument: str, lib: Path) -> list[tuple[Path, int, int]]:
    out = []
    for name, lo, hi in SFZ_MAP.get(instrument, []):
        path = lib / f"{name}.sfz"
        if path.is_file() and (rng := sfz_range(path)):
            out.append((path, max(lo, rng[0]), min(hi, rng[1])))
    return out


def _sub_midi(src: mido.MidiFile, channel: int, keep) -> mido.MidiFile:
    """Tempo track + this channel's events, notes filtered by keep(note)."""
    out = mido.MidiFile(type=1, ticks_per_beat=src.ticks_per_beat)
    out.tracks.append(src.tracks[0].copy())
    tr = mido.MidiTrack()
    pending = 0
    for track in src.tracks[1:]:
        for msg in track:
            pending += msg.time
            if msg.is_meta or getattr(msg, "channel", None) != channel:
                continue
            if msg.type in ("note_on", "note_off") and not keep(msg.note):
                continue
            if msg.type == "program_change":
                continue
            tr.append(msg.copy(channel=0, time=pending))
            pending = 0
        pending = 0
    out.tracks.append(tr)
    return out


def _run(exe: str, sfz: Path, midi: Path, wav: Path, sr: int) -> None:
    subprocess.run([exe, "--sfz", str(sfz), "--midi", str(midi), "--wav", str(wav), "--samplerate", str(sr),
                    "--quality", "3"], check=True, capture_output=True, timeout=600)


def render_part(midi_path: Path, part: dict, sr: int, n_samples: int) -> tuple[np.ndarray | None, set[int], list[str]]:
    """Render one part through its SFZ splits. Returns (audio or None, notes not covered, sfz names used)."""
    exe, lib = sfizz_exe(), library_dir()
    splits = splits_for(part["instrument"], lib) if exe and lib else []
    src = mido.MidiFile(midi_path)
    notes = {m.note for tr in src.tracks for m in tr
             if m.type == "note_on" and getattr(m, "channel", None) == part["channel"]}
    covered = {n for n in notes if any(lo <= n <= hi for _, lo, hi in splits)}
    if not splits or not covered:
        return None, notes, []
    audio = np.zeros((n_samples, 2), dtype=np.float32)
    used = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (sfz, lo, hi) in enumerate(splits):
            # earlier splits own their notes (first match wins)
            def keep(n, lo=lo, hi=hi, i=i):
                return lo <= n <= hi and not any(a <= n <= b for _, a, b in splits[:i])

            if not any(keep(n) for n in notes):
                continue
            mid, wav = Path(tmp) / f"{i}.mid", Path(tmp) / f"{i}.wav"
            _sub_midi(src, part["channel"], keep).save(mid)
            _run(exe, sfz, mid, wav, sr)
            rate, a = wavfile.read(wav)
            a = a.astype(np.float32) / (32768.0 if a.dtype == np.int16 else 1.0)
            if a.ndim == 1:
                a = np.stack([a, a], axis=1)
            m = min(n_samples, len(a))
            audio[:m] += a[:m]
            used.append(sfz.stem)
    return audio, notes - covered, used
