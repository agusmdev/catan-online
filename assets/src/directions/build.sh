#!/usr/bin/env bash
# Rebuilds every image in assets/directions/. One render at a time, 2 threads, low priority.
#   assets/src/directions/build.sh                  all six images
#   assets/src/directions/build.sh loza             one direction
#   assets/src/directions/build.sh loza --fast ...  extra options go to common/stage.py
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
eval "$("$here/../../../tools/setup-machine" --env)"
only=""
if [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; then only="$1"; shift; fi
for name in ${only:-retablo beato loza}; do
  for view in desktop phone; do
    nice -n 19 blender -b --factory-startup -t 2 --python-exit-code 1 -P "$here/$name.py" -- --view "$view" "$@" |
      grep -E "^(RENDER|Error|Traceback|  File|[A-Za-z]*Error)" || { echo "build: $name $view failed" >&2; exit 1; }
  done
done
