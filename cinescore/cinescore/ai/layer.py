"""The AI stage: generate → measure → conform → check (E_KEY / E_REPEAT), regenerating with a new seed
at most twice, else falling back to ai_layer: none with a logged reason.

texture: an ambient bed under Engine A (mixed −15 dB by default).
full:    an ACE-Step take is the music. Engine A's motif is not layered on top here: the score's
         phrase-end ritardandi would drift against the take's steady pulse.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from ..compose.harmony import family
from ..compose.theory import parse_key
from . import acestep, align, musicgen, prompts

MAX_REGEN = 2


def _load(path: Path, sr: int) -> np.ndarray:
    rate, a = wavfile.read(path)
    scale = 32768.0 if a.dtype == np.int16 else 2147483648.0 if a.dtype == np.int32 else 1.0
    a = a.astype(np.float32) / scale
    if a.ndim == 1:
        a = np.stack([a, a], axis=1)
    if rate != sr:
        a = resample_poly(a, sr, rate, axis=0).astype(np.float32)
    return a


def make(brief, score: dict, sr: int, out_dir: Path, generate=None, seed_offset: int = 0) -> dict:
    """Returns facts for the report; writes out_dir/ai.wav when the layer is kept."""
    mode = brief.ai_layer
    out_dir.mkdir(parents=True, exist_ok=True)
    key = parse_key(score["key"])
    fam = family(key)
    key_text = f"{align.NAMES[key.pc]} {fam}"
    bpm = int(score["tempo"])
    duration = float(score["duration"])
    p = prompts.build(brief, mode, key_text, bpm)
    gen = generate or (musicgen.generate if mode == "reorchestrate" else acestep.generate)
    attempts = []
    for i in range(MAX_REGEN + 1):
        seed = brief.seed * 1000 + seed_offset + i
        raw = out_dir / f"take_{i}.wav"
        try:
            meta = gen(p["prompt"], key_text, bpm, duration * 1.08 + 1.0, seed, raw)
        except acestep.AIError as e:
            return {"kept": False, "mode": mode, "reason": str(e), "attempts": attempts, "prompt": p["prompt"]}
        audio = _load(raw, sr)
        m = align.measure(audio, sr)
        shift = align.key_distance(m["key"]["pc"], m["key"]["mode"], key.pc, fam)
        tempo = m["tempo"]
        pulse = tempo["bpm"] is not None and tempo["clarity"] >= 3.0 and mode == "full"
        stretch = 1.0
        if pulse:
            ratio = bpm / tempo["bpm"]
            stretch = min((ratio, ratio * 2, ratio / 2), key=lambda c: abs(c - 1))  # half/double-time readings
        att = {"seed": seed, "model": meta.get("model"), "gen_s": meta.get("seconds"), "measured": m,
               "shift": shift, "stretch": round(stretch, 4)}
        attempts.append(att)
        problems = []
        if abs(shift) > align.MAX_SHIFT:
            problems.append(f"key {m['key']['name']} is {abs(shift)} semitones from {key_text}")
        if pulse and abs(stretch - 1) > align.MAX_STRETCH:
            problems.append(f"tempo {tempo['bpm']} bpm is {abs(stretch - 1):.0%} from {bpm}")
        if m["repetition"]["score"] > align.REPEAT_LIMIT:
            problems.append(f"loops every {m['repetition']['lag_s']} s (score {m['repetition']['score']})")
        att["problems"] = problems
        if problems:
            continue
        fixed = align.conform(audio, sr, shift, stretch)
        after = align.measure(fixed, sr)
        att["after"] = after
        residual = align.key_distance(after["key"]["pc"], after["key"]["mode"], key.pc, fam)
        if abs(residual) > 1:
            att["problems"] = [f"after shifting, key reads {after['key']['name']} ({residual:+d} st)"]
            continue
        n = int(round(duration * sr))
        fixed = fixed[:n]
        if len(fixed) < n:
            fixed = np.concatenate([fixed, np.zeros((n - len(fixed), 2), dtype=np.float32)])
        wavfile.write(out_dir / "ai.wav", sr, fixed.astype(np.float32))
        return {"kept": True, "mode": mode, "path": str(out_dir / "ai.wav"), "prompt": p["prompt"],
                "attempts": attempts, "key_residual": residual,
                "repetition": after["repetition"], "model": meta.get("model")}
    return {"kept": False, "mode": mode, "prompt": p["prompt"], "attempts": attempts,
            "reason": f"{len(attempts)} takes failed alignment: " + "; ".join(attempts[-1]["problems"])}
