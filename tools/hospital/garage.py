# ---------------- underground garage (level -1): x -38..20, y -36..8, floor at -3.6, entered by the open ramp trench on the west side
TY0, TY1 = -39.0, -17.0                     # ramp trench ends (rooms.py reuses RY0/RY1)
SIGNPK = mat('Sign_P', (1, 1, 1), 0.4, img=T + 'sign_p.png', e=1)
GFLOOR = mat('H_GFloor', (0.62, 0.63, 0.64), 0.5, img=PT + 'Concrete034_Color.jpg'); GWALL = mat('H_GWall', (0.78, 0.78, 0.76), 0.8)
STRIPE = mat('H_Stripe', (0.1, 0.1, 0.1), 0.6); TEXSCALE['H_GFloor'] = 0.2
GX0, GX1, GY0, GY1, GZ = -38.0, 20.0, -36.0, 8.0, -3.6
for half, (xa, xb) in (('In_GarW', (GX0, -9.0)), ('In_GarE', (-9.0, GX1))):
    GRP = half
    box((xb - xa, GY1 - GY0, 0.3), ((xa + xb) / 2, (GY0 + GY1) / 2, GZ - 0.15), GFLOOR)
    for ly in (-27.7, -11.7, -0.5):
        lx = xa + 6
        while lx < xb - 2:
            box((3.0, 0.15, 0.06), (lx, ly, -0.65), LAMP); lx += 7
    for lx in [xa + 7 + 10 * k for k in range(int((xb - xa) / 10))]:
        for ly in (-27.7, -11.7, 0.5): light(lx, ly, -1.0, 9.0, 0.9)
GRP = 'In_GarW'
# ceiling (under the grounds slab), leaving the trench open
box((6.5, GY1 - TY1, 0.2), (-34.75, (GY1 + TY1) / 2, -0.5), CEIL)
box((GX1 + 31.5, GY1 - GY0, 0.2), ((GX1 - 31.5) / 2, (GY0 + GY1) / 2, -0.5), CEIL)
# perimeter walls (z GZ .. -0.4)
H_ = -0.4 - GZ; zc_ = GZ + H_ / 2
box((0.3, GY1 - TY0, -GZ + 0.3), (GX0 + 0.15, (GY1 + TY0) / 2, (GZ - 0.3) / 2), GWALL)          # west wall (also trench wall, up to grade)
box((GX1 - GX0, 0.3, H_), ((GX0 + GX1) / 2, GY1 - 0.15, zc_), GWALL)
box((0.3, GY1 - GY0, H_), (GX1 - 0.15, (GY0 + GY1) / 2, zc_), GWALL)
box((GX1 + 31.4, 0.3, H_), ((GX1 - 31.4) / 2, GY0 + 0.15, zc_), GWALL)
box((0.3, -9.0 - TY0, -GZ + 0.3), (-31.35, (TY0 - 9.0) / 2, (GZ + 0.0) / 2 - 0.15), GWALL)                # trench east wall
for wx in (GX0 + 0.31, GX1 - 0.31):                                                                        # yellow/black safety band
    box((0.02, GY1 - GY0, 0.9), (wx, (GY0 + GY1) / 2, GZ + 0.45), YEL)
box((GX1 - GX0, 0.02, 0.9), ((GX0 + GX1) / 2, GY1 - 0.31, GZ + 0.45), YEL)
# the ramp: from grade (y -39) down to the garage floor (y -9), 12 %
rbm = bmesh.new()
vs = [rbm.verts.new(p) for p in ((RX0, TY0, 0.0), (RX1, TY0, 0.0), (RX1, -9.0, GZ), (RX0, -9.0, GZ))]
rbm.faces.new(vs); vb = [rbm.verts.new((v.co.x, v.co.y, v.co.z - 0.3)) for v in vs]; rbm.faces.new(vb[::-1])
for i in range(4): rbm.faces.new((vs[i], vb[i], vb[(i + 1) % 4], vs[(i + 1) % 4]))
rme2 = bpy.data.meshes.new('gramp'); rbm.to_mesh(rme2); ro2 = bpy.data.objects.new('gramp', rme2); sc.collection.objects.link(ro2); ro2.data.materials.append(CONC); OBJS.append(ro2); ro2['grp'] = GRP
# trench guard rails at grade
for xr in (RX0 - 0.05, RX1 + 0.05):
    box((0.06, TY1 - TY0, 0.06), (xr, (TY0 + TY1) / 2, 1.0), FRAME)
    for yy in range(int(TY0), int(TY1) + 1, 2): box((0.06, 0.06, 1.0), (xr, yy, 0.5), FRAME)
box((RX1 - RX0, 0.3, 0.6), ((RX0 + RX1) / 2, TY1 + 0.15, -0.7), GWALL)                                   # header over the garage mouth
plane(2.0, 1.0, ((RX0 + RX1) / 2, TY1 - 0.02, -1.0), (math.radians(90), 0, 0), SIGNPK)
for xx in (RX0 + 0.3, RX1 - 0.3): box((0.15, 0.15, 3.0), (xx, TY0 + 0.6, 1.5), FRAME)                    # entrance gantry
box((RX1 - RX0, 0.2, 0.9), ((RX0 + RX1) / 2, TY0 + 0.6, 3.2), FRAME); plane(1.6, 0.8, ((RX0 + RX1) / 2, TY0 + 0.48, 3.2), (math.radians(90), 0, 0), SIGNPK)
# parking bays (2.5 m) and columns
def bays(xa, xb, y0, y1):
    x = xa
    while x <= xb + 0.01:
        box((0.12, abs(y1 - y0), 0.01), (x, (y0 + y1) / 2, GZ + 0.006), LINE); x += 2.5
for (ya, yb) in ((-35.7, -30.7), (-24.7, -19.7), (-19.7, -14.7), (-8.7, -3.7), (2.7, 7.7)):
    GRP = 'In_GarW'; bays(-30.5, -10.5, ya, yb)
    GRP = 'In_GarE'; bays(-8.0, -0.5 if ya > 2 else 19.5, ya, yb)
GRP = 'In_GarE'; bays(10.0, 19.5, 2.7, 7.7)
for cyc in (-19.7, -3.7, 2.7):
    for cxc in (-25.5, -18.0, -10.5, -3.0, 4.5, 12.0):
        GRP = 'In_GarW' if cxc < -9 else 'In_GarE'
        if cyc == 2.7 and -1 < cxc < 9: continue
        box((0.6, 0.6, H_), (cxc, cyc, zc_), GWALL); box((0.62, 0.62, 1.0), (cxc, cyc, GZ + 0.5), YEL)
        for k in range(3): box((0.63, 0.63, 0.12), (cxc, cyc, GZ + 0.15 + k * 0.33), STRIPE)
for (ax, ay) in ((-34.5, -2.0), (-20.0, -11.7), (5.0, -11.7), (-20.0, -27.7), (5.0, -27.7)):            # direction arrows
    GRP = 'In_GarW' if ax < -9 else 'In_GarE'
    box((1.6, 0.25, 0.01), (ax, ay, GZ + 0.007), YEL)
# lift lobby under the lobby lifts (x 2.6 / 5.4), doors on the north wall
GRP = 'In_GarE'
for xd in (2.6, 5.4):
    box((1.5, 0.08, 2.4), (xd, GY1 - 0.34, GZ + 1.2), FRAME); box((0.02, 0.1, 2.4), (xd, GY1 - 0.35, GZ + 1.2), JOINT)
    box((1.8, 0.1, 0.12), (xd, GY1 - 0.35, GZ + 2.46), FRAME)
    for sx in (-1, 1): box((0.12, 0.1, 2.5), (xd + sx * 0.84, GY1 - 0.35, GZ + 1.25), FRAME)
box((7.0, 0.04, H_), (4.0, GY1 - 0.33, zc_), WALLI)
plane(1.6, 0.8, (4.0, GY1 - 0.37, GZ + 2.95), (math.radians(90), 0, 0), SIGNL)
box((8.0, 4.0, 0.03), (4.0, GY1 - 2.3, GZ + 0.015), MARBLE)
GRP = 'Hospital'
# ---- staff-only barrier at the ramp entrance (separate object "Barrier", pivot on the post)
SIGNST = mat('Sign_Staff', (1, 1, 1), 0.4, img=T + 'sign_staff.png', e=0.8)
GRP = 'In_GarW'
BPX, BPY, BPZ = RX1 - 0.35, TY0 + 1.3, 1.0
box((0.3, 0.3, 1.1), (BPX, BPY, 0.55), YEL); box((0.32, 0.32, 0.25), (BPX, BPY, 0.85), STRIPE)
plane(1.8, 0.45, ((RX0 + RX1) / 2, TY0 + 0.48, 2.5), (math.radians(90), 0, 0), SIGNST)
_bp = []
for k in range(6):
    c = mat('H_BarR', (0.85, 0.05, 0.05), 0.5) if 'H_BarR' not in bpy.data.materials else bpy.data.materials['H_BarR']
    _bp.append((k, c))
parts = []
for k in range(6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(BPX - 0.25 - k * 0.9 - 0.45, BPY, BPZ)); o = bpy.context.object; o.scale = (0.9, 0.08, 0.1)
    o.data.materials.append(bpy.data.materials['H_BarR'] if k % 2 == 0 else LINE); parts.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
BAR = bpy.context.object; BAR.name = 'Barrier'
bpy.context.scene.cursor.location = (BPX, BPY, BPZ); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
if not BAR.data.uv_layers: BAR.data.uv_layers.new(name='UVMap')
GRP = 'Hospital'
