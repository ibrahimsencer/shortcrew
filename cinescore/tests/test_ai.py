"""Phase 5: AI layer. ACE-Step itself is slow (minutes), so these tests stand in a recorded take made
from Engine A's own strings stem (real sampled audio, shifted/looped as each case needs). One opt-in
live test talks to the local ACE-Step server: CINESCORE_LIVE_AI=1 pytest tests/test_ai.py -k live."""
import os
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from cinescore import config, pipeline
from cinescore.ai import acestep, align
from cinescore.brief import BriefError, load_brief

EXAMPLE = config.ROOT / "briefs/examples/grief_to_hope.yaml"
SR = config.SAMPLE_RATE


@pytest.fixture
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path / "out")
    monkeypatch.setattr(acestep, "available", lambda: True)
    return tmp_path


def _brief(tmp_path, mode="texture"):
    text = EXAMPLE.read_text().replace("ai_layer: none", f"ai_layer: {mode}")
    p = tmp_path / "b.yaml"
    p.write_text(text)
    return load_brief(p)


@pytest.fixture(scope="module")
def bed(tmp_path_factory):
    """60 s of the example's own strings pad (D minor), rendered once."""
    import cinescore.config as c
    d = tmp_path_factory.mktemp("bed")
    old = c.OUT
    c.OUT = d
    try:
        pipeline.Run(load_brief(EXAMPLE)).run(stop_after="render")
    finally:
        c.OUT = old
    sr, a = wavfile.read(d / "grief_to_hope" / "stems" / "strings_pad.wav")
    return a.astype(np.float32)


def _fake(audio_for_attempt):
    calls = []

    def gen(prompt, key, bpm, duration, seed, out: Path):
        calls.append({"prompt": prompt, "key": key, "bpm": bpm, "seed": seed})
        wavfile.write(out, SR, audio_for_attempt(len(calls) - 1, int(duration * SR)))
        return {"model": "fake-take", "seconds": 0.0, "seed": seed}
    return gen, calls


def _fit(a, n):
    reps = int(np.ceil(n / len(a)))
    return np.concatenate([a] * reps)[:n]


def test_texture_in_key_is_kept_and_checked(out, bed, monkeypatch):
    gen, calls = _fake(lambda i, n: _fit(bed, n))
    monkeypatch.setattr(acestep, "generate", gen)
    rep = pipeline.Run(_brief(out)).run()
    assert rep["status"] == "PASS", rep["failures"]
    assert rep["renderer"].endswith("+acestep:texture")
    assert "E_KEY" not in rep["not_applicable"] and "E_REPEAT" not in rep["not_applicable"]
    assert len(calls) == 1 and "no drums" in calls[0]["prompt"] and calls[0]["key"] == "D minor"
    assert "sfz+acestep:texture" in pipeline.summary_line(rep) or "sf2+acestep:texture" in pipeline.summary_line(rep)


def test_off_key_take_is_shifted(out, bed, monkeypatch):
    from pedalboard import time_stretch
    up = time_stretch(bed.T, SR, stretch_factor=1.0, pitch_shift_in_semitones=1.0).T
    gen, _ = _fake(lambda i, n: _fit(up, n))
    monkeypatch.setattr(acestep, "generate", gen)
    rep = pipeline.Run(_brief(out)).run()
    ai = rep["ai"]
    assert ai["kept"] and ai["attempts"][0]["shift"] == -1 and abs(ai["key_residual"]) <= 1


def test_far_key_regenerates_then_falls_back(out, bed, monkeypatch):
    from pedalboard import time_stretch
    far = time_stretch(bed.T, SR, stretch_factor=1.0, pitch_shift_in_semitones=4.0).T
    gen, calls = _fake(lambda i, n: _fit(far, n))
    monkeypatch.setattr(acestep, "generate", gen)
    rep = pipeline.Run(_brief(out)).run()
    assert len(calls) == 3 and len({c["seed"] for c in calls}) == 3     # 1 take + 2 regenerations
    assert rep["status"] == "PASS" and not rep["ai"]["kept"]
    assert any("fell back to none" in n for n in rep["notes"])
    assert "acestep" not in rep["renderer"]


def test_looping_take_is_rejected(out, bed, monkeypatch):
    seg = bed[20 * SR:24 * SR]
    gen, calls = _fake(lambda i, n: _fit(seg, n) if i == 0 else _fit(bed, n))
    monkeypatch.setattr(acestep, "generate", gen)
    rep = pipeline.Run(_brief(out)).run()
    first = rep["ai"]["attempts"][0]
    assert any("loops every" in p for p in first["problems"])
    assert rep["ai"]["kept"] and len(calls) == 2


def test_repetition_score_separates_loops(bed):
    x = align._mono(bed, SR)
    assert align.repetition(x)["score"] < align.REPEAT_LIMIT
    assert align.repetition(align._mono(_fit(bed[30 * SR:34 * SR], 40 * SR), SR))["score"] > align.REPEAT_LIMIT


def test_key_estimate_and_relative_keys(bed):
    k = align.estimate_key(align._mono(bed, SR))
    assert k["name"] in ("D minor", "F major")            # a pad alone may read as the relative major
    assert align.key_distance(k["pc"], k["mode"], 2, "minor") == 0
    assert align.key_distance(5, "major", 2, "minor") == 0   # F major = relative of D minor
    assert align.key_distance(9, "minor", 2, "minor") == 5


def test_cpu_only_skips_ai_with_a_notice(out, monkeypatch):
    import cinescore.doctor as d
    monkeypatch.setattr(d, "detect_device", lambda: "cpu")
    monkeypatch.setattr(acestep, "generate", lambda *a, **k: pytest.fail("must not generate on CPU"))
    rep = pipeline.Run(_brief(out)).run()
    assert rep["status"] == "PASS" and any("no GPU" in n for n in rep["notes"])


def test_api_down_skips_ai_with_a_notice(out, monkeypatch):
    monkeypatch.setattr(acestep, "available", lambda: False)
    rep = pipeline.Run(_brief(out)).run()
    assert rep["status"] == "PASS" and any("not running" in n for n in rep["notes"])


def test_ai_layer_is_cached(out, bed, monkeypatch):
    gen, calls = _fake(lambda i, n: _fit(bed, n))
    monkeypatch.setattr(acestep, "generate", gen)
    b = _brief(out)
    pipeline.Run(b).run()
    rep = pipeline.Run(b).run()
    assert len(calls) == 1 and "ai" in rep["cached_stages"]


def test_reorchestrate_is_refused_commercially(tmp_path):
    p = tmp_path / "b.yaml"
    p.write_text(EXAMPLE.read_text().replace("ai_layer: none", "ai_layer: reorchestrate"))
    with pytest.raises(BriefError, match="non-commercial"):
        load_brief(p)


def test_reorchestrate_non_commercial_falls_back_without_weights(out):
    p = out / "b.yaml"
    p.write_text(EXAMPLE.read_text().replace("ai_layer: none", "ai_layer: reorchestrate"))
    rep = pipeline.Run(load_brief(p, commercial=False)).run()
    assert rep["status"] == "PASS" and not rep["ai"]["kept"] and "not downloaded" in rep["ai"]["reason"]


@pytest.mark.skipif(os.environ.get("CINESCORE_LIVE_AI") != "1" or not acestep.available(),
                    reason="live ACE-Step test: set CINESCORE_LIVE_AI=1 with the API running")
def test_live_texture(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path)
    rep = pipeline.Run(_brief(tmp_path)).run()
    assert rep["status"] == "PASS", rep["failures"]
    assert rep["ai"]["kept"], rep["ai"]
