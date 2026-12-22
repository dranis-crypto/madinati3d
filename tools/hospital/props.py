# ---------------- real props (Sketchfab, CC BY) placed as linked instances; exported separately to hospital_props.glb
LIBP = '/home/claude/sf/props_lib.blend'
with bpy.data.libraries.load(LIBP, link=False) as (src, dst): dst.objects = list(src.objects)
LIBOBJ = {o.name: o for o in dst.objects}
with bpy.data.libraries.load('/home/claude/sf/props_lib2.blend', link=False) as (src2, dst2): dst2.objects = list(src2.objects)
for o in dst2.objects: LIBOBJ[o.name] = o
PROPS = []
def put(name, x, y, z=0.0, rz=0.0, nm=None, sx=1.0, sy=1.0, sz=1.0):
    o = bpy.data.objects.new(nm or ('PR_%s_%d' % (name[2:], len(PROPS))), LIBOBJ[name].data); sc.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0, rz); o.scale = (sx, sy, sz); PROPS.append(o); return o
DOOR = [0]
def door_single(xc, yw, z, room=1, w=1.2):
    i = DOOR[0]; DOOR[0] += 1
    put('P_DoorLeaf', xc + w / 2, yw, z, 0.0, 'SD_%d_S_%s' % (i, 'n' if room > 0 else 'p'), sx=w / 1.21)
def door_double(xc, yw, z, room=1, w=2.1):
    i = DOOR[0]; DOOR[0] += 1
    put('P_DDFrame', xc, yw, z, 0.0, 'PR_DDFrame_%d' % i, sx=(w + 0.36) / 2.4, sz=2.2 / 2.2)
    put('P_DDLeafA', xc + w / 2, yw, z, 0.0, 'SD_%d_A_%s' % (i, 'n' if room > 0 else 'p'), sx=w / 2.04)
    put('P_DDLeafB', xc - w / 2, yw, z, 0.0, 'SD_%d_B_%s' % (i, 'p' if room > 0 else 'n'), sx=w / 2.04)
# --- doors: lobby -> corridor passage, ground floor rooms, first floor rooms
door_double((HALL[0] + HALL[1]) / 2, 6.12, 0.03, 1, HALL[1] - HALL[0])
for (x0, x1, kind, dc, dw, row, grp) in ROOMS:
    if kind == 'or': door_double(dc, 17.5, 0.04, 1, dw)
    else: door_single(dc, 17.5, 0.04, 1, dw)
F1 = 3.86
# --- lift fronts (lobby, first floor, garage)
LIFTD = mat('X_lift_digits__e', (1, 1, 1), 0.4, img='/home/claude/godot/game/world/tokyo/hosp/x/lift_digits.png', e=1)
for xd in (2.6, 5.4):
    for (yy, zz) in ((5.88, 0.03), (5.88, F1), (GY1 - 0.48, GZ)):     # the library mesh comes out at 0.8x and shifted: scale 1.25 and offset back to true size
        put('P_LiftFront', xd + 0.2, yy + 0.66, zz + 1.09, sx=1.25, sy=1.25, sz=1.25)
    for (yy, zz, cell) in ((5.88, 0.03, 1), (5.88, F1, 2), (GY1 - 0.48, GZ, 0)):      # floor number on the display (the model shows '1' everywhere)
        plane(0.54, 0.2, (xd + 0.2, yy - 0.137, zz + 2.285), (math.radians(90), 0, 0), LIFTD, (cell / 3, 0, (cell + 1) / 3, 1))
# --- garage roll-up door (origin at its top; Godot shrinks it upwards)
put('P_RollDoor', (RX0 + RX1) / 2, -10.0 + 0.5, GC, 0.0, 'Roll_1', sx=(RX1 - RX0) / 2.31, sz=2.62 / 2.35)
# --- lobby
put('P_Wheelchair', -9.2, -2.9, 0.03, 0.4); put('P_Wheelchair', -10.1, -3.0, 0.03, 0.3)
put('P_Cupboard', -19.62, 1.4, 1.3, math.pi / 2)
# --- corridor
put('P_Stretcher', -33.0, 15.3, 0.04); put('P_Wheelchair', -16.0, 14.95, 0.04, math.pi / 2)
put('P_Cart', 13.5, 14.85, 0.04); put('P_HIV', 6.0, 14.7, 0.04); put('P_Wheelchair', 19.5, 15.0, 0.04, math.pi / 2)
for xx in (-30.0, -6.0, 9.0): put('P_Cupboard', xx, 17.36, 1.3, math.pi)
# --- consultation rooms, lab, sterilisation, operating rooms
for (x0, x1, kind, dc, dw, row, grp) in ROOMS:
    cx = (x0 + x1) / 2
    if kind == 'cons':
        put('P_Stretcher', x1 - 0.75, 21.4, 0.04, math.pi / 2); put('P_Curtains', x1 - 0.8, 21.4, 0.04)
        put('P_VitalMon', x1 - 0.45, 23.2, 0.04); put('P_HIV', x1 - 0.45, 19.6, 0.04)
        put('P_GlassCabinet', x0 + 0.35, 19.0, 0.04); put('P_Cupboard', x0 + 0.13, 21.6, 1.35, -math.pi / 2)
        put('P_HeartMon', x0 + 2.0, 24.6, 0.78, math.pi)
        if row == 1: put('P_SurgChair', x0 + 3.6, 20.3, 0.04)
        if row == 2: put('P_Ultrasound', x1 - 0.45, 24.6, 0.04, math.pi)
    elif kind == 'or':
        put('P_ORTable', cx, 22.0, 0.04, math.pi / 2); put('P_ORLight', cx, 22.0, CH - 0.02)
        put('P_ORTower', cx - 2.0, 20.4, 0.04); put('P_ORCart', cx + 1.5, 23.9, 0.04, math.pi / 2)
        put('P_ECG', cx + 1.9, 20.3, 0.04); put('P_HIV', cx - 1.3, 23.8, 0.04); put('P_Cart', cx + 2.3, 18.4, 0.04)
    elif kind == 'lab':
        put('P_GlassCabinet', x0 + 0.35, 21.4, 0.04); put('P_Cart', cx, 18.4, 0.04)
    elif kind == 'ster':
        put('P_Cart', cx, 18.4, 0.04)
# --- first floor corridor
put('P_Cupboard', -16.5, 6.07, F1 + 1.3, math.pi); put('P_Stretcher', -16.0, 3.7, F1)
print('PROPS', len(PROPS), 'DOORS', DOOR[0])
