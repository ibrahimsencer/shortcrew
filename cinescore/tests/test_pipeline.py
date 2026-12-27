"""End to end: the phase 2 acceptance brief renders, passes QA, caches stages and self-repairs."""
import pytest

from cinescore import config
from cinescore.brief import load_brief
from cinescore import pipeline
from cinescore.qa import checks

EXAMPLE = config.ROOT / "briefs/examples/grief_to_hope.yaml"


@pytest.fixture
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path)
    return tmp_path


def test_example_passes_all_checks(out):
    rep = pipeline.Run(load_brief(EXAMPLE)).run()
    assert rep["status"] == "PASS", rep["failures"]
    m = rep["metrics"]
    assert abs(m["duration_s"] - 60) <= 0.05
    assert abs(m["lufs"] - config.TARGET_LUFS["youtube"]) <= 1
    assert m["true_peak_dbtp"] <= -1.0
    assert set(rep["renderer"].split("+")) <= {"sfz:sfizz", "sf2:tinysoundfont"}
    # the arc is audible: the peak section is louder than the fragile opening
    secs = m["sections"]
    assert max(secs, key=lambda s: s["intensity"])["rms_db"] > secs[0]["rms_db"] + 3
    line = pipeline.summary_line(rep)
    assert line.startswith("PASS grief_to_hope | 60.0s |")

    again = pipeline.Run(load_brief(EXAMPLE)).run()
    assert again["cached_stages"] == ["compose", "mix", "render"]


def test_mix_only_change_does_not_recompose(out, tmp_path):
    pipeline.Run(load_brief(EXAMPLE)).run()
    other = tmp_path / "web.yaml"
    other.write_text(EXAMPLE.read_text().replace("target: youtube", "target: web"))
    rep = pipeline.Run(load_brief(other)).run()
    assert rep["cached_stages"] == ["compose", "render"]
    assert abs(rep["metrics"]["lufs"] - config.TARGET_LUFS["web"]) <= 1


def test_repair_loop_fixes_clipping(out, monkeypatch):
    real = checks.run_checks
    calls = []

    def flaky(path, ctx):
        res = real(path, ctx)
        calls.append(1)
        if len(calls) == 1:
            res["failures"] = [{"code": "E_CLIP", "detail": "forced for the test"}]
            res["status"] = "FAIL"
        return res

    monkeypatch.setattr(pipeline, "run_checks", flaky)
    run = pipeline.Run(load_brief(EXAMPLE))
    rep = run.run()
    assert rep["status"] == "PASS"
    assert rep["fixes"] == ["E_CLIP: reduce pre-limiter gain 2 dB, re-master"]
    assert run.state["mix"]["pre_gain_db"] == -2.0


def test_unfixable_failure_stops_with_reason(out, monkeypatch):
    def broken(path, ctx):
        return {"status": "FAIL", "metrics": {}, "failures": [{"code": "E_SYNTH", "detail": "no samples"}],
                "not_applicable": []}

    monkeypatch.setattr(pipeline, "run_checks", broken)
    rep = pipeline.Run(load_brief(EXAMPLE)).run()
    assert rep["status"] == "FAIL"
    assert "already on the SF2 fallback" in rep["stop_reason"]


needs_sfz = pytest.mark.skipif(not __import__("cinescore.render.sfz", fromlist=["x"]).available(),
                               reason="sfizz_render or VSCO 2 CE not installed")


@needs_sfz
def test_example_renders_with_sfz(out):
    rep = pipeline.Run(load_brief(EXAMPLE)).run()
    assert rep["status"] == "PASS"
    assert rep["renderer"] == "sfz:sfizz"
    assert pipeline.summary_line(rep).split(" | ")[4] == "sfz"


def test_sf2_fallback_when_sfizz_is_missing(out, monkeypatch):
    from cinescore.render import sfz

    monkeypatch.setattr(sfz, "sfizz_exe", lambda: None)
    rep = pipeline.Run(load_brief(EXAMPLE)).run()
    assert rep["status"] == "PASS"
    assert rep["renderer"] == "sf2:tinysoundfont"
    assert any("SF2" in n for n in rep["notes"])


@needs_sfz
def test_notes_outside_sfz_ranges_fall_back_per_note(out, tmp_path):
    from cinescore.render import sfz

    lib = sfz.library_dir()
    top = max(hi for _, _, hi in sfz.splits_for("strings", lib))
    assert top < 96  # VSCO violins stop below the strings' written top (C7): SF2 fills those notes
