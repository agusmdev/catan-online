"""Renders the raw pictures. Run it through build.sh, which also paints and packs them.

blender -b -P build.py -- OUT [--only 'icons/*'] [--samples 16] [--scale 1] [--dry 1]

--scale makes a smaller, quicker picture. --dry only models: it finds mistakes in a second, with no render.
"""

import fnmatch
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import kit  # noqa: E402


def jobs():
    """name -> (function, view, px). The raw picture is larger than the final one: pack.py brings it down."""
    out = {}
    import mareas
    import murallas
    import objects

    for folder, module in (("icons", objects), ("mareas", mareas), ("murallas", murallas)):  # an expansion has a folder, and a sheet, of its own
        out |= {f"{folder}/{n}": (f, v, 288) for n, (f, v) in module.ICONS.items()}
    for module, folder, px in (("crests", "crests", 448), ("portraits", "avatars", 576), ("emblem", "emblem", 900)):
        if (Path(__file__).parent / f"{module}.py").exists():
            m = __import__(module)
            out |= {f"{folder}/{n}": (f, v, px) for n, (f, v) in m.PICTURES.items()}
    return out


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    out = Path(args.pop(0))
    only, samples, scale, dry = "*", 16, 1.0, False
    while args:
        k, v = args.pop(0), args.pop(0)
        if k == "--only":
            only = v
        elif k == "--scale":
            scale = float(v)
        elif k == "--dry":
            dry = True
        else:
            samples = int(v)
    for name, (f, view, px) in jobs().items():
        if not any(fnmatch.fnmatch(name, o) for o in only.split(",")):
            continue
        t = time.time()
        kit.reset()
        view = dict(view)
        make_light = view.pop("light", kit.light)
        f()
        if dry:
            import bpy

            print(f"DRY {name} {time.time() - t:.2f}s {sum(len(o.data.polygons) for o in bpy.data.objects)} faces", flush=True)
            continue
        make_light()
        kit.camera(**view)
        path = out / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        kit.render(path, int(px * scale), samples)
        print(f"MADE {name} {time.time() - t:.1f}s", flush=True)
