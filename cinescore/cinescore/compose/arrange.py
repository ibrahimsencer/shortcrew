"""Brief -> full score: sections, tempo map, harmony, motif-driven melody, orchestration, dynamics.

Bars are 4/4. Phrases are 4 bars inside each section: statement, answer, sequence, cadence + breath.
The output is a multi-track MIDI file plus score.json, which later stages (render, QA) read.
"""
from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

import mido

from .dynamics import SUSTAINED, intensity_curve, phrase_expression, velocity
from .harmony import Chord, build_chord, family, nearest, progression, voice_bass, voice_chord
from .humanize import LEGATO_INSTRUMENTS, humanize
from .motif import Motif, answer, fragmentation, make_motif, sequence, statement
from .orchestrate import ACCOMPANIMENT, INSTRUMENTS, LOW_DOUBLERS, MELODY_CENTER, fit_range, melody_carrier, \
    pick_solo
from .style import OSTINATO_FEELS, rules as style_rules, style_for
from .theory import Key, note_name, parse_key

COMPOSER_VERSION = "3.0"
BEATS = 4
TPB = 480  # MIDI ticks per beat
MAJORISH = {"calm", "nostalgia", "warmth", "triumph"}
COUNTER_CENTER = {"cello_solo": 52, "viola_solo": 60, "violin_solo": 69, "flute": 76, "oboe": 70,
                  "english_horn": 60}
GM_DRUM_LOW = 41  # low floor tom: the softest GM stand-in for a frame drum


@dataclass
class Note:
    pitch: int
    start: float  # beats
    dur: float  # beats
    vel: int


@dataclass
class Part:
    name: str
    instrument: str
    kind: str
    notes: list[Note] = field(default_factory=list)
    cc: list[tuple[float, int, int]] = field(default_factory=list)  # (beat, controller, value)

    @property
    def program(self) -> int:
        if self.name == "strings_pad":
            return 49  # slow strings: softer attack for pads
        return INSTRUMENTS[self.instrument].gm


@dataclass
class Section:
    index: int
    feel: str
    start_bar: int
    end_bar: int
    intensity: float
    carrier: str = ""
    style: str = "none"


@dataclass
class Score:
    cue: str
    key: Key
    tempo: int
    bars: int
    duration: float
    sections: list[Section]
    parts: dict[str, Part]
    bpm: list[float]  # one value per beat
    motif: Motif
    ending: str
    picardy: bool
    rests: list[tuple[float, float]]
    range_fixes: list[str]
    statements: list[dict]  # where the motif is stated (for QA/tests)

    def beat_seconds(self) -> list[float]:
        out = [0.0]
        for b in self.bpm:
            out.append(out[-1] + 60.0 / b)
        return out

    def bpm_at(self, beat: float) -> float:
        return self.bpm[min(len(self.bpm) - 1, max(0, int(beat)))]

    def sec(self, beat: float) -> float:
        bs = self.beat_seconds()
        i = min(len(self.bpm) - 1, max(0, int(beat)))
        return bs[i] + (beat - i) * 60.0 / self.bpm[i]


# ---- planning ---------------------------------------------------------------------------------
def resolve_key(brief) -> Key:
    if brief.key != "auto":
        return parse_key(brief.key)
    majorish = sum(p.feel in MAJORISH for p in brief.emotion_arc) * 2 > len(brief.emotion_arc)
    return parse_key("C major" if majorish else "D minor")


def resolve_tempo(brief) -> int:
    if brief.tempo != "auto":
        return int(brief.tempo)
    mean = sum(p.intensity for p in brief.emotion_arc) / len(brief.emotion_arc)
    return int(round(60 + 28 * mean))


def make_sections(arc, n_bars: int) -> list[Section]:
    starts: list[tuple[int, object]] = []
    for p in arc:
        bar = int(round(p.at / 100 * n_bars / 2) * 2)
        bar = max(0, min(n_bars - 2, bar))
        if starts and bar <= starts[-1][0]:
            if len(starts) == 1 or starts[-1][0] + 2 > n_bars - 2:
                continue
            bar = starts[-1][0] + 2
        starts.append((bar, p))
    out = []
    for i, (bar, p) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else n_bars
        out.append(Section(i, p.feel, bar, end, p.intensity))
    return out


def sections_from_timing(arc, timing) -> list[Section]:
    out, bar = [], 0
    for i, (pi, n) in enumerate(zip(timing.points, timing.bars)):
        p = arc[pi]
        out.append(Section(i, p.feel, bar, bar + n, p.intensity))
        bar += n
    return out


def tempo_map(base: int, sections: list[Section], n_bars: int, duration: float,
              spans: list[float] | None = None) -> list[float]:
    """Per-beat bpm: breath at phrase ends, ritardando into section changes and the ending,
    then scaled so the bars exactly fill the duration. With spans (seconds per section, from the
    video fit) each section is scaled on its own, so every section starts exactly on its cut."""
    bpm = [float(base)] * (n_bars * BEATS)
    for s in sections:
        for bar in range(s.start_bar, s.end_bar):
            if (bar - s.start_bar) % 4 == 3:
                bpm[bar * BEATS + 3] *= 0.96
        if s.end_bar < n_bars:
            bpm[s.end_bar * BEATS - 1] *= 0.92
    tail = min(8, len(bpm))
    for k in range(tail):
        bpm[len(bpm) - tail + k] *= 1.0 - 0.25 * (k + 1) / tail
    if spans is None:
        total = sum(60.0 / b for b in bpm)
        scale = total / duration
        return [b * scale for b in bpm]
    for sec, span in zip(sections, spans):
        a, z = sec.start_bar * BEATS, sec.end_bar * BEATS
        scale = sum(60.0 / b for b in bpm[a:z]) / span
        bpm[a:z] = [b * scale for b in bpm[a:z]]
    return bpm


def ending_chords(key: Key, ending: str, last_feel: str) -> tuple[str, str]:
    minor = family(key) == "minor"
    final = {"resolved": "1:M" if minor else "1", "fade": "1", "hard_stop": "1",
             "unresolved": "6:add9" if minor else "4:add9"}[ending]
    if ending in ("fade", "unresolved") or last_feel in ("release", "calm", "nostalgia", "warmth"):
        approach = "4"
    else:
        approach = "5:M" if minor else "5"
    return approach, final


# ---- the composer -----------------------------------------------------------------------------
class Composer:
    def __init__(self, brief, duration: float, timing=None):
        self.brief = brief
        self.rng = random.Random(brief.seed)
        self.key = resolve_key(brief)
        self.duration = duration
        self.spans = None
        if timing is not None:
            self.tempo = timing.tempo
            self.n_bars = sum(timing.bars)
            self.sections = sections_from_timing(brief.emotion_arc, timing)
            self.spans = [b - a for a, b in zip(timing.times, timing.times[1:] + [duration])]
        else:
            self.tempo = resolve_tempo(brief)
            bar_sec = 240.0 / self.tempo
            self.n_bars = max(4, int(round(duration / bar_sec)))
            self.sections = make_sections(brief.emotion_arc, self.n_bars)
        pts = [(float(s.start_bar), s.intensity) for s in self.sections]
        self.curve = intensity_curve(pts, self.n_bars)
        self.palette = list(brief.palette)
        self.solo = pick_solo(self.palette)
        for s in self.sections:
            s.carrier = melody_carrier(self.palette, self.solo, s.intensity)
            s.style = style_for(getattr(brief, "style", "none"), s.feel, s.intensity)
        self.peak = max(self.sections, key=lambda s: s.intensity)
        self.motif = make_motif(self.rng)
        self.parts: dict[str, Part] = {}
        self.range_fixes: list[str] = []
        self.statements: list[dict] = []
        self.tonic_ref: dict[str, int] = {}

    # -- helpers --
    def part(self, name: str, instrument: str, kind: str) -> Part:
        if name not in self.parts:
            self.parts[name] = Part(name, instrument, kind)
        return self.parts[name]

    def rule(self, bar: int, name: str):
        return style_rules(self.section_of(bar).style, self.key.is_makam)[name]

    def section_of(self, bar: int) -> Section:
        return next(s for s in self.sections if s.start_bar <= bar < s.end_bar)

    def pitch(self, deg: int, inst: str) -> int:
        if inst not in self.tonic_ref:
            center = MELODY_CENTER.get(inst, 64)
            self.tonic_ref[inst] = nearest(self.key.pc, center - 7, center - 13, center)
        iv = self.key.intervals
        return self.tonic_ref[inst] + 12 * (deg // 7) + iv[deg % 7]

    def chord_deg(self, target: int, chord: Chord) -> int:
        """Scale degree nearest to target whose pitch class is a chord tone."""
        iv = self.key.intervals
        for d in sorted(range(target - 4, target + 5), key=lambda d: (abs(d - target), d)):
            if (self.key.pc + iv[d % 7]) % 12 in chord.tones:
                return d
        return target

    def add_phrase(self, inst: str, name: str, kind: str, bar: int, degs: list[int], durs: list[float],
                   offset: float, intensity: float, extra_shift: int = 0) -> None:
        pitches = [self.pitch(d, inst) + extra_shift for d in degs]
        fitted, shift = fit_range(pitches, INSTRUMENTS[inst])
        if fitted != pitches:
            inst_obj = INSTRUMENTS[inst]
            self.range_fixes.append(
                f"bar {bar + 1}: {inst} range is {inst_obj.range_str}; phrase reached "
                f"{note_name(max(pitches))}, moved {'down' if shift < 0 else 'up' if shift > 0 else 'into range'}")
        part = self.part(name, inst, kind)
        if kind == "melody" or (kind == "double" and part.kind != "melody"):
            part.kind = kind  # a part that ever carries the motif is mixed as a lead
        t = bar * BEATS + offset
        ornament = kind == "melody" and self.rule(bar, "ornaments")
        for i, (p, d) in enumerate(zip(fitted, durs)):
            v = velocity(intensity, kind, self.rng, accent=i == 0)
            if ornament and d >= 1.5 and i > 0 and t >= 0.25:
                up = self.pitch(degs[i] + 1, inst) - self.pitch(degs[i], inst)  # scale neighbour above
                if p + up <= INSTRUMENTS[inst].high:
                    part.notes.append(Note(p + up, t - 0.14, 0.14, max(18, v - 14)))  # grace note leaning in
            part.notes.append(Note(p, t, d, v))
            t += d

    # -- melody --
    def melody_bar(self, bar: int, chord: Chord, state: dict) -> list[tuple[list[int], list[float], float]]:
        """Phrases for this bar as (degrees, durations, start offset in beats)."""
        s = self.section_of(bar)
        k = bar - s.start_bar
        p = k % 4
        last, penult = bar == self.n_bars - 1, bar == self.n_bars - 2
        deg = state["deg"]
        if last:
            if self.brief.ending == "unresolved":
                target = self.chord_deg(deg, chord)
            else:
                target = min((d for d in range(deg - 7, deg + 8) if d % 7 == 0), key=lambda d: abs(d - deg))
            dur = 0.5 if self.brief.ending == "hard_stop" else BEATS + 2
            state["deg"] = target
            return [([target], [dur], 0.0)]
        if penult:
            a = self.chord_deg(deg, chord)
            second = min((d for d in range(a - 7, a + 8) if d % 7 == 1), key=lambda d: abs(d - a))
            b = self.chord_deg(second, chord)
            state["deg"] = b
            return [([a, b], [2.0, 2.0], 0.0)]
        after_peak = s.index == self.peak.index + 1 and k == 0
        if after_peak:  # leave space after the emotional peak
            a = self.chord_deg(deg, chord)
            steps = self.motif.steps
            degs = [a, a + steps[1] - steps[0], a + steps[1] - steps[0]]
            state["deg"] = degs[-1]
            return [(degs, [0.5, 0.5, 1.0], 2.0)]
        if p == 0:
            anchor = deg + (2 if s is self.peak else 0)
            if not 0 <= anchor <= 9:
                anchor -= 7 if anchor > 9 else -7
            start = self.chord_deg(anchor, chord)
            steps, rhythm = statement(self.motif) if s.index % 4 != 3 else fragmentation(self.motif)
            degs = [start + x for x in steps]
            state["phrase_start"] = start
            if steps == list(self.motif.steps):
                self.statements.append({"section": s.index, "bar": bar, "carrier": s.carrier})
        elif p == 1 and self.rule(bar, "space") and s.intensity < 0.6:
            a = self.chord_deg(deg, chord)
            state["deg"] = a
            return [([a], [BEATS], 0.0)]
        elif p == 1:
            if s is self.peak and "horn" in self.palette and s.carrier != "horn":
                a = self.chord_deg(deg, chord)
                state["deg"] = a
                state["horn_answer"] = bar
                return [([a], [2.0], 0.0)]
            start = self.chord_deg(deg, chord)
            steps, rhythm = answer(self.motif)
            degs = [start + x for x in steps]
            degs[-1] = self.chord_deg(degs[-1], chord) if rhythm[-1] >= 1.5 else degs[-1]
        elif p == 2:
            shift = 1 if s.index % 2 == 0 else -1
            start = self.chord_deg(state.get("phrase_start", deg) + shift, chord)
            steps, rhythm = sequence(self.motif, 0)
            degs = [start + x for x in steps]
        else:
            a = self.chord_deg(deg, chord)
            hold = BEATS if self.curve(bar + 0.5) >= 0.75 else 3.0
            state["deg"] = a
            return [([a], [hold], 0.0)]
        state["deg"] = degs[-1]
        return [(degs, list(rhythm), 0.0)]

    # -- accompaniment --
    def accompany(self, inst: str, bar: int, chord: Chord, voicing: list[int], bass: int, i: float,
                  carrier: str, final: bool, hard: bool, prev_next: dict) -> None:
        kind, threshold = ACCOMPANIMENT.get(inst, ("pad", 0.4))
        if inst == carrier and kind != "arp":
            return
        if i < threshold and not (final and kind in ("strings", "harp", "pad", "brass_pad")):
            return
        t0 = bar * BEATS
        rng = self.rng
        obj = INSTRUMENTS[inst]
        hold = 0.5 if hard else (BEATS + 2 if final else BEATS)

        def add(name, k, pitch, start, dur, role=None, vel_i=None):
            pitch, _ = fit_range([pitch], obj)
            self.part(name, inst, k).notes.append(
                Note(pitch[0], start, dur, velocity(i if vel_i is None else vel_i, role or k, rng,
                                                     accent=abs(start - t0) < 1e-6)))

        if kind == "arp":
            lo = bass if inst == "piano" else bass + 12
            third = next((pc for pc in chord.tones[1:2]), chord.root)
            tones = [lo, lo + 7, lo + 12, nearest(third, lo + 15, lo + 13, lo + 24), lo + 19]
            if final or hard:
                for j, p in enumerate([lo, lo + 7] + voicing[-3:]):
                    add(inst, "arp", p, t0 + 0.06 * j, hold)
            elif i < 0.3 or (self.rule(bar, "arp") == "sparse" and i < 0.65):
                add(inst, "arp", lo, t0, 4.0, "bass")
                add(inst, "arp", tones[1], t0 + 1.0, 3.0)
                add(inst, "arp", tones[3], t0 + 2.0, 2.0)
            else:
                order = [0, 1, 2, 3, 4, 3, 2, 1]
                if i >= 0.65 and lo - 12 >= obj.low:
                    add(inst, "arp", lo - 12, t0, 4.0, "bass")
                for j, idx in enumerate(order):
                    add(inst, "arp", tones[idx], t0 + 0.5 * j, 1.0)
            if inst == "piano":
                part = self.part("piano", "piano", "arp")
                part.cc += [(t0 + 0.08, 64, 127), (t0 + BEATS - 0.06, 64, 0)]
        elif kind == "strings":
            pad = self.part("strings_pad", "strings", "pad")
            for p in voicing:
                tied = prev_next.get(("strings_pad", p))
                if tied is not None and not final and not hard:
                    tied.dur += BEATS  # same note continues: tie instead of re-attacking
                    prev_next[("strings_pad", p)] = tied
                    continue
                note = Note(p, t0, hold, velocity(i, "pad", rng, accent=False))
                pad.notes.append(note)
                prev_next[("strings_pad", p)] = note
            for key_ in [k for k in prev_next if k[0] == "strings_pad" and k[1] not in voicing]:
                del prev_next[key_]
            sec = self.section_of(bar)
            if self.rule(bar, "ostinato") and sec.feel in OSTINATO_FEELS and not final and not hard:
                for j in range(8):  # driving eighths, weight on 1 and 3
                    add("strings_ostinato", "bass", bass, t0 + 0.5 * j, 0.42, "bass",
                        vel_i=i * (1.0 if j % 4 == 0 else 0.78))
            elif i >= 0.5 or final:
                add("strings_bass", "bass", bass, t0, hold)
                if i >= 0.8 and bass - 12 >= obj.low:
                    add("strings_bass", "bass", bass - 12, t0, hold)
        elif kind == "harp":
            roll = sorted(set([bass + 12] + voicing[-3:] + [voicing[-1] + 12]))
            for j, p in enumerate(roll):
                add(inst, "harp", p, t0 + 0.08 * j, hold if final else 3.0)
            if i >= 0.55 and not final and not hard:
                for j, p in enumerate(roll[1:]):
                    add(inst, "harp", p, t0 + 2.0 + 0.08 * j, 2.0)
            nxt = self.section_of(bar + 1) if bar + 1 < self.n_bars else None
            if nxt is not None and nxt is self.peak and nxt.start_bar == bar + 1:
                iv = self.key.intervals  # upward run into the peak
                base = nearest(self.key.pc, 62, 55, 67)
                for j in range(8):
                    d = j + 2
                    add(inst, "harp", base + 12 * (d // 7) + iv[d % 7], t0 + 2.0 + 0.25 * j, 0.5, "color")
        elif kind == "brass_pad":
            tones = [nearest(pc, 60, obj.low + 5, obj.high - 5) for pc in chord.tones[1:3]]
            for p in sorted(set(tones)):
                add(inst, "brass_pad", p, t0, hold)
        elif kind == "pizz_bass":  # plucked: root on 1, a fifth or octave pickup on the "and" of 3
            low = bass - 12 if bass - 12 >= obj.low else bass
            add(inst, "bass", low, t0, 1.5)
            if not (final or hard):
                add(inst, "bass", low + (7 if rng.random() < 0.6 else 12), t0 + 2.5, 1.0, vel_i=i * 0.85)
        elif kind == "bass":
            add(inst, "bass", bass - 12 if bass - 12 >= obj.low else bass, t0, hold)
        elif kind == "pad":
            for p in voicing[-3:]:
                add(inst, "pad", p, t0, hold)
        elif kind == "counter":
            center = COUNTER_CENTER.get(inst, 60)
            prev = prev_next.get(("counter", inst), center)
            guide = chord.tones[3] if len(chord.tones) > 3 else chord.tones[1]
            a = nearest(guide, prev, max(obj.low, center - 9), min(obj.high, center + 9))
            b = nearest(chord.tones[2], a, max(obj.low, center - 9), min(obj.high, center + 9))
            if final or hard:
                add(inst, "counter", a, t0, hold)
            else:
                add(inst, "counter", a, t0, 2.0)
                add(inst, "counter", b, t0 + 2.0, 2.0)
            prev_next[("counter", inst)] = b
        elif kind == "echo":
            sec = self.section_of(bar)
            if (bar - sec.start_bar) % 4 == 1 and i < 0.6 and not final:
                start = self.chord_deg(4, chord)
                for j, (st, d) in enumerate(zip(self.motif.steps[:3], self.motif.rhythm[:3])):
                    p = self.pitch(start + st, inst)
                    add(inst, "color", p, t0 + 2.0 + 0.5 * j, max(0.5, d / 2))
        elif kind == "timpani":
            root = nearest(chord.root, 45, obj.low, obj.high)
            if self.section_of(bar) is self.peak and bar == self.peak.start_bar:
                add(inst, "timpani", root, t0, 2.0)
            nxt = self.section_of(bar + 1) if bar + 1 < self.n_bars else None
            if nxt is self.peak and nxt.start_bar == bar + 1:
                for j in range(8):
                    add(inst, "timpani", root, t0 + 2.0 + 0.25 * j, 0.25, vel_i=0.3 + 0.07 * j)
        elif kind == "drum":
            for off, v in ((0.0, i), (2.5, i * 0.7), (3.0, i * 0.8)):
                self.part(inst, inst, "drum").notes.append(
                    Note(GM_DRUM_LOW, t0 + off, 0.5, velocity(v, "drum", rng)))

    # -- whole piece --
    def compose(self) -> Score:
        b = self.brief
        approach, final_tok = ending_chords(self.key, b.ending, self.sections[-1].feel)
        chords: list[Chord] = []
        for bar in range(self.n_bars):
            s = self.section_of(bar)
            prog = progression(self.key, s.feel)
            tok = prog[((bar - s.start_bar) // style_rules(s.style, self.key.is_makam)["chord_bars"]) % len(prog)]
            if bar == self.n_bars - 1:
                tok = final_tok
            elif bar == self.n_bars - 2:
                tok = approach
            chords.append(build_chord(self.key, tok))

        state = {"deg": 4, "home": 0}
        prev_voicing: list[int] | None = None
        prev_bass: int | None = None
        ties: dict = {}
        for bar, chord in enumerate(chords):
            s = self.section_of(bar)
            i = self.curve(bar + 0.5)
            final = bar == self.n_bars - 1
            hard = final and b.ending == "hard_stop"
            bass = voice_bass(chord, prev_bass)
            n_voices = 3 if i < 0.5 else 4
            voicing = voice_chord(chord, prev_voicing[-n_voices:] if prev_voicing else None, bass, n=n_voices,
                                  prev_bass=prev_bass)
            prev_voicing, prev_bass = voicing, bass

            carrier = s.carrier
            mel_name = "strings_lead" if carrier == "strings" else carrier
            for degs, durs, off in self.melody_bar(bar, chord, state):
                self.add_phrase(carrier, mel_name, "melody", bar, degs, durs, off, i)
                if s is self.peak and self.rule(bar, "unison_peak") and "strings" in self.palette \
                        and carrier != "strings":
                    self.add_phrase("strings", "strings_unison", "double", bar, degs, durs, off, i * 0.9)
                if carrier == "strings" and self.solo in LOW_DOUBLERS and self.solo in self.palette:
                    self.add_phrase(self.solo, self.solo, "double", bar, degs, durs, off, i * 0.9)
            if state.pop("horn_answer", None) == bar:
                start = self.chord_deg(4, chord)
                self.add_phrase("horn", "horn", "melody", bar, [start + x for x in self.motif.steps[:3]],
                                [0.5, 0.5, 1.0], 2.0, i)

            for inst in self.palette:
                if inst == carrier or (carrier == "strings" and inst == self.solo and inst in LOW_DOUBLERS):
                    if inst == "piano" and carrier == "piano":
                        self.accompany(inst, bar, chord, voicing, bass, i, "", final, hard, ties)
                    continue
                self.accompany(inst, bar, chord, voicing, bass, i, carrier, final, hard, ties)

        bpm = tempo_map(self.tempo, self.sections, self.n_bars, self.duration, self.spans)
        score = Score(b.cue, self.key, self.tempo, self.n_bars, self.duration, self.sections, self.parts, bpm,
                      self.motif, b.ending, final_tok == "1:M", [], self.range_fixes, self.statements)
        for part in self.parts.values():
            lead = part.kind == "melody"
            humanize(part.notes, self.rng, score.bpm_at, part.instrument in LEGATO_INSTRUMENTS, lead)
            sustained = part.kind in SUSTAINED and part.instrument in LEGATO_INSTRUMENTS | {"choir_ooh",
                                                                                              "synth_pad"}
            part.cc.append((0.0, 7, 100))
            for beat, val in phrase_expression(part.notes, lambda bt: self.curve(bt / BEATS),
                                               self.n_bars * BEATS, sustained):
                part.cc.append((beat, 11, val))
                if sustained:
                    part.cc.append((beat, 1, val))
            for bar in range(self.n_bars):
                part.cc.append((bar * BEATS, 91, int(40 + 50 * self.curve(bar))))
        if b.ending == "hard_stop":
            hit = score.sec((self.n_bars - 1) * BEATS)
            if self.duration - (hit + 1.5) > 0.5:
                score.rests.append((hit + 1.5, self.duration))
        return score


def compose(brief, duration: float, timing=None) -> Score:
    return Composer(brief, duration, timing).compose()


# ---- output -----------------------------------------------------------------------------------
def channel_map(score: Score) -> dict[str, int]:
    chans, free = {}, [c for c in range(16) if c != 9]
    for name, part in score.parts.items():
        chans[name] = 9 if not INSTRUMENTS[part.instrument].pitched else free.pop(0)
    return chans


def write_midi(score: Score, path: Path) -> None:
    mid = mido.MidiFile(type=1, ticks_per_beat=TPB)
    meta = mido.MidiTrack()
    mid.tracks.append(meta)
    events: list[tuple[int, mido.MetaMessage]] = [(0, mido.MetaMessage("time_signature", numerator=4, denominator=4))]
    last = None
    for beat, b in enumerate(score.bpm):
        if last is None or abs(b - last) > 1e-6:
            events.append((beat * TPB, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(b))))
            last = b
    for s in score.sections:
        events.append((s.start_bar * BEATS * TPB, mido.MetaMessage("marker", text=f"S{s.index}:{s.feel}")))
    events.append((0, mido.MetaMessage("text", text="motif=" + json.dumps(score.motif.as_dict()))))
    _flush(meta, events)
    for name, ch in channel_map(score).items():
        part = score.parts[name]
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        ev: list[tuple[int, object]] = [(0, mido.MetaMessage("track_name", name=name)),
                                        (0, mido.MetaMessage("instrument_name", name=part.instrument))]
        if ch != 9:
            ev.append((0, mido.Message("program_change", channel=ch, program=part.program)))
        for beat, ctl, val in part.cc:
            ev.append((int(round(beat * TPB)), mido.Message("control_change", channel=ch, control=ctl, value=val)))
        for n in part.notes:
            on = int(round(n.start * TPB))
            off = max(on + 1, int(round((n.start + n.dur) * TPB)))
            ev.append((on, mido.Message("note_on", channel=ch, note=n.pitch, velocity=n.vel)))
            ev.append((off, mido.Message("note_off", channel=ch, note=n.pitch, velocity=0)))
        _flush(tr, ev)
    path.parent.mkdir(parents=True, exist_ok=True)
    mid.save(path)


def _flush(track: mido.MidiTrack, events: list) -> None:
    order = {"note_off": 0, "control_change": 1, "program_change": 1, "note_on": 2}
    events.sort(key=lambda e: (e[0], order.get(getattr(e[1], "type", ""), -1)))
    now = 0
    for tick, msg in events:
        track.append(msg.copy(time=tick - now))
        now = tick


def score_summary(score: Score) -> dict:
    chans = channel_map(score)
    bs = score.beat_seconds()
    return {
        "cue": score.cue, "composer_version": COMPOSER_VERSION, "key": str(score.key), "tempo": score.tempo,
        "bars": score.bars, "duration": score.duration, "ending": score.ending, "picardy": score.picardy,
        "motif": score.motif.as_dict(), "statements": score.statements, "rests": score.rests,
        "range_fixes": score.range_fixes,
        "sections": [{**asdict(s), "start_sec": round(bs[s.start_bar * BEATS], 3),
                      "end_sec": round(bs[s.end_bar * BEATS], 3)} for s in score.sections],
        "parts": [{"name": n, "instrument": p.instrument, "kind": p.kind, "channel": chans[n],
                   "program": p.program, "notes": len(p.notes), "drums": chans[n] == 9}
                  for n, p in score.parts.items()],
    }
