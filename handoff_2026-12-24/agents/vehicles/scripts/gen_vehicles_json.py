# Builds out/vehicles.json: per-vehicle driving specs mapped onto Godot VehicleBody3D / VehicleWheel3D parameters,
# calibrated on the game's Logan (main.gd): mass 1100, engine_force 3200, brake 55, steering 0.6 rad -> 0.18 at 25 m/s,
# wheel_rest_length 0.12, suspension_travel 0.18, suspension_stiffness 45, suspension_max_force 9000, damping 2.2/2.8,
# wheel_friction_slip 2.2, wheel_roll_influence 0.03, centre of mass y 0.28.
import json, math, os
ROOT = '/home/claude/agents/vehicles'
src = {s['uid']: s for s in json.load(open(ROOT + '/dl/sources.json'))}
cfg = json.load(open(ROOT + '/cfg/vehicles_cfg.json'))['vehicles']

# id: (fictional name, tier/role, mass kg, top km/h, 0-100 s (None if top < 110), 0-60 s, drive, seats, fuel L, turn radius m, class, sound, extra)
S = {
 # ---------------- services
 'ambulance':        ('إسعاف المدينة — Ambulance', 'service', 3500, 140, 19.0, None, 'RWD', 4, 75, 6.6, 'van', 'diesel_van_2l5', {'siren': 'siren_ambulance', 'lights': 'beacon_blue'}),
 'rescue_van':       ('الحماية المدنية — Rescue van', 'service', 3700, 135, 21.0, None, 'RWD', 4, 75, 6.6, 'van', 'diesel_van_2l5', {'siren': 'siren_civil_protection', 'lights': 'beacon_blue'}),
 'police':           ('شرطة — Patrol sedan', 'service', 1700, 210, 8.5, None, 'RWD', 5, 72, 6.0, 'sedan_big', 'petrol_v8_police', {'siren': 'siren_police', 'lights': 'lightbar_blue'}),
 'fire_truck':       ('الحماية المدنية — Fire engine', 'service', 14000, 100, None, 22.0, 'RWD', 6, 300, 9.5, 'truck', 'diesel_truck_9l', {'siren': 'siren_fire', 'lights': 'beacon_blue'}),
 'army_truck':       ('Army 6x6 cargo truck', 'service', 11000, 90, None, 26.0, 'AWD', 2, 350, 11.0, 'truck_offroad', 'diesel_truck_v8_military', {}),
 'army_jeep':        ('Army light 4x4', 'service', 1650, 115, 32.0, 10.0, 'AWD', 7, 78, 6.3, 'offroad', 'petrol_4cyl_old_4x4', {}),
 'press_van':        ('صحافة — Press minivan', 'service', 1700, 175, 12.5, None, 'FWD', 7, 60, 5.8, 'van_light', 'diesel_4cyl_2l', {}),
 'taxi':             ('طاكسي — Taxi saloon', 'service', 1100, 175, 11.5, None, 'FWD', 5, 70, 5.3, 'sedan', 'petrol_4cyl_1l6', {'roof_sign': True}),
 'bus':              ('حافلات المدينة — City bus', 'service', 12000, 80, None, 20.0, 'RWD', 90, 250, 10.5, 'bus', 'diesel_bus_city', {'seated': 35, 'standing': 55, 'doors': 'not separate'}),
 'garbage_truck':    ('نظافة المدينة — Refuse truck 2-axle', 'service', 16000, 90, None, 28.0, 'RWD', 3, 200, 8.0, 'truck', 'diesel_truck_7l', {'beacon': 'beacon_orange'}),
 'garbage_truck_xl': ('نظافة المدينة — Refuse truck 3-axle', 'service', 24000, 85, None, 34.0, 'RWD', 3, 300, 9.5, 'truck', 'diesel_truck_11l', {'beacon': 'beacon_orange'}),
 'delivery_scooter': ('توصيل — Delivery scooter 125', 'service', 115, 95, None, 7.5, 'RWD', 2, 8, 1.8, 'scooter', 'scooter_125_4t', {'needs': 'two-wheeler balance helper'}),
 'courier_van':      ('توصيل سريع — Courier van', 'service', 2100, 160, 15.0, None, 'RWD', 3, 80, 6.5, 'van', 'diesel_van_2l5', {}),
 'cargo_truck':      ('النور للنقل — Container truck 6x4', 'job_truck', 18000, 90, None, 30.0, 'RWD', 3, 300, 10.0, 'truck', 'diesel_truck_11l', {}),
 'semi_tractor':     ('النور للنقل — Tractor unit 6x4', 'job_truck', 8500, 90, None, 25.0, 'RWD', 2, 600, 7.8, 'truck', 'diesel_truck_v8_semi', {'hitch': 'see integration notes'}),
 'semi_trailer':     ('Semi-trailer (2-axle box)', 'job_truck', 7500, 90, None, None, 'none', 0, 0, 0, 'trailer', '', {'unpowered': True}),
 'tow_truck':        ('إغاثة الطرق — Flatbed tow truck', 'service', 7500, 100, None, 18.0, 'RWD', 3, 150, 8.0, 'truck_light', 'diesel_truck_5l', {'beacon': 'beacon_orange'}),
 'service_pickup':   ('صيانة متنقلة — Mechanic service pickup', 'service', 2800, 150, 16.0, None, 'RWD', 3, 120, 7.0, 'pickup', 'petrol_v8_truck', {'beacon': 'beacon_orange'}),
 'utility_platform': ('كهرباء المدينة — Electrician platform pickup', 'service', 2900, 140, 17.0, None, 'AWD', 2, 80, 6.4, 'pickup', 'diesel_4cyl_2l2', {'beacon': 'beacon_orange'}),
 # ---------------- civilians: slow
 'civ_bukhanka':     ('Atlas Qafila (van)', 'civ_slow', 1850, 105, 30.0, 11.0, 'AWD', 7, 77, 6.3, 'van_old', 'petrol_4cyl_old_4x4', {}),
 'civ_504_break':    ('Nakhla Rihla (estate)', 'civ_slow', 1250, 150, 16.5, None, 'RWD', 7, 56, 5.5, 'sedan_old', 'petrol_4cyl_old', {}),
 'civ_404_pickup':   ('Nakhla Hamal (pick-up)', 'civ_slow', 1250, 125, 24.0, None, 'RWD', 2, 50, 5.6, 'pickup_old', 'diesel_4cyl_old', {}),
 'civ_compact':      ('Rimal Mini (city car)', 'civ_slow', 950, 150, 14.5, None, 'FWD', 4, 35, 4.8, 'small', 'petrol_3cyl_1l0', {}),
 # ---------------- civilians: normal
 'civ_hatchback':    ('Badr Hatch 1.4', 'civ_normal', 1150, 178, 11.8, None, 'FWD', 5, 45, 5.2, 'small', 'petrol_4cyl_1l4', {}),
 'civ_sedan':        ('Badr Saloon 1.6', 'civ_normal', 1250, 185, 11.0, None, 'FWD', 5, 50, 5.4, 'sedan', 'petrol_4cyl_1l6', {}),
 'civ_wagon':        ('Badr Break 1.6', 'civ_normal', 1350, 180, 12.4, None, 'FWD', 5, 55, 5.5, 'sedan', 'diesel_4cyl_1l6', {}),
 'civ_punto':        ('Hilal GT (hot hatch)', 'civ_normal', 1030, 200, 8.2, None, 'FWD', 5, 47, 5.2, 'small_sport', 'petrol_4cyl_turbo', {}),
 'civ_suv':          ('Saqr 4x4 (SUV)', 'civ_normal', 1700, 180, 10.5, None, 'AWD', 5, 62, 5.7, 'suv', 'diesel_4cyl_2l', {}),
 'civ_offroad':      ('Jabal 4x4 (off-roader)', 'civ_normal', 1950, 160, 13.5, None, 'AWD', 5, 75, 5.9, 'offroad', 'diesel_4cyl_2l8', {}),
 'civ_pickup':       ('Saqr Double-Cab (pick-up)', 'civ_normal', 1800, 170, 12.8, None, 'RWD', 5, 75, 6.2, 'pickup', 'diesel_4cyl_2l5', {}),
 'civ_l200':         ('Atlas Pick-up 4x4', 'civ_normal', 1850, 165, 12.0, None, 'AWD', 5, 75, 5.9, 'pickup', 'diesel_4cyl_2l5', {}),
 'civ_evoque':       ('Majd Coupe-SUV (luxury)', 'civ_normal', 1650, 213, 8.0, None, 'AWD', 5, 69, 5.7, 'suv_sport', 'petrol_4cyl_2l_turbo', {}),
 'moto_cb750':       ('Ghazal 750 Classic (motorbike)', 'civ_normal', 220, 200, 5.5, 2.6, 'RWD', 2, 18, 2.8, 'bike', 'moto_i4_classic', {'needs': 'two-wheeler balance helper'}),
 # ---------------- civilians: fast
 'civ_coupe':        ('Najm Coupe 2.0', 'civ_fast', 1300, 230, 6.8, None, 'RWD', 4, 60, 5.4, 'sport', 'petrol_4cyl_2l_turbo', {}),
 'civ_930':          ('Qamar Turbo (classic sports)', 'civ_fast', 1335, 260, 5.2, None, 'RWD', 4, 80, 5.3, 'sport', 'petrol_flat6_turbo', {}),
 'civ_r34':          ('Raad GT (AWD coupe)', 'civ_fast', 1560, 250, 4.9, None, 'AWD', 4, 65, 5.6, 'sport', 'petrol_i6_twinturbo', {}),
 'civ_sport':        ('Falak S (supercar)', 'civ_fast', 1350, 300, 3.6, None, 'RWD', 2, 70, 5.8, 'super', 'petrol_v8_super', {}),
 'moto_z1000':       ('Assifa 1000 (naked bike)', 'civ_fast', 220, 245, 3.0, 1.5, 'RWD', 2, 17, 2.9, 'bike_sport', 'moto_i4_1000', {'needs': 'two-wheeler balance helper'}),
 'moto_nr750':       ('Barq 750R (sport bike)', 'civ_fast', 223, 260, 3.2, 1.6, 'RWD', 2, 18, 3.0, 'bike_sport', 'moto_v4_750', {'needs': 'two-wheeler balance helper'}),
}
# class -> (stiffness, rest_length, travel, damp_c, damp_r, friction_slip, roll_influence, brake_factor, steer_at_speed(min rad, ref m/s), com_y_frac)
K = {
 'small': (45, 0.12, 0.18, 2.2, 2.8, 2.2, 0.03, 1.0, (0.18, 25), 0.17), 'small_sport': (55, 0.11, 0.15, 2.6, 3.2, 2.5, 0.04, 1.1, (0.16, 30), 0.16),
 'sedan': (45, 0.12, 0.18, 2.2, 2.8, 2.2, 0.03, 1.0, (0.18, 25), 0.18), 'sedan_old': (38, 0.13, 0.20, 2.0, 2.5, 2.0, 0.03, 0.9, (0.18, 22), 0.19),
 'sedan_big': (50, 0.12, 0.17, 2.4, 3.0, 2.3, 0.03, 1.1, (0.17, 30), 0.18),
 'suv': (40, 0.14, 0.20, 2.2, 2.8, 2.1, 0.025, 1.0, (0.17, 25), 0.22), 'suv_sport': (50, 0.13, 0.18, 2.5, 3.1, 2.3, 0.03, 1.1, (0.16, 30), 0.21),
 'offroad': (32, 0.18, 0.26, 1.9, 2.4, 2.0, 0.02, 0.95, (0.18, 20), 0.24), 'pickup': (38, 0.16, 0.22, 2.0, 2.6, 2.0, 0.025, 0.95, (0.17, 22), 0.23),
 'pickup_old': (34, 0.15, 0.22, 1.8, 2.3, 1.9, 0.025, 0.85, (0.18, 20), 0.22),
 'van': (40, 0.15, 0.20, 2.2, 2.8, 2.0, 0.02, 0.95, (0.16, 22), 0.25), 'van_light': (42, 0.13, 0.19, 2.2, 2.8, 2.1, 0.025, 1.0, (0.17, 24), 0.22),
 'van_old': (32, 0.17, 0.24, 1.8, 2.3, 1.9, 0.02, 0.85, (0.18, 18), 0.25),
 'sport': (62, 0.10, 0.13, 3.0, 3.6, 2.7, 0.05, 1.25, (0.14, 35), 0.15), 'super': (75, 0.09, 0.11, 3.3, 3.9, 3.0, 0.06, 1.35, (0.12, 40), 0.13),
 'truck': (42, 0.20, 0.22, 2.4, 3.0, 1.8, 0.015, 0.9, (0.15, 18), 0.30), 'truck_offroad': (34, 0.22, 0.28, 2.2, 2.8, 1.9, 0.015, 0.85, (0.15, 16), 0.32),
 'truck_light': (42, 0.18, 0.20, 2.3, 2.9, 1.9, 0.02, 0.9, (0.15, 20), 0.28), 'bus': (36, 0.20, 0.20, 2.4, 3.0, 1.7, 0.01, 0.9, (0.14, 16), 0.28),
 'trailer': (42, 0.20, 0.22, 2.4, 3.0, 1.8, 0.015, 0.9, (0.0, 1), 0.35),
 'scooter': (40, 0.10, 0.10, 2.2, 2.8, 3.4, 0.0, 1.0, (0.12, 15), 0.30), 'bike': (50, 0.10, 0.12, 2.6, 3.2, 2.5, 0.0, 1.1, (0.08, 25), 0.33),
 'bike_sport': (60, 0.09, 0.11, 3.0, 3.6, 2.8, 0.0, 1.2, (0.06, 35), 0.33),
}
LOGAN = dict(mass=1100, engine_force=3200, brake=55, max_force=9000)
TCAL = 0.76  # Logan: real 0-100 ~12.5 s -> 1100*27.78/(0.76*12.5) = 3216 ~ the hand-tuned 3200

out = {'_doc': {
  'coords': 'Godot local space of the GLB: +Z = forward (VehicleBody3D forward, same as car_logan.glb), +X = left/driver side, +Y = up, origin on the ground at the bounding-box centre.',
  'engine_force': 'VehicleBody3D.engine_force at full throttle. Godot applies it at EVERY traction wheel (so total thrust = engine_force x traction_wheels). Value calibrated in Godot 4.8 headless (see sim_check) together with linear_damp.',
  'linear_damp': 'set vb.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE and vb.linear_damp = this value. Godot damping acts as drag (a = F/m - c*v); the project default (0.1, combine) is too strong for slow heavy vehicles to reach their top speed.',
  'top_speed_kmh': 'main.gd has no speed limiter: fade engine_force to 0 between 0.9 and 1.0 x top speed (drag is not simulated).',
  'brake': 'full brake value (Logan 55) scaled by mass and class; engine_brake = 0.11 * brake (Logan 6).',
  'reverse_force': '0.62 * engine_force (Logan 2000/3200), reverse top speed 25 km/h suggested.',
  'steering': 'steer_max_rad from the real turning radius: asin(wheelbase / radius); at speed lerp to steer_min_rad by steer_speed_ref_ms (Logan 0.6 -> 0.18 at 25 m/s).',
  'suspension_max_force': 'per wheel, 9000 * mass/1100 * 4/wheel_count (Godot multiplies suspension force by chassis mass, so stiffness/damping stay per class).',
  'seat_hpoint / door_hinge': 'ESTIMATES (Seat_Driver / DoorHinge_FL empties in each GLB). The Logan SEAT/DOOR constants are rig-specific: calibrate once with the --carside hook, then apply the same offset.',
  'tiers': 'civ_slow / civ_normal / civ_fast for civilians; service / job_truck for jobs.',
}, 'vehicles': {}}
for vid, (name, tier, mass, top, t100, t60, drive, seats, fuel, turn_r, cls, sound, extra) in S.items():
    st = json.load(open(f'{ROOT}/out/{vid}.stats.json'))
    k = K[cls]
    wheels = st.get('wheels', {})
    wz = [w['pos_godot'][2] for w in wheels.values()]
    wheelbase = (max(wz) - min(wz)) if len(wz) >= 2 else 0.0
    if t100: vref, t = 27.78, t100
    elif t60: vref, t = 16.67, t60
    else: vref, t = None, None
    nw = max(1, len(wheels))
    n_trac = sum(1 for n in wheels if (drive == 'AWD') or (drive == 'FWD' and n.startswith('Wheel_F')) or (drive == 'RWD' and n.startswith('Wheel_R')))
    # Godot applies VehicleBody3D.engine_force at EVERY traction wheel and RigidBody linear damping acts as drag (a = F/m - c*v).
    # Terminal speed is set to 1.25 x top speed (the limiter caps at top speed); c then follows from the 0-100 / 0-60 time.
    if t:
        vterm = 1.25 * top / 3.6
        c = -math.log(1 - vref / vterm) / t
        ef = round(c * mass * vterm / max(1, n_trac))
    else:
        c, ef = 0.1, 0
    steer = round(min(0.75, max(0.3, math.asin(min(0.99, wheelbase / turn_r)))) if turn_r and wheelbase else 0.0, 3)
    brake = round(LOGAN['brake'] * (mass / LOGAN['mass']) ** 0.85 * k[7], 1)
    H = st['dims_m']['height']; W = st['dims_m']['width_x']; L = st['dims_m']['length']
    wl = []
    for n, w in sorted(wheels.items()):
        front = n.startswith('Wheel_F')
        steer_w = front
        trac = (drive == 'AWD') or (drive == 'FWD' and front) or (drive == 'RWD' and not front)
        wl.append({'node': n, 'pos': w['pos_godot'], 'radius': w['radius'], 'steering': steer_w, 'traction': trac})
    bike = cls in ('scooter', 'bike', 'bike_sport')
    lo, hi = (0.12, 0.75) if not cls.startswith('truck') and cls not in ('bus', 'trailer') else (0.18, 0.97)
    e = {
      'name': name, 'tier': tier, 'glb': f'{vid}.glb',
      'mass_kg': mass, 'top_speed_kmh': top, 'accel_0_100_s': t100, 'accel_0_60_s': t60, 'drive': drive,
      'seats': seats, 'fuel_tank_l': fuel, 'sound_profile': sound, **({'extra': extra} if extra else {}),
      'godot': {
        'mass': mass, 'engine_force': ef, 'traction_wheels': n_trac,
        'linear_damp': round(c, 4), 'linear_damp_mode': 'REPLACE', 'reverse_force': round(0.62 * ef), 'brake': brake, 'engine_brake': round(0.11 * brake, 1),
        'steer_max_rad': steer, 'steer_min_rad': k[8][0] if steer else 0.0, 'steer_speed_ref_ms': k[8][1], 'turn_radius_m': turn_r,
        'center_of_mass': [0.0, round(k[9] * H + (0.05 if not bike else 0.0), 3), 0.0],
        'collision_box': {'size': [round(0.88 * W, 2), round((hi - lo) * H, 2), round(0.97 * L, 2)], 'centre': [0.0, round((lo + hi) / 2 * H, 2), 0.0]},
        'wheel': {'rest_length': k[1], 'suspension_travel': k[2], 'suspension_stiffness': k[0],
                  'suspension_max_force': round(LOGAN['max_force'] * mass / LOGAN['mass'] * 4 / nw),
                  'damping_compression': k[3], 'damping_relaxation': k[4], 'friction_slip': k[5], 'roll_influence': k[6]},
        'wheels': wl,
      },
      'dims_m': st['dims_m'], 'wheelbase_m': round(wheelbase, 3),
      'markers': st.get('markers_godot', {}),
    }
    c = cfg[vid]; s = src.get(c['src'], {})
    e['source'] = {'title': s.get('name'), 'author': s.get('author'), 'author_display': s.get('display'), 'licence': 'CC BY 4.0' if s.get('license_live') == 'CC Attribution' else s.get('license_live'),
                   'url': s.get('url'), 'sketchfab_uid': c['src'], 'obtained_from': 'Objaverse mirror (huggingface.co/datasets/allenai/objaverse) ' + s.get('mirror_path', '')}
    out['vehicles'][vid] = e
# keep calibrated forces from a previous calibrate.py run when the inputs did not change
try:
    old = json.load(open(ROOT + '/out/vehicles.json'))['vehicles']
except Exception: old = {}
for vid, e in out['vehicles'].items():
    o = old.get(vid)
    if o and o.get('calibration_key') == [e['mass_kg'], e['accel_0_100_s'], e['accel_0_60_s'], e['top_speed_kmh'], e['godot']['linear_damp']] and 'sim_check' in o:
        for k in ('engine_force', 'reverse_force', 'brake', 'engine_brake', 'seat', 'balance'):
            if k in o['godot']: e['godot'][k] = o['godot'][k]
        e['sim_check'] = o['sim_check']
    e['calibration_key'] = [e['mass_kg'], e['accel_0_100_s'], e['accel_0_60_s'], e['top_speed_kmh'], e['godot']['linear_damp']]
# sanity: no two identical spec tuples
sig = {}
for vid, e in out['vehicles'].items():
    g = (e['top_speed_kmh'], e['accel_0_100_s'], e['accel_0_60_s'], e['mass_kg'], e['godot']['steer_max_rad'])
    assert g not in sig, (vid, sig.get(g)); sig[g] = vid
json.dump(out, open(ROOT + '/out/vehicles.json', 'w'), indent=1, ensure_ascii=False)
for vid, e in out['vehicles'].items():
    g = e['godot']; print(f"{vid:18} {e['tier']:10} m={e['mass_kg']:6} top={e['top_speed_kmh']:4} ef={g['engine_force']:6} brake={g['brake']:6} steer={g['steer_max_rad']:.3f} wb={e['wheelbase_m']}")
