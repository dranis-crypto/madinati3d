import sys, json; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from districts import DISTRICTS, BY_ID
from PIL import Image, ImageDraw, ImageFont
FONT = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
R = json.load(open(D + 'roads.json')); BJ = json.load(open(D + 'buildings.json')); DEL = json.load(open(D + 'buildings_deleted.json')); WA = load_water()
ALL = {b['src']: b for b in load_bldg()}
S = 0.34; W, H = int((GX1 - GX0) * S), int((GZ1 - GZ0) * S)
P = lambda x, z: ((x - GX0) * S, (z - GZ0) * S)
def base(img):
    d = ImageDraw.Draw(img, 'RGBA')
    for a in WA['areas']: d.polygon([P(x, -y) for x, y in a], fill=(25, 45, 75))
    for l in WA['lines']: d.line([P(x, -y) for x, y in l['pts']], fill=(25, 45, 75), width=max(1, int(l['w'] * S)))
    return d
# 1) district map
im = Image.new('RGB', (W, H + 120), (24, 25, 28)); d = ImageDraw.Draw(im, 'RGBA')
dg = np.zeros((H, W, 3), np.uint8)
from districts import district_of
for zi in range(0, H, 3):
    for xi in range(0, W, 3):
        c = BY_ID[district_of(xi / S + GX0, zi / S + GZ0)]['col']; dg[zi:zi + 3, xi:xi + 3] = [int(v * 0.35) for v in c]
im.paste(Image.fromarray(dg), (0, 0)); d = base(im)
for b in BJ['buildings']:
    c = BY_ID[b['district']]['col']; f = tuple(int(v * 0.8) for v in c) if b['action'] == 'keep' else tuple(min(255, int(v * 1.1) + 30) for v in c)
    d.polygon([P(*p) for p in b['footprint']], fill=f)
for a in BJ['areas']:
    if a['type'] in ('park', 'plaza'): d.polygon([P(*p) for p in a['poly']], outline=(120, 200, 120) if a['type'] == 'park' else (230, 220, 150), width=2)
for r in R['roads']:
    w = {'boulevard': 3, 'avenue': 2, 'street': 1, 'local': 1, 'pedestrian': 1}[r['cls']]
    d.line([P(*p) for p in r['pts']], fill=(205, 170, 80) if r['cls'] == 'boulevard' else (150, 150, 150) if r['cls'] in ('avenue', 'street') else (90, 90, 95), width=w)
for j in R['junctions']:
    if j['control'] == 'roundabout': x, y = P(j['x'], j['z']); d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 255, 255), width=2)
F = ImageFont.truetype(FONT, 22); FS = ImageFont.truetype(FONT, 13)
from collections import Counter
cnt = Counter(b['district'] for b in BJ['buildings'])
for dd in DISTRICTS:
    x, y = P(*dd['label'])
    d.text((x, y), dd['name'], font=F, fill='white', anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((x, y + 20), f"{dd['character']}  ({cnt[dd['id']]} bldgs)", font=FS, fill=(230, 230, 230), anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0))
d.rectangle((P(-10, -189), P(66, -111)), outline=(255, 70, 70), width=2)
y0 = H + 10
d.text((10, y0), 'District plan  (Godot coords, north up, 1 px = 3 m).  Dark tint = kept PLATEAU building, light tint = new building.  Gold = boulevards, white rings = new roundabouts, red box = hospital.', font=FS, fill='white')
d.text((10, y0 + 22), 'Green outline = parks (Hyde Park, Station Gardens on the old tracks); yellow outline = Central Plaza (spawn).  Roads: OpenStreetMap-derived, (c) OpenStreetMap contributors (ODbL).', font=FS, fill='white')
for i, dd in enumerate(DISTRICTS):
    x = 10 + (i % 5) * 225; y = y0 + 50 + (i // 5) * 26
    d.rectangle((x, y, x + 16, y + 16), fill=dd['col']); d.text((x + 22, y - 1), f"{dd['name']} - {dd['character'][:26]}", font=FS, fill='white')
im.save(D + 'district_map.png')
# 2) keep / delete / new
im = Image.new('RGB', (W, H + 60), (24, 25, 28)); d = base(im)
for r in R['roads']: d.line([P(*p) for p in r['pts']], fill=(70, 70, 74), width=1)
for x in DEL['buildings']:
    b = ALL.get(x['src'])
    if b: d.polygon([P(px, -py) for px, py in b['poly']], fill={'rail_or_viaduct': (255, 0, 200), 'blocks_road': (255, 140, 0)}.get(x['reason'], (200, 50, 50)))
for b in BJ['buildings']:
    d.polygon([P(*p) for p in b['footprint']], fill=(150, 150, 150) if b['action'] == 'keep' else (60, 190, 90), outline=None)
d.text((10, H + 8), f"Grey: {sum(1 for b in BJ['buildings'] if b['action']=='keep')} kept PLATEAU buildings.  Green: {sum(1 for b in BJ['buildings'] if b['action']!='keep')} new buildings (infill / new lots).  Red: deleted small or tiny, under the new buildings; orange: blocks a road; magenta: rail platforms or viaduct.  Total deleted: {DEL['count']}.", font=FS, fill='white')
im.save(D + 'buildings_keep_delete.png'); print('ok')
