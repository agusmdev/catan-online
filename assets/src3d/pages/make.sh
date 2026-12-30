#!/usr/bin/env bash
# Render pictures of the hall and pack them for the app. How: README.md.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
eval "$("$root/tools/setup-machine" --env)"
raw="${OUT:-$HOME/.cache/comarca-pages}"
mkdir -p "$raw"
common="$here/../common" # its packages: the script must stand next to them
[ -d "$common/node_modules" ] || (cd "$common" && bun install --frozen-lockfile)
cp "$here/unpack.ts" "$common/node_modules/unpack.ts"
(cd "$common" && ASSETS="$root/frontend/public/assets3d" bun node_modules/unpack.ts)
[ $# -gt 0 ] || set -- table-wide table-tall close-roll close-trade close-build door wall hearth ledger \
  shields board gate chair-free:day chair-blue:day chair-red:day chair-orange:day chair-white:day
for shot in "$@"; do
  name="${shot%:*}"
  lights="day night"
  size="${WIDTH:-1600}"
  case "$name" in chair-*) size="${WIDTH:-480}" ;; esac # shown small: more would only cost time
  [ "$shot" = "$name" ] || lights="${shot#*:}"
  for light in $lights; do
    "$root/tools/slot" --light blender -b -t 2 --python-exit-code 1 --python "$here/build.py" -- \
      "$name" "$light" "$raw/$name-$light.png" "$size" "${SAMPLES:-24}" >"$raw/$name-$light.log" 2>&1 ||
      { tail -20 "$raw/$name-$light.log" >&2; exit 1; }
    echo "$name $light"
  done
done
[ -n "${OUT:-}" ] || uv run --script "$here/pack.py" "$raw"
