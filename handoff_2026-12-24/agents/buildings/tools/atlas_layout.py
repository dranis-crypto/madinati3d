# Shared atlas layout (pixel rows, 2048 x 2048, 128 px/m horizontally, strip width = 16 m, glTF UV origin = top-left)
PXM = 128; SZ = 2048; STRIP_M = SZ / PXM          # 16 m
# MID_Wall: 4 wall finishes, 4 m each (floor-high pieces start at the strip bottom)
WALL = {'stone': 0, 'tile': 512, 'concrete': 1024, 'plaster': 1536}; WALL_H = 512
WALL_SRC = {'stone': ('granite_tile_03', 9), 'tile': ('rectangular_facade_tiles', 8), 'concrete': ('concrete_slab_wall', 7), 'plaster': ('beige_wall_001', 5)}
# MID_Glazing rows: (row0, height px). v3 repack (same 2048^2 atlas, no extra VRAM): curtain strips 48 px/m vertical,
# ribbon 96 px/m vertical, two shopfront strips (8 cells) at 107 px/m vertical; horizontal density stays 128 px/m everywhere.
G = {'curtain0': (0, 192), 'curtain1': (192, 192), 'curtain2': (384, 192),   # 4 m floor module: blue / silver / dark bronze-green
     'ribbon': (576, 192),     # 2.0 m strip window, mullions 1.6 m
     'shopA': (768, 320),      # 3.0 m shopfront, 4 cells of 4 m: cafe, convenience store, fashion, entrance A (glass double door)
     'shopB': (1088, 320),     # 3.0 m shopfront, 4 cells of 4 m: restaurant, pharmacy, bank/office lobby, entrance B (sliding doors)
     'punched': (1408, 256),   # 8 cells 2 x 2 m
     'resi': (1664, 256),      # 8 cells 2 x 2 m sliding doors with curtains
     'granite': (1920, 64),    # 1 m dark granite (tiling)
     'alu': (1984, 16), 'darkmetal': (2000, 16), 'louvre': (2016, 16), 'frosted': (2032, 16)}
G_HM = {'curtain0': 4.0, 'curtain1': 4.0, 'curtain2': 4.0, 'ribbon': 2.0, 'shopA': 3.0, 'shopB': 3.0}   # metres per strip height
CURTAIN_KEYS = ('curtain0', 'curtain1', 'curtain2')
CURTAIN_NAMES = {'curtain0': 'blue', 'curtain1': 'silver', 'curtain2': 'dark bronze-green'}
SHOP_CELLS = {0: 'cafe', 1: 'convenience', 2: 'fashion', 3: 'entrance_glass_doors', 4: 'restaurant', 5: 'pharmacy', 6: 'lobby', 7: 'entrance_sliding'}
SHOP_TYPES = (0, 1, 2, 4, 5, 6); SHOP_ENTRANCES = (3, 7)
def shop_cell_key(cell): return ('shopA' if cell < 4 else 'shopB'), (cell % 4) * 4.0      # strip, u offset (m)
def uv_strip(row, hpx, u_m, frac_v):
    """u in metres (wraps every 16 m), frac_v 0 = strip bottom, 1 = strip top"""
    return (u_m / STRIP_M, (row + hpx - frac_v * hpx) / SZ)
def uv_cell(row, hpx, cell, ncell, fu, fv, inset=1.5):
    w = SZ / ncell; x = cell * w + inset + fu * (w - 2 * inset); y = row + hpx - inset - fv * (hpx - 2 * inset)
    return (x / SZ, y / SZ)
