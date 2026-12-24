# Stage 4 (owner's building programme revision): fewer, purposeful buildings.
# in: osm/buildings_hw.json + osm/buildings_deleted_hw.json  out: buildings.json, buildings_deleted.json
import sys, json, math, random; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from districts import BY_ID
from collections import Counter, defaultdict
from matplotlib.path import Path
from scipy.spatial import cKDTree
random.seed(11)
BJ = json.load(open(D + 'osm/buildings_hw.json')); DEL = json.load(open(D + 'osm/buildings_deleted_hw.json'))
B = BJ['buildings']; W_, H_ = GX1 - GX0, GZ1 - GZ0
WAT = np.unpackbits(np.load(D + 'osm/water_mask.npy'))[:H_ * W_].reshape(H_, W_).astype(bool)
wz, wx = np.nonzero(WAT[::8, ::8]); wtree = cKDTree(np.c_[wx * 8 + GX0, wz * 8 + GZ0])
park = Path(BY_ID['hyde_park']['poly']); ppts = np.array([(x, z) for x in range(GX0, GX1, 25) for z in range(GZ0, GZ1, 25) if park.contains_point((x, z))]); ptree = cKDTree(ppts)
def dwater(b): return wtree.query(b['icon_pos'])[0]
def dpark(b): return ptree.query(b['icon_pos'])[0]
def dist(a, b): return math.hypot(a['icon_pos'][0] - b['icon_pos'][0], a['icon_pos'][1] - b['icon_pos'][1])
FR = {'none': 0, 'pedestrian': 1, 'local': 2, 'street': 3, 'avenue': 4, 'boulevard': 5}
final = {}          # id -> type
def take(b, t): final[b['id']] = t
free = lambda b: b['id'] not in final
# ---- 1. unique / fixed services (keep existing picks where they exist)
KEEP_ONE = {'hospital': None, 'city_hall': None, 'police_hq': None, 'central_station': None, 'bus_terminal': None, 'port': None, 'stadium': None, 'fish_market': None}
for b in B:
    if b['type'] in KEEP_ONE: take(b, b['type'])
def pick(t, n, pred, score, spacing=0):
    got = [x for x in B if final.get(x['id']) == t]
    for _ in range(n - len(got)):
        c = [b for b in B if free(b) and pred(b) and all(dist(b, g) >= spacing for g in got)]
        if not c: print('!! no candidate for', t); break
        bb = max(c, key=score); take(bb, t); got.append(bb)
    return got
old = lambda typ: (lambda b: b['type'] == typ)
pick('fire_station', 1, lambda b: b['type'] == 'fire_station' and b['district'] == 'midtown', lambda b: b['area_m2'])
pick('post_office', 1, old('post_office'), lambda b: -math.hypot(*b['icon_pos']))                 # nearest the centre: mail / parcel delivery job
pick('bank', 1, lambda b: b['type'] == 'bank' and b['district'] == 'manhattan', lambda b: b['area_m2'])
pick('parking_garage', 1, lambda b: b['type'] == 'parking_garage', lambda b: -math.hypot(*b['icon_pos']))
pick('mechanic', 1, old('mechanic'), lambda b: -dist(b, {'icon_pos': (1100, 0)}))                   # job: Docklands, near the cloverleaf
pick('car_dealer', 2, old('car_dealer'), lambda b: b['area_m2'], spacing=200)
pick('taxi', 1, lambda b: b['type'] == 'taxi' and b['district'] == 'midtown', lambda b: 1)
pick('truck_depot', 1, old('truck_depot'), lambda b: b['area_m2'])
pick('gym', 1, lambda b: b['type'] == 'gym' and b['district'] in ('midtown', 'manhattan', 'soho'), lambda b: -math.hypot(*b['icon_pos']))
pick('cinema', 1, lambda b: b['type'] == 'cinema' and b['district'] == 'mayfair', lambda b: b['area_m2'])
for t, n in (('warehouse', 3), ('factory', 2)):                                                      # 5 job sites in total
    pick(t, n, lambda b, t=t: b['type'] == t and b['district'] == 'docklands', lambda b: b['area_m2'] + 400 * FR[b['frontage']], spacing=250)
# keep as they are: mosques, schools, fuel, parking lots, barbers, real estate
for b in B:
    if free(b) and b['type'] in ('mosque', 'school', 'fuel', 'parking', 'barber', 'real_estate'): take(b, b['type'])
# ATMs: spread, max 2 per district
atm_n = Counter()
for b in sorted([b for b in B if b['type'] == 'atm'], key=lambda b: b['id']):
    if free(b) and atm_n[b['district']] < 2: take(b, 'atm'); atm_n[b['district']] += 1
# ---- 2. generic shops (متجر) and clothes shops (متجر ملابس), spread over the commercial districts
SHOP_Q = {'soho': 4, 'mayfair': 4, 'midtown': 2, 'montmartre': 2, 'brooklyn': 2, 'chelsea': 1, 'marina': 1, 'docklands': 1, 'manhattan': 1}
CLO_Q = {'soho': 3, 'mayfair': 3, 'midtown': 1}
SHOPLIKE = {'supermarket', 'convenience', 'electronics', 'bakery', 'cafe', 'restaurant', 'fastfood', 'mall', 'mixed'}
for d, n in SHOP_Q.items():
    pick('shop', sum(SHOP_Q[k] for k in SHOP_Q if list(SHOP_Q).index(k) <= list(SHOP_Q).index(d)), lambda b, d=d: b['district'] == d and b['type'] in SHOPLIKE and 80 <= b['area_m2'] <= 3000,
         lambda b: FR[b['frontage']] * 10 + (8 if b['type'] in ('supermarket', 'convenience') else 0) + random.random(), spacing=220)
for d, n in CLO_Q.items():
    pick('clothes', sum(CLO_Q[k] for k in CLO_Q if list(CLO_Q).index(k) <= list(CLO_Q).index(d)), lambda b, d=d: b['district'] == d and b['type'] in ('clothes', 'shoes', 'jewelry', 'mixed', 'mall') and 100 <= b['area_m2'] <= 3000,
         lambda b: FR[b['frontage']] * 10 + (8 if b['type'] in ('clothes', 'shoes', 'jewelry') else 0) + random.random(), spacing=180)
# ---- 3. offices: keep the PLATEAU skyline in the business districts, reduced
OFF_W = {'manhattan': 3.0, 'midtown': 2.6, 'soho': 1.6, 'mayfair': 1.5, 'chelsea': 1.3, 'docklands': 0.6, 'montmartre': 0.4, 'marina': 0.3, 'brooklyn': 0.2}
OFFICE_TARGET = 600
cand = sorted([b for b in B if free(b) and b['action'] == 'keep' and b['district'] in OFF_W and b['height_m'] >= 18], key=lambda b: -OFF_W[b['district']] * b['height_m'] * (1 + FR[b['frontage']] / 10))
for b in cand[:OFFICE_TARGET]: take(b, 'office_tower' if b['floors'] >= 18 else 'office')
# ---- 4. residential: 60 mansions (قصور) + ~380 villas (فيلات) + ~860 low-rise (2-4 floors)
newl = [b for b in B if free(b) and b['action'] == 'new' and b['district'] != 'hyde_park']
nt = cKDTree([b['icon_pos'] for b in newl]); used = set(); mansions = []
mscore = sorted(newl, key=lambda b: min(dpark(b), dwater(b) * 1.3))
for b in mscore:
    if len(mansions) >= 60: break
    if b['id'] in used or b['district'] not in ('chelsea', 'marina', 'brooklyn', 'manhattan'): continue
    grp = [b] + [newl[i] for i in nt.query_ball_point(b['icon_pos'], 45) if newl[i]['id'] not in used and newl[i]['id'] != b['id'] and newl[i]['district'] == b['district']][:2]
    if sum(g['area_m2'] for g in grp) < 1800: continue
    for g in grp: used.add(g['id'])
    mansions.append(grp)
VILLA_D = {'chelsea': 140, 'brooklyn': 150, 'marina': 60, 'docklands': 20, 'manhattan': 20}
villas = []
for d, n in VILLA_D.items():
    c = sorted([b for b in newl if b['id'] not in used and b['district'] == d and 350 <= b['area_m2'] <= 2200], key=lambda b: min(dpark(b), dwater(b)))
    for b in c[:n]: used.add(b['id']); villas.append(b)
LOW_Q = {'montmartre': 280, 'brooklyn': 280, 'mayfair': 120, 'soho': 80, 'marina': 50, 'chelsea': 78, 'docklands': 30, 'midtown': 20}
low = []
for d, n in LOW_Q.items():
    c = [b for b in B if free(b) and b['id'] not in used and b['district'] == d and b['area_m2'] >= 150]
    c.sort(key=lambda b: (b['action'] != 'keep', -FR[b['frontage']], -b['area_m2']))   # street frontage first; PLATEAU plots are re-built as low-rise
    for b in c[:n]: used.add(b['id']); low.append(b)
print('mansions', len(mansions), 'villas', len(villas), 'lowrise', len(low))
# ---- 5. build the output
def minrect(poly):
    P = np.array(poly, float); best = None
    for i in range(len(P)):
        e = P[(i + 1) % len(P)] - P[i]; L = np.linalg.norm(e)
        if L < 1e-6: continue
        u = e / L; v = np.array([-u[1], u[0]]); a = P @ u; c = P @ v
        ar = np.ptp(a) * np.ptp(c)
        if best is None or ar < best[0]: best = (ar, u, v, (a.min() + a.max()) / 2, (c.min() + c.max()) / 2, np.ptp(a), np.ptp(c))
    return best
def house(poly, w, d):
    _, u, v, ca, cc, la, lc = minrect(poly); w = min(w, la * 0.7); d = min(d, lc * 0.7); c = u * ca + v * cc
    return [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in (c - u * w / 2 - v * d / 2, c + u * w / 2 - v * d / 2, c + u * w / 2 + v * d / 2, c - u * w / 2 + v * d / 2)]
TYPES = {   # final type table: arabic, tier, interior
 'hospital': ('مستشفى', 1, 'done'), 'police_hq': ('مقر الشرطة', 1, 'yes'), 'city_hall': ('دار المدينة', 1, 'yes'), 'fire_station': ('مركز الحماية المدنية', 1, 'later'),
 'post_office': ('مكتب البريد (وظيفة: توصيل الطرود)', 1, 'yes'), 'bank': ('البنك', 1, 'yes'), 'atm': ('صراف آلي', 2, 'no'),
 'shop': ('متجر', 1, 'yes'), 'clothes': ('متجر ملابس (وأحذية ومجوهرات)', 1, 'yes'), 'fuel': ('محطة وقود', 1, 'yes'),
 'parking': ('موقف سيارات', 2, 'no'), 'parking_garage': ('حظيرة سيارات متعددة الطوابق', 2, 'no'), 'mechanic': ('ميكانيك (وظيفة)', 1, 'yes'), 'car_dealer': ('معرض سيارات', 1, 'yes'),
 'taxi': ('شركة سيارات الأجرة (وظيفة)', 1, 'later'), 'truck_depot': ('مستودع الشاحنات (وظيفة)', 1, 'later'), 'warehouse': ('مستودع (وظيفة)', 2, 'later'), 'factory': ('مصنع (وظيفة)', 2, 'later'),
 'gym': ('قاعة رياضة', 2, 'later'), 'cinema': ('سينما', 2, 'later'), 'central_station': ('المحطة المركزية', 1, 'later'), 'bus_terminal': ('محطة الحافلات', 2, 'no'),
 'port': ('الميناء', 1, 'no'), 'stadium': ('الملعب', 1, 'no'), 'fish_market': ('سوق السمك', 2, 'later'), 'mosque': ('مسجد', 2, 'later'), 'school': ('مدرسة', 2, 'later'),
 'barber': ('حلاق', 3, 'later'), 'real_estate': ('وكالة عقارية', 3, 'later'),
 'office': ('مكاتب', 3, 'no'), 'office_tower': ('برج مكاتب', 3, 'no'),
 'mansion': ('قصر بحديقة وسور', 3, 'shared_home'), 'villa': ('فيلا', 3, 'shared_home'), 'lowrise': ('عمارة صغيرة (2-4 طوابق)', 3, 'shared_home'),
}
out = []; byid = {b['id']: b for b in B}
for b in B:
    t = final.get(b['id'])
    if t: out.append(dict(b, type=t))
for grp in mansions:
    pts = np.array([p for g in grp for p in g['footprint']])
    from scipy.spatial import ConvexHull
    hull = pts[ConvexHull(pts).vertices]; plot = [[round(float(a), 1), round(float(c), 1)] for a, c in hull]
    m = dict(grp[0]); m.update(type='mansion', footprint=house(plot, 34, 22), plot=plot, floors=2, height_m=9.0, area_m2=round(sum(g['area_m2'] for g in grp), 1),
                               merged_from=[g['id'] for g in grp], walls=True, icon_pos=[round(float(hull[:, 0].mean()), 1), round(float(hull[:, 1].mean()), 1)])
    out.append(m)
for b in villas:
    v = dict(b); v.update(type='villa', plot=b['footprint'], footprint=house(b['footprint'], 15, 12), floors=2, height_m=7.5, walls=True); out.append(v)
for b in low:
    l = dict(b); fl = int(np.clip(round(b['height_m'] / 3.5), 2, 4)) if b['action'] != 'keep' else random.choice([2, 3, 3, 4])
    l.update(type='lowrise', floors=fl, height_m=round(fl * 3.4, 1))
    if b['action'] == 'keep': l.update(action='replace', note='PLATEAU building replaced by a new 2-4 floor building on the same plot')
    out.append(l)
kept_ids = {b['id'] for b in out} | {g for grp in mansions for g in [x['id'] for x in grp]}
removed_plateau = [b for b in B if b['id'] not in kept_ids and b['action'] == 'keep']
removed_new = [b for b in B if b['id'] not in kept_ids and b['action'] == 'new']
replaced = [b for b in low if b['action'] == 'keep']
for b in removed_plateau + replaced:
    DEL['buildings'].append({'src': b['source'][8:], 'tile': b['source'][8:].split(':')[0][-2:], 'reason': 'programme_reduction' if b in removed_plateau else 'replaced_by_lowrise', 'center': b['icon_pos']})
DEL['count'] = len(DEL['buildings']); DEL['by_reason'] = Counter(d['reason'] for d in DEL['buildings'])
areas = BJ['areas']
for b in removed_new: areas.append({'id': 'g_' + b['id'], 'type': 'garden', 'district': b['district'], 'poly': b['footprint'], 'name': 'garden / open space'})
for b in removed_plateau: areas.append({'id': 'g_' + b['id'], 'type': 'garden', 'district': b['district'], 'poly': b['footprint'], 'name': 'garden / open space (former PLATEAU building)'})
# names + interiors
CITY = ['Lyon', 'Vienna', 'Oslo', 'Porto', 'Kyoto', 'Seville', 'Geneva', 'Toronto', 'Lisbon', 'Prague', 'Bergen', 'Napoli', 'Milano', 'Malaga', 'Bruges', 'Dublin', 'Quebec', 'Sydney', 'Denver', 'Austin', 'Ghent', 'Bilbao', 'Krakow', 'Riga']
CAR = {'Lyon': 'ليون', 'Vienna': 'فيينا', 'Oslo': 'أوسلو', 'Porto': 'بورتو', 'Kyoto': 'كيوتو', 'Seville': 'إشبيلية', 'Geneva': 'جنيف', 'Toronto': 'تورونتو', 'Lisbon': 'لشبونة', 'Prague': 'براغ', 'Bergen': 'بيرغن', 'Napoli': 'نابولي',
       'Milano': 'ميلانو', 'Malaga': 'مالقة', 'Bruges': 'بروج', 'Dublin': 'دبلن', 'Quebec': 'كيبك', 'Sydney': 'سيدني', 'Denver': 'دنفر', 'Austin': 'أوستن', 'Ghent': 'غنت', 'Bilbao': 'بلباو', 'Krakow': 'كراكوف', 'Riga': 'ريغا'}
DAR = {'manhattan': 'مانهاتن', 'midtown': 'ميدتاون', 'soho': 'سوهو', 'brooklyn': 'بروكلين', 'montmartre': 'مونمارتر', 'mayfair': 'مايفير', 'chelsea': 'تشيلسي', 'marina': 'مارينا', 'docklands': 'دوكلاندز', 'hyde_park': 'هايد بارك'}
UNIQ = {'hospital': ('City Hospital', 'مستشفى المدينة'), 'city_hall': ('City Hall', 'دار المدينة'), 'police_hq': ('Police Headquarters', 'مقر الشرطة'), 'central_station': ('Central Station', 'المحطة المركزية'),
        'port': ('Docklands Port', 'ميناء دوكلاندز'), 'stadium': ('Hyde Park Stadium', 'ملعب هايد بارك'), 'fish_market': ('Marina Fish Market', 'سوق السمك - مارينا'), 'bank': ('City Bank', 'بنك المدينة'),
        'post_office': ('City Post', 'بريد المدينة'), 'fire_station': ('Fire & Rescue', 'مركز الحماية المدنية'), 'bus_terminal': ('Bus Terminal', 'محطة الحافلات'), 'taxi': ('City Taxi', 'سيارات أجرة المدينة'),
        'truck_depot': ('Docklands Truck Depot', 'مستودع شاحنات دوكلاندز'), 'gym': ('City Gym', 'قاعة رياضة المدينة'), 'cinema': ('Mayfair Cinema', 'سينما مايفير'), 'parking_garage': ('Central Parking Garage', 'حظيرة السيارات المركزية'),
        'mechanic': ('Docklands Garage', 'ميكانيك دوكلاندز')}
cnt = Counter(); ci = 0; final_list = []
out.sort(key=lambda b: (b['district'], b['type'], b['icon_pos'][1], b['icon_pos'][0]))
for i, b in enumerate(out):
    t = b['type']; ar, tier, inter = TYPES[t]
    if t in UNIQ: en, nar = UNIQ[t]
    elif t in ('shop', 'clothes', 'car_dealer', 'fuel'):
        c = CITY[ci % len(CITY)]; ci += 1; base = {'shop': ('Shop', 'متجر'), 'clothes': ('Fashion', 'ملابس'), 'car_dealer': ('Motors', 'معرض سيارات'), 'fuel': ('Fuel', 'محطة وقود')}[t]
        en, nar = f'{base[0]} {c}', f'{base[1]} {CAR[c]}'
    else:
        cnt[(t, b['district'])] += 1; n = cnt[(t, b['district'])]
        en = f"{t.replace('_', ' ').title()} {BY_ID[b['district']]['name']} {n}"; nar = f"{ar.split(' (')[0]} {DAR[b['district']]} {n}"
    rec = {'id': f'b{i:05d}', 'district': b['district'], 'type': t, 'name': en, 'name_ar': nar, 'source': b['source'], 'action': b['action'], 'footprint': b['footprint'],
           'icon_pos': b['icon_pos'], 'area_m2': b['area_m2'], 'floors': b['floors'], 'height_m': b['height_m'], 'frontage': b['frontage'], 'tier': tier, 'interior': inter}
    for k in ('plot', 'walls', 'merged_from', 'note'):
        if k in b: rec[k] = b[k]
    final_list.append(rec)
first = {}
for r in final_list:
    if r['interior'] == 'yes':
        d0 = math.hypot(*r['icon_pos'])
        if r['type'] not in first or d0 < first[r['type']][0]: first[r['type']] = (d0, r)
for r in final_list:
    if r['interior'] == 'yes' and first[r['type']][1] is not r: r['interior'] = 'template'
BJ['buildings'] = final_list; BJ['areas'] = areas
BJ['types'] = {k: {'ar': v[0], 'tier': v[1], 'interior_policy': v[2]} for k, v in TYPES.items()}
BJ['note'] = ('Godot world coords [x, z]. footprint = building outline (villas/mansions: house rectangle; plot = walled garden plot). '
              'tier 1 always on map, 2 from mid zoom / minimap, 3 only zoomed in. interior: done/yes(first build)/template(re-uses the type template)/later/shared_home/no')
json.dump(BJ, open(D + 'buildings.json', 'w'), ensure_ascii=False)
json.dump(DEL, open(D + 'buildings_deleted.json', 'w'))
tc = Counter(r['type'] for r in final_list)
print('TOTAL', len(final_list)); print(sorted(tc.items(), key=lambda a: -a[1]))
print('by district', Counter(r['district'] for r in final_list))
print('residential', tc['mansion'] + tc['villa'] + tc['lowrise'], 'offices', tc['office'] + tc['office_tower'])
print('deleted', DEL['count'], DEL['by_reason']); print('gardens', sum(1 for a in areas if a['type'] == 'garden'))
print('interior', Counter(r['interior'] for r in final_list)); print('action', Counter(r['action'] for r in final_list))
print('shops', [(r['district']) for r in final_list if r['type'] == 'shop'])
