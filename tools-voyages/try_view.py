import json,ctypes,copy
L=ctypes.CDLL('dist/libengine.so'); b=ctypes.create_string_buffer(1<<18)
L.engine_legal.restype=ctypes.c_uint64; L.engine_legal.argtypes=[ctypes.c_char_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_size_t]
def legal(v):
    d=json.dumps({"view":v},separators=(",",":")).encode(); n=L.engine_legal(d,len(d),b,len(b)); o=json.loads(b.raw[:n])
    return [m["move"]["move"] for m in o["legal"]["moves"] if m["type"]=="expansion" and m["move"]["move"]["type"]!="sail"] if o["type"]=="ok" else o
v=json.load(open('../contracts/examples/engine/View/voyages_7.json')); h=v["public"]["board"]["hexes"]
a=copy.deepcopy(v); x=a["public"]["board"]["hexes"]; x[35]={'type':'village','people':'nerevi','wants':'wheat'}; x[37]={'type':'village','people':'veluma','wants':'wheat'}; print("added",legal(a))
a=copy.deepcopy(v); x=a["public"]["board"]["hexes"]; x[35],x[4]=x[4],x[35]; x[37],x[1]=x[1],x[37]; x[37]["wants"]="wheat"; print("swapped",legal(a))
