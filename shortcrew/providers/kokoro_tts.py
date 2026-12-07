"""Kokoro (local, free, Apache-2.0) text-to-speech. Runs in its own interpreter (config python_tts).
  python kokoro_tts.py job.json
job.json: {"models": dir, "voice": "am_onyx", "speed": 1.0, "lang": "en-us", "lines": [{"say": "...", "out": "line_00.wav"}]}"""
import json, os, sys
from kokoro_onnx import Kokoro
import soundfile as sf

job = json.load(open(sys.argv[1]))
k = Kokoro(os.path.join(job["models"], "kokoro-v1.0.onnx"), os.path.join(job["models"], "voices-v1.0.bin"))
for ln in job["lines"]:
    x, sr = k.create(ln["say"], voice=job["voice"], speed=job.get("speed", 1.0), lang=job.get("lang", "en-us"))
    sf.write(ln["out"], x, sr)
    print(f"{len(x) / sr:5.2f}s  {ln['say'][:70]}", flush=True)
