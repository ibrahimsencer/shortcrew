"""Two composers' habits as rules, and which one a moment calls for.

Inspired by techniques, never by notes: nothing here copies a melody, a chord loop or a recording.

- richter (after Max Richter's minimalist scores): slow harmonic rhythm (a chord lasts two bars),
  the melody leaves space (answers become one long held note), piano as sparse broken chords,
  strings that sustain and overlap. For stillness, grief, memory, tenderness.
- isikli (after Toygar Işıklı's TV-drama scores): a chord a bar, flowing piano, ornaments that lean
  into long notes (grace notes; in makam keys always), a low-string ostinato that drives tension,
  and violins doubling the melody an octave up at the peak. For conflict, dread, the build, the climax.

"auto" picks per section from its feel, so the right sound lands in the right place.
"""
from __future__ import annotations

STYLES = ("auto", "richter", "isikli", "none")
RULES = {
    "richter": {"chord_bars": 2, "space": True, "arp": "sparse", "ornaments": False, "ostinato": False,
                "unison_peak": False},
    "isikli": {"chord_bars": 1, "space": False, "arp": "flowing", "ornaments": True, "ostinato": True,
               "unison_peak": True},
    "none": {"chord_bars": 1, "space": False, "arp": "flowing", "ornaments": False, "ostinato": False,
             "unison_peak": False},
}
QUIET_FEELS = {"calm", "fragile", "grief", "longing", "nostalgia", "warmth", "hope", "release", "mystery"}
DRIVEN_FEELS = {"tension", "dread", "rise", "triumph", "resolve"}
OSTINATO_FEELS = {"tension", "dread", "rise"}


def style_for(choice: str, feel: str, intensity: float) -> str:
    if choice != "auto":
        return choice
    if feel in DRIVEN_FEELS or intensity >= 0.75:
        return "isikli"
    return "richter"


def rules(style: str, makam: bool) -> dict:
    r = dict(RULES[style])
    if makam:
        r["ornaments"] = True  # makam melodies are never bare
    return r
