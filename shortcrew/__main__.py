"""shortcrew: a film crew for short videos that learns your taste.

  python -m shortcrew doctor                        check tools and models
  python -m shortcrew new <brand> <id>              start a project from the format's example script
  python -m shortcrew illustrate <script.json>      generate missing illustrations (local Z-Image)
  python -m shortcrew stills <script.json> t1 t2..  voice + mix + preview frames (fast look before a full render)
  python -m shortcrew make <script.json>            voice -> mix -> render -> quality check -> scorecard
  python -m shortcrew check <video> [script.json]   quality check only
  python -m shortcrew verdict <project-dir> liked|disliked|published "your words"
  python -m shortcrew report                        projects/REPORT.md
Steps can be run alone: voice, mix, render."""
import json, os, shutil, subprocess, sys
from pathlib import Path

# re-run inside the core environment if this interpreter lacks the core packages
try:
    import numpy, imageio_ffmpeg, playwright, faster_whisper  # noqa: F401
except ImportError:
    from .config import CFG
    py = CFG["python_core"]
    if os.path.exists(py) and os.path.realpath(py) != os.path.realpath(sys.executable):
        os.execv(py, [py, "-m", "shortcrew"] + sys.argv[1:])
    sys.exit(f"core environment missing ({py}). Run scripts/setup.sh or set python_core in shortcrew.local.toml")

from .config import CFG, ROOT
from . import pipeline as P
from .quality import check as Q, taste as T


def doctor():
    def row(ok, name, hint=""): print(("  ok  " if ok else "  --  ") + name + ("" if ok else f"   → {hint}"))
    print("shortcrew doctor")
    row(True, f"core python {sys.version.split()[0]}")
    row(os.path.exists(CFG["python_tts"]), "tts python", "set python_tts")
    km = os.path.expanduser(CFG["kokoro_models"])
    row(os.path.exists(os.path.join(km, "kokoro-v1.0.onnx")), "kokoro models", f"download kokoro-v1.0.onnx + voices-v1.0.bin into {km}")
    row(bool(P.chrome()) or bool(CFG["chrome"]), "headless chrome", "playwright install chromium-headless-shell")
    row(bool(CFG["python_image"]) and os.path.exists(CFG["python_image"]), "image generation (optional)", "set python_image to an mflux env")
    row(any((ROOT / "music").glob("*.m4a")) or any((ROOT / "music").glob("*.wav")), "music library", "add tracks to music/")


def new(brand, vid):
    d = Path(CFG["projects"]) / brand / vid; d.mkdir(parents=True, exist_ok=True)
    ex = json.loads((ROOT / "formats/narrated-illustration/example.json").read_text())
    ex.update(brand=brand, id=vid); (d / "script.json").write_text(json.dumps(ex, ensure_ascii=False, indent=1))
    print("project:", d / "script.json")


def main(a):
    if not a or a[0] in ("-h", "--help", "help"): print(__doc__); return
    cmd = a[0]
    if cmd == "doctor": return doctor()
    if cmd == "new": return new(a[1], a[2])
    if cmd == "report": print("wrote", T.report()); return
    if cmd == "verdict":
        c = T.verdict(a[1], a[2], a[3] if len(a) > 3 else ""); print(f"{c['brand']}/{c['id']}: {T.VERDICTS[a[2]]} → brands/{c['brand']}/taste.md")
        print("wrote", T.report()); return
    if cmd == "check":
        s = json.loads(Path(a[2]).read_text()) if len(a) > 2 else None
        r = Q.run(a[1], s); sys.exit(1 if r["errors"] else 0)
    j = P.Job(a[1])
    if cmd == "illustrate": return P.illustrate(j)
    if cmd in ("voice", "mix", "render"): return getattr(P, cmd)(j)
    if cmd == "stills":
        if not (j.work / "timeline.json").exists(): P.voice(j); P.mix(j)
        return P.render(j, stills=[float(t) for t in a[2:]] or [0, 2, 5])
    if cmd == "make":
        P.voice(j); P.mix(j); P.render(j)
        r = Q.run(str(j.out), j.s, outdir=str(j.work / "check"), music_stem=str(j.work / "music.wav"))
        (j.work / "check.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
        T.open_card(j.dir, j.s["brand"], j.s["id"], r); T.report()
        print(f"scorecard: {j.dir / 'scorecard.json'}  (next: critic agent, then your verdict)")
        sys.exit(1 if r["errors"] else 0)
    print(__doc__)


main(sys.argv[1:])
