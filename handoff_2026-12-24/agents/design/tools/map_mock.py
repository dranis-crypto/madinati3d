# map mock-ups (full map at two zooms + minimap) and the district map, drawn only from roads.json / buildings.json / OSM water
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from iconlib import ICONS, icon_image, hex2rgb, FONT
from districts import DISTRICTS, BY_ID
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = json.load(open(D + 'roads.json')); BJ = json.load(open(D + 'buildings.json')); WA = load_water()
STYLE = {   # spec used in CITY_PLAN.md
 'land': '#1C1D20', 'outside': '#111214', 'water': '#10233A', 'water_edge': '#18304A', 'park': '#1E2721',
 'road': {'pedestrian': '#33363A', 'local': '#41444A', 'park_road': '#4E5E50', 'street': '#5A5E64', 'avenue': '#7A7E85', 'boulevard': '#A19E96',
          'rural_paved': '#5A5E64', 'mountain_road': '#8A8578', 'dirt': '#4A4436', 'desert_track': '#6A5A40', 'site_access': '#41444A', 'private_access': '#4A3F3F', 'expressway': '#D9AE4F', 'ramp': '#C9A24E', 'tunnel': '#8C7440', 'casing': '#0B0C0E'},
 'width': {  # px at zoom bands: [overview <0.5 px/m, city 0.5-1.5, street >1.5]  (minimap uses 'city')
   'pedestrian': [0, 1.0, 1.5], 'local': [0.8, 1.2, 2.5], 'park_road': [0.9, 1.4, 2.6], 'street': [1.0, 1.8, 3.5], 'avenue': [1.6, 2.6, 5.0], 'boulevard': [2.2, 3.4, 6.0],
   'rural_paved': [1.0, 1.8, 3.2], 'mountain_road': [1.2, 2.0, 3.4], 'dirt': [0.7, 1.0, 1.8], 'desert_track': [0.7, 1.0, 1.8], 'site_access': [0, 1.0, 2.0], 'private_access': [0, 1.0, 2.0], 'expressway': [3.8, 5.6, 9.0], 'expressway_gap': [1.4, 2.2, 3.6], 'ramp': [1.3, 2.0, 3.2], 'casing_extra': [1.6, 2.4, 3.0]},
 'district_label': '#A3A8B0'}
ORDER = ['desert_track', 'dirt', 'pedestrian', 'site_access', 'private_access', 'local', 'park_road', 'street', 'avenue', 'rural_paved', 'mountain_road', 'boulevard']
def band(k): return 0 if k < 0.5 else (1 if k < 1.5 else 2)
def render(view_w, view_h, cx, cz, k, ss=2, tiers=(1, 2, 3), s_icon=11, labels=True, maxicons=10_000, grid=2.3, title=None, mini=False):
    Wp, Hp = view_w * ss, view_h * ss; K = k * ss
    im = Image.new('RGBA', (Wp, Hp), hex2rgb(STYLE['outside']) + (255,)); d = ImageDraw.Draw(im)
    P = lambda x, z: ((x - cx) * K + Wp / 2, (z - cz) * K + Hp / 2)
    d.rectangle((*P(GX0, GZ0), *P(GX1, GZ1)), fill=hex2rgb(STYLE['land']))
    # new countryside terrain: very subtle hillshade so hills / mountains / valleys read, in the same dark palette
    try:
        from terrain import load_dem, hillshade
        global _HS
        if '_HS' not in globals():
            Hd, md = load_dem(); hs = hillshade(Hd, md['cell_m']); t = (Hd - Hd.min()) / (Hd.max() - Hd.min())
            v = (22 + 22 * hs + 14 * t); _HS = (Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).convert('RGB'), md)
        hsimg, md = _HS; (ax0, az0) = md['origin_godot']; ex = md['extent_godot']
        pa = P(ex['x'][0], ex['z'][0]); pb = P(ex['x'][1], ex['z'][1]); wpx, hpx = int(pb[0] - pa[0]), int(pb[1] - pa[1])
        if wpx > 2 and hpx > 2 and pb[0] > 0 and pa[0] < Wp:
            im.paste(hsimg.resize((wpx, hpx), Image.BILINEAR), (int(pa[0]), int(pa[1])))
    except Exception as e: print('hillshade', e)
    ZN = json.load(open(D + 'zones.json'))
    ZCOL = {'forest': (24, 46, 30), 'desert': (52, 46, 34), 'lake': hex2rgb(STYLE['water']), 'mine_pit': (48, 40, 34), 'arable_plot': (44, 38, 28), 'harvest_field': (58, 54, 30), 'mountains': None}
    for a in ZN['areas']:
        c = ZCOL.get(a['type'])
        if c: d.polygon([P(*p) for p in a['poly']], fill=c)
    ACOL = {'park': STYLE['park'], 'pocket_park': STYLE['park'], 'garden': STYLE['park'], 'plaza': '#232628', 'forest': '#1A2A1D', 'farm_field': '#25271C', 'mine_pit': '#2A2420', 'industrial_yard': '#212226'}
    for a in BJ['areas']:
        if a['type'] in ACOL: d.polygon([P(*p) for p in a['poly']], fill=hex2rgb(ACOL[a['type']]))
    wl = Image.new('L', (Wp, Hp), 0); wd = ImageDraw.Draw(wl)
    for a in WA['areas']: wd.polygon([P(x, -y) for x, y in a], fill=255)
    for l in WA['lines']: wd.line([P(x, -y) for x, y in l['pts']], fill=255, width=max(1, int(l['w'] * K)))
    if P(GX1, 0)[0] < Wp: wd.rectangle((max(0, P(GX1, 0)[0]), 0, Wp, Hp), fill=0)        # real (OSM) water only inside the current map; the new terrain gets designed water only
    edge = wl.filter(ImageFilter.GaussianBlur(3 * ss)); im.paste(Image.new('RGBA', (Wp, Hp), hex2rgb(STYLE['water_edge']) + (255,)), (0, 0), edge.point(lambda v: min(255, v * 2)))
    im.paste(Image.new('RGBA', (Wp, Hp), hex2rgb(STYLE['water']) + (255,)), (0, 0), wl.filter(ImageFilter.GaussianBlur(1.2 * ss)))
    d = ImageDraw.Draw(im); b = band(k)
    def vis(pts): return not all(p[0] < -80 or p[0] > Wp + 80 or p[1] < -80 or p[1] > Hp + 80 for p in pts)
    def dashed(pts, col, w, on=6, off=5):
        acc = 0; draw = True
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]; L = math.hypot(x1 - x0, y1 - y0); t = 0
            while t < L:
                seg = min((on if draw else off) * ss - acc, L - t); xa, ya = x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L
                xb, yb = x0 + (x1 - x0) * (t + seg) / L, y0 + (y1 - y0) * (t + seg) / L
                if draw: d.line([(xa, ya), (xb, yb)], fill=col, width=w)
                t += seg; acc += seg
                if acc >= (on if draw else off) * ss: acc = 0; draw = not draw
    XR = [r for r in R['roads'] if r['cls'] in ('expressway', 'ramp')]
    # 1) tunnels: faint dashed, under everything
    for r in XR:
        if r.get('level') == 'tunnel':
            pts = [P(p[0], p[1]) for p in r['pts']]
            if vis(pts): dashed(pts, hex2rgb(STYLE['road']['tunnel']), max(1, round(STYLE['width']['ramp'][b] * ss)))
    # 2) surface network
    for c in ORDER:
        w = STYLE['width'][c][b] * ss
        if w <= 0: continue
        col = hex2rgb(STYLE['road'][c])
        for r in R['roads']:
            if r['cls'] != c: continue
            pts = [P(p[0], p[1]) for p in r['pts']]
            if vis(pts): d.line(pts, fill=col, width=max(1, round(w)), joint='curve')
    for j in R['junctions']:
        if j['control'] == 'roundabout':
            x, y = P(j['x'], j['z']); rr = max(2.5 * ss, j['roundabout_radius'] * K)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=hex2rgb(STYLE['road']['boulevard'] if 'central' in j.get('note', '') else STYLE['road']['avenue']), width=max(1, round(STYLE['width']['avenue'][b] * ss)))
    # 3) expressways and ramps: ground level first, then elevated by deck height, each with a dark casing so it reads as passing over
    def xdraw(r):
        pts = [P(p[0], p[1]) for p in r['pts']]
        if not vis(pts): return
        if r['cls'] == 'expressway':
            wo = STYLE['width']['expressway'][b] * ss; wi = STYLE['width']['expressway_gap'][b] * ss
            if r.get('level') == 'elevated': d.line(pts, fill=hex2rgb(STYLE['road']['casing']), width=round(wo + STYLE['width']['casing_extra'][b] * ss), joint='curve')
            d.line(pts, fill=hex2rgb(STYLE['road']['expressway']), width=max(2, round(wo)), joint='curve')
            d.line(pts, fill=hex2rgb(STYLE['land']), width=max(1, round(wi)), joint='curve')        # the gap -> double gold line
        else:
            w = STYLE['width']['ramp'][b] * ss
            if r.get('level') == 'elevated': d.line(pts, fill=hex2rgb(STYLE['road']['casing']), width=round(w + STYLE['width']['casing_extra'][b] * ss * 0.7), joint='curve')
            d.line(pts, fill=hex2rgb(STYLE['road']['ramp']), width=max(1, round(w)), joint='curve')
    for r in sorted([r for r in XR if r.get('level') != 'tunnel'], key=lambda r: (r.get('level') == 'elevated', r.get('deck_height', 0), r['cls'] == 'expressway')): xdraw(r)
    o = hex2rgb(STYLE['outside']) + (255,); x0r, y0r = P(GX0, GZ0); x1r, y1r = P(CX1, GZ1)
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
        t = bb['type']; tier = BJ['types'][t]['tier']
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
Wv, Hv = 1280, 720; k = min(Wv / (CX1 - GX0), (Hv - 40) / (GZ1 - GZ0)) * 0.98
im, n1 = render(Wv, Hv, (GX0 + CX1) / 2, (GZ0 + GZ1) / 2 + 30, k, tiers=(1, 2), s_icon=11, grid=2.2)
d = ImageDraw.Draw(im); F = ImageFont.truetype(FONT, 18)
d.ellipse((Wv - 66, 14, Wv - 14, 66), fill=(0, 0, 0, 160)); d.line((Wv - 50, 30, Wv - 30, 50), fill='white', width=4); d.line((Wv - 30, 30, Wv - 50, 50), fill='white', width=4)
px, pz = 0, 0; player_arrow(im, (px - (GX0 + CX1) / 2) * k + Wv / 2, (pz - (GZ0 + GZ1) / 2 - 30) * k + Hv / 2)
d.line((30, Hv - 24, 30 + 500 * k, Hv - 24), fill='white', width=3); d.text((32, Hv - 50), '500 m', font=F, fill='white')
im.convert('RGB').save(D + 'map_mock_full.png'); print('full overview icons', n1)
# ---- full map zoomed in (1.6 px/m) around Midtown / Soho
k2 = 1.6; cx, cz = 560, -520
im, n2 = render(Wv, Hv, cx, cz, k2, tiers=(1, 2, 3), s_icon=11, grid=2.1)
d = ImageDraw.Draw(im)
d.ellipse((Wv - 66, 14, Wv - 14, 66), fill=(0, 0, 0, 160)); d.line((Wv - 50, 30, Wv - 30, 50), fill='white', width=4); d.line((Wv - 30, 30, Wv - 50, 50), fill='white', width=4)
player_arrow(im, Wv / 2, Hv / 2, 16)
d.line((30, Hv - 24, 30 + 100 * k2, Hv - 24), fill='white', width=3); d.text((32, Hv - 50), '100 m', font=F, fill='white')
im.convert('RGB').save(D + 'map_mock_full_zoom.png'); print('zoom icons', n2)
# ---- minimap: 230 px = 420 m (current MAP_RECT), drawn at 2x for review
for name, (mx, mz) in {'map_mock_mini.png': (0, -60), 'map_mock_mini_soho.png': (600, -560)}.items():
    S2 = 2; mw = 230 * S2; km = 230 / 420 * S2
    mm, n3 = render(mw, mw, mx, mz, km, tiers=(1, 2, 3), s_icon=8 * S2, labels=True, grid=2.0, mini=True)
    d = ImageDraw.Draw(mm); player_arrow(mm, mw / 2, mw / 2, 11 * S2)
    d.rectangle((0, 0, mw - 1, mw - 1), outline=(255, 255, 255, 130), width=2 * S2)
    d.text((mw / 2, 16 * S2), 'N', font=ImageFont.truetype(FONT, 15 * S2), fill='white', anchor='mm')
    d.line((10 * S2, mw - 12 * S2, 10 * S2 + 100 * km, mw - 12 * S2), fill='white', width=3 * S2); d.text((12 * S2, mw - 30 * S2), '100 m', font=ImageFont.truetype(FONT, 12 * S2), fill='white')
    frame = Image.new('RGBA', (mw + 40, mw + 40), (60, 70, 60, 255)); frame.alpha_composite(mm, (20, 20)); frame.convert('RGB').save(D + name); print(name, 'icons', n3)
# ---------------- Arabic legend (panel spec + full legend image) ----------------
from PIL import ImageFont as _IF
AR = _IF.truetype(FONT, 17); ARB = _IF.truetype(FONT, 20); ARS = _IF.truetype(FONT, 14)
GROUPS = [(c['cat'], c['types']) for c in BJ['legend'] if not c.get('conditional')]
TYPES = BJ['types']
def road_key(d, x, y, kind, w=46):
    if kind == 'expressway':
        d.line((x, y, x + w, y), fill=hex2rgb(STYLE['road']['casing']), width=9); d.line((x, y, x + w, y), fill=hex2rgb(STYLE['road']['expressway']), width=7); d.line((x, y, x + w, y), fill=hex2rgb(STYLE['land']), width=3)
    elif kind == 'tunnel':
        for i in range(0, w, 10): d.line((x + i, y, x + min(w, i + 6), y), fill=hex2rgb(STYLE['road']['tunnel']), width=3)
    elif kind == 'roundabout':
        d.ellipse((x + w / 2 - 9, y - 9, x + w / 2 + 9, y + 9), outline=hex2rgb(STYLE['road']['avenue']), width=3)
    elif kind == 'water': d.rectangle((x, y - 7, x + w, y + 7), fill=hex2rgb(STYLE['water']))
    elif kind == 'park': d.rectangle((x, y - 7, x + w, y + 7), fill=hex2rgb(STYLE['park']), outline=(60, 80, 60))
    else: d.line((x, y, x + w, y), fill=hex2rgb(STYLE['road'][kind]), width={'ramp': 3, 'boulevard': 4, 'avenue': 3, 'street': 2, 'local': 1, 'park_road': 2, 'rural_paved': 2, 'mountain_road': 3, 'dirt': 1, 'desert_track': 1}[kind])
ROADKEY = [('expressway', 'طريق سريع (مرتفع فوق الشوارع)'), ('ramp', 'منحدر دخول / خروج'), ('tunnel', 'نفق'), ('boulevard', 'شارع رئيسي كبير (بوليفار)'),
           ('avenue', 'جادة'), ('street', 'شارع'), ('local', 'زقاق / شارع حي'), ('park_road', 'طريق الحديقة'), ('rural_paved', 'طريق ريفي معبد'), ('mountain_road', 'طريق جبلي (منعرجات)'), ('dirt', 'طريق ترابي'), ('desert_track', 'مسلك صحراوي'), ('roundabout', 'دوار'), ('water', 'نهر وماء'), ('park', 'حديقة')]
def legend_panel(img, x0, y0, w, h, compact=True):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=14, fill=(14, 15, 17, 225), outline=(255, 255, 255, 40))
    xr = x0 + w - 16; y = y0 + 22
    d.text((xr, y), 'دليل الخريطة', font=ARB, fill='white', anchor='ra', direction='rtl', language='ar'); y += 38
    for kind, lab in (ROADKEY[:6] + ROADKEY[8:9] if compact else ROADKEY):
        road_key(d, x0 + 16, y + 10, kind); d.text((xr, y), lab, font=ARS if compact else AR, fill=(225, 225, 225), anchor='ra', direction='rtl', language='ar'); y += 24 if compact else 28
    y += 8
    for gname, types in GROUPS:
        d.text((xr, y), gname, font=ARS if compact else AR, fill=(235, 235, 235), anchor='ra', direction='rtl', language='ar')
        ix = x0 + 16
        for t in types[:6 if compact else 8]:
            ic = icon_image(t, 8 if compact else 10); lay.alpha_composite(ic, (int(ix), int(y - 1))); ix += ic.width + 2
        y += 26 if compact else 30
    img.alpha_composite(lay)
# full map with the legend panel open (right side), legend button style
im, _ = render(Wv, Hv, (GX0 + CX1) / 2 - 330, (GZ0 + GZ1) / 2 + 30, k, tiers=(1, 2), s_icon=11, grid=2.2)
im = im.convert('RGBA'); legend_panel(im, Wv - 330, 70, 312, 630)
d = ImageDraw.Draw(im); d.ellipse((Wv - 66, 14, Wv - 14, 66), fill=(0, 0, 0, 160)); d.line((Wv - 50, 30, Wv - 30, 50), fill='white', width=4); d.line((Wv - 30, 30, Wv - 50, 50), fill='white', width=4)
d.text((20, 18), '© OpenStreetMap contributors', font=ARS, fill=(150, 150, 150))
im.convert('RGB').save(D + 'map_mock_full_legend.png')
# full Arabic legend sheet (every type with its Arabic name)
rows = sum(1 + (len(t) + 2) // 3 for _, t in GROUPS) + len(ROADKEY) // 2 + 3
sheet = Image.new('RGBA', (1000, 1900), (18, 19, 21, 255)); d = ImageDraw.Draw(sheet)
d.text((980, 20), 'دليل الخريطة الكامل', font=_IF.truetype(FONT, 26), fill='white', anchor='ra', direction='rtl', language='ar'); y = 70
for i, (kind, lab) in enumerate(ROADKEY):
    cx = 980 - (i % 2) * 490; yy = y + (i // 2) * 34; road_key(d, cx - 470, yy + 12, kind); d.text((cx, yy), lab, font=AR, fill='white', anchor='ra', direction='rtl', language='ar')
y += (len(ROADKEY) + 1) // 2 * 34 + 16
for gname, types in GROUPS:
    d.text((980, y), gname, font=ARB, fill=(240, 210, 120), anchor='ra', direction='rtl', language='ar'); y += 36
    for i, t in enumerate(types):
        cx = 980 - (i % 3) * 325; yy = y + (i // 3) * 34
        sheet.alpha_composite(icon_image(t, 11), (cx - 30, yy - 2)); d.text((cx - 40, yy), TYPES[t]['ar'].replace(' (وظيفة)', '').replace(' (وظيفة: توصيل الطرود)', ''), font=AR, fill='white', anchor='ra', direction='rtl', language='ar')
    y += ((len(types) + 2) // 3) * 34 + 6
sheet.crop((0, 0, 1000, y + 20)).convert('RGB').save(D + 'map_legend_ar.png'); print('legend done')
