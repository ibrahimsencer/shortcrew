"""Download assets listed in assets/manifest.json and verify them by SHA-256.

First download of an asset with sha256 null pins the hash in the manifest (trust on first use);
every later run verifies against it. Assets over 100 MB need --yes (ask the user first).
Usage: python scripts/fetch_assets.py <asset_id> [...] [--yes]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tarfile
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "assets" / "manifest.json"
LIMIT_MB = 100


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def fetch_tool(aid: str, a: dict) -> str:
    """Release archive: verify the archive's SHA-256, extract under assets/tools, verify the binary."""
    dest = ROOT / "assets" / a["path"]
    if dest.is_file() and sha256(dest) == a["sha256"]:
        return f"OK {aid}: present, sha256 verified"
    data = _get(a["url"])
    if hashlib.sha256(data).hexdigest() != a["archive_sha256"]:
        return f"FAIL {aid}: archive sha256 mismatch, nothing extracted"
    tools = ROOT / "assets" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".tar.gz") as tmp:
        tmp.write(data)
        tmp.flush()
        with tarfile.open(tmp.name) as tar:
            tar.extractall(tools, filter="data")
    if sha256(dest) != a["sha256"]:
        return f"FAIL {aid}: binary sha256 mismatch after extract"
    dest.chmod(0o755)
    return f"OK {aid}: extracted, sha256 verified"


def fetch_sfz_library(aid: str, a: dict, manifest: dict) -> str:
    """Selected SFZ instruments from a GitHub repo at a fixed ref: each file checked against its git blob
    SHA-1 from the repo tree; the SHA-256 of the sorted file list is pinned in the manifest."""
    root = ROOT / "assets" / a["path"]
    tree = json.loads(_get(f"https://api.github.com/repos/{a['repo']}/git/trees/{a['ref']}?recursive=1"))
    blobs = {e["path"].lower(): e for e in tree["tree"] if e["type"] == "blob"}
    wanted: dict[str, dict] = {}
    for name in a["sfz"]:
        e = blobs[f"{name}.sfz".lower()]
        wanted[e["path"]] = e
        text = _get(f"https://raw.githubusercontent.com/{a['repo']}/{a['ref']}/{e['path']}").decode("latin-1")
        m = re.search(r"default_path=(.+)", text)
        base = m.group(1).strip() if m else ""
        for smp in set(x.strip() for x in re.findall(r"sample=(.+?\.(?:wav|flac))", text, flags=re.I)):
            key = (base + smp).replace("\\", "/").lower()
            wanted[blobs[key]["path"]] = blobs[key]

    def one(e: dict) -> str | None:
        dest = root / e["path"]
        if dest.is_file() and git_blob_sha1(dest.read_bytes()) == e["sha"]:
            return None
        url = f"https://raw.githubusercontent.com/{a['repo']}/{a['ref']}/" + urllib.request.quote(e["path"])
        data = _get(url)
        if git_blob_sha1(data) != e["sha"]:
            return e["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        bad = [p for p in pool.map(one, wanted.values()) if p]
    if bad:
        return f"FAIL {aid}: {len(bad)} files failed verification, e.g. {bad[0]}"
    digest = hashlib.sha256("\n".join(f"{p}:{e['sha']}" for p, e in sorted(wanted.items())).encode()).hexdigest()
    if a.get("sha256") and a["sha256"] != digest:
        return f"FAIL {aid}: file set differs from the pinned one ({digest[:12]}… ≠ {a['sha256'][:12]}…)"
    if not a.get("sha256"):
        a["sha256"] = digest
        MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"OK {aid}: {len(wanted)} files verified, set digest {digest[:12]}…"


def fetch(aid: str, manifest: dict, yes: bool) -> str:
    a = manifest["assets"].get(aid)
    if a is None:
        return f"FAIL {aid}: not in manifest"
    if (a.get("size_mb") or 0) > LIMIT_MB and not yes:
        return f"ASK {aid}: {a['size_mb']} MB download; rerun with --yes after the user agrees"
    if a.get("kind") == "tool":
        return fetch_tool(aid, a)
    if a.get("kind") == "sfz_library":
        return fetch_sfz_library(aid, a, manifest)
    if not a.get("url") or not a.get("path"):
        return f"SKIP {aid}: no download url (set up by hand, see manifest 'use')"
    dest = ROOT / "assets" / a["path"]
    if dest.is_file() and a.get("sha256") and sha256(dest) == a["sha256"]:
        return f"OK {aid}: present, sha256 verified"
    if (a.get("size_mb") or 0) > LIMIT_MB and not yes:
        return f"ASK {aid}: {a['size_mb']} MB download; rerun with --yes after the user agrees"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(a["url"], tmp)
    got = sha256(tmp)
    if a.get("sha256") and got != a["sha256"]:
        tmp.unlink()
        return f"FAIL {aid}: sha256 mismatch ({got[:12]}… ≠ {a['sha256'][:12]}…), file removed"
    tmp.replace(dest)
    if not a.get("sha256"):
        a["sha256"] = got
        MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return f"OK {aid}: downloaded, sha256 pinned {got[:12]}…"
    return f"OK {aid}: downloaded, sha256 verified"


def main(argv: list[str]) -> int:
    yes = "--yes" in argv
    ids = [a for a in argv if not a.startswith("--")]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    results = [fetch(aid, manifest, yes) for aid in ids]
    print("\n".join(results))
    return 0 if all(r.startswith(("OK", "SKIP")) for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
