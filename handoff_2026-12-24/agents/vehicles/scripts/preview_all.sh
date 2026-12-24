#!/bin/bash
cd /home/claude/agents/vehicles
ids="$@"; [ -z "$ids" ] && ids=$(ls out/*.glb | xargs -n1 basename | sed 's/.glb//')
for v in $ids; do ( ulimit -v 2500000; nice -n 10 python3 -I scripts/preview.py -- out/$v.glb previews ) > logs/prev_$v.log 2>&1; echo "$v rc=$?"; done
