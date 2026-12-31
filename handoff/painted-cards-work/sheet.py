# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0"]
# ///
import sys
from PIL import Image
out,*fs=sys.argv[1:]
W=470
s=Image.new("RGB",(len(fs)*(W+14)+14,W*3//2+28),"#3a2415")
for i,f in enumerate(fs):
    im=Image.open(f).convert("RGBA").resize((W,W*3//2),Image.LANCZOS); s.paste(im,(14+i*(W+14),14),im)
s.save(out)
