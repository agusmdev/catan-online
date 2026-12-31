"""Views of tables of 5 and 6, for look.mjs. In backend/: mkdir -p /tmp/views6 && uv run python ../handoff-mareas/tools/views_of_large_tables.py"""
import json,random,sys
sys.path.insert(0,'.')
from tests.e2e import engine
for s,n in [('guarida',6),('bruma',5)]:
    r=random.Random(4); st=engine.new_game({"mode":"variable","colours":["blue","red","orange","white","green","brown"][:n]},r.randbytes(1024),{"type":"mareas","scenario":s})
    for i in range(420):
        must=engine.view(st,None)["public"]["must_act"]
        if not must or st["phase"]["type"]=="finished": break
        m=engine.bot(engine.view(st,must[0]),r.randbytes(8)); st=engine.apply(st,must[0],m,r.randbytes(8))["state"]
    seat=st["phase"]["turn"]["active"]; json.dump(engine.view(st,seat),open(f'/tmp/views6/{s}.json','w')); print(s,st["phase"]["type"],st["phase"]["turn"]["number"])
