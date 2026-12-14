"""Stems -> master: balance, orchestral seating (pan), hall reverb send, bus EQ/compression, fades,
loudness normalization with a true-peak ceiling, exact length."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from pedalboard import Compressor, HighpassFilter, HighShelfFilter, PeakFilter, Pedalboard
from scipy.io import wavfile

from .. import config
from ..compose.orchestrate import INSTRUMENTS
from . import hall
from .duck import duck_gain, masking_margin
from .loudness import db, lufs, normalize

MIX_VERSION = "3.0"
REVERB_REL_DB = -9.0  # hall level relative to the dry orchestra (at the default reverb_return)
DEFAULT_PARAMS = {"pre_gain_db": 0.0, "reverb_width": 1.0, "reverb_return": 0.55,
                  "duck_db": 18.0, "bed_db": -4.0, "ceiling_db": -1.0, "ai_db": -15.0}

KIND_GAIN_DB = {"melody": 0.0, "double": -3.0, "counter": -4.0, "pad": -5.0, "arp": -3.0, "bass": -3.0,
                "harp": -5.0, "color": -9.0, "brass_pad": -6.0, "timpani": -6.0, "drum": -9.0}
PAN = {"strings_lead": -0.15, "strings_pad": 0.0, "strings_bass": 0.25, "cello_solo": 0.3, "violin_solo": -0.3,
       "viola_solo": 0.1, "contrabass": 0.35, "contrabass_pizz": 0.3, "horn": -0.3, "trumpet": 0.2, "trombone": 0.3, "tuba": 0.35,
       "harp": -0.45, "flute": -0.2, "oboe": 0.1, "english_horn": 0.15, "clarinet": 0.2, "bassoon": 0.25,
       "timpani": 0.2, "celesta": -0.35, "glockenspiel": -0.35, "guitar_nylon": 0.25}
SEND = {"strings": 0.35, "keys": 0.25, "woodwinds": 0.3, "brass": 0.35, "plucked": 0.3, "percussion": 0.25,
        "vocals": 0.4, "synth": 0.2}
FADE_OUT = {"resolved": 2.5, "unresolved": 2.0, "fade": 4.0, "hard_stop": 0.08}


def _read(path: str) -> tuple[int, np.ndarray]:
    sr, a = wavfile.read(path)
    return sr, a.astype(np.float32)


def master(stems: dict, parts: list[dict], score: dict, target: str, out_path: Path, params: dict,
           voice: np.ndarray | None = None, ai: tuple[str, Path] | None = None) -> dict:
    """voice: the voice-over, already at the cue's sample rate and length; the music is ducked under it."""
    p = {**DEFAULT_PARAMS, **params}
    kinds = {x["name"]: (x["kind"], x["instrument"]) for x in parts}
    sr = None
    dry = send = None
    audio = {name: _read(info["path"]) for name, info in stems.items()}
    levels = {name: _playing_level(a, rate) for name, (rate, a) in audio.items()}
    known = [v for v in levels.values() if v is not None]
    ref = float(np.median(known)) if known else 0.0
    # libraries record instruments at very different levels: bring each to the common level first
    trims = {n: (0.0 if v is None else round(float(np.clip(ref - v, -MAX_TRIM_DB, MAX_TRIM_DB)), 1))
             for n, v in levels.items()}
    for name, (sr, a) in audio.items():
        kind, inst = kinds[name]
        a = a * db(trims[name] + KIND_GAIN_DB.get(kind, -4.0))
        pan = PAN.get(name, PAN.get(inst, 0.0))
        a[:, 0] *= min(1.0, 1.0 - pan)
        a[:, 1] *= min(1.0, 1.0 + pan)
        dry = a if dry is None else dry + a
        s = a * SEND.get(INSTRUMENTS[inst].family, 0.3)
        send = s if send is None else send + s
    n = int(round(score["duration"] * sr))
    wet = _length(hall.apply(send, sr, p["reverb_width"]), n)
    mix = _length(dry, n) + wet * db(lufs(_length(dry, n), sr) - lufs(wet, sr) + REVERB_REL_DB) * p["reverb_return"] / 0.55
    bus = Pedalboard([HighpassFilter(32), PeakFilter(280, -1.5, 0.9), HighShelfFilter(9000, 1.0, 0.7),
                      Compressor(threshold_db=-18, ratio=1.6, attack_ms=30, release_ms=250)])
    mix = _length(mix, n)
    if ai is not None:
        mode, path = ai
        _, layer = _read(path)
        layer = _length(layer, n)
        if mode == "full":
            mix = layer  # the AI take is the music (see ai/layer.py)
        else:  # texture bed under the score
            mix = mix + layer * db(lufs(mix, sr) + p["ai_db"] - lufs(layer, sr))
    mix = bus(mix.T.astype(np.float32), sr).T * db(p["pre_gain_db"])
    mix = _length(mix, n)
    fade_in = int(0.02 * sr)
    mix[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)[:, None]
    end = n
    if score["ending"] == "hard_stop" and score["rests"]:
        end = min(n, int(score["rests"][0][0] * sr))
    fade = int(FADE_OUT[score["ending"]] * sr)
    start = max(0, end - fade)
    curve = np.linspace(1, 0, end - start, dtype=np.float32) ** 1.5
    mix[start:end] *= curve[:, None]
    mix[end:] = 0
    mask = None
    if voice is not None:
        tgt = config.TARGET_LUFS[target]
        vo = voice * db(tgt - lufs(voice, sr))
        music = mix * db(tgt + p["bed_db"] - lufs(mix, sr))
        music *= duck_gain(vo, sr, n, p["duck_db"])[:, None]
        mask = masking_margin(music, vo, sr)
        mix = music + vo
    mix = normalize(mix, sr, config.TARGET_LUFS[target], min(p["ceiling_db"], config.TRUE_PEAK_MAX))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(out_path, sr, mix.astype(np.float32))
    return {"path": str(out_path), "params": p, "sample_rate": sr, "mask": mask, "stem_trims_db": trims}


MAX_TRIM_DB = 12.0


def _playing_level(a: np.ndarray, sr: int) -> float | None:
    """The stem's level *while it plays* (100 ms frames within 30 dB of its loudest), in dB. A constant
    trim from this keeps the stem's own dynamics, and so the emotional arc, untouched."""
    hop = int(0.1 * sr)
    mono = a.mean(axis=1)
    n = len(mono) // hop
    if n == 0:
        return None
    frames = 10 * np.log10(np.mean(mono[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    playing = frames[frames > frames.max() - 30]
    if not len(playing) or frames.max() < -90:
        return None
    return float(10 * np.log10(np.mean(10 ** (playing / 10))))


def _length(x: np.ndarray, n: int) -> np.ndarray:
    if len(x) >= n:
        return x[:n].copy()
    return np.concatenate([x, np.zeros((n - len(x), x.shape[1]), dtype=x.dtype)])
