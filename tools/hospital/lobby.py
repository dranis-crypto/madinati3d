# ---------------- ground floor interior, step 1: entrance hall / reception / waiting area (main block, x -20..8, y -4..14)
IX0, IX1, IY0, IY1 = -19.7, 7.7, -3.7, 13.7
SIGNR = mat('Sign_Recep', (1, 1, 1), 0.4, img=T + 'sign_recep.png', e=1)
SIGNP = mat('Sign_Pharm', (1, 1, 1), 0.4, img=T + 'sign_pharm.png', e=1)
SIGNL = mat('Sign_Lift', (1, 1, 1), 0.4, img=T + 'sign_lift.png', e=1)
cxI, cyI = (IX0 + IX1) / 2, (IY0 + IY1) / 2
box((IX1 - IX0, IY1 - IY0, 0.04), (cxI, cyI, 0.02), MARBLE)                    # polished marble floor
box((IX1 - IX0, IY1 - IY0, 0.12), (cxI, cyI, 3.56), CEIL)                       # false ceiling (underside 3.50)
for x in (-16.5, -11.5, -6.5, -1.5, 3.5):                                       # ceiling light panels
    for y in (-2.0, 1.0, 4.0):
        plane(1.2, 0.6, (x, y, 3.495), (math.pi, 0, 0), LAMP)
box((IX1 - IX0, 0.12, 0.1), (cxI, IY0 + 0.06, 0.05), JOINT)                     # skirting along the glass wall
# --- back partition (y 6.0 - 6.25): pharmacy window | wood wall with the logo | lifts
PY = 6.12
box((1.2, 0.25, 3.5), (-19.1, PY, 1.75), WALLI); box((1.0, 0.25, 3.5), (-14.0, PY, 1.75), WALLI)
box((4.0, 0.25, 1.0), (-16.5, PY, 0.5), WALLI); box((4.0, 0.25, 1.2), (-16.5, PY, 2.9), WALLI)
box((4.2, 0.55, 0.06), (-16.5, PY - 0.1, 1.03), WOOD)                           # pharmacy counter
box((4.0, 0.02, 1.3), (-16.5, PY, 1.65), GLASSC)                                # glass screen
plane(3.2, 0.8, (-16.5, PY - 0.14, 2.9), (math.radians(90), 0, 0), SIGNP)
box((6.2, 0.2, 3.5), (-16.6, 8.6, 1.75), WALLI)                                 # pharmacy back wall + shelves
for zz in (0.5, 1.1, 1.7, 2.3):
    box((5.6, 0.4, 0.04), (-16.6, 8.3, zz), WOOD)
    for i in range(14):
        c = random.choice(((0.85, 0.85, 0.85), (0.2, 0.45, 0.8), (0.9, 0.5, 0.2), (0.3, 0.65, 0.35), (0.9, 0.9, 0.6)))
        m = bpy.data.materials.get('H_Box%d' % (hash(c) % 5)) or mat('H_Box%d' % (hash(c) % 5), c, 0.6)
        box((0.25, 0.22, random.uniform(0.18, 0.4)), (-19.1 + i * 0.37, 8.3, zz + 0.15), m)
box((0.2, 2.6, 3.5), (-13.6, 7.3, 1.75), WALLI); box((0.2, 2.6, 3.5), (-19.6, 7.3, 1.75), WALLI)
box((0.2, 0.25, 3.5), (-13.4, PY, 1.75), WALLI); box((12.2, 0.25, 3.5), (-5.1, PY, 1.75), WALLI)   # centre partition (gap = passage to the corridor)
box((2.1, 0.25, 0.9), (-12.25, PY, 3.05), WALLI)
for xx in (HALL[0], HALL[1]): box((0.1, 0.3, 2.6), (xx, PY, 1.3), FRAME)
box((10.0, 0.06, 3.5), (-6.0, PY - 0.15, 1.75), WOOD)                           # wood feature wall
plane(6.4, 1.6, (-6.0, PY - 0.19, 2.45), (math.radians(90), 0, 0), SIGN)        # logo + name
box((6.7, 0.25, 3.5), (4.35, PY, 1.75), WALLI)
for xd in (2.6, 5.4):                                                           # two lifts (brushed steel doors)
    box((1.5, 0.08, 2.4), (xd, PY - 0.16, 1.2), FRAME); box((0.02, 0.1, 2.4), (xd, PY - 0.17, 1.2), JOINT)
    box((1.8, 0.1, 0.12), (xd, PY - 0.17, 2.46), FRAME); box((0.12, 0.1, 2.5), (xd - 0.84, PY - 0.17, 1.25), FRAME); box((0.12, 0.1, 2.5), (xd + 0.84, PY - 0.17, 1.25), FRAME)
    box((0.12, 0.04, 0.25), (xd + 1.1, PY - 0.15, 1.2), FRAME)                  # call button panel
plane(1.6, 0.8, (4.0, PY - 0.19, 3.0), (math.radians(90), 0, 0), SIGNL)
# --- reception desk
box((8.0, 0.9, 1.0), (-6.0, 1.45, 0.5), CLAD)
box((8.3, 1.15, 0.06), (-6.0, 1.45, 1.03), WOOD)
box((8.0, 0.08, 0.25), (-6.0, 1.0, 0.18), JOINT)                                # kick plate
plane(3.6, 0.9, (-6.0, 0.985, 0.58), (math.radians(90), 0, 0), SIGN)
for xm in (-8.3, -6.0, -3.7):
    box((0.6, 0.04, 0.36), (xm, 1.75, 1.42), SCREEN); box((0.06, 0.06, 0.3), (xm, 1.8, 1.2), FRAME); box((0.25, 0.18, 0.02), (xm, 1.8, 1.07), FRAME)
for xc in (-7.6, -4.4):                                                         # staff chairs
    box((0.5, 0.5, 0.08), (xc, 2.7, 0.5), FABRIC); box((0.5, 0.07, 0.55), (xc, 2.95, 0.85), FABRIC); box((0.06, 0.06, 0.45), (xc, 2.7, 0.24), FRAME)
    box((0.6, 0.06, 0.03), (xc, 2.7, 0.03), FRAME); box((0.06, 0.6, 0.03), (xc, 2.7, 0.03), FRAME)
plane(3.0, 0.75, (-6.0, 1.45, 2.85), (math.radians(90), 0, 0), SIGNR)          # hanging sign (two-sided)
for xx in (-7.3, -4.7): box((0.015, 0.015, 0.28), (xx, 1.45, 3.36), FRAME)
# --- waiting benches (beam seating, blue fabric) facing the desk
def bench(x0, y, n):
    L = n * 0.6
    box((L, 0.08, 0.06), (x0 + L / 2, y, 0.36), FRAME)
    for xl in (x0 + 0.2, x0 + L - 0.2):
        box((0.06, 0.5, 0.04), (xl, y, 0.02), FRAME); box((0.06, 0.06, 0.34), (xl, y, 0.19), FRAME)
    for i in range(n):
        xs = x0 + 0.3 + i * 0.6
        box((0.52, 0.48, 0.07), (xs, y + 0.02, 0.44), FABRIC)
        box((0.52, 0.06, 0.42), (xs, y - 0.23, 0.72), FABRIC)
        box((0.03, 0.03, 0.3), (xs, y - 0.27, 0.45), FRAME)
    for i in range(n + 1): box((0.05, 0.4, 0.04), (x0 + i * 0.6, y, 0.64), FRAME)
for y in (-2.6, -0.7):
    bench(-18.2, y, 5); bench(-14.7, y, 5); bench(-0.4, y, 5); bench(3.1, y, 5)
# --- TV on the east wall, water dispenser, bins
box((0.06, 1.8, 1.0), (IX1 - 0.05, -1.5, 2.2), SCREEN); box((0.04, 1.9, 1.1), (IX1 - 0.02, -1.5, 2.2), JOINT)
# --- potted plants (Poly Haven CC0, decimated)
bpy.ops.import_scene.gltf(filepath='/home/claude/assets/potted_plant_01/potted_plant_01_1k.gltf')
pp = [o for o in bpy.context.selected_objects if o.type == 'MESH']
for o in list(pp):
    if 'pebbles' in o.name: bpy.data.objects.remove(o); pp.remove(o); continue
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = 0.05 if 'leaves' in o.name else 0.3
    for m in o.data.materials: m.name = 'P_Leaves' if 'leaves' in m.name else 'P_Pot'
bpy.ops.object.select_all(action='DESELECT')
for o in pp: o.select_set(True)
bpy.context.view_layer.objects.active = pp[0]; bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); PLANT_SRC = bpy.context.object
for (x, y) in ((-19.0, -3.0), (7.0, -3.0), (-12.8, 5.3), (0.6, 5.3), (-19.0, 5.3), (7.0, 5.3)):
    o = PLANT_SRC.copy(); o.data = PLANT_SRC.data.copy(); sc.collection.objects.link(o); o.location = (x, y, 0.04); o.rotation_euler = (0, 0, random.uniform(0, 6.28)); OBJS.append(o); o['grp'] = GRP
for (x, y) in ((-15, 0), (-6, 0), (3, 0), (-6, 4), (-16.5, 7.4)): light(x, y, 3.1, 9.0, 1.1)
