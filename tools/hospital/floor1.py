# ---------------- first floor of the main block (z 3.8): staff only - meeting room, staff lounge, 3 admin offices, locker room, lifts
PLATES2 = mat('Sign_Plates2', (1, 1, 1), 0.4, img=T + 'plates2.png', e=0.6)
F = 3.8; FC = F + 3.3
X0F, X1F, Y0F, Y1F = -19.7, 7.7, -3.7, 13.7
def p2(row, x, y, z, w=1.0, rz=0.0):
    plane(w, w / 8, (x, y, z), (math.radians(90), 0, rz), PLATES2, (0, 1 - (row + 1) / 8, 1, 1 - row / 8))
for half, (xa, xb) in (('In_F1W', (X0F, -7.0)), ('In_F1E', (-7.0, X1F))):
    GRP = half
    box((xb - xa, Y1F - Y0F, 0.06), ((xa + xb) / 2, (Y0F + Y1F) / 2, F + 0.03), VINYL)
    box((xb - xa, Y1F - Y0F, 0.12), ((xa + xb) / 2, (Y0F + Y1F) / 2, FC + 0.06), CEIL)
    x = xa + 1.6
    while x < xb - 0.8:
        for y in (0.0, 5.0, 10.5): plane(1.2, 0.6, (x, y, FC - 0.005), (math.pi, 0, 0), LAMP)
        x += 3.4
    for lx in [xa + 3.2 + 6.5 * k for k in range(int((xb - xa) / 6.5))]:
        for ly in (0.0, 5.0, 10.5): light(lx, ly, FC - 0.4, 6.5, 0.9)
# --- walls: south partition (y 3.9) and north partition (y 6.12) with doorways
def wall_x(xa, xb, y, doors, th=0.2, m=WALLI):
    u = xa
    for (d0, d1) in sorted(doors):
        box((d0 - u, th, 3.3), ((u + d0) / 2, y, F + 1.65), m); box((d1 - d0, th, 1.1), ((d0 + d1) / 2, y, F + 2.75), m)
        for xx in (d0, d1): box((0.08, th + 0.06, 2.2), (xx, y, F + 1.1), WF)
        u = d1
    box((xb - u, th, 3.3), ((u + xb) / 2, y, F + 1.65), m)
GRP = 'In_F1W'; wall_x(X0F, -7.0, 3.9, [(-10.9, -9.1)]); wall_x(X0F, -7.0, 6.12, [(-15.1, -13.9), (-8.6, -7.4)])
GRP = 'In_F1E'; wall_x(-7.0, X1F, 3.9, [(-2.6, -1.4)]); wall_x(-7.0, X1F, 6.12, [(-2.1, -0.9), (-0.15, 0.95)])
box((0.2, 7.6, 3.3), (-7.0, 0.1, F + 1.65), WALLI)                                  # meeting | lounge
GRP = 'In_F1W'; box((0.2, 7.5, 3.3), (-13.2, 9.9, F + 1.65), WALLI); box((0.2, 7.5, 3.3), (-6.7 + 0.0, 9.9, F + 1.65), WALLI)
GRP = 'In_F1E'; box((0.2, 7.5, 3.3), (-0.2, 9.9, F + 1.65), WALLI)
box((6.7, 2.5, 3.3), (4.35, 7.5, F + 1.65), WALLI)                                  # lift shafts block
box((7.9, 0.2, 3.3), (3.75, 8.85, F + 1.65), WALLI)                                 # locker room south wall
box((1.15, 0.2, 1.1), (0.4, 8.85, F + 2.75), WALLI)
for xd in (2.6, 5.4):                                                               # lift doors (face the corridor)
    box((1.5, 0.08, 2.4), (xd, 6.12 - 0.16, F + 1.2), FRAME); box((0.02, 0.1, 2.4), (xd, 6.12 - 0.17, F + 1.2), JOINT)
    box((1.8, 0.1, 0.12), (xd, 6.12 - 0.17, F + 2.46), FRAME)
    for sx in (-1, 1): box((0.12, 0.1, 2.5), (xd + sx * 0.84, 6.12 - 0.17, F + 1.25), FRAME)
plane(1.6, 0.8, (4.0, 6.12 - 0.2, F + 2.95), (math.radians(90), 0, 0), SIGNL); p2(6, 4.0, 3.79, F + 2.6, 1.6, math.radians(180))
# door plates (corridor side)
GRP = 'In_F1W'; p2(3, -11.6, 3.79, F + 1.75, 1.0, math.radians(180)); p2(0, -15.7, 6.0, F + 1.75); p2(1, -9.2, 6.0, F + 1.75)
GRP = 'In_F1E'; p2(4, -3.2, 3.79, F + 1.75, 1.0, math.radians(180)); p2(2, -2.7, 6.0, F + 1.75); p2(5, 1.6 - 0.0, 6.0, F + 1.0 + 0.75)
# --- meeting room (x -19.7..-7, y -3.7..3.8)
GRP = 'In_F1W'
box((12.5, 7.4, 0.02), (-13.35, 0.05, F + 0.07), WFLOOR)
box((7.5, 1.7, 0.06), (-13.4, 0.0, F + 0.76), WOOD); box((6.5, 0.6, 0.72), (-13.4, 0.0, F + 0.39), JOINT)
def chair_z(cx, cy, face, m):
    box((0.5, 0.48, 0.08), (cx, cy, F + 0.48), m); box((0.5, 0.07, 0.6), (cx, cy - face * 0.23, F + 0.85), m)
    box((0.06, 0.06, 0.42), (cx, cy, F + 0.24), FRAME); box((0.56, 0.06, 0.03), (cx, cy, F + 0.04), FRAME); box((0.06, 0.56, 0.03), (cx, cy, F + 0.04), FRAME)
for i in range(6):
    for sgn in (-1, 1): chair_z(-16.9 + i * 1.4, sgn * 1.25, -sgn, LEATH)
box((0.06, 3.2, 1.8), (-7.15, 0.0, F + 1.7), SCREEN); box((0.04, 3.3, 1.9), (-7.12, 0.0, F + 1.7), JOINT)   # big screen on the partition
plane(3.2, 0.8, (-13.4, 3.78, F + 2.4), (math.radians(90), 0, math.radians(180)), SIGN)                   # logo on the wall
for (px, py) in ((-19.0, 3.2), (-7.8, -3.0)):
    o = PLANT_SRC.copy(); o.data = PLANT_SRC.data.copy(); sc.collection.objects.link(o); o.location = (px, py, F + 0.06); OBJS.append(o); o['grp'] = GRP
# --- admin offices (y 6.25..13.7)
for (ox0, ox1) in ((-19.7, -13.2), (-13.2, -6.7)) + ((-6.7, -0.2),):
    GRP = 'In_F1W' if ox1 < -7 else 'In_F1E'
    cxo = (ox0 + ox1) / 2
    box((ox1 - ox0 - 0.2, 7.3, 0.02), (cxo, 10.0, F + 0.07), WFLOOR)
    box((1.8, 0.85, 0.05), (cxo, 11.8, F + 0.76), WOOD); box((1.7, 0.05, 0.6), (cxo, 12.2, F + 0.45), WOOD)
    for sx in (-1, 1): box((0.05, 0.8, 0.73), (cxo + sx * 0.85, 11.8, F + 0.37), WOOD)
    monitor(cxo + 0.3, 12.0, F + 0.78); box((0.7, 0.65, 0.1), (cxo, 12.7, F + 0.5), LEATH); box((0.7, 0.12, 0.75), (cxo, 13.05, F + 0.9), LEATH); box((0.06, 0.06, 0.45), (cxo, 12.7, F + 0.24), FRAME)
    for gx in (-0.5, 0.5):
        box((0.48, 0.46, 0.07), (cxo + gx, 10.9, F + 0.47), FABRIC); box((0.48, 0.06, 0.45), (cxo + gx, 10.67, F + 0.76), FABRIC)
        for sx in (-1, 1):
            for sy in (-1, 1): box((0.035, 0.035, 0.44), (cxo + gx + sx * 0.2, 10.9 + sy * 0.2, F + 0.22), FRAME)
    box((0.4, 2.0, 2.0), (ox0 + 0.35, 9.5, F + 1.0), WOOD)                          # shelf
    for zz in (0.5, 1.0, 1.5):
        for j in range(5): box((0.26, 0.12, 0.3), (ox0 + 0.3, 8.7 + j * 0.3, F + zz + 0.15), bpy.data.materials['H_Book%d' % (j % 4)])
# --- staff lounge (x -7..7.7, y -3.7..3.8)
GRP = 'In_F1E'
box((3.0, 0.9, 0.42), (-3.0, -2.9, F + 0.27), FABRIC); box((3.0, 0.22, 0.5), (-3.0, -3.3, F + 0.6), FABRIC)        # sofa
box((0.9, 2.0, 0.42), (-5.9, -1.6, F + 0.27), FABRIC); box((0.22, 2.0, 0.5), (-6.3, -1.6, F + 0.6), FABRIC)
table(-3.2, -1.4, 1.2, 0.7, 0.42, WOOD)
box((0.06, 1.8, 1.0), (-6.85, 0.8, F + 1.9), SCREEN)                                                              # TV
box((0.65, 5.0, 0.9), (7.3, 0.0, F + 0.45), CLAD); box((0.67, 5.0, 0.04), (7.3, 0.0, F + 0.92), BLACK)              # kitchenette
box((0.4, 0.5, 0.1), (7.3, 0.5, F + 0.9), FRAME); box((0.35, 0.3, 0.4), (7.35, -1.5, F + 1.14), BLACK)              # sink, coffee machine
box((0.7, 0.7, 1.9), (7.3, 3.0, F + 0.95), CLAD)                                                                   # fridge
box((0.35, 0.35, 1.2), (7.35, -3.2, F + 0.6), CLAD)                                                                # water cooler
table(2.5, -0.8, 1.6, 0.9, 0.75, WOOD)
for (cxx, cyy, fc) in ((2.0, -1.55, 1), (3.0, -1.55, 1), (2.0, -0.05, -1), (3.0, -0.05, -1)):
    box((0.45, 0.45, 0.06), (cxx, cyy, F + 0.47), FABRIC); box((0.45, 0.05, 0.45), (cxx, cyy - fc * 0.22, F + 0.75), FABRIC)
    for sx in (-1, 1):
        for sy in (-1, 1): box((0.03, 0.03, 0.44), (cxx + sx * 0.19, cyy + sy * 0.19, F + 0.22), FRAME)
o = PLANT_SRC.copy(); o.data = PLANT_SRC.data.copy(); sc.collection.objects.link(o); o.location = (-6.3, 3.2, F + 0.06); OBJS.append(o); o['grp'] = GRP
# --- locker room (x -0.2..7.7, y 8.95..13.7)
for k in range(9): box((0.8, 0.5, 2.0), (0.4 + k * 0.82, 13.4, F + 1.0), FRAME); box((0.02, 0.01, 1.9), (0.8 + k * 0.82, 13.14, F + 1.0), JOINT)
for k in range(4): box((0.5, 0.8, 2.0), (7.4, 9.6 + k * 0.82, F + 1.0), FRAME)
box((3.0, 0.4, 0.45), (3.5, 11.3, F + 0.22), WOOD)
bpy.data.objects.remove(PLANT_SRC)
GRP = 'Hospital'
