import textwrap

import pytest

from cinescore import config
from cinescore.brief import BriefError, brief_to_yaml, load_brief

EXAMPLE = config.ROOT / "briefs/examples/grief_to_hope.yaml"
GOOD = EXAMPLE.read_text(encoding="utf-8")


def _write(tmp_path, text, name="b.yaml"):
    p = tmp_path / name
    p.write_text(textwrap.dedent(text), encoding="utf-8")
    return p


def _edit(old, new, text=GOOD):
    assert old in text, old
    return text.replace(old, new)


def _problems(tmp_path, text, **kw):
    with pytest.raises(BriefError) as e:
        load_brief(_write(tmp_path, text), **kw)
    return "\n".join(e.value.problems), e.value.problems


def test_example_brief_is_valid():
    b = load_brief(EXAMPLE)
    assert (b.cue, b.duration, b.key, b.tempo) == ("grief_to_hope", 60.0, "D minor", 72)
    assert b.palette == ["piano", "cello_solo", "strings", "horn", "harp"]
    assert b.warnings == []


@pytest.mark.parametrize("old, new, fragment", [
    ("tempo: 72", "tempo_bpm: 72", "tempo_bpm: unknown field. Did you mean 'tempo'?"),
    ("intensity: 0.9", "intensity: 1.4", "emotion_arc[2].intensity: 1.4 is outside 0–1"),
    ("feel: hope,", "feel: hopefull,", "Did you mean 'hope'?"),
    ("cello_solo, strings", "chello, strings", "'chello' is not a known instrument. Did you mean 'cello_solo'?"),
    ("harp]", "frame_drum]", "'frame_drum' conflicts with avoid: drums"),
    ("duration: 60", "duration: auto", "duration: 'auto' takes the length from the video"),
    ("{at: 0,  feel: fragile", "{at: 10, feel: fragile", "the arc must start at 0"),
    ("{at: 70, feel: hope", "{at: 20, feel: hope", "points must move forward in time"),
    ("{at: 70, feel: hope", "{at: cut:2, feel: hope", "cut:2 snaps to scene cuts, which needs video:"),
    ("key: D minor", "key: H minor", "key: 'H' is not a note name"),
    ("key: D minor", "key: D mayor", "Did you mean 'major'?"),
    ("cue: grief_to_hope", "cue: My Reel 3", "e.g. 'my_reel_3'"),
    ("ending: resolved", "ending: resolve", "Did you mean 'resolved'?"),
    ("tempo: 72", "tempo: 250", "250 bpm is outside 30–200 bpm"),
    ("palette: [piano, cello_solo, strings, horn, harp]", "palette: [harp, synth_pad]", "nothing here can carry the motif"),
    ("avoid: [drums, synth, vocals]", "avoid: [drumz]", "Did you mean 'drums'?"),
])
def test_readable_errors(tmp_path, old, new, fragment):
    text, _ = _problems(tmp_path, _edit(old, new))
    assert fragment in text


def test_all_field_problems_reported_at_once(tmp_path):
    bad = _edit("tempo: 72", "tempo_bpm: 72", _edit("intensity: 0.9", "intensity: 1.4", _edit("chello", "x", _edit(
        "cello_solo, strings", "chello, strings"))))
    _, problems = _problems(tmp_path, bad)
    assert len(problems) >= 3


def test_missing_required_field(tmp_path):
    text, _ = _problems(tmp_path, "\n".join(line for line in GOOD.splitlines() if not line.startswith("palette")))
    assert "palette: missing" in text


def test_reorchestrate_refused_when_commercial(tmp_path):
    bad = _edit("ai_layer: none", "ai_layer: reorchestrate")
    text, _ = _problems(tmp_path, bad)
    assert "non-commercial" in text
    assert load_brief(_write(tmp_path, bad, "nc.yaml"), commercial=False).ai_layer == "reorchestrate"


def test_texture_layer_is_commercial_after_licence_check(tmp_path):
    b = load_brief(_write(tmp_path, _edit("ai_layer: none", "ai_layer: texture")))
    assert not any("acestep_v15" in w for w in b.warnings)  # MIT weights, verified 14 Dec 2026


def test_missing_video_file(tmp_path):
    text, _ = _problems(tmp_path, _edit("duration: 60", "duration: auto\nvideo: input/nope.mp4"))
    assert "video: file not found: input/nope.mp4" in text


def test_video_and_cuts(tmp_path):
    (tmp_path / "reel.mp4").write_bytes(b"")
    text = _edit("duration: 60", "duration: auto\nvideo: reel.mp4\ntempo_: x").replace("\ntempo_: x", "")
    text = _edit("{at: 70, feel: hope", "{at: cut:2, feel: hope", text)
    b = load_brief(_write(tmp_path, text))
    assert b.video_path == (tmp_path / "reel.mp4").resolve()
    assert b.emotion_arc[2].at == "cut:2"


def test_lenient_units(tmp_path):
    b = load_brief(_write(tmp_path, _edit("duration: 60", "duration: 45s", _edit("tempo: 72", "tempo: 80 bpm"))))
    assert (b.duration, b.tempo) == (45.0, 80)


def test_yaml_syntax_error_has_line_number(tmp_path):
    text, _ = _problems(tmp_path, "cue: x\npalette: [piano\nkey: D minor\n")
    assert "YAML syntax" in text and "line" in text


def test_brief_to_yaml_round_trip(tmp_path):
    b = load_brief(EXAMPLE)
    again = load_brief(_write(tmp_path, brief_to_yaml(b.model_dump())))
    assert again.model_dump() == b.model_dump()
