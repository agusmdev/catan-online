"""Writes contracts/examples/engine/**/mareas_*.json from real games. Run in the root, with engine/dist/libengine.so built.
It deletes the old ones first, also NewInput/mareas_<scenario>.json, which it does not write: git checkout those. Then tools/contracts."""
import ctypes,json,pathlib,random
lib=ctypes.CDLL(str(pathlib.Path('engine/dist/libengine.so').resolve()))
buf=ctypes.create_string_buffer(600000)
def call(name,v):
    f=getattr(lib,name); f.restype=ctypes.c_uint64; f.argtypes=[ctypes.c_char_p,ctypes.c_uint64,ctypes.c_char_p,ctypes.c_uint64]
    d=json.dumps(v,separators=(',',':')).encode(); n=f(d,len(d),buf,600000); assert n<600000
    return json.loads(buf.raw[:n])
hexs=lambda r,n:r.randbytes(n).hex()
E=pathlib.Path('contracts/examples/engine')
def save(p,v): (E/p).write_text(json.dumps(v,ensure_ascii=False))
for f in E.rglob('mareas*.json'): f.unlink()
S=["dos_orillas","collar","bruma","faros","guarida","ferias","archipielago"]
events,moves,states={}, {}, {}
def ev(d):
    return [e['event']['event'] for e in d['events'] if e['type']=='expansion']
want_e={'ship_built','ship_moved','corsair_moved','good_chosen','flag_won','fog_lifted','light_lit','lair_struck','lair_fallen','prize_won'}
want_m={'build_ship','place_ship','move_ship','move_corsair','steal_at_sea','choose_good','strike'}
seed=0
order=[4,0,1,2,3,5,6]
def done(): return want_e<=set(events) and want_m<=set(moves) and all(s in states for s in S+['choose_good','steal_at_sea'])
while not done() and seed<200:
    scen=S[order[seed%7]]; r=random.Random(seed); seed+=1
    ni={"config":{"mode":"variable","colours":["blue","red","orange"]},"entropy":hexs(r,1024),"expansion":{"type":"mareas","scenario":scen}}
    no=call('engine_new',ni); st=no['state']
    if seed==1: save('NewInput/mareas.json',ni); save('NewOutput/mareas.json',no)
    for i in range(3000):
        must=call('engine_view',{"state":st,"viewer":{"type":"spectator"}})['view']['public']['must_act']
        if not must: break
        seat=must[0]; view=call('engine_view',{"state":st,"viewer":{"type":"seat","seat":seat}})['view']
        legal=call('engine_legal',{"view":view})['legal']['moves']
        strike=[m for m in legal if m['type']=='expansion' and m['move']['move']['type']=='strike']
        exp=[m for m in legal if m['type']=='expansion' and m['move']['move']['type'] in ('move_ship','move_corsair','place_ship')]
        mv=strike[0] if strike else r.choice(exp) if exp and r.random()<.1 else call('engine_bot',{"view":view,"level":"hard","entropy":hexs(r,8)})['move']
        ans=call('engine_apply',{"state":st,"seat":seat,"move":mv,"entropy":hexs(r,8)}); assert ans['type']=='ok',(ans,mv)
        if mv['type']=='expansion': moves.setdefault(mv['move']['move']['type'],mv)
        for e in ans['deliveries'][-1]['events']:
            if e['type']=='expansion': events.setdefault(e['event']['event']['type'],e)
        st=ans['state']; ph=st['phase']
        if ph['type']=='expansion':
            k=ph['phase']['phase']['type']
            if k not in states: states[k]=st
        if ph['type']=='main' and ph['turn']['number']>45 and scen not in states: states[scen]=st
print(seed,len(events),len(moves),list(states))
for k,v in events.items(): save(f'GameEvent/mareas_{k}.json',v)
for k,v in moves.items(): save(f'Move/mareas_{k}.json',v)
for k,s in states.items():
    save(f'State/mareas_{k}.json',s)
    a=s['phase']['turn']['active']
    save(f'View/mareas_{k}.owner.json',call('engine_view',{"state":s,"viewer":{"type":"seat","seat":a}})['view'])
    if k in ('bruma','choose_good'): save(f'View/mareas_{k}.spectator.json',call('engine_view',{"state":s,"viewer":{"type":"spectator"}})['view'])
