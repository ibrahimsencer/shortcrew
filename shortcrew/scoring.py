"""Composed music beds from cinescore (cinescore/), fitted to the video's length.

A script's "music" can name a library bed ("sparse_piano") or a cinescore preset ("cinescore:grief_to_hope").
cinescore writes a real score for that exact length (sections, motif, an ending that lands on the last frame)
and renders it with sampled orchestral instruments. It runs in its own environment (config python_music).
"""
import subprocess
from pathlib import Path

from .config import CFG, ROOT

CINESCORE = ROOT / "cinescore"


def is_composed(mood):
    return isinstance(mood, str) and mood.startswith("cinescore:")


def compose_bed(mood, seconds, work):
    """'cinescore:<preset>' -> path of a WAV exactly `seconds` long."""
    preset = mood.split(":", 1)[1].strip()
    py = CFG["python_music"]
    if not Path(py).exists():
        raise SystemExit(f"cinescore is not set up ({py} missing): see cinescore/README.md, "
                         "or pick a library bed in music/")
    cue = "shortcrew_" + Path(work).parent.name.replace("-", "_")
    brief_dir = Path(work) / "cinescore"
    brief_dir.mkdir(parents=True, exist_ok=True)
    for args in (["new", cue, "--preset", preset, "--seconds", f"{seconds:.2f}", "--dir", str(brief_dir), "--force"],
                 ["run", str(brief_dir / f"{cue}.yaml")]):
        r = subprocess.run([py, "-m", "cinescore", *args], cwd=CINESCORE, capture_output=True, text=True)
        print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-300:], flush=True)
        if r.returncode:
            raise SystemExit(f"cinescore {args[0]} failed: see {CINESCORE / 'out' / cue / 'report.json'}")
    return str(CINESCORE / "out" / cue / "final.wav")
