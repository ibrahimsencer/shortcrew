import pytest

from cinescore.compose.orchestrate import INSTRUMENTS, MELODY_VOICES
from cinescore.compose.theory import note_name, parse_key, parse_note


def test_note_numbers():
    assert parse_note("C4") == 60
    assert parse_note("A0") == 21
    assert parse_note("Bb3") == 58
    assert note_name(36) == "C2" and note_name(81) == "A5"


@pytest.mark.parametrize("text, expected", [
    ("D minor", "D minor"),
    ("d minör", "D minor"),
    ("Bb dorian", "Bb dorian"),
    ("E-flat major", "Eb major"),
    ("F♯ major", "F# major"),
    ("Dm", "D minor"),
    ("D uşşak", "D ussak"),
    ("A kürdi", "A kurdi"),
    ("D nihavend", "D nihavent"),
])
def test_parse_key(text, expected):
    assert str(parse_key(text)) == expected


def test_hicaz_is_the_documented_scale():
    # D E♭ F♯ G A B♭ C
    assert parse_key("D hicaz").pitch_classes == (2, 3, 6, 7, 9, 10, 0)


@pytest.mark.parametrize("text, fragment", [
    ("H minor", "not a note name"),
    ("D mayor", "Did you mean 'major'"),
    ("D", "needs a tonic and a mode"),
])
def test_parse_key_errors(text, fragment):
    with pytest.raises(ValueError, match=fragment):
        parse_key(text)


def test_instrument_table_is_sane():
    for inst in INSTRUMENTS.values():
        assert inst.low <= inst.high
        assert -1 <= inst.gm <= 127
    assert INSTRUMENTS["cello_solo"].range_str == "C2–A5"
    assert {"piano", "cello_solo", "horn"} <= set(MELODY_VOICES)
