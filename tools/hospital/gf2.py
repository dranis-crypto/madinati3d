# ---------------- ground floor, new parts: cafe (west wing), medicine pickup + changing room + 2 treatment rooms + resident doctors (glass part east of the lobby)
# furniture = real models (props2.py); here: floors, ceilings, walls, counters, signs, lights
G0 = 0.0; GCL = 3.5                                             # floor, ceiling underside
SLAB = mat('H_Clad', (0.86, 0.86, 0.84), 0.35)
MENU = mat('X_menu__e', (1, 1, 1), 0.5, img='/home/claude/godot/game/world/tokyo/hosp/x/menu.jpg', e=0.4)
STEEL = mat('C_Steel', (0.62, 0.64, 0.66), 0.25, 0.9)
# ================= cafe (x -37.7..-24.3, y -3.7..13.7)
GRP = 'In_Cafe'
room_floor(-37.75, -24.25, -3.75, 13.75, G0, WFLOOR, GCL, en=1.0)
box((13.6, 17.6, 0.2), (-31.0, 5.0, 3.7), SLAB)                                                # slab under the gym
box((4.4, LINK[1] - LINK[0] + 0.4, 0.12), (-22, (LINK[0] + LINK[1]) / 2, GCL + 0.06), CEIL); plane(1.2, 0.6, (-22, 4.65, GCL - 0.005), (math.pi, 0, 0), LAMP)
# counter along the north wall: front (wood) + marble top; back counter with shelves; espresso machine; menu board
box((7.0, 0.7, 1.05), (-32.0, 11.1, 0.525), WOOD); box((7.2, 0.85, 0.05), (-32.0, 11.1, 1.075), MARBLE)
box((7.0, 0.05, 0.12), (-32.0, 10.73, 0.06), JOINT)
box((7.4, 0.6, 0.9), (-32.0, 13.35, 0.45), CLAD); box((7.5, 0.65, 0.04), (-32.0, 13.33, 0.92), BLACK)
for zz in (1.5, 1.95): box((7.0, 0.3, 0.04), (-32.0, 13.5, zz), WOOD)
for k in range(14):                                                                           # cups / jars on the shelves
    m = (STEEL, CLAD, BLACK)[k % 3]; box((0.12, 0.12, 0.16 + (k % 2) * 0.06), (-35.0 + k * 0.45, 13.5, 1.6 + (k % 2) * 0.0), m)
box((0.7, 0.5, 0.48), (-33.6, 13.35, 1.18), STEEL); box((0.6, 0.06, 0.3), (-33.6, 13.08, 1.15), BLACK)   # espresso machine
box((0.35, 0.35, 0.5), (-30.6, 13.4, 1.19), STEEL)                                            # grinder
plane(3.2, 2.0, (-32.0, 13.66, 2.45), (math.radians(90), 0, 0), MENU)
for xx in (-34.5, -32.0, -29.5):                                                              # pendant lamps over the counter
    box((0.02, 0.02, 1.0), (xx, 11.1, GCL - 0.5), FRAME); box((0.42, 0.42, 0.22), (xx, 11.1, GCL - 1.1), BLACK)
    plane(0.36, 0.36, (xx, 11.1, GCL - 1.215), (math.pi, 0, 0), LAMP)
light(-32.0, 11.0, 2.4, 6.0, 0.9)
plate3(13, -19.6, 4.65, 2.95, math.pi / 2, 1.4)                                               # "cafe" over the lobby-side door
plate3(13, -24.4, 4.65, 2.95, -math.pi / 2, 1.4)
for (y, i) in ((9.0, 0), (11.6, 2)): photo(-24.42, y, 1.75, -math.pi / 2, i)
# ================= glass part east of the lobby (x 8.2..19.8, y -3.8..13.8)
GRP = 'In_East'
room_floor(8.15, 19.85, -3.85, 13.7, G0, VINYL, GCL, en=1.0)
wallx(8.0, 19.8, 2.5, G0, 3.5, [(9.8, 11.0), (15.4, 16.6)])                                   # corridor south wall: pickup store, changing room
wallx(8.0, 19.8, 4.7, G0, 3.5, [(9.5, 10.7), (13.4, 14.6), (17.3, 18.5)])                      # corridor north wall: treatment 1, 2, residents
wally(-3.8, 2.4, 12.6, G0, 3.5, [(-1.6, -0.4)])                                               # pickup | changing (inner door)
wally(4.8, 13.7, 12.1, G0, 3.5); wally(4.8, 13.7, 16.0, G0, 3.5)
box((2.0, 0.5, 0.06), (8.9, 0.6, 1.03), WOOD); box((0.9, 2.4, 0.9), (8.65, 0.6, 0.45), CLAD)  # pickup counter behind the hatch
box((0.02, 2.4, 1.1), (7.68, 0.6, 1.55), GLASSC)                                              # glass screen in the hatch
plate3(8, 7.67, 0.6, 2.45, -math.pi / 2, 1.6)                                                 # sign on the lobby side
plate3(10, 10.1, 4.585, 2.45, 0.0); plate3(11, 14.0, 4.585, 2.45, 0.0); plate3(12, 17.9, 4.585, 2.45, 0.0)   # facing the corridor (south side of the wall)
plate3(8, 10.4, 2.615, 2.45, math.pi); plate3(9, 16.0, 2.615, 2.45, math.pi)
box((3.0, 0.4, 0.45), (16.0, -0.6, 0.225), WOOD)                                              # changing room bench
box((11.6, 0.15, 3.5), (14.0, -3.7, 1.75), WALLI); box((0.15, 6.2, 3.5), (19.77, -0.7, 1.75), WALLI)      # privacy: solid inner walls behind the street glass (pickup store + changing room)
box((1.6, 0.03, 1.2), (14.0, 2.38, 1.6), MIRROR)                                              # mirror (corridor wall, room side)
for (x, i) in ((10.1, 3), (14.0, 4)): photo(x, 13.65, 1.75, 0.0, i)                          # treatment rooms
GRP = 'Hospital'
