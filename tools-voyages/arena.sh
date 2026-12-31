#!/usr/bin/env bash
# Every scenario at once, light: arena.sh GAMES LEVELS...
G=$1; shift
cd "$(git rev-parse --show-toplevel)/engine"
for l in "$@"; do for s in first_light watchfires moon_gardens four_hearths whole_horizon; do echo "$l $s"; done; done |
 xargs -P 3 -L 1 bash -c 'o=$(nice -n 12 timeout 55 dist/arena $0 '$G' 7 voyages=$1 2>&1 | tail -12); echo "== $0 $1
$o"'
