# cinescore: rules for Claude

Emotional, TV-drama / film-quality underscore for the user's videos. Engine A writes a real score
(MIDI) and renders it with sampled instruments; Engine B (optional) adds AI texture. Never ship raw
synth beeps: if a render would use pure oscillators, fail instead.

## Hard rules (token economy + reliability)

1. **Never** print or read binary/audio/MIDI files. Inspect them only through `cinescore check --json`.
2. All commands print **one-line status** by default; details go to `out/<cue>/report.json`. Use `--verbose` only when debugging a specific failure.
3. Logs: read with `tail -n 40`, never whole files.
4. Tests: `pytest -q -x`. Fix the first failure, rerun only that test, then the full suite once.
5. Do not re-read files you have not changed. Do not rewrite whole files to change a few lines; use targeted edits.
6. **Repair budget:** max 2 attempts per failure. After that, stop, write `FAILURE.md` (cause, what was tried, the next suggested step) and report to the user in ≤5 lines.
7. Large downloads (models, soundfonts > 100 MB): print size and ask the user before downloading.
8. Pin all dependency versions (`pyproject.toml` for direct deps, `requirements.lock` for the full set). Verify every download by SHA-256 (hashes live in `assets/manifest.json`).
9. Content comes from YAML briefs, not new code. To create a new cue, write a brief; never write cue-specific Python.
10. Licenses: record each asset's/model's license in `assets/manifest.json`. Mark anything non-commercial (e.g. MusicGen weights, CC-BY-NC) as `commercial: false`. `--commercial` is the default (meant for published, monetized videos) and must refuse non-commercial components.

## Setup

- Python 3.11+ in `.venv`: `pip install -e '.[dev]'` (or `uv pip install -e '.[dev]'`). Tests: `.venv/bin/pytest -q -x`.
- Instruments: `python scripts/fetch_assets.py vsco2_ce` (VSCO 2 CE, CC0, ~630 MB, SHA-checked) and `sfizz_render`.
  Without them it falls back to a General MIDI SoundFont (sounds more artificial).
- SF2 renderer: `tinysoundfont`, installed with `--no-deps` (its pyaudio dep needs portaudio).
- ffmpeg comes from the pinned `imageio-ffmpeg` package (`config.ffmpeg_exe()`), or `CINESCORE_FFMPEG`.
- Optional AI layer: a local ACE-Step 1.5 API on port 8001 (MIT weights). Tests use recorded stand-in takes; the
  live one needs `CINESCORE_LIVE_AI=1`.

## Workflow

- When the user describes a scene in words, write a brief (format in README.md), run `cinescore run`,
  and return only the one-line summary and the output path.
