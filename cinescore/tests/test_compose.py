import mido
import pytest

from cinescore import config
from cinescore.brief import load_brief
from cinescore.compose.arrange import compose, score_summary, write_midi
from cinescore.compose.harmony import PROGRESSIONS, build_chord, progression, voice_bass, voice_chord
from cinescore.compose.orchestrate import INSTRUMENTS
from cinescore.compose.theory import parse_key

EXAMPLE = config.ROOT / "briefs/examples/grief_to_hope.yaml"


@pytest.fixture(scope="module")
def example(tmp_path_factory):
    brief = load_brief(EXAMPLE)
    score = compose(brief, float(brief.duration))
    path = tmp_path_factory.mktemp("score") / "score.mid"
    write_midi(score, path)
    return score, score_summary(score), mido.MidiFile(path)


def test_every_feel_has_harmony_in_both_families():
    for fam in ("minor", "major"):
        assert set(PROGRESSIONS[fam]) == set(config.FEELS)


def test_chords():
    key = parse_key("D minor")
    assert build_chord(key, "5:M").tones == (9, 1, 4)  # A C# E
    assert build_chord(key, "1:M").tones == (2, 6, 9)  # Picardy D major
    assert build_chord(key, "5:m/3").bass == 0  # Am/C
    hicaz = parse_key("D hicaz")
    for tok in progression(hicaz, "fragile"):
        c = build_chord(hicaz, tok)
        assert (c.tones[2] - c.root) % 12 == 7  # never a broken (aug/dim) fifth


def test_voice_leading_has_no_parallel_outer_fifths_or_octaves():
    key = parse_key("D minor")
    prev, prev_bass = None, None
    for feel in ("grief", "longing", "hope", "tension"):
        for tok in progression(key, feel):
            c = build_chord(key, tok)
            bass = voice_bass(c, prev_bass)
            v = voice_chord(c, prev, bass, n=4, prev_bass=prev_bass)
            if prev:
                was, now = (prev[-1] - prev_bass) % 12, (v[-1] - bass) % 12
                same_dir = (v[-1] - prev[-1]) * (bass - prev_bass) > 0
                assert not (was == now and now in (0, 7) and same_dir), (tok, prev, v)
            assert all(b - a <= 12 for a, b in zip(v, v[1:]))
            prev, prev_bass = v, bass


def _tracks(mid, drop_grace=False):
    """track name -> [(tick, pitch, velocity)] note-ons, plus marker ticks."""
    out, markers = {}, []
    for tr in mid.tracks:
        name, now, notes, open_, grace = None, 0, [], {}, set()
        for msg in tr:
            now += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "marker":
                markers.append(now)
            elif msg.type == "note_on" and msg.velocity > 0:
                notes.append((now, msg.note, msg.velocity))
                open_[msg.note] = len(notes) - 1
            elif msg.type in ("note_off", "note_on") and msg.note in open_:
                k = open_.pop(msg.note)
                if now - notes[k][0] < 0.2 * mid.ticks_per_beat:  # a grace note: ornament, not melody
                    grace.add(k)
        notes = [n for k, n in enumerate(notes) if not (drop_grace and k in grace)]
        if name:
            out[name] = notes
    return out, markers


def test_motif_is_reused_in_at_least_three_sections(example):
    score, summary, mid = example
    tracks, markers = _tracks(mid)
    contour = tuple(summary["motif"]["contour"])
    tracks, markers = _tracks(mid, drop_grace=True)
    bounds = markers + [10 ** 9]
    found = 0
    for sec, (a, b) in zip(summary["sections"], zip(bounds, bounds[1:])):
        name = "strings_lead" if sec["carrier"] == "strings" else sec["carrier"]
        line = sorted((t, p) for t, p, _ in tracks.get(name, []) if a <= t < b)
        # melody notes only: the top note at each onset
        tops = {}
        for t, p in line:
            tops[t // 60] = max(p, tops.get(t // 60, 0))
        pitches = [tops[k] for k in sorted(tops)]
        windows = [tuple((y > x) - (y < x) for x, y in zip(w, w[1:])) for w in zip(*(pitches[i:] for i in range(4)))]
        found += contour in windows
    assert found >= 3, f"motif contour {contour} found in {found} sections"


def test_all_notes_in_range_and_velocities_vary(example):
    score, summary, mid = example
    tracks, _ = _tracks(mid)
    inst = {p["name"]: p["instrument"] for p in summary["parts"]}
    for name, notes in tracks.items():
        rng = INSTRUMENTS[inst[name]]
        assert all(rng.low <= p <= rng.high for _, p, _ in notes), name
        vels = [v for _, _, v in sorted(notes)]
        assert all(a != b for a, b in zip(vels, vels[1:])), name


def test_arc_drives_density(example):
    score, summary, _ = example
    by_sec = {s["index"]: 0 for s in summary["sections"]}
    beats = {s["index"]: (s["start_bar"] * 4, s["end_bar"] * 4) for s in summary["sections"]}
    for part in score.parts.values():
        for n in part.notes:
            for idx, (a, b) in beats.items():
                if a <= n.start < b:
                    by_sec[idx] += 1
    per_bar = {i: by_sec[i] / ((beats[i][1] - beats[i][0]) / 4) for i in by_sec}
    peak = max(summary["sections"], key=lambda s: s["intensity"])["index"]
    assert per_bar[peak] > per_bar[0]  # fuller at the peak than at the fragile start
