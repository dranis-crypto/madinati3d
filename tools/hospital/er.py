# ---------------- v0.36: emergency department inside the ER pavilion (x 22..36, y -18..-4) + link corridor to the east part of the hospital
PL4 = mat('X_plates4__e', (1, 1, 1), 0.4, img='/home/claude/godot/game/world/tokyo/hosp/x/plates4.png', e=0.6)
def plate4(row, x, y, z, rz, w=1.0):
    plane(w, w / 8, (x, y, z), (math.radians(90), 0, rz), PL4, (0, 1 - (row + 1) / 8, 1, 1 - row / 8))
EX0, EX1, EY0, EY1 = 22.15, 35.85, -17.85, -4.15
GRP = 'In_ER'
room_floor(EX0, EX1, EY0, EY1, 0.0, VINYL, GCL, en=1.1)
# ambulance doorway: frame around the sliding doors (leaves are separate objects ERDoor_L/R)
for xx in (26.45, 31.55): box((0.12, 0.35, 3.0), (xx, -17.85, 1.5), WF)
box((5.2, 0.35, 0.12), (29.0, -17.85, 3.0), WF)
plate4(5, 29.0, -17.62, 3.25, math.pi, 2.4)                                           # inside, over the doors
# triage counter (west of the entrance path), staff side to the west
box((0.75, 3.2, 1.05), (24.9, -12.6, 0.525), CLAD); box((0.95, 3.4, 0.05), (24.9, -12.6, 1.075), WOOD); box((0.04, 3.2, 0.4), (25.29, -12.6, 0.6), ACCENT)
box((0.55, 3.0, 0.04), (24.35, -12.6, 0.74), WOOD)
plate4(1, 24.9, -12.6, GCL - 0.5, -math.pi / 2, 1.6); plate4(1, 24.9, -12.6, GCL - 0.5, math.pi / 2, 1.6)
for zz in (GCL - 0.25,):
    for yy in (-13.3, -11.9): box((0.015, 0.015, 0.5), (24.9, yy, zz), FRAME)
# resuscitation room (north-west corner x 22.15..28, y -9.2..-4.15) with a wide door
wallx(22.15, 28.0, -9.2, 0.0, 3.5, [(24.4, 26.2)])
wally(-9.2, -4.15, 28.0, 0.0, 3.5)
plate4(2, 25.3, -9.315, 2.45, 0.0)
# 4 treatment bays along the east wall, separated by partitions; curtain rails in front
for k in range(5):
    yb = -16.6 + k * 2.75
    box((2.6, 0.1, 2.2), (34.55, yb, 1.1), WALLI)
for k in range(4):
    yc = -15.225 + k * 2.75
    box((0.04, 2.6, 0.04), (33.15, yc, 2.25), FRAME)
# waiting corner near the entrance (west wall), sign
plate4(6, 22.27, -15.6, 2.4, math.pi / 2)
# link corridor (glass part corridor y 2.6..4.6 at x 20 -> east to x 24.8 -> south to the ER north door x 22.4..24.8)
GRP = 'In_East'
box((4.8, 2.0, 0.06), (22.4, 3.6, 0.03), VINYL); box((2.4, 8.7, 0.06), (23.6, -0.15, 0.03), VINYL)
box((4.9, 0.25, 3.3), (22.45, 4.72, 1.65), CLAD); box((2.3, 0.25, 3.3), (21.15, 2.48, 1.65), CLAD)
box((0.25, 6.6, 3.3), (22.28, -0.81, 1.65), CLAD); box((0.25, 8.95, 3.3), (24.92, 0.17, 1.65), CLAD)
box((5.2, 2.5, 0.25), (22.5, 3.6, 3.42), CLAD); box((2.9, 9.0, 0.25), (23.6, -0.3, 3.42), CLAD)
box((4.8, 2.0, 0.08), (22.4, 3.6, 3.26), CEIL); box((2.4, 8.7, 0.08), (23.6, -0.15, 3.26), CEIL)
for yy in (3.6, -2.0): plane(1.0, 0.5, (23.4 if yy < 0 else 22.4, yy, 3.215), (math.pi, 0, 0), LAMP)
light(23.0, 1.5, 2.8, 6.0, 0.8)
plate4(3, 19.75, 3.6, 2.85, -math.pi / 2, 1.4)                                       # in the east corridor, pointing to the ER
GRP = 'Hospital'
