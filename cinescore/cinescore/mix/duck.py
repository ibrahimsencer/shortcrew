"""Duck the music under the voice-over.

Offline sidechain: find the speech regions from the voice's own level, then lower the music there with
a smooth gain curve that starts moving slightly before each phrase (we can look ahead, a live
compressor cannot). Same job as ffmpeg's sidechaincompress, but the depth is exact and measurable,
which the E_MASK check needs.
"""
from __future__ import annotations

import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d

FRAME_S = 0.05
DEFAULT_DEPTH_DB = 18.0


def _frame_db(x: np.ndarray, sr: int) -> np.ndarray:
    hop = int(FRAME_S * sr)
    mono = x.mean(axis=1) if x.ndim == 2 else x
    n = len(mono) // hop
    frames = mono[: n * hop].reshape(n, hop)
    return 20 * np.log10(np.sqrt(np.mean(frames ** 2, axis=1)) + 1e-9)


def speech_frames(vo: np.ndarray, sr: int) -> np.ndarray:
    """Boolean per 50 ms frame: the voice is talking (gaps under 0.3 s between words are filled)."""
    level = _frame_db(vo, sr)
    if not len(level):
        return np.zeros(0, dtype=bool)
    gate = max(-50.0, float(np.max(level)) - 35.0)
    active = level > gate
    fill = int(round(0.3 / FRAME_S))
    return maximum_filter1d(active.astype(np.uint8), size=fill) > 0


def duck_gain(vo: np.ndarray, sr: int, n: int, depth_db: float) -> np.ndarray:
    """Per-sample music gain: 1 outside speech, 10^(-depth/20) inside, 200 ms in / 450 ms out."""
    active = speech_frames(vo, sr).astype(np.float64)
    lookahead = int(round(0.20 / FRAME_S))
    release = int(round(0.45 / FRAME_S))
    held = active.copy()  # down from `lookahead` frames before speech until `release` frames after
    for k in range(1, lookahead + 1):
        held[:-k] = np.maximum(held[:-k], active[k:])
    for k in range(1, release + 1):
        held[k:] = np.maximum(held[k:], active[:-k])
    smooth = uniform_filter1d(held, size=max(1, lookahead))
    floor = 10 ** (-depth_db / 20)
    g_frames = 1.0 - (1.0 - floor) * np.clip(smooth, 0, 1)
    hop = int(FRAME_S * sr)
    t_frames = (np.arange(len(g_frames)) + 0.5) * hop
    g = np.interp(np.arange(n), t_frames, g_frames, left=g_frames[0] if len(g_frames) else 1.0,
                  right=g_frames[-1] if len(g_frames) else 1.0)
    return g.astype(np.float32)


def masking_margin(music: np.ndarray, vo: np.ndarray, sr: int) -> dict:
    """Voice minus music level (dB) in the speech frames: the E_MASK measure."""
    speech = speech_frames(vo, sr)
    m, v = _frame_db(music, sr), _frame_db(vo, sr)
    k = min(len(speech), len(m), len(v))
    speech, m, v = speech[:k], m[:k], v[:k]
    talking = speech & (v > float(np.max(v)) - 30.0) if k else speech
    if not talking.any():
        return {"speech_s": 0.0, "margin_db_p10": None, "margin_db_median": None}
    diff = v[talking] - m[talking]
    return {"speech_s": round(float(talking.sum() * FRAME_S), 2),
            "margin_db_p10": round(float(np.percentile(diff, 10)), 1),
            "margin_db_median": round(float(np.median(diff)), 1)}
