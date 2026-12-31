#!/usr/bin/env bash
# game.sh SCENARIO|short FOLDER : a game of e2e/voyages-game.spec.ts in real browsers. It builds first, or the web server
# would take longer than Playwright waits on a loaded machine. Log: logs/game-NAME.log
cd "$(git rev-parse --show-toplevel)/frontend"; eval "$(../tools/setup-machine --env)"; mkdir -p "$2"; L=~/.cache/voyages-work/logs/game-$(basename "$2").log
[ "$1" = short ] || export VOYAGES_GAME=$1; export VOYAGES_GAME_FOLDER=$2
../tools/slot e2e/support/stack.sh prebuild >"$L" 2>&1 || { tail -20 "$L"; exit 1; }
../tools/slot ./node_modules/.bin/playwright test e2e/voyages-game.spec.ts --workers=1 --output "test-results/voyages-game-$$" >>"$L" 2>&1; c=$?
grep -vE "^\[backend\]|^\s*$" "$L" | tail -45 | cut -c1-260; exit $c
