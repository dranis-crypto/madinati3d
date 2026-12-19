# ---------------- step 2: passage, main corridor, consultation rooms, lab, sterilization, 2 operating rooms, director's office (north wing)
PLATES = mat('Sign_Plates', (1, 1, 1), 0.4, img=T + 'plates.png', e=0.6)
SIGND = mat('Sign_Dir', (1, 1, 1), 0.4, img=T + 'sign_dir.png', e=1)
SIGNOP = mat('Sign_Op', (1, 1, 1), 0.4, img=T + 'sign_op.png', e=3)
VINYL = mat('H_Vinyl', (0.72, 0.76, 0.78), 0.3); ORFL = mat('H_ORFloor', (0.62, 0.7, 0.68), 0.25); ORW = mat('H_ORWall', (0.55, 0.72, 0.7), 0.6)
WFLOOR = mat('H_WoodFloor', (1, 1, 1), 0.4, img=T + 'WoodFloor051/WoodFloor051_1K-JPG_Color.jpg'); LEATH = mat('H_Leather', (0.12, 0.07, 0.05), 0.4)
PAPER = mat('H_Paper', (0.95, 0.95, 0.93), 0.9); CURTN = mat('H_CurtainF', (0.55, 0.75, 0.7), 0.9); PAD = mat('H_Pad', (0.1, 0.18, 0.3), 0.5)
RUG = mat('H_Rug', (0.45, 0.12, 0.1), 0.95); BLACK = mat('H_Black', (0.04, 0.04, 0.045), 0.35)
TEXSCALE['H_WoodFloor'] = 0.5
WX0, WX1, CY0, CY1, RY0, RY1, CH = -37.7, 21.7, 14.3, 17.4, 17.6, 25.7, 3.3
# ---- passage lobby -> corridor (inside the main block)
GRP = 'In_Lobby'
box((0.2, 5.1, 3.5), (HALL[0] - 0.1, 11.15, 1.75), WALLI); box((0.2, 7.45, 3.5), (HALL[1] + 0.1, 9.98, 1.75), WALLI)
for y in (8.0, 11.5): plane(1.2, 0.6, (-12.25, y, 3.495), (math.pi, 0, 0), LAMP)
light(-12.25, 10.0, 3.0, 6.0, 0.8)
# ---- corridor
for half, (xa, xb) in (('In_CorW', (WX0, -10.0)), ('In_CorE', (-10.0, WX1))):
    GRP = half
    box((xb - xa, CY1 - CY0 + 0.2, 0.04), ((xa + xb) / 2, (CY0 + CY1) / 2, 0.02), VINYL)
    box((xb - xa, RY1 - CY0, 0.12), ((xa + xb) / 2, (CY0 + RY1) / 2, CH + 0.06), CEIL)
    x = xa + 2.0
    while x < xb - 1:
        plane(1.2, 0.6, (x, (CY0 + CY1) / 2, CH - 0.005), (math.pi, 0, 0), LAMP); x += 3.5
    for lx in [xa + 4 + 8 * k for k in range(int((xb - xa) / 8))]: light(lx, 15.9, 2.9, 7.0, 0.9)
GRP = 'In_CorW'
plane(2.4, 0.6, (-12.25, 15.9, 2.75), (math.radians(90), 0, 0), SIGND)            # direction sign facing the passage
for xx in (-13.0, -11.5): box((0.015, 0.015, 0.25), (xx, 15.9, 3.18), FRAME)
# rooms: (x0, x1, kind, door_centre, door_width, plate_row, group)
ROOMS = [(-37.7, -24.0, 'dir', -26.2, 1.3, 7, 'In_Dir'), (-24.0, -17.0, 'cons', -18.4, 1.2, 0, 'In_R1'), (-17.0, -10.0, 'cons', -11.4, 1.2, 1, 'In_R2'),
         (-10.0, -3.0, 'cons', -4.4, 1.2, 2, 'In_R3'), (-3.0, 4.0, 'lab', -1.5, 1.2, 3, 'In_Lab'), (4.0, 8.0, 'ster', 6.0, 1.2, 4, 'In_Lab'),
         (8.0, 15.0, 'or', 11.5, 2.0, 5, 'In_OR1'), (15.0, 21.7, 'or', 18.35, 2.0, 6, 'In_OR2')]
# corridor north wall with door openings (+ frames, lintels, name plates) and bumper rails
GRP = 'In_CorW'
doors = sorted((r[3] - r[4] / 2, r[3] + r[4] / 2, r) for r in ROOMS)
u = WX0
for (d0, d1, r) in doors:
    GRP = 'In_CorW' if d0 < -10 else 'In_CorE'
    box((d0 - u, 0.2, CH), ((u + d0) / 2, 17.5, CH / 2), WALLI)
    box((d0 - u - 0.1, 0.06, 0.14), ((u + d0) / 2, 17.37, 0.9), WOOD)               # bumper rail
    box((d1 - d0, 0.2, CH - 2.2), ((d0 + d1) / 2, 17.5, 2.2 + (CH - 2.2) / 2), WALLI)
    for xx in (d0, d1): box((0.08, 0.26, 2.2), (xx, 17.5, 1.1), WF)
    box((d1 - d0 + 0.16, 0.26, 0.08), ((d0 + d1) / 2, 17.5, 2.22), WF)
    row = r[5]; px = d1 + 0.65 if r[2] != 'or' else (d0 + d1) / 2
    pz = 1.75 if r[2] != 'or' else 2.62
    plane(1.0, 0.125, (px, 17.385, pz), (math.radians(90), 0, 0), PLATES, (0, 1 - (row + 1) / 8, 1, 1 - row / 8))
    if r[2] == 'or': plane(0.9, 0.225, ((d0 + d1) / 2, 17.385, 2.95), (math.radians(90), 0, 0), SIGNOP)
    u = d1
GRP = 'In_CorE'; box((WX1 - u, 0.2, CH), ((u + WX1) / 2, 17.5, CH / 2), WALLI)
GRP = 'In_CorW'
for (a, b) in ((WX0, HALL[0]), (HALL[1], WX1)):                                       # south wall rail
    GRP = 'In_CorW' if a < -10 else 'In_CorE'
    box((b - a - 0.2, 0.06, 0.14), ((a + b) / 2, CY0 + 0.03, 0.9), WOOD)
GRP = 'In_CorW'; bench(-23.5, 14.85, 5); bench(-8.0, 14.85, 4)
GRP = 'In_CorE'; bench(1.0, 14.85, 4)
# ---- furniture helpers
def table(cx, cy, w, d, h, top, leg=FRAME):
    box((w, d, 0.05), (cx, cy, h - 0.025), top)
    for sx in (-1, 1):
        for sy in (-1, 1): box((0.05, 0.05, h - 0.05), (cx + sx * (w / 2 - 0.05), cy + sy * (d / 2 - 0.05), (h - 0.05) / 2), leg)
def chair(cx, cy, face, m=FABRIC, office=False):           # face: direction the sitter looks (+1 = +y, -1 = -y)
    box((0.48, 0.46, 0.07), (cx, cy, 0.47), m); box((0.48, 0.06, 0.5), (cx, cy - face * 0.23, 0.78), m)
    if office:
        box((0.06, 0.06, 0.42), (cx, cy, 0.22), FRAME); box((0.56, 0.06, 0.03), (cx, cy, 0.03), FRAME); box((0.06, 0.56, 0.03), (cx, cy, 0.03), FRAME)
    else:
        for sx in (-1, 1):
            for sy in (-1, 1): box((0.035, 0.035, 0.44), (cx + sx * 0.21, cy + sy * 0.2, 0.22), FRAME)
def monitor(cx, cy, z, face=-1):
    box((0.55, 0.035, 0.34), (cx, cy, z + 0.32), SCREEN); box((0.05, 0.05, 0.22), (cx, cy - face * 0.06, z + 0.11), FRAME); box((0.22, 0.16, 0.015), (cx, cy - face * 0.06, z + 0.008), FRAME)
for (x0, x1, kind, dc, dw, row, grp) in ROOMS:
    GRP = grp; cx = (x0 + x1) / 2; cy = (RY0 + RY1) / 2
    fl = {'or': ORFL, 'dir': WFLOOR}.get(kind, VINYL)
    box((x1 - x0, RY1 - RY0, 0.04), (cx, cy, 0.02), fl)
    if x1 < WX1: box((0.2, RY1 - RY0, CH), (x1, cy, CH / 2), WALLI)                 # side partition
    for lx in ([cx] if x1 - x0 < 9 else [x0 + 3.5, x1 - 3.5]):
        plane(1.2, 0.6, (lx, cy, CH - 0.005), (math.pi, 0, 0), LAMP); light(lx, cy, 2.9, 7.0, 1.4 if kind == 'or' else 1.0)
    # open door leaf, hinged at the door's east edge, swung into the room against the wall
    if kind == 'or':
        for sgn in (-1, 1): box((0.05, dw / 2, 2.1), (dc + sgn * dw / 2, RY0 + dw / 4 + 0.05, 1.07), CLAD)
    else:
        box((0.05, dw, 2.1), (dc + dw / 2 - 0.03, RY0 + dw / 2 + 0.05, 1.07), WOOD)
    if kind == 'cons':
        table(x0 + 2.3, 24.5, 1.6, 0.8, 0.75, WOOD); monitor(x0 + 2.0, 24.7, 0.75); chair(x0 + 2.3, 25.25, -1, FABRIC, True)
        chair(x0 + 1.9, 23.6, 1); chair(x0 + 2.7, 23.6, 1)
        box((0.75, 1.95, 0.6), (x1 - 0.65, 21.4, 0.3), CLAD); box((0.72, 1.9, 0.1), (x1 - 0.65, 21.4, 0.65), PAD); box((0.5, 1.4, 0.005), (x1 - 0.65, 21.6, 0.703), PAPER)
        box((0.03, 2.4, 1.9), (x1 - 1.45, 21.3, 1.25), CURTN); box((0.04, 2.6, 0.04), (x1 - 1.45, 21.3, 2.25), FRAME)
        box((0.6, 0.45, 2.0), (x0 + 0.45, 18.3, 1.0), CLAD)                            # tall cabinet
        box((0.8, 0.5, 0.85), (x0 + 1.6, 18.0, 0.425), CLAD); box((0.5, 0.35, 0.05), (x0 + 1.6, 18.0, 0.87), FRAME); box((0.6, 0.02, 0.7), (x0 + 1.6, 17.73, 1.5), GLASSC)   # sink + mirror
        box((0.05, 0.25, 0.3), (x1 - 0.13, 22.8, 1.5), SCREEN)                          # wall BP unit
    elif kind == 'or':
        box((x1 - x0 - 0.4, 0.04, CH), (cx, RY1 - 0.06, CH / 2), ORW)                  # cover the windows
        box((0.03, RY1 - RY0, CH), (x0 + 0.13, cy, CH / 2), ORW); box((0.03, RY1 - RY0, CH), (x1 - 0.13 if x1 < WX1 else x1 - 0.03, cy, CH / 2), ORW)
        box((0.42, 0.6, 0.75), (cx, 22.0, 0.375), FRAME); box((0.6, 2.05, 0.12), (cx, 22.0, 0.81), BLACK); box((0.62, 0.5, 0.06), (cx, 23.2, 0.86), BLACK)
        box((0.08, 0.08, 0.6), (cx, 22.0, CH - 0.3), FRAME); box((1.5, 0.06, 0.06), (cx, 22.0, CH - 0.62), FRAME)
        for sx in (-0.75, 0.75):
            box((0.05, 0.05, 0.55), (cx + sx, 22.0, CH - 0.92), FRAME)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.36, depth=0.14, location=(cx + sx, 22.0, CH - 1.25), vertices=32); o = bpy.context.object; o.data.materials.append(CLAD); OBJS.append(o); o['grp'] = GRP
            bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=0.02, location=(cx + sx, 22.0, CH - 1.33), vertices=32); o = bpy.context.object; o.data.materials.append(LAMP); OBJS.append(o); o['grp'] = GRP
        box((0.7, 0.6, 1.35), (cx - 1.7, 20.7, 0.675), CLAD); box((0.5, 0.05, 0.35), (cx - 1.7, 20.38, 1.15), SCREEN)   # anaesthesia machine
        box((0.04, 0.04, 1.4), (cx + 1.6, 20.7, 0.7), FRAME); box((0.6, 0.04, 0.4), (cx + 1.6, 20.66, 1.55), SCREEN); box((0.5, 0.5, 0.03), (cx + 1.6, 20.7, 0.03), FRAME)
        table(cx + 1.3, 23.6, 0.9, 0.5, 0.9, FRAME)
        for k in range(3): box((0.9, 0.5, 2.0), (x0 + 0.9 + k * 0.95, RY1 - 0.4, 1.0), FRAME)
        plane(1.2, 0.8, (x0 + 0.16, 21.5, 1.6), (math.radians(90), 0, math.radians(90)), LAMP)   # x-ray viewer
    elif kind == 'ster':
        box((3.2, 0.6, 0.9), (cx, RY1 - 0.4, 0.45), FRAME); box((2.8, 0.45, 0.1), (cx, RY1 - 0.4, 0.86), BLACK)
        box((0.8, 0.8, 1.5), (x0 + 0.6, 19.0, 0.75), FRAME); box((0.5, 0.02, 0.5), (x0 + 0.6, 18.59, 1.0), SCREEN)
        for zz in (0.4, 1.0, 1.6): box((0.45, 2.4, 0.04), (x1 - 0.35, 21.0, zz), FRAME)
    elif kind == 'lab':
        box((x1 - x0 - 0.4, 0.7, 0.85), (cx, RY1 - 0.45, 0.425), CLAD); box((x1 - x0 - 0.4, 0.72, 0.04), (cx, RY1 - 0.45, 0.87), BLACK)
        box((0.7, 4.0, 0.85), (x1 - 0.45, 21.5, 0.425), CLAD); box((0.72, 4.0, 0.04), (x1 - 0.45, 21.5, 0.87), BLACK)
        for k in range(3):
            box((0.2, 0.25, 0.35), (x0 + 1.2 + k * 1.6, RY1 - 0.45, 1.07), BLACK); box((0.05, 0.05, 0.12), (x0 + 1.2 + k * 1.6, RY1 - 0.5, 1.3), FRAME)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.3, location=(x1 - 0.45, 20.5, 1.04), vertices=24); o = bpy.context.object; o.data.materials.append(CLAD); OBJS.append(o); o['grp'] = GRP
        box((0.75, 0.7, 1.9), (x0 + 0.5, 19.0, 0.95), CLAD); monitor(x0 + 2.5, RY1 - 0.5, 0.89)
        chair(x0 + 2.5, RY1 - 1.3, 1, FABRIC, True)
    elif kind == 'dir':
        box((5.0, 3.6, 0.01), (cx + 0.5, 21.6, 0.045), RUG)
        box((2.4, 0.95, 0.76), (-30.8, 23.8, 0.38), WOOD); box((2.5, 1.0, 0.05), (-30.8, 23.8, 0.78), WOOD); box((0.6, 1.5, 0.76), (-29.3, 24.8, 0.38), WOOD)
        monitor(-30.4, 24.0, 0.8); box((0.35, 0.25, 0.02), (-31.4, 23.6, 0.815), PAPER)
        box((0.7, 0.65, 0.1), (-30.8, 24.8, 0.5), LEATH); box((0.7, 0.12, 0.85), (-30.8, 25.15, 0.95), LEATH); box((0.06, 0.06, 0.45), (-30.8, 24.8, 0.24), FRAME); box((0.6, 0.6, 0.03), (-30.8, 24.8, 0.03), FRAME)
        chair(-31.5, 22.7, 1, LEATH); chair(-30.1, 22.7, 1, LEATH)
        box((0.9, 2.4, 0.42), (-37.15, 21.0, 0.21), LEATH); box((0.25, 2.4, 0.5), (-37.5, 21.0, 0.6), LEATH)       # sofa
        for yy in (19.7, 22.3): box((0.9, 0.2, 0.6), (-37.15, yy, 0.3), LEATH)
        table(-35.6, 21.0, 0.8, 1.4, 0.42, WOOD)
        box((0.8, 0.8, 0.42), (-34.0, 23.6, 0.21), LEATH); box((0.8, 0.2, 0.55), (-34.0, 24.0, 0.6), LEATH)
        for k in range(3):                                                             # bookshelves on the east wall
            box((0.4, 1.0, 2.2), (-24.35, 19.0 + k * 1.05, 1.1), WOOD)
            for zz in (0.45, 0.95, 1.45, 1.95):
                for j in range(6):
                    c = ((0.5, 0.1, 0.1), (0.1, 0.2, 0.45), (0.15, 0.35, 0.2), (0.75, 0.65, 0.4))[(j + k + int(zz * 2)) % 4]
                    m = bpy.data.materials.get('H_Book%d' % ((j + k + int(zz * 2)) % 4)) or mat('H_Book%d' % ((j + k + int(zz * 2)) % 4), c, 0.7)
                    box((0.25, 0.12, 0.3), (-24.42, 18.62 + k * 1.05 + j * 0.15, zz + 0.15), m)
        plane(3.2, 0.8, (-31.5, RY0 + 0.12, 2.4), (math.radians(90), 0, math.radians(180)), SIGN)   # logo plaque on the inner wall
        for (px, py) in ((-36.9, 24.9), (-25.0, 24.9)):
            o = PLANT_SRC.copy(); o.data = PLANT_SRC.data.copy(); sc.collection.objects.link(o); o.location = (px, py, 0.04); OBJS.append(o); o['grp'] = GRP
# (PLANT_SRC removed at the end of floor1.py)
GRP = 'Hospital'
GRP = 'In_Lobby'; box((HALL[1] - HALL[0], 1.0, 0.04), ((HALL[0] + HALL[1]) / 2, 14.0, 0.02), MARBLE)   # floor across the wall gap
box((HALL[1] - HALL[0], 1.0, 0.12), ((HALL[0] + HALL[1]) / 2, 14.0, 3.36), CEIL)
GRP = 'Hospital'
