"""Put the finished audio under the original picture (video stream copied, never re-encoded)."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .cuts import _ffmpeg

AAC_BITRATE = "256k"


def mux(video: Path, audio: Path, out: Path, duration: float) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-i", str(audio),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", AAC_BITRATE,
                    "-t", f"{duration:.3f}", "-movflags", "+faststart", str(out)], check=True)
    return out


def decode_audio(media: Path, out: Path, sr: int) -> Path:
    subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(media), "-vn", "-ac", "2",
                    "-ar", str(sr), "-c:a", "pcm_f32le", str(out)], check=True)
    return out
