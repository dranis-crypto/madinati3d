#!/bin/bash
# Rebuild the animation libraries end to end:
#   Rocketbox clips (rb_anims.py) + Quaternius UAL (ual_retarget.py) + CMU mocap (cmu_retarget.py) -> GLBs -> Godot AnimationLibrary .res
# env: SEXES="m f"  SKIP_RB=1 SKIP_UAL=1 SKIP_CMU=1 (reuse earlier bakes)
set -e
T=/home/claude/agents/character; P=$T/test_project; O=$T/out/anims
UAL_CLIPS="drive=Driving_Loop:loop interact=Interact sit_enter_ual=Sitting_Enter sit_exit_ual=Sitting_Exit"
B=/home/claude/mocap/cmu-mocap/data/016/16_01.bvh
CMU_CLIPS="jump_start=$B:22-33 jump_air=$B:34-41:pingpong jump_land=$B:44-64"
mkdir -p $P/lib/src
for s in ${SEXES:-m f}; do
  ref=$([ $s = m ] && echo m12 || echo f09)
  [ -n "$SKIP_RB" ] || { python3 -I $T/tools/clips.py $s $O/clips_$s.json
    nice -n 10 python3 $T/tools/rb_anims.py -- $T/out/avatars/$ref.blend $O/clips_$s.json $O/rb_$s.glb 2>&1 | grep -E "DONE|Error|Trace"; }
  [ -n "$SKIP_UAL" ] || nice -n 10 python3 $T/tools/ual_retarget.py -- $T/out/avatars/$ref.blend $O/ual_$s.glb $UAL_CLIPS 2>&1 | grep -E "DONE|Error|Trace"
  [ -n "$SKIP_CMU" ] || nice -n 10 python3 $T/tools/cmu_retarget.py -- $T/out/avatars/$ref.blend $O/cmu_$s.glb $CMU_CLIPS 2>&1 | grep -E "DONE|Error|Trace"
  for src in rb ual cmu; do cp $O/${src}_$s.glb $O/${src}_$s.json $P/lib/src/; done
  # importer must keep constant tracks (make_lib decides what to drop, relative to the rest pose)
  $T/tools/godot.sh --import >/dev/null 2>&1 || true
  for src in rb ual cmu; do sed -i 's/^animation\/remove_immutable_tracks=true/animation\/remove_immutable_tracks=false/' $P/lib/src/${src}_$s.glb.import; done
  $T/tools/godot.sh --import >/dev/null 2>&1 || true
  $T/tools/godot.sh -s res://tools/make_lib.gd -- res://lib/anims_$s.res \
     res://lib/src/rb_$s.glb $P/lib/src/rb_$s.json res://lib/src/ual_$s.glb $P/lib/src/ual_$s.json res://lib/src/cmu_$s.glb $P/lib/src/cmu_$s.json 2>&1 | grep -E "SAVED|SCRIPT ERROR|Parse|ERROR"
done
