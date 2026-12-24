#!/bin/bash
# run the 4.8 binary on the bench project. usage: godot.sh [--render] args...   (--render = xvfb + lavapipe vulkan mobile)
G=/home/claude/godot/Godot_v4.8-stable_linux.x86_64; P=/home/claude/agents/character/test_project
if [ "$1" = "--render" ]; then shift
  export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json LP_NUM_THREADS=2
  exec nice -n 10 xvfb-run -a -s "-screen 0 1280x720x24" $G --path $P --rendering-driver vulkan --rendering-method mobile --audio-driver Dummy "$@"
fi
exec nice -n 10 $G --path $P --headless --audio-driver Dummy "$@"
