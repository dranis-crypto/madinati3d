# Madinati3D vehicle normaliser (Blender bpy module, run with: python3 -I normalize.py -- <cfg.json> <vehicle_id> [probe])
# Output convention = the game's car_logan.glb: Blender front = -Y (Godot +Z, VehicleBody3D forward), driver/left side = +X,
# metres, origin at ground centre of the bounding box, wheels Wheel_FL/FR/RL/RR (+RL2/RR2 for extra axles; Wheel_F/R for bikes)
# with their origin at the wheel centre and identity rotation, glass in its own node, Door_FL hinge marker, Seat_Driver marker.
import bpy, bmesh, sys, json, math, os, re, mathutils
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index('--') + 1:]
CFG = json.load(open(A[0]))
VID = A[1]
PROBE = len(A) > 2 and A[2] == 'probe'
C = CFG['vehicles'][VID]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(A[0])))
OUT = os.path.join(ROOT, 'out')
GLASS_RE = re.compile(C.get('glass_re', r'glass|glas|window|windscreen|okno|vidrio|steklo|windowmask|vitre'), re.I)
stats = {'id': VID, 'warnings': []}

def log(*a): print('[norm]', VID, *a, flush=True)
def tris_of(o): return sum(len(p.vertices) - 2 for p in o.data.polygons) if o.type == 'MESH' else 0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'dl', 'glb', C['src'] + '.glb'))

# ---------------------------------------------------------------- 1. keep only the wanted sub-model
def ancestors(o):
    while o: yield o; o = o.parent
keep = C.get('keep')
drop = re.compile(C['drop'], re.I) if C.get('drop') else None
meshes = []
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    names = [a.name for a in ancestors(o)]
    if keep and not any(any(n == k or n.startswith(k) for k in keep) for n in names):
        continue
    mats = ' '.join(m.name for m in o.data.materials if m)
    if drop and (drop.search(o.name) or drop.search(mats)):
        continue
    meshes.append(o)
if C.get('keep_near'):
    # pack files: wheels are loose objects next to the body -> take every mesh whose centre lies in the body's XY footprint
    def wbb(o):
        v = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return Vector([min(p[i] for p in v) for i in range(3)]), Vector([max(p[i] for p in v) for i in range(3)])
    fa = Vector([min(wbb(o)[0][i] for o in meshes) for i in range(3)]); fb = Vector([max(wbb(o)[1][i] for o in meshes) for i in range(3)])
    g = C['keep_near']
    for o in bpy.data.objects:
        if o.type != 'MESH' or o in meshes: continue
        a, b = wbb(o); c = (a + b) / 2
        if fa.x - g <= c.x <= fb.x + g and fa.y - g <= c.y <= fb.y + g and b.z < fb.z + 0.5:
            mats = ' '.join(m.name for m in o.data.materials if m)
            if drop and (drop.search(o.name) or drop.search(mats)): continue
            meshes.append(o)
for o in list(bpy.data.objects):
    if o not in meshes: bpy.data.objects.remove(o, do_unlink=True)
# bake world transforms into the meshes (single-user data first: instanced wheels share data)
for o in meshes:
    if o.data.users > 1: o.data = o.data.copy()
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for m in o.modifiers: o.modifiers.remove(m)

# drop faces by material regex (e.g. a diorama base sharing a mesh with the vehicle)
if C.get('drop_mat_faces'):
    rx = re.compile(C['drop_mat_faces'], re.I)
    for o in meshes:
        bad = {i for i, m in enumerate(o.data.materials) if m and rx.search(m.name)}
        if not bad: continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context='FACES')
        bm.to_mesh(o.data); bm.free()

# ---------------------------------------------------------------- 2. orientation and scale
R = Matrix.Rotation(math.radians(C.get('rot_x', 0)), 4, 'X')
for o in meshes: o.data.transform(R)
if C.get('auto_align'):
    # PCA of the footprint (Body-like meshes only: optional regex) -> long axis onto Y
    src = [o for o in meshes if re.search(C.get('align_re', '.'), o.name, re.I)] or meshes
    pts = [v.co for o in src for v in o.data.vertices]
    n = len(pts); mxx = sum(p.x for p in pts) / n; myy = sum(p.y for p in pts) / n
    sxx = sum((p.x - mxx) ** 2 for p in pts) / n; syy = sum((p.y - myy) ** 2 for p in pts) / n; sxy = sum((p.x - mxx) * (p.y - myy) for p in pts) / n
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)          # angle of the major axis from +X
    rot = math.pi / 2 - ang
    q = round(rot / (math.pi / 2)) * (math.pi / 2)
    if abs(rot - q) < math.radians(2.5): rot = q            # already axis-aligned models: do not tilt them by PCA noise
    Rz = Matrix.Rotation(rot, 4, 'Z')      # major axis -> +Y
    for o in meshes: o.data.transform(Rz)
R = Matrix.Rotation(math.radians(C.get('rot_z', 0)), 4, 'Z')
for o in meshes: o.data.transform(R)
def bbox(objs):
    vs = [v.co for o in objs for v in o.data.vertices]
    return Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)])
mn, mx = bbox(meshes)
s = C['length'] / (mx.y - mn.y) if 'length' in C else C.get('scale', 1.0)
S = Matrix.Scale(s, 4)
for o in meshes: o.data.transform(S)
mn, mx = bbox(meshes)
Tc = Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))   # centre XY, ground at z=0
for o in meshes: o.data.transform(Tc)
# optional crop of stray geometry by island bbox (ground planes, signs): islands whose centre is outside keep_box (metres, after scale)
mn, mx = bbox(meshes)
log('dims after scale', [round(x, 3) for x in (mx - mn)], 'scale', round(s, 5))

# ---------------------------------------------------------------- 3. one Body mesh, then split islands
for o in meshes:
    a = o.data.attributes.new('isglass', 'INT', 'FACE')
    if GLASS_RE.search(o.name):
        for k in range(len(o.data.polygons)): a.data[k].value = 1
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
body = bpy.context.view_layer.objects.active; body.name = 'Body'
bpy.ops.object.select_all(action='DESELECT')
me = body.data
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
# remove loose verts/edges and merge exact duplicates so islands are real islands
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
# islands via union-find on faces sharing verts
parent = list(range(len(bm.verts)))
def find(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
# glTF import splits vertices at UV/normal seams: weld logically (same position, 0.5 mm grid) without touching the mesh
pos = {}
for v in (bm.verts if C.get('weld', True) else []):
    k = (round(v.co.x * 2000), round(v.co.y * 2000), round(v.co.z * 2000))
    if k in pos:
        a, b = find(v.index), find(pos[k])
        if a != b: parent[a] = b
    else: pos[k] = v.index
for f in bm.faces:
    r0 = find(f.verts[0].index)
    for v in f.verts[1:]:
        r = find(v.index)
        if r != r0: parent[r] = r0
isl = {}
for f in bm.faces: isl.setdefault(find(f.verts[0].index), []).append(f.index)
islands = []
for k, fl in isl.items():
    vs = {v.index for fi in fl for v in bm.faces[fi].verts}
    co = [bm.verts[i].co for i in vs]
    a = Vector([min(c[i] for c in co) for i in range(3)]); b = Vector([max(c[i] for c in co) for i in range(3)])
    islands.append({'faces': fl, 'min': a, 'max': b, 'c': (a + b) / 2, 'd': b - a})
zmin = min(i['min'].z for i in islands)
mn, mx = bbox([body])
width = mx.x - mn.x
log('islands', len(islands))

# ---------------------------------------------------------------- 4. wheel detection
kind = C.get('kind', 'car')
r_lo, r_hi = C.get('wheel_r', [0.2, 0.75])
tires = []
if os.environ.get('WDEBUG'):
    for i in sorted(islands, key=lambda i: -i['d'].z)[:400]:
        if i['min'].z - zmin < 0.1: print('ISL', [round(x, 3) for x in i['d']], [round(x, 3) for x in i['c']], len(i['faces']))
for i in islands:
    d = i['d']; r = d.z / 2
    if not (r_lo <= r <= r_hi): continue
    if abs(d.y - d.z) > 0.12 * d.z: continue
    if i['min'].z - zmin > max(0.04, 0.12 * r): continue
    if d.x > C.get('tire_wmax', 1.7) * r: continue
    if kind != 'bike' and abs(i['c'].x) < 0.15 * width: continue
    tires.append(i)
# group into wheels: same side, same axle (dual tyres merge)
wheels = []
for t in sorted(tires, key=lambda t: -t['d'].z):
    for w in wheels:
        if abs(w['c'].y - t['c'].y) < 0.5 * w['r'] and (kind == 'bike' or (w['c'].x > 0) == (t['c'].x > 0)):
            w['isl'].append(t); break
    else:
        wheels.append({'c': t['c'].copy(), 'r': t['d'].z / 2, 'isl': [t]})
for w in wheels:
    a = Vector([min(t['min'][k] for t in w['isl']) for k in range(3)]); b = Vector([max(t['max'][k] for t in w['isl']) for k in range(3)])
    w['min'], w['max'] = a, b; w['c'] = (a + b) / 2; w['r'] = (b.z - a.z) / 2
# attach hubs/rims/bolts/brakes contained in a wheel's cylinder
used = {id(t) for w in wheels for t in w['isl']}
for i in islands:
    if id(i) in used: continue
    for w in wheels:
        r = w['r']; m = 0.04 * r
        if (i['min'].y >= w['min'].y - m and i['max'].y <= w['max'].y + m and i['min'].z >= w['min'].z - m and i['max'].z <= w['max'].z + m
                and abs(i['c'].x - w['c'].x) < max(0.6 * r, (w['max'].x - w['min'].x)) and i['d'].x < 1.2 * r):
            w['isl'].append(i); used.add(id(i)); break
# name them
axles = []
for y in sorted(w['c'].y for w in wheels):
    if not axles or y - axles[-1][-1] > 0.6 * min(w['r'] for w in wheels): axles.append([y])
    else: axles[-1].append(y)
axles = [sum(a) / len(a) for a in axles]
def axle_index(y):
    return min(range(len(axles)), key=lambda k: abs(axles[k] - y))
names = {}
front_axles = C.get('front_axles', 1)
for w in wheels:
    k = axle_index(w['c'].y)
    if kind == 'bike':
        n = 'Wheel_F' if k == 0 else 'Wheel_R'
    else:
        side = 'L' if w['c'].x > 0 else 'R'
        if k < front_axles: n = 'Wheel_F' + side + ('' if k == 0 else str(k + 1))
        else: n = 'Wheel_R' + side + ('' if k == front_axles else str(k - front_axles + 1))
    if n in names: n = n + '_' + str(len(names))
    w['name'] = n; names[n] = w
log('wheels', {n: (round(w['c'].x, 2), round(w['c'].y, 2), round(w['r'], 3), len(w['isl'])) for n, w in names.items()})
stats['wheels'] = {n: {'pos_godot': [round(w['c'].x, 3), round(w['c'].z - zmin, 3), round(-w['c'].y, 3)], 'radius': round(w['r'], 3)} for n, w in names.items()}
expect = C.get('expect_wheels')
if expect and len(names) != expect: stats['warnings'].append(f'expected {expect} wheels, found {len(names)}')

if PROBE:
    bm.free()
    json.dump({'wheels': stats['wheels'], 'dims': [round(x, 3) for x in (mx - mn)], 'islands': len(islands)}, sys.stdout); print()
    sys.exit(0)

# ---------------------------------------------------------------- 5. split: wheels, glass, named parts
face_owner = {}
for w in wheels:
    for i in w['isl']:
        for fi in i['faces']: face_owner[fi] = w['name']
glass_mats = {k for k, m in enumerate(me.materials) if m and GLASS_RE.search(m.name)}
gl = me.attributes.get('isglass')
gflag = [gl.data[k].value for k in range(len(me.polygons))] if gl else [0] * len(me.polygons)
for f in bm.faces:
    if f.index not in face_owner and (f.material_index in glass_mats or gflag[f.index]): face_owner[f.index] = 'Glass'
# region parts: {"Door_FL": {"box": [xmin,xmax,ymin,ymax,zmin,zmax]}} in final metres (before re-centering, Blender axes)
for pname, p in C.get('parts', {}).items():
    if 'box' not in p: continue
    b = p['box']
    for i in islands:
        if id(i) in used: continue
        c = i['c']
        if b[0] <= c.x <= b[1] and b[2] <= c.y <= b[3] and b[4] <= c.z <= b[5]:
            for fi in i['faces']:
                if fi not in face_owner or face_owner[fi] == 'Glass': face_owner[fi] = pname if face_owner.get(fi) != 'Glass' else pname + '_Glass'
# material-defined parts: {"SteeringWheel": {"mat": "regex", "pivot": [...]}}
for pname, p in C.get('parts', {}).items():
    if 'mat' not in p: continue
    rx = re.compile(p['mat'], re.I)
    ids = {k for k, m in enumerate(me.materials) if m and rx.search(m.name)}
    for f in bm.faces:
        if f.material_index in ids and f.index not in face_owner: face_owner[f.index] = pname
bm.to_mesh(me); bm.free()
groups = {}
for fi, n in face_owner.items(): groups.setdefault(n, []).append(fi)
objs = {'Body': body}
for n, fl in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True); bpy.context.view_layer.objects.active = body
    for p in body.data.polygons: p.select = False
    fs = set(fl)
    # face indices shift after each separate, so select by stored centre instead
    for p in body.data.polygons: p.select = False
    objs[n] = fs
# do separations by tagging with a face attribute that survives index shifts
tag = body.data.attributes.new('part', 'INT', 'FACE')
order = ['Body'] + sorted(groups)
for k, n in enumerate(order[1:], start=1):
    for fi in groups[n]: tag.data[fi].value = k
parts = {}
for k, n in enumerate(order[1:], start=1):
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    t = body.data.attributes['part']
    for p in body.data.polygons: p.select = (t.data[p.index].value == k)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    new = [o for o in bpy.context.selected_objects if o != body][0]
    new.name = n; new.data.name = n; parts[n] = new
for o in [body] + list(parts.values()):
    for an in ('part', 'isglass'):
        if an in o.data.attributes: o.data.attributes.remove(o.data.attributes[an])
    # drop unused material slots
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.material_slot_remove_unused()

# ---------------------------------------------------------------- 6. decimation to the tris budget
budget = C['budget']
allo = [body] + list(parts.values())
total = sum(tris_of(o) for o in allo)
stats['tris_source'] = total
def decimate(o, ratio):
    if ratio >= 0.999: return
    m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = max(ratio, 0.05); m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.modifier_apply(modifier='dec')
if total > budget:
    wt = sum(tris_of(o) for n, o in parts.items() if n.startswith('Wheel'))
    wheel_cap = 0.22 * budget
    if wt > wheel_cap:
        for n, o in parts.items():
            if n.startswith('Wheel'): decimate(o, wheel_cap / wt)
    rest = [o for o in allo if not o.name.startswith('Wheel') and not o.name.startswith('Glass')]
    fixed = sum(tris_of(o) for o in allo if o not in rest)
    rt = sum(tris_of(o) for o in rest)
    target = budget * 0.97 - fixed
    if rt > target:
        for o in rest: decimate(o, target / rt)
stats['tris'] = {o.name: tris_of(o) for o in allo}
stats['tris_total'] = sum(stats['tris'].values())
if stats['tris_total'] > budget: stats['warnings'].append(f"over budget {stats['tris_total']} > {budget}")

# ---------------------------------------------------------------- 7. origins: ground centre for the vehicle, wheel centre for wheels
mn, mx = bbox(allo)
origin = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
T = Matrix.Translation(-origin)
for o in allo: o.data.transform(T)
for n, o in parts.items():
    if n.startswith('Wheel') or n.startswith('Door') or n.startswith('Steer'):
        if n.startswith('Wheel'):
            a, b = bbox([o]); piv = (a + b) / 2
        elif 'pivot' in C['parts'].get(n, {}):
            piv = Vector(C['parts'][n]['pivot']) - origin
        else:
            a, b = bbox([o]); piv = (a + b) / 2
        o.data.transform(Matrix.Translation(-piv)); o.location = piv
mn, mx = bbox(allo) if False else (mn - origin, mx - origin)
dims = mx - mn
stats['dims_m'] = {'width_x': round(dims.x, 3), 'length': round(dims.y, 3), 'height': round(dims.z, 3)}
for n, w in stats.get('wheels', {}).items():
    if n in parts:
        l = parts[n].location; w['pos_godot'] = [round(l.x, 3), round(l.z, 3), round(-l.y, 3)]

# ---------------------------------------------------------------- 8. markers (empties) for gameplay
def empty(name, loc):
    e = bpy.data.objects.new(name, None); e.location = loc; bpy.context.scene.collection.objects.link(e); return e
mk = dict(C.get('markers', {}))
if kind != 'bike' and 'Seat_Driver' not in mk:
    fw = [w for n, w in names.items() if n.startswith('Wheel_F')]
    fy = (sum(w['c'].y for w in fw) / len(fw) - origin.y) if fw else mn.y + 0.3 * dims.y
    sf = C.get('seat_f', 1.05)  # metres behind the front axle (cars ~1.05, cab-over trucks/buses use seat_f in cfg)
    mk['Seat_Driver'] = [round(0.21 * dims.x, 3), round(fy + sf, 3), round(C.get('seat_h', 0.50), 3)]
    mk['DoorHinge_FL'] = [round(dims.x / 2, 3), round(fy + sf - C.get('door_back', 0.55), 3), round(C.get('seat_h', 0.50) + 0.3, 3)]
for n, loc in mk.items():
    empty(n, Vector(loc))
stats['markers_godot'] = {n: [round(v[0], 3), round(v[2], 3), round(-v[1], 3)] for n, v in mk.items()}

# ---------------------------------------------------------------- 8b. erase real-brand emblems picked on the verification close-ups
# erase: [{"view": 0|1|2|"x,y,z,tx,ty,tz", "px": [u, v] (640x400 render), "r": metres}]; views = the closeup.py cameras used for the audit
import numpy as np
def view_cam(v):
    if isinstance(v, str): q = [float(x) for x in v.split(',')]; return Vector(q[:3]), Vector(q[3:6])
    L, H = dims.y, dims.z; d = max(2.2, H * 1.6)
    return [(Vector((0, -(L / 2 + d), H * 0.55)), Vector((0, -L / 2, H * 0.45))),
            (Vector((0, L / 2 + d, H * 0.55)), Vector((0, L / 2, H * 0.45))),
            (Vector((L * 0.35 + 1.5, -L * 0.2, H * 0.6)), Vector((0, -L * 0.1, H * 0.5)))][v]
stats['erased'] = []
dg = bpy.context.evaluated_depsgraph_get()
for e in C.get('erase', []):
    cpos, tgt = view_cam(e['view'])
    rot = (tgt - cpos).to_track_quat('-Z', 'Y').to_matrix()
    u, v = e['px']; xn = (u + 0.5) / 640 - 0.5; yn = 0.5 - (v + 0.5) / 400
    dirc = Vector((xn * 36 / 35, yn * 36 * 400 / 640 / 35, -1)).normalized()
    hit, loc, nrm, fi, ob, _ = bpy.context.scene.ray_cast(dg, cpos, rot @ dirc)
    if not hit: stats['warnings'].append(f'erase miss {e}'); continue
    me_ = ob.data; r = e.get('r', 0.05)
    # connected island of the hit face (welded by position)
    bmx = bmesh.new(); bmx.from_mesh(me_); bmx.faces.ensure_lookup_table()
    keyv = lambda vv: (round(vv.co.x * 2000), round(vv.co.y * 2000), round(vv.co.z * 2000))
    bypos = {}
    for vv in bmx.verts: bypos.setdefault(keyv(vv), []).append(vv)
    seen = {fi}; stack = [bmx.faces[fi]]
    while stack and len(seen) < 3000:
        f = stack.pop()
        for vv in f.verts:
            for v2 in bypos[keyv(vv)]:
                for f2 in v2.link_faces:
                    if f2.index not in seen: seen.add(f2.index); stack.append(f2)
    co = [vv.co for k in seen for vv in bmx.faces[k].verts]
    ext = max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3))
    if ext < e.get('island_max', 0.22) and not ob.name.startswith('Wheel'):
        bmesh.ops.delete(bmx, geom=[bmx.faces[k] for k in seen], context='FACES'); bmx.to_mesh(me_); bmx.free()
        stats['erased'].append({'how': 'island', 'obj': ob.name, 'size_m': round(ext, 3)}); continue
    bmx.free()
    # paint: barycentric UV on the hit triangle
    lp = ob.matrix_world.inverted() @ loc
    me_.calc_loop_triangles(); uvd = me_.uv_layers.active.data
    best = None
    for lt in me_.loop_triangles:
        if lt.polygon_index != fi: continue
        a_, b_, c_ = (me_.vertices[me_.loops[li].vertex_index].co for li in lt.loops)
        w = mathutils.geometry.barycentric_transform(lp, a_, b_, c_, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        err = abs(min(w) if min(w) < 0 else 0)
        if best is None or err < best[0]: best = (err, lt, w, (a_, b_, c_))
    _, lt, w, tri = best
    uvs = [uvd[li].uv for li in lt.loops]
    uvp = uvs[0] * w[0] + uvs[1] * w[1] + uvs[2] * w[2]
    mat_ = ob.material_slots[me_.polygons[fi].material_index].material
    img = None
    for n in mat_.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links): img = n.image
    if img is None:
        # untextured material: the emblem is geometry -> remove the connected island if it is still badge-sized
        if ext < e.get('island_max_untextured', 0.4) and not ob.name.startswith('Wheel'):
            bmx = bmesh.new(); bmx.from_mesh(me_); bmx.faces.ensure_lookup_table()
            bmesh.ops.delete(bmx, geom=[bmx.faces[k] for k in seen], context='FACES'); bmx.to_mesh(me_); bmx.free()
            stats['erased'].append({'how': 'island', 'obj': ob.name, 'size_m': round(ext, 3)}); continue
        stats['warnings'].append(f'erase: untextured {mat_.name}, island {round(ext, 2)} m too big'); continue
    W_, H_ = img.size
    a3 = mathutils.geometry.area_tri(*tri); a2 = mathutils.geometry.area_tri(*(Vector((q.x * W_, q.y * H_, 0)) for q in uvs))
    ppm = math.sqrt(a2 / max(a3, 1e-9)); rp = max(2, r * ppm)
    px_ = np.empty(W_ * H_ * 4, dtype=np.float32); img.pixels.foreach_get(px_); px_ = px_.reshape(H_, W_, 4)
    cx_, cy_ = (uvp.x % 1) * W_, (uvp.y % 1) * H_
    yy, xx = np.mgrid[0:H_, 0:W_]; dd = np.hypot(xx - cx_, yy - cy_)
    ring = px_[(dd > rp * 1.25) & (dd < rp * 1.6)]
    if len(ring):
        px_[dd <= rp] = np.median(ring, axis=0)
        img.pixels.foreach_set(px_.ravel()); img.update(); img.pack()
    stats['erased'].append({'how': 'paint', 'obj': ob.name, 'img': img.name, 'uv': [round(uvp.x, 3), round(uvp.y, 3)], 'r_px': round(rp, 1)})

# erase_box: delete welded islands lying fully inside [xmin,xmax, ymin_godot,ymax_godot, zmin,zmax] and smaller than 'max' metres
for eb in C.get('erase_box', []):
    x0, x1, gy0, gy1, z0, z1 = eb['box']; y0, y1 = -gy1, -gy0
    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('Wheel')]:
        bmx = bmesh.new(); bmx.from_mesh(ob.data); bmx.verts.ensure_lookup_table(); bmx.faces.ensure_lookup_table()
        M = ob.matrix_world; par = list(range(len(bmx.verts)))
        def fd(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        pk = {}
        for vv in bmx.verts:
            k = (round(vv.co.x * 2000), round(vv.co.y * 2000), round(vv.co.z * 2000))
            if k in pk: par[fd(vv.index)] = fd(pk[k])
            else: pk[k] = vv.index
        for f in bmx.faces:
            r0 = fd(f.verts[0].index)
            for vv in f.verts[1:]:
                r_ = fd(vv.index)
                if r_ != r0: par[r_] = r0
        isl_ = {}
        for f in bmx.faces: isl_.setdefault(fd(f.verts[0].index), []).append(f)
        kill = []
        for fl in isl_.values():
            co = [M @ vv.co for f in fl for vv in f.verts]
            a_ = [min(c[i] for c in co) for i in range(3)]; b_ = [max(c[i] for c in co) for i in range(3)]
            if a_[0] >= x0 and b_[0] <= x1 and a_[1] >= y0 and b_[1] <= y1 and a_[2] >= z0 and b_[2] <= z1 and max(b_[i] - a_[i] for i in range(3)) < eb.get('max', 0.3):
                kill += fl
        if kill:
            bmesh.ops.delete(bmx, geom=list(set(kill)), context='FACES'); bmx.to_mesh(ob.data)
            stats['erased'].append({'how': 'box', 'obj': ob.name, 'faces': len(set(kill))})
        bmx.free()
# erase_faces: [{"mat": regex, "box": [xmin,xmax, ymin_godot,ymax_godot, zmin,zmax]}] -> delete faces of that material whose centre is in the box
for ef in C.get('erase_faces', []):
    rx = re.compile(ef['mat'], re.I); x0, x1, gy0, gy1, z0, z1 = ef['box']
    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        ids = {k for k, m in enumerate(ob.data.materials) if m and rx.search(m.name)}
        if not ids: continue
        bmx = bmesh.new(); bmx.from_mesh(ob.data); M = ob.matrix_world
        kill = [f for f in bmx.faces if f.material_index in ids and (lambda c: x0 <= c.x <= x1 and -gy1 <= c.y <= -gy0 and z0 <= c.z <= z1)(M @ f.calc_center_median())]
        if kill: bmesh.ops.delete(bmx, geom=kill, context='FACES'); bmx.to_mesh(ob.data); stats['erased'].append({'how': 'faces', 'obj': ob.name, 'faces': len(kill)})
        bmx.free()
# erase_uv: [{"mat": regex, "rect": [u0,v0,u1,v1] top-left origin}] -> delete faces whose UVs all fall inside (decal polygons such as emblems)
for eu in C.get('erase_uv', []):
    rx = re.compile(eu['mat'], re.I); u0, v0, u1, v1 = eu['rect']
    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        ids = {k for k, m in enumerate(ob.data.materials) if m and rx.search(m.name)}
        if not ids or not ob.data.uv_layers: continue
        uvd = ob.data.uv_layers.active.data
        kill = [p.index for p in ob.data.polygons if p.material_index in ids and all(u0 <= uvd[li].uv.x <= u1 and v0 <= 1 - uvd[li].uv.y <= v1 for li in p.loop_indices)]
        if kill:
            bmx = bmesh.new(); bmx.from_mesh(ob.data); bmx.faces.ensure_lookup_table()
            bmesh.ops.delete(bmx, geom=[bmx.faces[k] for k in kill], context='FACES'); bmx.to_mesh(ob.data); bmx.free()
            stats['erased'].append({'how': 'uv', 'obj': ob.name, 'faces': len(kill)})
# tex_paint: {image: [[x0,y0,x1,y1] normalised, top-left origin]} -> fill with the median colour of a 6 px ring around the rect
# tex_recolor: {image: [[rule, [r,g,b]]]} rule 'green' | 'red'
def img_np(img):
    a_ = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32); img.pixels.foreach_get(a_); return a_.reshape(img.size[1], img.size[0], 4)
def _expand_tex_paint(tp):
    # '@material:NAME' -> every image used by that material; normal maps (bluish mean) get a flat-normal fill
    out = {}
    for key, rects in tp.items():
        if not key.startswith('@material:'): out.setdefault(key, []).extend(rects); continue
        m = bpy.data.materials.get(key.split(':', 1)[1])
        if not m or not m.use_nodes: stats['warnings'].append('tex_paint: no material ' + key); continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] > 0:
                a_ = np.empty(n.image.size[0] * n.image.size[1] * 4, dtype=np.float32); n.image.pixels.foreach_get(a_)
                mean = a_.reshape(-1, 4)[:, :3].mean(axis=0)
                is_normal = mean[2] > 0.85 and abs(mean[0] - 0.5) < 0.12 and abs(mean[1] - 0.5) < 0.12
                out.setdefault(n.image.name, []).extend([list(r[:4]) + ([r[4]] if len(r) > 4 else [[128, 128, 255]] if is_normal else []) for r in rects])
    return out
for iname, rects in _expand_tex_paint(C.get('tex_paint', {})).items():
    img = bpy.data.images.get(iname)
    if not img: stats['warnings'].append('tex_paint: no image ' + iname); continue
    a_ = img_np(img); H_, W_ = a_.shape[:2]
    for rc in rects:
        x0, y0, x1, y1 = rc[:4]; fillc = rc[4] if len(rc) > 4 else None
        c0, c1 = int(x0 * W_), int(x1 * W_); r0, r1 = int((1 - y1) * H_), int((1 - y0) * H_)   # pixels are stored bottom-up
        g = 6; R0, R1, C0, C1 = max(0, r0 - g), min(H_, r1 + g), max(0, c0 - g), min(W_, c1 + g)
        ring = np.concatenate([a_[R0:r0, C0:C1].reshape(-1, 4), a_[r1:R1, C0:C1].reshape(-1, 4), a_[r0:r1, C0:c0].reshape(-1, 4), a_[r0:r1, c1:C1].reshape(-1, 4)])
        if isinstance(fillc, dict) and 'clone' in fillc:      # copy texels from an offset region (repeating patterns, e.g. grilles)
            dx, dy = int(fillc['clone'][0] * W_), int(-fillc['clone'][1] * H_)
            a_[r0:r1, c0:c1] = a_[r0 + dy:r1 + dy, c0 + dx:c1 + dx].copy()
        elif fillc is not None: a_[r0:r1, c0:c1, :3] = np.array(fillc[:3], dtype=np.float32) / 255.0
        else: a_[r0:r1, c0:c1] = np.median(ring, axis=0)
    img.pixels.foreach_set(a_.ravel()); img.update(); img.pack(); stats['erased'].append({'how': 'tex_paint', 'img': iname, 'rects': len(rects)})
for iname, rules in C.get('tex_recolor', {}).items():
    img = bpy.data.images.get(iname)
    if not img: stats['warnings'].append('tex_recolor: no image ' + iname); continue
    a_ = img_np(img); r_, g_, b_ = a_[..., 0], a_[..., 1], a_[..., 2]
    for rule, col in rules:
        m = (g_ > r_ + 0.18) & (g_ > b_ + 0.12) if rule == 'green' else (r_ > g_ + 0.3) & (r_ > b_ + 0.3)
        a_[m, 0], a_[m, 1], a_[m, 2] = col[0] / 255, col[1] / 255, col[2] / 255
    img.pixels.foreach_set(a_.ravel()); img.update(); img.pack(); stats['erased'].append({'how': 'tex_recolor', 'img': iname})

# ---------------------------------------------------------------- 9. livery decals (shrinkwrapped quads, one atlas texture)
liv = C.get('livery')
if liv:
    atlas = os.path.join(ROOT, 'out', 'liveries', VID + '_livery.png')
    img = bpy.data.images.load(atlas)
    mat = bpy.data.materials.new(VID + '_livery'); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img
    nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color']); nt.links.new(tx.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = 0.45
    mat.blend_method = 'CLIP' if hasattr(mat, 'blend_method') else None
    try: mat.surface_render_method = 'DITHERED'
    except Exception: pass
    decal_objs = []
    for d in liv['decals']:
        # d: side L/R/B/F/T, rect [u0,v0,u1,v1] in atlas (0..1, v from top), place: [along0, along1, z0, z1]
        # along = metres along the length axis measured as Godot +Z (front positive) for sides; for B/F it is X (left positive)
        side = d['side']; a0, a1, z0, z1 = d['place']; u0, v0, u1, v1 = d['rect']
        nx, ny = 24, 8
        bmq = bmesh.new()
        uvl = bmq.loops.layers.uv.new('UVMap')
        grid = []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                fa = i / nx; fz = j / ny
                a = a0 + (a1 - a0) * fa; z = z0 + (z1 - z0) * fz
                far = 3.0
                if side == 'L': p = Vector((mx.x + far, -a, z))
                elif side == 'R': p = Vector((mn.x - far, -a, z))
                elif side == 'B': p = Vector((a, mx.y + far, z))
                elif side == 'F': p = Vector((a, mn.y - far, z))
                else: p = Vector((a, -z, mx.z + far))   # top: a = x, z = Godot z
                row.append(bmq.verts.new(p))
            grid.append(row)
        for j in range(ny):
            for i in range(nx):
                f = bmq.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
                for l in f.loops:
                    # recover fractions from position in grid
                    ii = grid[j].index(l.vert) if l.vert in grid[j] else grid[j + 1].index(l.vert)
                    jj = j if l.vert in grid[j] else j + 1
                    fu = ii / nx; fv = jj / ny
                    if side in ('L', 'B'): fu = 1 - fu       # image left = viewer's left: front on the L side, +X on the B side
                    if d.get('flip'): fu = 1 - fu
                    l[uvl].uv = (u0 + (u1 - u0) * fu, 1 - (v1 - (v1 - v0) * fv))
        m = bpy.data.meshes.new('dec'); bmq.to_mesh(m); bmq.free()
        o = bpy.data.objects.new('dec', m); bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat)
        # project onto the body along the side normal, keep 4 mm off the paint
        sw = o.modifiers.new('sw', 'SHRINKWRAP'); sw.target = body; sw.wrap_method = 'PROJECT'
        sw.use_project_x = side in 'LR'; sw.use_project_y = side in 'BF'; sw.use_project_z = side == 'T'
        sw.use_negative_direction = True; sw.use_positive_direction = True; sw.offset = 0.004
        bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.ops.object.modifier_apply(modifier='sw')
        # remove quads that missed the body (still far away)
        bmq = bmesh.new(); bmq.from_mesh(o.data)
        far_v = [v for v in bmq.verts if (side == 'L' and v.co.x > mx.x + 0.5) or (side == 'R' and v.co.x < mn.x - 0.5) or
                 (side == 'B' and v.co.y > mx.y + 0.5) or (side == 'F' and v.co.y < mn.y - 0.5) or (side == 'T' and v.co.z > mx.z + 0.5)]
        bmesh.ops.delete(bmq, geom=far_v, context='VERTS'); bmq.to_mesh(o.data); bmq.free()
        decal_objs.append(o)
    for bx in liv.get('boxes', []):
        # bx: centre [x, y_godot, z] (z may be 'roof' -> ray cast at x=0), size [w(x), l(z_godot), h], solid [u,v] atlas pixel (colour patch),
        # faces {'F'|'B'|'L'|'R': rect}
        cx, cyg, cz = bx['centre']; w_, l_, h_ = bx['size']; cy = -cyg
        if cz == 'roof':
            hit = body.ray_cast(Vector((0, cy, mx.z + 2)), Vector((0, 0, -1)))
            cz = (hit[1].z if hit[0] else mx.z) + h_ / 2 + bx.get('lift', 0.02)
        bmq = bmesh.new(); uvl = bmq.loops.layers.uv.new('UVMap')
        res = bmesh.ops.create_cube(bmq, size=1.0)
        bmesh.ops.scale(bmq, vec=Vector((w_, l_, h_)), verts=bmq.verts)
        bmesh.ops.translate(bmq, vec=Vector((cx, cy, cz)), verts=bmq.verts)
        su, sv = bx['solid']
        for f in bmq.faces:
            n = f.normal; key = 'L' if n.x > 0.9 else 'R' if n.x < -0.9 else 'F' if n.y < -0.9 else 'B' if n.y > 0.9 else 'T' if n.z > 0.9 else 'D'
            rect = bx['faces'].get(key)
            for l in f.loops:
                if not rect: l[uvl].uv = (su, 1 - sv); continue
                u0, v0, u1, v1 = rect; p = l.vert.co
                # horizontal fraction across the face as the viewer sees it, vertical from bottom
                if key == 'F': fu = (p.x - (cx - w_ / 2)) / w_
                elif key == 'B': fu = 1 - (p.x - (cx - w_ / 2)) / w_
                elif key == 'L': fu = (p.y - (cy - l_ / 2)) / l_          # viewer on +X: the front (-Y) is on his left
                else: fu = 1 - (p.y - (cy - l_ / 2)) / l_                  # viewer on -X: the front is on his right
                fv = (p.z - (cz - h_ / 2)) / h_
                l[uvl].uv = (u0 + (u1 - u0) * fu, 1 - (v1 - (v1 - v0) * fv))
        m = bpy.data.meshes.new('box'); bmq.to_mesh(m); bmq.free()
        o = bpy.data.objects.new('box', m); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mat)
        decal_objs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in decal_objs: o.select_set(True)
    bpy.context.view_layer.objects.active = decal_objs[0]; bpy.ops.object.join()
    lo = bpy.context.view_layer.objects.active; lo.name = 'Livery'; lo.data.name = 'Livery'
    stats['tris']['Livery'] = tris_of(lo); stats['tris_total'] += tris_of(lo)

# body paint override: {"material regex": [r,g,b]} multiplies base colour (for single-colour bodies)
for rx, col in C.get('tint', {}).items():
    r = re.compile(rx, re.I)
    for m in bpy.data.materials:
        if r.search(m.name) and m.use_nodes:
            b = m.node_tree.nodes.get('Principled BSDF')
            if b: b.inputs['Base Color'].default_value = (*col, 1)
# texture edits: {"image name": [[x0,y0,x1,y1, "fill"|[r,g,b]], ...]} normalised rects, top-left origin; and paste overlays
for im_name, ops in C.get('tex_edit', {}).items():
    pass  # performed beforehand by liveries.py on extracted images (see tex_replace)
for im_name, path in C.get('tex_replace', {}).items():
    im = bpy.data.images.get(im_name)
    if im:
        new = bpy.data.images.load(os.path.join(ROOT, path))
        for m in bpy.data.materials:
            if not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image == im: n.image = new
        new.pack()

# ---------------------------------------------------------------- 10. textures: cap size
cap = C.get('tex_max', 1024)
tex = {}
for im in bpy.data.images:
    if im.users == 0 or im.size[0] == 0: continue
    w, h = im.size
    if max(w, h) > cap:
        f = cap / max(w, h); im.scale(max(1, int(w * f)), max(1, int(h * f)))
    tex[im.name] = list(im.size)
stats['textures'] = tex
mats = {m.name for o in bpy.context.scene.objects if o.type == 'MESH' for m in o.data.materials if m}
stats['materials'] = sorted(mats)
stats['surfaces'] = sum(len({p.material_index for p in o.data.polygons}) for o in bpy.context.scene.objects if o.type == 'MESH')

# ---------------------------------------------------------------- 11. export
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, VID + '.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=True,
                          export_image_format='JPEG' if C.get('jpeg') else 'AUTO', export_materials='EXPORT')
stats['file'] = path; stats['file_mb'] = round(os.path.getsize(path) / 1e6, 2)
json.dump(stats, open(os.path.join(OUT, VID + '.stats.json'), 'w'), indent=1)
log('done', stats['tris_total'], 'tris', stats['file_mb'], 'MB', stats['warnings'])
