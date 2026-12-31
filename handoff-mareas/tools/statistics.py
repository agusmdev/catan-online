"""Compares the two counts of the statistics. In backend/: uv run python ../handoff-mareas/tools/statistics.py SCENARIO..."""
import sys; sys.path.insert(0,'.')
from tests.e2e.past_games import play_a_game, count_from_states
from tests.e2e import engine
from app.modules.history.statistics import count
for s in sys.argv[1:]:
    g=play_a_game(seed=len(s),expansion={"type":"mareas","scenario":s})
    ev=[next(d["events"] for d in ds if d["type"]=="spectator") for ds in g.deliveries]
    v=lambda i: engine.view(g.states[i],None)["public"]
    c=count(v(0),ev,v(len(ev)),[[p["public_points"] for p in v(i)["players"]] for i in range(1,len(ev)+1)])
    exp=count_from_states(g.states,g.moves)
    got={"turns":c.turns,"moves":c.moves,"dice":[d.model_dump() for d in c.dice],"points_over_time":[p.model_dump() for p in c.points_over_time],"seats":[x.model_dump() for x in c.seats]}
    for k in exp:
        if got[k]!=exp[k]:
            print(s,k); 
            if k=="seats":
                for a,b in zip(got[k],exp[k]):
                    for kk in b:
                        if a[kk]!=b[kk]: print(a["seat"],kk,a[kk],b[kk])
            else: print([ (a,b) for a,b in zip(got[k],exp[k]) if a!=b][:3], len(got[k]),len(exp[k]))
    print(s,"checked",c.moves)
