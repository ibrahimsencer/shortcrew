"""Cue brief: the only thing written per cue. Pydantic schema with human-readable errors.

Order between numeric arc points and cut:N points is only known once the video's cuts are
detected; the fit stage (phase 4) checks it again then.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, ValidationError, ValidationInfo, field_validator, \
    model_validator

from . import config
from .compose.orchestrate import AVOID_TAGS, INSTRUMENTS, MELODY_VOICES
from .compose.theory import TR_ASCII, parse_key

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}
DURATION_RANGE = (3.0, 1200.0)
TEMPO_RANGE = (30, 200)
ENDINGS = ("resolved", "unresolved", "hard_stop", "fade")
STYLE_CHOICES = ("auto", "richter", "isikli", "none")
AI_LAYERS = ("none", "texture", "reorchestrate", "full")
TARGETS = tuple(config.TARGET_LUFS)
FIELD_ORDER = ("cue", "duration", "video", "voiceover", "emotion_arc", "key", "tempo", "palette", "avoid",
               "ending", "ai_layer", "seed", "target")

_CUE_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_CUT_RE = re.compile(r"cut\s*:\s*(\d+)")


class BriefError(Exception):
    """A brief that cannot be used. `problems` are short, human-readable lines."""

    def __init__(self, source: str | Path, problems: list[str]):
        self.source = str(source)
        self.problems = problems
        super().__init__(f"{source}: " + "; ".join(problems))


def _suggest(word: str, options) -> str:
    match = difflib.get_close_matches(str(word), list(options), n=1, cutoff=0.6)
    return f" Did you mean '{match[0]}'?" if match else ""


def _norm(value: Any) -> str:
    return re.sub(r"[\s-]+", "_", str(value).strip().translate(TR_ASCII).lower())


def _number(value: Any, what: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"expected {what}, got '{value}'")
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"expected {what}, got '{value}'") from None


def _choice(value: Any, options: tuple[str, ...]) -> str:
    v = _norm(value)
    if v not in options:
        raise ValueError(f"'{value}' is not allowed.{_suggest(v, options)} Use one of: {', '.join(options)}")
    return v


class ArcPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    at: float | str
    feel: str
    intensity: float

    @field_validator("at", mode="before")
    @classmethod
    def _at(cls, v: Any) -> float | str:
        if isinstance(v, str):
            s = v.strip().lower()
            m = _CUT_RE.fullmatch(s)
            if m:
                if int(m.group(1)) < 1:
                    raise ValueError("cut numbers start at 1 (cut:1 is the first scene cut)")
                return f"cut:{int(m.group(1))}"
            try:
                v = float(s.rstrip("%").strip())
            except ValueError:
                raise ValueError(f"'{v}' — use a percent 0–100 (e.g. 35) or cut:N to snap to the Nth "
                                 "scene cut (e.g. cut:2)") from None
        x = _number(v, "a percent 0–100 or cut:N")
        if not 0 <= x <= 100:
            raise ValueError(f"{x:g} is outside 0–100 (percent of the cue's length)")
        return x

    @field_validator("feel", mode="before")
    @classmethod
    def _feel(cls, v: Any) -> str:
        f = _norm(v)
        if f not in config.FEELS:
            raise ValueError(f"unknown feel '{v}'.{_suggest(f, config.FEELS)} Known: {', '.join(config.FEELS)}")
        return f

    @field_validator("intensity", mode="before")
    @classmethod
    def _intensity(cls, v: Any) -> float:
        x = _number(v, "a number 0–1")
        if not 0 <= x <= 1:
            raise ValueError(f"{v} is outside 0–1 (0 = barely there, 1 = full orchestra)")
        return x


class Brief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cue: str
    duration: float | str = "auto"
    video: str | None = None
    voiceover: str | None = None
    emotion_arc: list[ArcPoint]
    key: str = "auto"
    tempo: int | str = "auto"
    palette: list[str]
    avoid: list[str] = Field(default_factory=list)
    ending: str = "resolved"
    style: str = "auto"
    ai_layer: str = "none"
    seed: int = 1
    target: str = "youtube"

    _warnings: list[str] = PrivateAttr(default_factory=list)
    _video_path: Path | None = PrivateAttr(default=None)
    _voiceover_path: Path | None = PrivateAttr(default=None)

    # ---- single fields -------------------------------------------------------------------------
    @field_validator("cue", mode="before")
    @classmethod
    def _cue(cls, v: Any) -> str:
        s = str(v).strip()
        if not _CUE_RE.fullmatch(s):
            hint = re.sub(r"[^a-z0-9_-]+", "_", s.translate(TR_ASCII).lower()).strip("_-")[:64] or "my_cue"
            raise ValueError(f"'{v}' — use lowercase letters, digits, _ or - (e.g. '{hint}'); "
                             "it becomes the folder out/<cue>/")
        return s

    @field_validator("duration", mode="before")
    @classmethod
    def _duration(cls, v: Any) -> float | str:
        if isinstance(v, str):
            s = v.strip().lower()
            if s == "auto":
                return "auto"
            s = re.sub(r"\s*(s|sec|secs|seconds|sn|saniye)$", "", s)
            try:
                v = float(s)
            except ValueError:
                raise ValueError(f"'{v}' — give seconds (e.g. 45) or 'auto' to take the video's length") from None
        x = _number(v, "seconds or 'auto'")
        lo, hi = DURATION_RANGE
        if not lo <= x <= hi:
            raise ValueError(f"{x:g} s is outside {lo:g}–{hi:g} s")
        return x

    @field_validator("tempo", mode="before")
    @classmethod
    def _tempo(cls, v: Any) -> int | str:
        if isinstance(v, str):
            s = v.strip().lower()
            if s == "auto":
                return "auto"
            v = re.sub(r"\s*bpm$", "", s)
        x = _number(v, "bpm (e.g. 72) or 'auto'")
        lo, hi = TEMPO_RANGE
        if not lo <= x <= hi:
            raise ValueError(f"{x:g} bpm is outside {lo}–{hi} bpm")
        return int(round(x))

    @field_validator("key", mode="before")
    @classmethod
    def _key(cls, v: Any) -> str:
        s = str(v).strip()
        return "auto" if s.lower() == "auto" else str(parse_key(s))

    @field_validator("palette", mode="before")
    @classmethod
    def _palette(cls, v: Any) -> list[str]:
        items = [v] if isinstance(v, str) else v
        if not isinstance(items, list) or not items:
            raise ValueError("list at least one instrument, e.g. [piano, cello_solo, strings]")
        out: list[str] = []
        bad: list[str] = []
        for item in items:
            n = _norm(item)
            if n not in INSTRUMENTS:
                hint = _suggest(n, INSTRUMENTS) or f" Known: {', '.join(INSTRUMENTS)}"
                bad.append(f"'{item}' is not a known instrument.{hint}")
            elif n in out:
                bad.append(f"'{item}' is listed twice")
            else:
                out.append(n)
        if bad:
            raise ValueError("\n".join(bad))
        return out

    @field_validator("avoid", mode="before")
    @classmethod
    def _avoid(cls, v: Any) -> list[str]:
        if v is None:
            return []
        items = [v] if isinstance(v, str) else v
        if not isinstance(items, list):
            raise ValueError("expected a list, e.g. [drums, synth, vocals]")
        allowed = [*AVOID_TAGS, *INSTRUMENTS]
        out: list[str] = []
        bad: list[str] = []
        for item in items:
            n = _norm(item)
            if n not in allowed:
                hint = _suggest(n, allowed) or f" Tags: {', '.join(AVOID_TAGS)}, or any instrument name"
                bad.append(f"'{item}' is not a tag or instrument.{hint}")
            elif n not in out:
                out.append(n)
        if bad:
            raise ValueError("\n".join(bad))
        return out

    @field_validator("style", mode="before")
    @classmethod
    def _style(cls, v: Any) -> str:
        return _choice(v, STYLE_CHOICES)

    @field_validator("ending", mode="before")
    @classmethod
    def _ending(cls, v: Any) -> str:
        return _choice(v, ENDINGS)

    @field_validator("ai_layer", mode="before")
    @classmethod
    def _ai_layer(cls, v: Any) -> str:
        return _choice(v, AI_LAYERS)

    @field_validator("target", mode="before")
    @classmethod
    def _target(cls, v: Any) -> str:
        return _choice(v, TARGETS)

    @field_validator("seed", mode="before")
    @classmethod
    def _seed(cls, v: Any) -> int:
        x = _number(v, "a whole number ≥ 0")
        if x < 0 or x != int(x):
            raise ValueError(f"{v} — use a whole number ≥ 0")
        return int(x)

    # ---- across fields -------------------------------------------------------------------------
    @model_validator(mode="after")
    def _cross(self, info: ValidationInfo) -> "Brief":
        ctx = info.context or {}
        base_dirs: list[Path] = ctx.get("base_dirs") or [Path.cwd()]
        commercial = ctx.get("commercial", config.COMMERCIAL_DEFAULT)
        problems: list[str] = []
        warnings: list[str] = []

        for field, exts in (("video", VIDEO_EXT), ("voiceover", AUDIO_EXT)):
            value = getattr(self, field)
            if value is None:
                continue
            if field == "voiceover" and str(value).strip().lower() == "video":
                self.voiceover = "video"
                if self.video is None:
                    problems.append("voiceover: 'video' uses the video's own sound as the voice, but there is no video:")
                continue
            found = _find_file(value, base_dirs)
            if found is None:
                problems.append(f"{field}: file not found: {value} (looked in {', '.join(map(str, base_dirs))})")
            elif found.suffix.lower() not in exts:
                problems.append(f"{field}: '{found.name}' — expected one of {', '.join(sorted(exts))}")
            else:
                setattr(self, f"_{field}_path", found)

        if self.duration == "auto" and self.video is None:
            problems.append("duration: 'auto' takes the length from the video, but there is no video: — "
                            "add video: or give seconds (e.g. duration: 45)")

        arc = self.emotion_arc
        if len(arc) < 2:
            problems.append("emotion_arc: give at least 2 points (where it starts and where it goes)")
        if arc and arc[0].at != 0:
            problems.append(f"emotion_arc[0].at: the arc must start at 0 (first point is at {arc[0].at})")
        nums = [(i, p.at) for i, p in enumerate(arc) if isinstance(p.at, float)]
        for (_, a0), (i1, a1) in zip(nums, nums[1:]):
            if a1 <= a0:
                problems.append(f"emotion_arc[{i1}].at: {a1:g} comes after {a0:g} — points must move forward in time")
        cuts = [p.at for p in arc if isinstance(p.at, str)]
        if cuts and self.video is None:
            problems.append(f"emotion_arc: {', '.join(cuts)} snaps to scene cuts, which needs video:")
        cut_numbers = [int(c.split(":")[1]) for c in cuts]
        if cut_numbers != sorted(set(cut_numbers)):
            problems.append("emotion_arc: cut:N points must go up without repeats (cut:1, cut:3, …)")
        if len(arc) >= 2 and len({p.intensity for p in arc}) == 1:
            warnings.append("emotion_arc: every point has the same intensity — the cue will feel flat")
        peak = max(arc, key=lambda p: p.intensity) if arc else None
        if peak is not None and isinstance(peak.at, float) and len(arc) >= 3 and peak.at < 40:
            warnings.append(f"emotion_arc: the peak is at {peak.at:g}% — drama usually peaks around 65–75%")

        avoid = set(self.avoid)
        for name in self.palette:
            hit = sorted((INSTRUMENTS[name].avoid_tags | {name}) & avoid)
            if hit:
                problems.append(f"palette: '{name}' conflicts with avoid: {', '.join(hit)} — remove one of them")
        if not any(n in MELODY_VOICES for n in self.palette):
            problems.append("palette: nothing here can carry the motif — add a melody voice such as "
                            "piano, cello_solo, violin_solo, oboe, english_horn, flute or horn")
        if len(self.palette) > 5:
            warnings.append(f"palette: {len(self.palette)} instruments; 3–5 keeps the score clear and the motif audible")

        errors, lic_warnings = config.license_problems(config.AI_LAYER_COMPONENTS[self.ai_layer],
                                                        commercial=commercial)
        for e in errors:
            problems.append(f"ai_layer: '{self.ai_layer}' needs {e}. Renders are commercial by default "
                            "(commercial use) — use 'texture' or 'full', or --non-commercial for a private test")
        warnings += [f"ai_layer: {w}" for w in lic_warnings]

        if problems:
            raise ValueError("\n".join(problems))
        self._warnings = warnings
        return self

    # ---- convenience ---------------------------------------------------------------------------
    @property
    def warnings(self) -> list[str]:
        return list(self._warnings)

    @property
    def video_path(self) -> Path | None:
        return self._video_path

    @property
    def voiceover_path(self) -> Path | None:
        return self._voiceover_path


def _find_file(value: str, base_dirs: list[Path]) -> Path | None:
    p = Path(value).expanduser()
    candidates = [p] if p.is_absolute() else [d / p for d in base_dirs]
    return next((c.resolve() for c in candidates if c.is_file()), None)


def _loc(loc: tuple) -> str:
    out = ""
    for part in loc:
        out += f"[{part}]" if isinstance(part, int) else (f".{part}" if out else str(part))
    return out


def format_errors(err: ValidationError) -> list[str]:
    """Pydantic errors -> one readable line per problem, prefixed with the field path."""
    lines: list[str] = []
    for e in err.errors(include_url=False):
        path, kind = _loc(e["loc"]), e["type"]
        msg = e["msg"].removeprefix("Value error, ")
        if kind == "missing":
            msgs = ["missing — this field is required"]
        elif kind == "extra_forbidden":
            fields = ArcPoint.model_fields if len(e["loc"]) > 1 else Brief.model_fields
            msgs = [f"unknown field.{_suggest(str(e['loc'][-1]), fields)}"]
        elif kind in ("list_type",):
            msgs = ["expected a list, e.g. [a, b, c]"]
        elif kind in ("model_type", "dict_type", "model_attributes_type"):
            msgs = ["expected 'field: value' pairs, e.g. {at: 0, feel: calm, intensity: 0.2}"]
        elif kind in ("string_type",):
            msgs = [f"expected text, got '{e.get('input')}'"]
        else:
            msgs = msg.split("\n")
        # Messages from the cross-field check already carry their own path.
        lines += [m if not path else f"{path}: {m}" for m in msgs]
    return lines


def validate_brief(data: Any, *, source: str | Path = "<brief>", base_dirs: list[Path] | None = None,
                   commercial: bool = config.COMMERCIAL_DEFAULT) -> Brief:
    if data is None:
        raise BriefError(source, ["the file is empty"])
    if not isinstance(data, dict):
        raise BriefError(source, ["a brief is a list of 'field: value' lines (a YAML mapping)"])
    dirs = list(dict.fromkeys((base_dirs or [Path.cwd()])))
    try:
        return Brief.model_validate(data, context={"base_dirs": dirs, "commercial": commercial})
    except ValidationError as e:
        raise BriefError(source, format_errors(e)) from None


def load_brief(path: str | Path, *, commercial: bool = config.COMMERCIAL_DEFAULT) -> Brief:
    p = Path(path)
    if not p.is_file():
        raise BriefError(path, [f"file not found: {path}"])
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        where = f"line {mark.line + 1}, column {mark.column + 1}: " if mark else ""
        raise BriefError(path, [f"YAML syntax — {where}{getattr(e, 'problem', None) or e}"]) from None
    dirs = [Path.cwd().resolve(), p.parent.resolve(), config.ROOT]
    return validate_brief(data, source=path, base_dirs=dirs, commercial=commercial)


def summary(b: Brief) -> str:
    dur = "auto (video)" if b.duration == "auto" else f"{b.duration:g}s"
    tempo = "auto" if b.tempo == "auto" else f"{b.tempo} bpm"
    return (f"OK {b.cue} | {dur} | {b.key} | {tempo} | {len(b.palette)} instruments | ai:{b.ai_layer} | "
            f"{b.target} {config.TARGET_LUFS[b.target]:g} LUFS")


def _yaml_scalar(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, (int, bool)) or v is None:
        return json.dumps(v)
    s = str(v)
    plain = s == s.strip() and s and not re.search(r"[:#\[\]{},&*!|>'\"%@`]", s)
    return s if plain else json.dumps(s, ensure_ascii=False)


def brief_to_yaml(data: dict) -> str:
    """Brief dict -> YAML in the house style (flow-style arc points, one field per line)."""
    lines: list[str] = []
    for k in FIELD_ORDER:
        if data.get(k) is None:
            continue
        v = data[k]
        if k == "emotion_arc":
            lines.append("emotion_arc:")
            lines += [f"  - {{at: {_yaml_scalar(p['at'])}, feel: {p['feel']}, intensity: {_yaml_scalar(p['intensity'])}}}"
                      for p in v]
        elif isinstance(v, list):
            lines.append(f"{k}: [{', '.join(_yaml_scalar(x) for x in v)}]")
        else:
            lines.append(f"{k}: {_yaml_scalar(v)}")
    return "\n".join(lines) + "\n"
