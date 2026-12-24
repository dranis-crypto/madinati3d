# Calibrates engine_force in out/vehicles.json against Godot 4.8 VehicleBody3D (headless, fixed 60 Hz) so the simulated
# 0-100 (or 0-60) time matches the real figure; writes the measured times into each entry ('sim_check').
import json, subprocess, re
R = '/home/claude/agents/vehicles'; P = R + '/out/vehicles.json'
GODOT = '/home/claude/godot/Godot_v4.8-stable_linux.x86_64'
def run(ids=()):
    out = subprocess.run(['nice', '-n', '10', GODOT, '--headless', '--fixed-fps', '60', '--path', R + '/godot_test', '--', *ids],
                         capture_output=True, text=True, timeout=1200).stdout
    return json.loads(re.search(r'RESULTS (\{.*\})', out).group(1))
todo = None
for it in range(8):
    d = json.load(open(P)); V = d['vehicles']
    res = run(todo or ())
    todo = []
    for k, r in res.items():
        g = V[k]['godot']; tgt = r['target']; tm = r['t_ref']
        ok = tm > 0 and abs(tm - tgt) / tgt < 0.05
        V[k]['sim_check'] = {'measured_s': tm, 'target_s': tgt, 'ref_kmh': r['ref'], 'vmax_kmh': r['vmax'], 'upright': r['upright'], 'wheels_found': r['wheels'], 'front_is_plus_z': r['front_pos_z']}
        if not ok:
            import math
            c = g['linear_damp']; vr = r['ref'] / 3.6
            f = 1.5 if tm <= 0 else (1 - math.exp(-c * tm)) / (1 - math.exp(-c * tgt))   # F_target / F_effective (a = F/m - c v)
            g['engine_force'] = round(g['engine_force'] * f); g['reverse_force'] = round(0.62 * g['engine_force']); todo.append(k)
    json.dump(d, open(P, 'w'), indent=1, ensure_ascii=False)
    print('iter', it, 'pending', todo)
    if not todo: break
