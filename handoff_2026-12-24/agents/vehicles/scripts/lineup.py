# true-scale lineup (previews/side/*.png at 50 px/m) + hero contact sheet, grouped by tier from out/vehicles.json
import json
from PIL import Image, ImageDraw, ImageFont
R = '/home/claude/agents/vehicles'
VJ = json.load(open(R + '/out/vehicles.json'))['vehicles']
F = lambda px: ImageFont.truetype(R + '/fonts/IBMPlexSansArabic-Bold.ttf', px, layout_engine=ImageFont.Layout.RAQM)
groups = [('Services / الخدمات', 'service'), ('Truck-driver job / شاحنات', 'job_truck'), ('Civilian slow / بطيئة', 'civ_slow'),
          ('Civilian normal / عادية', 'civ_normal'), ('Civilian fast / سريعة', 'civ_fast')]
W = 2400; rows = []
for title, t in groups:
    ids = [k for k, v in VJ.items() if v['tier'] == t]; row = []; x = 0; n = 0
    for i in ids:
        im = Image.open(f'{R}/previews/side/{i}.png')
        if x + im.width > W - 40: rows.append((title if n == 0 else title + ' (cont.)', row)); row = []; x = 0; n += 1
        row.append((i, im)); x += im.width + 30
    rows.append((title if n == 0 else title + ' (cont.)', row))
rh = [max(im.height for _, im in r) + 90 for _, r in rows]
S = Image.new('RGB', (W, sum(rh) + 120), (236, 238, 240)); d = ImageDraw.Draw(S)
d.text((20, 20), 'Madinati3D vehicles - true scale lineup (50 px = 1 m, left side, front to the left)', font=F(34), fill=(20, 20, 20))
y = 100
for (title, row), h in zip(rows, rh):
    d.text((20, y), title, font=F(26), fill=(30, 60, 120)); base = y + h - 40; x = 30
    d.line([(20, base), (W - 20, base)], fill=(150, 150, 150), width=2)
    for i, im in row:
        S.paste(im, (x, base - im.height + 5), im); d.text((x, base + 6), i, font=F(18), fill=(40, 40, 40)); x += im.width + 30
    y += h
d.rectangle([W - 160, 40, W - 60, 50], fill=(0, 0, 0)); d.text((W - 150, 55), '2 m', font=F(18), fill=(0, 0, 0))
S.save(R + '/previews/lineup.jpg', quality=90)
ids = [i for _, t in groups for i in VJ if VJ[i]['tier'] == t]
C = 5; cw, ch = 480, 300; H = (len(ids) + C - 1) // C
T = Image.new('RGB', (C * cw, H * (ch + 44)), (236, 238, 240)); d = ImageDraw.Draw(T)
for k, i in enumerate(ids):
    x, y = (k % C) * cw, (k // C) * (ch + 44)
    T.paste(Image.open(f'{R}/previews/{i}.png').convert('RGB').resize((cw, ch)), (x, y))
    st = json.load(open(f'{R}/out/{i}.stats.json'))
    d.text((x + 6, y + ch + 2), f"{i} · {VJ[i]['name']}", font=F(17), fill=(20, 20, 20))
    d.text((x + 6, y + ch + 22), f"{VJ[i]['tier']} · {st['tris_total']} tris · {VJ[i]['top_speed_kmh']} km/h", font=F(15), fill=(80, 80, 80))
T.save(R + '/previews/all_vehicles.jpg', quality=88); print('ok', S.size, T.size)
