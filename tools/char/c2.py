# Build the full player character (original design): Mediterranean man, black wide-brim hat, sunglasses,
# white shirt with rolled sleeves, black jeans + belt, black shoes, wrist watch, black electric guitar on his back.
import bpy, bmesh, math, mathutils, addon_utils, sys
from mathutils import Vector, Matrix, Quaternion
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/human.blend')
POSE = '--pose' in sys.argv
H = bpy.data.objects['Human']; RIG = bpy.data.objects['Human.rig']; EYES = bpy.data.objects.get('Human.high-poly')
sc = bpy.context.scene
def act(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o

# ---------- 1) clean skinned body: shape keys applied, helpers removed ----------
act(H)
eye_centres = {}
me = H.data
# eye centres from helper groups (before removing helpers), evaluated with shape keys
deps = bpy.context.evaluated_depsgraph_get()
for side in ('l', 'r'):
    gi = H.vertex_groups['helper-%s-eye' % side].index
    pts = [v.co for v in me.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)]
H.shape_key_add(name='mixfix', from_mix=True)
for k in list(me.shape_keys.key_blocks):
    if k.name != 'mixfix': H.shape_key_remove(k)
H.shape_key_remove(me.shape_keys.key_blocks['mixfix'])
for side in ('l', 'r'):
    gi = H.vertex_groups['helper-%s-eye' % side].index
    pts = [v.co.copy() for v in me.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)]
    c = sum(pts, Vector()) / len(pts); eye_centres[side] = c
for m in list(H.modifiers):
    if m.type in ('MASK', 'SUBSURF'): H.modifiers.remove(m)
bm = bmesh.new(); bm.from_mesh(me); dl = bm.verts.layers.deform.active
hg = [H.vertex_groups[n].index for n in ('HelperGeometry', 'JointCubes')]
bmesh.ops.delete(bm, geom=[v for v in bm.verts if any(i in v[dl] and v[dl][i] > .5 for i in hg)], context='VERTS')
bm.to_mesh(me); bm.free()
print('body verts', len(me.vertices), 'eyes', eye_centres)

# ---------- helpers ----------
def bone_head(n): return RIG.matrix_world @ RIG.data.bones[n].head_local
def bone_tail(n): return RIG.matrix_world @ RIG.data.bones[n].tail_local
def W(v, name):
    gi = H.vertex_groups[name].index
    for g in v.groups:
        if g.group == gi: return g.weight
    return 0.0
def mat(name, col, rough=.5, metal=0., sss=0., spec=.5, bump=0., emis=None, alpha=None, noise=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if coat: p.inputs['Coat Weight'].default_value = coat
    if sss:
        p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (1, .4, .25); p.inputs['Subsurface Scale'].default_value = .012
    if noise or bump:
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900 if bump else 60
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        if bump:
            b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .0008
            nt.links.new(nz.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
        if noise:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*[c * (1 - noise) for c in col], 1); mx.inputs[7].default_value = (*[min(1, c * (1 + noise)) for c in col], 1)
            nt.links.new(nz.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs[2], p.inputs['Base Color'])
    if alpha is not None:
        p.inputs['Alpha'].default_value = alpha
    return m

# skin: warm Mediterranean tone with a little subsurface and pores
SKIN = mat('Skin', (.5, .31, .21), rough=.5, sss=.1, bump=.25, noise=.06)
me.materials.clear(); me.materials.append(SKIN)

# ---------- 2) clothes cut from the body surface ----------
belt_z = bone_head('pelvis').z + .045
neck_base = bone_head('neck_01').z + .018
ankle_z = {s: bone_head('foot_' + s).z + .05 for s in 'lr'}
def lower_frac(v, s):  # position along the forearm 0..1
    a = bone_head('lowerarm_' + s); b = bone_tail('lowerarm_' + s); d = b - a
    return (v.co - a).dot(d) / d.length_squared
def shell(name, pick, push, material, thick=.004, solid=True):
    bm = bmesh.new(); bm.from_mesh(me)
    keep = set(v.index for v in me.vertices if pick(v))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(v.index in keep for v in f.verts)], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * push
    m2 = bpy.data.meshes.new(name); bm.to_mesh(m2); bm.free()
    o = bpy.data.objects.new(name, m2); sc.collection.objects.link(o)
    for g in H.vertex_groups: o.vertex_groups.new(name=g.name)
    m2.materials.append(material)
    if solid:
        s = o.modifiers.new('thick', 'SOLIDIFY'); s.thickness = thick; s.offset = -1
    o.modifiers.new('smooth', 'SUBSURF').levels = 1
    return o
SHIRT_M = mat('Shirt', (.86, .89, .94), rough=.78, bump=.35, noise=.03)
JEANS_M = mat('Jeans', (.012, .013, .017), rough=.85, bump=.6, noise=.15)
SHOE_M = mat('Leather', (.02, .02, .022), rough=.32, coat=.3)
def is_torso(v):
    s = sum(W(v, n) for n in ('spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'pelvis', 'neck_01'))
    return s
def shirt_pick(v):
    if v.co.z < belt_z - .01 or v.co.z > neck_base: return False
    if W(v, 'head') > .2: return False
    for s in 'lr':
        if W(v, 'hand_' + s) > .05: return False
        if W(v, 'lowerarm_' + s) > .3 and lower_frac(v, s) > .52: return False
    return is_torso(v) + W(v, 'lowerarm_l') + W(v, 'lowerarm_r') > .3
shirt = shell('Shirt', shirt_pick, .009, SHIRT_M, .005)
def jeans_pick(v):
    if v.co.z > belt_z + .005: return False
    for s in 'lr':
        if W(v, 'foot_' + s) + W(v, 'ball_' + s) > .3: return False
    return W(v, 'pelvis') + W(v, 'thigh_l') + W(v, 'thigh_r') + W(v, 'calf_l') + W(v, 'calf_r') + W(v, 'spine_01') > .3
jeans = shell('Jeans', jeans_pick, .017, JEANS_M, .005)
def shoe_pick(v):
    f = W(v, 'foot_l') + W(v, 'ball_l') + W(v, 'foot_r') + W(v, 'ball_r')
    return f > .15 or ((W(v, 'calf_l') + W(v, 'calf_r')) > .3 and v.co.z < min(ankle_z.values()) + .02)
shoes = shell('Shoes', shoe_pick, .02, SHOE_M, .008)
smo = shoes.modifiers.new('sm2', 'SMOOTH'); smo.factor = .6; smo.iterations = 6
bpy.context.view_layer.objects.active = shoes
while shoes.modifiers[0].name != 'sm2': bpy.ops.object.modifier_move_up(modifier='sm2')

# collar: a band standing around the neck opening, open at the front (unbuttoned top)
def ring_object(name, centre, rx, ry, z0, z1, material, tilt=0., gap=0., segs=48, outward=0.):
    bm = bmesh.new(); rows = []
    for zz, r in ((z0, 1.0), (z1, 1.0 + outward)):
        row = []
        for k in range(segs):
            a = gap / 2 + (2 * math.pi - gap) * k / (segs - 1 if gap else segs) - math.pi / 2
            row.append(bm.verts.new((centre.x + math.cos(a) * rx * r, centre.y + math.sin(a) * ry * r, zz + tilt * math.sin(a))))
        rows.append(row)
    n = segs - (1 if gap else 0)
    for k in range(n):
        a, b = k, (k + 1) % segs
        bm.faces.new((rows[0][a], rows[0][b], rows[1][b], rows[1][a]))
    m2 = bpy.data.meshes.new(name); bm.to_mesh(m2); bm.free(); o = bpy.data.objects.new(name, m2); sc.collection.objects.link(o)
    m2.materials.append(material); s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .004; o.modifiers.new('sm', 'SUBSURF').levels = 1
    return o
nb = bone_head('neck_01')
# neck cross-section near the collar line
ns = [v.co for v in me.vertices if abs(v.co.z - neck_base) < .012 and W(v, 'neck_01') + W(v, 'spine_03') > .4]
nc = sum(ns, Vector()) / len(ns); nrx = max(abs(p.x - nc.x) for p in ns) + .012; nry = max(abs(p.y - nc.y) for p in ns) + .012
collar = ring_object('Collar', nc, nrx, nry, neck_base - .012, neck_base + .016, SHIRT_M, tilt=-.02, gap=.75, outward=.32)
# rolled cuffs
cuffs = []
for s in 'lr':
    a = bone_head('lowerarm_' + s); b = bone_tail('lowerarm_' + s); p = a + (b - a) * .5; d = (b - a).normalized()
    sec = [v.co for v in me.vertices if abs((v.co - p).dot(d)) < .01 and W(v, 'lowerarm_' + s) > .5]
    rad = max((q - p - d * (q - p).dot(d)).length for q in sec) + .016
    bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=.011, major_segments=36, minor_segments=10)
    t = bpy.context.active_object; t.name = 'Cuff_' + s; t.location = p; t.rotation_mode = 'QUATERNION'; t.rotation_quaternion = d.to_track_quat('Z', 'Y'); t.scale = (1, 1, 1.6)
    t.data.materials.append(SHIRT_M); cuffs.append(t)
# buttons down the shirt front
BTN = mat('Button', (.75, .75, .73), rough=.3)
buttons = []
front = [v.co for v in shirt.data.vertices if abs(v.co.x) < .006]
for k in range(5):
    z = neck_base - .07 - k * .085
    if z < belt_z + .03: break
    c = min((q for q in front if abs(q.z - z) < .02), key=lambda q: q.y, default=None)
    if c is None: continue
    bpy.ops.mesh.primitive_cylinder_add(radius=.0048, depth=.003, vertices=12, location=(0, c.y - .004, z))
    bt = bpy.context.active_object; bt.rotation_euler = (math.pi / 2, 0, 0); bt.data.materials.append(BTN); buttons.append(bt)
# belt with buckle
bs = [v.co for v in me.vertices if abs(v.co.z - belt_z) < .012 and (W(v, 'pelvis') + W(v, 'spine_01')) > .3]
bc = sum(bs, Vector()) / len(bs); brx = max(abs(p.x - bc.x) for p in bs) + .019; bry = max(abs(p.y - bc.y) for p in bs) + .019
BELT_M = mat('Belt', (.03, .03, .032), rough=.4, coat=.2); METAL = mat('Steel', (.78, .78, .8), rough=.18, metal=1)
belt = ring_object('Belt', bc, brx, bry, belt_z - .018, belt_z + .018, BELT_M)
bpy.ops.mesh.primitive_cube_add(size=1, location=(bc.x, bc.y - bry - .004, belt_z)); buckle = bpy.context.active_object; buckle.scale = (.05, .008, .04); buckle.data.materials.append(METAL)
buckle.modifiers.new('b', 'BEVEL').width = .004

# ---------- 3) head: short hair under the hat, beard, eyebrows ----------
head_top = max(v.co.z for v in me.vertices if W(v, 'head') > .5)
ec = (eye_centres['l'] + eye_centres['r']) / 2
HAIR_M = mat('Hair', (.03, .022, .018), rough=.62, bump=.9, noise=.2)
def hair_pick(v):
    if W(v, 'head') < .6: return False
    z = v.co.z
    if z < ec.z - .045 or z > head_top - .055: return False
    # sides and back only (face stays clear), sideburns down to the ear lobe
    if v.co.y < ec.y + .055 and z > ec.z - .01: return False
    if v.co.y < ec.y + .07 and z <= ec.z - .01: return False
    return True
hair = shell('Hair', hair_pick, .006, HAIR_M, .003)
BEARD_M = mat('Beard', (.035, .025, .02), rough=.7, bump=1.2, noise=.25)
mouth_z = ec.z - .085
def beard_pick(v):
    if W(v, 'head') < .6: return False
    x, y, z = v.co
    if y > ec.y + .055: return False
    # moustache + goatee on chin, light stubble on the jaw
    if abs(x) < .026 and mouth_z + .004 < z < mouth_z + .022: return True
    if abs(x) < .022 and mouth_z - .065 < z < mouth_z - .006: return True
    if abs(x) < .055 and mouth_z - .06 < z < mouth_z - .02 and y < ec.y + .035: return True
    return False
beard = shell('Beard', beard_pick, .0022, BEARD_M, .0015)

# ---------- 4) hat, sunglasses, watch ----------
FELT = mat('Felt', (.018, .018, .02), rough=.9, bump=.4)
BAND = mat('Band', (.08, .05, .03), rough=.5)
hv = [v.co for v in me.vertices if W(v, 'head') > .6 and v.co.z > head_top - .05]
hcx = sum(p.x for p in hv) / len(hv); hcy = sum(p.y for p in hv) / len(hv)
crown_z = head_top - .06
prof = [(.0, .135), (.07, .135), (.092, .125), (.10, .09), (.104, .03), (.107, .004), (.19, .006), (.205, .018), (.208, .022), (.19, .012), (.107, .0), (.1, -.004)]
bm = bmesh.new(); segs = 64; rows = []
for k in range(segs):
    a = 2 * math.pi * k / segs; row = []
    for (r, z) in prof:
        ry = r * (1.18 if r < .11 else 1.06)  # oval crown, oval brim
        dent = -.016 * max(0, 1 - (r / .07) ** 2) * (1 if abs(math.cos(a)) < .5 else .4) if r < .08 else 0
        row.append(bm.verts.new((hcx + math.cos(a) * r * .95, hcy + math.sin(a) * ry, crown_z + z + dent)))
    rows.append(row)
for k in range(segs):
    for i in range(len(prof) - 1):
        a, b = rows[k], rows[(k + 1) % segs]
        bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
hm = bpy.data.meshes.new('Hat'); bm.to_mesh(hm); bm.free(); hat = bpy.data.objects.new('Hat', hm); sc.collection.objects.link(hat); hm.materials.append(FELT)
hat.modifiers.new('sm', 'SUBSURF').levels = 1; s = hat.modifiers.new('t', 'SOLIDIFY'); s.thickness = .003
band = ring_object('HatBand', Vector((hcx, hcy, 0)), .104 * .95, .104 * 1.18, crown_z + .006, crown_z + .03, BAND)
# sunglasses
GLASS = mat('Lens', (.01, .012, .014), rough=.05, metal=.3, coat=1.)
FRAME = mat('Frame', (.015, .015, .017), rough=.25, coat=.6)
glasses = []
for s, e in eye_centres.items():
    bpy.ops.mesh.primitive_cylinder_add(radius=.024, depth=.004, vertices=32, location=(e.x, e.y - .028, e.z + .002))
    L = bpy.context.active_object; L.rotation_euler = (math.pi / 2, 0, 0); L.scale = (1.12, .82, 1); L.data.materials.append(GLASS); glasses.append(L)
    bpy.ops.mesh.primitive_torus_add(major_radius=.0255, minor_radius=.0022, major_segments=40, minor_segments=8, location=(e.x, e.y - .029, e.z + .002))
    F = bpy.context.active_object; F.rotation_euler = (math.pi / 2, 0, 0); F.scale = (1.12, .82, 1); F.data.materials.append(FRAME); glasses.append(F)
    # temple arm back to the ear
    sx = 1 if e.x > 0 else -1; x0 = e.x + sx * .028
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x0 + sx * .006, e.y + .03, e.z + .012)); T = bpy.context.active_object; T.scale = (.003, .11, .005); T.rotation_euler = (0, 0, -sx * .12); T.data.materials.append(FRAME); glasses.append(T)
bpy.ops.mesh.primitive_cube_add(size=1, location=(ec.x, ec.y - .031, ec.z + .01)); B = bpy.context.active_object; B.scale = (.016, .003, .003); B.data.materials.append(FRAME); glasses.append(B)
# watch on the left wrist
a = bone_head('lowerarm_l'); b = bone_tail('lowerarm_l'); d = (b - a).normalized(); p = b - d * .045
sec = [v.co for v in me.vertices if abs((v.co - p).dot(d)) < .008 and W(v, 'lowerarm_l') + W(v, 'hand_l') > .4]
rad = max((q - p - d * (q - p).dot(d)).length for q in sec) + .004
bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=.018, vertices=36, location=p); strap = bpy.context.active_object; strap.rotation_mode = 'QUATERNION'; strap.rotation_quaternion = d.to_track_quat('Z', 'Y')
strap.data.materials.append(mat('WatchStrap', (.85, .85, .86), rough=.35, metal=.8))
sm = strap.modifiers.new('s', 'SOLIDIFY'); sm.thickness = .003
# watch face on the outside of the wrist
out = Vector((1, 0, 0)).cross(d).normalized()
bpy.ops.mesh.primitive_cylinder_add(radius=.016, depth=.008, vertices=32, location=p + Vector((rad if p.x > 0 else -rad, 0, 0)) * 1.0 + Vector((0, 0, .002)))
face = bpy.context.active_object; face.rotation_euler = (0, math.pi / 2, 0); face.data.materials.append(METAL)
watch = [strap, face]

# ---------- 5) electric guitar on his back + strap ----------
GBODY = mat('GuitarBody', (.012, .012, .014), rough=.15, coat=1.)
GNECK = mat('GuitarNeck', (.05, .03, .02), rough=.45)
CHROME = mat('Chrome', (.9, .9, .92), rough=.08, metal=1)
# original body outline (asymmetric double cut-away), metres, guitar local XY (y = along the neck)
outline = [(0, -.23), (.1, -.22), (.17, -.15), (.18, -.05), (.14, .03), (.12, .09), (.15, .17), (.1, .2), (.06, .12), (.03, .1), (-.03, .1), (-.07, .14), (-.12, .22), (-.16, .18), (-.13, .06), (-.17, -.04), (-.16, -.15), (-.09, -.22)]
cu = bpy.data.curves.new('gbody', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .021; cu.bevel_depth = .006; cu.bevel_resolution = 3
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(outline) - 1); sp.use_cyclic_u = True
for i, (x, y) in enumerate(outline):
    bp = sp.bezier_points[i]; bp.co = (x, y, 0); bp.handle_left_type = bp.handle_right_type = 'AUTO'
gb = bpy.data.objects.new('GuitarBody', cu); sc.collection.objects.link(gb); cu.materials.append(GBODY)
parts = [gb]
def add_box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.active_object; o.name = name; o.scale = size; o.rotation_euler = rot; o.data.materials.append(m); parts.append(o); return o
add_box('Neck', (0, .42, .012), (.05, .5, .02), GNECK)
add_box('Fretboard', (0, .42, .025), (.052, .5, .006), mat('Ebony', (.02, .015, .012), rough=.5))
# pointed headstock
hcu = bpy.data.curves.new('head', 'CURVE'); hcu.dimensions = '2D'; hcu.fill_mode = 'BOTH'; hcu.extrude = .008
hs = hcu.splines.new('POLY'); pts = [(-.026, .66), (.03, .66), (.05, .76), (.012, .9), (-.02, .9), (-.04, .8)]; hs.points.add(len(pts) - 1); hs.use_cyclic_u = True
for i, (x, y) in enumerate(pts): hs.points[i].co = (x, y, 0, 1)
ho = bpy.data.objects.new('Headstock', hcu); ho.location.z = .012; sc.collection.objects.link(ho); hcu.materials.append(GBODY); parts.append(ho)
for k in range(6):
    bpy.ops.mesh.primitive_cylinder_add(radius=.006, depth=.03, location=(-.04 + k * .0, .7 + k * .032, .028)); t = bpy.context.active_object; t.location.x = (.035 + k * .003) * (1 if k % 2 else -1) * 0 + (-.03 + .055 * (k / 5)); t.data.materials.append(CHROME); parts.append(t)
for y in (-.08, .02):
    add_box('Pickup', (0, y, .03), (.085, .03, .012), mat('PickupBlack', (.01, .01, .01), rough=.6))
add_box('Bridge', (0, -.15, .028), (.075, .02, .008), CHROME)
for k in range(6):
    add_box('String', (-.02 + k * .008, .3, .034), (.0009, 1.0, .0009), CHROME)
for k in range(3):
    bpy.ops.mesh.primitive_cylinder_add(radius=.012, depth=.016, location=(.09, -.12 + k * .045, .03)); t = bpy.context.active_object; t.data.materials.append(CHROME); parts.append(t)
# join the guitar, then place it diagonally across his back (neck rising behind his left shoulder)
for o in bpy.context.selected_objects: o.select_set(False)
for o in parts:
    if o.type == 'CURVE':
        act(o); bpy.ops.object.convert(target='MESH')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = gb; bpy.ops.object.join(); guitar = bpy.context.active_object; guitar.name = 'Guitar'
back_y = max(v.co.y for v in me.vertices if abs(v.co.z - (belt_z + .2)) < .02 and abs(v.co.x) < .05)
guitar.rotation_euler = (math.pi / 2, math.radians(-28), math.pi)
guitar.location = (-.04, back_y + .055, belt_z + .02)
# strap across the chest (left shoulder to right hip), made as a thin band hugging the shirt
STRAP = mat('Strap', (.04, .035, .03), rough=.6, bump=.5)
sh_l = bone_head('upperarm_l'); hip_r = bone_head('thigh_r')
cpts = []
for k in range(9):
    t = k / 8; p = sh_l.lerp(Vector((hip_r.x + .02, 0, belt_z + .06)), t); p.x = sh_l.x * (1 - t) + (hip_r.x) * t; p.z = sh_l.z + .02 + (belt_z + .05 - sh_l.z - .02) * t
    # front surface at this height
    sec = [v.co for v in shirt.data.vertices if abs(v.co.z - p.z) < .015 and abs(v.co.x - p.x) < .03]
    y = min((q.y for q in sec), default=p.y - .12) - .006
    cpts.append((p.x, y, p.z))
sc_ = bpy.data.curves.new('strap', 'CURVE'); sc_.dimensions = '3D'; sc_.bevel_depth = 0; sc_.extrude = .022
spl = sc_.splines.new('NURBS'); spl.points.add(len(cpts) - 1)
for i, p in enumerate(cpts): spl.points[i].co = (*p, 1)
spl.use_endpoint_u = True; spl.order_u = 3
so = bpy.data.objects.new('Strap', sc_); sc.collection.objects.link(so); sc_.materials.append(STRAP)

# ---------- 6) everything follows the skeleton ----------
cloth = [shirt, jeans, shoes, collar, belt, buckle, hair, beard, hat, band, guitar, so] + cuffs + buttons + glasses + watch
for o in cloth:
    if o.type == 'CURVE':
        act(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.active_object
for o in [x for x in bpy.data.objects if x.type == 'MESH' and x not in (H,) and x.name != 'Human.high-poly' and not x.parent]:
    for g in H.vertex_groups:
        if g.name not in o.vertex_groups: o.vertex_groups.new(name=g.name)
    act(o); dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = H; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
    dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    bpy.ops.object.modifier_move_to_index(modifier='dt', index=0); bpy.ops.object.modifier_apply(modifier='dt')
    am = o.modifiers.new('Armature', 'ARMATURE'); am.object = RIG
    o.parent = RIG; o.matrix_parent_inverse = RIG.matrix_world.inverted()
# rigid accessories: bind entirely to one bone
def rigid(o, bone):
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    g = o.vertex_groups.new(name=bone); g.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
for o in [hat, band] + glasses: rigid(o, 'head')
rigid(guitar, 'spine_03'); rigid(buckle, 'pelvis')

# hide skin that sits fully inside the shoes (no toes poking through)
bm = bmesh.new(); bm.from_mesh(me)
inside = set(v.index for v in me.vertices if shoe_pick(v))
cov = set(v.index for v in me.vertices if shirt_pick(v) or jeans_pick(v))
nb_ = {i: set() for i in cov}
for e in me.edges:
    a_, b_ = e.vertices
    if a_ in nb_: nb_[a_].add(b_)
    if b_ in nb_: nb_[b_].add(a_)
for _ in range(2):
    cov = set(i for i in cov if all(j in cov for j in nb_[i]))
inside |= cov
bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.index in inside for v in f.verts)], context='FACES_ONLY')
bm.to_mesh(me); bm.free()
# ---------- 7) relaxed pose for the preview ----------
if POSE:
    act(RIG); bpy.ops.object.mode_set(mode='POSE')
    def aim(bn, target):
        pb = RIG.pose.bones[bn]; bone = RIG.data.bones[bn]; pb.rotation_mode = 'QUATERNION'
        bpy.context.view_layer.update()
        cur = (pb.tail - pb.head).normalized(); q = cur.rotation_difference(Vector(target).normalized())
        ml = (RIG.matrix_world @ pb.matrix).to_quaternion()
        pb.rotation_quaternion = pb.rotation_quaternion @ (ml.inverted() @ q @ ml)
    for s, sx in (('l', 1), ('r', -1)):
        aim('upperarm_' + s, (sx * .16, .02, -1)); aim('lowerarm_' + s, (sx * .1, -.22, -1)); aim('hand_' + s, (sx * .06, -.1, -1))
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player.blend')
print('DONE', len(cloth))
