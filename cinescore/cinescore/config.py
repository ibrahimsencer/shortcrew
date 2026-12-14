"""Paths, defaults, loudness targets and the licence guard shared by every stage."""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("CINESCORE_OUT", ROOT / "out"))
ASSETS = ROOT / "assets"
MANIFEST = ASSETS / "manifest.json"
PRESETS = ROOT / "presets"
BRIEFS = ROOT / "briefs"

# Last build phase that passed its acceptance check. doctor reports needs of later phases as "later".
BUILD_PHASE = 6

SAMPLE_RATE = 48_000
TRUE_PEAK_MAX = -1.0  # dBTP
LUFS_TOLERANCE = 1.0  # LU
TARGET_LUFS = {"youtube": -14.0, "reels": -14.0, "podcast_bed": -23.0, "web": -16.0}
REPAIR_BUDGET = 2

# Output is meant for monetized videos: refuse non-commercial components unless --non-commercial is given.
COMMERCIAL_DEFAULT = True
# ai_layer -> manifest components it needs (checked by the licence guard).
AI_LAYER_COMPONENTS = {
    "none": [],
    "texture": ["acestep_v15"],
    "full": ["acestep_v15"],
    "reorchestrate": ["musicgen_melody"],
}
ACESTEP_API = os.environ.get("CINESCORE_ACESTEP_API", "http://127.0.0.1:8001")

# Emotion vocabulary for emotion_arc. Phase 2 gives every feel a harmony table (a test enforces it).
FEELS = {
    "calm": "still, settled, little motion",
    "fragile": "thin texture, exposed solo line, hesitant",
    "grief": "heavy, low, slow minor harmony, pedal tones",
    "longing": "suspensions, reaching melody, unresolved",
    "nostalgia": "warm major with 9ths and maj7, slow arpeggios",
    "warmth": "close-voiced major, gentle movement",
    "mystery": "modal ambiguity, sparse, open fifths",
    "tension": "chromatic bass descent, two-note ostinato, low tremolo",
    "dread": "dark low register, dissonant pedal",
    "hope": "lift to the relative major, rising line",
    "rise": "building density and register, crescendo",
    "triumph": "full orchestra, major, horn call",
    "release": "thinning out after a peak, resolving",
    "resolve": "cadence and closure on the tonic",
}


def ffmpeg_exe() -> str | None:
    """ffmpeg from CINESCORE_FFMPEG, PATH, or the pinned imageio-ffmpeg wheel (no Homebrew needed)."""
    env = os.environ.get("CINESCORE_FFMPEG")
    if env and Path(env).exists():
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # package missing or its binary not present
        return None


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def asset_path(entry: dict) -> Path | None:
    if entry.get("local_dir"):
        return Path(os.path.expandvars(os.path.expanduser(entry["local_dir"])))
    if entry.get("path"):
        return ASSETS / entry["path"]
    return None


def license_problems(components: list[str], *, commercial: bool = COMMERCIAL_DEFAULT,
                     manifest: dict | None = None) -> tuple[list[str], list[str]]:
    """(errors, warnings) for using these components. Errors only in commercial mode."""
    if not components or not commercial:
        return [], []
    assets = (manifest or load_manifest())["assets"]
    errors: list[str] = []
    warnings: list[str] = []
    for cid in components:
        entry = assets.get(cid)
        if entry is None:
            errors.append(f"{cid}, which is not in assets/manifest.json (licence unknown)")
        elif entry.get("commercial") is False:
            errors.append(f"{cid}, whose licence ({entry.get('license')}) is non-commercial")
        elif entry.get("commercial") is not True or not entry.get("verified"):
            warnings.append(f"{cid}: licence not verified yet ({entry.get('license')}); checked before first use")
    return errors, warnings
