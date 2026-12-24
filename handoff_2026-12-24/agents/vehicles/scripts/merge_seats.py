# merges cfg/seat_calib.json (+ two-wheeler balance defaults) into out/vehicles.json -> godot.seat / godot.balance
import json
R = '/home/claude/agents/vehicles'; P = R + '/out/vehicles.json'
d = json.load(open(P)); cal = json.load(open(R + '/cfg/seat_calib.json'))
LG = cal['_logan']
d['_doc']['seat'] = ('godot.seat: seat = rig root while driving (replaces main.gd SEAT), door = get-in/out spot (replaces DOOR), pedal = ankle offset from seat '
    '(rig FootGrounder uses 0.40/0.62 hard-coded), wheel_centre/tilt/radius = CharacterRig.hands steering-wheel IK. Calibrated against the Logan: '
    f"rig root {LG['root_to_cushion']} m from the measured cushion, door spot {LG['door_out']} m outside the body side, seat x = {LG['x_ratio']} x body half-width.")
d['_doc']['balance'] = ('two-wheelers only: roll PD controller, torque = mass * (kp * (lean_target - roll) - kd * roll_rate) about the forward axis; '
    'lean_target = atan(v^2 * tan(-steering) / (wheelbase * g)) clamped to max_lean_deg; below hold_speed_ms the target is 0 with kp * hold_gain (kickstand).')
BAL = {'delivery_scooter': (35, 1.6), 'moto_cb750': (42, 1.6), 'moto_z1000': (50, 1.6), 'moto_nr750': (52, 1.6)}
for vid, v in d['vehicles'].items():
    c = cal.get(vid)
    if c:
        v['godot']['seat'] = {k: c[k] for k in ('class', 'seat', 'door', 'pedal', 'wheel_centre') if k in c}
        for k in ('wheel_tilt_deg', 'wheel_radius', 'note'):
            if k in c: v['godot']['seat'][k] = c[k]
        v['godot']['seat']['source'] = c.get('source', 'saddle ray column' if c['class'] == 'bike' else '')
    if vid in BAL:
        v['godot']['balance'] = {'kp': 40.0, 'kd': 8.0, 'max_lean_deg': BAL[vid][0], 'hold_speed_ms': BAL[vid][1], 'hold_gain': 2.0}
json.dump(d, open(P, 'w'), indent=1, ensure_ascii=False)
print('merged', sum(1 for v in d['vehicles'].values() if 'seat' in v['godot']), 'seats')
