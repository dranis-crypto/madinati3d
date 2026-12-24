# Stage 7 (owner correction): keep a large share of PLATEAU buildings for variety (decor or functional), mix with new ones.
# in: osm/buildings_prerebal.json + osm/buildings_deleted_prerebal.json  out: buildings.json, buildings_deleted.json
import sys, json, math, random; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from districts import district_of
from collections import Counter, defaultdict
from PIL import Image, ImageDraw
random.seed(5)
BJ = json.load(open(D + 'osm/buildings_prerebal.json')); DEL = json.load(open(D + 'osm/buildings_deleted_prerebal.json'))
P = {b['src']: b for b in load_bldg()}
B = BJ['buildings']; areas = BJ['areas']
W_, H_ = GX1 - GX0, GZ1 - GZ0
def poly_g(src): return [[round(x, 1), round(-y, 1)] for x, y in P[src]['poly']]
def rec_from_plateau(src, reason):
    b = P[src]; poly = poly_g(src); cx = sum(p[0] for p in poly) / len(poly); cz = sum(p[1] for p in poly) / len(poly); h = b['zmax'] - b['zmin']
    return {'id': None, 'district': district_of(cx, cz), 'type': 'decor', 'name': '', 'name_ar': 'مبنى', 'source': 'plateau:' + src, 'action': 'keep', 'footprint': poly,
            'icon_pos': [round(cx, 1), round(cz, 1)], 'area_m2': b['hull'], 'floors': max(1, int(round(h / 3.6))), 'height_m': round(h, 1), 'frontage': 'street', 'tier': 0,
            'interior': 'no', 'restored_from': reason, 'upgrade': 'facade pass (see CITY_PLAN 2.6)'}
# 1) the 716 "replaced by low-rise" plots: keep the real PLATEAU building; the low-rise home moves to a free garden lot
moved = []; restored = []
for b in B:
    if b['action'] == 'replace':
        src = b['source'][8:]; moved.append(b['district']); nb = rec_from_plateau(src, 'replaced_by_lowrise'); nb['id'] = b['id']; restored.append((b, nb))
for old, nb in restored: B[B.index(old)] = nb
# 2) programme-reduction and removed offices: restore as decor, drop the garden/plaza drawn on their footprint
gone_area_ids = set()
for d in DEL['buildings']:
    if d['reason'] in ('programme_reduction', 'office_removed') and d['src'] in P:
        B.append(rec_from_plateau(d['src'], d['reason']))
# areas made from those footprints: ids 'g_<bid>' (programme) / 'o_<bid>' (offices) -> identify by centre match
cent = {(round(b['icon_pos'][0]), round(b['icon_pos'][1])) for b in B if b.get('restored_from') in ('programme_reduction', 'office_removed')}
def acent(a): return (round(sum(p[0] for p in a['poly']) / len(a['poly'])), round(sum(p[1] for p in a['poly']) / len(a['poly'])))
# 3) small but solid PLATEAU buildings (not slivers): width >= 7.5 m, footprint >= 90 m2, >= 6 m tall, where they don't collide with what is there now
img = Image.new('L', (W_, H_), 0); dd = ImageDraw.Draw(img)
for b in B: dd.polygon([(x - GX0, z - GZ0) for x, z in b['footprint']], fill=1)
OCC = np.array(img, bool)
small_ok = 0
keepdel = []
for d in DEL['buildings']:
    src = d['src']
    if d['reason'] in ('programme_reduction', 'office_removed', 'replaced_by_lowrise'): continue
    if d['reason'] == 'small_replaced_by_infill' and src in P:
        b = P[src]
        if min(b['w'], b['d']) >= 7.5 and b['hull'] >= 90 and (b['zmax'] - b['zmin']) >= 6:
            poly = poly_g(src); m = Image.new('L', (W_, H_), 0)
            xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
            x0, x1, z0, z1 = int(min(xs)) - GX0, int(max(xs)) + 1 - GX0, int(min(zs)) - GZ0, int(max(zs)) + 1 - GZ0
            sub = Image.new('L', (x1 - x0 + 1, z1 - z0 + 1), 0); ImageDraw.Draw(sub).polygon([(x - GX0 - x0, z - GZ0 - z0) for x, z in poly], fill=1)
            mk = np.array(sub, bool); occ = OCC[z0:z0 + mk.shape[0], x0:x0 + mk.shape[1]]
            if occ.shape == mk.shape and (occ & mk).sum() <= 0.15 * mk.sum():
                B.append(rec_from_plateau(src, 'small_kept')); OCC[z0:z0 + mk.shape[0], x0:x0 + mk.shape[1]] |= mk; small_ok += 1; continue
    keepdel.append(d)
restored_srcs = {b['source'][8:] for b in B if b.get('restored_from')}
DEL['buildings'] = [d for d in keepdel if d['src'] not in restored_srcs]
# drop gardens / plazas / parks lying on restored buildings (centre inside a restored footprint)
from matplotlib.path import Path
rest_paths = [Path(b['footprint']) for b in B if b.get('restored_from')]
import numpy as _np
rest_c = _np.array([b['icon_pos'] for b in B if b.get('restored_from')])
from scipy.spatial import cKDTree
rt = cKDTree(rest_c)
new_areas = []; garden_pool = defaultdict(list)
for a in areas:
    if a['type'] in ('garden', 'plaza', 'park'):
        c = acent(a); idx = rt.query_ball_point(c, 40)
        if any(rest_paths[i].contains_point(c) for i in idx): continue
        if a['id'].startswith('g_') and a['type'] == 'garden' and 'former PLATEAU' not in a.get('name', ''): garden_pool[a['district']].append(a)
    new_areas.append(a)
# 4a) real low PLATEAU buildings (<= 15 m, 2-4 floors) in housing districts become low-rise homes (kept + facade upgrade)
HOUSING = ('montmartre', 'brooklyn', 'soho', 'mayfair', 'chelsea', 'marina', 'docklands', 'midtown')
conv_low = 0
for b in B:
    if b.get('restored_from') and b['type'] == 'decor' and b['height_m'] <= 15 and b['district'] in HOUSING:
        b.update(type='lowrise', name_ar='عمارة صغيرة', interior='shared_home', floors=max(2, min(4, b['floors']))); conv_low += 1
homes_now = sum(1 for b in B if b['type'] in ('lowrise', 'villa', 'mansion'))
need = max(0, 1300 - homes_now); budget = min(need, sum(len(v) for v in garden_pool.values()) // 2)     # keep at least half of the gardens
print('PLATEAU low buildings turned into homes', conv_low, 'homes now', homes_now, 'rebuild on gardens', budget)
# 4b) the remaining homes: new low-rise on free garden lots (former new lots), same district first
used = set(); placed = 0
for dname in moved[:budget]:
    pool = [a for a in garden_pool.get(dname, []) if a['id'] not in used] or [a for k, v in garden_pool.items() for a in v if a['id'] not in used]
    if not pool: break
    a = max(pool, key=lambda a: len(a['poly'])); used.add(a['id'])
    c = acent(a); fl = random.choice([2, 3, 3, 4])
    B.append({'id': None, 'district': a['district'], 'type': 'lowrise', 'name': '', 'name_ar': 'عمارة صغيرة', 'source': 'new:lot', 'action': 'new', 'footprint': a['poly'],
              'icon_pos': [float(c[0]), float(c[1])], 'area_m2': 0, 'floors': fl, 'height_m': round(fl * 3.4, 1), 'frontage': 'street', 'tier': 0, 'interior': 'shared_home'})
    placed += 1
print('areas before used-filter', len(new_areas), 'pool', sum(len(v) for v in garden_pool.values()), 'used', len(used))
new_areas = [a for a in new_areas if a['id'] not in used]
# decor: some restored buildings take a light function? keep them decor (no icon) except their ground floor may host shops later
T = BJ['types']; T['decor'] = {'ar': 'مبنى (ديكور، بواجهة محسّنة)', 'tier': 0, 'interior_policy': 'no'}
for i, b in enumerate(sorted(B, key=lambda b: (b['district'], b['icon_pos'][1], b['icon_pos'][0]))): pass
for i, b in enumerate(B):
    if b['id'] is None or b['type'] in ('decor', 'lowrise'):
        b['id'] = b['id'] or f'r{i:05d}'
    if b['type'] == 'decor' and not b['name']: b['name'] = f"Building {b['district'].title()} {i}"
    if b['type'] == 'lowrise' and not b['name']: b['name'] = f"Lowrise {b['district'].title()} {i}"; b['name_ar'] = 'عمارة صغيرة'
ids = Counter(b['id'] for b in B)
for b in B:
    if ids[b['id']] > 1: b['id'] = b['id'] + 'x'
BJ['buildings'] = B; BJ['areas'] = new_areas
DEL['count'] = len(DEL['buildings']); DEL['by_reason'] = Counter(d['reason'] for d in DEL['buildings'])
json.dump(BJ, open(D + 'buildings.json', 'w'), ensure_ascii=False); json.dump(DEL, open(D + 'buildings_deleted.json', 'w'))
A = Counter(b['action'] for b in B); TC = Counter(b['type'] for b in B)
print('restored replace', len(restored), 'small kept', small_ok, 'lowrise rebuilt', placed, 'of', len(moved))
print('TOTAL', len(B), 'PLATEAU kept', A['keep'], 'new', A['new'], 'existing', A['existing'], '| deleted', DEL['count'], dict(DEL['by_reason']))
print('homes', TC['lowrise'] + TC['villa'] + TC['mansion'], 'decor', TC['decor'], '| areas', Counter(a['type'] for a in new_areas))
