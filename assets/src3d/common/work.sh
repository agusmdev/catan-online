#!/usr/bin/env bash
# What assets/pack3d does inside one turn of tools/slot: build families, then take pictures.
# Arguments: BUILD (words), DRAFT (0 or 1), LOOK and CYCLES (0 or 1), ONLY, then the words for look.ts.
set -euo pipefail
common="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
build="$1" draft="$2" look="$3" cycles="$4" only="$5"
shift 5
options=()
[ "$draft" = 0 ] || options+=(--draft)
[ -z "$only" ] || options+=(--only "$only")
for family in $build; do
  log="$common/../.build/$family.log"
  mkdir -p "$common/../.build"
  if ! blender -b -t 2 --factory-startup -P "$common/run.py" -- "$family" ${options[@]+"${options[@]}"} >"$log" 2>&1; then
    grep -vE "^(Blender|Fra:|$)" "$log" | tail -30 >&2
    echo "assets/pack3d: $family failed, the whole log is $log" >&2
    exit 1
  fi
  grep -E "^($family:|  )" "$log" || true
  bun "$common/pack.ts" "$family"
  if [ "$cycles" = 1 ]; then
    picture="/tmp/comarca-look/$family-cycles.png"
    blender -b -t 2 --factory-startup --python-exit-code 1 -P "$common/cycles.py" -- "$family" "$picture" "$only" >"$log.cycles" 2>&1 || { tail -20 "$log.cycles" >&2; exit 1; }
    echo "$picture"
  fi
done
[ "$look" = 0 ] || bun "$common/look.ts" "$@"
