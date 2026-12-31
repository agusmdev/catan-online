#!/usr/bin/env bash
# session.sh NAME [spec args] -- : build once (kept), then one spec. Inside tools/slot.
name=$1; shift
cd /home/agustin/.t3/worktrees/catan-online/t3-c719129f-36770e8c4152d8fe/frontend || exit 1
date +"build %T"
flock /tmp/cv/build.lock e2e/support/stack.sh prebuild >/tmp/cv/kept.$$ 2>/tmp/cv/build3d.log || { tail -30 /tmp/cv/build3d.log; exit 1; }
mv /tmp/cv/kept.$$ /tmp/cv/kept; date +"built %T"
timeout 1200 bunx playwright test "$@" >/tmp/cv/spec-$name.log 2>&1; code=$?
date +"done %T, exit $code"
grep -vE "^\[" /tmp/cv/spec-$name.log | cut -c1-240 | tail -90
rm -rf /tmp/cv/results-$name; cp -r test-results /tmp/cv/results-$name 2>/dev/null
exit $code
