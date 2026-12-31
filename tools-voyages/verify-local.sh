#!/usr/bin/env bash
# The engine's checks in groups, in order of what fails fastest. Writes one line each.
cd "$(git rev-parse --show-toplevel)/engine"; eval "$(../tools/setup-machine --env)"; L=~/.cache/voyages-work/logs; mkdir -p $L dist
t() { n=$1; shift; if "$@" > $L/$n.log 2>&1; then echo "ok $n"; else echo "FAILED $n"; tail -n 15 $L/$n.log; fi; }
t voyages blood test expansions/voyages
t library blood build engine --slot native --release --emit cdylib -o dist/libengine.so
(for s in 401 404 407; do t games-$s python3 play/voyages.py $s 3 & done; wait)
t base blood test core rules
t rest blood test bots expansions/mareas expansions/caravanas
t arena blood build engine.arena.main --release -o dist/arena
