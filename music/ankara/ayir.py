"""Takes a rhythm box or a drum out of a recording and lifts the singer off it, before eslik.py writes a darbuka for it.

Usage: python ayir.py recording out_prefix --weights FOLDER [--from 0] [--to 60] [--shifts 1]
Writes out_prefix_clean.wav (the recording minus its drums: saz and voice stay as they were) and out_prefix_voice.wav.
Runs in its own environment with torch and the demucs package (MIT). FOLDER holds config.json and model.safetensors of htdemucs,
the four-stem model, e.g. from huggingface.co/KeighBee/demucs. On a CPU it takes a little less than the length of the recording.
What is subtracted is only the drum stem, so nothing the player did is re-synthesised.
"""
import argparse, inspect, json, subprocess
from fractions import Fraction
from pathlib import Path
import numpy as np
import torch
from demucs.apply import apply_model
from demucs.htdemucs import HTDemucs
from safetensors.torch import load_file
from scipy.io import wavfile

SR = 44100


def model(folder):
    c = json.loads((folder / "config.json").read_text()); names = c.pop("sources"); c["segment"] = Fraction(39, 5); c["t_cape_glob_loc_scale"] = tuple(c["t_cape_glob_loc_scale"])
    known = inspect.signature(HTDemucs.__init__).parameters; m = HTDemucs(names, **{k: v for k, v in c.items() if k in known})
    m.load_state_dict({k.removeprefix("model."): v for k, v in load_file(folder / "model.safetensors").items()}); return m.eval(), names


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("rec"); ap.add_argument("out"); ap.add_argument("--weights", type=Path, required=True)
    ap.add_argument("--from", dest="start", type=float, default=0); ap.add_argument("--to", dest="end", type=float); ap.add_argument("--shifts", type=int, default=1); a = ap.parse_args()
    cut = ["-ss", str(a.start)] + (["-t", str(a.end - a.start)] if a.end else [])
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", a.rec, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).T.copy()
    m, names = model(a.weights); x = torch.from_numpy(y); mu, sd = x.mean(0).mean(), x.mean(0).std()
    with torch.no_grad(): stems = (apply_model(m, ((x - mu) / sd)[None], shifts=a.shifts, split=True, overlap=.25, device="cpu")[0] * sd + mu).numpy()
    s = dict(zip(names, stems)); db = lambda v: round(10 * np.log10((v ** 2).mean() + 1e-12), 1); print({k: db(v) for k, v in s.items()}, "dB, recording", db(y))
    wavfile.write(a.out + "_clean.wav", SR, (y - s["drums"]).T.astype(np.float32)); wavfile.write(a.out + "_voice.wav", SR, s["vocals"].T.astype(np.float32))
