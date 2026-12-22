# ---------------- hospital grounds: one-way drop-off loop, visitor parking, entrance plaza, garden, ER road (all placed on a grid, symmetric)
GRP = 'Ext'
HEDGE = mat('H_Hedge', (1, 1, 1), 0.9, img='/home/claude/hospital/cards/hedge_tile.jpg'); TEXSCALE['H_Hedge'] = 0.9
TEXSCALE['H_Pave2'] = 0.45
REDP = mat('H_RedPaint', (0.55, 0.08, 0.07), 0.8); BLUEP = mat('H_BluePaint', (0.08, 0.25, 0.62), 0.8)
ROADER = mat('Road_ER', (1, 1, 1), 0.7, img=T + 'road_er.png', alpha=True); PICTD = mat('Road_Dis', (1, 1, 1), 0.7, img=T + 'pict_dis.png', alpha=True)
ARROW = mat('Road_Arrow', (1, 1, 1), 0.7, img=T + 'road_arrow.png', alpha=True)
TOTEM = mat('H_Totem', (0.16, 0.17, 0.19), 0.4, 0.3)
RZ, WZ = 0.03, 0.10                                     # road top, walk top
def road(x0, y0, x1, y1, m=ASPH): box((x1 - x0, y1 - y0, RZ + 0.02), ((x0 + x1) / 2, (y0 + y1) / 2, (RZ - 0.02) / 2), m)
def walk(x0, y0, x1, y1, m=PAVE, kerb='nsew'):
    box((x1 - x0, y1 - y0, WZ), ((x0 + x1) / 2, (y0 + y1) / 2, WZ / 2), m)
    k = 0.16
    if 's' in kerb: box((x1 - x0, k, WZ + 0.02), ((x0 + x1) / 2, y0 + k / 2, (WZ + 0.02) / 2), CONC)
    if 'n' in kerb: box((x1 - x0, k, WZ + 0.02), ((x0 + x1) / 2, y1 - k / 2, (WZ + 0.02) / 2), CONC)
    if 'w' in kerb: box((k, y1 - y0, WZ + 0.02), (x0 + k / 2, (y0 + y1) / 2, (WZ + 0.02) / 2), CONC)
    if 'e' in kerb: box((k, y1 - y0, WZ + 0.02), (x1 - k / 2, (y0 + y1) / 2, (WZ + 0.02) / 2), CONC)
def kerb_ring(x0, y0, x1, y1):                          # grass island edged with a raised kerb
    for (a, b, c, d) in ((x0, y0, x1, y0 + 0.2), (x0, y1 - 0.2, x1, y1), (x0, y0, x0 + 0.2, y1), (x1 - 0.2, y0, x1, y1)):
        box((c - a, d - b, 0.14), ((a + c) / 2, (b + d) / 2, 0.07), CONC)
def hedge(x0, y0, x1, y1, h=0.8):
    o = box((x1 - x0, y1 - y0, h), ((x0 + x1) / 2, (y0 + y1) / 2, h / 2), HEDGE)
    md = o.modifiers.new('b', 'BEVEL'); md.width = min(0.18, (min(x1 - x0, y1 - y0)) * 0.3); md.segments = 3
def paint(x0, y0, x1, y1, m=LINE): box((x1 - x0, y1 - y0, 0.006), ((x0 + x1) / 2, (y0 + y1) / 2, RZ + 0.004), m)
def decal(w, h, x, y, rz, m): plane(w, h, (x, y, RZ + 0.012), (0, 0, rz), m)
def zebra(x0, x1, y0, y1, along_x=True):
    if along_x:
        x = x0 + 0.25
        while x < x1 - 0.2: paint(x, y0, x + 0.5, y1); x += 1.0
    else:
        y = y0 + 0.25
        while y < y1 - 0.2: paint(x0, y, x1, y + 0.5); y += 1.0
# ---- roads
road(-21, -39, -15, -12); road(3, -39, 9, -12); road(-15, -18, 3, -12)          # entry lane, exit lane, drop-off lane
road(-26, -37.2, -21, -14.3)                                                       # parking bays (open onto the entry lane)
road(26, -39, 34, -27); road(22, -27, 36, -18.2)                                  # ER road + apron under the ER canopy
paint(22.2, -26.8, 35.8, -18.4, REDP); decal(7.0, 3.5, 30, -23.5, 0, ROADER)
paint(25.9, -39, 26.05, -27); paint(33.95, -39, 34.1, -27)                         # ER road edge lines
# lane markings: edge lines, arrows, give-way line, crossings
for xe in (-20.85, -15.15): paint(xe - 0.06, -38.6, xe + 0.06, -18.2)
for xe in (3.15, 8.85): paint(xe - 0.06, -38.6, xe + 0.06, -18.2)
paint(-14.8, -17.9, 2.8, -17.78); paint(-14.8, -12.22, 2.8, -12.1)
for (x, y, rz) in ((-18, -33, 0), (-18, -24, 0), (6, -24, math.pi), (6, -33, math.pi), (-11, -15, -math.pi / 2), (-1, -15, -math.pi / 2)):
    decal(1.0, 2.0, x, y, rz, ARROW)
paint(3.2, -36.4, 8.8, -36.1)                                                      # give-way line at the exit
zebra(-8, -4, -18, -12, False)                                                     # crossing on the drop-off lane (path -> plaza)
# parking: 9 bays of 2.5 m, the one nearest the entrance for disabled drivers
for k in range(10): paint(-26, -37.0 + k * 2.5 - 0.06, -21.6, -37.0 + k * 2.5 + 0.06)
paint(-26, -16.95, -21.6, -14.55, BLUEP); decal(1.8, 1.8, -23.6, -15.75, -math.pi / 2, PICTD)
for k in range(9): box((0.25, 1.6, 0.12), (-25.55, -35.75 + k * 2.5, 0.06), CONC)  # wheel stops
# ---- walks: building front, plaza (two-tone), path to the street through the island
walk(-24, -7, -12, -4, PAVE, 'sw'); walk(0, -7, 20, -4, PAVE, 'se')
walk(-21, -12, -12, -7, PAVE2, 'sw'); walk(0, -12, 9, -7, PAVE2, 'se'); walk(-12, -12, 0, -10, PAVE2, 's')
for x in (-18.0, -13.0, 1.0, 6.0):                                                 # tree grates in the plaza (symmetric about x -6)
    box((1.4, 1.4, 0.02), (x, -9.5, WZ + 0.01), FRAME)
walk(-8, -32, -4, -18, PAVE2, 'we'); walk(-8, -39, -4, -32, PAVE2, 'we')
# ---- island (x -15..3, y -32..-18): kerb, lawn, flower beds, low hedges along the path
kerb_ring(-15, -32, 3, -18)
for (x0, x1) in ((-14.6, -8.4), (-3.6, 2.6)):
    hedge(x0, -31.6, x1, -31.0, 0.6); hedge(x0, -19.0, x1, -18.4, 0.6)
    hedge(x0 if x0 > -14 else -14.6, -31.0, (x0 + 0.6) if x0 > -14 else -14.0, -19.0, 0.6) if False else None
    box((x1 - x0 - 2.0, 6.0, 0.06), ((x0 + x1) / 2, -25, 0.03), mat('H_Soil', (0.18, 0.12, 0.08), 0.95) if 'H_Soil' not in bpy.data.materials else bpy.data.materials['H_Soil'])
hedge(-14.6, -31.0, -14.0, -19.0, 0.6); hedge(2.0, -31.0, 2.6, -19.0, 0.6)
# ---- front lawn (x -15..3, y -39..-32): hospital totem sign, low hedge frame
box((1.4, 0.5, 4.2), (-12.0, -36.0, 2.1), TOTEM)
plane(1.25, 1.25, (-12.0, -36.26, 3.2), (math.radians(90), 0, 0), DECAL)
plane(1.3, 0.33, (-12.0, -36.26, 2.2), (math.radians(90), 0, 0), SIGN)
plane(1.25, 1.25, (-12.0, -35.74, 3.2), (math.radians(90), 0, math.pi), DECAL)
hedge(-14.4, -37.2, -9.6, -36.8, 0.5)
# ---- visitor parking buffer (x -30.2..-26): hedge and a tree row on the bay lines
hedge(-26.7, -37.0, -26.25, -14.5, 0.7)
# ---- garden (x 11..24, y -30..-8): hedge frame with openings, cross paths, 4 lawns
GX, GYc = 17.5, -19.0
for (a, b) in ((11.0, 16.1), (18.9, 24.0)):
    hedge(a, -30.0, b, -29.4, 0.8); hedge(a, -8.6, b, -8.0, 0.8)
for (a, b) in ((-30.0, -20.4), (-17.6, -8.0)):
    hedge(11.0, a, 11.6, b, 0.8)
hedge(23.4, -30.0, 24.0, -27.4, 0.8); hedge(21.4, -17.6, 22.0, -8.0, 0.8); hedge(21.4, -27.4, 22.0, -20.4, 0.8)   # east edge stays out of the ER apron
walk(16.3, -30, 18.7, -8, PAVE2, ''); walk(11, -20.2, 16.3, -17.8, PAVE2, ''); walk(18.7, -20.2, 21.4, -17.8, PAVE2, '')
walk(16.3, -8, 18.7, -7, PAVE2, '')
for (x, y) in ((14.95, -24.1), (20.05, -24.1), (14.95, -13.9), (20.05, -13.9)):
    box((2.4, 2.4, 0.05), (x, y, 0.025), bpy.data.materials['H_Soil'])
GRP = 'Hospital'
# ---- trees: rows on purpose (one species per row, same size, aligned with the layout)
TREE_SPOTS = []
for x in (-13.0, 1.0): TREE_SPOTS.append((x, -37.6, 'island', 1.35))               # front lawn, symmetric about the entrance axis
for x in (-18.0, -13.0, 1.0, 6.0): TREE_SPOTS.append((x, -9.5, 'island', 1.15))   # plaza tree grates
for y in (-34.5, -29.5, -24.5, -19.5): TREE_SPOTS.append((-28.3, y, 'island', 1.3))  # parking buffer row (between bays)
for (x, y) in ((14.95, -24.1), (20.05, -24.1), (14.95, -13.9), (20.05, -13.9)): TREE_SPOTS.append((x, y, 'jac', 0.32))   # garden
TREE_SPOTS.append((36.6, -37.0, 'island', 1.2))                                   # east of the ER road (clear of the canopy)
for x in range(-32, -15, 8): TREE_SPOTS.append((float(x), 32.5, 'island', 1.4))    # north lawn row (west of the back-ramp pit)
for y in (0.0, 8.0): TREE_SPOTS.append((-22.0, y, 'island', 1.2))                   # court between west wing and main block
for (x, y) in ((27.0, 0.0), (33.0, 0.0), (27.0, 8.0), (33.0, 8.0), (30.0, 19.0), (36.0, 19.0)): TREE_SPOTS.append((x, y, 'island', 1.3))
for xb in (-12.6, -11.5, -10.4, 0.4, -0.6, -1.6):                                    # island flower beds: shrubs on a grid filling each bed
    for yb in (-27.2, -26.0, -24.8, -23.6, -22.4):
        TREE_SPOTS.append((xb + (0.25 if round(yb * 10) % 24 == 0 else 0.0), yb, 'bush', 0.95))
for x in (12.2, 15.2, 19.8): TREE_SPOTS.append((x, -6.2, 'bush', 1.2))
for (x, y) in ((14.95, -24.1), (20.05, -24.1), (14.95, -13.9), (20.05, -13.9)):
    for (dx, dy) in ((-0.75, -0.75), (0.75, -0.75), (-0.75, 0.75), (0.75, 0.75)): TREE_SPOTS.append((x + dx, y + dy, 'bush', 0.75))   # flower beds      # along the front walk by the garden
# ---- street furniture (real models): lamps on the grid, bollards along the path, benches, bins, planters
for (x, y, rz) in ((-15.4, -31.6, 0), (2.6, -31.6, 0), (-28.3, -32.0, 0), (-28.3, -22.0, 0), (-28.3, -17.0, 0), (34.6, -36.0, math.pi), (36.8, -32.5, math.pi), (11.3, -8.3, 0), (20.9, -8.4, 0), (11.3, -29.7, 0), (23.0, -29.9, 0)):
    put('P_Lamp', x, y, 0.0, rz)
for y in (-38.0, -34.5, -31.0, -27.5, -24.0, -20.5):
    put('P_Bollard', -8.45, y, WZ, 0.0); put('P_Bollard', -3.55, y, WZ, math.pi)
for x in (-17.2, -11.6, -0.4, 5.2): put('P_Bench', x, -10.9, WZ, 0.0)            # backs to the building, facing the road
for (x, y, rz) in ((15.55, -27.8, math.pi / 2), (15.55, -10.2, math.pi / 2), (19.45, -27.8, -math.pi / 2), (19.45, -10.2, -math.pi / 2)):   # garden benches on the lawn beside the path, facing it
    put('P_Bench', x, y, 0.0, rz)
for (x, y) in ((-20.4, -11.4), (8.4, -11.4), (15.7, -9.0), (19.3, -29.0)): put('P_Bin', x, y, WZ)
for x in (-8.7, -3.3): put('P_Planter', x, -11.0, WZ)
for x in (-21.9, -21.2): pass
print('EXTERIOR', len(TREE_SPOTS), 'trees')
