set -e
cd /home/claude/char
D=/home/claude/mocap/cmu-mocap/data
CLIPS="{\"walk\":[\"$D/016/16_15.bvh\",\"cycle\"],\"run\":[\"$D/009/09_06.bvh\",\"run\"],\"idle\":[\"$D/111/111_28.bvh\",\"idle\"],\"jump\":[\"$D/016/16_01.bvh\",\"jump\"]}" timeout 3000 python3 retarget.py 2>&1 | grep -E "SPEED|loop|Error|Traceback" || true
timeout 900 python3 idle_make.py 2>&1 | grep -E "Error|Traceback" || true
# run: copied from the One State video (MediaPipe pose -> /home/claude/pose/run_cycle.json)
CLIP=run LEAN=${LEAN:-20} EXF=${EXF:-22} DP=${DP:-0.3} DC=${DC:-0.35} timeout 900 python3 mp_retarget.py 2>&1 | grep -E "SPEED|Error|Traceback" || true
# walk + idle: copied from the One State video 1000010321 (side walk 0.2-4.4 s, idle 8.7-15 s)
CLIP=walk SRC=/home/claude/pose/walk_cycle.json LEAN=4 EXF=0 DP=0.3 DC=0.35 timeout 900 python3 mp_retarget.py 2>&1 | grep -E "SPEED|Error|Traceback" || true
CLIP=idle SRC=/home/claude/pose/idle_cycle.json LEAN=0 EXF=0 DP=0.3 DC=0.35 HARM=3 timeout 900 python3 mp_retarget.py 2>&1 | grep -E "SPEED|Error|Traceback" || true
timeout 900 python3 hands.py 2>&1 | grep -E "DONE|Error|Traceback" || true
timeout 600 python3 guitar_bone.py 2>&1 | grep -E "DONE|Error|Traceback" || true
