#!/usr/bin/env bash
# The small pictures of the app: icons, crests, avatars, the app icon and the loading picture.
#   assets/src3d/icons/build.sh                      render everything again, then paint and pack it
#   assets/src3d/icons/build.sh --only 'icons/dice'  render only what matches (comma between names), then pack
#   assets/src3d/icons/build.sh --pack               pack the raw renders that are there
# RAW is where the raw renders stay between runs. SAMPLES=8 SCALE=0.5 is a quick look.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
eval "$("$here/../../../tools/setup-machine" --env)"
raw="${RAW:-$HOME/.cache/comarca-icons}"
if [ "${1:-}" != --pack ]; then
  only='*'
  [ "${1:-}" != --only ] || only="$2"
  # One turn in the lane is short, so each kind takes its own.
  for part in $([ "$only" = '*' ] && echo 'icons/[a-g]*' 'icons/[h-z]*' 'mareas/*' 'murallas/[a-k]*' 'murallas/[l-z]*' 'crests/*,emblem/*' 'avatars/[a-f]*' 'avatars/[g-o]*' 'avatars/[p-z]*' || echo "$only"); do
    "$here/../../../tools/slot" --light blender -b --factory-startup -t 2 --python-exit-code 1 -P "$here/build.py" -- \
      "$raw" --only "$part" --samples "${SAMPLES:-16}" --scale "${SCALE:-1}" | grep -E '^MADE|Error' || true
  done
fi
nice -n 15 uv run -q --script "$here/pack.py" "$raw" ${PROOF:+--proof "$PROOF"}
