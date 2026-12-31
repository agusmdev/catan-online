#!/usr/bin/env bash
# drafts.sh CARD... : one after the other, a mistake in one does not stop the others
cd /home/agustin/.t3/worktrees/catan-online/t3-0326faf2-9559530ed1940255
eval "$(tools/setup-machine --env)"
exec 9>/tmp/painted-cards-work/lock; flock 9
for c in "$@"; do
  s=$(date +%s)
  uv run -q --script assets/src3d/murallas_cards/build.py --draft --only "$c" > /tmp/painted-cards-work/$c.log 2>&1 && r=ok || r=FAILED
  echo "$c $r $(( $(date +%s) - s ))s $(grep -hE 'RENDERED|Error|error:' /tmp/painted-cards-work/$c.log | tail -1 | cut -c1-200)"
done
