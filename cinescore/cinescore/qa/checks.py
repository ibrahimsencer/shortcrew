"""Measurable QA checks on a finished cue (see the build prompt §6). Each failure has a code that
repair.py maps to a deterministic fix."""
from __future__ import annotations

from pathlib import Path

import mido
import numpy as np
from scipy.io import wavfile

from .. import config
from ..compose.orchestrate import INSTRUMENTS
from ..ai.align import REPEAT_LIMIT
from ..mix.loudness import lufs, true_peak_db

SAMPLE_BASED = {"sf2:tinysoundfont", "sfz:sfizz"}


def _silent_windows(audio: np.ndarray, sr: int, rests: list) -> list[float]:
    mono = audio.mean(axis=1)
    win, hop = 2 * sr, sr
    bad = []
    for start in range(0, max(1, len(mono) - win + 1), hop):
        t0, t1 = start / sr, (start + win) / sr
        if any(min(t1, r1) - max(t0, r0) >= 0.5 * (t1 - t0) for r0, r1 in rests):
            continue
        rms = float(np.sqrt(np.mean(mono[start:start + win] ** 2)))
        if 20 * np.log10(max(rms, 1e-12)) <= -60:
            bad.append(round(t0, 1))
    return bad


def _range_violations(midi_path: Path, parts: list[dict]) -> list[str]:
    by_channel = {p["channel"]: p["instrument"] for p in parts}
    out = []
    for track in mido.MidiFile(midi_path).tracks:
        for msg in track:
            if msg.type == "note_on" and msg.velocity > 0 and msg.channel in by_channel:
                inst = INSTRUMENTS[by_channel[msg.channel]]
                if inst.pitched and not inst.low <= msg.note <= inst.high:
                    out.append(f"{inst.name} note {msg.note} outside {inst.range_str}")
    return out


def run_checks(final_path: Path, ctx: dict) -> dict:
    """ctx: duration, target, rests, midi, parts, render (renderer facts). Returns metrics + failures."""
    sr, audio = wavfile.read(final_path)
    audio = audio.astype(np.float32)
    if audio.ndim == 1:
        audio = np.stack([audio, audio], axis=1)
    failures: list[dict] = []

    def fail(code: str, detail: str) -> None:
        failures.append({"code": code, "detail": detail})

    duration = len(audio) / sr
    loud = lufs(audio, sr)
    tp = true_peak_db(audio)
    target = config.TARGET_LUFS[ctx["target"]]
    left, right = audio[:, 0].astype(np.float64), audio[:, 1].astype(np.float64)
    corr = float(np.sum(left * right) / max(1e-12, np.sqrt(np.sum(left ** 2) * np.sum(right ** 2))))
    sections = []
    for sec in ctx.get("sections", []):
        a, b = int(sec["start_sec"] * sr), int(min(sec["end_sec"], duration) * sr)
        seg = audio[a:b]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        sections.append({"feel": sec["feel"], "intensity": sec["intensity"],
                         "rms_db": round(20 * np.log10(max(rms, 1e-12)), 1)})
    silent = _silent_windows(audio, sr, ctx.get("rests", []))
    ranges = _range_violations(Path(ctx["midi"]), ctx["parts"]) if ctx.get("midi") else []
    render = ctx.get("render", {})
    synth_problems = []
    for name, st in render.get("stems", {}).items():
        engines = set(st.get("renderer", render.get("renderer", "")).split("+"))
        if not engines <= SAMPLE_BASED:
            synth_problems.append(f"{name}: renderer {st.get('renderer')} is not sample-based")
        if st["missing_samples"]:
            synth_problems.append(f"{name}: {st['missing_samples']} notes without samples")
        if st["notes"] and st["rms_db"] < -70:
            synth_problems.append(f"{name}: has notes but rendered silent")

    if silent:
        fail("E_SILENT", f"silent 2 s windows at {silent[:5]} s")
    if tp > config.TRUE_PEAK_MAX:
        fail("E_CLIP", f"true peak {tp:.2f} dBTP > {config.TRUE_PEAK_MAX}")
    if abs(loud - target) > config.LUFS_TOLERANCE:
        fail("E_LUFS", f"{loud:.1f} LUFS, target {target:g} ±{config.LUFS_TOLERANCE:g}")
    if abs(duration - ctx["duration"]) > 0.05:
        fail("E_DUR", f"{duration:.3f} s vs {ctx['duration']:.3f} s")
    if ranges:
        fail("E_RANGE", "; ".join(ranges[:3]))
    if synth_problems:
        fail("E_SYNTH", "; ".join(synth_problems[:3]))
    ai = ctx.get("ai") or {}
    if ai.get("kept"):
        if abs(ai.get("key_residual", 0)) > 1:
            fail("E_KEY", f"AI layer key is {ai['key_residual']:+d} semitones from the score after aligning")
        if (ai.get("repetition") or {}).get("score", 0) > REPEAT_LIMIT:
            fail("E_REPEAT", f"AI layer loops every {ai['repetition']['lag_s']} s")
    mask = ctx.get("mask")
    if mask and mask.get("margin_db_p10") is not None and mask["margin_db_p10"] < 10.0:
        fail("E_MASK", f"music only {mask['margin_db_p10']:.1f} dB under the voice in the quietest 10% "
                       f"of speech (needs ≥ 10)")
    if corr <= 0.2:
        fail("E_PHASE", f"stereo correlation {corr:.2f} ≤ 0.2")
    return {
        "metrics": {"duration_s": round(duration, 3), "lufs": round(loud, 2), "true_peak_dbtp": round(tp, 2),
                    "stereo_correlation": round(corr, 3), "silent_windows": len(silent),
                    "range_violations": len(ranges), "sections": sections,
                    **({"voice_margin_db": mask} if mask else {})},
        "not_applicable": ([] if ai.get("kept") else ["E_KEY", "E_REPEAT"]) + ([] if ctx.get("mask") else ["E_MASK"]),
        "failures": failures,
        "status": "FAIL" if failures else "PASS",
    }


def check_mp4(audio_wav: Path, video_duration: float, target: str, ceiling: float) -> dict:
    """The delivered MP4's own audio (decoded): length against the picture, loudness, true peak."""
    sr, audio = wavfile.read(audio_wav)
    audio = audio.astype(np.float32)
    if audio.ndim == 1:
        audio = np.stack([audio, audio], axis=1)
    duration = len(audio) / sr
    loud, tp = lufs(audio, sr), true_peak_db(audio)
    goal = config.TARGET_LUFS[target]
    failures = []
    if abs(duration - video_duration) > 0.05:
        failures.append({"code": "E_DUR", "detail": f"MP4 audio {duration:.3f} s vs picture {video_duration:.3f} s"})
    if abs(loud - goal) > config.LUFS_TOLERANCE:
        failures.append({"code": "E_LUFS", "detail": f"MP4 {loud:.1f} LUFS, target {goal:g}"})
    if tp > ceiling:
        failures.append({"code": "E_CLIP", "detail": f"MP4 true peak {tp:.2f} dBTP after AAC > {ceiling}"})
    return {"metrics": {"duration_s": round(duration, 3), "video_duration_s": round(video_duration, 3),
                        "lufs": round(loud, 2), "true_peak_dbtp": round(tp, 2)}, "failures": failures}
