#!/bin/bash
# One-time setup on macOS / Linux. Everything runs locally and free. Re-running is safe.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BASE="${SHORTCREW_HOME:-$HOME/.local/share/shortcrew}"
PY="${PYTHON:-python3.11}"
command -v "$PY" >/dev/null || { echo "needs Python 3.11+ (set PYTHON=/path/to/python3.11)"; exit 1; }

echo "== core environment: $BASE/venv"
"$PY" -m venv "$BASE/venv"
"$BASE/venv/bin/pip" install -q --upgrade pip
"$BASE/venv/bin/pip" install -q -r "$ROOT/requirements.txt"
"$BASE/venv/bin/python" -m playwright install chromium-headless-shell

echo "== Kokoro voice models (Apache-2.0, ~340 MB): $BASE/models/kokoro"
mkdir -p "$BASE/models/kokoro"
REL=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -f "$BASE/models/kokoro/$f" ] || curl -L --fail -o "$BASE/models/kokoro/$f" "$REL/$f"
done

if [ "$(uname -m)" = "arm64" ] && [ "$(uname)" = "Darwin" ] && [ "${WITH_IMAGES:-1}" = "1" ]; then
  echo "== image environment (Z-Image-Turbo via mflux): $BASE/image-venv"
  "$PY" -m venv "$BASE/image-venv"
  "$BASE/image-venv/bin/pip" install -q -r "$ROOT/requirements-image.txt"
  grep -q python_image "$ROOT/shortcrew.local.toml" 2>/dev/null || echo "python_image = \"$BASE/image-venv/bin/python\"" >> "$ROOT/shortcrew.local.toml"
  echo "   the image model (~6 GB) downloads on first use"
fi

cd "$ROOT" && "$BASE/venv/bin/python" -m shortcrew doctor
echo "next: $BASE/venv/bin/python -m shortcrew new curio my-first && ... make projects/curio/my-first/script.json"
