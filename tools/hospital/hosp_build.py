# Game-ready hospital "City Hospital" -> /home/claude/godot/game/world/tokyo/hospital.glb
# local coords: x east, y north, z up; front (entrance) faces -y (south, toward spawn). Placed in game at map (28,150), z 8.3
import bpy, bmesh, math, mathutils, random, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
T = '/home/claude/hospital/tex/'; PT = '/home/claude/godot/game/tex/plateau/'
RENDER = '--render' in sys.argv
def mat(n, c, r=0.5, m=0.0, img=None, nrm=None, e=0, alpha=False):
    if n in bpy.data.materials: return bpy.data.materials[n]          # one material per name (a duplicate would export as 'name.001' and lose its look in Godot)
    x = bpy.data.materials.new(n); x.use_nodes = True; N = x.node_tree.nodes; L = x.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m
    if img:
        im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(img); L.new(im.outputs[0], b.inputs['Base Color'])
        if alpha: L.new(im.outputs['Alpha'], b.inputs['Alpha'])
        if e: L.new(im.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = e
    elif e: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = e
    if nrm:
        ni = N.new('ShaderNodeTexImage'); ni.image = bpy.data.images.load(nrm); ni.image.colorspace_settings.name = 'Non-Color'
        nm = N.new('ShaderNodeNormalMap'); L.new(ni.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs['Normal'])
    if alpha:
        try: x.surface_render_method = 'BLENDED'
        except: pass
    return x
GLASSC = mat('H_GlassClear', (0.6, 0.72, 0.76), 0.03, 0.2)
MARBLE = mat('H_Marble', (1, 1, 1), 0.25, img=T + 'Marble012/Marble012_1K-JPG_Color.jpg')
WOOD = mat('H_Wood', (1, 1, 1), 0.45, img=T + 'Wood049/Wood049_1K-JPG_Color.jpg')
FABRIC = mat('H_Fabric', (0.2, 0.35, 0.55), 0.9, img=T + 'Fabric030/Fabric030_1K-JPG_Color.jpg')
CEIL = mat('H_Ceil', (0.93, 0.93, 0.92), 0.8); WALLI = mat('H_WallIn', (0.9, 0.89, 0.86), 0.7)
LAMP = mat('H_Lamp', (1, 1, 0.97), 0.5, e=3); SCREEN = mat('H_Screen', (0.03, 0.04, 0.05), 0.15, 0.3)
CLAD = mat('H_Clad', (0.86, 0.86, 0.84), 0.35, 0.05)
JOINT = mat('H_Joint', (0.25, 0.25, 0.26), 0.6)
GLASS = mat('H_Glass', (0.05, 0.09, 0.12), 0.04, 0.9)
CURT = mat('H_Curtain', (0.12, 0.2, 0.25), 0.03, 0.9)
FRAME = mat('H_Frame', (0.55, 0.57, 0.6), 0.3, 1.0)
WF = mat('H_WFrame', (0.9, 0.9, 0.9), 0.35, 0.2)
DG = mat('H_DoorGlass', (0.6, 0.7, 0.72), 0.02, 0.0)
PLANT = mat('H_Plant', (0.5, 0.52, 0.53), 0.5, 0.6)
GRASS = mat('H_Grass', (1, 1, 1), 0.95, img=T + 'Grass004/Grass004_1K-JPG_Color.jpg', nrm=T + 'Grass004/Grass004_1K-JPG_NormalGL.jpg')
PAVE = mat('H_Pave', (1, 1, 1), 0.75, img=PT + 'PavingStones070_Color.jpg', nrm=PT + 'PavingStones070_NormalGL.jpg')
FLOOR = mat('H_Floor', (1, 1, 1), 0.4, img=T + 'PavingStones130/PavingStones130_1K-JPG_Color.jpg')
PAVE2 = mat('H_Pave2', (1, 1, 1), 0.8, img=T + 'PavingStones115A/PavingStones115A_1K-JPG_Color.jpg'); TEXSCALE_P2 = 0.45
ASPH = mat('H_Asph', (1, 1, 1), 0.85, img=PT + 'Asphalt012_Color.jpg', nrm=PT + 'Asphalt012_NormalGL.jpg')
CONC = mat('H_Conc', (1, 1, 1), 0.8, img=PT + 'Concrete034_Color.jpg', nrm=PT + 'Concrete034_NormalGL.jpg')
LINE = mat('H_Line', (0.92, 0.92, 0.9), 0.6); YEL = mat('H_Yellow', (0.95, 0.75, 0.05), 0.6)
SIGN = mat('Sign_Main', (1, 1, 1), 0.4, img=T + 'sign_main.png', e=4, alpha=True)
SIGNER = mat('Sign_ER', (1, 1, 1), 0.4, img=T + 'sign_er.png', e=2)
DECAL = mat('Decal_Logo', (1, 1, 1), 0.3, img=T + 'decal_logo.png', alpha=True)
STICK = mat('Decal_Stickers', (1, 1, 1), 0.4, img=T + 'stickers.png', alpha=True)
TREEC = mat('TreeCard0', (1, 1, 1), 0.8, img='/home/claude/hospital/tree/card0.png', alpha=True)
JACC = mat('JacCard0', (1, 1, 1), 0.8, img='/home/claude/hospital/cards/jacaranda0.png', alpha=True)
JACC1 = mat('JacCard1', (1, 1, 1), 0.8, img='/home/claude/hospital/cards/jacaranda1.png', alpha=True)
BUSHC = mat('BushCard0', (1, 1, 1), 0.8, img='/home/claude/hospital/cards/bush0.png', alpha=True)
BUSHC1 = mat('BushCard1', (1, 1, 1), 0.8, img='/home/claude/hospital/cards/bush1.png', alpha=True)
TREEC1 = mat('TreeCard1', (1, 1, 1), 0.8, img='/home/claude/hospital/tree/card1.png', alpha=True)
TEXSCALE = {'H_Marble': 0.22, 'H_Wood': 0.6, 'H_Fabric': 1.5, 'H_Grass': 0.25, 'H_Pave': 0.4, 'H_Floor': 0.5, 'H_Asph': 0.25, 'H_Conc': 0.3}
OBJS = []; GRP = 'Hospital'; LIGHTS = []
def light(x, y, z, r=8.0, e=1.0):
    LIGHTS.append((x, y, z, r, e))
def box(s, loc, m, rz=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rz)); o = bpy.context.object; o.scale = s; o.data.materials.append(m); OBJS.append(o); o['grp'] = GRP; return o
def arr(o, n, off, axis=0):
    md = o.modifiers.new('a', 'ARRAY'); md.count = n; md.use_relative_offset = False; md.use_constant_offset = True
    v = [0, 0, 0]; v[axis] = off; md.constant_offset_displace = v; return o
def plane(w, h, loc, rot, m, uv=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = (w, h, 1); o.data.materials.append(m)
    if uv:
        u0, v0, u1, v1 = uv
        for l in o.data.loops:
            uvl = o.data.uv_layers.active.data[l.index].uv; uvl[0] = u0 + (u1 - u0) * uvl[0]; uvl[1] = v0 + (v1 - v0) * uvl[1]
    OBJS.append(o); o['grp'] = GRP; return o
def frustum(x0, y0, x1, y1, z1, grow, z0, m):
    bm = bmesh.new()
    top = [bm.verts.new(p) for p in ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    bot = [bm.verts.new(p) for p in ((x0 - grow, y0 - grow, z0), (x1 + grow, y0 - grow, z0), (x1 + grow, y1 + grow, z0), (x0 - grow, y1 + grow, z0))]
    bm.faces.new(top)
    for i in range(4): bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    me = bpy.data.meshes.new('f'); bm.to_mesh(me); o = bpy.data.objects.new('f', me); sc.collection.objects.link(o); o.data.materials.append(m); OBJS.append(o); o['grp'] = GRP; return o
def disc(r, z, loc, m, seg=48, ri=0):
    bm = bmesh.new()
    if ri: bmesh.ops.create_circle(bm, cap_ends=False, segments=seg, radius=r)
    else: bmesh.ops.create_circle(bm, cap_ends=True, segments=seg, radius=r)
    if ri:
        outer = list(bm.verts); bmesh.ops.create_circle(bm, cap_ends=False, segments=seg, radius=ri); inner = [v for v in bm.verts if v not in outer]
        for i in range(seg): bm.faces.new((outer[i], outer[(i + 1) % seg], inner[(i + 1) % seg], inner[i]))
    me = bpy.data.meshes.new('d'); bm.to_mesh(me); o = bpy.data.objects.new('d', me); sc.collection.objects.link(o); o.location = (loc[0], loc[1], z); o.data.materials.append(m); OBJS.append(o); o['grp'] = GRP; return o
def wing(x0, y0, sx, sy, floors, fh=3.8, hollow=False):
    """hollow=True: the ground floor is an open hall (thin outer walls, clear glass on south/west, door gap in the south wall)"""
    cx, cy = x0 + sx / 2, y0 + sy / 2; H = floors * fh
    hollow = hollow or {}; NH = len(hollow)
    box((sx - 0.6, sy - 0.6, H - NH * fh), (cx, cy, NH * fh + (H - NH * fh) / 2), JOINT)
    for k in range(floors):
        z = k * fh
        if k in hollow:
            spec = hollow[k]; T = 0.3; gh = fh - 1.3
            sides = {'S': (x0, x0 + sx, lambda u0, u1: ((u0 + u1) / 2, y0 + T / 2), 0), 'N': (x0, x0 + sx, lambda u0, u1: ((u0 + u1) / 2, y0 + sy - T / 2), 0),
                     'W': (y0, y0 + sy, lambda u0, u1: (x0 + T / 2, (u0 + u1) / 2), 1), 'E': (y0, y0 + sy, lambda u0, u1: (x0 + sx - T / 2, (u0 + u1) / 2), 1)}
            for sd, (lo, hi, at, ax) in sides.items():
                gaps = sorted(spec.get('gaps', {}).get(sd, []))
                segs = []; u = lo
                for (g0, g1, gt) in gaps: segs.append((u, g0)); u = g1
                segs.append((u, hi))
                gl = sd in spec.get('glass', ())
                def wb(u0, u1, z0, z1, m, th=T, inset=0.0):
                    if u1 - u0 < 0.01: return
                    c = at(u0, u1)
                    if ax == 0: box((u1 - u0, th, z1 - z0), (c[0], c[1] + (inset if sd == 'S' else -inset), z + (z0 + z1) / 2), m)
                    else: box((th, u1 - u0, z1 - z0), (c[0] + (inset if sd == 'W' else -inset), c[1], z + (z0 + z1) / 2), m)
                for (u0, u1) in segs:
                    if gl: wb(u0, u1, 0, 1.3, CLAD); wb(u0, u1, 1.3, fh, GLASSC, 0.05, 0.025)
                    else: wb(u0, u1, 0, fh, CLAD)
                for (g0, g1, gt) in gaps: wb(g0, g1, gt, fh, CLAD)
            continue
        box((sx, sy, 1.3), (cx, cy, z + 0.65), CLAD)
        box((sx - 0.35, sy - 0.35, fh - 1.3), (cx, cy, z + 1.3 + (fh - 1.3) / 2), GLASS)
    zc = 1.3 + (fh - 1.3) / 2
    f0 = NH
    for (ax, L, fixed) in ((0, sx, cy - sy / 2 + 0.2), (0, sx, cy + sy / 2 - 0.2), (1, sy, cx - sx / 2 + 0.2), (1, sy, cx + sx / 2 - 0.2)):
        n = int(L / 1.5)
        if ax == 0: o = box((0.07, 0.2, fh - 1.3), (cx - sx / 2 + 0.75, fixed, zc + f0 * fh), FRAME)
        else: o = box((0.2, 0.07, fh - 1.3), (fixed, cy - sy / 2 + 0.75, zc + f0 * fh), FRAME)
        arr(o, n, 1.5, ax); arr(o, floors - f0, fh, 2)
    for kf, spec in hollow.items():                                               # mullions of the hollow floors (glass sides)
        zk = kf * fh + zc
        for sd in spec.get('glass', ()):
            gaps = spec.get('gaps', {}).get(sd, [])
            L = sx if sd in 'SN' else sy
            for k in range(int(L / 1.5)):
                u = (x0 if sd in 'SN' else y0) + 0.75 + 1.5 * k
                if any(g0 - 0.2 < u < g1 + 0.2 for (g0, g1, gt) in gaps): continue
                if kf == 0 and sd == 'S' and VEST[0] - 0.2 < u < VEST[1] + 0.2: continue
                if sd == 'S': box((0.07, 0.2, fh - 1.3), (u, y0 + 0.2, zk), FRAME)
                elif sd == 'N': box((0.07, 0.2, fh - 1.3), (u, y0 + sy - 0.2, zk), FRAME)
                elif sd == 'W': box((0.2, 0.07, fh - 1.3), (x0 + 0.2, u, zk), FRAME)
                else: box((0.2, 0.07, fh - 1.3), (x0 + sx - 0.2, u, zk), FRAME)
    nf = max(1, int(sx / 9))
    for i in range(nf + 1):
        for yy in (cy - sy / 2 - 0.25, cy + sy / 2 + 0.25):
            xf = x0 + i * sx / nf
            if hollow and yy < cy and VEST[0] - 0.3 < xf < VEST[1] + 0.3 and x0 == -20:
                box((0.5, 0.6, H - fh), (xf, yy, fh + (H - fh) / 2), CLAD); continue
            box((0.5, 0.6, H), (xf, yy, H / 2), CLAD)
    box((sx + 0.3, sy + 0.3, 1.1), (cx, cy, H + 0.55), CLAD)
    box((sx * 0.35, sy * 0.4, 2.2), (cx + sx * 0.15, cy, H + 1.6), PLANT)
    return H
# ---------------- grounds (76 x 78), ramped edge so player and cars can go up
import glob, mathutils.bvhtree as BV
BASE = 8.45; MX, MY = 28.0, 150.0
_g = []
for f in sorted(glob.glob('/home/claude/plateau/out/g*.glb')):
    bpy.ops.import_scene.gltf(filepath=f); _g += [o for o in bpy.context.selected_objects if o.type == 'MESH']
_bm = bmesh.new()
for o in _g:
    t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); tm = bpy.data.meshes.new('t'); t.to_mesh(tm); _bm.from_mesh(tm)
GT = BV.BVHTree.FromBMesh(_bm)
for o in _g: bpy.data.objects.remove(o)
def gz(x, y):                                   # map ground height under local (x, y), in local z
    h = GT.ray_cast(mathutils.Vector((x + MX, y + MY, 200)), mathutils.Vector((0, 0, -1)))
    return (h[0].z - BASE) if h[0] else -1.0
mx = max(gz(x, y) for x in range(-38, 39, 2) for y in range(-39, 40, 2)); print('GROUND MAX in site', mx)
RX0, RX1, RY0, RY1 = -37.5, -30.5, -39.0, -10.0                  # open ramp trench to the underground garage
box((76, 68, 0.4), (0, -5, -0.2), GRASS)                                         # site lawn y -39..29 (old front ramp trench filled in, v0.36)
box((28.7, 6, 0.4), (-23.65, 32, -0.2), GRASS)                                     # beside the back-ramp pit (x -38..-9.3)
box((76, 3.7, 0.4), (0, 37.15, -0.2), GRASS)                                       # behind the pit (y 35.3..39)
ring = []
for i in range(76): ring.append((-38 + i, -39, (0, -1)))
for i in range(39): ring.append((38, -39 + i * 2, (1, 0)))
for i in range(39): ring.append((38 - i * 2, 39, (0, 1)))
for i in range(39): ring.append((-38, 39 - i * 2, (-1, 0)))
for k, (x, y, n) in enumerate(ring):            # corners: diagonal normal
    if (abs(x) == 38 and abs(y) == 39): ring[k] = (x, y, (math.copysign(0.7071, x), math.copysign(0.7071, y)))
def paved(x, y):                                # 1 asphalt (lanes, ramp, ER road), 2 paving (footpath), 0 grass; edges match the lanes exactly
    if x > 37 and 29 <= y < 35: return 1                                    # private staff drive at the north-east gate
    if y > -38: return 0
    if -21 <= x < -15 or 3 <= x < 9 or 26 <= x < 34: return 1
    if -8 <= x < -4: return 2
    return 0
rb = bmesh.new(); tops = []; bots = []
for (x, y, n) in ring:
    d = 2.0
    for _ in range(3):
        drop = -gz(x + n[0] * d, y + n[1] * d); d = max(2.0, min(14.0, drop * 8.0))     # about 7 degrees
    bz = gz(x + n[0] * d, y + n[1] * d) - 0.12
    tops.append(rb.verts.new((x, y, 0.0))); bots.append(rb.verts.new((x + n[0] * d, y + n[1] * d, min(bz, -0.05))))
uvl = rb.loops.layers.uv.new('UVMap'); RAMP_FACES = []
for i in range(len(ring)):
    j = (i + 1) % len(ring)
    f = rb.faces.new((tops[i], bots[i], bots[j], tops[j])); RAMP_FACES.append((f, paved(*ring[i][:2])))
rme = bpy.data.meshes.new('ramp'); rme.materials.append(GRASS); rme.materials.append(ASPH); rme.materials.append(PAVE2)
for f, p in RAMP_FACES: f.material_index = p
rb.normal_update()
for f in rb.faces:
    if f.normal.z < 0: f.normal_flip()
rb.to_mesh(rme); ro = bpy.data.objects.new('ramp', rme); sc.collection.objects.link(ro); OBJS.append(ro); ro['grp'] = GRP
# ---------------- buildings
GAP = (-7.5, -4.5); VEST = (-12.0, 0.0)
HALL = (-13.2, -10.6)                                       # passage lobby -> main corridor
VINYL_L = mat('H_Vinyl', (0.72, 0.76, 0.78), 0.3)
STRIPE_W = mat('H_BarR', (0.85, 0.1, 0.1), 0.5)
LINK = (3.3, 6.0)                                           # glass links main block <-> west wing (both levels), along the corridor line
H = wing(-20, -4, 28, 18, 10, hollow={0: {'glass': 'SW', 'gaps': {'S': [(GAP[0], GAP[1], 2.8)], 'N': [(HALL[0], HALL[1], 2.6)], 'W': [(LINK[0], LINK[1], 2.8)],
                                                                   'E': [(2.6, 4.6, 2.6), (-0.6, 1.8, 2.1)]}},
                                     1: {'glass': 'SW', 'gaps': {'W': [(LINK[0], LINK[1], 2.8)], 'E': [(3.6, 5.6, 2.6)]}}})   # main block 10 floors, open ground + first floor
# pickup hatch in the lobby east wall (gap -0.6..1.8 above): counter below 1.0 m
box((0.3, 2.4, 1.0), (7.85, 0.6, 0.5), CLAD)
box((12, 18, H - 7.6), (14, 5, 7.6 + (H - 7.6) / 2), CURT)  # glass curtain-wall part (levels 2+); levels 0-1 open (below)
for k in range(2):                                          # levels 0 and 1 of the curtain part: clear glass on S/E/N, spandrel at each slab
    z = k * 3.8
    box((12, 0.06, 3.8), (14, -3.97, z + 1.9), GLASSC)
    if k == 0: box((0.06, 6.4, 3.8), (19.97, -0.8, 1.9), GLASSC); box((0.06, 9.4, 3.8), (19.97, 9.3, 1.9), GLASSC); box((0.06, 2.0, 1.2), (19.97, 3.6, 3.2), GLASSC)
    else: box((0.06, 18, 3.8), (19.97, 5, z + 1.9), GLASSC)
    box((12, 0.3, 3.8), (14, 13.85, z + 1.9), CLAD)
    box((12.2, 18.2, 0.35), (14, 5, z + 3.8 - 0.2), CLAD)
box((12.2, 18.2, 0.12), (14, 5, 0.06), CLAD)
o = box((12.15, 0.14, 0.12), (14, -4.02, 3.8), FRAME); arr(o, 10, 3.8, 2)
o = box((0.14, 18.15, 0.12), (20.02, 5, 3.8), FRAME); arr(o, 10, 3.8, 2)
o = box((0.08, 0.16, H), (8.75, -4.02, H / 2), FRAME); arr(o, 8, 1.5, 0)          # curtain-wall mullions on the south face
o = box((0.16, 0.08, H), (20.02, -3.25, H / 2), FRAME); arr(o, 12, 1.5, 1)         # and on the east face
box((12.4, 18.4, 1.0), (14, 5, H + 0.5), CLAD)
wing(-38, 14, 60, 12, 4, hollow={0: {'glass': 'N', 'gaps': {'S': [(HALL[0], HALL[1], 2.6)]}}})   # north wing: corridor + rooms
wing(-38, -4, 14, 18, 4, hollow={0: {'glass': 'SW', 'gaps': {'E': [(LINK[0], LINK[1], 2.8)]}}, 1: {'glass': 'SW', 'gaps': {'E': [(LINK[0], LINK[1], 2.8)]}}})   # west wing: cafe (0) + gym (1)
for k in range(2):                                          # glass links across the court (x -24..-20)
    z = k * 3.8
    if k == 0: box((4.4, LINK[1] - LINK[0] + 0.4, 0.06), (-22, (LINK[0] + LINK[1]) / 2, 0.03), MARBLE)
    else: box((4.4, LINK[1] - LINK[0] + 0.4, 0.3), (-22, (LINK[0] + LINK[1]) / 2, 3.71), CLAD); box((4.4, LINK[1] - LINK[0] + 0.2, 0.02), (-22, (LINK[0] + LINK[1]) / 2, 3.87), VINYL_L)
    for yy in (LINK[0] - 0.1, LINK[1] + 0.1): box((4.0, 0.06, 3.0), (-22, yy, z + 1.6), GLASSC); box((4.0, 0.12, 0.12), (-22, yy, z + 3.05), FRAME)
box((4.2, LINK[1] - LINK[0] + 0.6, 0.45), (-22, (LINK[0] + LINK[1]) / 2, 7.4), CLAD)
wing(22, -18, 14, 14, 2, hollow={0: {'glass': '', 'gaps': {'S': [(26.5, 31.5, 3.0)], 'N': [(22.4, 24.8, 2.6)]}}})   # emergency pavilion (ER inside, v0.36)
box((16, 9, 0.5), (29, -22.5, 5.0), CLAD)                  # ER canopy
for x in (22, 36): box((0.4, 0.4, 4.8), (x, -26.6, 2.4), FRAME)
plane(10, 1.4, (29, -27.03, 4.0), (math.radians(90), 0, 0), SIGNER)
# main sign on the top of the main block front
plane(18, 4.5, (-6, -4.65, H - 3.6), (math.radians(90), 0, 0), SIGN)
# ---------------- entrance: glass vestibule + 2 automatic glass doors (separate objects, pivot at hinge)
VX, VY = -6, -4.0
box((22, 15, 0.45), (VX, -11.5, 4.8), CLAD); box((22.2, 15.2, 0.12), (VX, -11.5, 4.52), FRAME)   # porte-cochere over the drop-off lane
for x in (-8.6, 8.6):
    for y in (-18.45, -11.6): box((0.4, 0.4, 4.6), (VX + x, y, 2.3), FRAME)
box((12, 6, 0.25), (VX, VY - 3, 3.6), WF)
box((11.8, 5.8, 0.05), (VX, VY - 3, 0.06), FLOOR)
box((4.4, 0.2, 3.5), (-9.7, VY - 0.15, 1.75), WF); box((4.4, 0.2, 3.5), (-2.3, VY - 0.15, 1.75), WF)   # vestibule back wall
box((3.0, 0.2, 0.7), (VX, VY - 0.15, 3.15), WF)                                                        # over the doorway
for xx in (GAP[0], GAP[1]): box((0.12, 0.5, 2.8), (xx, VY + 0.0, 1.4), FRAME)                         # doorway frame
box((4, 0.04, 0.9), (VX - 4, VY - 0.27, 2.0), DECAL); 
plane(3.2, 1.6, (VX + 4, VY - 0.27, 1.9), (math.radians(90), 0, 0), DECAL)
box((10, 4, 0.05), (VX, VY - 3, 3.46), LINE)                             # bright ceiling
for x in (-6, 6):
    box((0.12, 6, 3.5), (VX + x, VY - 3, 1.75), DG); box((0.16, 6, 0.12), (VX + x, VY - 3, 3.45), WF); box((0.16, 6, 0.12), (VX + x, VY - 3, 0.06), WF)
for x in (-6, -3.5, -1.5, 1.5, 3.5, 6): box((0.14, 0.14, 3.5), (VX + x, VY - 6, 1.75), WF)
box((12, 0.14, 0.14), (VX, VY - 6, 3.43), WF); box((12, 0.14, 0.14), (VX, VY - 6, 2.7), WF)
for sx in (-1, 1):
    box((2.4, 0.06, 2.6), (VX + sx * 4.75, VY - 6, 1.35), DG); box((1.9, 0.06, 2.6), (VX + sx * 2.5, VY - 6, 1.35), DG)
box((12, 0.06, 0.65), (VX, VY - 6, 3.05), DG)
# decals on the fixed glass: logo + stickers (front face, 1 cm outside the glass)
for sx in (-1, 1):
    plane(2.2, 1.1, (VX + sx * 4.75, VY - 6.04, 1.75), (math.radians(90), 0, 0), DECAL)
    plane(0.32, 0.32, (VX + sx * 2.5 - 0.45, VY - 6.04, 1.35), (math.radians(90), 0, 0), STICK, (0, 0, 1 / 3, 1))
    plane(0.32, 0.32, (VX + sx * 2.5, VY - 6.04, 0.6), (math.radians(90), 0, 0), STICK, (1 / 3, 0, 2 / 3, 1))
    plane(0.32, 0.32, (VX + sx * 2.5 + 0.45, VY - 6.04, 0.6), (math.radians(90), 0, 0), STICK, (2 / 3, 0, 1, 1))
plane(5, 0.6, (VX, VY - 6.04, 3.05), (math.radians(90), 0, 0), DECAL, (0.3, 0.3, 1, 0.75))
GRP = 'In_Lobby'
PL3 = mat('X_plates3__e', (1, 1, 1), 0.4, img='/home/claude/godot/game/world/tokyo/hosp/x/plates3.png', e=0.6)
PHOTO = mat('X_photos', (1, 1, 1), 0.5, img='/home/claude/godot/game/world/tokyo/hosp/x/photos.jpg')
RUBBER = mat('C_Rubber', (0.07, 0.075, 0.08), 0.85); CARPET = mat('C_Carpet', (0.18, 0.21, 0.26), 0.95); MIRROR = mat('C_Mirror', (0.85, 0.88, 0.9), 0.03, 1.0)
RUG2 = mat('C_Rug2', (0.42, 0.36, 0.3), 0.95); ACCENT = mat('C_Accent', (0.12, 0.32, 0.4), 0.6)
GYMW = mat('X_gym_wall', (1, 1, 1), 0.5, img='/home/claude/godot/game/world/tokyo/hosp/x/gym_wall.jpg')
def plate3(row, x, y, z, rz, w=1.0):                # door plate from the plates3 atlas (16 rows), facing direction rz (0 = -y)
    plane(w, w / 8, (x, y, z), (math.radians(90), 0, rz), PL3, (0, 1 - (row + 1) / 16, 1, 1 - row / 16))
def photo(x, y, z, rz, idx, frame=True):           # framed landscape photo on a wall, facing rz (0 = -y)
    if frame: FRAMES.append((x, y, z, rz))
    fx, fy = math.sin(rz) * 0.02, -math.cos(rz) * 0.02
    c, r = idx % 3, (idx // 3) % 2
    plane(0.6, 0.4, (x + fx, y + fy, z), (math.radians(90), 0, rz), PHOTO, (c / 3, 1 - (r + 1) / 2, (c + 1) / 3, 1 - r / 2))
FRAMES = []
def wallx(xa, xb, y, z0, h, doors=(), m=None, th=0.2):     # wall along x with door openings (d0, d1), frames + lintels
    m = m or WALLI; u = xa
    for (d0, d1) in sorted(doors):
        if d0 - u > 0.01: box((d0 - u, th, h), ((u + d0) / 2, y, z0 + h / 2), m)
        box((d1 - d0, th, h - 2.2), ((d0 + d1) / 2, y, z0 + 2.2 + (h - 2.2) / 2), m)
        for xx in (d0, d1): box((0.08, th + 0.06, 2.2), (xx, y, z0 + 1.1), WF)
        box((d1 - d0 + 0.08, th + 0.06, 0.08), ((d0 + d1) / 2, y, z0 + 2.2), WF)
        u = d1
    if xb - u > 0.01: box((xb - u, th, h), ((u + xb) / 2, y, z0 + h / 2), m)
def wally(ya, yb, x, z0, h, doors=(), m=None, th=0.2):     # wall along y
    m = m or WALLI; u = ya
    for (d0, d1) in sorted(doors):
        if d0 - u > 0.01: box((th, d0 - u, h), (x, (u + d0) / 2, z0 + h / 2), m)
        box((th, d1 - d0, h - 2.2), (x, (d0 + d1) / 2, z0 + 2.2 + (h - 2.2) / 2), m)
        for yy in (d0, d1): box((th + 0.06, 0.08, 2.2), (x, yy, z0 + 1.1), WF)
        box((th + 0.06, d1 - d0 + 0.08, 0.08), (x, (d0 + d1) / 2, z0 + 2.2), WF)
        u = d1
    if yb - u > 0.01: box((th, yb - u, h), (x, (u + yb) / 2, z0 + h / 2), m)
def room_floor(x0, x1, y0, y1, z, m, ceil_z=None, lamps=True, en=0.9):
    box((x1 - x0, y1 - y0, 0.03), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.015), m)
    if ceil_z is not None:
        box((x1 - x0, y1 - y0, 0.12), ((x0 + x1) / 2, (y0 + y1) / 2, ceil_z + 0.06), CEIL)
        if lamps:
            nx = max(1, int((x1 - x0) / 3.2)); ny = max(1, int((y1 - y0) / 3.2))
            for i in range(nx):
                for j in range(ny):
                    plane(1.2, 0.6, (x0 + (i + 0.5) * (x1 - x0) / nx, y0 + (j + 0.5) * (y1 - y0) / ny, ceil_z - 0.005), (math.pi, 0, 0), LAMP)
            lx = max(1, int((x1 - x0) / 6.5)); ly = max(1, int((y1 - y0) / 6.5))
            for i in range(lx):
                for j in range(ly): light(x0 + (i + 0.5) * (x1 - x0) / lx, y0 + (j + 0.5) * (y1 - y0) / ly, ceil_z - 0.4, 7.0, en)
def skirting(x0, x1, y0, y1, z):
    for (a, b, c, d) in ((x0, y0, x1, y0 + 0.02), (x0, y1 - 0.02, x1, y1), (x0, y0, x0 + 0.02, y1), (x1 - 0.02, y0, x1, y1)):
        box((c - a, d - b, 0.1), ((a + c) / 2, (b + d) / 2, z + 0.05), JOINT)

exec(open('/home/claude/hospital/lobby.py').read())
exec(open('/home/claude/hospital/rooms.py').read())
exec(open('/home/claude/hospital/garage.py').read())
exec(open('/home/claude/hospital/floor1.py').read())
exec(open('/home/claude/hospital/gf2.py').read())
exec(open('/home/claude/hospital/er.py').read())
exec(open('/home/claude/hospital/props.py').read())
exec(open('/home/claude/hospital/props2.py').read())
exec(open('/home/claude/hospital/exterior.py').read())
GRP = 'Hospital'
# ---------------- join static parts, box-UV the textured faces
for o in OBJS:
    if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
groups = {}
for o in OBJS: groups.setdefault(o.get('grp', 'Hospital'), []).append(o)
for gname, objs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join(); J = bpy.context.object; J.name = gname
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = J.data; uvd = me.uv_layers.active.data
    for p in me.polygons:
        mn = me.materials[p.material_index].name
        if mn not in TEXSCALE: continue
        s_ = TEXSCALE[mn]; nx, ny, nz = (abs(c) for c in p.normal)
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uvd[li].uv = (v.x * s_, v.y * s_) if nz >= max(nx, ny) else ((v.x * s_, v.z * s_) if ny >= nx else (v.y * s_, v.z * s_))
for i, (x, y, z, r, e) in enumerate(LIGHTS):                 # light markers for Godot: L_<range>_<energy>_<i>
    em = bpy.data.objects.new('L_%d_%d_%d' % (round(r * 10), round(e * 100), i), None); sc.collection.objects.link(em); em.location = (x, y, z)
# ---------------- door leaves (pivot at hinge, outward = -y)
def leaf(name, hx):
    sgn = 1 if hx < 0 else -1; parts = []   # leaf spans from hx toward the centre
    for (s, l, mm) in (((1.45, 0.05, 2.6), (sgn * 0.75, 0, 1.35), DG), ((1.5, 0.09, 0.1), (sgn * 0.75, 0, 0.05), WF), ((1.5, 0.09, 0.1), (sgn * 0.75, 0, 2.65), WF),
                       ((0.09, 0.09, 2.7), (sgn * 0.05, 0, 1.35), WF), ((0.09, 0.09, 2.7), (sgn * 1.45, 0, 1.35), WF), ((0.03, 0.03, 0.03), (sgn * 0.75, 0, 0.1), WF)):
        OBJS.clear(); parts.append(box(s, l, mm))
    OBJS.clear(); parts.append(plane(0.3, 0.3, (sgn * 0.75, -0.04, 1.5), (math.radians(90), 0, 0), STICK, (0, 0, 1 / 3, 1)))
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.location = (VX + hx, VY - 5.84, 0); return o
leaf('Door_L', -1.5); leaf('Door_R', 1.5)
def leaf2(name, hx, cx, cy, w=2.5):                  # ER sliding leaf (glass), pivot at the outer edge like leaf()
    sgn = 1 if hx < 0 else -1; parts = []
    for (sz_, lc, mm) in (((w - 0.05, 0.05, 2.9), (sgn * w / 2, 0, 1.5), DG), ((w, 0.09, 0.1), (sgn * w / 2, 0, 0.05), WF), ((w, 0.09, 0.1), (sgn * w / 2, 0, 2.95), WF),
                          ((0.09, 0.09, 3.0), (sgn * 0.05, 0, 1.5), WF), ((0.09, 0.09, 3.0), (sgn * (w - 0.05), 0, 1.5), WF)):
        OBJS.clear(); parts.append(box(sz_, lc, mm))
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.location = (cx + hx, cy, 0.02); return o
leaf2('ERDoor_L', -2.5, 29.0, -17.85); leaf2('ERDoor_R', 2.5, 29.0, -17.85)
OBJS.clear(); bparts = [box((0.25, 0.25, 1.0), (0, 0, 0.5), FRAME), box((0.1, 6.2, 0.12), (0, 3.2, 1.0), STRIPE_W)]
bpy.ops.object.select_all(action='DESELECT')
for o in bparts: o.select_set(True)
bpy.context.view_layer.objects.active = bparts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
bo = bpy.context.object; bo.name = 'Barrier'; bo.location = (36.2, 28.75, 0.0); OBJS.clear()       # staff gate arm across the private drive (pivot at the post)
# ---------------- trees: low-poly trunk + 2 crossed baked cards (no collision)
S, zmin, tcx, tcy = [float(v) for v in open('/home/claude/hospital/tree/info.txt').read().split()]
bpy.ops.import_scene.gltf(filepath='/home/claude/hospital/tree/trunk.glb'); TR = bpy.context.selected_objects[0]; TR.name = 'trunk_src'
random.seed(7); TREES = []
JS, JZ = [float(v) for v in open('/home/claude/hospital/cards/jacaranda.txt').read().split()][:2]
for (x, y, kind, k) in TREE_SPOTS:          # placed on purpose in exterior.py (rows, symmetric groups)
    rz = (x * 0.37 + y * 0.61) % 6.28       # varied but deterministic heading
    if kind == 'island':
        t = TR.copy(); t.data = TR.data; sc.collection.objects.link(t); t.location = (x, y, 0); t.scale = (k, k, k); t.rotation_euler = (0, 0, rz); TREES.append(t)
        cards, sz, zc = (TREEC, TREEC1), S * k, (zmin + S / 2) * k
    elif kind == 'jac':
        cards, sz, zc = (JACC, JACC1), JS * k, (JZ + JS / 2) * k
    else:                                    # 'bush'
        cards, sz, zc = (BUSHC, BUSHC1), k, k / 2 - 0.05
    for i, m in enumerate(cards):
        bpy.ops.mesh.primitive_plane_add(size=1); p = bpy.context.object; p.data.materials.append(m)
        p.scale = (sz, sz, 1); p.rotation_euler = (math.radians(90), 0, rz + i * math.pi / 2); p.location = (x, y, zc); TREES.append(p)
bpy.data.objects.remove(TR)
bpy.ops.object.select_all(action='DESELECT')
for o in TREES: o.select_set(True)
bpy.context.view_layer.objects.active = TREES[0]; bpy.ops.object.make_single_user(object=True, obdata=True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
bpy.context.object.name = 'Trees'
for o in sc.objects: print('OBJ', o.name, len(o.data.polygons) if o.type == 'MESH' else '')
if RENDER:
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
else:
    pset = set(PROPS)
    bpy.ops.object.select_all(action='DESELECT')
    for o in sc.objects:
        if o not in pset: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath='/home/claude/godot/game/world/tokyo/hospital.glb', export_format='GLB', export_apply=True, export_image_format='NONE', use_selection=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in PROPS: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath='/home/claude/godot/game/world/tokyo/hospital_props.glb', export_format='GLB', export_image_format='JPEG', export_image_quality=82, use_selection=True)
    print('EXPORTED')
