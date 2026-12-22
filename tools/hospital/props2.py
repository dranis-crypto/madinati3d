# ---------------- v0.35 furniture: real models from props_lib2.blend (Poly Haven CC0 + Sketchfab CC BY), placed with intent
N, S, E, W = math.pi, 0.0, math.pi / 2, -math.pi / 2          # rz that makes a model face north / south / east / west (models face -y at rz 0)
FZ = 3.86                                                       # first floor walking level
def door_double_y(yc, xw, z, room=1, w=2.0):                    # double swing door in a wall running along y (leaves rotated 90 degrees)
    i = DOOR[0]; DOOR[0] += 1
    put('P_DDFrame', xw, yc, z, E, 'PR_DDFrame_%d' % i, sx=(w + 0.36) / 2.4)
    put('P_DDLeafA', xw, yc + w / 2, z, E, 'SD_%d_A_%s' % (i, 'n' if room > 0 else 'p'), sx=w / 2.04)
    put('P_DDLeafB', xw, yc - w / 2, z, E, 'SD_%d_B_%s' % (i, 'p' if room > 0 else 'n'), sx=w / 2.04)
def photo_frames():
    for (x, y, z, rz) in FRAMES: put('P_Frame', x, y, z, rz)

WHITEB = mat('C_MedBox', (0.88, 0.9, 0.92), 0.6); BOXC2 = mat('C_Cardboard', (0.55, 0.4, 0.25), 0.9)
def shelf(x, y, z, rz, full=True):                  # steel shelf + boxes on its levels (levels at 0.13 / 0.6 / 1.07 / 1.54 m)
    put('P_SteelShelf', x, y, z, rz)
    c, s_ = math.cos(rz), math.sin(rz); n = 0
    for lv in ((0.13, 0.6, 1.07, 1.54) if full else (0.6, 1.07)):
        for j, u in enumerate((-0.3, 0.05, 0.33)):
            if (n * 7 + j * 3) % 5 == 0: n += 1; continue          # leave a few gaps
            w, d, h = (0.3, 0.32, 0.26) if (n + j) % 2 else (0.24, 0.28, 0.3)
            px, py = x + u * c, y + u * s_
            o = box((w, d, h), (px, py, z + lv + h / 2 + 0.01), WHITEB if (n + j) % 3 else BOXC2); o.rotation_euler = (0, 0, rz)
        n += 1
# ================= doors
door_single(-12.6, 6.22, FZ, 1, 1.2); door_single(-6.2, 6.22, FZ, 1, 1.2); door_single(-1.6, 6.22, FZ, 1, 1.2)      # director, deputy, doctor 1
door_single(0.4, 8.85, FZ, 1, 1.1); door_single(-12.5, 3.1, FZ, -1, 1.2)                                            # doctor 2, staff room
door_double_y(4.6, 7.85, FZ, 1, 2.0)                                                                                 # conference hall
door_double_y(3.6, 7.85, 0.03, 1, 2.0)                                                                               # ground: lobby -> east wing corridor
door_single(10.4, 2.5, 0.03, -1, 1.2); door_single(16.0, 2.5, 0.03, -1, 1.2)                                        # pickup store, changing room
door_single(10.1, 4.7, 0.03, 1, 1.2); door_single(14.0, 4.7, 0.03, 1, 1.2); door_single(17.9, 4.7, 0.03, 1, 1.2)   # treatment 1, 2, residents
door_single(-23.4, 2.0, GZ, -1, 1.2); door_single(15.0, 2.0, GZ, -1, 1.2)                                          # garage stores
# ================= first floor: director (x -19.7..-11.1, y 6.32..13.7)
put('P_ExecDesk', -15.0, 11.3, FZ, S); put('P_LeatherChair', -15.0, 12.5, FZ, S)
put('P_ArmChair', -15.8, 9.6, FZ, N + 0.15); put('P_ArmChair', -14.2, 9.6, FZ, N - 0.15)
put('P_Credenza', -15.0, 13.42, FZ, S); put('P_Vase', -16.6, 13.42, FZ + 0.68); put('P_Plant4', -13.6, 13.42, FZ + 0.68)
put('P_PC', -15.25, 11.35, FZ + 0.76, N, sx=0.85, sy=0.85, sz=0.85); put('P_DeskLamp', -14.2, 11.45, FZ + 0.76, N)
put('P_Sofa', -19.2, 8.4, FZ, E); put('P_CoffeeTable', -17.9, 8.4, FZ, S); put('P_Lounge', -16.6, 7.4, FZ, W + 0.5)
put('P_ShelfUnit', -11.5, 11.6, FZ, W); put('P_ShelfUnit', -11.5, 9.2, FZ, W)
put('P_Pachira', -19.1, 13.1, FZ); put('P_Plant1', -11.7, 6.9, FZ); put('P_Clock', -12.0, 6.36, FZ + 2.5, N)
# deputy (x -10.9..-5.1)
put('P_Desk', -8.0, 11.7, FZ, N); put('P_OfficeChair', -8.0, 12.6, FZ, S); put('P_PC', -8.2, 11.75, FZ + 0.76, N, sx=0.8, sy=0.8, sz=0.8)
put('P_ArmChair', -8.6, 10.3, FZ, N); put('P_ArmChair', -7.3, 10.3, FZ, N)
put('P_ShelfUnit', -10.55, 9.0, FZ, E); put('P_SideTable', -5.5, 13.2, FZ, S); put('P_Plant4', -5.5, 13.2, FZ + 0.55); put('P_Plant1', -10.4, 13.1, FZ)
# doctor 1 (x -4.9..-0.3): desk, exam couch, shelves
put('P_Desk', -2.6, 12.0, FZ, N); put('P_OfficeChair', -2.6, 12.9, FZ, S); put('P_Laptop', -2.8, 12.0, FZ + 0.76, N, sx=0.6, sy=0.6, sz=0.6)
put('P_MeetChair', -3.1, 10.8, FZ, N); put('P_MeetChair', -2.1, 10.8, FZ, N)
put('P_Stretcher', -4.35, 8.6, FZ, 0.0); put('P_ShelfUnit', -0.65, 8.2, FZ, W); put('P_Plant1', -0.8, 13.1, FZ)
# doctor 2 (x -0.1..7.7, y 8.95..13.7)
put('P_Desk', 4.6, 12.6, FZ, N); put('P_OfficeChair', 4.6, 13.3, FZ, S); put('P_PC', 4.4, 12.65, FZ + 0.76, N, sx=0.8, sy=0.8, sz=0.8)
put('P_MeetChair', 4.1, 11.4, FZ, N); put('P_MeetChair', 5.1, 11.4, FZ, N)
put('P_ShelfUnit', 7.35, 10.6, FZ, W); put('P_Sofa', 1.7, 9.6, FZ, N); put('P_Pachira', 7.1, 13.1, FZ)
# staff room (x -19.7..-10.6, y -3.7..3.0): table + chairs, sofa corner facing a TV, plants
put('P_CafeTable', -15.0, -0.4, FZ, 0.0, sx=0.75, sy=0.75, sz=0.76)
for k in range(4): put('P_MeetChair', -15.0 + 0.85 * math.sin(k * math.pi / 2), -0.4 - 0.85 * math.cos(k * math.pi / 2), FZ, k * math.pi / 2 + math.pi)
put('P_Sofa', -12.4, -3.1, FZ, N); put('P_RoundCoffee', -12.4, -1.8, FZ, 0.0, sx=0.55, sy=0.55, sz=0.9)
put('P_ArmChair', -11.2, -0.5, FZ, W); put('P_Plant1', -18.8, 2.4, FZ); put('P_Clock', -15.0, 2.98, FZ + 2.4, S)
# upper lobby (x -10.5..7.7, y -3.7..3.2): information desk + chair, two sofa groups, plants
put('P_OfficeChair', 3.2, 0.7, FZ, N); put('P_OfficeChair', 4.8, 0.7, FZ, N); put('P_PC', 4.0, 1.1, FZ + 0.74, S, sx=0.75, sy=0.75, sz=0.75)
put('P_Sofa', -5.2, -2.9, FZ, N); put('P_Sofa', -5.2, 1.7, FZ, S); put('P_CoffeeTable', -5.2, -0.6, FZ, W)
put('P_ArmChair', -7.6, -0.6, FZ, E); put('P_ArmChair', -2.8, -0.6, FZ, W)
put('P_Pachira', -9.9, -3.1, FZ); put('P_Pachira', 7.1, -3.1, FZ); put('P_Plant1', -9.9, 2.6, FZ); put('P_Plant1', 0.6, 5.5, FZ); put('P_Plant1', 7.1, 5.5, FZ)
# conference hall: chairs on the rows (facing north), presenter chair, screen stand, plants
for k in range(4):
    yy = 9.0 - k * 2.4
    for xa in (8.9, 15.1):
        for j in range(4): put('P_MeetChair', xa + 0.5 + j, yy - 0.55, FZ, N)
put('P_OfficeChair', 11.2, 12.9, FZ, S); put('P_Pachira', 8.8, 13.1, FZ); put('P_Pachira', 19.2, 13.1, FZ); put('P_Plant1', 19.3, -3.2, FZ)
# gym: treadmills facing the south glass, racks, benches, dumbbells, lockers
for x in (-36.0, -33.4, -30.8, -28.2): put('P_Treadmill', x, -2.3, FZ, E)
put('P_SquatRack', -35.0, 6.5, FZ, S); put('P_SquatRack', -31.4, 6.5, FZ, S)
put('P_InclineBench', -35.0, 2.4, FZ, S); put('P_InclineBench', -31.4, 2.4, FZ, S)
put('P_DumbRack', -37.2, 9.8, FZ, E); put('P_DumbRack', -37.2, 11.8, FZ, E)
for k in range(8): put('P_Locker', -34.0 + k * 0.52, 13.4, FZ, S)
put('P_Plant1', -24.8, -3.1, FZ); put('P_Plant1', -37.2, -3.1, FZ)
# ================= ground floor: cafe
for (x, y) in ((-35.6, -2.3), (-32.2, -2.3), (-28.8, -2.3)):
    put('P_CafeTable', x, y, 0.03, 0.0, sx=0.6, sy=0.6)
    for k in range(3): put('P_BarStool', x + 0.75 * math.sin(k * 2.094 + 0.5), y - 0.75 * math.cos(k * 2.094 + 0.5), 0.03)
put('P_Sofa', -37.1, 5.2, 0.03, E); put('P_RoundCoffee', -35.6, 5.2, 0.03, 0.0, sx=0.55, sy=0.55, sz=0.9); put('P_Lounge', -34.1, 5.2, 0.03, W)
put('P_Sofa', -37.1, 9.0, 0.03, E); put('P_RoundCoffee', -35.6, 9.0, 0.03, 0.0, sx=0.55, sy=0.55, sz=0.9); put('P_Lounge', -34.1, 9.0, 0.03, W)
for (x, y) in ((-29.0, 4.0), (-29.0, 7.6)):
    put('P_CafeTable', x, y, 0.03, 0.0, sx=0.6, sy=0.6)
    for k in range(4): put('P_BarStool', x + 0.75 * math.sin(k * math.pi / 2), y - 0.75 * math.cos(k * math.pi / 2), 0.03)
for k in range(5): put('P_BarStool', -34.4 + k * 1.2, 10.25, 0.03)                                                   # stools along the counter
put('P_Pachira', -37.1, 13.1, 0.03); put('P_Pachira', -24.9, -3.1, 0.03); put('P_Plant1', -24.8, 8.0, 0.03); put('P_Plant1', -26.8, 13.2, 0.03)
# east wing: pickup store shelves, changing room lockers, treatment rooms (bed sets), residents' room
shelf(12.15, -2.2, 0.03, W); shelf(12.15, -0.9, 0.03, W); shelf(9.2, -3.45, 0.03, S); put('P_Cart', 10.6, -1.6, 0.03, S)
for k in range(12): put('P_Locker', 13.2 + k * 0.52, -3.42, 0.03, N)
for k in range(6): put('P_Locker', 19.42, -0.6 + k * 0.52, 0.03, W)
put('P_WetSign', 17.0, 3.2, 0.03, 0.4)
KF = -math.pi / 2                                    # the hospital-room kit faces +x at rz 0: add KF to the usual facing values
for (x0, x1) in ((8.2, 12.1), (12.1, 16.0)):
    put('P_HBed', x0 + 1.3, 10.0, 0.03, 0.0)                                      # head against the west wall
    put('P_HMachine', x0 + 0.45, 11.35, 0.03, 0.0); put('P_HIV', x0 + 0.45, 8.75, 0.03, 0.0); put('P_HOxygen', x0 + 0.3, 12.9, 0.03, 0.0)
    put('P_HTable', x0 + 1.5, 8.55, 0.03, 0.0); put('P_HCabinet', x1 - 0.35, 12.9, 0.03, math.pi); put('P_HChair', x1 - 0.8, 9.6, 0.03, math.pi)
    put('P_HTv', x1 - 0.2, 10.0, 1.6, math.pi)
put('P_Sofa', 19.3, 9.0, 0.03, W); put('P_RoundCoffee', 18.0, 9.0, 0.03, 0.0, sx=0.5, sy=0.5, sz=0.9)
put('P_Desk', 17.9, 12.6, 0.03, N); put('P_OfficeChair', 17.9, 13.25, 0.03, S); put('P_PC', 17.7, 12.65, 0.79, N, sx=0.8, sy=0.8, sz=0.8)
put('P_ShelfUnit', 16.4, 6.4, 0.03, E); put('P_Plant1', 19.3, 5.4, 0.03)
# north wing: medical supplies store (old director's room x -37.7..-24, y 17.6..25.7)
for k in range(5): shelf(-36.8 + k * 1.1, 25.35, 0.04, S)
for k in range(4): shelf(-37.35, 19.0 + k * 1.1, 0.04, E)
put('P_Cart', -30.0, 21.0, 0.04, S); put('P_Cart', -27.4, 21.0, 0.04, S)
# garage stores
for k in range(6): shelf(-29.0 + k * 1.1, 7.45, GZ, S)
for k in range(8): shelf(10.4 + k * 1.1, 7.45, GZ, S)
put('P_Cart', 17.5, 4.6, GZ, W)
print('PROPS2', len(PROPS), 'DOORS', DOOR[0])

# ================= emergency department
for k in range(4):
    yc = -15.225 + k * 2.75
    put('P_HBed', 34.6, yc, 0.03, math.pi); put('P_HMachine', 35.45, yc + 0.85, 0.03, math.pi); put('P_HIV', 35.45, yc - 0.85, 0.03, math.pi)
put('P_HBed', 25.1, -6.6, 0.03, -math.pi / 2); put('P_ORLight', 25.1, -6.6, GCL, 0.0); put('P_HMachine', 26.6, -5.0, 0.03, -math.pi / 2)
put('P_HOxygen', 23.0, -4.75, 0.03, -math.pi / 2); put('P_ECG', 23.4, -8.3, 0.03, N); put('P_Cart', 27.2, -8.4, 0.03, W); put('P_HIV', 23.6, -6.0, 0.03, 0.0)
put('P_OfficeChair', 24.15, -13.3, 0.03, E); put('P_OfficeChair', 24.15, -11.9, 0.03, E); put('P_PC', 24.4, -12.6, 0.78, W, sx=0.8, sy=0.8, sz=0.8)
for k in range(4): put('P_HChair', 22.65, -17.1 + k * 0.62, 0.03, 0.0)
put('P_Wheelchair', 30.9, -16.7, 0.03, 0.3); put('P_Stretcher', 27.6, -15.9, 0.03, math.pi / 2)
put('P_HCabinet', 30.4, -4.45, 0.03, -math.pi / 2); put('P_HCabinet', 31.0, -4.45, 0.03, -math.pi / 2); put('P_Plant1', 22.6, -13.4 + 3.0, 0.03)
photo_frames()
print('PROPS2b', len(PROPS))
