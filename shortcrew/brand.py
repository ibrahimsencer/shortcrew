"""Brand kit: everything that makes a video *yours*, as data. One folder per brand:
  brands/<name>/brand.toml   identity, voice, music map, rules
  brands/<name>/logo.svg     the real logo (never re-typed as text)
  brands/<name>/rules.md     red lines and what has worked, in plain words (the crew reads it)
  brands/<name>/taste.md     the creator's verdicts (created on first verdict; keep it private)"""
import tomllib
from pathlib import Path
from .config import ROOT

REQUIRED = ["name", "colors", "voice"]


def path(name):
    p = ROOT / "brands" / name
    if not (p / "brand.toml").exists():
        raise SystemExit(f"no brand kit: {p}/brand.toml (copy brands/curio as a starting point)")
    return p


def load(name):
    p = path(name)
    b = tomllib.loads((p / "brand.toml").read_text())
    missing = [k for k in REQUIRED if k not in b]
    if missing:
        raise SystemExit(f"{p}/brand.toml is missing: {', '.join(missing)}")
    b["_dir"] = str(p)
    logo = p / b.get("logo", "logo.svg")
    b["_logo_svg"] = logo.read_text().strip() if logo.exists() else ""
    return b


def music_for(b, mood):
    """mood name from the script -> file. Brand map first, then the shared library."""
    m = b.get("music", {})
    f = m.get(mood) or m.get("default") or mood
    for base in (Path(b["_dir"]), ROOT / "music"):
        if (base / f).exists():
            return str(base / f)
    raise SystemExit(f"music '{mood}' not found (brand map or music/)")
