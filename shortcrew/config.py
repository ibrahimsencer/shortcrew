"""Where things live. Defaults work out of the box on a Mac set up with scripts/setup.sh;
override any value in shortcrew.local.toml (git-ignored) or with SHORTCREW_* environment variables."""
import os, re
try:
    import tomllib
except ImportError:              # Python < 3.11: enough to read flat key = "value" lines, then __main__ re-executes in 3.11
    tomllib = None
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()

DEFAULTS = {
    # python interpreters: one env can serve all, or each provider can have its own
    "python_core": str(HOME / ".local/share/shortcrew/venv/bin/python"),     # numpy, playwright, faster-whisper, imageio-ffmpeg
    "python_tts": "",                                                    # kokoro-onnx + soundfile (empty = python_core)
    "python_image": "",                                                  # mflux (empty = image generation off)
    "hf_home": "",                                                       # where the image env keeps its models (empty = default)
    "python_qwen": "",                                                   # mlx-audio (Qwen3-TTS voice design + clone); empty = off
    "qwen_design_model": "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16",
    "qwen_base_model": "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16",
    "kokoro_models": str(HOME / ".local/share/shortcrew/models/kokoro"),
    "whisper_model": "small",
    "python_music": str(ROOT / "cinescore/.venv/bin/python"),          # cinescore (composed beds); see cinescore/README.md
    "chrome": "",                                                        # empty = Playwright's bundled headless shell
    "projects": str(ROOT / "projects"),
}


def load():
    cfg = dict(DEFAULTS)
    local = ROOT / "shortcrew.local.toml"
    if local.exists():
        txt = local.read_text()
        cfg.update(tomllib.loads(txt) if tomllib else dict(re.findall(r'^\s*(\w+)\s*=\s*"([^"]*)"', txt, re.M)))
    for k in cfg:
        v = os.environ.get("SHORTCREW_" + k.upper())
        if v is not None:
            cfg[k] = v
    cfg["python_tts"] = cfg["python_tts"] or cfg["python_core"]
    return cfg


CFG = load()


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()
