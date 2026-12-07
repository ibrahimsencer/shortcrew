"""Qwen3-TTS (local, free, Apache-2.0) via mlx-audio on Apple Silicon. Runs in config python_qwen.
  python qwen_tts.py job.json

Two steps, so one voice stays the same across every line:
  1. design  a voice from a plain-words description (VoiceDesign model) speaking `ref_text` -> ref.wav  (once, then reused)
  2. clone   every line from ref.wav (Base model)

job.json: {"design_model": "...", "base_model": "...", "instruct": "an ordinary guy in his thirties...",
           "ref_text": "...", "ref": "work/voice_ref.wav", "seed": 7, "lang": "english",
           "lines": [{"say": "...", "out": "work/line_00.wav"}]}
Lines whose file exists are skipped; delete ref.wav to design a new voice.

Accents: describing an accent barely changes this model's output (measured: Whisper still hears 0.99 English).
What works: design the voice speaking its *native* language (`ref_text` in that language, `ref_lang`), then clone it
speaking English with `lang` set to the native language too, and spell the lines the way that speaker would say them
(`say`: "zree hearts", "ze gills"). Measured with a Russian voice: 0.99 → 0.41 English, every word still understood."""
import json, os, sys, time
import numpy as np, soundfile as sf, mlx.core as mx
from mlx_audio.tts.utils import load_model

job = json.load(open(sys.argv[1]))
lang = job.get("lang", "english")


def say(m, lang_code=lang, **kw):
    a = np.concatenate([np.array(r.audio) for r in m.generate(lang_code=lang_code, **kw)])
    return a, m.sample_rate


if not os.path.exists(job["ref"]):
    m = load_model(job["design_model"]); mx.random.seed(job.get("seed", 7)); t0 = time.time()
    a, sr = say(m, text=job["ref_text"], instruct=job["instruct"], lang_code=job.get("ref_lang", lang))
    sf.write(job["ref"], a, sr); print(f"designed voice {len(a) / sr:.1f}s in {time.time() - t0:.0f}s", flush=True)
    del m

todo = [ln for ln in job["lines"] if not os.path.exists(ln["out"])]
if todo:
    m = load_model(job["base_model"])
    for i, ln in enumerate(todo):
        mx.random.seed(job.get("seed", 7) + 1 + i); t0 = time.time()
        a, sr = say(m, text=ln["say"], ref_audio=job["ref"], ref_text=job["ref_text"])
        sf.write(ln["out"], a, sr); print(f"{os.path.basename(ln['out'])} {len(a) / sr:.1f}s in {time.time() - t0:.0f}s", flush=True)
