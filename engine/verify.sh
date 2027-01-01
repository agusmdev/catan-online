#!/usr/bin/env bash
# Test the engine, build it for the server and the browser, and prove both agree.
# Uses the tools in the PATH if all are there, or else the pinned toolchain image (needs only Docker).
set -euo pipefail
cd "$(dirname "$0")"
native=1
for tool in blood clang wasm-ld python3 node; do command -v "$tool" >/dev/null || native=0; done
if [ "$native" = 0 ]; then
  docker build -q -t comarca-engine:0.0.23 toolchain >/dev/null
  mkdir -p "$HOME/.cache/comarca-engine"
  exec docker run --rm --user "$(id -u):$(id -g)" -e HOME=/cache \
    -v "$HOME/.cache/comarca-engine:/cache" -v "$(cd .. && pwd):/repo" -w /repo/engine comarca-engine:0.0.23 ./verify.sh
fi
export BLOOD_CPU=generic
mkdir -p dist
python3 generate --check
# Steps that do not need each other run side by side. `together` waits for all of them and fails if one did.
steps=()
start() { "$@" & steps+=($!); }
together() { local bad=0; for step in "${steps[@]}"; do wait "$step" || bad=1; done; steps=(); return "$bad"; }
wasm="--target wasm32-unknown-unknown --opt z"
quick_games() { # play/: every check after every move. The long run is play/play.py.
  dist/play run 1 40 >dist/play.txt || { grep '^broken' dist/play.txt || tail -1 dist/play.txt; return 1; }
  dist/play mareas 0 7 >dist/mareas.txt || { grep '^broken' dist/mareas.txt || tail -1 dist/mareas.txt; return 1; }
  echo "mareas: $(grep -c '^seed' dist/mareas.txt) games, $(sed -n 's/^count \(.*\) mareas moves$/\1/p' dist/mareas.txt) moves, every promise holds"
  echo "play: $(grep -c '^seed' dist/play.txt) games, $(sed -n 's/^count \(.*\) moves$/\1/p' dist/play.txt) moves, every promise holds"
}
caravanas_games() { # play/caravanas: two games of each scenario, with every promise checked after every move
  dist/play-caravanas 1 14 >dist/play-caravanas.txt || { grep '^broken' dist/play-caravanas.txt || tail -1 dist/play-caravanas.txt; return 1; }
  echo "play: $(grep -c '^seed' dist/play-caravanas.txt) games of Caravanas, every promise holds"
}
examples() {
  python3 parity/native.py dist/libengine.so dist/libparity.so dist/cases.bin "$@"
  node parity/wasm.mjs dist/engine.wasm dist/parity.wasm dist/cases.bin
}
whole_games() {
  python3 play/exports.py dist/games.bin 1 2
  node parity/wasm.mjs dist/engine.wasm dist/parity.wasm dist/games.bin
}
whole_games_of_caravanas() {
  PLAY="$PWD/dist/play-caravanas" python3 play/exports.py dist/caravanas.bin 1 7 60
  node parity/wasm.mjs dist/engine.wasm dist/parity.wasm dist/caravanas.bin
}
voyages_games() { # Voyages, against a second implementation of its rules. The long run: play/voyages.py 1 500.
  python3 play/voyages.py "$1" "$2" "dist/voyages-$1.bin"
  node parity/wasm.mjs dist/engine.wasm dist/parity.wasm "dist/voyages-$1.bin"
}
murallas_games() { # Murallas, against a second implementation of its rules. The long run: play/murallas/main.py run 1 240 --cores 2.
  python3 play/murallas/main.py run "$1" "$2" --cases "dist/murallas-$1.bin"
  node parity/wasm.mjs dist/engine.wasm dist/parity.wasm "dist/murallas-$1.bin"
}
recorded_games() { # contracts/games, which the server and the board replay too.
  python3 play/samples.py check dist/samples.bin
  node parity/wasm.mjs dist/engine.wasm dist/parity.wasm dist/samples.bin
}
sources() { # One command a line: `set -e` does not stop at a failure inside `a && b`.
  blood test
  blood check
  blood lint
}
start sources
start phases/run
# Each build has a slot of its own: two in one slot cancel each other.
start blood build engine --slot native --release --emit cdylib -o dist/libengine.so
start blood build engine --slot wasm --release $wasm --emit cdylib -o dist/engine.wasm
# What the page of a real game downloads. assets/pack --check weighs it.
start blood build browser --slot verify-browser --release $wasm --emit cdylib -o dist/browser.wasm
start blood build parity --slot parity-native --dev --emit cdylib -o dist/libparity.so
start blood build parity --slot parity-wasm --release $wasm --emit cdylib -o dist/parity.wasm
start blood build play.main --slot play --release -o dist/play
start blood build play.caravanas.main --slot play-caravanas --release -o dist/play-caravanas
together
start quick_games
start examples "$@"
start whole_games
start caravanas_games
start whole_games_of_caravanas
start recorded_games
start voyages_games 1 3
start voyages_games 4 3
start python3 play/murallas/hand_made.py --engine
start murallas_games 4 2
start murallas_games 22 2
start murallas_games 9 1
together
for file in engine browser; do
  echo "$file.wasm: $(stat -c %s "dist/$file.wasm") bytes, $(gzip -9c "dist/$file.wasm" | wc -c) with gzip"
done
