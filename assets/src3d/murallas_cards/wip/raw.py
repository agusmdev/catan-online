# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0","numpy==2.3.5"]
# ///
# uv run -q --script raw.py RAW.npz OUT.png: the render before the painter, which object is where, and the depth
import sys,numpy as np
from PIL import Image
r=np.load(sys.argv[1]); c=r["colour"].astype(float); c=np.clip(1-np.exp(-1.3*c),0,1)**(1/2.2)
i=r["index"]; rng=np.random.default_rng(1); pal=rng.random((256,3)); pal[0]=0
d=np.clip(r["depth"]/40,0,1)[...,None]*[1,1,1]
s=np.hstack([c,pal[i],d]); Image.fromarray((s*255).astype(np.uint8)).resize((1512,round(1512*s.shape[0]/s.shape[1]))).save(sys.argv[2])
u,n=np.unique(i,return_counts=True); print(dict(zip(u.tolist(),n.tolist())), r["alpha"].min())
