import sys, json; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from districts import DISTRICTS, BY_ID
from PIL import Image, ImageDraw, ImageFont
FONT = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
R = json.load(open(D + 'roads.json')); BJ = json.load(open(D + 'buildings.json')); DEL = json.load(open(D + 'buildings_deleted.json')); WA = load_water()
ALL = {b['src']: b for b in load_bldg()}
S = 0.2; W, H = int((CX1 - GX0) * S), int((GZ1 - GZ0) * S)
P = lambda x, z: ((x - GX0) * S, (z - GZ0) * S)
def base(img):
    wm = Image.new('L', img.size, 0); wd = ImageDraw.Draw(wm)
    for a in WA['areas']: wd.polygon([P(x, -y) for x, y in a], fill=255)
    for l in WA['lines']: wd.line([P(x, -y) for x, y in l['pts']], fill=255, width=max(1, int(l['w'] * S)))
    wd.rectangle((P(GX1, 0)[0], 0, img.width, img.height), fill=0)
    img.paste((25, 45, 75), (0, 0), wm)
    return ImageDraw.Draw(img, 'RGBA')
# 1) district map
im = Image.new('RGB', (W, H + 160), (24, 25, 28)); d = ImageDraw.Draw(im, 'RGBA')
dg = np.zeros((H, W, 3), np.uint8)
from districts import district_of
for zi in range(0, H, 4):
    for xi in range(0, W, 4):
        c = BY_ID[district_of(xi / S + GX0, zi / S + GZ0)]['col']; dg[zi:zi + 4, xi:xi + 4] = [int(v * 0.35) for v in c]
im.paste(Image.fromarray(dg), (0, 0)); d = base(im)
for a in BJ['areas']:
    if a['type'] == 'garden': d.polygon([P(*p) for p in a['poly']], fill=(40, 70, 45))
for b in BJ['buildings']:
    if 'plot' in b: d.polygon([P(*p) for p in b['plot']], fill=(45, 80, 50), outline=(150, 150, 150))
for b in BJ['buildings']:
    c = BY_ID[b['district']]['col']; f = tuple(int(v * 0.8) for v in c) if b['action'] == 'keep' else tuple(min(255, int(v * 1.1) + 30) for v in c)
    d.polygon([P(*p) for p in b['footprint']], fill=f)
for a in BJ['areas']:
    if a['type'] in ('park', 'plaza'): d.polygon([P(*p) for p in a['poly']], outline=(120, 200, 120) if a['type'] == 'park' else (230, 220, 150), width=2)
for r in R['roads']:
    w = {'boulevard': 3, 'avenue': 2, 'street': 1, 'local': 1, 'pedestrian': 1, 'park_road': 2, 'expressway': 4, 'ramp': 2, 'rural_paved': 2, 'mountain_road': 2}.get(r['cls'], 1)
    d.line([P(p[0], p[1]) for p in r['pts']], fill=(240, 190, 60) if r['cls'] in ('expressway', 'ramp') else (255, 120, 80) if r['cls'] == 'mountain_road' else (170, 140, 100) if r['cls'] in ('dirt', 'desert_track') else (200, 200, 190) if r['cls'] == 'boulevard' else (90, 170, 100) if r['cls'] == 'park_road' else (150, 150, 150) if r['cls'] in ('avenue', 'street') else (90, 90, 95), width=w)
for j in R['junctions']:
    if j['control'] == 'roundabout': x, y = P(j['x'], j['z']); d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 255), width=2)
F = ImageFont.truetype(FONT, 22); FS = ImageFont.truetype(FONT, 13)
from collections import Counter
cnt = Counter(b['district'] for b in BJ['buildings'])
for dd in DISTRICTS:
    x, y = P(*dd['label'])
    d.text((x, y), dd['name'], font=F, fill='white', anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((x, y + 20), f"{dd['character']}  ({cnt[dd['id']]} bldgs)", font=FS, fill=(230, 230, 230), anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0))
from terrain import load_dem, hillshade
Hd, md = load_dem(); hs = hillshade(Hd, md['cell_m'])
pa = P(md['extent_godot']['x'][0], md['extent_godot']['z'][0]); pb = P(md['extent_godot']['x'][1], md['extent_godot']['z'][1])
shade = Image.fromarray((hs * 255).astype(np.uint8)).resize((int(pb[0] - pa[0]), int(pb[1] - pa[1])))
base_c = im.crop((int(pa[0]), int(pa[1]), int(pa[0]) + shade.width, int(pa[1]) + shade.height))
im.paste(Image.blend(base_c, Image.merge('RGB', (shade, shade, shade)), 0.55), (int(pa[0]), int(pa[1])))
d = ImageDraw.Draw(im, 'RGBA')
ZN = json.load(open(D + 'zones.json'))
for a in ZN['areas']:
    c = {'forest': (30, 110, 50, 150), 'desert': (220, 180, 110, 110), 'lake': (40, 90, 170, 230), 'mine_pit': (120, 90, 60, 220), 'arable_plot': (150, 110, 60, 200), 'harvest_field': (220, 200, 60, 220), 'fishing_spot': (40, 120, 170, 200)}.get(a['type'])
    if c: d.polygon([P(*p) for p in a['poly']], fill=c)
for a in BJ['areas']:
    if a['type'] in ('industrial_yard',):
        d.polygon([P(*p) for p in a['poly']], fill={'forest': (30, 90, 45), 'farm_field': (150, 140, 60), 'mine_pit': (120, 95, 70), 'fishing_spot': (40, 120, 170), 'industrial_yard': (90, 90, 95)}[a['type']], outline=(220, 220, 220))
for b in BJ['buildings']:
    if b['type'] in ('farm', 'logging', 'mine', 'fishing', 'sawmill', 'ore_depot', 'farm_depot'):
        x, y = P(*b['icon_pos']); d.rectangle((x - 5, y - 5, x + 5, y + 5), fill=(255, 220, 80), outline=(0, 0, 0))
x0n, _ = P(GX1, 0)
d.rectangle((x0n, 0, W - 1, H - 1), outline=(255, 220, 80), width=3)
d.text((x0n + 10, 8), 'NEW TERRAIN (not in the current map files): side-job zone, see countryside_zone_map.png', font=FS, fill=(255, 220, 80), stroke_width=2, stroke_fill=(0, 0, 0))
d.rectangle((P(-10, -189), P(66, -111)), outline=(255, 70, 70), width=2)
y0 = H + 10
d.text((10, y0), 'District plan  (Godot coords, north up, 1 px = 3 m).  Dark tint = kept PLATEAU building, light tint = new building.  Gold = expressways + ramps, light = boulevards, green = park drives, white rings = roundabouts, red box = hospital.', font=FS, fill='white')
d.text((10, y0 + 22), 'Green outline = parks (Hyde Park, Station Gardens on the old tracks); yellow outline = Central Plaza (spawn).  Roads: OpenStreetMap-derived, (c) OpenStreetMap contributors (ODbL).', font=FS, fill='white')
for i, dd in enumerate(DISTRICTS):
    x = 10 + (i % 5) * 225; y = y0 + 50 + (i // 5) * 26
    d.rectangle((x, y, x + 16, y + 16), fill=dd['col']); d.text((x + 22, y - 1), f"{dd['name']} - {dd['character'][:26]}", font=FS, fill='white')
im.save(D + 'district_map.png')
# 2) keep / delete / new
im = Image.new('RGB', (W, H + 60), (24, 25, 28)); d = base(im)
for r in R['roads']: d.line([P(p[0], p[1]) for p in r['pts']], fill=(70, 70, 74), width=1)
for x in DEL['buildings']:
    b = ALL.get(x['src'])
    if b: d.polygon([P(px, -py) for px, py in b['poly']], fill={'rail_or_viaduct': (255, 0, 200), 'blocks_road': (255, 140, 0)}.get(x['reason'], (200, 50, 50)))
for a in BJ['areas']:
    if a['type'] == 'garden': d.polygon([P(*p) for p in a['poly']], fill=(35, 60, 40))
for b in BJ['buildings']:
    if 'plot' in b: d.polygon([P(*p) for p in b['plot']], fill=(35, 70, 40), outline=(90, 140, 90))
    d.polygon([P(*p) for p in b['footprint']], fill={'keep': (150, 150, 150), 'replace': (70, 150, 220), 'existing': (255, 80, 80)}.get(b['action'], (60, 190, 90)), outline=None)
A = Counter(b['action'] for b in BJ['buildings'])
d.text((10, H + 8), f"Grey {A['keep']} kept PLATEAU | blue {A['replace']} PLATEAU plots rebuilt as 2-4 floor low-rise | green {A['new']} new (villas/mansions on walled garden plots, low-rise, services) | dark green: gardens / open space", font=FS, fill='white')
d.text((10, H + 30), f"Red/orange/magenta: deleted PLATEAU buildings (total {DEL['count']}: small/tiny, road, rail, roundabouts, viaduct, programme reduction).", font=FS, fill='white')
im.save(D + 'buildings_keep_delete.png'); print('ok')
