import json,urllib.request,concurrent.futures as cf,sys
def one(n):
    try:
        f=json.loads(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/"+n,headers={"User-Agent":"asset-fetch/1.0"}),timeout=60).read())
        r=f['blend'].get('1k') or f['blend'][min(f['blend'])]; m=r['blend']
        return n,round((m['size']+sum(v['size'] for v in m['include'].values()))/1e6,1)
    except Exception as e: return n,str(e)
with cf.ThreadPoolExecutor(8) as p: print(sorted(p.map(one,sys.argv[1:]),key=lambda x:str(x[1])))
