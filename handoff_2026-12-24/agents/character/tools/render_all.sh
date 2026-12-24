#!/bin/bash
# record bench scenarios: render_all.sh "new:loco new:jump old:loco ..."   -> renders/video/<mode>_<scen>.avi
cd /home/claude/agents/character
for job in $1; do m=${job%%:*}; s=${job#*:}
  timeout 1500 tools/godot.sh --render --write-movie $PWD/renders/video/${m}_${s}.avi --fixed-fps 30 -- --mode=$m --scen=$s 2>&1 | grep -E "SCRIPT ERROR" | head -3
  echo "DONE $m $s $(date +%T)"
done
