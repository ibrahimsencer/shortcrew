"""Per-part stems, sample-aligned to the cue length. Each part goes to SFZ (VSCO via sfizz) when the
library covers it, otherwise to SF2; notes outside the SFZ ranges are filled in from SF2 too.
If sfizz or VSCO is missing the whole render falls back to SF2 automatically."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from . import sf2, sfz


def render(midi_path: Path, parts: list[dict], soundfont: Path, sr: int, duration: float, stem_dir: Path,
           use_sfz: bool = True) -> dict:
    n = int(round(duration * sr))
    stem_dir.mkdir(parents=True, exist_ok=True)
    sfz_ok = use_sfz and sfz.available()
    events = sf2.midi_events(midi_path)

    def one(part: dict) -> tuple[str, dict]:
        audio, rest, used = (sfz.render_part(midi_path, part, sr, n) if sfz_ok and not part.get("drums")
                             else (None, None, []))
        engines = []
        played = missing = 0
        if audio is not None:
            engines.append(sfz.RENDERER)
            played = sum(1 for _, m in events.get(part["channel"], [])
                         if m.type == "note_on" and m.velocity > 0 and m.note not in rest)
        if audio is None or rest:
            ev = events.get(part["channel"], [])
            if audio is not None:  # only the notes SFZ could not play
                ev = [(t, m) for t, m in ev if m.type not in ("note_on", "note_off") or m.note in rest]
            a2, p2, miss = sf2.render_channel(ev, soundfont, sr, n, part.get("drums", False))
            audio = a2 if audio is None else audio + a2
            played, missing = played + p2, missing + miss
            engines.append(sf2.RENDERER)
        path = stem_dir / f"{part['name']}.wav"
        wavfile.write(path, sr, audio.astype(np.float32))
        rms = float(np.sqrt(np.mean(audio ** 2))) if audio.size else 0.0
        return part["name"], {"path": str(path), "notes": played, "missing_samples": missing,
                              "rms_db": round(20 * np.log10(max(rms, 1e-12)), 1), "renderer": "+".join(engines),
                              "sfz": used}

    with ThreadPoolExecutor(max_workers=4) as pool:
        stems = dict(pool.map(one, parts))
    engines = sorted({e for st in stems.values() for e in st["renderer"].split("+")})
    return {"renderer": "+".join(engines), "sfz_available": sfz.available(), "sfz_used": sfz_ok,
            "soundfont": soundfont.name, "sample_rate": sr, "stems": stems}
