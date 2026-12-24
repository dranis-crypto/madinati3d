# Calibrate per-vehicle SEAT / DOOR / PEDAL / steering-wheel values relative to the Logan constants in main.gd.
# Method: a vertical ray column at the driver position returns every surface (roof outer/inner, seat cushion, floor);
# the Logan is measured the same way at its SEAT, giving the rig-root -> cushion offset that is applied to every vehicle.
# Output: cfg/seat_calib.json (Godot vehicle-local coordinates) + X-ray side renders with a mannequin for checking.
import bpy, sys, json, math, os
from mathutils import Vector
R = '/home/claude/agents/vehicles'
VJ = json.load(open(R + '/out/vehicles.json'))['vehicles']
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
LOGAN_SEAT = Vector((0.37, -0.03, -0.12)); LOGAN_DOOR = Vector((1.08, 0.0, -0.12)); PEDAL = Vector((0.0, 0.40, 0.62))
LOGAN_WHEEL = Vector((0.37, 0.98, 0.33))     # rig hands.wheel_centre (car-local)

# fore-aft layout of the driver seat relative to the front axle (metres behind it, Godot -Z) or to the front face
LAYOUT = {
 'ambulance': ('axle', 0.62), 'rescue_van': ('axle', 0.62), 'courier_van': ('axle', 1.05), 'civ_bukhanka': ('axle', 0.05),
 'fire_truck': ('axle', 0.10), 'army_truck': ('axle', -0.05), 'garbage_truck': ('axle', 0.05), 'garbage_truck_xl': ('axle', 0.05),
 'cargo_truck': ('axle', 0.05), 'semi_tractor': ('axle', 0.05), 'tow_truck': ('axle', 0.05), 'bus': ('front', 1.15),
 'delivery_scooter': ('bike', 0.0), 'moto_cb750': ('bike', 0.0), 'moto_z1000': ('bike', 0.0), 'moto_nr750': ('bike', 0.0),
}
CLASS = {k: ('bike' if LAYOUT.get(k, ('car',))[0] == 'bike' else 'bus' if k == 'bus' else
             'truck' if k in ('fire_truck', 'army_truck', 'garbage_truck', 'garbage_truck_xl', 'cargo_truck', 'semi_tractor', 'tow_truck') else
             'van' if k in ('ambulance', 'rescue_van', 'courier_van', 'civ_bukhanka') else 'car') for k in VJ}

def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
    return bpy.context.evaluated_depsgraph_get()

def g2b(v): return Vector((v.x, -v.z, v.y))      # Godot (x, y_up, z_fwd) -> Blender (x, y, z_up)
def b2g(v): return Vector((v.x, v.z, -v.y))

def column(dg, gx, gz, top=6.0):
    """all surface heights (Godot y) along a vertical ray at (gx, gz), top -> bottom"""
    sc = bpy.context.scene; hits = []; o = g2b(Vector((gx, top, gz))); d = Vector((0, 0, -1))
    for _ in range(40):
        h, loc, n, fi, ob, _m = sc.ray_cast(dg, o, d)
        if not h: break
        if not ob.name.startswith('Wheel'): hits.append(round(loc.z, 3))
        o = loc + d * 0.004
    return hits

def side_x(dg, gy, gz, w):
    """outer body half-width at (height gy, z gz): ray from outside towards the centre on the +X side"""
    sc = bpy.context.scene
    h, loc, *_ = sc.ray_cast(dg, g2b(Vector((w + 2, gy, gz))), Vector((-1, 0, 0)))
    return loc.x if h else None

def cushion_from(hits, ground_min=0.25):
    """roof = first hit; cushion = first hit at least 0.72 m under the inner roof, above ground_min"""
    if not hits: return None, None
    roof_in = hits[1] if len(hits) > 1 and hits[0] - hits[1] < 0.12 else hits[0]
    for z in hits:
        if z < roof_in - 0.72 and z > ground_min: return z, roof_in
    return None, roof_in

out = {}
# ---- Logan reference
dg = load(R + '/ref/car_logan.glb')
hits = column(dg, LOGAN_SEAT.x, LOGAN_SEAT.z)
lc, lroof = cushion_from(hits)
lside = side_x(dg, 0.8, LOGAN_SEAT.z, 1.0)
ROOT_TO_CUSHION = LOGAN_SEAT.y - lc
LOGAN_CUSHION_ABOVE_FLOOR = lc - min(z for z in hits if 0.2 < z < lc)            # rig root sits this far relative to the cushion surface
DOOR_OUT = LOGAN_DOOR.x - lside                # door spot: this far outside the body side
XRATIO = LOGAN_SEAT.x / lside
WHEEL_OFF = LOGAN_WHEEL - LOGAN_SEAT
out['_logan'] = {'column_hits': hits, 'cushion_y': lc, 'roof_inner_y': lroof, 'side_x': round(lside, 3),
                 'root_to_cushion': round(ROOT_TO_CUSHION, 3), 'door_out': round(DOOR_OUT, 3), 'x_ratio': round(XRATIO, 3),
                 'wheel_minus_seat': [round(x, 3) for x in WHEEL_OFF]}
print('LOGAN', out['_logan'])

for vid, spec in VJ.items():
    if only and vid not in only: continue
    if vid == 'semi_trailer': continue
    dg = load(f'{R}/out/{vid}.glb')
    st = json.load(open(f'{R}/out/{vid}.stats.json'))
    W = st['dims_m']['width_x']; L = st['dims_m']['length']; H = st['dims_m']['height']
    fw = [w['pos_godot'] for n, w in st['wheels'].items() if n.startswith('Wheel_F')]
    fz = sum(p[2] for p in fw) / len(fw); wb = spec['wheelbase_m']
    lay = LAYOUT.get(vid, ('car', 0)); cls = CLASS[vid]
    rec = {'class': cls}
    if cls == 'bike':
        # saddle: highest surface between the wheels, slightly behind the middle; rider straddles it (no door)
        # saddle = the dip between tank and tail: lowest top surface in the rear half of the wheelbase
        best = None
        for dz in [x * 0.04 for x in range(-12, 2)]:
            zz = (fz + (fz - wb)) / 2 + dz; hs = column(dg, 0.0, zz)
            if not hs or hs[0] < 0.55: continue
            if vid == 'delivery_scooter':                     # scooter: flat saddle = highest top surface over the rear half
                if -0.40 <= dz <= 0.0 and (best is None or hs[0] > best[0]): best = (hs[0], zz)
            elif best is None or hs[0] < best[0]: best = (hs[0], zz)
        rec.update({'seat': [0.0, round(best[0] + ROOT_TO_CUSHION, 3), round(best[1], 3)], 'saddle_y': best[0],
                    'door': [0.62, 0.0, round(best[1], 3)], 'pedal': [0.0, 0.28, 0.35], 'wheel_centre': None,
                    'note': 'straddle seat; main.gd sit_in/out + door sequence does not fit a bike: needs a mount/dismount clip'})
        out[vid] = rec; print(vid, rec); continue
    if lay[0] == 'front': sz = L / 2 - lay[1]
    elif lay[0] == 'axle': sz = fz - lay[1]
    else: sz = fz - (fz - LOGAN_SEAT.z if False else 1.466) * max(0.88, min(1.08, wb / 2.638))
    halfw = side_x(dg, min(1.0, H * 0.5), sz, W) or W / 2
    sx = XRATIO * halfw if cls == 'car' else min(halfw - 0.45, XRATIO * halfw * 1.15)
    hits = column(dg, sx, sz)
    floor_guess = {'car': 0.30, 'van': 0.55, 'truck': 1.05, 'bus': 0.55}[cls]
    c0, roof = cushion_from(hits, ground_min=0.2)
    roof = roof if roof is not None else H
    LOGAN_HEADROOM = lroof - lc                 # cushion -> inner roof in the Logan (0.733 m)
    if cls == 'car':
        c = min(0.95, max(0.25, roof - LOGAN_HEADROOM)); src = 'inner roof - Logan headroom (max 0.95)'
    elif cls == 'van':
        cand = [z for z in hits if roof - 1.05 <= z <= roof - 0.75]
        c, src = (cand[0], 'seat surface in the ray column') if cand else (roof - 0.90, 'inner roof - 0.90 m (van headroom)')
    elif cls == 'truck':
        cand = [z for z in hits if 1.1 <= z <= 1.8]
        c, src = (min(cand, key=lambda z: abs(z - 1.5)), 'seat surface in the ray column') if cand else (1.60, 'typical cab-over cushion height (hollow cab)')
    else:
        c, src = 0.95, 'typical low-floor bus driver cushion'
    seat = Vector((sx, c + ROOT_TO_CUSHION, sz))
    # door spot at least as far outside the collision box as the Logan's (1.08 - 0.83 = 0.25 m)
    box_half = 0.44 * W
    door = Vector((max(halfw + DOOR_OUT, box_half + 0.25), 0.0, sz))
    wheel = seat + WHEEL_OFF if cls in ('car', 'van') else seat + Vector((0, 0.95, 0.42))
    tilt = 24.0 if cls == 'car' else 35.0 if cls == 'van' else 50.0
    radius = 0.185 if cls == 'car' else 0.21 if cls == 'van' else 0.24
    rec.update({'seat': [round(v, 3) for v in seat], 'door': [round(v, 3) for v in door], 'pedal': [0.0, 0.40, 0.62] if cls == 'car' else [0.0, 0.30, 0.52],
                'wheel_centre': [round(v, 3) for v in wheel], 'wheel_tilt_deg': tilt, 'wheel_radius': radius,
                'cushion_y': round(c, 3), 'roof_inner_y': roof, 'body_halfwidth': round(halfw, 3), 'source': src, 'column_hits': hits[:8]})
    if cls in ('truck', 'bus') or c > 0.9:
        rec['note'] = 'high cab: the Logan sit_in lerp lifts the rider from the ground to the seat; a climb-in clip would look better'
    out[vid] = rec; print(vid, {k: rec[k] for k in ('seat', 'door', 'cushion_y', 'source')})
prev = {}
p = R + '/cfg/seat_calib.json'
if only and os.path.exists(p): prev = json.load(open(p))
prev.update(out)
json.dump(prev, open(p, 'w'), indent=1)
