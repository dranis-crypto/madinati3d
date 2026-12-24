# Stage 8: rural zone v2 on NEW terrain (x 1690..3960): DEM with hills, mountains, pass, valley, lake basin, desert; rural road classes;
# farmland arable plots + harvest fields. Writes zones.json, countryside_dem.png (16-bit), updates roads.json + buildings.json.
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from PIL import Image
import numpy as np
X0, X1, Z0, Z1, CELL = 1690, 3960, -1395, 1375, 5.0
xs = np.arange(X0, X1 + CELL, CELL); zs = np.arange(Z0, Z1 + CELL, CELL); XX, ZZ = np.meshgrid(xs, zs)
def g(cx, cz, sx, sz, a): return a * np.exp(-(((XX - cx) / sx) ** 2 + ((ZZ - cz) / sz) ** 2))
def sstep(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
rng = np.random.default_rng(3)
def noise(scale, amp):
    n = rng.standard_normal((len(zs) // 8 + 3, len(xs) // 8 + 3))
    from scipy.ndimage import zoom, gaussian_filter
    n = gaussian_filter(n, scale / (CELL * 8)); n = zoom(n, 8, order=3)[:len(zs), :len(xs)]; return amp * n / (np.abs(n).max() + 1e-9)
H = 8.0 + noise(120, 4)
H += g(2300, -950, 450, 330, 95) + g(2000, -700, 260, 200, 55) + g(2650, -1200, 300, 220, 70)              # Black Forest hills
ridge = 260 * np.exp(-((ZZ + 690) / 210) ** 2) * sstep(XX, 2850, 3150)                                      # Dolomites ridge (W-E)
H += ridge + g(3120, -820, 200, 200, 90) + g(3720, -760, 230, 200, 80) + g(3550, -950, 200, 160, 40)
H -= g(3400, -690, 320, 200, 150)                                                                          # Gotthard Pass saddle (wide)
H += g(3450, -1170, 520, 260, 110) * sstep(XX, 2950, 3150)                                                 # northern high valley
H -= g(3420, -1150, 200, 110, 45) * sstep(XX, 3000, 3200)                                                  # basin of the alpine lake
H += g(3000, 0, 320, 240, 75) + g(3250, 100, 220, 160, 35)                                                  # Cornwall hills
H -= g(2960, -60, 95, 85, 48)                                                                              # open-pit mine
desert = sstep(XX, 2980, 3150) * sstep(ZZ, 230, 420)
H += desert * (42 + 6 * np.sin(XX / 37 + ZZ / 95) * np.sin(ZZ / 53)) - g(3600, 900, 60, 380, 25) * desert  # Nevada plateau, dunes, a canyon
H += noise(60, 3) * (1 - desert)
H -= 25 * np.exp(-((ZZ + 150) / 120) ** 2) * sstep(XX, 1800, 2200) * (1 - sstep(XX, 3700, 3900))           # main valley (highway corridor)
H = 7.9 + (H - 7.9) * sstep(XX, 1690, 1900)                                                                 # seamless join with the Docklands ground
H = np.maximum(H, 3.0)
LAKE_LEVEL = float(H[np.abs(ZZ + 1150) < 15][np.abs(XX[np.abs(ZZ + 1150) < 15] - 3420) < 15].min() + 6)
def h_at(x, z):
    i = int(round((z - Z0) / CELL)); j = int(round((x - X0) / CELL)); i = min(max(i, 0), len(zs) - 1); j = min(max(j, 0), len(xs) - 1); return float(H[i, j])
# DEM export (16-bit PNG, 1 unit = 1 cm, 5 m cells)
Image.fromarray(np.round(H * 100).astype(np.uint16)).save(D + 'countryside_dem.png')
meta = {'file': 'countryside_dem.png', 'format': '16-bit grayscale, value = height in cm', 'cell_m': CELL, 'origin_godot': [X0, Z0], 'size_px': [len(xs), len(zs)],
        'extent_godot': {'x': [X0, X1], 'z': [Z0, Z1]}, 'min_m': round(float(H.min()), 1), 'max_m': round(float(H.max()), 1), 'lake_level_m': round(LAKE_LEVEL, 1),
        'tiles': 'six new ground tiles: g03 g13 g23 (x 1690..2825) and g04 g14 g24 (x 2825..3960)', 'join': 'x = 1690 equals the Docklands ground (7.9 m)'}
print('DEM', meta['min_m'], meta['max_m'], 'lake', meta['lake_level_m'])
# ---------- roads
def spline(cp, step=6):
    cp = [cp[0]] + cp + [cp[-1]]; out = []
    for i in range(1, len(cp) - 2):
        p0, p1, p2, p3 = map(np.array, cp[i - 1:i + 3]); n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False): out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(cp[-2])); return [(float(p[0]), float(p[1])) for p in out]
def serpentine(x_a, x_b, z_start, z_end, legs, r=12):
    """switchbacks: each leg crosses the slope from one side to the other while climbing; semicircular hairpins (radius r) join the legs"""
    pts = []; dz = (z_end - z_start) / legs; z = z_start
    for k in range(legs):
        xa, xb = (x_a, x_b) if k % 2 == 0 else (x_b, x_a)
        zl = z + dz - 2 * r * (1 if dz > 0 else -1) * (0 if k == legs - 1 else 1)
        for t in np.linspace(0, 1, 24, endpoint=False): pts.append((xa + (xb - xa) * t, z + (zl - z) * t))
        if k < legs - 1:
            s_ = 1 if xb > xa else -1; cz = zl + (r if dz > 0 else -r)
            for a in np.linspace(-math.pi / 2, math.pi / 2, 12): pts.append((xb + s_ * r * math.cos(a), cz + (r if dz > 0 else -r) * math.sin(a) * (1 if dz > 0 else 1)))
            z = zl + (2 * r if dz > 0 else -2 * r)
        else: pts.append((xb, zl)); z = zl
    return pts
def mk(id_, cls, name, pts2d, width, lanes, speed, h_mode='terrain', **kw):
    pts = []
    for x, z in pts2d:
        pts.append([round(x, 1), round(z, 1), round(h_at(x, z), 1)])          # absolute terrain height (m) for rural roads
    # graded road profile: terrain heights smoothed along the road (the builder cuts / fills the terrain to this profile)
    dist = [0.0]
    for i in range(1, len(pts)): dist.append(dist[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    win = {'expressway': 300, 'ramp': 60, 'mountain_road': 70, 'rural_paved': 300, 'dirt': 250, 'desert_track': 200}.get(cls, 200)
    raw = [p[2] for p in pts]; dist_a = np.array(dist); raw_a = np.array(raw)
    for _ in range(2):
        raw_a = np.array([raw_a[(dist_a > d - win / 2) & (dist_a < d + win / 2)].mean() for d in dist_a])
    if cls == 'mountain_road':      # designed profile: steady climb to the highest point (the pass), steady descent after it
        k = int(np.argmax(raw_a)); top = raw_a[k]
        raw_a = np.array([raw_a[0] + (top - raw_a[0]) * d / dist_a[k] if i <= k else top + (raw_a[-1] - top) * (d - dist_a[k]) / max(1, dist_a[-1] - dist_a[k]) for i, d in enumerate(dist_a)])
    for p, hh in zip(pts, raw_a): p[2] = round(float(hh), 1)
    L = dist[-1]
    gr = [abs(pts[i + 1][2] - pts[i][2]) / max(0.5, math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])) for i in range(len(pts) - 1)]
    r = {'id': id_, 'cls': cls, 'name': name, 'district': 'countryside', 'oneway': False, 'link': False, 'bridge': False, 'width': width, 'width_target': width, 'lanes': lanes,
         'sidewalk': 0.0, 'parking': False, 'median': 0.0, 'speed_kmh': speed, 'narrow': False, 'gap_p20': None, 'from': None, 'to': None, 'internal': False, 'source': 'design',
         'height_mode': 'absolute terrain height (m) in pts[i][2]; grade the terrain along the road when building', 'length_m': round(L), 'max_grade_pct': round(100 * float(np.percentile(gr, 95)), 1), 'pts': pts}
    r.setdefault('level', 'ground'); r.setdefault('deck_height', 0.0)
    r.update(kw); return r
roads = []
# E6 Country Highway: along the main valley to the desert edge (at grade on embankments / cuttings)
hw2 = spline([(1627.5, -305.5), (1750, -260), (1950, -190), (2200, -150), (2500, -150), (2750, -175), (3000, -210), (3250, -200), (3500, -150), (3750, -60), (3930, 60)], 12)
r = mk('c_country_hwy', 'expressway', 'E6 Country Highway', hw2, 23.0, 4, 90, level='ground', deck_height=0.0, note='first 370 m descend from the E6 22 m deck; then at grade in the valley (cuttings/embankments)')
for i, p in enumerate(r['pts']):
    d0 = math.hypot(p[0] - 1627.5, p[1] + 305.5)
    if d0 < 370: p[2] = round(max(p[2], 7.9 + 22 * (1 - d0 / 370)), 1)
roads.append(r)
for nm, pt, dirn in (('Valley exit (trumpet)', (2200, -150), 1), ('Desert exit (trumpet)', (3500, -150), 1)):
    x, z = pt; loop = [(x - 50, z - 25), (x - 10, z - 55), (x + 25, z - 50), (x + 40, z - 15), (x + 15, z + 15), (x, z + 55)]
    roads.append(mk('c_exit_' + nm.split()[0].lower(), 'ramp', nm, spline(loop, 5), 6.0, 1, 40))
# rural paved roads
roads.append(mk('c_old_country', 'rural_paved', 'Old Country Road (Trade Yard -> valley)', spline([(1680, 40), (1800, 60), (1950, 20), (2100, -60), (2200, -95), (2400, -60), (2650, -40), (2850, -120)], 8), 7.0, 2, 60))
roads.append(mk('c_tuscany', 'rural_paved', 'Tuscany Road', spline([(2200, -95), (2180, 120), (2120, 320), (2150, 560), (2300, 800), (2500, 1050), (2700, 1300)], 8), 7.0, 2, 60))
roads.append(mk('c_forest_rd', 'rural_paved', 'Forest Road', spline([(2200, -150), (2260, -330), (2110, -400), (2250, -500), (2060, -580), (2080, -640), (2230, -720), (2120, -820), (2350, -980)], 8), 6.5, 2, 50))
roads.append(mk('c_mine_rd', 'rural_paved', 'Mine Road', spline([(2650, -40), (2780, -10), (2860, -40)], 6), 7.0, 2, 50))
roads.append(mk('c_desert_rd', 'rural_paved', 'Desert Road', spline([(3500, -100), (3480, 150), (3380, 400), (3350, 650), (3450, 900), (3700, 1150), (3900, 1300)], 8), 7.0, 2, 70))
# mountain road: serpentines up the south face to the Gotthard Pass, then down to the alpine lake
south = serpentine(3300, 3500, -280, -640, 13)
north = serpentine(3470, 3330, -720, -1040, 6)
pass_link = [(south[-1][0], south[-1][1]), (3400, -690), (north[0][0], north[0][1])]
mtn = [(3300, -200), (3290, -260)] + south + pass_link[1:] + north + [(3420, -1080)]
roads.append(mk('c_gotthard', 'mountain_road', 'Gotthard Pass Road (serpentines)', mtn, 6.5, 2, 40, hairpins=17, note='17 hairpin bends (12 south face, 5 north face); crash barriers on the valley side; snow poles; viewpoints at the pass and two hairpins'))
# dirt roads
dirt = [('c_dirt_forest1', [(2080, -600), (1950, -800), (2050, -1050), (1900, -1300)]), ('c_dirt_forest2', [(2150, -800), (2450, -900), (2700, -1100), (2850, -1350)]),
        ('c_dirt_forest3', [(2350, -980), (2550, -760), (2800, -620)]), ('c_dirt_pit', [(2860, -40), (2920, -20), (3000, -40), (3030, -110), (2960, -150), (2890, -110), (2900, -60)]),
        ('c_dirt_lake', [(3420, -1080), (3250, -1180), (3420, -1260), (3600, -1180), (3420, -1080)])]
for id_, cp in dirt: roads.append(mk(id_, 'dirt', 'dirt road', spline(cp, 6), 4.5, 1, 30))
for i, x in enumerate(range(1780, 2720, 160)): roads.append(mk(f'c_dirt_farm{i}', 'dirt', 'farm track', [(x, 430), (x, 1340)], 4.0, 1, 25))
# desert tracks (sand)
for i, cp in enumerate([[(3380, 400), (3550, 450), (3750, 380), (3900, 500)], [(3350, 650), (3150, 750), (3100, 1000), (3250, 1250)], [(3450, 900), (3650, 820), (3850, 900), (3800, 1100), (3600, 1200), (3450, 900)]]):
    roads.append(mk(f'c_desert_track{i}', 'desert_track', 'desert track (sand)', spline(cp, 8), 5.0, 1, 40))
print('mountain road', roads[[r['id'] for r in roads].index('c_gotthard')]['length_m'], 'm, p95 grade', roads[[r['id'] for r in roads].index('c_gotthard')]['max_grade_pct'], '%')
# ---------- zones (zones.json)
def rect(x0, z0, x1, z1): return [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]
zones = {'note': 'Side-job zone on NEW terrain (not in the current map files). Godot [x, z]; heights from countryside_dem.png.', 'dem': meta, 'areas': [], 'points': []}
A = zones['areas']
A.append({'id': 'z_forest', 'type': 'forest', 'job': 'logger', 'name': 'Black Forest', 'poly': [[1720, -1390], [2880, -1390], [2880, -620], [2500, -560], [2250, -520], [2000, -520], [1720, -600]],
          'note': 'conifer forest on the hills; fell-able trees within 60 m of the dirt roads'})
A.append({'id': 'z_mine_pit', 'type': 'mine_pit', 'job': 'miner', 'name': 'Cornwall open-pit mine', 'poly': [[2870, -150], [3040, -160], [3070, -20], [2950, 30], [2860, -40]], 'note': 'terraced pit ~48 m deep, ore nodes on the benches, tunnel mouth on the east wall'})
A.append({'id': 'z_desert', 'type': 'desert', 'name': 'Nevada desert', 'poly': [[3000, 260], [3960, 260], [3960, 1375], [3000, 1375]], 'note': 'sand plateau with dunes, a canyon at x 3600, desert tracks; off-road driving'})
A.append({'id': 'z_mountains', 'type': 'mountains', 'name': 'Dolomites', 'poly': [[2900, -1000], [3960, -1000], [3960, -420], [2900, -420]], 'note': 'rocky ridge, peaks up to ~%d m, Gotthard Pass saddle' % int(H.max())})
A.append({'id': 'z_lake', 'type': 'lake', 'name': 'Alpine lake', 'poly': [[3260, -1200], [3420, -1250], [3580, -1190], [3500, -1110], [3330, -1110]], 'water_level_m': round(LAKE_LEVEL, 1)})
A.append({'id': 'z_fishing', 'type': 'fishing_spot', 'job': 'fisher', 'name': 'River-mouth fishing water (existing water, Docklands)', 'poly': [[1080, 1080], [1222, 1080], [1205, 1265], [1050, 1265]]})
# farmland: arable plots (plant) + harvest fields (ready to pick), around the farm office
crops = ['wheat', 'tomatoes', 'potatoes', 'olives', 'watermelons', 'onions']
CROP_AR = {'wheat': 'قمح', 'tomatoes': 'طماطم', 'potatoes': 'بطاطا', 'olives': 'زيتون', 'watermelons': 'دلاع', 'onions': 'بصل'}
k = 0
for i, x in enumerate(range(1790, 2700, 160)):
    for j, z in enumerate(range(440, 1260, 110)):
        if abs(x - 2140) < 90 and abs(z - 560) < 80: continue
        harvest = (i + j) % 3 == 0
        c = crops[(i * 3 + j) % len(crops)]
        A.append({'id': f'farm_{k:03d}', 'type': 'harvest_field' if harvest else 'arable_plot', 'job': 'farmer', 'crop': c if harvest else None,
                  'name_ar': ('حقل جاهز للقطف - ' + CROP_AR[c]) if harvest else 'أرض صالحة للزراعة', 'size_m': [130, 90], 'poly': rect(x + 8, z + 6, x + 138, z + 96),
                  'state': 'ripe: pick and load' if harvest else 'free: plough, sow, water, wait, then it becomes a harvest field'}); k += 1
P_ = zones['points']
P_ += [{'id': 'vp_pass', 'type': 'viewpoint', 'name': 'Gotthard Pass viewpoint', 'pos': [3400, -690]}, {'id': 'vp_hairpin', 'type': 'viewpoint', 'name': 'Hairpin 7 viewpoint', 'pos': [3515, -470]},
       {'id': 'vp_lake', 'type': 'viewpoint', 'name': 'Alpine lake viewpoint', 'pos': [3600, -1180]}, {'id': 'vp_canyon', 'type': 'viewpoint', 'name': 'Canyon rim viewpoint', 'pos': [3560, 700]},
       {'id': 'vp_forest', 'type': 'viewpoint', 'name': 'Forest ridge viewpoint', 'pos': [2300, -950]}]
for p in P_: p['height_m'] = round(h_at(*p['pos']), 1)
json.dump(zones, open(D + 'zones.json', 'w'), ensure_ascii=False, indent=0)
# ---------- update roads.json / buildings.json
R = json.load(open(D + 'roads.json')); R['roads'] = [r for r in R['roads'] if not r['id'].startswith('c_')] + roads
R['classes'].update({'rural_paved': dict(width=7.0, lanes=2, sidewalk=0, parking=False, median=0, speed=60, note='country asphalt, no kerbs, gravel shoulders'),
                     'mountain_road': dict(width=6.5, lanes=2, sidewalk=0, parking=False, median=0, speed=40, note='serpentines, hairpins r~22 m, barriers, max ~10-12 %'),
                     'dirt': dict(width=4.5, lanes=1, sidewalk=0, parking=False, median=0, speed=30, note='unpaved gravel/earth'),
                     'desert_track': dict(width=5.0, lanes=1, sidewalk=0, parking=False, median=0, speed=40, note='sand track, off-road')})
R['classes'].pop('track', None); R['roads'] = [r for r in R['roads'] if r['cls'] != 'track']
json.dump(R, open(D + 'roads.json', 'w'), ensure_ascii=False)
BJ = json.load(open(D + 'buildings.json'))
BJ['areas'] = [a for a in BJ['areas'] if a['type'] not in ('farm_field', 'forest', 'mine_pit', 'fishing_spot')] 
pos = {'s_farm': (2140, 560), 's_logging': (2080, -620), 's_mine': (2820, -60)}
for b in BJ['buildings']:
    if b['id'] in pos:
        x, z = pos[b['id']]; w = 18; dd = 12
        b['icon_pos'] = [x, z]; b['footprint'] = [[x - w / 2, z - dd / 2], [x + w / 2, z - dd / 2], [x + w / 2, z + dd / 2], [x - w / 2, z + dd / 2]]
        if 'job_office' in b: b['job_office']['office_pos'] = [x, z]
        b['district'] = {'s_farm': 'tuscany', 's_logging': 'black_forest', 's_mine': 'cornwall'}[b['id']]
BJ['buildings'] = [b for b in BJ['buildings'] if b['type'] != 'viewpoint']
for p in P_:
    x, z = p['pos']
    from districts import district_of as _dof
    BJ['buildings'].append({'id': p['id'], 'district': _dof(x, z), 'type': 'viewpoint', 'name': p['name'], 'name_ar': 'نقطة مشاهدة', 'source': 'new:countryside', 'action': 'new',
                            'footprint': [[x - 6, z - 4], [x + 6, z - 4], [x + 6, z + 4], [x - 6, z + 4]], 'icon_pos': [x, z], 'area_m2': 48, 'floors': 0, 'height_m': 0, 'frontage': 'mountain_road', 'tier': 2, 'interior': 'no'})
BJ['types']['viewpoint'] = {'ar': 'نقطة مشاهدة', 'tier': 2, 'interior_policy': 'no'}
for c in BJ['legend']:
    if c['cat'] == 'الترفيه' and 'viewpoint' not in c['types']: c['types'].append('viewpoint')
for j in BJ['jobs']:
    if j['job_id'] == 'farmer': j['resource_areas'] = ['arable_plot', 'harvest_field']; j['office_pos'] = list(pos['s_farm'])
    if j['job_id'] == 'logger': j['office_pos'] = list(pos['s_logging'])
    if j['job_id'] == 'miner': j['office_pos'] = list(pos['s_mine'])
BJ['outer_zone'] = {'terrain': 'NEW: six new ground tiles (x 1690..3960, z -1395..1375, 2.27 x 2.77 km) from countryside_dem.png; nothing of it exists in the current map files',
                    'existing_land_used': ['fishing: existing river-mouth water + pier (Docklands)', 'selling depots: Docklands Trade Yard (freed land)'], 'zones_file': 'zones.json'}
json.dump(BJ, open(D + 'buildings.json', 'w'), ensure_ascii=False)
from collections import Counter
print('zones', Counter(a['type'] for a in A), 'roads', Counter(r['cls'] for r in roads))
