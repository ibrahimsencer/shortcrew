"""Make a test video: ffmpeg test patterns with hard cuts (no audio). Used by the phase-4 tests.

python scripts/make_test_video.py out.mp4 --cuts 7.5 15 22.5 --duration 30
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cinescore import config  # noqa: E402

SOURCES = ["testsrc2", "smptebars", "rgbtestsrc", "testsrc", "pal75bars", "smptehdbars"]


def make(out: Path, cuts: list[float], duration: float, size: str = "320x180", fps: int = 25) -> Path:
    edges = [0.0] + list(cuts) + [duration]
    args, chains = [config.ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y"], []
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        args += ["-f", "lavfi", "-i", f"{SOURCES[i % len(SOURCES)]}=size={size}:rate={fps}:duration={b - a:.3f}"]
        chains.append(f"[{i}:v]format=yuv420p,setsar=1[v{i}]")
    n = len(edges) - 1
    graph = ";".join(chains) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
    args += ["-filter_complex", graph, "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
             str(out)]
    subprocess.run(args, check=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--cuts", type=float, nargs="+", default=[7.5, 15.0, 22.5])
    ap.add_argument("--duration", type=float, default=30.0)
    a = ap.parse_args()
    make(a.out, a.cuts, a.duration)
    print(f"OK {a.out}")
