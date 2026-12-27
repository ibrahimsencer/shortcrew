"""ACE-Step 1.5 through its local API server (already installed on this Mac; never re-downloaded)."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .. import config

TIMEOUT_S = 1800  # a generation that has not finished in 30 min is treated as failed


class AIError(Exception):
    pass


def _post(path: str, body: dict, timeout: float = 30) -> dict:
    req = urllib.request.Request(config.ACESTEP_API + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def available() -> bool:
    try:
        with urllib.request.urlopen(config.ACESTEP_API + "/health", timeout=3) as r:
            return json.loads(r.read()).get("data", {}).get("models_initialized", False)
    except Exception:  # noqa: BLE001 - any failure means "not reachable"
        return False


def generate(prompt: str, key: str, bpm: int, duration: float, seed: int, out: Path) -> dict:
    """One take, written to out (wav). Returns the server's metadata for the report."""
    body = {"prompt": prompt, "lyrics": "[Instrumental]", "bpm": int(bpm), "key_scale": key,
            "time_signature": "4", "audio_duration": round(float(duration), 2), "inference_steps": 8,
            "use_random_seed": False, "seed": int(seed), "batch_size": 1, "thinking": False,
            "audio_format": "wav"}
    try:
        task = _post("/release_task", body)
    except OSError as e:
        raise AIError(f"ACE-Step API not reachable at {config.ACESTEP_API} ({e})") from None
    tid = (task.get("data") or {}).get("task_id")
    if not tid:
        raise AIError(f"ACE-Step refused the task: {task.get('error') or task}")
    t0 = time.monotonic()
    while True:
        time.sleep(2)
        q = _post("/query_result", {"task_id_list": [tid]})
        item = (q.get("data") or [{}])[0]
        if item.get("status") == 1:
            break
        if item.get("status") not in (0, None):
            raise AIError(f"ACE-Step task failed: {str(item.get('result'))[:200]}")
        if time.monotonic() - t0 > TIMEOUT_S:
            raise AIError("ACE-Step took longer than 30 min; gave up")
    results = json.loads(item["result"])
    first = results[0]
    with urllib.request.urlopen(config.ACESTEP_API + first["file"], timeout=120) as r:
        out.write_bytes(r.read())
    return {"seed": first.get("seed_value"), "model": first.get("dit_model"),
            "seconds": round(time.monotonic() - t0, 1)}
