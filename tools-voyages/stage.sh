#!/usr/bin/env bash
# engine/verify.sh in parts, two at a time: stage.sh PART... Writes logs/PART.log and one line each.
cd "$(git rev-parse --show-toplevel)/engine"; eval "$(../tools/setup-machine --env)"; export BLOOD_CPU=generic; L=~/.cache/voyages-work/logs; mkdir -p $L dist
w="--target wasm32-unknown-unknown --opt z"
part() { case $1 in
 lib) blood build engine --slot native --release --emit cdylib -o dist/libengine.so;;
 wasm) blood build engine --slot wasm --release $w --emit cdylib -o dist/engine.wasm;;
 par) blood build parity --slot parity-native --dev --emit cdylib -o dist/libparity.so;;
 parwasm) blood build parity --slot parity-wasm --release $w --emit cdylib -o dist/parity.wasm;;
 phases) phases/run;;
 test) blood test;;
 lint) blood lint;;
 examples) python3 parity/native.py dist/libengine.so dist/libparity.so dist/cases.bin && node parity/wasm.mjs dist/engine.wasm dist/parity.wasm dist/cases.bin;;
 voy1|voy4) local g=${1#voy}; python3 play/voyages.py $g 3 dist/voyages-$g.bin && node parity/wasm.mjs dist/engine.wasm dist/parity.wasm dist/voyages-$g.bin;;
 esac; }
for n in "$@"; do while [ "$(jobs -rp | wc -l)" -ge 2 ]; do wait -n; done
 (s=$SECONDS; if part $n >$L/$n.log 2>&1; then echo "ok $n $((SECONDS-s))s: $(tail -1 $L/$n.log | cut -c1-150)"; else echo "FAILED $n"; grep -v advice $L/$n.log | tail -12 | cut -c1-300; fi) & done; wait
