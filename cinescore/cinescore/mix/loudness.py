"""Loudness (ITU-R BS.1770 via pyloudnorm), true peak (4x oversampling) and a true-peak-safe limiter."""
from __future__ import annotations

import numpy as np
import pyloudnorm as pyln
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import resample_poly


def db(x: float) -> float:
    return 10 ** (x / 20)


def lufs(audio: np.ndarray, sr: int) -> float:
    return float(pyln.Meter(sr).integrated_loudness(audio.astype(np.float64)))


def true_peak_db(audio: np.ndarray) -> float:
    up = resample_poly(audio, 4, 1, axis=0)
    peak = float(np.max(np.abs(up))) if up.size else 0.0
    return 20 * np.log10(max(peak, 1e-12))


def limit(audio: np.ndarray, sr: int, ceiling_db: float, window_ms: float = 20.0) -> np.ndarray:
    """Look-ahead peak limiter: held-minimum gain, smoothed; never lets a sample exceed the ceiling."""
    peak = np.max(np.abs(audio), axis=1)
    need = np.minimum(1.0, db(ceiling_db) / np.maximum(peak, 1e-12))
    w = max(1, int(sr * window_ms / 1000))
    gain = uniform_filter1d(minimum_filter1d(need, size=2 * w + 1), size=w)
    return (audio * gain[:, None]).astype(np.float32)


def normalize(audio: np.ndarray, sr: int, target_lufs: float, tp_max: float = -1.0) -> np.ndarray:
    """Hit the loudness target while keeping true peak under tp_max (a few gain/limit passes)."""
    x = audio.astype(np.float32)
    for _ in range(5):
        x = x * db(target_lufs - lufs(x, sr))
        tp = true_peak_db(x)
        if tp <= tp_max - 0.1:
            break
        x = limit(x, sr, tp_max - 0.6 - max(0.0, tp - tp_max) * 0.1)
    tp = true_peak_db(x)
    if tp > tp_max - 0.1:
        x = x * db(tp_max - 0.15 - tp)
    return x.astype(np.float32)
