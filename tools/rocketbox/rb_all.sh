cd /home/claude/rb/work
for n in ${AV:-04 06 12 16 17}; do
  timeout 900 python3 rb_build.py -- $n 2>&1 | grep -E "SPEEDS|Error|Trace"
  for c in "jump jump_ual" "drive drive_ual" "sit_in sitin_ual" "sit_out sitout_ual"; do set -- $c
    BLEND=/home/claude/rb/work/rb_$n.blend RIG=Rig CLIP=$1 SRC=/home/claude/pose/$2.json HABS=1 LEAN=0 EXF=0 DP=1 DC=1 HP=0 timeout 900 python3 /home/claude/char/mp_retarget.py 2>&1 | grep -E "Error|Trace|line "
  done
  timeout 900 python3 rb_export.py -- $n 2>&1 | grep -E "Error|Trace"
done
