#!/usr/bin/env bash
# Renders the sprites of one or more asset files. One render at a time on this machine, 2 threads.
#   assets/src/shared/render.sh assets/src/terrains/forest.py                    final, into assets/sprites/
#   assets/src/shared/render.sh assets/src/terrains/forest.py --preview          rough 1x, into /tmp/comarca-preview/
#   assets/src/shared/render.sh assets/src/pieces/*.py --only 'pieces/city-*'    only the sprites that match
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
eval "$("$here/../../../tools/setup-machine" --env)"
out="$here/../../sprites"
for a in "$@"; do [ "$a" != --preview ] || out="${COMARCA_PREVIEW:-/tmp/comarca-preview}"; done
raw="$(mktemp -d)"
trap 'rm -rf "$raw"' EXIT
# Every Blender run on this machine takes this lock.
mkdir -p ~/.cache
flock ~/.cache/comarca-render.lock nice -n 19 blender -b --factory-startup -t 2 --python-exit-code 1 -P "$here/render.py" -- "$@" --raw "$raw" > "$raw/log" 2>&1 || { tail -25 "$raw/log" >&2; exit 1; }
grep '^SPRITE' "$raw/log"
nice -n 19 uv run -q --script "$here/pack.py" "$raw" "$out"
