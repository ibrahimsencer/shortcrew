"""Text prompts for the AI layer, built from the brief (never hand-written per cue)."""
from __future__ import annotations

MOOD = {
    "calm": "calm, still, settled", "fragile": "fragile, intimate, hesitant", "grief": "grieving, heavy, sombre",
    "longing": "longing, yearning, bittersweet", "nostalgia": "nostalgic, warm memory, faded",
    "warmth": "warm, tender, gentle", "mystery": "mysterious, veiled, suspended", "tension": "tense, uneasy, taut",
    "dread": "ominous, dark, foreboding", "hope": "hopeful, opening, luminous", "rise": "rising, building, lifting",
    "triumph": "triumphant, broad, soaring", "release": "released, exhaling, peaceful",
    "resolve": "resolved, settled, grounded",
}
TEXTURE_SOURCES = {
    "strings": "sustained string pad", "piano": "soft felt piano resonance", "harp": "shimmering harp wash",
    "horn": "distant warm brass swell", "cello_solo": "low cello drone", "choir_ooh": "airy choir pad",
    "flute": "breathy woodwind air", "synth_pad": "analog pad",
}
NEGATIVE = "no drums, no percussion, no vocals, no lyrics"


def _moods(brief) -> str:
    seen: list[str] = []
    for p in brief.emotion_arc:
        for w in MOOD[p.feel].split(", "):
            if w not in seen:
                seen.append(w)
    return ", ".join(seen[:8])


def _arc(brief) -> str:
    pts = brief.emotion_arc
    peak = max(pts, key=lambda p: p.intensity)
    start, end = pts[0].intensity, pts[-1].intensity
    shape = "builds to a climax" if peak.intensity - start > 0.3 else "stays restrained"
    return f"starts {'quiet' if start < 0.4 else 'present'}, {shape}, ends {'softly' if end < 0.5 else 'full'}"


def build(brief, mode: str, key: str, bpm: int) -> dict:
    """{'prompt', 'negative'} for ACE-Step. key is the score's key as text, e.g. 'D minor'."""
    sources = [TEXTURE_SOURCES[i] for i in brief.palette if i in TEXTURE_SOURCES][:3] or ["sustained string pad"]
    if mode == "texture":
        body = (f"cinematic ambient underscore bed, {', '.join(sources)}, slowly evolving sustained textures, "
                f"long reverb tails, no melody, no rhythm, {_moods(brief)}")
    else:
        body = (f"cinematic orchestral film score, {', '.join(sources)}, expressive, {_moods(brief)}, "
                f"dynamics: {_arc(brief)}")
    return {"prompt": f"{body}, instrumental, {key}, {bpm} bpm, {NEGATIVE}", "negative": NEGATIVE}
