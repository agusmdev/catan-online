# sheet.py OUT COLS HEIGHT FILE... : puts pictures side by side.
import sys
from PIL import Image
out,cols,h,files=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4:]
ims=[Image.open(f).convert('RGB') for f in files]; ims=[i.resize((round(i.width*h/i.height),h),Image.LANCZOS) for i in ims]
w=max(i.width for i in ims); rows=-(-len(ims)//cols)
s=Image.new('RGB',(cols*(w+8),rows*(h+8)),'#888')
for n,i in enumerate(ims): s.paste(i,(n%cols*(w+8),n//cols*(h+8)))
s.save(out)
