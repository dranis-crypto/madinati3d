# ---------------- underground garage (level -1), staff only: x -38..20, y -36..8, floor at -4.6 (clear height 3.9 m)
# entered by an open ramp trench on the west side (7 m wide, 11 %), closed by a big automatic roll-up door at y -10
TY0, TY1 = RY0, RY1                        # trench ends (-39, -10); rooms.py reuses RY0/RY1 so copy them now
SIGNPK = mat('Sign_P', (1, 1, 1), 0.4, img=T + 'sign_p.png', e=1)
SIGNST = mat('Sign_Staff', (1, 1, 1), 0.4, img=T + 'sign_staff.png', e=0.8)
GFLOOR = mat('H_GFloor', (0.62, 0.63, 0.64), 0.5, img=PT + 'Concrete034_Color.jpg'); GWALL = mat('H_GWall', (0.78, 0.78, 0.76), 0.8)
STRIPE = mat('H_Stripe', (0.1, 0.1, 0.1), 0.6); TEXSCALE['H_GFloor'] = 0.2
GX0, GX1, GY0, GY1, GZ, GC = -38.0, 20.0, -36.0, 8.0, -4.6, -0.6        # GC: ceiling underside
SLOPE = 0.1095; RAMP_END = TY0 + (-GZ) / SLOPE                          # y where the ramp reaches the floor (~3.0)
def ramp_z(y): return max(GZ, -(y - TY0) * SLOPE)
H_ = GC - GZ; zc_ = GZ + H_ / 2
for half, (xa, xb) in (('In_GarW', (GX0, -9.0)), ('In_GarE', (-9.0, GX1))):
    GRP = half
    box((xb - xa, GY1 - GY0, 0.3), ((xa + xb) / 2, (GY0 + GY1) / 2, GZ - 0.15), GFLOOR)
    for ly in (-27.7, -11.7, -0.5):
        lx = xa + 6
        while lx < xb - 2:
            if not (RX0 - 1 < lx < RX1 + 1 and ly < RAMP_END): box((3.0, 0.15, 0.06), (lx, ly, GC - 0.05), LAMP)
            lx += 7
    for lx in [xa + 7 + 10 * k for k in range(int((xb - xa) / 10))]:
        for ly in (-27.7, -11.7, 0.5): light(lx, ly, GC - 0.5, 10.0, 1.0)
GRP = 'In_GarW'
box((RX1 - GX0, GY1 - RY1, 0.2), ((GX0 + RX1) / 2, (GY1 + RY1) / 2, GC + 0.1), CEIL)            # ceiling over the ramp's covered part
box((GX1 - RX1, GY1 - GY0, 0.2), ((GX1 + RX1) / 2, (GY0 + GY1) / 2, GC + 0.1), CEIL)
# perimeter walls
box((0.3, GY1 - TY0, -GZ + 0.3), (GX0 + 0.15, (GY1 + TY0) / 2, GZ / 2 - 0.15), GWALL)           # west (also trench wall up to grade)
box((GX1 - GX0, 0.3, H_), ((GX0 + GX1) / 2, GY1 - 0.15, zc_), GWALL)
box((0.3, GY1 - GY0, H_), (GX1 - 0.15, (GY0 + GY1) / 2, zc_), GWALL)
box((GX1 - RX1, 0.3, H_), ((GX1 + RX1) / 2, GY0 + 0.15, zc_), GWALL)
box((0.3, RY1 - TY0, -GZ + 0.3), (RX1 + 0.15, (TY0 + RY1) / 2, GZ / 2 - 0.15), GWALL)          # trench east wall (grade .. floor)
box((RX1 - RX0, 0.3, -GC), ((RX0 + RX1) / 2, RY1 + 0.15, GC / 2), GWALL)                         # header above the door (ceiling .. grade)
for wx in (GX0 + 0.31, GX1 - 0.31): box((0.02, GY1 - GY0, 0.9), (wx, (GY0 + GY1) / 2, GZ + 0.45), YEL)
box((GX1 - GX0, 0.02, 0.9), ((GX0 + GX1) / 2, GY1 - 0.31, GZ + 0.45), YEL)
# the ramp (grade at y -39 -> floor at RAMP_END), with a kerb + rail on its open (east) side inside the garage
rbm = bmesh.new()
vs = [rbm.verts.new(p) for p in ((RX0, TY0, 0.0), (RX1, TY0, 0.0), (RX1, RAMP_END, GZ), (RX0, RAMP_END, GZ))]
rbm.faces.new(vs); vb = [rbm.verts.new((v.co.x, v.co.y, v.co.z - 0.3)) for v in vs]; rbm.faces.new(vb[::-1])
for i in range(4): rbm.faces.new((vs[i], vb[i], vb[(i + 1) % 4], vs[(i + 1) % 4]))
rme2 = bpy.data.meshes.new('gramp'); rbm.to_mesh(rme2); ro2 = bpy.data.objects.new('gramp', rme2); sc.collection.objects.link(ro2); ro2.data.materials.append(CONC); OBJS.append(ro2); ro2['grp'] = GRP
for k in range(int((RAMP_END - RY1) / 2)):
    y = RY1 + 1 + k * 2; z = ramp_z(y)
    box((0.06, 0.06, 1.0), (RX1 + 0.1, y, z + 0.5), FRAME)
yb = (RY1 + RAMP_END) / 2; zb = (ramp_z(RY1) + ramp_z(RAMP_END)) / 2
o = box((0.06, RAMP_END - RY1, 0.06), (RX1 + 0.1, yb, zb + 1.0), FRAME); o.rotation_euler = (math.atan(SLOPE), 0, 0)
# trench guard rails at grade + entrance gantry with signs
for xr in (RX0 - 0.05, RX1 + 0.05):
    box((0.06, RY1 - TY0, 0.06), (xr, (TY0 + RY1) / 2, 1.0), FRAME)
    for yy in range(int(TY0), int(RY1) + 1, 2): box((0.06, 0.06, 1.0), (xr, yy, 0.5), FRAME)
for xx in (RX0 + 0.3, RX1 - 0.3): box((0.15, 0.15, 3.6), (xx, TY0 + 0.6, 1.8), FRAME)
box((RX1 - RX0, 0.2, 0.9), ((RX0 + RX1) / 2, TY0 + 0.6, 3.8), FRAME); plane(1.6, 0.8, ((RX0 + RX1) / 2 - 1.5, TY0 + 0.48, 3.8), (math.radians(90), 0, 0), SIGNPK)
plane(2.4, 0.6, ((RX0 + RX1) / 2 + 1.2, TY0 + 0.48, 3.8), (math.radians(90), 0, 0), SIGNST)
plane(2.0, 1.0, ((RX0 + RX1) / 2, RY1 - 0.02, GC / 2 - 0.05), (math.radians(90), 0, 0), SIGNPK)   # on the header above the door
# parking bays (2.5 m) and columns
def bays(xa, xb, y0, y1):
    x = xa
    while x <= xb + 0.01:
        box((0.12, abs(y1 - y0), 0.01), (x, (y0 + y1) / 2, GZ + 0.006), LINE); x += 2.5
for (ya, yb_) in ((-35.7, -30.7), (-24.7, -19.7), (-19.7, -14.7), (-8.7, -3.7), (2.7, 7.7)):
    GRP = 'In_GarW'; bays(-29.5, -11.0, ya, yb_)
    GRP = 'In_GarE'; bays(-8.0, -0.5 if ya > 2 else 19.5, ya, yb_)
GRP = 'In_GarE'; bays(10.0, 19.5, 2.7, 7.7)
for cyc in (-19.7, -3.7, 2.7):
    for cxc in (-25.5, -18.0, -10.5, -3.0, 4.5, 12.0):
        GRP = 'In_GarW' if cxc < -9 else 'In_GarE'
        if cyc == 2.7 and -1 < cxc < 9: continue
        box((0.6, 0.6, H_), (cxc, cyc, zc_), GWALL); box((0.62, 0.62, 1.0), (cxc, cyc, GZ + 0.5), YEL)
        for k in range(3): box((0.63, 0.63, 0.12), (cxc, cyc, GZ + 0.15 + k * 0.33), STRIPE)
for (ax, ay) in ((-34.0, 6.0), (-20.0, -11.7), (5.0, -11.7), (-20.0, -27.7), (5.0, -27.7)):
    GRP = 'In_GarW' if ax < -9 else 'In_GarE'
    box((1.6, 0.25, 0.01), (ax, ay, GZ + 0.007), YEL)
# lift lobby under the lobby lifts (fronts are real models, placed in props.py)
GRP = 'In_GarE'
box((7.0, 0.04, H_), (4.0, GY1 - 0.33, zc_), WALLI)
plane(1.6, 0.8, (4.0, GY1 - 0.37, GZ + 3.0), (math.radians(90), 0, 0), SIGNL)
box((8.0, 4.0, 0.03), (4.0, GY1 - 2.3, GZ + 0.015), MARBLE)
GRP = 'Hospital'
