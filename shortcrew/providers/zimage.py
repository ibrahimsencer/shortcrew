"""Z-Image-Turbo (local, free, Apache-2.0) illustrations via mflux on Apple Silicon. Runs in config python_image.
  python zimage.py job.json
job.json: {"style": "...", "width": 864, "height": 1536, "images": [{"prompt": "...", "out": "img/01.png", "seed": 7}]}
Existing files are skipped, so re-running only fills the gaps."""
import json, os, subprocess, sys

job = json.load(open(sys.argv[1]))
exe = os.path.join(os.path.dirname(sys.executable), "mflux-generate-z-image-turbo")
for im in job["images"]:
    if os.path.exists(im["out"]):
        print("exists", im["out"]); continue
    os.makedirs(os.path.dirname(im["out"]) or ".", exist_ok=True)
    prompt = f"{im['prompt']}. {job.get('style', '')}".strip()
    subprocess.run([exe, "-m", "filipstrand/Z-Image-Turbo-mflux-4bit", "--steps", "8",
                    "--width", str(job.get("width", 864)), "--height", str(job.get("height", 1536)),
                    "--seed", str(im.get("seed", 7)), "--prompt", prompt, "--output", im["out"]], check=True)
    print("wrote", im["out"], flush=True)
