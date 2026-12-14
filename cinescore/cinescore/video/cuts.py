"""Video facts through ffmpeg alone (no ffprobe, no OpenCV): length, audio track, hard scene cuts.

Cut detection uses ffmpeg's scene-change score (select='gt(scene,T)'), the same frame-difference idea
PySceneDetect's content detector uses, without pulling in OpenCV.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .. import config

SCENE_THRESHOLD = 0.35
MIN_GAP_S = 0.5  # cuts closer than this are one cut (flash frames, dissolves)


class VideoError(Exception):
    pass


def _ffmpeg() -> str:
    exe = config.ffmpeg_exe()
    if not exe:
        raise VideoError("ffmpeg not found: run cinescore doctor")
    return exe


def probe(video: Path) -> dict:
    """{'duration': s, 'has_audio': bool, 'fps': float|None} from ffmpeg's stream header."""
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(video)], capture_output=True, text=True)
    err = r.stderr
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    if not m:
        raise VideoError(f"{video.name}: ffmpeg could not read a duration (is it a video file?)")
    h, mnt, s = m.groups()
    duration = int(h) * 3600 + int(mnt) * 60 + float(s)
    fps = re.search(r"(\d+(?:\.\d+)?) fps", err)
    return {"duration": round(duration, 3), "has_audio": bool(re.search(r"Stream #\S+.*Audio:", err)),
            "fps": float(fps.group(1)) if fps else None}


def detect_cuts(video: Path, threshold: float = SCENE_THRESHOLD) -> list[float]:
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(video), "-an", "-vf",
                        f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    times = [float(t) for t in re.findall(r"pts_time:\s*(\d+(?:\.\d+)?)", r.stderr)]
    duration = probe(video)["duration"]
    cuts: list[float] = []
    for t in sorted(times):
        if t < MIN_GAP_S or t > duration - MIN_GAP_S:
            continue
        if cuts and t - cuts[-1] < MIN_GAP_S:
            continue
        cuts.append(round(t, 3))
    return cuts


def extract_audio(video: Path, out: Path, sr: int) -> Path:
    subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-vn", "-ac", "2",
                    "-ar", str(sr), "-c:a", "pcm_f32le", str(out)], check=True)
    return out
