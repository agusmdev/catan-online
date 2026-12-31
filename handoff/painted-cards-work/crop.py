# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0","numpy==2.3.5"]
# ///
import sys,numpy as np
from PIL import Image
r=np.load(sys.argv[1]); x0,y0,x1,y1=[float(v) for v in sys.argv[3:7]]
c=r["colour"].astype(float); c=np.clip(1-np.exp(-1.3*c),0,1)**(1/2.2)
h,w=c.shape[:2]; c=c[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
i=r["index"][int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
im=Image.fromarray((c*255).astype(np.uint8)); im=im.resize((900,round(900*im.height/im.width)),Image.LANCZOS); im.save(sys.argv[2]); print(np.unique(i))
