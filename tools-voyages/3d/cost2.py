import json,re,sys
sys.argv=['x']; exec(open('/tmp/voy3d/cost.py').read().split("if __name__")[0])
import subprocess
# low files: names ending _low replace
def low(size,wharf=None):
    h=json.load(open(F+size+'.json'))['public']['board']['hexes']; pl=6 if size=='large' else 4
    n={}; add=lambda k,m:n.__setitem__(k,n.get(k,0)+m); seen={}
    for x in h:
        t=x['type']
        if t=='sea': continue
        add('shore_low',1)
        if t in('land','uncharted'):
            k=x.get('terrain','forest'); i=seen.get(k,0); seen[k]=i+1; add(f"terrain_{k}_{'ab'[i%2]}_low",1); add('token_low',1)
        else:
            add('tile_'+t+('_'+x['people'] if t=='village' else '')+'_low',1)
            if t=='den': add('token_low',1); add('crew_marker',x['strength']-1)
    s={'large':(19,30),'small':(20,20)}[size][0]
    for k,m in dict(voyager=3*pl,wharf=4*pl,settlement_low=s,road_low=15*pl,cargo_settlers=pl,cargo_crew=3*pl,cargo_crate=pl,cargo_bloom=2*pl,raider=2 if pl>4 else 1).items(): add(k,m)
    add('sea_voyages_'+size,1); add('frame_voyages_'+size+'_low',1); add('hall',1); add('table',1)
    tot={k:(C.get(k) or [0])[0]*m+line(k.replace('_low','').replace('crew_marker','crew_marker'))*m for k,m in n.items()}
    tot['rim raider']=737*n['raider']
    return sum(tot.values()),sorted(tot.items(),key=lambda a:-a[1])
for s in('large','small'):
    a,b=low(s); print(s,a,b[:14])
