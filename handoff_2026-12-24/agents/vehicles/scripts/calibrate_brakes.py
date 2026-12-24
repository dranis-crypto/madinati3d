# calibrates godot.brake in out/vehicles.json so a full stop from min(80, 0.85 top) km/h gives the class deceleration (kit_test.gd)
import json, subprocess, re, shutil
R = '/home/claude/agents/vehicles'; P = R + '/out/vehicles.json'
GODOT = '/home/claude/godot/Godot_v4.8-stable_linux.x86_64'
TG = {'sport': 1.0, 'super': 1.0, 'small_sport': 0.9, 'sedan': 0.85, 'sedan_big': 0.85, 'small': 0.85, 'suv': 0.8, 'suv_sport': 0.9, 'offroad': 0.75,
      'pickup': 0.8, 'pickup_old': 0.65, 'sedan_old': 0.7, 'van': 0.75, 'van_light': 0.8, 'van_old': 0.65, 'truck': 0.55, 'truck_light': 0.6,
      'truck_offroad': 0.5, 'bus': 0.5, 'scooter': 0.7, 'bike': 0.85, 'bike_sport': 0.95}
import importlib.util, sys
spec_ = importlib.util.spec_from_file_location('g', R + '/scripts/gen_vehicles_json.py')
src = open(R + '/scripts/gen_vehicles_json.py').read()
S = eval(src[src.index('S = {') + 4: src.index('\n}\n', src.index('S = {')) + 2])
cls = {k: v[10] for k, v in S.items()}
todo = None
for it in range(6):
    shutil.copy(P, R + '/godot_test/vehicles/vehicles.json')
    out = subprocess.run(['nice', '-n', '10', GODOT, '--headless', '--fixed-fps', '60', '--path', R + '/godot_test', 'res://kit_test.tscn', '--', *(todo or [])],
                         capture_output=True, text=True, timeout=3000).stdout
    res = json.loads(re.search(r'KIT (\{.*\})', out).group(1))
    d = json.load(open(P)); V = d['vehicles']; todo = []
    for k, r in res.items():
        tg = TG[cls[k]]; dg = r.get('decel_g', 0)
        V[k]['sim_check'].update({'kit_0_ref_s': r['t_ref'], 'kit_vmax_kmh': r['vmax'], 'brake_from_kmh': r.get('v0_kmh'), 'brake_m': r['brake_m'],
                                  'decel_g': dg, 'decel_target_g': tg, 'reverse_kmh': r['rev_kmh'], 'min_up': round(r['min_up'], 3),
                                  'upright_end': r.get('upright_end'), **({'bike_max_lean_deg': r['max_lean_deg'], 'bike_lean_err_deg': r['lean_err_deg']} if r['bike'] else {})})
        if dg <= 0 or abs(dg - tg) / tg > 0.05:
            f = 1.5 if dg <= 0 else (tg / dg) ** 1.2
            V[k]['godot']['brake'] = round(V[k]['godot']['brake'] * f, 1); V[k]['godot']['engine_brake'] = round(0.11 * V[k]['godot']['brake'], 1); todo.append(k)
    json.dump(d, open(P, 'w'), indent=1, ensure_ascii=False)
    print('iter', it, 'pending', todo, flush=True)
    if not todo: break
shutil.copy(P, R + '/godot_test/vehicles/vehicles.json')
