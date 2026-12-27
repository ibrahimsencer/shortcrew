"""Several seeds of one brief, side by side: same arc, key and palette; a new motif, voicings and
humanising per seed. Each variant is a full run (cached like any cue) under out/<cue>/variants/."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from . import config
from .brief import Brief, load_brief, validate_brief
from .pipeline import Run, summary_line
from .qa.report import write_json


def resolve(target: str, commercial: bool) -> Brief:
    """A brief file, or a preset name (presets/<name>.yaml, cue = the preset name)."""
    p = Path(target)
    if p.is_file():
        return load_brief(p, commercial=commercial)
    preset = config.PRESETS / f"{target}.yaml"
    if not preset.is_file():
        names = ", ".join(sorted(x.stem for x in config.PRESETS.glob("*.yaml")))
        raise FileNotFoundError(f"'{target}' is neither a brief file nor a preset ({names})")
    data = yaml.safe_load(preset.read_text(encoding="utf-8"))
    data.pop("description", None)
    data = {"cue": target, **data}
    return validate_brief(data, source=preset, base_dirs=[Path.cwd(), config.ROOT], commercial=commercial)


def run(brief: Brief, n: int, ai_device: str | None = None) -> dict:
    root = config.OUT / brief.cue / "variants"
    rows, seen, skipped = [], set(), []
    seed = brief.seed - 1
    while len(rows) < n and seed < brief.seed + 4 * n:
        seed += 1
        b = brief.model_copy(update={"cue": f"{brief.cue}_s{seed}", "seed": seed})
        run_ = Run(b, out_root=root, ai_device=ai_device)
        run_.compose()
        motif = json.dumps(run_.score["motif"]["steps"])
        if motif in seen:  # same motif as an earlier variant: not a real alternative
            skipped.append(seed)
            continue
        seen.add(motif)
        rep = run_.run()
        score = json.loads((root / b.cue / "score.json").read_text())
        m = rep["metrics"].get("mp4", rep["metrics"])
        rows.append({
            "seed": seed, "status": rep["status"], "lufs": m.get("lufs"), "dbtp": m.get("true_peak_dbtp"),
            "motif": score["motif"]["steps"],
            "carriers": [s["carrier"] for s in score["sections"]],
            "arc_db": [s["rms_db"] for s in rep["metrics"].get("sections", [])],
            "fixes": len(rep["fixes"]), "failures": [f["code"] for f in rep["failures"]],
            "line": summary_line(rep), "out": rep["outputs"].get("mp4", rep["outputs"]["final"]),
        })
    out = {"cue": brief.cue, "n": n, "variants": rows, "skipped_same_motif": skipped}
    write_json(config.OUT / brief.cue / "variants.json", out)
    return out


def table(res: dict) -> str:
    lines = [f"{'seed':>5}  {'status':6} {'LUFS':>6} {'dBTP':>5}  motif          arc (dB per section)"]
    for r in res["variants"]:
        motif = " ".join(map(str, r["motif"])) if isinstance(r["motif"], list) else str(r["motif"])
        arc = " ".join(f"{x:.0f}" for x in r["arc_db"])
        lines.append(f"{r['seed']:>5}  {r['status']:6} {r['lufs']:>6.1f} {r['dbtp']:>5.1f}  {motif:<14} {arc}"
                     + (f"  {','.join(r['failures'])}" if r["failures"] else ""))
    return "\n".join(lines)
