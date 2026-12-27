"""SF2 renderer: each MIDI track rendered to its own stereo stem with tinysoundfont (sampled, offline).

TinySoundFont has no sustain pedal, so CC64 is applied here: note-offs wait while the pedal is down.
A note the soundfont has no sample for is counted (QA turns that into E_SYNTH).
"""
from __future__ import annotations

from pathlib import Path

import mido
import numpy as np

RENDERER = "sf2:tinysoundfont"


def midi_events(path: Path) -> dict[int, list[tuple[float, mido.Message]]]:
    """Channel -> [(seconds, message)], tempo map applied."""
    out: dict[int, list] = {}
    now = 0.0
    for msg in mido.MidiFile(path):
        now += msg.time
        if not msg.is_meta and hasattr(msg, "channel"):
            out.setdefault(msg.channel, []).append((now, msg))
    return out


def render_channel(events, soundfont: Path, sr: int, n_samples: int, drums: bool) -> tuple[np.ndarray, int, int]:
    """Returns (stereo float32 [n, 2], notes played, notes without samples)."""
    import tinysoundfont

    synth = tinysoundfont.Synth(samplerate=sr)
    sfid = synth.sfload(str(soundfont))
    program = next((m.program for _, m in events if m.type == "program_change"), 0)
    synth.program_select(0, sfid, 0, 0 if drums else program, is_drums=drums)
    audio = np.zeros((n_samples, 2), dtype=np.float32)
    pos = 0
    pedal = False
    held: set[int] = set()
    played = missing = 0
    for t, msg in events:
        target = min(n_samples, int(round(t * sr)))
        if target > pos:
            audio[pos:target] = np.frombuffer(synth.generate(target - pos), dtype=np.float32).reshape(-1, 2)
            pos = target
        if pos >= n_samples:
            break
        if msg.type == "note_on" and msg.velocity > 0:
            played += 1
            held.discard(msg.note)
            if not synth.noteon(0, msg.note, msg.velocity):
                missing += 1
        elif msg.type in ("note_off", "note_on"):
            if pedal:
                held.add(msg.note)
            else:
                synth.noteoff(0, msg.note)
        elif msg.type == "control_change":
            if msg.control == 64:
                pedal = msg.value >= 64
                if not pedal:
                    for note in held:
                        synth.noteoff(0, note)
                    held.clear()
            elif msg.control in (7, 10, 11):
                synth.control_change(0, msg.control, msg.value)
    if pos < n_samples:
        audio[pos:] = np.frombuffer(synth.generate(n_samples - pos), dtype=np.float32).reshape(-1, 2)
    return audio, played, missing


def render(midi_path: Path, parts: list[dict], soundfont: Path, sr: int, duration: float,
           stem_dir: Path) -> dict:
    """Render every part to stem_dir/<part>.wav. Returns per-stem facts for the report."""
    from scipy.io import wavfile

    if not soundfont.is_file():
        raise FileNotFoundError(f"soundfont missing: {soundfont}")
    n = int(round(duration * sr))
    by_channel = midi_events(midi_path)
    stem_dir.mkdir(parents=True, exist_ok=True)
    stems = {}
    for part in parts:
        audio, played, missing = render_channel(by_channel.get(part["channel"], []), soundfont, sr, n,
                                                part.get("drums", False))
        path = stem_dir / f"{part['name']}.wav"
        wavfile.write(path, sr, audio)
        rms = float(np.sqrt(np.mean(audio ** 2))) if audio.size else 0.0
        stems[part["name"]] = {"path": str(path), "notes": played, "missing_samples": missing,
                               "rms_db": round(20 * np.log10(max(rms, 1e-12)), 1)}
    return {"renderer": RENDERER, "soundfont": soundfont.name, "sample_rate": sr, "stems": stems}
