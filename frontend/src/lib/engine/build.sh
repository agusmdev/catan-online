#!/usr/bin/env bash
# build.sh OUT [browser|local]: build a browser module of the rules engine from this repo's engine/.
# `browser`, the default, has the legal moves, for real games. `local` has a whole game, for the tutorial.
#
# vite-plugin.ts, e2e/support/stack.sh and the Dockerfile call it. It always asks Blood, which
# rebuilds only what changed (about 0.5 s when nothing did), so the result is never stale. It uses
# the tools in the PATH, or those of tools/setup-machine, or else the toolchain image, which needs
# only Docker. The server's library has its own build: backend/app/engine/build.py.
# ENGINE_DIR: the engine's sources, when they are not in this repo (the Dockerfile).
set -euo pipefail
out="$(realpath -m "${1:?usage: build.sh OUT [browser|local]}")"
package="${2:-browser}"
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
engine="${ENGINE_DIR:-$repo/engine}"
# A slot of its own: two Blood builds in one slot cancel each other, and engine/verify.sh uses the
# default one. The other flags are those of verify.sh.
build=(blood build "$package" --release --target wasm32-unknown-unknown --opt z --emit cdylib --slot "$package")

has_tools() { command -v blood && command -v clang && command -v wasm-ld; } >/dev/null 2>&1
if ! has_tools && [ -x "$repo/tools/setup-machine" ]; then eval "$("$repo/tools/setup-machine" --env)"; fi

mkdir -p "$(dirname "$out")"
new="$out.$$" # moved into place when complete, so a reader never sees half a file
trap 'rm -f "$new"' EXIT
if has_tools; then
  if command -v flock >/dev/null; then # one build at a time in this checkout
    exec 9>"${TMPDIR:-/tmp}/comarca-engine-$(id -u)-$(cksum <<<"$engine" | cut -d' ' -f1).lock"
    flock 9
  fi
  (cd "$engine" && BLOOD_CPU=generic "${build[@]}" -o "$new") >&2
elif command -v docker >/dev/null; then
  image="$(docker build -q "$engine/toolchain")"
  docker run --rm -v comarca-engine-cache:/cache -e HOME=/cache -v "$engine:/engine:ro" -w /engine "$image" \
    sh -c '"$@" -o /tmp/engine >&2 && cat /tmp/engine' sh "${build[@]}" >"$new"
else
  echo "build.sh: run tools/setup-machine to install Blood, Clang and wasm-ld, or install Docker" >&2
  exit 1
fi
chmod 644 "$new"
mv "$new" "$out"
