"""Download the published runs, pinned by SHA-256. The raw files stay out of git."""

import hashlib
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MANIFEST = Path(__file__).with_name("sources.json")
RAW = Path("data/public/raw")


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch_one(src: dict, raw: Path) -> str:
    """Keep a file whose hash is right, fetch it otherwise. A wrong hash is an error, never a warning."""
    path = raw / src["file"]
    if not (path.exists() and sha256(path) == src["sha256"]):
        part = path.with_suffix(".part")
        # curl rather than urllib: it finds the system's certificates on every machine.
        cmd = ["curl", "-sfL", "--compressed", "--retry", "3", "--max-time", "600", src["url"], "-o", str(part)]
        subprocess.run(cmd, check=True)
        got = sha256(part)
        if got != src["sha256"]:
            raise SystemExit(f"{src['file']}: SHA-256 is {got}, the manifest says {src['sha256']}")
        part.replace(path)
    return src["file"]


def fetch(raw: Path = RAW) -> list[dict]:
    sources = json.loads(MANIFEST.read_text())["files"]
    raw.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda s: fetch_one(s, raw), sources))
    return sources
