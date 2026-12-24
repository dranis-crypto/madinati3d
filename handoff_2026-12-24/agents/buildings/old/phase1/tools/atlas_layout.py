# Shared atlas layout (pixel rows, 2048 x 2048, 128 px/m, strip width = 16 m, glTF UV origin = top-left)
PXM = 128; SZ = 2048; STRIP_M = SZ / PXM          # 16 m
# MID_Wall: 4 wall finishes, 4 m each (floor-high pieces start at the strip bottom)
WALL = {'stone': 0, 'tile': 512, 'concrete': 1024, 'plaster': 1536}; WALL_H = 512
WALL_SRC = {'stone': ('granite_tile_03', 9), 'tile': ('rectangular_facade_tiles', 8), 'concrete': ('concrete_slab_wall', 7), 'plaster': ('beige_wall_001', 5)}
# MID_Glazing rows: (row0, height px)
# v2: three curtain-wall tints (4 m floor module at 64 px/m vertical, 128 px/m horizontal), trims compressed to 16 px (uniform materials)
G = {'curtain0': (0, 256), 'curtain1': (256, 256), 'curtain2': (512, 256),   # blue-grey / neutral dark / green-grey low-e
     'ribbon': (768, 256),     # 2.0 m strip window, mullions 1.6 m
     'shop': (1024, 384),      # 3.0 m shopfront, 4 m bays, bay 3 (12..16 m) = entrance door
     'punched': (1408, 256),   # 8 cells 2 x 2 m
     'resi': (1664, 256),      # 8 cells 2 x 2 m sliding doors with curtains
     'granite': (1920, 64),    # 1 m dark granite (tiling)
     'alu': (1984, 16), 'darkmetal': (2000, 16), 'louvre': (2016, 16), 'frosted': (2032, 16)}
CURTAIN_KEYS = ('curtain0', 'curtain1', 'curtain2')
def uv_strip(row, hpx, u_m, frac_v):
    """u in metres (wraps every 16 m), frac_v 0 = strip bottom, 1 = strip top"""
    return (u_m / STRIP_M, (row + hpx - frac_v * hpx) / SZ)
def uv_cell(row, hpx, cell, ncell, fu, fv, inset=1.5):
    w = SZ / ncell; x = cell * w + inset + fu * (w - 2 * inset); y = row + hpx - inset - fv * (hpx - 2 * inset)
    return (x / SZ, y / SZ)
