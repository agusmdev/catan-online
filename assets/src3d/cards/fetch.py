# /// script
# requires-python = ">=3.12"
# ///
"""Gets the CC0 raw material (Poly Haven) that the scenes use, and proves each file by its hash.

    uv run --script assets/src3d/cards/fetch.py                       everything in sources.json, into the cache
    uv run --script assets/src3d/cards/fetch.py --pin model NAME      adds a source to sources.json
    uv run --script assets/src3d/cards/fetch.py --pin texture NAME

The files are not in Git: they are 25 MB, and sources.json names each one with its address and MD5.
The cache is ~/.cache/comarca-cc0, or $COMARCA_CC0.
"""
import argparse
import hashlib
import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("COMARCA_CC0", Path.home() / ".cache/comarca-cc0"))
PINS = HERE / "sources.json"
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
AGENT = {"User-Agent": "asset-fetch/1.0"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r:
        return r.read()


def pin(kind, name, size):
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    out = {}
    if kind == "model":
        f = files["gltf"][size]["gltf"]
        out[f"{name}.gltf"] = [f["url"], f["md5"]]
        for path, inc in f["include"].items():
            out[path] = [inc["url"], inc["md5"]]
    else:
        for key, short in MAPS.items():
            if key in files:
                f = files[key][size]["jpg"]
                out[f"{short}.jpg"] = [f["url"], f["md5"]]
    pins = json.loads(PINS.read_text()) if PINS.exists() else {}
    pins[name] = {"kind": kind, "size": size, "licence": "CC0-1.0", "page": f"https://polyhaven.com/a/{name}", "files": out}
    PINS.write_text(json.dumps(dict(sorted(pins.items())), indent=1) + "\n")


def fetch(job):
    path, url, md5 = job
    if path.exists() and hashlib.md5(path.read_bytes()).hexdigest() == md5:
        return 0
    data = get(url)
    if hashlib.md5(data).hexdigest() != md5:
        raise SystemExit(f"{url}: not the file that sources.json names")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{os.getpid()}")
    part.write_bytes(data)
    part.replace(path)
    return len(data)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pin", nargs=2, metavar=("KIND", "NAME"))
    p.add_argument("--size", default="1k")
    a = p.parse_args()
    if a.pin:
        pin(*a.pin, a.size)
    jobs = []
    for name, src in json.loads(PINS.read_text()).items():
        for path, (url, md5) in src["files"].items():
            target = (CACHE / name / path).resolve()
            if not target.is_relative_to(CACHE.resolve()) or not url.startswith("https://dl.polyhaven.org/"):
                raise SystemExit(f"{name}: strange path or address")
            jobs.append((target, url, md5))
    with ThreadPoolExecutor(6) as pool:
        got = sum(pool.map(fetch, jobs))
    print(f"{len(jobs)} files in {CACHE}, {got / 1e6:.1f} MB downloaded")
