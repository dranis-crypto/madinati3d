#!/bin/bash
# usage: shot.sh out.png [user args...]   renders one frame of the work copy (Mobile renderer, 1280x720)
cd /home/claude/agents/ui/work_game; G=/home/claude/godot/Godot_v4.8-stable_linux.x86_64; OUT=$1; shift
nice -n 10 timeout 400 xvfb-run -a -s "-screen 0 1280x720x24" $G --rendering-method mobile --rendering-driver vulkan --resolution 1280x720 -- --shot=$OUT "$@" > /tmp/ui_shot.log 2>&1
grep -E "SCRIPT ERROR|ERROR" -A3 /tmp/ui_shot.log | head -20; ls -la $OUT
