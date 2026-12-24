# DOK_Industrial atlas layout (2048 x 1024, 128 px/m horizontally, glTF UV origin top-left). Own procedural work, CC0.
DW, DH = 2048, 1024; PXM = 128; STRIP_M = DW / PXM          # strips wrap every 16 m in U
K = {'clad0': (0, 64), 'clad1': (64, 64), 'clad2': (128, 64), 'clad3': (192, 64),   # vertical trapezoid cladding, 4 m tall strips (uniform vertically)
     'sandwich': (256, 128),      # horizontal-joint insulated panels, 4 m (joints every 1 m)
     'doors': (384, 384),         # 3 m tall cells (u in m): dock door+shelter 0-4, roller shutter 4-8, steel door 8-10, louvre 10-12, floor 12-15, props 15-16
     'poly': (768, 64),           # translucent ribbed polycarbonate band, 1 m
     'seam': (832, 64),           # standing-seam metal roof (u periodic 0.5 m, uniform in v)
     'galv': (896, 16), 'blue': (912, 16), 'green': (928, 16), 'yellow': (944, 16), 'hazard': (960, 16), 'rubber': (976, 16), 'orange': (992, 16), 'white': (1008, 16)}
CLAD_NAMES = {'clad0': 'silver grey', 'clad1': 'anthracite', 'clad2': 'off-white', 'clad3': 'steel blue'}
DOOR_CELLS = {'dock': (0.0, 4.0), 'roller': (4.0, 8.0), 'steel': (8.0, 10.0), 'louvre': (10.0, 12.0)}
FLOOR_CELL = (12.0, 15.0)                       # 3 x 3 m epoxy floor (whole door-row height)
PROP_CELLS = {'panel': (15.0, 16.0, 0.667, 1.0), 'timber': (15.0, 16.0, 0.333, 0.667), 'logend': (15.0, 16.0, 0.0, 0.333)}   # u0,u1,v0,v1 (fraction of row)
def uvk(key, u_m, frac_v):
    """strip key, u in metres (wraps 16 m), frac_v 0 = strip bottom .. 1 = top"""
    row, h = K[key]; return (u_m / STRIP_M, (row + h - frac_v * h) / DH)
def uv_door_row(u_m, frac_v, inset=1.0):
    row, h = K['doors']; return (u_m / STRIP_M, (row + h - inset - frac_v * (h - 2 * inset)) / DH)
