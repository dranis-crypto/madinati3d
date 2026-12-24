# map_highways.png: expressway network (by level), ramps, interchanges, roundabouts, park drives + cloverleaf and central-roundabout insets
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from PIL import Image, ImageDraw, ImageFont
FONT = '/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf'
R = json.load(open(D + 'roads.json')); WA = load_water()
F = ImageFont.truetype(FONT, 13); FB = ImageFont.truetype(FONT, 16)
LV = {'elevated': (240, 190, 70), 'ground': (240, 120, 40), 'tunnel': (150, 120, 70)}
def panel(cx, cz, k, Wp, Hp, labels=True):
    im = Image.new('RGB', (Wp, Hp), (22, 23, 26)); d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - cx) * k + Wp / 2, (z - cz) * k + Hp / 2)
    wm = Image.new('L', (Wp, Hp), 0); wd = ImageDraw.Draw(wm)
    for a in WA['areas']: wd.polygon([P(x, -y) for x, y in a], fill=255)
    for l in WA['lines']: wd.line([P(x, -y) for x, y in l['pts']], fill=255, width=max(1, int(l['w'] * k)))
    (wd.rectangle((max(0, P(GX1, 0)[0]), 0, Wp, Hp), fill=0) if P(GX1, 0)[0] < Wp else None); im.paste((18, 38, 62), (0, 0), wm)
    for r in R['roads']:
        if r['cls'] in ('expressway', 'ramp'): continue
        col = {'boulevard': (110, 110, 105), 'avenue': (80, 82, 86), 'park_road': (90, 170, 100)}.get(r['cls'], (48, 50, 54))
        d.line([P(p[0], p[1]) for p in r['pts']], fill=col, width=max(1, int((3 if r['cls'] == 'park_road' else 1) * max(1, k * 1.5))))
    xs = sorted([r for r in R['roads'] if r['cls'] in ('expressway', 'ramp')], key=lambda r: (r['level'] != 'tunnel', r['level'] == 'elevated', r.get('deck_height', 0)))
    for r in xs:
        pts = [P(p[0], p[1]) for p in r['pts']]; w = max(2, int((4 if r['cls'] == 'expressway' else 2) * max(1, k * 1.2)))
        if r['level'] == 'elevated': d.line(pts, fill=(0, 0, 0), width=w + 3)
        d.line(pts, fill=(80, 220, 255) if r.get('source') == 'design' and r['cls'] == 'expressway' else LV[r['level']], width=w)
    for j in R['junctions']:
        if j['control'] == 'roundabout':
            x, y = P(j['x'], j['z']); c = (255, 80, 200) if 'central' in j.get('note', '') else (255, 255, 255); rr = max(6, j['roundabout_radius'] * k)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=c, width=3)
    for ix in R['interchanges']:
        x, y = P(ix['x'], ix['z']); big = 'JCT' in ix['kind'] or 'cloverleaf' in ix['kind']
        if big: d.rectangle((x - 9, y - 9, x + 9, y + 9), outline=(255, 60, 60), width=3)
        else: d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(255, 160, 160), width=2)
    return im, P
k = 0.22; Wf, Hf = int((CX1 - GX0) * k) + 10, int((GZ1 - GZ0) * k) + 10
mapim, P = panel((GX0 + CX1) / 2, (GZ0 + GZ1) / 2, k, Wf, Hf)
im = Image.new('RGB', (Wf + 390, Hf), (14, 15, 17)); im.paste(mapim, (0, 0)); d = ImageDraw.Draw(im)
for ix in R['interchanges']:
    if 'JCT' in ix['kind'] or 'cloverleaf' in ix['kind']:
        x, y = P(ix['x'], ix['z']); d.text((x + 12, y - 8), ix['id'], font=F, fill=(255, 120, 120), stroke_width=2, stroke_fill=(0, 0, 0))
# insets: cloverleaf and one central roundabout
clo = [i for i in R['interchanges'] if 'cloverleaf' in i['kind']][0]
ins, _ = panel(clo['x'], clo['z'], 1.3, 370, 320); im.paste(ins, (Wf + 10, Hf - 330)); d.rectangle((Wf + 10, Hf - 330, Wf + 380, Hf - 10), outline='white', width=2)
d.text((Wf + 18, Hf - 326), 'Docklands cloverleaf (designed)', font=F, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
cen = [j for j in R['junctions'] if 'central' in j.get('note', '')][0]
ins, _ = panel(cen['x'], cen['z'], 2.0, 370, 280); im.paste(ins, (Wf + 10, Hf - 630)); d.rectangle((Wf + 10, Hf - 630, Wf + 380, Hf - 350), outline='white', width=2)
d.text((Wf + 18, Hf - 626), f"central roundabout {cen['id']} ({cen['district']})", font=F, fill='white', stroke_width=2, stroke_fill=(0, 0, 0))
leg = [((240, 190, 70), 'expressway / ramp, elevated (black casing = passes over)'), ((240, 120, 40), 'expressway at grade / open cut'), ((150, 120, 70), 'tunnel'),
       ((80, 220, 255), 'designed: Riverside Expwy + West Ring'), ((90, 170, 100), 'Hyde Park drives (curvy, designed)'), ((255, 80, 200), 'central roundabouts (5, designed)'),
       ((255, 255, 255), 'roundabouts at the edges (12)'), ((255, 60, 60), 'interchange / JCT (square), merge-diverge (small circle)')]
d.text((Wf + 16, 12), 'Highways, interchanges, roundabouts', font=FB, fill='white')
for i, (c, t) in enumerate(leg): d.line((Wf + 16, 54 + 26 * i, Wf + 46, 54 + 26 * i), fill=c, width=4); d.text((Wf + 54, 46 + 26 * i), t[:46], font=F, fill='white')
d.text((10, Hf - 22), 'Roads (c) OpenStreetMap contributors, ODbL', font=F, fill=(160, 160, 160))
im.save(D + 'map_highways.png'); print('ok')
