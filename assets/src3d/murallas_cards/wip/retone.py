# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.3.5"]
# ///
# uv run -q --script retone.py RAW.npz JSON: changes the settings of a render that is there (put the same change in the scene), then build.py --paint
import sys,json,numpy as np
r=dict(np.load(sys.argv[1])); s=json.loads(str(r["settings"])); s|=json.loads(sys.argv[2]); r["settings"]=json.dumps(s); np.savez(sys.argv[1],**r); print({k:s[k] for k in json.loads(sys.argv[2])})
