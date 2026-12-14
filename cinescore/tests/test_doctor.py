import importlib.metadata as md
import json
import shutil

from cinescore import config, doctor


def test_doctor_on_this_machine(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path)
    report = doctor.run_doctor()
    names = {c["name"]: c for c in report["checks"]}
    assert names["python"]["status"] == "ok"
    assert names["packages"]["status"] == "ok", names["packages"]["detail"]
    assert report["device"] in {"cuda", "mps", "cpu"}
    assert json.loads((tmp_path / "doctor.json").read_text())["build_phase"] == config.BUILD_PHASE


def test_doctor_on_a_clean_machine(tmp_path, monkeypatch):
    """Nothing installed: doctor still runs, names each problem and gives a fix for it."""
    monkeypatch.setattr(config, "OUT", tmp_path)
    monkeypatch.setattr(config, "BUILD_PHASE", 1)
    monkeypatch.setattr(config, "ffmpeg_exe", lambda: None)
    monkeypatch.setattr(config, "ACESTEP_API", "http://127.0.0.1:9")
    monkeypatch.setattr(shutil, "which", lambda *_a, **_k: None)
    monkeypatch.setattr(config, "asset_path", lambda _a: tmp_path / "missing")

    def not_installed(_name):
        raise md.PackageNotFoundError(_name)

    monkeypatch.setattr(md, "requires", not_installed)
    for var in ("CINESCORE_FFMPEG", "CINESCORE_FFPROBE", "CINESCORE_FLUIDSYNTH", "CINESCORE_SFIZZ"):
        monkeypatch.delenv(var, raising=False)

    report = doctor.run_doctor()
    assert report["problems"] == ["packages"]
    statuses = {c["name"]: c["status"] for c in report["checks"]}
    assert statuses["ffmpeg"] == "later" and statuses["sfizz_render"] == "later"
    for c in report["checks"]:
        if c["status"] in ("problem", "later"):
            assert c["fix"], c["name"]
    lines = doctor.render_lines(report)
    assert lines[0].startswith("doctor: 1 problem(s): packages")
    assert any(line.startswith("  FIX  packages: uv pip install") for line in lines)
