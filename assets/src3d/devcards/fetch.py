#!/usr/bin/env python3
"""Get the CC0 raw material of these pictures, once, into ~/.cache/comarca-art3d.

  python3 assets/src3d/devcards/fetch.py            # download what is missing, check every file
  python3 assets/src3d/devcards/fetch.py --add kite_shield texture:castle_brick_01 hdri:misty_dawn
  python3 assets/src3d/devcards/fetch.py --sources assets/src3d/murallas_cards/sources.json   # another family's list

`sources.json` pins each file by address and checksum. Everything is CC0: Poly Haven, and the human
base meshes of Blender Studio. The files are large, so they stay out of Git.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import pathlib
import urllib.request
import zipfile

HERE = pathlib.Path(__file__).parent
CACHE = pathlib.Path.home() / ".cache/comarca-art3d"
HUMAN = {"url": "https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip",
         "sha256": "811f43accbb31a88266d932f8f5563b2d13586fca0ba2693aad1f5fe582b3515"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120) as r:
        return r.read()


def pin(spec):
    kind, _, name = spec.rpartition(":")
    kind = kind or "model"
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    if kind == "model":
        res = files["blend"].get("1k") or files["blend"][min(files["blend"])]
        main = res["blend"]
        found = {name + ".blend": main, **main["include"]}
    elif kind == "texture":
        found = {}
        for key, part in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor"), ("Displacement", "disp")):
            if key in files:
                found[part + ".jpg"] = files[key]["1k"]["jpg"]
    else:
        found = {name + ".hdr": files["hdri"]["1k"]["hdr"]}
    return spec, {path: {"url": f["url"], "md5": f["md5"]} for path, f in found.items()}


def ensure(job):
    path, url, how, digest = job
    if path.exists() and hashlib.new(how, path.read_bytes()).hexdigest() == digest:
        return 0
    data = get(url)
    if hashlib.new(how, data).hexdigest() != digest:
        raise SystemExit(f"wrong checksum: {url}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(data)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--add", nargs="+", default=[], metavar="SOURCE")
    p.add_argument("--sources", type=pathlib.Path, default=HERE / "sources.json")
    a = p.parse_args()
    lock = json.loads(a.sources.read_text()) if a.sources.exists() else {}
    with cf.ThreadPoolExecutor(8) as pool:
        if a.add:
            lock.update(pool.map(pin, a.add))
            a.sources.write_text(json.dumps(dict(sorted(lock.items())), indent=1) + "\n")
        jobs = [(CACHE / "ph" / spec.rpartition(":")[2] / path, f["url"], "md5", f["md5"])
                for spec, files in lock.items() for path, f in files.items()]
        jobs.append((CACHE / "human/human.zip", HUMAN["url"], "sha256", HUMAN["sha256"]))
        got = sum(pool.map(ensure, jobs))
    if not list((CACHE / "human").glob("*/human_base_meshes_bundle.blend")):
        with zipfile.ZipFile(CACHE / "human/human.zip") as z:
            z.extractall(CACHE / "human")
    print(f"sources: {len(jobs)} files checked, {got / 1e6:.0f} MB downloaded")


main()
