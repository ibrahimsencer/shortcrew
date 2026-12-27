"""Failure code -> deterministic fix. The pipeline applies these, re-checks, at most config.REPAIR_BUDGET times."""
from __future__ import annotations

# Which stage each fix re-runs from: "compose" > "render" > "mix" (later stages re-run too).
FIXES = {
    "E_CLIP": ("mix", "reduce pre-limiter gain 2 dB, re-master"),
    "E_LUFS": ("mix", "renormalize"),
    "E_DUR": ("mix", "re-master to the exact length (trim with fade / extend the last chord)"),
    "E_PHASE": ("mix", "narrow the reverb width"),
    "E_MASK": ("mix", "duck the music 4 dB deeper under the voice"),
    "E_KEY": ("ai", "regenerate the AI layer with a new seed"),
    "E_REPEAT": ("ai", "regenerate the AI layer with a new seed"),
    "E_RANGE": ("compose", "re-compose with octave-folded phrases"),
    "E_SILENT": ("render", "re-render with the fallback renderer (SFZ -> SF2)"),
    "E_SYNTH": ("render", "switch SFZ -> SF2"),
}
ORDER = {"compose": 0, "render": 1, "ai": 2, "mix": 3, "mux": 4}


def plan(failures: list[dict], state: dict) -> tuple[str | None, list[str], str | None]:
    """Returns (stage to re-run from, fixes described, stop reason or None). Mutates state params."""
    stage, notes = None, []
    for f in failures:
        code = f["code"]
        if code not in FIXES:
            return None, notes, f"{code}: no automatic fix"
        where, what = FIXES[code]
        if code == "E_CLIP":
            state["mix"]["pre_gain_db"] -= 2.0
            state["mix"]["ceiling_db"] = state["mix"].get("ceiling_db", -1.0) - 0.5  # AAC overshoots a little
        elif code in ("E_KEY", "E_REPEAT"):
            state["ai_seed_offset"] = state.get("ai_seed_offset", 0) + 10
        elif code == "E_MASK":
            state["mix"]["duck_db"] = min(30.0, state["mix"].get("duck_db", 18.0) + 4.0)
        elif code == "E_PHASE":
            state["mix"]["reverb_width"] = round(state["mix"]["reverb_width"] * 0.6, 2)
        elif code in ("E_SILENT", "E_SYNTH"):
            if state["renderer"] == "sfz":
                state["renderer"] = "sf2"
            else:
                return None, notes, f"{code}: already on the SF2 fallback ({f['detail']})"
        notes.append(f"{code}: {what}")
        if stage is None or ORDER[where] < ORDER[stage]:
            stage = where
    return stage, notes, None
