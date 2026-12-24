import sys, json; sys.path.insert(0, '/home/claude/agents/design/tools')
from iconlib import *
D = '/home/claude/agents/design/'
_T = json.load(open(D + 'buildings.json'))['types']; kinds = [k for k in ICONS if k in _T and _T[k]['tier'] >= 1]; cell = 64; cols = 8; rows = (len(kinds) + cols - 1) // cols
at = Image.new('RGBA', (cols * cell, rows * cell), (0, 0, 0, 0)); idx = {}
for i, k in enumerate(kinds):
    im = icon_image(k, 26); x, y = (i % cols) * cell, (i // cols) * cell
    at.alpha_composite(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2)); idx[k] = {'rect': [x, y, cell, cell], 'color': ICONS[k][0], 'tier': ICONS[k][2]}
at.save(D + 'map_icons_atlas.png'); json.dump({'cell': cell, 'icon_half_size_px': 26, 'icons': idx}, open(D + 'map_icons_atlas.json', 'w'), indent=0)
# readable sheet
F = ImageFont.truetype(FONT, 15); FS = ImageFont.truetype(FONT, 12)
sheet = Image.new('RGBA', (1200, 70 + rows * 0 + ((len(kinds) + 5) // 6) * 92), (30, 31, 34, 255)); d = ImageDraw.Draw(sheet)
d.text((600, 26), 'Madinati3D map icon set (flat rounded square, white glyph)  -  right: true size on minimap (s=8) and full map (s=11)', font=F, fill='white', anchor='mm')
for i, k in enumerate(kinds):
    x, y = 20 + (i % 6) * 197, 60 + (i // 6) * 92
    sheet.alpha_composite(icon_image(k, 22), (x, y)); sheet.alpha_composite(icon_image(k, 8), (x + 58, y + 16)); sheet.alpha_composite(icon_image(k, 11), (x + 84, y + 12))
    d.text((x + 116, y + 14), k, font=F, fill='white'); d.text((x + 116, y + 36), f"{ICONS[k][0]}  tier {ICONS[k][2]}", font=FS, fill=(180, 180, 180))
sheet.convert('RGB').save(D + 'icons_all.png'); print(len(kinds), 'icons')
