#!/bin/bash
# usage: run_all.sh [ids...]  (sequential, niced, each Blender process capped at 2 GB virtual memory)
cd /home/claude/agents/vehicles
ids="$@"; [ -z "$ids" ] && ids=$(python3 -I -c "import json;print(' '.join(json.load(open('cfg/vehicles_cfg.json'))['vehicles']))")
for v in $ids; do
  ( ulimit -v 2500000; nice -n 10 python3 -I scripts/normalize.py -- cfg/vehicles_cfg.json $v ) > logs/$v.log 2>&1
  echo "$v rc=$? $(grep -h '\[norm\]' logs/$v.log | grep -E 'wheels|done' | cut -c1-300 | tr '\n' ' ')"
done
