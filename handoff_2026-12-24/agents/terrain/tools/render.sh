#!/bin/bash
# render the preview shots with the real Godot 4.8 binary, Vulkan (lavapipe), Mobile renderer, 1280x720
G=/home/claude/godot/Godot_v4.8-stable_linux.x86_64; P=/home/claude/agents/terrain/godot_test; O=/home/claude/agents/terrain/out
export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json LP_NUM_THREADS=2
exec nice -n 10 xvfb-run -a -s "-screen 0 1280x720x24" $G --path $P --rendering-driver vulkan --rendering-method mobile --audio-driver Dummy -- --shots=${1:-$O/shots.txt} --out=$O/previews "${@:2}"
