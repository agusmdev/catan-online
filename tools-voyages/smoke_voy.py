import sys; sys.path.insert(0,'.')
from collections import Counter
from types import SimpleNamespace as N
from tests.e2e import test_voyages as t, audit as a, engine
for p,k,q in (("voyage","sail","voyage"),("move_raider","move_raider","raid")):
    s,m=t._step(p,k,q); print(p,q,m["move"]["move"]["type"])
g=t.play_a_game(seed=4,players=3,expansion=t.voyages("whole_horizon")); c=Counter()
r=N(states=g.states)
for n in range(1,len(g.states)): a._check_events(r,None,n,g.events(n,None),c)
print(c)
# A planted leak must be found.
n=next(n for n in range(1,len(g.states)) for e in g.events(n,None) if e["type"]=="expansion" and e["event"]["event"]["type"]=="hexes_charted")
e=[e for e in g.events(n,None) if e["type"]=="expansion" and e["event"]["event"]["type"]=="hexes_charted"][0]
left=next(i for i,x in enumerate(g.states[n]["expansion"]["hidden"]) if x); e["event"]["event"]["hexes"].append({"hex":left,"content":g.states[n]["expansion"]["hidden"][left]})
try: a._check_events(r,None,n,[e],c); print("LEAK MISSED")
except a.Leak as x: print("found:",x)
