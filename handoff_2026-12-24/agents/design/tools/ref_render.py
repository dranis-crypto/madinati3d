import sys; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from PIL import Image, ImageDraw, ImageFont
S = 0.34; W, H = int((GX1 - GX0) * S), int((GZ1 - GZ0) * S)
im = Image.new('RGB', (W, H), (40, 42, 46)); dr = ImageDraw.Draw(im)
P = lambda x, z: ((x - GX0) * S, (z - GZ0) * S)
wa = load_water()
for a in wa['areas']: dr.polygon([P(x, -y) for x, y in a], fill=(30, 50, 80))
for l in wa['lines']: dr.line([P(x, -y) for x, y in l['pts']], fill=(30, 50, 80), width=max(1, int(l['w'] * S)))
for b in load_bldg(): dr.polygon([P(x, -y) for x, y in b['poly']], fill=(110, 108, 104))
COL = {'motorway': (200, 60, 200), 'trunk': (240, 170, 40), 'primary': (240, 210, 60), 'secondary': (120, 200, 255), 'tertiary': (160, 230, 160),
       'residential': (200, 200, 200), 'unclassified': (200, 200, 200), 'living_street': (200, 200, 200), 'pedestrian': (255, 120, 120)}
ways, nt = load_ways()
for w in ways:
    h = w['tags']['highway'].replace('_link', ''); t = w['tags']
    if h not in COL: continue
    c = COL[h]
    if t.get('tunnel') in ('yes', 'building_passage') or t.get('layer', '0').lstrip('-').isdigit() and int(t.get('layer', '0')) < 0: c = (90, 90, 90)
    dr.line([P(x, -y) for x, y, n in w['pts']], fill=c, width=2 if h in ('trunk', 'primary', 'motorway') else 1)
F = ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf', 11)
for x in range(-1500, 1700, 250):
    dr.line([P(x, GZ0), P(x, GZ1)], fill=(70, 90, 120)); dr.text((P(x, GZ0)[0] + 2, 2), str(x), font=F, fill=(150, 190, 255))
for z in range(-1250, 1400, 250):
    dr.line([P(GX0, z), P(GX1, z)], fill=(70, 90, 120)); dr.text((2, P(GX0, z)[1] + 1), str(z), font=F, fill=(150, 190, 255))
dr.rectangle((P(-10, -189), P(66, -111)), outline=(255, 60, 60), width=2)
im.save(D + 'ref_osm_overlay.png'); print(W, H)
