# Stage 2: prune roads, junctions, building keep/delete, infill + new lots, functions -> roads.json, buildings.json, buildings_deleted.json
import sys, math, json, random; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from districts import DISTRICTS, district_of, BY_ID
from PIL import Image, ImageDraw
from collections import defaultdict, Counter
from scipy import ndimage
from scipy.cluster.vq import kmeans2
from scipy.spatial import ConvexHull, cKDTree
from matplotlib.path import Path
random.seed(7); np.random.seed(7)
st = json.load(open(D + 'osm/roads_stage1.json')); SPEC = st['spec']; roads = st['roads']
W, H = GX1 - GX0, GZ1 - GZ0
def plen(p): return sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))
def mid(p): return p[len(p) // 2]
RANK = {'pedestrian': 0, 'local': 1, 'street': 2, 'avenue': 3, 'boulevard': 4}
# ---------------- A. prune roads: alleys (real gap < 4.5 m) and short dead ends
for r in roads: r['district'] = district_of(*mid(r['pts']))
roads = [r for r in roads if not (r['cls'] == 'local' and r['gap_p20'] < 4.5)]
for it in range(3):
    deg = Counter(n for r in roads for n in r['nodes'])
    roads = [r for r in roads if not (r['cls'] in ('local', 'pedestrian') and plen(r['pts']) < 45 and (deg[r['nodes'][0]] == 1 or deg[r['nodes'][1]] == 1))]
print('roads after prune', len(roads), Counter(r['cls'] for r in roads))
# ---------------- B. junctions: cluster road-end nodes of degree>=3 within 20 m (dual carriageways give several nodes)
_, ntag = load_ways()
endpos = {}
for r in roads:
    endpos[r['nodes'][0]] = tuple(r['pts'][0]); endpos[r['nodes'][1]] = tuple(r['pts'][-1])
deg = Counter(n for r in roads for n in r['nodes'])
jn = [n for n, k in deg.items() if k >= 3]
P = np.array([endpos[n] for n in jn]); tree = cKDTree(P)
parent = list(range(len(jn)))
def f(i):
    while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
    return i
for i, j in tree.query_pairs(20.0): parent[f(i)] = f(j)
groups = defaultdict(list)
for i, n in enumerate(jn): groups[f(i)].append(n)
node2j = {}
sig = {}
ways_all, _ = load_ways()
for w in ways_all:
    for x, y, n in w['pts']:
        if ntag.get(str(n)) == 'traffic_signals': sig[n] = (x, -y)
sigtree = cKDTree(np.array(list(sig.values())))
img = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(img)
for b in load_bldg(): dd.polygon([(x - GX0, -y - GZ0) for x, y in b['poly']], fill=1)
BM_ALL = np.array(img, dtype=bool)
DIST_B = ndimage.distance_transform_edt(~BM_ALL)          # metres to nearest real building
junctions = []
for k, (g, ns) in enumerate(groups.items()):
    c = np.mean([endpos[n] for n in ns], axis=0); jid = f'j{k}'
    for n in ns: node2j[n] = jid
    junctions.append({'id': jid, 'x': round(float(c[0]), 1), 'z': round(float(c[1]), 1), 'nodes': ns})
for r in roads:
    r['from'] = node2j.get(r['nodes'][0]); r['to'] = node2j.get(r['nodes'][1])
    r['internal'] = r['from'] is not None and r['from'] == r['to']
for j in junctions:
    arms = [r for r in roads if (r['from'] == j['id']) != (r['to'] == j['id'])]
    cls = sorted({r['cls'] for r in arms}, key=lambda c: -RANK[c])
    j['arms'] = len(arms); j['classes'] = cls; j['district'] = district_of(j['x'], j['z'])
    near_sig = sigtree.query((j['x'], j['z']))[0] < 25
    top = RANK[cls[0]] if cls else 0; second = RANK[cls[1]] if len(cls) > 1 else top
    px, pz = int(j['x'] - GX0), int(j['z'] - GZ0)
    j['free_radius'] = round(float(DIST_B[min(H - 1, max(0, pz)), min(W - 1, max(0, px))]), 1)
    if top >= 3 or (near_sig and top >= 2): j['control'] = 'signals'
    elif top == 2: j['control'] = 'stop_minor'          # minor arms stop / give way to the street
    else: j['control'] = 'give_way'
    j['crossings'] = j['control'] == 'signals' or top >= 2
# designed roundabouts: big junctions with room (no real building within the circle), not on boulevard-boulevard (too much traffic -> signals)
cand = sorted([j for j in junctions if GX0 + 120 < j['x'] < GX1 - 120 and GZ0 + 120 < j['z'] < GZ1 - 120 and j['arms'] >= 4 and j['free_radius'] >= 30 and j['classes'] and RANK[j['classes'][0]] in (2, 3, 4)
               and not (len(j['classes']) > 1 and RANK[j['classes'][1]] == 4)], key=lambda j: -j['free_radius'])
chosen = []
for j in cand:
    if all(math.hypot(j['x'] - c['x'], j['z'] - c['z']) > 350 for c in chosen): chosen.append(j)
    if len(chosen) >= 12: break
for j in chosen: j['control'] = 'roundabout'; j['roundabout_radius'] = round(min(24.0, j['free_radius'] - 10), 1)
print('junctions', len(junctions), Counter(j['control'] for j in junctions))
# ---------------- corridor rasters (target width incl. sidewalks) and class raster
def draw_roads(widthf):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for r in sorted(roads, key=lambda r: RANK[r['cls']]):
        d.line([(x - GX0, z - GZ0) for x, z in r['pts']], fill=RANK[r['cls']] + 1, width=max(1, int(round(widthf(r)))), joint='curve')
    for j in junctions:
        if j['control'] == 'roundabout':
            R = j['roundabout_radius'] + 9; d.ellipse((j['x'] - GX0 - R, j['z'] - GZ0 - R, j['x'] - GX0 + R, j['z'] - GZ0 + R), fill=4)
    return np.array(im)
CORR = draw_roads(lambda r: r['width_target'] + 2 * SPEC[r['cls']]['sidewalk'])     # land reserved for road + sidewalks
CARR = draw_roads(lambda r: r['width'])                                           # carriageway as it fits today
NEAR = ndimage.maximum_filter(CORR, size=31)                                       # best road class within 15 m
water = load_water(); wim = Image.new('L', (W, H), 0); wd = ImageDraw.Draw(wim)
for a in water['areas']: wd.polygon([(x - GX0, -y - GZ0) for x, y in a], fill=1)
for l in water['lines']: wd.line([(x - GX0, -y - GZ0) for x, y in l['pts']], fill=1, width=int(l['w']))
WAT = np.array(wim, dtype=bool)
# ---------------- C. PLATEAU buildings: keep / delete
B = load_bldg(); keep = []; deleted = []; HGT = np.zeros((H, W), np.float32); POOL = np.zeros((H, W), bool)
def mask_of(poly):
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    x0, x1, z0, z1 = int(min(xs)) - GX0, int(max(xs)) + 1 - GX0, int(min(zs)) - GZ0, int(max(zs)) + 1 - GZ0
    x0, z0 = max(0, x0), max(0, z0); x1, z1 = min(W, x1), min(H, z1)
    if x1 <= x0 or z1 <= z0: return None
    gx, gz = np.meshgrid(np.arange(x0, x1) + GX0 + 0.5, np.arange(z0, z1) + GZ0 + 0.5)
    m = Path(poly).contains_points(np.c_[gx.ravel(), gz.ravel()]).reshape(gx.shape)
    return (z0, z1, x0, x1, m)
rail = []
for b in B:
    poly = [(x, -y) for x, y in b['poly']]; h = b['zmax'] - b['zmin']
    L, S = max(b['w'], b['d']), min(b['w'], b['d']); el = L / max(S, 0.5); comp = b['roof'] / max(b['hull'], 1)
    mk = mask_of(poly)
    if mk is None: continue
    z0, z1, x0, x1, m = mk
    carr = (CARR[z0:z1, x0:x1][m] > 0).mean() if m.any() else 0
    reason = None
    if el > 6 and h < 30: reason = 'rail_or_viaduct'
    elif b['hull'] < 40 or h < 3.5: reason = 'tiny'
    elif comp < 0.45 and h < 40: reason = 'odd_shape'
    elif carr > 0.08: reason = 'blocks_road'
    elif b['hull'] < 200 and h < 45: reason = 'small_replaced_by_infill'
    cx, cz = float(np.mean([p[0] for p in poly])), float(np.mean([p[1] for p in poly]))
    if reason:
        deleted.append({'src': b['src'], 'tile': b['tile'], 'reason': reason, 'center': [round(b['cx'], 1), round(-b['cy'], 1)], 'height': round(h, 1)})
        if reason in ('small_replaced_by_infill', 'odd_shape', 'blocks_road', 'tiny'):
            POOL[z0:z1, x0:x1] |= m; hv = HGT[z0:z1, x0:x1]; hv[m] = np.maximum(hv[m], h)
        if reason == 'rail_or_viaduct': rail.append(poly)
    else:
        keep.append({'src': b['src'], 'poly': poly, 'h': h, 'hull': b['hull'], 'cx': round(b['cx'], 1), 'cz': round(-b['cy'], 1), 'mk': mk})
print('plateau keep', len(keep), 'deleted', Counter(d['reason'] for d in deleted))
KEEPM = np.zeros((H, W), bool)
for k in keep:
    z0, z1, x0, x1, m = k['mk']; KEEPM[z0:z1, x0:x1] |= m
KEEPD = ndimage.binary_dilation(KEEPM, iterations=2)
# areas: parks / plazas (designed)
areas = []
if rail:
    pts = np.array([p for poly in rail for p in poly if -200 < p[0] < -40 and -480 < p[1] < 0])
    hull = pts[ConvexHull(pts).vertices]
    areas.append({'id': 'a_station_gardens', 'type': 'park', 'name': 'Station Gardens', 'district': 'midtown', 'poly': [[round(float(a), 1), round(float(b), 1)] for a, b in hull],
                  'note': 'former Tokyo Station platforms and tracks (deleted): linear park + bus/taxi terminal on its east edge'})
areas.append({'id': 'a_hyde_park', 'type': 'park', 'name': 'Hyde Park', 'district': 'hyde_park', 'poly': [list(p) for p in BY_ID['hyde_park']['poly']],
              'note': 'whole district is parkland around the existing moats (OSM water); only kiosks/pavilions'})
areas.append({'id': 'a_central_plaza', 'type': 'plaza', 'name': 'Central Plaza (spawn)', 'district': 'midtown', 'poly': [[-40, -100], [140, -100], [150, -30], [60, 60], [-60, 60], [-70, -40]],
              'note': 'the empty Yaesu ground in front of the hospital: paved plaza with fountain, trees, benches, taxi rank; spawn (0,0) stays open; sightline to the hospital and to Central Station'})
PARKM = np.zeros((H, W), bool)
for a in areas:
    mk = mask_of([tuple(p) for p in a['poly']])
    if mk: z0, z1, x0, x1, m = mk; PARKM[z0:z1, x0:x1] |= m
HOSP = np.zeros((H, W), bool); HOSP[-189 - GZ0:-111 - GZ0, -10 - GX0:66 - GX0] = True
# ---------------- D/E. infill (where small buildings were) + new lots on empty land
VOID = (DIST_B > 35) & ~WAT & ~PARKM & ~HOSP
dist_grid = np.zeros((H // 10 + 1, W // 10 + 1), object)
DID = {d['id']: i for i, d in enumerate(DISTRICTS)}
dg = np.zeros((H // 10 + 1, W // 10 + 1), np.int8)
for zi in range(dg.shape[0]):
    for xi in range(dg.shape[1]): dg[zi, xi] = DID[district_of(xi * 10 + GX0 + 5, zi * 10 + GZ0 + 5)]
DGRID = np.kron(dg, np.ones((10, 10), np.int8))[:H, :W]
FILL_DIST = {'brooklyn': 900, 'docklands': 2600, 'marina': 1100, 'midtown': 1600, 'soho': 900, 'montmartre': 800, 'chelsea': 1000, 'mayfair': 1000, 'manhattan': 1500}
base = (POOL | VOID) & (CORR == 0) & ~KEEPD & ~WAT & ~PARKM & ~HOSP
base &= DGRID != DID['hyde_park']
base = ndimage.binary_opening(base, iterations=2)
lab, nlab = ndimage.label(base)
print('fill components', nlab)
objs = ndimage.find_objects(lab)
newb = []
for i, sl in enumerate(objs):
    m = lab[sl] == i + 1; area = int(m.sum())
    if area < 120: continue
    zz, xx = np.nonzero(m); zz = zz + sl[0].start; xx = xx + sl[1].start
    dist = DISTRICTS[int(np.bincount(DGRID[zz, xx]).argmax())]['id']
    tgt = FILL_DIST.get(dist, 1000); k = max(1, int(round(area / tgt)))
    pts = np.c_[xx, zz].astype(float)
    if k > 1:
        _, labk = kmeans2(pts, k, minit='++', seed=1, iter=8)
    else: labk = np.zeros(len(pts), int)
    for q in range(k):
        sel = labk == q
        if sel.sum() < 120: 
            if sel.sum() >= 60: newb.append({'pocket': True, 'pts': pts[sel], 'dist': dist})
            continue
        newb.append({'pocket': False, 'pts': pts[sel], 'dist': dist, 'h': float(np.median(HGT[zz[sel], xx[sel]])) if POOL[zz[sel], xx[sel]].mean() > 0.5 else 0.0,
                     'infill': bool(POOL[zz[sel], xx[sel]].mean() > 0.5)})
print('new pieces', len(newb), 'pockets', sum(1 for n in newb if n['pocket']))
# ---------------- F. building records + function assignment
TYPE = {  # type: (arabic name, tier 1..3, interior policy, icon group)
 'hospital': ('مستشفى', 1, 'yes'), 'police_hq': ('مقر الشرطة', 1, 'yes'), 'police': ('مركز شرطة', 1, 'later'), 'city_hall': ('دار المدينة', 1, 'yes'),
 'fire_station': ('مركز الحماية المدنية', 1, 'later'), 'central_station': ('المحطة المركزية', 1, 'later'), 'bus_terminal': ('محطة الحافلات', 2, 'no'),
 'fuel': ('محطة وقود', 1, 'yes'), 'bank': ('بنك', 1, 'yes'), 'atm': ('صراف آلي', 2, 'no'), 'post_office': ('مكتب البريد', 2, 'later'),
 'supermarket': ('سوبر ماركت', 1, 'yes'), 'convenience': ('محل مواد غذائية', 2, 'later'), 'bakery': ('مخبزة', 2, 'later'),
 'clothes': ('محل ملابس', 2, 'yes'), 'shoes': ('محل أحذية', 3, 'later'), 'jewelry': ('محل مجوهرات', 2, 'later'), 'electronics': ('محل هواتف وإلكترونيات', 2, 'later'),
 'cafe': ('مقهى', 2, 'yes'), 'restaurant': ('مطعم', 2, 'later'), 'fastfood': ('أكل سريع', 2, 'later'), 'barber': ('حلاق', 3, 'later'),
 'pharmacy': ('صيدلية', 2, 'later'), 'clinic': ('عيادة', 2, 'later'), 'gym': ('قاعة رياضة', 2, 'later'), 'hotel': ('فندق', 2, 'later'),
 'mall': ('مركز تجاري', 1, 'later'), 'cinema': ('سينما', 2, 'later'), 'school': ('مدرسة', 2, 'later'), 'university': ('جامعة', 2, 'no'),
 'mosque': ('مسجد', 2, 'later'), 'stadium': ('ملعب', 1, 'no'), 'car_dealer': ('معرض سيارات', 1, 'yes'), 'mechanic': ('ميكانيك', 1, 'yes'),
 'car_wash': ('غسيل السيارات', 2, 'no'), 'parking_garage': ('حظيرة سيارات متعددة الطوابق', 2, 'no'), 'parking': ('موقف سيارات', 2, 'no'),
 'taxi': ('محطة سيارات الأجرة', 3, 'no'), 'real_estate': ('وكالة عقارية', 3, 'later'), 'truck_depot': ('مستودع الشاحنات', 2, 'later'),
 'warehouse': ('مستودع', 3, 'no'), 'factory': ('مصنع', 3, 'no'), 'port': ('الميناء', 1, 'no'), 'fish_market': ('سوق السمك', 2, 'later'),
 'office': ('مكاتب', 3, 'no'), 'office_tower': ('برج مكاتب', 3, 'no'), 'apartment': ('عمارة سكنية', 3, 'shared_apartment'), 'apartment_tower': ('برج سكني', 3, 'shared_apartment'),
 'mixed': ('عمارة محلات وسكن', 3, 'shared_apartment'), 'park_kiosk': ('كشك الحديقة', 3, 'no'),
}
recs = []
def rec(src, poly, dist, floors, h, origin, area):
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    c = (float(np.mean(xs)), float(np.mean(zs)))
    px, pz = int(c[0] - GX0), int(c[1] - GZ0)
    fr = int(NEAR[min(H - 1, max(0, pz)), min(W - 1, max(0, px))])
    if fr == 0:   # look further for the frontage road
        r = int(max(15, math.sqrt(area) / 2 + 12)); fr = int(CORR[max(0, pz - r):pz + r, max(0, px - r):px + r].max())
    recs.append({'src': src, 'poly': poly, 'district': dist, 'floors': floors, 'h': h, 'origin': origin, 'area': round(area, 1), 'c': c,
                 'front': ['none', 'pedestrian', 'local', 'street', 'avenue', 'boulevard'][fr]})
for k in keep:
    poly = k['poly']; dist = district_of(np.mean([p[0] for p in poly]), np.mean([p[1] for p in poly]))
    rec('plateau:' + k['src'], [[round(x, 1), round(z, 1)] for x, z in poly], dist, max(1, int(round(k['h'] / 3.6))), round(k['h'], 1), 'keep', k['hull'])
for n in newb:
    pts = n['pts'] + GX0 * np.array([1, 0]) + GZ0 * np.array([0, 1]) + 0.5
    try: hv = pts[ConvexHull(pts).vertices]
    except Exception: continue
    area = float(len(pts))
    if n['pocket']:
        rec('new:pocket', [[round(float(a), 1), round(float(b), 1)] for a, b in hv], n['dist'], 0, 0, 'new_lot', area); recs[-1]['pocket'] = True; continue
    dist = n['dist']
    fl = {'docklands': 2, 'brooklyn': 7, 'marina': 8, 'midtown': 6}.get(dist, 6)
    if n['infill'] and n['h'] > 0: fl = int(np.clip(round(n['h'] / 3.5), 3, 10))
    rec('new:infill' if n['infill'] else 'new:lot', [[round(float(a), 1), round(float(b), 1)] for a, b in hv], dist, fl, round(fl * 3.5, 1), 'new', area)
print('records', len(recs))
# public-place quotas per district: (type, count, min area, max area, min frontage rank, min spacing m)
FR = {'none': 0, 'pedestrian': 1, 'local': 2, 'street': 3, 'avenue': 4, 'boulevard': 5}
Q = {
 'manhattan': [('city_hall', 1, 3000, 1e9, 5, 0), ('police_hq', 1, 1500, 9000, 4, 0), ('bank', 6, 400, 1e9, 3, 150), ('atm', 4, 0, 400, 2, 150), ('hotel', 3, 1200, 1e9, 4, 250),
               ('cafe', 5, 150, 900, 2, 150), ('restaurant', 4, 150, 1500, 2, 150), ('fastfood', 2, 150, 800, 3, 300), ('parking_garage', 4, 900, 4000, 3, 300), ('parking', 3, 0, 1e9, 2, 250),
               ('post_office', 1, 400, 3000, 3, 0), ('clothes', 2, 200, 1500, 3, 250), ('gym', 2, 300, 2000, 2, 300), ('pharmacy', 2, 120, 600, 2, 300), ('fuel', 1, 500, 4000, 4, 0),
               ('convenience', 3, 100, 600, 2, 250), ('taxi', 1, 0, 1e9, 4, 0)],
 'midtown': [('central_station', 1, 0, 1e9, 0, 0), ('fire_station', 1, 600, 4000, 4, 0), ('police', 1, 500, 4000, 3, 0), ('bus_terminal', 1, 800, 1e9, 3, 0), ('bank', 2, 300, 1e9, 3, 150),
             ('cafe', 3, 120, 900, 2, 120), ('fastfood', 2, 120, 900, 2, 150), ('pharmacy', 1, 100, 600, 2, 0), ('parking', 3, 0, 1e9, 2, 200), ('parking_garage', 2, 900, 5000, 3, 250),
             ('fuel', 1, 500, 4000, 4, 0), ('supermarket', 1, 800, 4000, 3, 0), ('clinic', 1, 200, 1500, 2, 0), ('hotel', 1, 1000, 1e9, 4, 0), ('taxi', 1, 0, 1e9, 3, 0), ('atm', 2, 0, 400, 2, 150)],
 'soho': [('mall', 1, 3000, 1e9, 4, 0), ('clothes', 7, 150, 2000, 2, 120), ('shoes', 3, 100, 800, 2, 150), ('jewelry', 2, 100, 800, 3, 250), ('electronics', 3, 120, 1200, 2, 200),
          ('cafe', 5, 100, 900, 2, 120), ('restaurant', 5, 120, 1500, 2, 120), ('fastfood', 3, 100, 800, 2, 150), ('bank', 3, 300, 1e9, 3, 200), ('atm', 3, 0, 400, 2, 150),
          ('supermarket', 1, 800, 4000, 3, 0), ('parking_garage', 3, 900, 4000, 3, 250), ('parking', 4, 0, 1e9, 2, 200), ('police', 1, 400, 3000, 3, 0), ('pharmacy', 2, 100, 600, 2, 250),
          ('barber', 2, 60, 400, 2, 200), ('fuel', 1, 500, 4000, 4, 0), ('hotel', 1, 1000, 1e9, 4, 0)],
 'mayfair': [('jewelry', 3, 100, 1000, 3, 150), ('clothes', 6, 150, 2500, 3, 120), ('shoes', 2, 100, 1000, 3, 150), ('bank', 3, 300, 1e9, 3, 200), ('hotel', 3, 1200, 1e9, 4, 250),
             ('mall', 1, 3000, 1e9, 4, 0), ('cafe', 5, 100, 900, 2, 120), ('restaurant', 5, 120, 1500, 2, 120), ('cinema', 1, 1200, 1e9, 3, 0), ('electronics', 2, 120, 1500, 3, 250),
             ('parking_garage', 3, 900, 4000, 3, 250), ('parking', 3, 0, 1e9, 2, 200), ('atm', 3, 0, 400, 2, 150), ('fuel', 1, 500, 4000, 4, 0), ('police', 1, 400, 3000, 3, 0), ('pharmacy', 1, 100, 600, 2, 0),
             ('real_estate', 1, 100, 800, 3, 0), ('fastfood', 2, 100, 800, 2, 200)],
 'montmartre': [('cafe', 5, 80, 700, 2, 120), ('bakery', 3, 60, 500, 2, 150), ('convenience', 4, 60, 600, 2, 150), ('barber', 3, 50, 400, 2, 150), ('pharmacy', 2, 80, 600, 2, 250),
                ('school', 2, 1200, 1e9, 2, 400), ('mosque', 1, 600, 3000, 2, 0), ('restaurant', 3, 100, 1200, 2, 150), ('supermarket', 1, 600, 4000, 3, 0), ('clothes', 2, 100, 1500, 2, 200),
                ('gym', 1, 300, 2000, 2, 0), ('clinic', 1, 200, 1500, 2, 0), ('parking', 4, 0, 1e9, 2, 200), ('fuel', 1, 500, 4000, 4, 0), ('police', 1, 300, 3000, 3, 0), ('real_estate', 1, 80, 800, 2, 0),
                ('bank', 1, 200, 1e9, 3, 0), ('atm', 2, 0, 300, 2, 200)],
 'brooklyn': [('supermarket', 2, 800, 5000, 3, 500), ('convenience', 6, 60, 700, 2, 200), ('bakery', 4, 60, 700, 2, 200), ('school', 3, 1500, 1e9, 2, 450), ('mosque', 2, 600, 4000, 2, 600),
              ('cafe', 5, 80, 900, 2, 150), ('pharmacy', 3, 80, 700, 2, 300), ('clinic', 1, 300, 2000, 2, 0), ('barber', 3, 50, 500, 2, 200), ('gym', 2, 300, 3000, 2, 400),
              ('fuel', 3, 500, 4000, 4, 400), ('parking', 6, 0, 1e9, 2, 250), ('police', 1, 400, 3000, 3, 0), ('fire_station', 1, 600, 4000, 3, 0), ('fastfood', 3, 100, 900, 2, 250),
              ('real_estate', 2, 80, 900, 2, 300), ('car_wash', 1, 300, 2500, 3, 0), ('post_office', 1, 300, 2500, 3, 0), ('atm', 3, 0, 400, 2, 250), ('bank', 1, 200, 1e9, 3, 0)],
 'chelsea': [('hotel', 4, 1000, 1e9, 3, 200), ('restaurant', 4, 120, 1500, 2, 150), ('cafe', 4, 100, 900, 2, 150), ('gym', 1, 300, 2500, 2, 0), ('cinema', 1, 1200, 1e9, 3, 0),
             ('bank', 2, 300, 1e9, 3, 250), ('parking', 3, 0, 1e9, 2, 200), ('parking_garage', 1, 900, 4000, 3, 0), ('fuel', 1, 500, 4000, 4, 0), ('convenience', 2, 80, 600, 2, 200), ('pharmacy', 1, 100, 600, 2, 0),
             ('fastfood', 2, 100, 900, 2, 200), ('clinic', 1, 200, 1500, 2, 0), ('atm', 2, 0, 400, 2, 200)],
 'marina': [('fish_market', 1, 1500, 1e9, 3, 0), ('restaurant', 4, 120, 1500, 2, 150), ('cafe', 4, 100, 900, 2, 150), ('hotel', 1, 1000, 1e9, 3, 0), ('convenience', 2, 60, 600, 2, 200),
            ('supermarket', 1, 600, 4000, 3, 0), ('parking', 3, 0, 1e9, 2, 200), ('fuel', 1, 500, 4000, 4, 0), ('gym', 1, 300, 2500, 2, 0), ('pharmacy', 1, 80, 600, 2, 0), ('school', 1, 1200, 1e9, 2, 0), ('atm', 1, 0, 400, 2, 0)],
 'docklands': [('port', 1, 4000, 1e9, 2, 0), ('car_dealer', 3, 1200, 8000, 4, 300), ('mechanic', 4, 400, 4000, 3, 300), ('truck_depot', 2, 2500, 1e9, 3, 400), ('factory', 5, 2000, 1e9, 2, 200),
               ('fuel', 3, 500, 4000, 4, 400), ('car_wash', 2, 300, 2500, 3, 400), ('parking', 4, 0, 1e9, 2, 250), ('fire_station', 1, 600, 4000, 3, 0), ('police', 1, 300, 3000, 3, 0),
               ('fastfood', 2, 100, 900, 3, 300), ('cafe', 2, 100, 900, 2, 300), ('convenience', 1, 60, 600, 2, 0)],
 'hyde_park': [],
}
# hospital record (existing, our model) + its parking
recs.append({'src': 'own:hospital', 'poly': [[-10, -189], [66, -189], [66, -111], [-10, -111]], 'district': 'midtown', 'floors': 2, 'h': 12.0, 'origin': 'existing', 'area': 5928.0,
             'c': (22.0, -138.0), 'front': 'avenue', 'type': 'hospital'})
for r in recs:
    if r['src'].endswith('tkjp200019'): r['type'] = 'central_station'
def sq(r): return [r['c'][0], r['c'][1]]
placed = defaultdict(list)
for dist, quota in Q.items():
    pool = [r for r in recs if r['district'] == dist and 'type' not in r]
    for t, cnt, amin, amax, fmin, spacing in quota:
        if t == 'central_station': continue
        for _ in range(cnt):
            best = None; bs = -1e9
            for r in pool:
                if 'type' in r: continue
                if t == 'parking':
                    if not (r.get('pocket') or (r['origin'] == 'new' and 200 <= r['area'] <= 2500)): continue
                elif r.get('pocket'): continue
                if t in ('fuel', 'car_wash') and r['origin'] == 'keep': continue           # fuel/wash need open lots: only new lots/infill
                if not (amin <= r['area'] <= amax): continue
                fr = FR[r['front']]
                if fr < fmin: continue
                dmin = min([math.hypot(r['c'][0] - p[0], r['c'][1] - p[1]) for p in placed[t]] + [1e9])
                if dmin < spacing: continue
                s = fr * 10 + min(dmin, 600) / 30 + random.random() * 6
                if t in ('city_hall', 'mall', 'stadium', 'university', 'port', 'hotel', 'police_hq'): s += r['area'] / 400
                if s > bs: bs = s; best = r
            if best is None: continue
            best['type'] = t; placed[t].append(best['c'])
# generic functions for the rest
for r in recs:
    if 'type' in r: continue
    d = r['district']; fl = r['floors']
    if r.get('pocket'): r['type'] = 'parking' if r['front'] in ('street', 'avenue', 'boulevard', 'local') and random.random() < 0.5 else 'park_kiosk'; continue
    if d == 'hyde_park': r['type'] = 'park_kiosk'
    elif d == 'docklands': r['type'] = random.choices(['warehouse', 'factory', 'office', 'apartment'], [60, 15, 15, 10])[0]
    elif fl >= 18: r['type'] = {'manhattan': 'office_tower', 'midtown': 'office_tower', 'soho': 'office_tower', 'mayfair': 'office_tower', 'chelsea': 'office_tower'}.get(d, 'apartment_tower')
    elif d in ('manhattan', 'midtown'): r['type'] = random.choices(['office', 'mixed', 'apartment'], [70, 20, 10])[0]
    elif d in ('soho', 'mayfair'): r['type'] = random.choices(['mixed', 'office', 'apartment'], [55, 35, 10])[0]
    elif d == 'chelsea': r['type'] = random.choices(['mixed', 'office', 'apartment'], [40, 30, 30])[0]
    else: r['type'] = random.choices(['apartment', 'mixed', 'office'], [60, 32, 8])[0]
# pocket parks are not buildings: move to areas
real = [r for r in recs if r['type'] != 'park_kiosk' or r['district'] == 'hyde_park']
for r in recs:
    if r['type'] == 'park_kiosk' and r['district'] != 'hyde_park':
        areas.append({'id': f'a_pocket{len(areas)}', 'type': 'pocket_park', 'district': r['district'], 'poly': r['poly'], 'name': 'pocket park'})
# hyde park pavilions (new, few)
for i, (x, z, t) in enumerate([(-1150, -600, 'cafe'), (-1000, 150, 'cafe'), (-1300, 350, 'police'), (-900, -1000, 'restaurant'), (-1250, -150, 'parking'), (-850, 450, 'parking'), (-1400, -1100, 'gym')]):
    real.append({'src': 'new:pavilion', 'poly': [[x - 9, z - 7], [x + 9, z - 7], [x + 9, z + 7], [x - 9, z + 7]], 'district': 'hyde_park', 'floors': 1, 'h': 4.5, 'origin': 'new', 'area': 252.0, 'c': (x, z), 'front': 'street', 'type': t})
# stadium: a designed site in Hyde Park (open land, clear of OSM water)
for (x, z) in [(-1250, 450), (-1150, 480), (-1350, 250), (-1450, -300)]:
    zz0, xx0 = int(z - GZ0), int(x - GX0)
    if not WAT[zz0 - 80:zz0 + 80, xx0 - 100:xx0 + 100].any():
        real.append({'src': 'new:stadium', 'poly': [[x - 95, z - 70], [x + 95, z - 70], [x + 95, z + 70], [x - 95, z + 70]], 'district': 'hyde_park', 'floors': 3, 'h': 22.0,
                     'origin': 'new', 'area': 26600.0, 'c': (x, z), 'front': 'avenue', 'type': 'stadium'}); print('stadium at', x, z); break
real = [r for r in real if r['type'] != 'park_kiosk']
# names: foreign-city names for public places, plain numbered names for homes/offices
CITY = ['Lyon', 'Vienna', 'Oslo', 'Porto', 'Kyoto', 'Seville', 'Geneva', 'Toronto', 'Lisbon', 'Prague', 'Bergen', 'Napoli', 'Milano', 'Malaga', 'Bruges', 'Dublin', 'Quebec', 'Sydney', 'Denver', 'Austin',
        'Ghent', 'Bilbao', 'Krakow', 'Riga', 'Tallinn', 'Zurich', 'Hamburg', 'Nice', 'Marseille', 'Valencia', 'Cordoba', 'Granada', 'Venice', 'Verona', 'Florence', 'Salzburg', 'Monaco', 'Malta', 'Palermo', 'Lille']
CITY_AR = {'Lyon': 'ليون', 'Vienna': 'فيينا', 'Oslo': 'أوسلو', 'Porto': 'بورتو', 'Kyoto': 'كيوتو', 'Seville': 'إشبيلية', 'Geneva': 'جنيف', 'Toronto': 'تورونتو', 'Lisbon': 'لشبونة', 'Prague': 'براغ',
           'Bergen': 'بيرغن', 'Napoli': 'نابولي', 'Milano': 'ميلانو', 'Malaga': 'مالقة', 'Bruges': 'بروج', 'Dublin': 'دبلن', 'Quebec': 'كيبك', 'Sydney': 'سيدني', 'Denver': 'دنفر', 'Austin': 'أوستن',
           'Ghent': 'غنت', 'Bilbao': 'بلباو', 'Krakow': 'كراكوف', 'Riga': 'ريغا', 'Tallinn': 'تالين', 'Zurich': 'زيورخ', 'Hamburg': 'هامبورغ', 'Nice': 'نيس', 'Marseille': 'مرسيليا', 'Valencia': 'بلنسية',
           'Cordoba': 'قرطبة', 'Granada': 'غرناطة', 'Venice': 'البندقية', 'Verona': 'فيرونا', 'Florence': 'فلورنسا', 'Salzburg': 'سالزبورغ', 'Monaco': 'موناكو', 'Malta': 'مالطا', 'Palermo': 'باليرمو', 'Lille': 'ليل'}
GENERIC = {'office', 'office_tower', 'apartment', 'apartment_tower', 'mixed', 'warehouse', 'factory', 'parking'}
UNIQUE_EN = {'hospital': 'City Hospital', 'city_hall': 'City Hall', 'police_hq': 'Police Headquarters', 'central_station': 'Central Station', 'port': 'Docklands Port', 'stadium': 'Hyde Park Stadium', 'university': 'City University', 'fish_market': 'Marina Fish Market'}
UNIQUE_AR = {'hospital': 'مستشفى المدينة', 'city_hall': 'دار المدينة', 'police_hq': 'مقر الشرطة المركزي', 'central_station': 'المحطة المركزية', 'port': 'ميناء دوكلاندز', 'stadium': 'ملعب هايد بارك', 'university': 'جامعة المدينة', 'fish_market': 'سوق السمك - مارينا'}
DIST_AR = {'manhattan': 'مانهاتن', 'midtown': 'ميدتاون', 'soho': 'سوهو', 'brooklyn': 'بروكلين', 'montmartre': 'مونمارتر', 'mayfair': 'مايفير', 'chelsea': 'تشيلسي', 'marina': 'مارينا', 'docklands': 'دوكلاندز', 'hyde_park': 'هايد بارك'}
cnt = Counter(); ci = 0
out = []; tcount = Counter()
real.sort(key=lambda r: (r['district'], -r['c'][1], r['c'][0]))
for r in real:
    t = r['type']; tcount[t] += 1; ar, tier, inter = TYPE[t]
    if t in UNIQUE_EN: en, nar = UNIQUE_EN[t], UNIQUE_AR[t]
    elif t in GENERIC or t in ('police', 'fire_station', 'school', 'atm', 'taxi', 'bus_terminal'):
        cnt[(t, r['district'])] += 1; n = cnt[(t, r['district'])]
        en = f"{t.replace('_', ' ').title()} {BY_ID[r['district']]['name']} {n}"; nar = f"{ar} {DIST_AR[r['district']]} {n}"
    else:
        c = CITY[ci % len(CITY)]; ci += 1; en = f"{t.replace('_', ' ').title()} {c}"; nar = f'{ar} {CITY_AR[c]}'
    if t == 'hospital': inter = 'done'
    out.append(r | {'type': t, 'name': en, 'name_ar': nar, 'tier': tier, 'interior': inter})
# interiors first: the instance of each enterable type nearest to spawn gets 'yes' (template), the others reuse it -> 'template'
first = {}
for r in out:
    if r['interior'] == 'yes':
        dd = math.hypot(*r['c']); t = r['type']
        if t not in first or dd < first[t][0]: first[t] = (dd, r)
for r in out:
    if r['interior'] == 'yes' and first[r['type']][1] is not r: r['interior'] = 'template'   # shares the type's interior template (later)
bj = []
for i, r in enumerate(out):
    bj.append({'id': f'b{i:05d}', 'district': r['district'], 'type': r['type'], 'name': r['name'], 'name_ar': r['name_ar'], 'source': r['src'], 'action': r['origin'],
               'footprint': r['poly'], 'icon_pos': [round(r['c'][0], 1), round(r['c'][1], 1)], 'area_m2': r['area'], 'floors': r['floors'], 'height_m': r['h'],
               'frontage': r['front'], 'tier': r['tier'], 'interior': r['interior']})
json.dump({'note': 'Godot world coords [x, z] (y up is terrain). footprint = convex hull (builder may refine). tier 1 always on map, 2 from mid zoom, 3 only zoomed in.',
           'types': {k: {'ar': v[0], 'tier': v[1], 'interior_policy': v[2]} for k, v in TYPE.items()}, 'buildings': bj, 'areas': areas},
          open(D + 'buildings.json', 'w'), ensure_ascii=False)
json.dump({'note': 'PLATEAU buildings to delete. src = <mesh tile>:<OBJ material id> in /home/claude/plateau/obj/LOD2 (one material block = one building).', 'count': len(deleted),
           'by_reason': Counter(d['reason'] for d in deleted), 'buildings': deleted}, open(D + 'buildings_deleted.json', 'w'))
# roads.json
rj = [{k: r[k] for k in ('id', 'cls', 'district', 'oneway', 'link', 'bridge', 'width', 'width_target', 'lanes', 'sidewalk', 'parking', 'median', 'speed_kmh', 'narrow', 'gap_p20', 'from', 'to', 'internal', 'osm_way', 'pts')} for r in roads]
json.dump({'attribution': 'Road geometry derived from OpenStreetMap data, (c) OpenStreetMap contributors, ODbL 1.0 (https://www.openstreetmap.org/copyright)',
           'coords': 'Godot world [x, z] metres; y = terrain height (DEM ~7-36 m), sample it when building',
           'classes': SPEC, 'roads': rj,
           'junctions': [{k: j[k] for k in j if k != 'nodes'} for j in junctions]}, open(D + 'roads.json', 'w'))
print('buildings', len(bj), 'by origin', Counter(b['action'] for b in bj))
print('types', sorted(tcount.items(), key=lambda a: -a[1]))
print('by district', Counter(b['district'] for b in bj))
print('interior', Counter(b['interior'] for b in bj))
np.save(D + 'osm/keepmask.npy', np.packbits(KEEPM)); np.save(D + 'osm/water_mask.npy', np.packbits(WAT))
