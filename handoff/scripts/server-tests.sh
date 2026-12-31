#!/bin/bash
# name, then pytest arguments
n=$1; shift
cd /home/agustin/.t3/worktrees/catan-online/t3-544f216c-417edbcd2625ed3d/backend
../tools/slot uv run pytest -q --show-capture=no --durations=8 "$@" > /tmp/mur/$n.log 2>&1; echo "exit $?" >> /tmp/mur/$n.log
