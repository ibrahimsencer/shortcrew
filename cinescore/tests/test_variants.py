"""Phase 6: the six presets and `cinescore variants`."""
import json

import pytest
from typer.testing import CliRunner

from cinescore import config, variants
from cinescore.cli import app
from cinescore.pipeline import Run

PRESETS = ["grief_to_hope", "tension_build", "nostalgia", "triumph", "dizi_hicaz_dram", "lofi_calm"]


@pytest.fixture
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path)
    return tmp_path


def test_all_six_presets_exist_and_validate():
    assert sorted(PRESETS) == sorted(p.stem for p in config.PRESETS.glob("*.yaml"))
    for name in PRESETS:
        b = variants.resolve(name, commercial=True)
        assert b.cue == name and not b.warnings, (name, b.warnings)


@pytest.mark.parametrize("name", PRESETS)
def test_each_preset_composes_with_a_reused_motif(out, name):
    r = Run(variants.resolve(name, commercial=True))
    r.compose()
    sections = {s["section"] for s in r.score["statements"]}
    assert len(sections) >= 3, (name, r.score["statements"][:3])


def test_variants_are_distinct_and_pass(out):
    res = variants.run(variants.resolve("lofi_calm", commercial=True), 2)
    rows = res["variants"]
    assert [r["status"] for r in rows] == ["PASS", "PASS"]
    assert rows[0]["motif"] != rows[1]["motif"]
    assert json.loads((out / "lofi_calm" / "variants.json").read_text())["n"] == 2
    assert "seed" in variants.table(res)


def test_variants_cli_on_a_preset(out):
    r = CliRunner().invoke(app, ["variants", "tension_build", "-n", "2"])
    assert r.exit_code == 0, r.output
    assert r.output.startswith("PASS variants tension_build | 2/2 pass")
