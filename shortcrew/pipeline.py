"""Script -> voice -> timed mix -> rendered 9:16 MP4.

  voice   each line spoken by the brand's (or script's) voice      -> work/line_XX.wav
  mix     lines placed, words timed by Whisper, music looped and ducked under speech, soft fades
                                                                     -> work/mix.wav + work/timeline.json
  render  the format's HTML scene is driven frame by frame (seek(t)) in headless Chrome, encoded with ffmpeg
                                                                     -> <project>/<id>.mp4
Lessons baked in (from real creator verdicts): music bed always present and ducked, no harsh synth effects,
the logo comes from the file, captions stay inside the platform safe zone, loudness -15 LUFS / -1.5 dBTP."""
import json, os, re, subprocess, sys, time, wave
from pathlib import Path
import numpy as np
from .config import CFG, ROOT, ffmpeg
from . import brand as B
from .scoring import compose_bed, is_composed

SR, FPS = 48000, 30
VOICE_FX = {  # optional colour applied after synthesis
    "deess": "highpass=f=80,deesser=i=0.4",   # default for qwen: its sibilants are strong; does not touch the accent
    "deep": "asetrate={sr}*0.8909,aresample={sr},atempo=1.1225,equalizer=f=110:t=q:w=1:g=3,equalizer=f=3200:t=q:w=1.5:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=90",
}


class Job:
    def __init__(self, script_path):
        self.script_path = Path(script_path).resolve()
        self.s = json.loads(self.script_path.read_text())
        self.brand = B.load(self.s["brand"])
        self.fmt = ROOT / "formats" / self.s.get("format", "narrated-illustration")
        self.dir = self.script_path.parent                    # a project folder: script.json, img/, work/, out mp4
        self.work = self.dir / "work"; self.work.mkdir(exist_ok=True)
        v = dict(self.brand["voice"]); v.update(self.s.get("voice", {})); self.voice = v
        self.out = self.dir / f"{self.s['id']}.mp4"


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


# ---------- voice ----------
def voice(j):
    """Speak every line with the brand's (or script's) voice. Changing the voice settings redoes all lines."""
    v = j.voice; engine = v.get("engine", "kokoro")
    lines = [{"say": ln.get("say") or ln["text"], "out": str(j.work / f"line_{i:02d}.wav")} for i, ln in enumerate(j.s["lines"])]
    sig = j.work / "voice.json"
    if not sig.exists() or json.loads(sig.read_text()) != v:          # new voice: start clean
        for f in list(j.work.glob("line_*.wav")) + [j.work / "voice_ref.wav"]: f.unlink(missing_ok=True)
    sig.write_text(json.dumps(v))
    if engine == "kokoro":
        job = {"models": os.path.expanduser(CFG["kokoro_models"]), "voice": v.get("voice", "af_heart"),
               "speed": v.get("speed", 1.0), "lang": v.get("lang", "en-us"), "lines": lines}
        py, prov = CFG["python_tts"], "kokoro_tts.py"
    elif engine == "qwen":
        if not CFG["python_qwen"]:
            raise SystemExit("voice engine qwen: set python_qwen in shortcrew.local.toml (an mlx-audio env)")
        job = {"design_model": CFG["qwen_design_model"], "base_model": CFG["qwen_base_model"],
               "instruct": v["describe"], "ref_text": v.get("ref_text", REF_TEXT), "ref": str(j.work / "voice_ref.wav"),
               "seed": v.get("seed", 7), "lang": v.get("lang", "english"), "ref_lang": v.get("ref_lang", v.get("lang", "english")),
               "lines": lines}
        py, prov = CFG["python_qwen"], "qwen_tts.py"
    else:
        raise SystemExit(f"voice engine '{engine}' is not a provider yet (kokoro, qwen)")
    jf = j.work / "tts_job.json"; jf.write_text(json.dumps(job))
    before = {ln["out"]: os.path.getmtime(ln["out"]) for ln in lines if os.path.exists(ln["out"])}
    run([py, str(ROOT / "shortcrew/providers" / prov), str(jf)])
    fresh = [ln for ln in lines if before.get(ln["out"]) != os.path.getmtime(ln["out"])]   # fx only once per take
    fx = v.get("fx", "deess" if engine == "qwen" else None)
    if fx in VOICE_FX:
        for ln in fresh:
            run([ffmpeg(), "-v", "error", "-y", "-i", ln["out"], "-af", VOICE_FX[fx].format(sr=24000), ln["out"] + ".fx.wav"])
            os.replace(ln["out"] + ".fx.wav", ln["out"])




# a casual sentence for the designed voice to speak once; every line is then cloned from it
REF_TEXT = "Okay, so I was reading about this last night, and honestly? It's kind of wild. Let me tell you."


# ---------- mix ----------
def load_wav(p, trim=True):
    tmp = str(p) + ".48k.wav"
    run([ffmpeg(), "-v", "error", "-y", "-i", str(p), "-ac", "1", "-ar", str(SR), tmp])
    with wave.open(tmp) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(tmp)
    if not trim: return x
    idx = np.flatnonzero(np.abs(x) > .008)
    return x[max(0, idx[0] - int(.03 * SR)):idx[-1] + int(.10 * SR)] if len(idx) else x


def spell_as_written(written, heard):
    """[(word, start, end)] with the script's words. Same count: one to one. Otherwise spread the heard span over the
    written words by length (an accent or a respelling can merge or split words: "bloods rough" for "blood through")."""
    if not heard: return []
    if len(written) == len(heard): return [(w, a, b) for w, (_, a, b) in zip(written, heard)]
    a0, b0 = heard[0][1], heard[-1][2]; n = [len(w) + 1 for w in written]; t, out = a0, []
    for w, k in zip(written, n):
        d = (b0 - a0) * k / sum(n); out.append((w, round(t, 3), round(t + d * .9, 3))); t += d
    return out


def captions(words, max_words=5, max_chars=26):
    """Readable caption chunks: break on punctuation first, then on length."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        text = " ".join(x["text"] for x in cur)
        if w["text"][-1:] in ".?!,;:" or len(cur) >= max_words or len(text) >= max_chars:
            out.append(dict(a=cur[0]["start"], b=cur[-1]["end"], text=text)); cur = []
    if cur: out.append(dict(a=cur[0]["start"], b=cur[-1]["end"], text=" ".join(x["text"] for x in cur)))
    for i in range(len(out) - 1):                         # hold each chunk until the next one starts (no flicker)
        out[i]["b"] = max(out[i]["b"], min(out[i + 1]["a"], out[i]["b"] + .6))
    return out


def mix(j):
    from faster_whisper import WhisperModel
    s = j.s; lead, gap, tail = s.get("lead", .3), s.get("gap", .25), s.get("tail", 2.2)
    wm = WhisperModel(CFG["whisper_model"], device="cpu", compute_type="int8")
    lang = j.voice.get("heard_lang", "en")
    def heard(x):
        segs, _ = wm.transcribe(x[::3].astype(np.float32), language=lang, word_timestamps=True, beam_size=5)
        return [(w.word.strip(), w.start, w.end) for sg in segs for w in sg.words]
    t, parts, lines, words = lead, [], [], []
    for i, ln in enumerate(s["lines"]):
        x = load_wav(j.work / f"line_{i:02d}.wav")
        d = len(x) / SR
        hw = heard(x)
        print(f"{i} {d:5.2f}s heard: {' '.join(h[0] for h in hw)}", flush=True)
        hw = spell_as_written(ln["text"].split(), hw)     # captions spell what the script says, timed by what was heard
        for w, a, b in hw: words.append(dict(text=w, start=round(t + a, 3), end=round(t + b, 3), line=i))
        lines.append(dict(a=round(t, 3), b=round(t + d, 3), text=ln["text"], card=ln.get("card"),
                          image=ln.get("image"), move=ln.get("move")))
        parts.append((t, x)); t += d + gap
    total = round(t - gap + tail, 3); n = int(total * SR); tt = np.arange(n) / SR
    vox = np.zeros(n, np.float32)
    for a, x in parts: vox[int(a * SR):int(a * SR) + len(x)] += x[:max(0, n - int(a * SR))]
    vox *= .92 / max(1e-6, np.abs(vox).max())
    # music bed: looped with crossfade, ducked under the voice, faded in/out
    mood = s.get("music", "default")
    bed_file = compose_bed(mood, total, j.work) if is_composed(mood) else B.music_for(j.brand, mood)
    src = load_wav(bed_file, trim=False); m = src.copy(); xf = int(1.5 * SR)
    while len(m) < n:
        r = np.linspace(0, 1, xf); m[-xf:] = m[-xf:] * (1 - r) + src[:xf] * r; m = np.concatenate([m, src[xf:]])
    m = m[:n] / max(1e-6, np.abs(m[:n]).max())
    env = np.convolve(np.abs(vox), np.ones(int(.25 * SR)) / int(.25 * SR), "same")
    duck = 1 - .6 * np.clip(env / .06, 0, 1)
    fade = np.clip(tt / 1.2, 0, 1) * np.clip((total - tt) / 1.6, 0, 1)
    bed = m * s.get("music_vol", j.brand.get("music_vol", .26)) * duck * fade
    y = vox + bed
    y *= .97 / max(1e-6, np.abs(y).max())
    g = .97 / max(1e-6, np.abs(vox + bed).max())
    for name, sig in (("mix.wav", y), ("music.wav", bed * g)):      # music.wav: the bed alone, for the check
        with wave.open(str(j.work / name), "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(sig, -1, 1) * 32767).astype(np.int16).tobytes())
    tl = dict(total=total, fps=FPS, lines=lines, words=words, captions=captions(words),
              title=s.get("title"), end=s.get("end", {}))
    (j.work / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"total {total:.2f}s · {len(words)} words · {len(tl['captions'])} captions", flush=True)


# ---------- render ----------
def page(j):
    b = j.brand; tl = json.loads((j.work / "timeline.json").read_text())
    for ln in tl["lines"]:                                    # images are relative to the project folder
        if ln.get("image"): ln["image"] = (j.dir / ln["image"]).as_uri()
    theme = {"colors": b["colors"], "fonts": b.get("fonts", {}), "name": b["name"],
             "tagline": b.get("tagline", ""), "url": b.get("url", ""), "badge": b.get("badge", "")}
    html = (j.fmt / "scene.html").read_text()
    html = html.replace("__TL__", json.dumps(tl, ensure_ascii=False)).replace("__THEME__", json.dumps(theme, ensure_ascii=False))
    html = html.replace("<!--__LOGO__-->", b["_logo_svg"])
    p = j.work / "_page.html"; p.write_text(html)
    return p, tl


def loudnorm_args(wav, I=-15, TP=-1.5, LRA=11):
    """Two-pass loudnorm: measure first, then apply linearly (one pass undershoots short clips by 1–2 LU)."""
    p = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(wav), "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(p[p.rfind("{"):p.rfind("}") + 1])
    return (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def chrome():
    if CFG["chrome"]: return CFG["chrome"]
    import glob
    c = sorted(glob.glob(os.path.expanduser("~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell")))
    return c[-1] if c else None


def render(j, stills=None):
    from playwright.sync_api import sync_playwright
    p, tl = page(j)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chrome(), args=["--allow-file-access-from-files", "--use-angle=metal", "--ignore-gpu-blocklist"])
        pg = br.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(p.as_uri()); pg.wait_for_function("window.ready && window.ready()", timeout=30000)
        if stills is not None:
            for t in stills:
                pg.evaluate(f"seek({t})"); pg.screenshot(path=str(j.work / f"still_{t:05.2f}.jpg"), type="jpeg", quality=80)
            br.close(); print("stills in", j.work, "errors:", errs or "none"); return
        n = int(tl["total"] * FPS); an = loudnorm_args(j.work / "mix.wav")
        enc = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                "-i", str(j.work / "mix.wav"), "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
                                "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", str(FPS),
                                "-af", an, "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                                "-shortest", "-movflags", "+faststart", str(j.out)], stdin=subprocess.PIPE)
        t0 = time.time()
        for f in range(n):
            pg.evaluate(f"seek({f / FPS})")
            enc.stdin.write(pg.screenshot(type="jpeg", quality=92, timeout=120000))
            if f % 300 == 0: print(f"frame {f}/{n} {time.time() - t0:.0f}s", flush=True)
        enc.stdin.close(); enc.wait(); br.close()
    print("errors:", errs or "none"); print("wrote", j.out)


def illustrate(j):
    """Generate missing line images with the local image model (if configured)."""
    if not CFG["python_image"]:
        raise SystemExit("image generation is off: set python_image in shortcrew.local.toml (mflux env)")
    style = j.s.get("style") or j.brand.get("illustration_style", "")
    imgs = [{"prompt": ln["prompt"], "out": str(j.dir / ln["image"]), "seed": ln.get("seed", 7 + i)}
            for i, ln in enumerate(j.s["lines"]) if ln.get("image") and ln.get("prompt")]
    jf = j.work / "image_job.json"; jf.write_text(json.dumps({"style": style, "images": imgs}))
    env = dict(os.environ, **({"HF_HOME": os.path.expanduser(CFG["hf_home"])} if CFG["hf_home"] else {}))
    run([CFG["python_image"], str(ROOT / "shortcrew/providers/zimage.py"), str(jf)], env=env)
