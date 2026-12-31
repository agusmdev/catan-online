import sys, runpy
sys.path.insert(0, "/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/assets/src3d")
src = open("/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/assets/src3d/voyages/build.py").read()
src = src[:src.index("models = {name")]
exec(compile(src, "/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/assets/src3d/voyages/build.py", "exec"), NS := {"__file__": "/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/assets/src3d/voyages/build.py", "__name__": "x"})

import mesh
for n, make in NS["PIECES"].items():
    out = []
    for low in (False, True):
        mesh.LEVEL["low"] = low; p = make(); mesh.LEVEL["low"] = False
        out.append(sum(len(f) - 2 for f in p.f))
    print("TRI", n, *out)
print("WROTE")
