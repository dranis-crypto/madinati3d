import sys, json; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from PIL import Image, ImageDraw, ImageFont
R = json.load(open(D + 'roads.json')); BJ = json.load(open(D + 'buildings.json'))
F = ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf', 13)
S = 4.0; cx, cz = 30, -150; Wp, Hp = 900, 760
im = Image.new('RGB', (Wp, Hp), (34, 36, 40)); d = ImageDraw.Draw(im)
P = lambda x, z: ((x - cx) * S + Wp / 2, (z - cz) * S + Hp / 2)
for b in BJ['buildings']:
    if b['type'] != 'hospital': d.polygon([P(*p) for p in b['footprint']], fill=(95, 95, 100))
COL = {'avenue': (120, 124, 130), 'street': (100, 104, 110), 'local': (80, 82, 88), 'site_access': (200, 200, 120), 'private_access': (230, 90, 90), 'boulevard': (150, 148, 140)}
for r in R['roads']:
    if r['cls'] in ('expressway', 'ramp'): continue
    d.line([P(p[0], p[1]) for p in r['pts']], fill=COL.get(r['cls'], (70, 70, 75)), width=max(1, int(r['width'] * S)), joint='curve')
for r in R['roads']:
    if r.get('source') == 'design' and r['id'].startswith('h_'):
        d.line([P(p[0], p[1]) for p in r['pts']], fill=(255, 255, 255), width=1)
d.rectangle((*P(-10, -189), *P(66, -111)), outline=(255, 70, 70), width=3)
for (x, y, w, h) in [(-20, -4, 40, 18), (-38, 14, 60, 12), (-38, -4, 14, 18), (22, -18, 14, 14)]:
    d.rectangle((*P(28 + x, -150 - y - h), *P(28 + x + w, -150 - y)), fill=(215, 70, 70))
d.rectangle((*P(28 + 22, -150 + 18), *P(28 + 36, -150 + 27)), outline=(255, 200, 200), width=2); d.text(P(51, -126), 'ER apron', font=F, fill='white')
# planned new garage ramp inside the site (hospital model change): along the north edge, bend at the NE corner, exit east
ramp = [(36, -181), (52, -181), (58, -182), (61, -183), (66, -183)]
d.line([P(*p) for p in ramp], fill=(255, 150, 60), width=int(6 * S), joint='curve'); d.text(P(-8, -187), 'new staff garage ramp: down to -4.6 m, bends to the east gate', font=F, fill=(255, 190, 120))
d.rectangle((*P(-9.5, -150 + 10), *P(-2.5, -150 + 39)), outline=(255, 150, 60), width=2); d.text(P(-30, -118), 'old west ramp: fill in', font=F, fill=(255, 190, 120))
for nm, x, z in (('Hospital Avenue (front)', -6, -95), ('East Street', 77, -160), ('Back Street', 48, -201), ('gate', 67, -186), ('entry', 6, -104), ('exit', 30, -104), ('ER', 55, -104), ('spawn ->', -8, -88)):
    d.text(P(x, z), nm, font=F, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
d.text((10, 10), 'Hospital surroundings (Godot coords, north up, 1 px = 0.25 m). Red box = hospital site, no public road or building inside.', font=F, fill='white')
im.save(D + 'hospital_area.png'); print('ok')
