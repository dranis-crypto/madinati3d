# countryside_zone_map.png: the new rural zone (hillshade + zones + roads by class + viewpoints)
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from terrain import load_dem, hillshade
from PIL import Image, ImageDraw, ImageFont
H, m = load_dem(); Z = json.load(open(D + 'zones.json')); R = json.load(open(D + 'roads.json')); BJ = json.load(open(D + 'buildings.json'))
X0, Z0 = m['origin_godot']; cell = m['cell_m']; S = 0.42
W, Hh = int((3960 - 1690) * S) + 1, int((1375 + 1395) * S) + 1
hs = hillshade(H, cell)
hmin, hmax = H.min(), H.max(); t = (H - hmin) / (hmax - hmin)
rgb = np.stack([60 + 120 * t, 70 + 100 * t, 55 + 80 * t], -1) * (0.45 + 0.75 * hs[..., None])
img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((W, Hh), Image.BILINEAR).convert('RGB'); d = ImageDraw.Draw(img, 'RGBA')
P = lambda x, z: ((x - 1690) * S, (z + 1395) * S)
COL = {'forest': (20, 90, 40, 120), 'desert': (220, 180, 110, 90), 'mountains': (230, 230, 240, 40), 'lake': (40, 90, 160, 230), 'mine_pit': (120, 90, 60, 200),
       'arable_plot': (150, 110, 60, 170), 'harvest_field': (210, 190, 60, 210)}
for a in Z['areas']:
    if a['type'] in COL: d.polygon([P(*p) for p in a['poly']], fill=COL[a['type']], outline=(255, 255, 255, 90) if 'plot' in a['type'] or 'field' in a['type'] else None)
# contour lines every 25 m
from skimage import measure
for lv in range(25, int(hmax), 25):
    for c in measure.find_contours(H, lv):
        pts = [((X0 + q[1] * cell - 1690) * S, (Z0 + q[0] * cell + 1395) * S) for q in c[::3]]
        if len(pts) > 2: d.line(pts, fill=(255, 255, 255, 45 if lv % 100 else 90), width=1)
RC = {'expressway': ((235, 185, 70), 5), 'ramp': ((225, 175, 70), 2), 'rural_paved': ((230, 230, 230), 3), 'mountain_road': ((255, 120, 80), 3), 'dirt': ((170, 140, 100), 2), 'desert_track': ((240, 210, 150), 2)}
for r in R['roads']:
    if r['cls'] in RC and r['id'].startswith('c_'):
        c, w = RC[r['cls']]; pts = [P(p[0], p[1]) for p in r['pts']]
        if r['cls'] == 'desert_track':
            for i in range(0, len(pts) - 1, 2): d.line([pts[i], pts[i + 1]], fill=c, width=w)
        else: d.line(pts, fill=c, width=w, joint='curve')
F = ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf', 14); FB = ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf', 20)
for p in Z['points']:
    x, y = P(*p['pos']); d.polygon([(x, y - 8), (x - 7, y + 5), (x + 7, y + 5)], fill=(255, 255, 255), outline=(0, 0, 0)); d.text((x + 9, y - 8), p['name'] + f" ({p['height_m']:.0f} m)", font=F, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
for b in BJ['buildings']:
    if b['type'] in ('farm', 'logging', 'mine'):
        x, y = P(*b['icon_pos']); d.rectangle((x - 6, y - 6, x + 6, y + 6), fill=(255, 220, 60), outline=(0, 0, 0)); d.text((x + 9, y - 2), b['name'], font=F, fill=(255, 230, 120), stroke_width=2, stroke_fill=(0, 0, 0))
for nm, (x, z) in {'BLACK FOREST': (2150, -1250), 'DOLOMITES': (3350, -900), 'Gotthard Pass': (3330, -720), 'CORNWALL': (2600, 180), 'TUSCANY': (2250, 1260), 'NEVADA': (3450, 1100), 'alpine lake': (3360, -1290), 'canyon': (3620, 900)}.items():
    d.text(P(x, z), nm, font=FB if nm.isupper() else F, fill='white', stroke_width=3, stroke_fill=(0, 0, 0))
leg = [('expressway (E6 Country Highway)', RC['expressway'][0]), ('rural paved road', RC['rural_paved'][0]), ('mountain road (17 hairpins)', RC['mountain_road'][0]),
       ('dirt road / farm & forest tracks', RC['dirt'][0]), ('desert track (sand)', RC['desert_track'][0]), ('arable plot (plant)', COL['arable_plot'][:3]), ('harvest field (ready)', COL['harvest_field'][:3])]
d.rectangle((8, Hh - 30 - 22 * len(leg), 330, Hh - 8), fill=(0, 0, 0, 170))
for i, (t_, c) in enumerate(leg):
    y = Hh - 24 - 22 * (len(leg) - i); d.line((16, y + 8, 46, y + 8), fill=c, width=5); d.text((54, y), t_, font=F, fill='white')
d.text((10, 8), f'NEW TERRAIN side-job zone (x 1690..3960): DEM {m["min_m"]:.0f}-{m["max_m"]:.0f} m, contours every 25 m. West edge joins Docklands.', font=F, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
img.convert('RGB').save(D + 'countryside_zone_map.png'); print('zone map ok', W, Hh)
