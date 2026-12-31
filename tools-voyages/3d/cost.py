import json
C=json.load(open('/tmp/voy3d/cost.json')); O=json.load(open('/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/src/features/board3d/outlines.voyages.json')); O.update({k:v for k,v in json.load(open('/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/src/features/board3d/outlines.json')).items()})
line=lambda n: 2*sum(2*len(b['front'])+2*(len(b['front'])-2) for b in O.get(n,[]))
F='/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/src/features/expansions/voyages/dev/'
def cost(size,plain=(),players=None,small_sites=()):
    h=json.load(open(F+size+'.json'))['public']['board']['hexes']; players=players or (6 if size=='large' else 4)
    n={}
    add=lambda k,m: n.__setitem__(k,n.get(k,0)+m)
    seen={}
    for x in h:
        t=x['type']
        if t=='sea': continue
        add('shore',1)
        if t in('land','uncharted'):
            k=x.get('terrain','forest'); i=seen.get(k,0); seen[k]=i+1
            add(f"terrain_{k}_{'ab'[i%2]}"+('_low' if k in plain else ''),1); add('token',1)
        else:
            k='tile_'+t+('_'+x['people'] if t=='village' else ''); add(k+('_low' if t in small_sites else ''),1)
            if t=='den': add('token',1); add('crew_marker',x['strength']-1)
    for k,m in dict(voyager=3,wharf=4,settlement=3,road=15,cargo_settlers=1,cargo_crew=3,cargo_crate=1,cargo_bloom=2).items(): add(k,m*players)
    add('raider',2 if players>4 else 1); add('sea_voyages_'+size,1); add('frame_voyages_'+size,1)
    for k in('candle','coins','dicecup','map','nuts','tankard','chairs','table'): add(k,1)
    a=sum(C[k][0]*m for k,m in n.items())+sum(line(k)*m for k,m in n.items())+C['hall'][0]+737*n['raider']
    s=sum(C[k][1]*m for k,m in n.items())
    return a,a+s
if __name__=='__main__':
    for k in('forest','mountains','fields','pasture','hills'): print(k,[C[f'terrain_{k}_{v}'] for v in('a','b','a_low','b_low')])
    print({k:(C[k],line(k)) for k in('voyager','wharf','crew_marker','raider','cargo_crew','cargo_bloom')},'hall',C['hall'],'table',C['table'])
    for size in('large','small'):
        for p in((),('forest',),('forest','fields'),('forest','mountains'),('forest','fields','mountains')): print(size,p,cost(size,p))
