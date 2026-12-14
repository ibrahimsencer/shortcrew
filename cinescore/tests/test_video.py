"""Phase 4: video fit, ducking under voice-over, mux.

Acceptance: a 30 s ffmpeg test pattern with 3 hard cuts; section changes land within ±1 beat of the
cuts; the final MP4 passes E_DUR and E_LUFS.
"""
import importlib.util
import json

import numpy as np
import pytest
from scipy.io import wavfile

from cinescore import config, pipeline
from cinescore.brief import BriefError, load_brief
from cinescore.mix import duck
from cinescore.qa.repair import plan
from cinescore.video import cuts as vcuts
from cinescore.video import fit as vfit

CUTS = [6.8, 15.2, 23.4]
_spec = importlib.util.spec_from_file_location("make_test_video", config.ROOT / "scripts/make_test_video.py")
make_test_video = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_test_video)


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    return make_test_video.make(tmp_path_factory.mktemp("v") / "cuts.mp4", CUTS, 30.0)


@pytest.fixture
def out(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "OUT", tmp_path / "out")
    return tmp_path


def _brief(tmp_path, video, arc=None, extra="", tempo="auto"):
    arc = arc or ["{at: 0, feel: fragile, intensity: 0.25}", "{at: cut:1, feel: longing, intensity: 0.5}",
                  "{at: cut:2, feel: hope, intensity: 0.9}", "{at: cut:3, feel: release, intensity: 0.35}"]
    text = (f"cue: vt\nduration: auto\nvideo: {video}\n{extra}emotion_arc:\n"
            + "".join(f"  - {a}\n" for a in arc)
            + f"key: D minor\ntempo: {tempo}\npalette: [piano, cello_solo, strings, horn, harp]\n"
              "avoid: [drums, synth, vocals]\nending: resolved\nai_layer: none\nseed: 7\ntarget: youtube\n")
    p = tmp_path / "vt.yaml"
    p.write_text(text)
    return p


def test_probe_and_cuts(video):
    facts = vcuts.probe(video)
    assert abs(facts["duration"] - 30.0) <= 0.05
    assert facts["has_audio"] is False
    found = vcuts.detect_cuts(video)
    assert len(found) == 3
    assert all(abs(a - b) <= 1 / 25 + 1e-6 for a, b in zip(found, CUTS))


def test_sections_land_on_cuts_and_mp4_passes(out, video):
    rep = pipeline.Run(load_brief(_brief(out, video))).run()
    assert rep["status"] == "PASS", rep["failures"]
    sections = json.loads((config.OUT / "vt" / "score.json").read_text())["sections"]
    timing = json.loads((config.OUT / "vt" / "fit.json").read_text())
    for sec, cut in zip(sections[1:], CUTS):
        beat = 60.0 / timing["bpm"][sec["index"]]
        assert abs(sec["start_sec"] - cut) <= beat, (sec["feel"], sec["start_sec"], cut)
    mp4 = rep["metrics"]["mp4"]
    assert abs(mp4["duration_s"] - 30.0) <= 0.05
    assert abs(mp4["lufs"] - config.TARGET_LUFS["youtube"]) <= config.LUFS_TOLERANCE
    assert not [f for f in rep["failures"] if f["code"] in ("E_DUR", "E_LUFS")]
    assert vcuts.probe(config.OUT / "vt" / "final.mp4")["has_audio"]
    assert pipeline.summary_line(rep).endswith("| 3 cuts")


def test_fixed_tempo_still_lands_on_cuts(out, video):
    rep = pipeline.Run(load_brief(_brief(out, video, tempo=66))).run()
    assert rep["status"] == "PASS", rep["failures"]
    assert rep["video"]["tempo"] == 66
    assert rep["video"]["sections_at"] == [0.0] + CUTS


def test_percent_point_snaps_to_a_nearby_cut(out, video):
    arc = ["{at: 0, feel: fragile, intensity: 0.2}", "{at: 50, feel: hope, intensity: 0.8}"]
    r = pipeline.Run(load_brief(_brief(out, video, arc)))
    r.fit()
    assert r.timing.times == [0.0, 15.2]  # 50% = 15.0 s, cut at 15.2 s
    assert any("snapped" in n for n in r.notes)


def test_missing_cut_is_a_readable_error(out, video):
    arc = ["{at: 0, feel: fragile, intensity: 0.2}", "{at: cut:4, feel: hope, intensity: 0.8}"]
    with pytest.raises(pipeline.PipelineError, match=r"cut:4 asks for scene cut 4, but the video has 3 cuts"):
        pipeline.Run(load_brief(_brief(out, video, arc))).fit()


def test_fit_plan_bends_tempo_little():
    class P:
        def __init__(self, at, feel="hope", intensity=0.5):
            self.at, self.feel, self.intensity = at, feel, intensity

    t = vfit.plan([P(0), P("cut:1"), P("cut:2"), P("cut:3")], 30.0, CUTS, "auto", 72)
    assert t.times == [0.0] + CUTS
    assert all(abs(b - t.tempo) / t.tempo <= 0.15 for b in t.bpm)


def _voice_bursts(sr, n):
    """Stand-in voice for the ducking maths: 2 s noisy phrases with 1.5 s gaps."""
    rng = np.random.default_rng(0)
    v = np.zeros(n, dtype=np.float32)
    for start in np.arange(1.0, n / sr - 2.0, 3.5):
        a, b = int(start * sr), int((start + 2.0) * sr)
        env = 0.5 + 0.5 * np.sin(np.linspace(0, 12 * np.pi, b - a)) ** 2
        v[a:b] = 0.2 * env * rng.standard_normal(b - a).astype(np.float32)
    return np.stack([v, v], axis=1)


def test_ducking_clears_the_voice():
    sr, n = 48000, 48000 * 12
    vo = _voice_bursts(sr, n)
    music = np.full((n, 2), 0.1, dtype=np.float32) * np.sin(np.arange(n) * 2 * np.pi * 220 / sr)[:, None]
    g = duck.duck_gain(vo, sr, n, 18.0)
    assert g[int(0.3 * sr)] > 0.95          # before the first phrase: full level
    assert g[int(2.0 * sr)] < 0.15          # inside a phrase: down ~18 dB
    margin = duck.masking_margin(music * g[:, None], vo, sr)
    assert margin["margin_db_p10"] >= 10
    assert duck.masking_margin(music, vo, sr)["margin_db_p10"] < margin["margin_db_p10"]


def test_voiceover_cue_passes_e_mask(out, video):
    sr = config.SAMPLE_RATE
    vo_path = out / "vo.wav"
    wavfile.write(vo_path, sr, _voice_bursts(sr, sr * 30))
    rep = pipeline.Run(load_brief(_brief(out, video, extra=f"voiceover: {vo_path}\n"))).run()
    assert rep["status"] == "PASS", rep["failures"]
    assert "E_MASK" not in rep["not_applicable"]
    assert rep["metrics"]["voice_margin_db"]["margin_db_p10"] >= 10


def test_e_mask_repair_ducks_deeper():
    state = {"renderer": "sfz", "mix": {"duck_db": 18.0}}
    stage, notes, stop = plan([{"code": "E_MASK", "detail": "x"}], state)
    assert (stage, stop) == ("mix", None) and state["mix"]["duck_db"] == 22.0


def test_voiceover_video_needs_a_video(tmp_path):
    p = tmp_path / "b.yaml"
    p.write_text("cue: x\nduration: 20\nvoiceover: video\nemotion_arc:\n  - {at: 0, feel: hope, intensity: 0.5}\npalette: [piano]\n")
    with pytest.raises(BriefError, match="voiceover: 'video'"):
        load_brief(p)
