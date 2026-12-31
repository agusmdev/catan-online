"""Turns, flags, ships and lifted fog in games of bots. In backend/: uv run python ../handoff-mareas/tools/bots_at_sea.py bruma,faros"""
import random,sys
sys.path.insert(0,'.')
from tests.e2e import engine
from concurrent.futures import ProcessPoolExecutor
C=["blue","red","orange","white","green","brown"]
def game(a):
    s,n,seed=a
    r=random.Random(seed); st=engine.new_game({"mode":"variable","colours":C[:n]},r.randbytes(1024),{"type":"mareas","scenario":s})
    for i in range(6000):
        must=engine.view(st,None)["public"]["must_act"]
        if not must: break
        st=engine.apply(st,must[0],engine.bot(engine.view(st,must[0]),r.randbytes(8)),r.randbytes(8))["state"]
    e=st["expansion"]; sc=e["scene"]
    return s,n,st["phase"]["turn"]["number"],len(e["flags"]),sum(x is not None for x in e["ships"]),sum(sc.get("lifted",[])),[p["public_points"] for p in engine.view(st,None)["public"]["players"]]
if __name__=="__main__":
    jobs=[(s,n,k) for s in sys.argv[1].split(',') for n in (4,5,6) for k in range(4)]
    with ProcessPoolExecutor(2) as p:
        for x in p.map(game,jobs): print(*x,flush=True)
