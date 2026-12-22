# map mock-ups (full map at two zooms + minimap) and the district map, drawn only from roads.json / buildings.json / OSM water
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from iconlib import ICONS, icon_image, hex2rgb, FONT
from districts import DISTRICTS, BY_ID
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = json.load(open(D + 'roads.json')); BJ = json.load(open(D + 'buildings.json')); WA = load_water()
STYLE = {   # spec used in CITY_PLAN.md
 'land': '#1C1D20', 'outside': '#111214', 'water': '#10233A', 'water_edge': '#18304A', 'park': '#1E2721',
 'road': {'pedestrian': '#33363A', 'local': '#41444A', 'street': '#5A5E64', 'avenue': '#7A7E85', 'boulevard': '#B8974A'},
 'width': {  # px at zoom bands: [overview <0.5 px/m, city 0.5-1.5, street >1.5]  (minimap uses 'city')
   'pedestrian': [0, 1.0, 1.5], 'local': [0.8, 1.2, 2.5], 'street': [1.0, 1.8, 3.5], 'avenue': [1.6, 2.6, 5.0], 'boulevard': [2.2, 3.4, 6.0]},
 'district_label': '#A3A8B0'}
ORDER = ['pedestrian', 'local', 'street', 'avenue', 'boulevard']
def band(k): return 0 if k < 0.5 else (1 if k < 1.5 else 2)
def render(view_w, view_h, cx, cz, k, ss=2, tiers=(1, 2, 3), s_icon=11, labels=True, maxicons=10_000, grid=2.3, title=None, mini=False):
    Wp, Hp = view_w * ss, view_h * ss; K = k * ss
    im = Image.new('RGBA', (Wp, Hp), hex2rgb(STYLE['outside']) + (255,)); d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - cx) * K + Wp / 2, (z - cz) * K + Hp / 2)
    d.rectangle((*P(GX0, GZ0), *P(GX1, GZ1)), fill=hex2rgb(STYLE['land']))
    for a in BJ['areas']:
        if a['type'] in ('park', 'pocket_park'): d.polygon([P(*p) for p in a['poly']], fill=hex2rgb(STYLE['park']))
    wl = Image.new('L', (Wp, Hp), 0); wd = ImageDraw.Draw(wl)
    for a in WA['areas']: wd.polygon([P(x, -y) for x, y in a], fill=255)
    for l in WA['lines']: wd.line([P(x, -y) for x, y in l['pts']], fill=255, width=max(1, int(l['w'] * K)))
    edge = wl.filter(ImageFilter.GaussianBlur(3 * ss)); im.paste(Image.new('RGBA', (Wp, Hp), hex2rgb(STYLE['water_edge']) + (255,)), (0, 0), edge.point(lambda v: min(255, v * 2)))
    im.paste(Image.new('RGBA', (Wp, Hp), hex2rgb(STYLE['water']) + (255,)), (0, 0), wl.filter(ImageFilter.GaussianBlur(1.2 * ss)))
    d = ImageDraw.Draw(im); b = band(k)
    for c in ORDER:
        w = STYLE['width'][c][b] * ss
        if w <= 0: continue
        col = hex2rgb(STYLE['road'][c])
        for r in R['roads']:
            if r['cls'] != c: continue
            pts = [P(x, z) for x, z in r['pts']]
            if all(p[0] < -50 or p[0] > Wp + 50 or p[1] < -50 or p[1] > Hp + 50 for p in pts): continue
            d.line(pts, fill=col, width=max(1, round(w)), joint='curve')
    for j in R['junctions']:
        if j['control'] == 'roundabout':
            x, y = P(j['x'], j['z']); rr = max(2 * ss, j['roundabout_radius'] * K)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=hex2rgb(STYLE['road']['avenue']), width=max(1, round(STYLE['width']['avenue'][b] * ss)))
    o = hex2rgb(STYLE['outside']) + (255,); x0r, y0r = P(GX0, GZ0); x1r, y1r = P(GX1, GZ1)
    for box in ((0, 0, Wp, y0r), (0, y1r, Wp, Hp), (0, 0, x0r, Hp), (x1r, 0, Wp, Hp)):
        if box[2] > box[0] and box[3] > box[1]: d.rectangle(box, fill=o)
    lab_boxes = []
    if labels:
        F = ImageFont.truetype(FONT, int((15 if mini else (20 if b == 0 else 26)) * ss))
        for dd in DISTRICTS:
            xs = [p[0] for p in dd['poly']]; zs = [p[1] for p in dd['poly']]
            lx, lz = dd.get('label', (np.mean(xs), np.mean(zs)))
            txt = ' '.join(dd['name'].upper()); x, y = P(lx, lz)
            if -200 < x < Wp + 200 and -100 < y < Hp + 100:
                lay = Image.new('RGBA', (Wp, Hp), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                ld.text((x, y), txt, font=F, fill=hex2rgb(STYLE['district_label']) + (150,), anchor='mm'); im.alpha_composite(lay)
                lab_boxes.append(ld.textbbox((x, y), txt, font=F, anchor='mm'))
    # icons: priority = tier, then size; screen-grid declutter
    cand = []
    for bb in BJ['buildings']:
        t = bb['type']; tier = ICONS[t][2]
        if tier not in tiers: continue
        x, y = P(*bb['icon_pos'])
        if not (0 <= x < Wp and 0 <= y < Hp): continue
        cand.append((tier, -bb['area_m2'], x, y, t))
    cand.sort(); taken = set(); cell = grid * s_icon * ss; shown = []
    for bx in lab_boxes:
        for gx in range(int(bx[0] // cell), int(bx[2] // cell) + 1):
            for gy in range(int(bx[1] // cell), int(bx[3] // cell) + 1): taken.add((gx, gy))
    for tier, _, x, y, t in cand:
        gx, gy = int(x // cell), int(y // cell)
        if any((gx + a, gy + c) in taken for a in (-1, 0, 1) for c in (-1, 0, 1) if abs(a) + abs(c) <= (1 if tier == 1 else 2) and (a, c) != (0, 0) and False) or (gx, gy) in taken: continue
        taken.add((gx, gy)); shown.append((tier, x, y, t))
        if len(shown) >= maxicons: break
    cache = {}
    for tier, x, y, t in sorted(shown, key=lambda s: -s[0]):
        if t not in cache: cache[t] = icon_image(t, (s_icon * 0.75 if tier == 3 else s_icon) * ss)
        ic = cache[t]; im.alpha_composite(ic, (int(x - ic.width / 2), int(y - ic.height / 2 + ss)))
    return im.resize((view_w, view_h), Image.LANCZOS), len(shown)
def player_arrow(im, x, y, s=14, ang=-0.4):
    d = ImageDraw.Draw(im); f = (math.sin(ang), -math.cos(ang)); sd = (-f[1], f[0])
    pts = [(x + f[0] * s, y + f[1] * s), (x - f[0] * s * 0.7 + sd[0] * s * 0.75, y - f[1] * s * 0.7 + sd[1] * s * 0.75), (x - f[0] * s * 0.35, y - f[1] * s * 0.35), (x - f[0] * s * 0.7 - sd[0] * s * 0.75, y - f[1] * s * 0.7 - sd[1] * s * 0.75)]
    d.polygon(pts, fill=(255, 209, 26), outline=(0, 0, 0))
# ---- full map, overview (fit whole city on a 1280x720 phone screen)
Wv, Hv = 1280, 720; k = min(Wv / (GX1 - GX0), (Hv - 40) / (GZ1 - GZ0)) * 0.98
im, n1 = render(Wv, Hv, (GX0 + GX1) / 2, (GZ0 + GZ1) / 2 + 30, k, tiers=(1, 2), s_icon=11, grid=2.2)
d = ImageDraw.Draw(im); F = ImageFont.truetype(FONT, 18)
d.ellipse((Wv - 66, 14, Wv - 14, 66), fill=(0, 0, 0, 160)); d.line((Wv - 50, 30, Wv - 30, 50), fill='white', width=4); d.line((Wv - 30, 30, Wv - 50, 50), fill='white', width=4)
px, pz = 0, 0; player_arrow(im, (px - (GX0 + GX1) / 2) * k + Wv / 2, (pz - (GZ0 + GZ1) / 2 - 30) * k + Hv / 2)
d.line((30, Hv - 24, 30 + 500 * k, Hv - 24), fill='white', width=3); d.text((32, Hv - 50), '500 m', font=F, fill='white')
im.convert('RGB').save(D + 'map_mock_full.png'); print('full overview icons', n1)
# ---- full map zoomed in (1.6 px/m) around Midtown / Soho
k2 = 1.6; cx, cz = 60, -230
im, n2 = render(Wv, Hv, cx, cz, k2, tiers=(1, 2, 3), s_icon=11, grid=2.1)
d = ImageDraw.Draw(im)
d.ellipse((Wv - 66, 14, Wv - 14, 66), fill=(0, 0, 0, 160)); d.line((Wv - 50, 30, Wv - 30, 50), fill='white', width=4); d.line((Wv - 30, 30, Wv - 50, 50), fill='white', width=4)
player_arrow(im, (0 - cx) * k2 + Wv / 2, (0 - cz) * k2 + Hv / 2, 16)
d.line((30, Hv - 24, 30 + 100 * k2, Hv - 24), fill='white', width=3); d.text((32, Hv - 50), '100 m', font=F, fill='white')
im.convert('RGB').save(D + 'map_mock_full_zoom.png'); print('zoom icons', n2)
# ---- minimap: 230 px = 420 m (current MAP_RECT), drawn at 2x for review
for name, (mx, mz) in {'map_mock_mini.png': (0, -60), 'map_mock_mini_soho.png': (420, -480)}.items():
    S2 = 2; mw = 230 * S2; km = 230 / 420 * S2
    mm, n3 = render(mw, mw, mx, mz, km, tiers=(1, 2), s_icon=8 * S2, labels=True, grid=2.0, mini=True)
    d = ImageDraw.Draw(mm); player_arrow(mm, mw / 2, mw / 2, 11 * S2)
    d.rectangle((0, 0, mw - 1, mw - 1), outline=(255, 255, 255, 130), width=2 * S2)
    d.text((mw / 2, 16 * S2), 'N', font=ImageFont.truetype(FONT, 15 * S2), fill='white', anchor='mm')
    d.line((10 * S2, mw - 12 * S2, 10 * S2 + 100 * km, mw - 12 * S2), fill='white', width=3 * S2); d.text((12 * S2, mw - 30 * S2), '100 m', font=ImageFont.truetype(FONT, 12 * S2), fill='white')
    frame = Image.new('RGBA', (mw + 40, mw + 40), (60, 70, 60, 255)); frame.alpha_composite(mm, (20, 20)); frame.convert('RGB').save(D + name); print(name, 'icons', n3)
