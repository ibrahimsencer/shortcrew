"""A concert-hall reverb as a convolution with a smooth, frequency-dependent impulse response.

The earlier algorithmic reverb (Freeverb) leaves comb-filter peaks: a metallic ring that every
instrument shares. Here the tail is dense decorrelated noise shaped like a real hall: low frequencies
ring longer than highs (air and walls absorb highs), sparse early reflections in the first 80 ms,
independent left/right tails for width. No resonant peaks of its own.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

# (band edges Hz, RT60 s): a mid-size hall, warm low end
BANDS = [((20, 250), 2.6), ((250, 1000), 2.2), ((1000, 4000), 1.7), ((4000, 8000), 1.2), ((8000, 20000), 0.7)]
PREDELAY_S = 0.022


@lru_cache(maxsize=4)
def impulse(sr: int, seed: int = 11) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(max(rt for _, rt in BANDS) * sr)
    t = np.arange(n) / sr
    ir = np.zeros((n, 2))
    for ch in range(2):
        noise = rng.standard_normal(n)
        for (lo, hi), rt in BANDS:
            sos = butter(4, [lo, min(hi, sr / 2 - 100)], btype="band", fs=sr, output="sos")
            ir[:, ch] += sosfilt(sos, noise) * np.exp(-6.9078 * t / rt)  # -60 dB at rt
        # early reflections: sparse taps, 8–80 ms
        for _ in range(14):
            k = int(rng.uniform(0.008, 0.08) * sr)
            ir[k, ch] += rng.uniform(0.3, 0.8) * rng.choice([-1, 1]) * np.exp(-k / sr / 0.25)
    onset = np.minimum(1.0, t / 0.015)  # soft build-up of the diffuse tail
    ir *= onset[:, None]
    pre = np.zeros((int(PREDELAY_S * sr), 2))
    ir = np.concatenate([pre, ir])
    return (ir / np.sqrt(np.sum(ir ** 2) / 2)).astype(np.float32)


def apply(send: np.ndarray, sr: int, width: float = 1.0) -> np.ndarray:
    ir = impulse(sr)
    wet = np.stack([fftconvolve(send[:, ch], ir[:, ch]) for ch in range(2)], axis=1)
    if width < 1.0:
        mid = wet.mean(axis=1, keepdims=True)
        wet = mid + (wet - mid) * width
    return wet.astype(np.float32)
