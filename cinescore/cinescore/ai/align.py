"""Measure an AI take and bend it to the score: key (chroma + Krumhansl-Kessler profiles), tempo
(onset autocorrelation), repetition (self-similarity at fixed lags), then pitch-shift / time-stretch
with pedalboard's Rubber Band. Plain numpy/scipy: no librosa/numba needed.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import resample_poly, stft

NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
# Krumhansl & Kessler (1982) key profiles
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
SR = 22050
MAX_SHIFT = 2        # semitones fixed by pitch-shifting; more → regenerate
MAX_STRETCH = 0.06   # tempo ratio fixed by stretching; more → regenerate
REPEAT_LIMIT = 0.6   # E_REPEAT: a lag that stands out this much = a loop (real takes ≤ 0.25, loops ≥ 1.2)


def _mono(audio: np.ndarray, sr: int) -> np.ndarray:
    x = audio.mean(axis=1) if audio.ndim == 2 else audio
    return resample_poly(x, SR, sr).astype(np.float32) if sr != SR else x.astype(np.float32)


def _spectrum(x: np.ndarray, nper: int = 8192, hop: int = 2048):
    f, _, z = stft(x, SR, nperseg=nper, noverlap=nper - hop, boundary=None)
    return f, np.abs(z)


def chroma(x: np.ndarray) -> np.ndarray:
    """12 x frames chroma (55–2000 Hz, log-compressed)."""
    f, mag = _spectrum(x)
    keep = (f >= 55) & (f <= 2000)
    pcs = (np.round(12 * np.log2(f[keep] / 440.0)) + 9) % 12
    c = np.zeros((12, mag.shape[1]))
    logm = np.log1p(100 * mag[keep])
    for pc in range(12):
        c[pc] = logm[pcs == pc].sum(axis=0)
    return c


def estimate_key(x: np.ndarray) -> dict:
    prof = chroma(x).sum(axis=1)
    best = []
    for pc in range(12):
        for mode, tmpl in (("major", MAJOR), ("minor", MINOR)):
            r = float(np.corrcoef(prof, np.roll(tmpl, pc))[0, 1])
            best.append((r, pc, mode))
    best.sort(reverse=True)
    r, pc, mode = best[0]
    return {"pc": pc, "mode": mode, "name": f"{NAMES[pc]} {mode}", "confidence": round(r, 3)}


def key_distance(est_pc: int, est_mode: str, pc: int, family: str) -> int:
    """Semitones to shift the estimate onto the score key (relative major/minor count as the same key)."""
    if est_mode != family:
        est_pc = (est_pc + (9 if est_mode == "major" else 3)) % 12  # to the relative key in the score's mode
    d = (pc - est_pc) % 12
    return d - 12 if d > 6 else d


def estimate_tempo(x: np.ndarray) -> dict:
    """bpm 40–180 and pulse clarity (autocorrelation peak / median); ambient beds have no clear pulse."""
    hop = 512
    f, mag = _spectrum(x, nper=2048, hop=hop)
    flux = np.maximum(0, np.diff(np.log1p(mag), axis=1)).sum(axis=0)
    flux = flux - flux.mean()
    if not np.any(flux):
        return {"bpm": None, "clarity": 0.0}
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    fps = SR / hop
    lags = np.arange(len(ac))
    ok = (lags >= fps * 60 / 180) & (lags <= fps * 60 / 40)
    if not ok.any():
        return {"bpm": None, "clarity": 0.0}
    i = lags[ok][np.argmax(ac[ok])]
    clarity = float(ac[i] / (np.median(np.abs(ac[ok])) + 1e-9))
    return {"bpm": round(60 * fps / i, 1), "clarity": round(clarity, 2)}


def repetition(x: np.ndarray) -> dict:
    """Loop detector on 0.5 s spectral frames. Similarity naturally falls with lag, so a loop shows as a
    lag (≥ 3 s) that stands out above its neighbouring lags. Score = that prominence (0 = no loop)."""
    f, mag = _spectrum(x, nper=4096, hop=SR // 2)
    bands = np.logspace(np.log10(60), np.log10(8000), 41)
    feats = np.stack([np.log1p(mag[(f >= a) & (f < b)].mean(axis=0)) for a, b in zip(bands, bands[1:])])
    feats = feats - feats.mean(axis=1, keepdims=True)
    feats /= np.linalg.norm(feats, axis=0, keepdims=True) + 1e-9
    n = feats.shape[1]
    lags = list(range(2, n // 2))
    if len(lags) < 8:
        return {"score": 0.0, "lag_s": None}
    sims = np.array([float(np.mean(np.sum(feats[:, :-L] * feats[:, L:], axis=0))) for L in lags])
    best, best_lag = 0.0, None
    for i, L in enumerate(lags):
        if L < 6:
            continue
        ring = np.concatenate([sims[max(0, i - 6):max(0, i - 2)], sims[i + 3:i + 7]])
        if len(ring) < 3:
            continue
        prom = float(sims[i] - np.median(ring))
        if prom > best:
            best, best_lag = prom, L * 0.5
    return {"score": round(best, 3), "lag_s": best_lag}


def measure(audio: np.ndarray, sr: int) -> dict:
    x = _mono(audio, sr)
    return {"key": estimate_key(x), "tempo": estimate_tempo(x), "repetition": repetition(x)}


def conform(audio: np.ndarray, sr: int, semitones: int, stretch: float) -> np.ndarray:
    """Pitch-shift by semitones and change speed by stretch (>1 = faster), Rubber Band via pedalboard."""
    if semitones == 0 and abs(stretch - 1.0) < 1e-3:
        return audio
    from pedalboard import time_stretch

    y = time_stretch(audio.T.astype(np.float32), sr, stretch_factor=float(stretch),
                     pitch_shift_in_semitones=float(semitones))
    return y.T
