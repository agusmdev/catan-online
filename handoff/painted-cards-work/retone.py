# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5"]
# ///
# retone.py RAW.npz '{"exposure": 0.85}': the same change as in the scene, without a new render
import sys,json,numpy as np
r=dict(np.load(sys.argv[1])); s=json.loads(str(r["settings"])); s|=json.loads(sys.argv[2]); r["settings"]=json.dumps(s); np.savez(sys.argv[1],**r); print({k:s[k] for k in json.loads(sys.argv[2])})
