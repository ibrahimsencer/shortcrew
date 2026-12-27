import json

from typer.testing import CliRunner

from cinescore import config
from cinescore.cli import app

runner = CliRunner()
EXAMPLE = str(config.ROOT / "briefs/examples/grief_to_hope.yaml")


def test_check_valid_brief_prints_one_line():
    r = runner.invoke(app, ["check", EXAMPLE])
    assert r.exit_code == 0, r.output
    assert r.output.strip().splitlines() == [
        "OK grief_to_hope | 60s | D minor | 72 bpm | 5 instruments | ai:none | youtube -14 LUFS"]


def test_check_invalid_brief(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("cue: bad\nemotion_arc: []\npalette: [kazoo]\n", encoding="utf-8")
    r = runner.invoke(app, ["check", str(bad)])
    assert r.exit_code == 1
    assert r.output.startswith(f"FAIL {bad} |")
    assert "'kazoo' is not a known instrument" in r.output
    r = runner.invoke(app, ["check", str(bad), "--json"])
    assert json.loads(r.output)["status"] == "FAIL"


def test_new_writes_a_valid_brief(tmp_path):
    r = runner.invoke(app, ["new", "my_reel_03", "--seconds", "45", "--dir", str(tmp_path)])
    assert r.exit_code == 0, r.output
    assert "OK my_reel_03 | 45s | D minor" in r.output
    assert (tmp_path / "my_reel_03.yaml").is_file()
    r = runner.invoke(app, ["new", "my_reel_03", "--dir", str(tmp_path)])
    assert r.exit_code == 1 and "exists" in r.output


def test_new_unknown_preset(tmp_path):
    r = runner.invoke(app, ["new", "x", "--preset", "nope", "--dir", str(tmp_path)])
    assert r.exit_code == 1 and "grief_to_hope" in r.output


def test_variants_unknown_target():
    r = runner.invoke(app, ["variants", "no_such_preset"])
    assert r.exit_code == 1 and "neither a brief file nor a preset" in r.output and "triumph" in r.output


def test_doctor_json(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path)
    r = runner.invoke(app, ["doctor", "--json"])
    assert r.exit_code in (0, 1)
    assert "checks" in json.loads(r.output)
