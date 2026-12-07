"""Measured quality gate for a finished video. Free and local (ffmpeg + numpy + faster-whisper).

Checks: format, loudness, true peak, clipping, music harshness, dead air, the hook (first 1.5 s),
frozen picture, speech rate, and the script vs what is actually heard. Also writes two contact sheets
(hook.jpg: first 2 s; overview.jpg: whole video) so a vision-capable critic can *look* at the video.

Thresholds are calibrated on real creator verdicts, not guessed (see THRESHOLDS notes)."""
import difflib, json, os, re, subprocess, unicodedata
import numpy as np
from ..config import ffmpeg, CFG

# --- thresholds (with the evidence they came from) ---
LUFS = (-16.5, -13.0)
TP_MAX = -1.0
CLIP_ERR = 5e-4            # share of samples at full scale; a rejected video had 0.26%, liked ones < 0.004%
MUSIC_WARN, MUSIC_ERR = 0.009, 0.011   # 5–12 kHz energy share in speech-free parts of the final mix. Music the creator
                                       # called "grating" measured 0.012–0.020; after the cleaning chain 0.005–0.006.
                                       # Used only when no music stem is available: it also hears breaths and "s" sounds
                                       # that Whisper's word ends cut short (a sibilant voice read 0.049 over a 0.0000 bed).
STEM_WARN, STEM_ERR = 0.010, 0.013     # the same share measured on the bed alone (work/music.wav). Provisional: cleaned
                                       # library beds 0.0000–0.0092 (0.0092 = a bed the creator chose), raw beds before the
                                       # cleaning chain 0.014–0.024. Recalibrate as verdicts arrive.
HOOK_S = 1.5
FREEZE_S = 4.0
DEAD_AIR_S = 1.2


def _ff(args):
    return subprocess.run([ffmpeg(), "-hide_banner", "-nostats"] + args, capture_output=True, text=True).stderr


def meta(v):
    s = _ff(["-i", v]); d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    dur = int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0
    wh = re.search(r"Video: .*?(\d{3,4})x(\d{3,4})", s)
    return dict(duration=round(dur, 2), w=int(wh[1]) if wh else 0, h=int(wh[2]) if wh else 0, audio="Audio:" in s,
                mb=round(os.path.getsize(v) / 1e6, 1))


def loudness(v):
    s = _ff(["-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"]); tail = s[s.rfind("Summary:"):]
    g = lambda p: float(re.search(p, tail)[1]) if re.search(p, tail) else None
    return dict(lufs=g(r"I:\s+(-?[\d.]+) LUFS"), tp=g(r"Peak:\s+(-?[\d.]+) dBFS"))


def pcm(v, sr=32000):
    p = subprocess.run([ffmpeg(), "-v", "error", "-i", v, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32), sr


def harshness(x, sr):
    n = 4096
    if len(x) < n: return 0.0
    fr = x[: len(x) // n * n].reshape(-1, n); fr = fr[np.sqrt((fr ** 2).mean(1)) > 1e-3]
    if not len(fr): return 0.0
    S = (np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)) ** 2).mean(0); f = np.fft.rfftfreq(n, 1 / sr)
    return round(float(S[(f >= 5000) & (f < 12000)].sum() / S[(f > 40) & (f < 15000)].sum()), 4)


def picture(v, dur):
    s = _ff(["-i", v, "-vf", f"scale=360:-2,freezedetect=n=0.002:d={FREEZE_S}", "-f", "null", "-"])
    fb = [float(t) for t in re.findall(r"freeze_start: ([\d.]+)", s)]; fe = [float(t) for t in re.findall(r"freeze_end: ([\d.]+)", s)]
    frozen = [(round(b, 2), round(fe[i] if i < len(fe) else dur, 2)) for i, b in enumerate(fb) if b < dur - 3]
    s2 = _ff(["-t", "3", "-i", v, "-vf", "scale=360:-2,freezedetect=n=0.001:d=0.4", "-f", "null", "-"])
    b2, e2 = re.search(r"freeze_start: ([\d.]+)", s2), re.search(r"freeze_end: ([\d.]+)", s2)
    first_motion = (float(e2[1]) if e2 else 3.0) if b2 and float(b2[1]) < .05 else 0.0
    s3 = _ff(["-t", "1.5", "-i", v, "-vf", "blackdetect=d=0.1:pic_th=0.995:pix_th=0.03", "-f", "null", "-"])
    black = re.search(r"black_start:0(?:\.0+)? black_end:([\d.]+)", s3)
    return dict(frozen=frozen, first_motion=round(first_motion, 2), black_open=float(black[1]) if black else 0)


def sheets(v, dur, outdir):
    os.makedirs(outdir, exist_ok=True)
    _ff(["-y", "-t", "2", "-i", v, "-vf", "fps=2,scale=270:-2,tile=4x1:padding=4", "-frames:v", "1", "-q:v", "4", f"{outdir}/hook.jpg"])
    _ff(["-y", "-i", v, "-vf", f"fps=1/{max(dur / 18, 1):.3f},scale=240:-2,tile=6x3:padding=4", "-frames:v", "1", "-q:v", "4", f"{outdir}/overview.jpg"])
    return [f"{outdir}/hook.jpg", f"{outdir}/overview.jpg"]


def norm(s):
    s = unicodedata.normalize("NFKC", (s or "").lower()); s = re.sub(r"\[[^\]]*\]|<[^>]*>", " ", s)
    s = re.sub(r"(\d)[.,](\d{3})\b", r"\1\2", s)
    return re.findall(r"[a-zçğıöşüâîû0-9']+", s)


def script_text(script):
    """What the viewer should understand: `text`, not the spelled-for-the-voice `say` ("zree hearts" is heard as "three")."""
    return " ".join((ln.get("text") or ln.get("say") or "") for ln in script.get("lines", []) if isinstance(ln, dict))


def run(video, script=None, whisper=None, outdir=None, quiet=False, music_stem=None):
    """Returns a report dict: {errors, warnings, ...measurements}."""
    R = {"video": os.path.abspath(video), "errors": [], "warnings": [], "ok": []}
    say = (lambda *a: None) if quiet else print
    def err(m): R["errors"].append(m); say(f"\033[31mERROR\033[0m {m}")
    def warn(m): R["warnings"].append(m); say(f"\033[33mWARN\033[0m  {m}")
    def ok(m): R["ok"].append(m); say(f"\033[32mok\033[0m    {m}")
    def music(mt, with_sfx=False):
        if mt is None: return
        R["music_harshness"] = mt
        if with_sfx and mt >= MUSIC_WARN: warn(f"music+sfx harshness {mt:.4f} (no speech; effects included, measure the music stem)")
        elif mt >= MUSIC_ERR: err(f"music harshness {mt:.4f} >= {MUSIC_ERR} (the range creators called grating): low-pass + de-ess the bed")
        elif mt >= MUSIC_WARN: warn(f"music harshness {mt:.4f}")
        else: ok(f"music harshness {mt:.4f}")

    M = meta(video); R["meta"] = M; dur = M["duration"]
    if (M["w"], M["h"]) == (1080, 1920): ok("1080x1920")
    elif M["w"] * 16 == M["h"] * 9: warn(f"{M['w']}x{M['h']} (vertical but not 1080p)")
    else: err(f"{M['w']}x{M['h']} is not 9:16")
    if dur > 60: warn(f"{dur} s: over 60 s")
    if M["audio"]:
        L = loudness(video); x, sr = pcm(video); R.update(L)
        if L["lufs"] is not None and LUFS[0] <= L["lufs"] <= LUFS[1]: ok(f"loudness {L['lufs']} LUFS")
        else: (err if L["lufs"] is None or abs(L["lufs"] + 14.5) > 4 else warn)(f"loudness {L['lufs']} LUFS (target {LUFS[0]}…{LUFS[1]})")
        if L["tp"] is not None and L["tp"] > TP_MAX: warn(f"true peak {L['tp']} dBTP (<= {TP_MAX})")
        clipped = int((np.abs(x) >= .999).sum()); share = clipped / max(len(x), 1); R["clipped"] = clipped
        if share > CLIP_ERR: err(f"clipping: {clipped} samples ({share * 100:.2f}%)")
        elif clipped: warn(f"clipping: {clipped} samples ({share * 100:.3f}%, minor)")
        s = _ff(["-i", video, "-af", f"silencedetect=n=-45dB:d={DEAD_AIR_S}", "-f", "null", "-"])
        for b in re.findall(r"silence_start: (-?[\d.]+)", s):
            if float(b) < dur - 2.5: warn(f"dead air from {float(b):.1f} s (no music bed?)")
        if music_stem and os.path.exists(music_stem):   # the bed alone: the gate when we have it
            xs, srs = pcm(music_stem); st = R["music_stem_harshness"] = harshness(xs, srs)
            if st >= STEM_ERR: err(f"music bed harshness {st:.4f} >= {STEM_ERR}: run the bed through music/clean.txt")
            elif st >= STEM_WARN: warn(f"music bed harshness {st:.4f}")
            else: ok(f"music bed harshness {st:.4f}")
    else:
        err("no audio track")
    P = picture(video, dur); R["picture"] = P
    if P["black_open"] > .5: err(f"opens on {P['black_open']} s of black (hook lost)")
    elif P["black_open"] > .1: warn(f"opens on {P['black_open']} s of black")
    for b, e in P["frozen"]: warn(f"frozen picture {b}–{e} s")
    R["sheets"] = sheets(video, dur, outdir or os.path.join(os.path.dirname(os.path.abspath(video)), "work", "check"))

    wm = whisper or CFG["whisper_model"]
    if M["audio"] and wm != "off":
        from faster_whisper import WhisperModel
        segs, inf = WhisperModel(wm, compute_type="int8").transcribe(video, word_timestamps=True, vad_filter=True,
                                                                     vad_parameters=dict(min_silence_duration_ms=400))
        words = [(w.start, w.end, w.word.strip()) for sg in segs for w in (sg.words or [])]
        R["speech"] = {"language": inf.language, "words": len(words)}
        if words:
            first = words[0][0]; rate = round(len(words) / max(words[-1][1] - first, .1), 2)
            R["speech"].update(first_word=round(first, 2), words_per_s=rate, transcript=" ".join(w for *_, w in words))
            if first <= HOOK_S: ok(f"hook: first word at {first:.2f} s")
            elif P["first_motion"] <= HOOK_S: ok(f"hook is visual: first word {first:.2f} s, picture moves at {P['first_motion']} s")
            else: err(f"late hook: first word {first:.2f} s and a still picture until {P['first_motion']} s")
            if inf.language == "en" and rate > 3.3: warn(f"fast delivery {rate} words/s (comfortable 2.3–3.0)")
            if inf.language == "en" and rate < 1.8: warn(f"slow delivery {rate} words/s")
            gaps, prev = [], 0.0
            for b, e, _ in words + [(dur, dur, "")]:
                if b - prev >= .6: gaps.append((prev + .1, b - .1))
                prev = max(prev, e)
            if sum(e - b for b, e in gaps) >= 2:
                gh = harshness(np.concatenate([x[int(b * sr):int(e * sr)] for b, e in gaps]), sr)
                if "music_stem_harshness" in R:
                    R["gap_harshness"] = gh; say(f"info  speech-free parts {gh:.4f} (bed + breaths + 's' tails; the bed is gated above)")
                else: music(gh)
            if script:
                exp, got = norm(script_text(script)), norm(R["speech"]["transcript"])
                if exp:
                    sm = difflib.SequenceMatcher(None, exp, got, autojunk=False); ratio = round(sm.ratio(), 3)
                    diff = [f"{op}: '{' '.join(exp[a:b])}' -> '{' '.join(got[c:d])}'" for op, a, b, c, d in sm.get_opcodes() if op != "equal"]
                    R["speech"].update(script_match=ratio, diff=diff[:25])
                    (ok if ratio >= .9 else warn if ratio >= .75 else err)(f"script match {ratio:.2f}")
                    for d_ in diff[:6]: say(f"        {d_}")
        else:
            ok("no speech (chat/screen format?); music measured on the whole track")
            music(harshness(x, sr), with_sfx=True)
    say(("FAIL" if R["errors"] else "PASS") + f": {len(R['errors'])} errors, {len(R['warnings'])} warnings")
    return R
