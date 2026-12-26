"""Re-play the ankara.py tune with ACE-Step 1.5 (free, MIT weights), or let it write its own. Runs on a CPU.

Usage: python acestep_cover.py ACE_STEP_REPO out.wav [--src ham.wav] [--strength 0.6] [--seed 12] [--seconds 57.4]
ACE_STEP_REPO needs checkpoints/ with acestep-v15-turbo, vae and Qwen3-Embedding-0.6B (6.3 GB; the LM is not used).
About 3 minutes per minute of music on 4 AMX cores. On a CPU without bf16 support, drop the dtype line.
A cover is as long as its source (--seconds only counts without --src). Takes come out bass-heavy (about 75 % of the energy under 120 Hz): master with bass=g=-9:f=110,treble=g=4:f=3500.
"""
import argparse, os, shutil, sys

ap = argparse.ArgumentParser(); ap.add_argument("repo"); ap.add_argument("out"); ap.add_argument("--src")
ap.add_argument("--strength", type=float, default=.6); ap.add_argument("--seed", type=int, default=12)
ap.add_argument("--seconds", type=float, default=57.4); ap.add_argument("--bpm", type=int, default=92); a = ap.parse_args()
a.repo, a.out = os.path.abspath(a.repo), os.path.abspath(a.out); sys.path.insert(0, a.repo)
import torch
from acestep.handler import AceStepHandler
from acestep.inference import GenerationConfig, GenerationParams, generate_music

CAPTION = ("Ankara oyun havası, modern Ankara pavyon and Turkish wedding dance music from Central Anatolia. Amplified electric "
           "bağlama saz lead with bright metallic plectrum, fast sixteenth-note picking, phaser and slap delay. Dry tight darbuka, "
           "wooden spoons, hand claps, davul, arranger keyboard bass. Cheerful human whistling melody hook answering the saz. "
           "Straight fast 2/4 folk dance groove, live, raw, festive, energetic, instrumental")
AceStepHandler._ensure_models_present = lambda self, **k: None      # do not fetch the unused 3.7 GB language model
load = AceStepHandler._load_main_model_from_checkpoint if hasattr(AceStepHandler, "_load_main_model_from_checkpoint") else None
if load:                                                             # float32 would not fit in 16 GB
    def half(self, *p, **k):
        self.dtype = torch.bfloat16
        return load(self, *p, **k)
    AceStepHandler._load_main_model_from_checkpoint = half
h = AceStepHandler(); msg, ok = h.initialize_service(project_root=a.repo, config_path="acestep-v15-turbo", device="cpu")
assert ok, msg
task = dict(task_type="cover", src_audio=a.src, audio_cover_strength=a.strength) if a.src else dict(task_type="text2music")
p = GenerationParams(caption=CAPTION, lyrics="[Instrumental]", instrumental=True, keyscale="A minor", timesignature="2", bpm=a.bpm,
                     duration=a.seconds, seed=a.seed, thinking=False, inference_steps=8, shift=3.0,
                     use_cot_metas=False, use_cot_caption=False, use_cot_language=False, **task)
r = generate_music(h, None, p, GenerationConfig(batch_size=1, use_random_seed=False, seeds=[a.seed], audio_format="wav"), save_dir=os.path.dirname(a.out))
assert r.success, r.error
shutil.move(r.audios[0]["path"], a.out); print(a.out, h.dtype)
