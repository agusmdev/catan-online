#!/usr/bin/env bash
# play.sh NAME ARGS... : one whole game, with its folder on the disk and its output in /tmp/cv/NAME.out
name=$1; shift; root=/home/agustin/.t3/worktrees/catan-online/t3-eb6806a8-1a5e611ba2500845
export WHOLE_GAME_FOLDER=$root/frontend/node_modules/.games/$name; rm -rf "$WHOLE_GAME_FOLDER"; cd $root
tools/whole-game "$@" > /tmp/cv/$name.out 2>&1; echo "exit $?"
sed -n '/^{/,/^}/p' /tmp/cv/$name.out | head -80; grep -m1 -A12 "Error:" /tmp/cv/$name.out | cut -c1-600
