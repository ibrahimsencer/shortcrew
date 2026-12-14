"""Environment check: one status line, a line per item to fix, full detail in out/doctor.json.

Each check names the build phase that first needs it. Missing things a later phase needs are
"later", not problems, so a fresh machine gets a clear "ready for phase N".
"""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import importlib.util
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

from . import config
from .qa.report import rel, write_json

_REQ = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([^;\s]+)")
_INSTALL = "uv pip install --python .venv/bin/python -e '.[dev]'"


@dataclass
class Check:
    name: str
    found: bool
    detail: str
    phase: int = 1  # first build phase that needs it
    fix: str = ""
    required: bool = True
    broken: bool = False  # present but wrong (e.g. hash mismatch): always a problem
    status: str = ""  # ok | problem | later | note


def _grade(c: Check) -> Check:
    if c.broken:
        c.status = "problem"
    elif c.found:
        c.status = "ok"
    elif c.phase > config.BUILD_PHASE:
        c.status = "later"
    else:
        c.status = "problem" if c.required else "note"
    return c


def _first_line(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    out = (r.stdout or r.stderr or "").strip()
    return out.splitlines()[0] if out else ""


def _tool(name: str, env: str) -> str | None:
    p = os.environ.get(env)
    return p if p and Path(p).exists() else shutil.which(name)


def _brew_or(pkg: str, otherwise: str) -> str:
    return f"brew install {pkg}" if shutil.which("brew") else otherwise


def check_python() -> Check:
    ok = sys.version_info >= (3, 11)
    return Check("python", ok, f"{platform.python_version()} ({sys.executable})", 1,
                 "" if ok else f"make a 3.12 venv: uv venv --python 3.12 .venv && {_INSTALL}")


def check_packages() -> Check:
    try:
        reqs = md.requires("cinescore") or []
    except md.PackageNotFoundError:
        return Check("packages", False, "cinescore is not installed in this Python", 1, _INSTALL)
    bad: list[str] = []
    for r in reqs:
        m = _REQ.match(r)
        if not m:
            continue
        name, want = m.groups()
        try:
            have = md.version(name)
        except md.PackageNotFoundError:
            bad.append(f"{name} missing")
            continue
        if have != want:
            bad.append(f"{name} {have} (pinned {want})")
    return Check("packages", not bad, "; ".join(bad) or f"{len(reqs)} pinned packages match", 1,
                 _INSTALL if bad else "")


def check_ffmpeg() -> Check:
    p = config.ffmpeg_exe()
    if not p:
        return Check("ffmpeg", False, "not found", 2, f"{_INSTALL}  (bundles ffmpeg) or set CINESCORE_FFMPEG")
    version = _first_line([p, "-version"]).split(" Copyright")[0]
    return Check("ffmpeg", True, f"{version} ({p})", 2)


def check_ffprobe() -> Check:
    p = _tool("ffprobe", "CINESCORE_FFPROBE")
    return Check("ffprobe", bool(p), p or "not found", 4,
                 "" if p else "phase 4 reads video info with `ffmpeg -i` instead, or set CINESCORE_FFPROBE",
                 required=False)


def check_sf2_renderer() -> Check:
    binary = _tool("fluidsynth", "CINESCORE_FLUIDSYNTH")
    modules = [m for m in ("tinysoundfont", "fluidsynth") if importlib.util.find_spec(m)]
    if binary or modules:
        return Check("sf2 renderer", True, binary or f"python module {modules[0]}", 2)
    return Check("sf2 renderer", False, "no SF2 renderer", 2,
                 "uv pip install --python .venv/bin/python --no-deps tinysoundfont==0.3.7")


def check_sfizz() -> Check:
    from .render.sfz import sfizz_exe

    p = sfizz_exe()
    return Check("sfizz_render", bool(p), p or "not found", 3,
                 "" if p else "python scripts/fetch_assets.py sfizz_render  (SF2 is used until then)", required=False)


def check_rubberband() -> Check:
    try:
        from pedalboard import time_stretch  # noqa: F401 - Rubber Band built into pedalboard
        return Check("rubberband", True, "built into pedalboard (pitch/tempo alignment of AI audio)", 5)
    except ImportError:
        return Check("rubberband", False, "pedalboard without time_stretch", 5,
                     "reinstall the pinned pedalboard (see pyproject.toml)", required=False)


def _sha256_cached(path: Path) -> str:
    cache_file = config.OUT / ".hashcache.json"
    try:
        cache = json.loads(cache_file.read_text())
    except (OSError, json.JSONDecodeError):
        cache = {}
    st = path.stat()
    key = str(path.resolve())
    hit = cache.get(key)
    if hit and hit["size"] == st.st_size and hit["mtime"] == st.st_mtime:
        return hit["sha256"]
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    cache[key] = {"size": st.st_size, "mtime": st.st_mtime, "sha256": h.hexdigest()}
    write_json(cache_file, cache)
    return h.hexdigest()


def check_assets() -> list[Check]:
    try:
        manifest = config.load_manifest()
    except (OSError, json.JSONDecodeError) as e:
        return [Check("manifest", False, f"assets/manifest.json unreadable: {e}", 1, "restore it from git",
                      broken=True)]
    out: list[Check] = []
    for aid, a in manifest["assets"].items():
        phase = int(a.get("phase", 2))
        name = f"asset {aid}"
        p = config.asset_path(a)
        if p is None or not p.exists():
            out.append(Check(name, False, f"not fetched ({a.get('license')})", phase,
                             f"python scripts/fetch_assets.py {aid}  (phase {phase})" if a.get("required", True)
                             else f"optional, large: ask the user, then python scripts/fetch_assets.py {aid} --yes",
                             required=a.get("required", True)))
            continue
        want = a.get("sha256")
        if p.is_dir() or not want:
            note = "directory" if p.is_dir() else "sha256 not pinned yet"
            out.append(Check(name, True, f"present ({note}) at {p}", phase))
            continue
        have = _sha256_cached(p)
        ok = have == want
        out.append(Check(name, ok, "sha256 ok" if ok else f"sha256 mismatch ({have[:12]}… ≠ {want[:12]}…)",
                         phase, "" if ok else f"delete {p} and fetch it again", broken=not ok))
    return out


def check_acestep_api() -> Check:
    u = urlparse(config.ACESTEP_API)
    try:
        with socket.create_connection((u.hostname or "127.0.0.1", u.port or 80), timeout=0.3):
            up = True
    except OSError:
        up = False
    return Check("acestep api", up, f"{config.ACESTEP_API} {'up' if up else 'not running'}", 5,
                 "" if up else "phase 5 starts it when a brief uses ai_layer", required=False)


def detect_device() -> str:
    if shutil.which("nvidia-smi"):
        return "cuda"
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return "mps"
    return "cpu"


def check_device(device: str) -> Check:
    detail = {"cuda": "NVIDIA GPU (CUDA)", "mps": "Apple Silicon GPU (MPS)",
              "cpu": "CPU only: ai_layer falls back to none unless --ai-device is given"}[device]
    return Check("device", True, detail, 5)


def check_disk() -> Check:
    free = shutil.disk_usage(config.ROOT).free / 1e9
    ok = free >= 15
    return Check("disk", ok, f"{free:.0f} GB free", 1,
                 "" if ok else "free some space: soundfonts, samples and renders need ~15 GB", required=False)


def run_doctor() -> dict:
    device = detect_device()
    checks = [check_python(), check_packages(), check_ffmpeg(), check_ffprobe(), check_sf2_renderer(),
              check_sfizz(), check_rubberband(), *check_assets(), check_acestep_api(), check_device(device),
              check_disk()]
    for c in checks:
        _grade(c)
    counts = {s: sum(c.status == s for c in checks) for s in ("ok", "problem", "later", "note")}
    report = {
        "build_phase": config.BUILD_PHASE,
        "device": device,
        "counts": counts,
        "problems": [c.name for c in checks if c.status == "problem"],
        "checks": [asdict(c) for c in checks],
    }
    write_json(config.OUT / "doctor.json", report)
    return report


def render_lines(report: dict, verbose: bool = False) -> list[str]:
    c = report["counts"]
    head = (f"ready for phase {report['build_phase']}" if not report["problems"]
            else f"{len(report['problems'])} problem(s): {', '.join(report['problems'])}")
    lines = [f"doctor: {head} | {c['ok']} ok · {c['later']} later · {c['note']} notes | "
             f"device {report['device']} → {rel(config.OUT / 'doctor.json')}"]
    checks = report["checks"]
    if verbose:
        lines += [f"  {ch['status']:<7} {ch['name']}: {ch['detail']}" + (f"  → {ch['fix']}" if ch["fix"] else "")
                  for ch in checks]
        return lines
    lines += [f"  FIX  {ch['name']}: {ch['fix'] or ch['detail']}" for ch in checks if ch["status"] == "problem"]
    lines += [f"  note {ch['name']}: {ch['fix'] or ch['detail']}" for ch in checks if ch["status"] == "note"]
    later = [f"{ch['name'].removeprefix('asset ')} (p{ch['phase']})" for ch in checks if ch["status"] == "later"]
    if later:
        lines.append(f"  later: {', '.join(later)}")
    return lines
