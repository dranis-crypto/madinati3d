# ---------------- first floor (z 3.8), staff only: upper lobby + information desk, director, deputy, 2 doctors' offices, staff room,
# conference hall (glass part, east) and staff gym (west wing) - all furniture is real models (props2.py); this file builds rooms, walls, floors, lights
F = 3.8; FL = F + 0.06; FC = F + 3.3
X0F, X1F, Y0F, Y1F = -19.7, 7.7, -3.7, 13.7
# ================= main block
GRP = 'In_F1W'
# corridor (y 3.2..6.12) + upper lobby (x -10.5..7.7, y -3.7..3.2): marble; offices: wood
room_floor(X0F, -7.0, 3.1, 6.32, F, MARBLE, FC); room_floor(-10.5, -7.0, Y0F, 3.1, F, MARBLE, FC)
GRP = 'In_F1E'
room_floor(-7.0, X1F, Y0F, 6.32, F, MARBLE, FC)
# corridor north wall with the office doors; passage to doctor 2 at x -0.2..1.0; lift block x 1..7.7
GRP = 'In_F1W'; wallx(X0F, -7.0, 6.22, FL, 3.24, [(-13.2, -12.0), (-6.8 - 0.0, -5.6)][:1])
GRP = 'In_F1E'; wallx(-7.0, -0.2, 6.22, FL, 3.24, [(-6.8, -5.6), (-2.2, -1.0)])
box((6.7, 2.5, 3.24), (4.35, 7.5, FL + 1.62), WALLI)                              # lift shafts block
wally(6.32, Y1F, -0.2, FL, 3.24)                                                    # doctor 1 | passage
wallx(-0.2, X1F, 8.85, FL, 3.24, [(-0.15, 0.95)])                                   # doctor 2 south wall (door from the passage)
GRP = 'In_F1W'; wally(6.32, Y1F, -11.0, FL, 3.24)                                  # director | deputy
GRP = 'In_F1E'; wally(6.32, Y1F, -5.0, FL, 3.24)                                   # deputy | doctor 1
# staff room (x -19.7..-10.5, y -3.7..3.1): corridor wall with a door, partition to the upper lobby
GRP = 'In_F1W'; wallx(X0F, -10.5, 3.1, FL, 3.24, [(-13.1, -11.9)]); wally(Y0F, 3.0, -10.5, FL, 3.24)
# plates (corridor side, facing the corridor)
GRP = 'In_F1W'; plate3(0, -14.0, 6.105, F + 1.9, 0.0); plate3(4, -14.4, 3.215, F + 1.9, math.pi)
GRP = 'In_F1E'; plate3(1, -7.6, 6.105, F + 1.9, 0.0); plate3(2, -3.0, 6.105, F + 1.9, 0.0); plate3(3, 0.4, 6.105, F + 2.75, 0.0, 0.9)
plate3(5, 7.6, 4.6, F + 2.85, -math.pi / 2, 1.4); plate3(6, -19.6, 4.65, F + 2.85, math.pi / 2, 1.4)
# --- office floors (wood + rugs), ceilings, lights, skirting
GRP = 'In_F1W'
room_floor(X0F, -11.1, 6.32, Y1F, F, WFLOOR, FC, en=1.0); box((4.2, 3.0, 0.012), (-15.0, 10.6, FL + 0.03), RUG2)    # director
room_floor(-10.9, -7.0, 6.32, Y1F, F, WFLOOR, FC)
room_floor(X0F, -10.6, Y0F, 3.0, F, WFLOOR, FC)                                                                      # staff room
GRP = 'In_F1E'
room_floor(-7.0, -5.1, 6.32, Y1F, F, WFLOOR, None)
room_floor(-4.9, -0.3, 6.32, Y1F, F, WFLOOR, FC)
room_floor(-0.1, X1F, 8.95, Y1F, F, WFLOOR, FC)
box((5.6, 3.6, 0.012), (-5.2, -0.6, FL + 0.03), RUG2)                                                                 # lounge rug in the upper lobby
# --- information desk facing the lifts (x 1.8..6.2, y 1.2..2.0)
box((4.4, 0.75, 1.05), (4.0, 1.6, FL + 0.525), CLAD); box((4.6, 0.95, 0.05), (4.0, 1.6, FL + 1.075), WOOD)
box((4.4, 0.04, 0.4), (4.0, 1.98, FL + 0.6), ACCENT); plate3(7, 4.0, 2.01, FL + 0.6, math.pi, 1.8)
box((4.2, 0.55, 0.04), (4.0, 1.1, FL + 0.74), WOOD)                                                                  # work top (staff side)
plate3(7, 4.0, 1.6, FC - 0.55, math.pi, 1.6); plate3(7, 4.0, 1.6, FC - 0.55, 0.0, 1.6)                               # hanging sign, both sides
for xx in (3.3, 4.7): box((0.015, 0.015, 0.5), (xx, 1.6, FC - 0.25), FRAME)
# --- walls with photos
GRP = 'In_F1W'
for (x, i) in ((-18.6, 0), (-16.8, 2), (-15.0, 1)): photo(x, 6.34, F + 1.75, math.pi, i)                              # director: south wall (room side)
photo(-8.0, 13.66, F + 1.8, 0.0, 3)                                                                                   # deputy: north wall
for (y, i) in ((-1.5, 4), (1.2, 5)): photo(-10.62, y, F + 1.7, -math.pi / 2, i)                                       # staff room (partition, west face)
GRP = 'In_F1E'
for (y, i) in ((-2.2, 2), (0.4, 1)): photo(-10.38, y, F + 1.8, math.pi / 2, i)                                       # upper lobby: partition east face
photo(-2.6, 13.66, F + 1.8, 0.0, 4); photo(4.0, 13.66, F + 1.8, 0.0, 0)
# --- staff room kitchenette (west wall): base units, worktop, sink, fridge, coffee machine
GRP = 'In_F1W'
box((0.62, 4.6, 0.88), (-19.38, -0.9, FL + 0.44), CLAD); box((0.66, 4.64, 0.04), (-19.37, -0.9, FL + 0.9), BLACK)
box((0.04, 4.6, 0.6), (-19.66, -0.9, FL + 1.25), MARBLE)
box((0.35, 1.8, 0.7), (-19.5, -0.9, FL + 1.85), CLAD)                                                                 # wall cupboards
box((0.45, 0.55, 0.05), (-19.4, -1.6, FL + 0.9), FRAME); box((0.36, 0.3, 0.42), (-19.45, 0.2, FL + 1.13), BLACK)
box((0.72, 0.72, 1.9), (-19.34, 2.3, FL + 0.95), FRAME)                                                               # fridge (steel)
# ================= conference hall (glass part x 8.2..19.8, y -3.8..13.8)
GRP = 'In_Hall'
room_floor(8.15, 19.85, -3.85, 13.7, F, CARPET, FC, en=1.0)
box((4.6, 0.12, 2.6), (14.0, 13.62, FL + 1.75), SCREEN); box((4.8, 0.08, 2.8), (14.0, 13.66, FL + 1.75), JOINT)    # wall screen
box((5.0, 2.0, 0.15), (14.0, 12.2, FL + 0.075), WFLOOR)                                                             # low stage
box((1.6, 0.6, 0.75), (11.2, 12.3, FL + 0.525), WOOD)                                                               # presenter table
for k in range(4):                                                                                                 # 4 rows of tables, 2 blocks (aisle x 14)
    yy = 9.0 - k * 2.4
    for xa in (8.9, 15.1):
        box((4.0, 0.55, 0.04), (xa + 2.0, yy, FL + 0.74), WOOD); box((4.0, 0.03, 0.4), (xa + 2.0, yy + 0.26, FL + 0.5), WOOD)
        for xl in (xa + 0.1, xa + 3.9): box((0.05, 0.5, 0.72), (xl, yy, FL + 0.36), FRAME)
plate3(5, 8.05, 4.6, F + 2.85, math.pi / 2, 1.4)
# ================= staff gym (west wing x -37.7..-24.3, y -3.7..13.7)
GRP = 'In_Gym'
room_floor(-37.75, -24.25, -3.75, 13.75, F, RUBBER, FC, en=1.0)
box((0.03, 9.0, 2.2), (-37.67, 5.0, FL + 1.35), MIRROR)                                                              # mirror wall (west)
box((0.04, 9.2, 0.1), (-37.65, 5.0, FL + 2.5), FRAME); box((0.04, 9.2, 0.1), (-37.65, 5.0, FL + 0.2), FRAME)
plane(8.0, 2.0, (-24.42, 9.0, F + 2.2), (math.radians(90), 0, math.pi / 2), GYMW)                                    # graphic on the east wall
box((0.6, 0.6, 1.2), (-24.7, 12.8, FL + 0.6), CLAD); box((0.3, 0.3, 0.45), (-24.7, 12.8, FL + 1.42), GLASSC)          # water cooler
# ================= links (both levels) are plain corridors: floor in hosp_build, ceiling + lamps here
GRP = 'In_F1W'
box((4.4, LINK[1] - LINK[0] + 0.4, 0.12), (-22, (LINK[0] + LINK[1]) / 2, FC + 0.06), CEIL); plane(1.2, 0.6, (-22, 4.65, FC - 0.005), (math.pi, 0, 0), LAMP)
bpy.data.objects.remove(PLANT_SRC)
GRP = 'Hospital'
