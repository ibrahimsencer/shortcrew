"""fit -> compose -> render -> mix -> mux -> check/repair, each stage cached by content hash in out/<cue>/.

Re-running after a mix-only change does not re-compose or re-render. With a video, its scene cuts set
the section timing (fit), the voice-over ducks the music (mix) and the result is put under the picture
(mux). The AI layer (phase 5) slots in between render and mix.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import config
from .compose.arrange import COMPOSER_VERSION, compose, score_summary, write_midi
from .mix.master import DEFAULT_PARAMS, MIX_VERSION, master
from .qa.checks import check_mp4, run_checks
from .qa.repair import ORDER, plan
from .qa.report import write_json
from .render import sfz, stems
from .video import cuts as vcuts
from .video import fit as vfit
from .video.mux import decode_audio, mux

RENDER_VERSION = "2.0"
STAGES = ["compose", "render", "ai", "mix", "mux"]


class PipelineError(Exception):
    pass


def _hash(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _code(*packages: str) -> str:
    """Hash of the stage's source files, so a code change invalidates its cached output."""
    root = Path(__file__).parent
    files = sorted(f for pkg in packages for f in (root / pkg).glob("*.py"))
    return _hash([f.read_text(encoding="utf-8") for f in files])


def _file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _soundfont() -> tuple[Path, str]:
    entry = config.load_manifest()["assets"]["generaluser_gs"]
    path = config.asset_path(entry)
    if path is None or not path.is_file():
        raise PipelineError("SF2 soundfont missing: run python scripts/fetch_assets.py generaluser_gs")
    return path, entry.get("sha256") or ""


class Run:
    def __init__(self, brief, out_root: Path | None = None, ai_device: str | None = None):
        self.brief = brief
        self.dir = (out_root or config.OUT) / brief.cue
        self.dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.dir / "cache.json"
        try:
            self.cache = json.loads(self.cache_file.read_text())
        except (OSError, json.JSONDecodeError):
            self.cache = {}
        self.video = brief.video_path
        self.timing = None
        self.video_facts: dict = {}
        self.state = {"renderer": "sfz" if sfz.available() else "sf2", "mix": dict(DEFAULT_PARAMS)}
        self.timings: dict[str, float] = {}
        self.cached: list[str] = []
        self.keys: dict[str, str] = {}
        self.notes: list[str] = []
        if self.state["renderer"] == "sf2":
            self.notes.append("SFZ orchestra unavailable (sfizz_render or VSCO missing): rendered with SF2")
        if self.video is None and brief.duration == "auto":
            raise PipelineError("duration: auto takes the length from the video, but there is no video:")
        self.duration = float(brief.duration) if self.video is None else None
        self.ai_on = brief.ai_layer != "none"
        if self.ai_on:
            from .doctor import detect_device
            device = ai_device or detect_device()
            if device == "cpu" and ai_device is None:
                self.ai_on = False
                self.notes.append(f"ai_layer '{brief.ai_layer}' skipped: no GPU (CPU only); "
                                  "pass --ai-device cpu to wait for a slow CPU run")

    # paths
    @property
    def midi(self) -> Path:
        return self.dir / "score.mid"

    @property
    def final(self) -> Path:
        return self.dir / "final.wav"

    def _stage(self, name: str, key: str, outputs: list[Path], force: bool, fn) -> None:
        self.keys[name] = key
        if not force and self.cache.get(name) == key and all(p.exists() for p in outputs):
            self.cached.append(name)
            return
        t = time.perf_counter()
        fn()
        self.timings[name] = round(time.perf_counter() - t, 2)
        self.cache[name] = key
        write_json(self.cache_file, self.cache)

    @property
    def mp4(self) -> Path:
        return self.dir / "final.mp4"

    def fit(self) -> None:
        """Video facts (length, cuts; cached per video file) and the section timing plan."""
        if self.video is None:
            return
        sha = _file_sha(self.video)
        facts_file = self.dir / "video.json"
        try:
            facts = json.loads(facts_file.read_text())
        except (OSError, json.JSONDecodeError):
            facts = {}
        if facts.get("sha") != sha or facts.get("code") != _code("video"):
            t = time.perf_counter()
            facts = {"sha": sha, "code": _code("video"), "threshold": vcuts.SCENE_THRESHOLD, **vcuts.probe(self.video),
                     "cuts": vcuts.detect_cuts(self.video)}
            write_json(facts_file, facts)
            self.timings["fit"] = round(time.perf_counter() - t, 2)
        else:
            self.cached.append("fit")
        self.video_facts = facts
        video_len = facts["duration"]
        if self.brief.duration != "auto" and abs(float(self.brief.duration) - video_len) > 0.05:
            self.notes.append(f"duration {float(self.brief.duration):g}s ignored: the video is {video_len:.2f}s")
        self.duration = video_len
        from .compose.arrange import resolve_tempo
        try:
            self.timing = vfit.plan(self.brief.emotion_arc, video_len, facts["cuts"], self.brief.tempo,
                                    resolve_tempo(self.brief) if self.brief.tempo == "auto" else int(self.brief.tempo))
        except vfit.FitError as e:
            raise PipelineError(str(e)) from None
        self.notes += self.timing.snapped
        write_json(self.dir / "fit.json", self.timing.as_dict())

    def compose(self, force: bool = False) -> None:
        b = self.brief
        if self.duration is None:
            self.fit()
        comp = b.model_dump(exclude={"target", "ai_layer", "voiceover", "duration", "video"})
        timing = self.timing.as_dict() if self.timing else None
        key = _hash(comp, self.duration, timing, COMPOSER_VERSION, _code("compose"), _code("video"))

        def go():
            score = compose(b, self.duration, self.timing)
            write_midi(score, self.midi)
            write_json(self.dir / "score.json", score_summary(score))

        self._stage("compose", key, [self.midi, self.dir / "score.json"], force, go)
        self.score = json.loads((self.dir / "score.json").read_text())

    def render(self, force: bool = False) -> None:
        sf, sf_sha = _soundfont()
        assets = config.load_manifest()["assets"]
        sfz_pins = [assets.get(a, {}).get("sha256") for a in ("vsco2_ce", "sfizz_render")]
        key = _hash(self.keys["compose"], sf_sha, self.state["renderer"], sfz_pins, RENDER_VERSION, _code("render"))
        render_json = self.dir / "render.json"

        def go():
            facts = stems.render(self.midi, self.score["parts"], sf, config.SAMPLE_RATE, self.score["duration"],
                                 self.dir / "stems", use_sfz=self.state["renderer"] == "sfz")
            write_json(render_json, facts)

        self._stage("render", key, [render_json], force, go)
        self.render_facts = json.loads(render_json.read_text())

    def ai(self, force: bool = False) -> None:
        self.ai_facts = {"kept": False}
        if not self.ai_on:
            return
        from .ai import acestep, layer
        offset = self.state.get("ai_seed_offset", 0)
        key = _hash(self.keys["compose"], self.brief.ai_layer, self.brief.seed, offset,
                    config.load_manifest()["assets"]["acestep_v15"].get("license"), _code("ai"))
        ai_json = self.dir / "ai.json"
        if self.brief.ai_layer != "reorchestrate" and not acestep.available() and not (
                self.cache.get("ai") == key and ai_json.exists()):
            self.notes.append(f"ai_layer '{self.brief.ai_layer}' skipped: ACE-Step API not running at "
                              f"{config.ACESTEP_API} (see cinescore doctor)")
            return

        def go():
            write_json(ai_json, layer.make(self.brief, self.score, config.SAMPLE_RATE, self.dir / "ai",
                                           seed_offset=offset))

        self._stage("ai", key, [ai_json], force, go)
        self.ai_facts = json.loads(ai_json.read_text())
        if not self.ai_facts["kept"]:
            self.notes.append(f"ai_layer '{self.brief.ai_layer}' dropped (fell back to none): "
                              f"{self.ai_facts.get('reason')}")

    def _voice(self) -> tuple[Path | None, str | None]:
        vo = self.brief.voiceover
        if vo is None:
            return None, None
        if vo == "video":
            if not self.video_facts.get("has_audio"):
                raise PipelineError("voiceover: video, but the video has no sound track")
            return self.video, self.video_facts["sha"]
        path = self.brief.voiceover_path
        return path, _file_sha(path)

    def mix(self, force: bool = False) -> None:
        vpath, vsha = self._voice()
        ai_key = self.keys.get("ai") if self.ai_facts.get("kept") else None
        key = _hash(self.keys["render"], ai_key, self.state["mix"], self.brief.target, vsha, MIX_VERSION, _code("mix"))
        mix_json = self.dir / "mix.json"

        def go():
            voice = None
            if vpath is not None:
                import numpy as np
                from scipy.io import wavfile
                wav = decode_audio(vpath, self.dir / "voice.wav", config.SAMPLE_RATE)
                _, voice = wavfile.read(wav)
                n = int(round(self.score["duration"] * config.SAMPLE_RATE))
                voice = voice.astype(np.float32)[:n]
                if len(voice) < n:
                    voice = np.concatenate([voice, np.zeros((n - len(voice), 2), dtype=np.float32)])
            ai = None
            if self.ai_facts.get("kept"):
                ai = (self.ai_facts["mode"], Path(self.ai_facts["path"]))
            facts = master(self.render_facts["stems"], self.score["parts"], self.score, self.brief.target,
                           self.final, self.state["mix"], voice, ai)
            write_json(mix_json, facts)

        self._stage("mix", key, [self.final, mix_json], force, go)
        self.mix_facts = json.loads(mix_json.read_text())

    def mux(self, force: bool = False) -> None:
        if self.video is None:
            return
        key = _hash(self.keys["mix"], self.video_facts["sha"], _code("video"))

        def go():
            mux(self.video, self.final, self.mp4, self.duration)

        self._stage("mux", key, [self.mp4], force, go)

    def context(self) -> dict:
        ctx = {"duration": self.score["duration"], "target": self.brief.target, "rests": self.score["rests"],
               "midi": str(self.midi), "parts": self.score["parts"], "render": self.render_facts,
               "voiceover": self.brief.voiceover, "sections": self.score["sections"],
               "mask": getattr(self, "mix_facts", {}).get("mask"),
               "ai": getattr(self, "ai_facts", {"kept": False})}
        write_json(self.dir / "qa_context.json", ctx)
        return ctx

    def run(self, stop_after: str = "check") -> dict:
        fixes: list[str] = []
        stop_reason = None
        start = "compose"
        result: dict = {}
        for attempt in range(config.REPAIR_BUDGET + 1):
            for stage in STAGES:
                force = attempt > 0 and ORDER[stage] >= ORDER[start]
                getattr(self, stage)(force=force)
                if stage == stop_after:
                    return self.report({"status": "PARTIAL", "metrics": {}, "failures": []}, fixes, None, stop_after)
            t = time.perf_counter()
            result = run_checks(self.final, self.context())
            if self.video is not None:
                audio = decode_audio(self.mp4, self.dir / "mp4_audio.wav", config.SAMPLE_RATE)
                mp4 = check_mp4(audio, self.duration, self.brief.target, config.TRUE_PEAK_MAX)
                result["metrics"]["mp4"] = mp4["metrics"]
                result["failures"] += mp4["failures"]
                result["status"] = "FAIL" if result["failures"] else "PASS"
            self.timings["check"] = round(self.timings.get("check", 0) + time.perf_counter() - t, 2)
            if result["status"] == "PASS" or attempt == config.REPAIR_BUDGET:
                break
            stage, notes, stop_reason = plan(result["failures"], self.state)
            fixes += notes
            if stop_reason or stage is None:
                break
            start = stage
        return self.report(result, fixes, stop_reason, "check")

    def _renderer_label(self) -> str | None:
        r = getattr(self, "render_facts", {}).get("renderer")
        ai = getattr(self, "ai_facts", {})
        if r and ai.get("kept"):
            if ai["mode"] == "full":
                return f"acestep:full"
            r += f"+acestep:{ai['mode']}"
        return r

    def report(self, result: dict, fixes: list[str], stop_reason: str | None, last_stage: str) -> dict:
        rep = {
            "status": result["status"], "cue": self.brief.cue, "last_stage": last_stage,
            "metrics": result.get("metrics", {}), "failures": result.get("failures", []),
            "not_applicable": result.get("not_applicable", []), "fixes": fixes, "stop_reason": stop_reason,
            "renderer": self._renderer_label(), "model": getattr(self, "ai_facts", {}).get("model"),
            "ai": getattr(self, "ai_facts", None),
            "timings_s": self.timings, "cached_stages": sorted(set(self.cached)), "notes": self.notes,
            "range_fixes": getattr(self, "score", {}).get("range_fixes", []),
            "outputs": {"midi": str(self.midi), "final": str(self.final),
                        **({"mp4": str(self.mp4)} if self.video is not None else {})},
            "video": ({"cuts": self.video_facts.get("cuts"), "duration": self.duration,
                       "sections_at": self.timing.times if self.timing else None,
                       "tempo": self.timing.tempo if self.timing else None,
                       "section_bpm": self.timing.bpm if self.timing else None} if self.video is not None else None),
        }
        write_json(self.dir / "report.json", rep)
        return rep


def summary_line(rep: dict) -> str:
    m = rep["metrics"]
    if rep["status"] == "PARTIAL":
        return f"OK {rep['cue']} | {rep['last_stage']} done → {Path(rep['outputs']['final']).parent}"
    renderer = "+".join(e if e.startswith("acestep") else e.split(":")[0] for e in (rep["renderer"] or "?").split("+"))
    m = m.get("mp4", m)
    line = (f"{rep['status']} {rep['cue']} | {m.get('duration_s', 0):.1f}s | {m.get('lufs', 0):.1f} LUFS | "
            f"{m.get('true_peak_dbtp', 0):.1f} dBTP | {renderer} | {len(rep['fixes'])} fixes")
    if rep.get("video") and rep["video"].get("cuts") is not None:
        line += f" | {len(rep['video']['cuts'])} cuts"
    if rep["status"] == "FAIL":
        line += " | " + ", ".join(f["code"] for f in rep["failures"])
        if rep["stop_reason"]:
            line += f" | stopped: {rep['stop_reason']}"
    return line
