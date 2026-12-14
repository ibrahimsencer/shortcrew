"""MusicGen-melody (reorchestrate mode). Its weights are CC-BY-NC: refused under --commercial (the
default), and not downloaded unless the user agrees to the download first."""
from __future__ import annotations

from .acestep import AIError


def generate(*_a, **_k):
    raise AIError("reorchestrate needs the MusicGen-melody weights, which are not downloaded (non-commercial "
                  "licence; ask the user before the download)")
