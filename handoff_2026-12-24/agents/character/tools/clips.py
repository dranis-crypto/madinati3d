# Write the clip list JSON for one sex.  python3 -I clips.py m|f out.json
import json, sys, os
sx, out = sys.argv[1], sys.argv[2]
A = '/home/claude/agents/character/src/rb/Assets/Animations/all_animations_max_motextr_'
L = [  # name, folder, file stem (without m_/f_), mode
 ('idle', 'static', 'idle_breathe_01', 'loop'), ('idle_neutral', 'static', 'idle_neutral_01', 'loop'),
 ('idle_look', 'static', 'idle_look_around_01', 'oneshot'), ('idle_wait', 'static', 'idle_waiting_01', 'oneshot'),
 ('idle_scratch', 'static', 'idle_scratch_head_01', 'oneshot'), ('idle_shift', 'static', 'idle_neutral_02', 'oneshot'),
 ('walk_slow', 'xy', 'walk_slow_01', 'loop'), ('walk', 'xy', 'walk_neutral_01', 'loop'), ('walk_fast', 'xy', 'walk_fast_01', 'loop'),
 ('jog', 'xy', 'run_slow_01', 'loop'), ('run', 'xy', 'run_neutral_01', 'loop'), ('sprint', 'xy', 'run_fast_01', 'loop'),
 ('walk_start', 'xy', 'walk_start', 'oneshot'), ('walk_stop', 'xy', 'walk_stop', 'oneshot'),
 ('run_start', 'xy', 'run_start', 'oneshot'), ('run_stop', 'xy', 'run_stop', 'oneshot'),
 ('walk_to_run', 'xy', 'walk_to_run', 'oneshot'), ('run_to_walk', 'xy', 'run_to_walk', 'oneshot'),
 ('turn_l90', 'xyz', 'turn_left_90', 'oneshot'), ('turn_r90', 'xyz', 'turn_right_90', 'oneshot'),
 ('turn_l180', 'xyz', 'turn_left_180', 'oneshot'), ('turn_r180', 'xyz', 'turn_right_180', 'oneshot'),
 ('sit_down', 'xyz', 'sit_down_chair_01', 'oneshot'), ('stand_up', 'xyz', 'sit_stand_up_chair_01', 'oneshot'),
 ('sit_idle', 'static', 'sit_chair_breathe_01', 'loop'), ('sit_idle_neutral', 'static', 'sit_chair_idle_neutral_01', 'oneshot'),
 ('sit_look', 'static', 'sit_chair_idle_look_around', 'oneshot'),
 ('phone_talk', 'static', 'cell_phone_talk_01', 'loop'), ('door_pull', 'static', 'try_door_outwards', 'oneshot'),
]
res = []
for n, fo, st, mo in L:
    p = f'{A}{fo}/{sx}_{st}.max.fbx'
    if os.path.exists(p): res.append({'name': n, 'file': p, 'mode': mo})
    else: print('missing', p)
json.dump(res, open(out, 'w'), indent=0); print(len(res), 'clips')
