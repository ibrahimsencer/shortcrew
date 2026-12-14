"""cinescore: emotional underscore for videos. Every command prints one status line; details go to out/."""
from __future__ import annotations

import json
from pathlib import Path

import typer
import yaml

from . import config
from .brief import BriefError, brief_to_yaml, load_brief, summary
from .qa.report import rel

app = typer.Typer(add_completion=False, no_args_is_help=True, pretty_exceptions_enable=False,
                  rich_markup_mode=None, help=__doc__)

COMMERCIAL = typer.Option(config.COMMERCIAL_DEFAULT, "--commercial/--non-commercial",
                          help="Refuse non-commercial components (default on: output is meant for published, monetized videos).")


def _fail(e: BriefError, as_json: bool = False) -> None:
    if as_json:
        typer.echo(json.dumps({"status": "FAIL", "source": e.source, "problems": e.problems}, ensure_ascii=False))
    else:
        n = len(e.problems)
        typer.echo(f"FAIL {e.source} | {n} problem{'' if n == 1 else 's'}")
        for p in e.problems:
            typer.echo(f"  - {p}")
    raise typer.Exit(1)


def _brief(path: Path, commercial: bool):
    try:
        return load_brief(path, commercial=commercial)
    except BriefError as e:
        _fail(e)


def _not_yet(what: str, phase: int) -> None:
    typer.echo(f"{what}: not built yet (phase {phase})")
    raise typer.Exit(2)


@app.command()
def doctor(as_json: bool = typer.Option(False, "--json", help="Print the full report as JSON."),
           verbose: bool = typer.Option(False, "--verbose", "-v", help="List every check.")) -> None:
    """Check Python, packages, ffmpeg, renderers, assets and GPU; print what to fix."""
    from .doctor import render_lines, run_doctor

    report = run_doctor()
    if as_json:
        typer.echo(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for line in render_lines(report, verbose):
            typer.echo(line)
    raise typer.Exit(1 if report["problems"] else 0)


@app.command()
def new(cue: str = typer.Argument(..., help="Cue name, e.g. my_reel_03."),
        preset: str = typer.Option("grief_to_hope", "--preset", "-p", help="Preset in presets/."),
        video: Path | None = typer.Option(None, "--video", help="Video to score (sets duration and tempo to auto)."),
        seconds: float | None = typer.Option(None, "--seconds", help="Length when there is no video."),
        out_dir: Path = typer.Option(config.BRIEFS, "--dir", help="Where to write the brief."),
        force: bool = typer.Option(False, "--force", help="Overwrite an existing brief."),
        commercial: bool = COMMERCIAL) -> None:
    """Write briefs/<cue>.yaml from a preset. New cues are briefs, never code."""
    available = sorted(p.stem for p in config.PRESETS.glob("*.yaml"))
    src = config.PRESETS / f"{preset}.yaml"
    if not src.is_file():
        typer.echo(f"FAIL new {cue} | unknown preset '{preset}'; available: {', '.join(available)}")
        raise typer.Exit(1)
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    data.pop("description", None)
    data["cue"] = cue
    if video is not None:
        data.update(video=str(video), duration="auto", tempo="auto")
    elif seconds is not None:
        data["duration"] = seconds
    dest = out_dir / f"{cue}.yaml"
    if dest.exists() and not force:
        typer.echo(f"FAIL new {cue} | {rel(dest)} exists (use --force to overwrite)")
        raise typer.Exit(1)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(f"# from preset {preset}\n" + brief_to_yaml(data), encoding="utf-8")
    b = _brief(dest, commercial)
    typer.echo(f"NEW {rel(dest)} ({preset}) | {summary(b)}")


@app.command()
def check(target: Path = typer.Argument(..., help="A brief (.yaml) or a render (out/<cue>/final.wav)."),
          as_json: bool = typer.Option(False, "--json", help="Print the result as JSON."),
          commercial: bool = COMMERCIAL) -> None:
    """Validate a brief, or measure a render against the QA checks."""
    if target.suffix.lower() not in (".yaml", ".yml"):
        _check_audio(target, as_json)
        return
    try:
        b = load_brief(target, commercial=commercial)
    except BriefError as e:
        _fail(e, as_json)
    if as_json:
        typer.echo(json.dumps({"status": "PASS", "brief": b.model_dump(), "warnings": b.warnings},
                              ensure_ascii=False))
        return
    typer.echo(summary(b))
    for w in b.warnings:
        typer.echo(f"  ! {w}")


def _check_audio(path: Path, as_json: bool) -> None:
    from .qa.checks import run_checks

    ctx_file = path.parent / "qa_context.json"
    if not path.is_file() or not ctx_file.is_file():
        typer.echo(f"FAIL check {path} | needs a render made by cinescore run (with qa_context.json beside it)")
        raise typer.Exit(1)
    result = run_checks(path, json.loads(ctx_file.read_text(encoding="utf-8")))
    if as_json:
        typer.echo(json.dumps(result, ensure_ascii=False))
    else:
        m = result["metrics"]
        codes = ", ".join(f["code"] for f in result["failures"])
        typer.echo(f"{result['status']} {rel(path)} | {m['duration_s']:.1f}s | {m['lufs']:.1f} LUFS | "
                   f"{m['true_peak_dbtp']:.1f} dBTP" + (f" | {codes}" if codes else ""))
    raise typer.Exit(0 if result["status"] == "PASS" else 1)


AI_DEVICE = typer.Option(None, "--ai-device", help="cuda | mps | cpu. On a CPU-only machine the AI layer is "
                         "skipped unless this is given.")


def _pipeline(brief: Path, commercial: bool, stop_after: str, ai_device: str | None = None) -> None:
    from .pipeline import PipelineError, Run, summary_line

    b = _brief(brief, commercial)
    try:
        rep = Run(b, ai_device=ai_device).run(stop_after=stop_after)
    except PipelineError as e:
        typer.echo(f"FAIL {b.cue} | {e}")
        raise typer.Exit(1)
    line = summary_line(rep)
    if stop_after == "check":
        line += f" → {rel(Path(rep['outputs'].get('mp4', rep['outputs']['final'])))}"
    typer.echo(line)
    raise typer.Exit(1 if rep["status"] == "FAIL" else 0)


@app.command()
def run(brief: Path = typer.Argument(..., help="Brief to render."), commercial: bool = COMMERCIAL,
        ai_device: str = AI_DEVICE) -> None:
    """fit → compose → render → ai → mix → mux → check/repair. Stages are cached by content hash."""
    _pipeline(brief, commercial, "check", ai_device)


@app.command()
def compose(brief: Path, commercial: bool = COMMERCIAL) -> None:
    """Write the score as multi-track MIDI (out/<cue>/score.mid)."""
    _pipeline(brief, commercial, "compose")


@app.command()
def render(brief: Path, commercial: bool = COMMERCIAL) -> None:
    """Render the score with sampled instruments into per-track stems."""
    _pipeline(brief, commercial, "render")


@app.command()
def mix(brief: Path, commercial: bool = COMMERCIAL) -> None:
    """Mix and master the stems to the target loudness (out/<cue>/final.wav)."""
    _pipeline(brief, commercial, "mix")


@app.command()
def ai(brief: Path, commercial: bool = COMMERCIAL, ai_device: str = AI_DEVICE) -> None:
    """Generate the AI layer locked to the score's key and tempo (out/<cue>/ai/)."""
    _pipeline(brief, commercial, "ai", ai_device)


@app.command()
def fit(brief: Path, commercial: bool = COMMERCIAL) -> None:
    """Find the video's scene cuts and plan where each section starts (out/<cue>/fit.json)."""
    from .pipeline import PipelineError, Run

    b = _brief(brief, commercial)
    if b.video is None:
        typer.echo(f"FAIL {b.cue} | fit needs video: in the brief")
        raise typer.Exit(1)
    try:
        r = Run(b)
        r.fit()
    except PipelineError as e:
        typer.echo(f"FAIL {b.cue} | {e}")
        raise typer.Exit(1)
    t = r.timing
    starts = ", ".join(f"{x:.2f}s" for x in t.times)
    typer.echo(f"OK {b.cue} | {r.duration:.2f}s | {len(r.video_facts['cuts'])} cuts | sections at {starts} | "
               f"{t.tempo} bpm → {rel(r.dir / 'fit.json')}")


@app.command()
def variants(brief: str = typer.Argument(..., help="A brief file or a preset name (e.g. triumph)."),
             n: int = typer.Option(3, "-n", help="How many seeds."), commercial: bool = COMMERCIAL,
             ai_device: str = AI_DEVICE) -> None:
    """Render N seeds and print a short comparison table (out/<cue>/variants.json)."""
    from . import variants as v
    from .pipeline import PipelineError

    try:
        b = v.resolve(brief, commercial)
        res = v.run(b, n, ai_device)
    except BriefError as e:
        _fail(e)
    except (FileNotFoundError, PipelineError) as e:
        typer.echo(f"FAIL variants | {e}")
        raise typer.Exit(1)
    ok = sum(r["status"] == "PASS" for r in res["variants"])
    typer.echo(f"{'PASS' if ok == n else 'FAIL'} variants {b.cue} | {ok}/{n} pass → "
               f"{rel(config.OUT / b.cue / 'variants.json')}")
    typer.echo(v.table(res))
    raise typer.Exit(0 if ok == n else 1)


if __name__ == "__main__":
    app()
