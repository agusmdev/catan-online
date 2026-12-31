import re,sys
R=re.compile(r'<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n',re.S)
for p in sys.argv[1:]:
    s=open(p).read(); assert R.search(s),p; open(p,'w').write(R.sub(lambda m:m[1]+m[2],s))
