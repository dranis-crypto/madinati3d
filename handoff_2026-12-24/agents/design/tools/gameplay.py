# Stage 6: offices removed (gardens/plazas), factions + jobs + job offices, side-job outer zone (new terrain east), legend categories.
# in: osm/*_pregame.json  out: buildings.json, roads.json, buildings_deleted.json
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from collections import Counter
BJ = json.load(open(D + 'osm/buildings_pregame.json')); R = json.load(open(D + 'osm/roads_pregame.json')); DEL = json.load(open(D + 'osm/buildings_deleted_pregame.json'))
B = BJ['buildings']; areas = BJ['areas']
# ---------- 1. offices -> gardens / plazas / small parks; keep 8 tallest Manhattan towers as skyline decor (no icon, not in legend)
offices = [b for b in B if b['type'] in ('office', 'office_tower')]
sky = sorted([b for b in offices if b['district'] == 'manhattan'], key=lambda b: -b['height_m'])[:8]
skyid = {b['id'] for b in sky}
kept = []; conv = Counter()
for b in B:
    if b['type'] in ('office', 'office_tower') and b['id'] not in skyid:
        kind = 'plaza' if b['frontage'] in ('boulevard', 'avenue') and b['area_m2'] < 2500 else ('park' if b['area_m2'] >= 2500 else 'garden')
        conv[kind] += 1
        areas.append({'id': 'o_' + b['id'], 'type': kind, 'district': b['district'], 'poly': b['footprint'],
                      'name': {'plaza': 'tree-lined plaza', 'park': 'small park', 'garden': 'garden'}[kind], 'note': 'former office building (removed): trees, benches, lawn'})
        if b['source'].startswith('plateau:') and b['action'] in ('keep', 'replace'):
            DEL['buildings'].append({'src': b['source'][8:], 'tile': b['source'][8:].split(':')[0][-2:], 'reason': 'office_removed', 'center': b['icon_pos']})
        continue
    if b['id'] in skyid: b = dict(b, type='skyline_tower', tier=0, interior='no', name=b['name'].replace('Office Tower', 'Skyline Tower'), name_ar='برج (ديكور)')
    kept.append(b)
B = kept
print('offices removed', len(offices) - len(sky), dict(conv), 'skyline towers kept', len(sky))
# ---------- 2. side-job outer zone: NEW TERRAIN east of the current ground (x 1690..2825 = new tiles g03/g13/g23), plus fishing on existing water
CX0, CX1 = 1690, 2825
def rect(x0, z0, x1, z1): return [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]
def bld(id_, t, name, name_ar, x, z, w, d, district, floors=1, job=None):
    r = {'id': id_, 'district': district, 'type': t, 'name': name, 'name_ar': name_ar, 'source': 'new:countryside' if x > CX0 else 'new:design', 'action': 'new',
         'footprint': rect(x - w / 2, z - d / 2, x + w / 2, z + d / 2), 'icon_pos': [x, z], 'area_m2': w * d, 'floors': floors, 'height_m': floors * 4.0,
         'frontage': 'street', 'tier': 1, 'interior': 'later'}
    if job: r['job_office'] = job
    return r
def lic(job_id, ar, pos, kind): return {'job_id': job_id, 'job_ar': ar, 'kind': kind, 'office_pos': pos, 'licence': 'رخصة العمل', 'flow': 'go to the office -> get the work licence -> start the job here'}
# clear the Docklands trade-yard plots and the fishing pier
YARD = (1470, -90, 1680, 140)
B = [b for b in B if not (YARD[0] < b['icon_pos'][0] < YARD[2] and YARD[1] < b['icon_pos'][1] < YARD[3]) and not (1225 < b['icon_pos'][0] < 1290 and 1110 < b['icon_pos'][1] < 1190) and not (1335 < b['icon_pos'][0] < 1435 and 870 < b['icon_pos'][1] < 940)]
new = [
 bld('s_farm', 'farm', 'Tuscany Farm Office', 'مكتب مزارع توسكانا', 2050, 360, 18, 12, 'tuscany', job=lic('farmer', 'مزارع', [2050, 352], 'side')),
 bld('s_logging', 'logging', 'Black Forest Logging Camp', 'مخيم الحطابين - الغابة السوداء', 2080, -560, 20, 12, 'black_forest', job=lic('logger', 'حطاب', [2080, -566], 'side')),
 bld('s_mine', 'mine', 'Cornwall Mine Office', 'مكتب منجم كورنوال', 2420, -300, 22, 14, 'cornwall', job=lic('miner', 'عامل منجم', [2420, -307], 'side')),
 bld('s_fishing', 'fishing', 'Docklands Fishing Pier', 'رصيف الصيد - دوكلاندز', 1255, 1150, 14, 8, 'docklands', job=lic('fisher', 'صياد', [1255, 1146], 'side')),
 bld('s_sawmill', 'sawmill', 'Docklands Sawmill (timber depot)', 'منشرة الخشب (بيع الخشب)', 1560, -50, 60, 35, 'docklands', floors=2),
 bld('s_ore', 'ore_depot', 'Docklands Ore Depot', 'مستودع المعادن (بيع الخام)', 1625, 40, 45, 35, 'docklands', floors=2),
 bld('s_warehouse3', 'warehouse', 'Docklands Warehouse (port side)', 'مستودع دوكلاندز - جهة الميناء', 1385, 905, 60, 30, 'docklands', floors=2),
 bld('s_produce', 'farm_depot', 'Docklands Produce Depot', 'مستودع المحاصيل (بيع المنتجات)', 1530, 100, 50, 30, 'docklands', floors=2),
]
B += new
fields = []
for i, x in enumerate(range(1760, 2780, 135)):
    for j, z in enumerate(range(470, 1330, 100)):
        if (x - 2050) ** 2 + (z - 360) ** 2 < 140 ** 2: continue
        fields.append({'id': f'f_{i}_{j}', 'type': 'farm_field', 'district': 'tuscany', 'poly': rect(x, z, x + 120, z + 85), 'name': ['wheat', 'olives', 'vegetables', 'sunflowers'][(i + j) % 4]})
areas += fields
areas += [
 {'id': 'z_forest', 'type': 'forest', 'district': 'black_forest', 'poly': [[1720, -1380], [2810, -1380], [2810, -640], [2300, -600], [2160, -520], [1980, -520], [1720, -640]], 'name': 'Black Forest (logging)',
  'note': 'dense conifer forest on new hills (DEM rises 10 -> 70 m); fell-able tree instances near the logging tracks'},
 {'id': 'z_mine_pit', 'type': 'mine_pit', 'district': 'cornwall', 'poly': [[2480, -420], [2760, -400], [2790, -120], [2560, -60], [2470, -200]], 'name': 'Cornwall open-pit mine',
  'note': 'terraced open pit + one tunnel mouth; ore nodes on the benches'},
 {'id': 'z_fishing', 'type': 'fishing_spot', 'district': 'docklands', 'poly': [[1080, 1080], [1222, 1080], [1205, 1265], [1050, 1265]], 'name': 'River-mouth fishing water (existing water)',
  'note': 'existing OSM water at the river mouth; boats/rods from the pier; sell at the Marina Fish Market'},
 {'id': 'z_trade_yard', 'type': 'industrial_yard', 'district': 'docklands', 'poly': rect(*YARD), 'name': 'Docklands Trade Yard', 'note': 'sawmill, ore depot, produce depot next to the E6 / Country Highway'}]
# ---------- 3. jobs, factions, job offices (office = at the job site, same icon as the job)
JOBS = []
def office_of(t, job_id, ar, kind, depots=(), resources=()):
    for b in B:
        if b['type'] == t:
            p = [round(b['icon_pos'][0], 1), round(b['icon_pos'][1], 1)]
            b['job_office'] = lic(job_id, ar, p, kind)
            JOBS.append({'job_id': job_id, 'ar': ar, 'kind': kind, 'site_building': b['id'], 'site_type': t, 'office_pos': p, 'licence': 'رخصة العمل', 'depots': list(depots), 'resource_areas': list(resources)})
FACTIONS = [('hospital', 'ems', 'الإسعاف والأطباء'), ('police_hq', 'police', 'الشرطة'), ('fire_station', 'fire', 'الحماية المدنية'), ('city_hall', 'government', 'موظفو دار المدينة')]
for t, j, ar in FACTIONS: office_of(t, j, ar, 'faction')
for t, j, ar in [('mechanic', 'mechanic', 'ميكانيكي'), ('truck_depot', 'trucker', 'سائق شاحنة'), ('taxi', 'taxi_driver', 'سائق سيارة أجرة'), ('post_office', 'courier', 'موزع الطرود'),
                 ('port', 'docker', 'عامل الميناء'), ('fish_market', 'fishmonger', 'بائع السمك'), ('warehouse', 'warehouse_worker', 'عامل مستودع'), ('factory', 'factory_worker', 'عامل مصنع')]:
    office_of(t, j, ar, 'main')
for job_id, depot, res in (('farmer', 's_produce', ['farm_field']), ('logger', 's_sawmill', ['z_forest']), ('miner', 's_ore', ['z_mine_pit']), ('fisher', 'fish_market', ['z_fishing'])):
    b = next(x for x in B if x.get('job_office', {}).get('job_id') == job_id)
    JOBS.append({'job_id': job_id, 'ar': b['job_office']['job_ar'], 'kind': 'side', 'site_building': b['id'], 'site_type': b['type'], 'office_pos': b['job_office']['office_pos'],
                 'licence': 'رخصة العمل', 'depots': [depot], 'resource_areas': res})
# ---------- 4. types / tiers / legend categories
T = BJ['types']
for t in ('office', 'office_tower'): T.pop(t, None)
T['skyline_tower'] = {'ar': 'برج (ديكور)', 'tier': 0, 'interior_policy': 'no'}
for t in ('villa', 'mansion', 'lowrise'): T[t]['tier'] = 0                         # homes: no map icon, found via the real estate office
T['real_estate']['ar'] = 'مكتب العقارات'; T['real_estate']['tier'] = 2
T.update({'farm': {'ar': 'زراعة (مكتب المزارع)', 'tier': 1, 'interior_policy': 'later'}, 'logging': {'ar': 'قطع الأشجار (مخيم الحطابين)', 'tier': 1, 'interior_policy': 'later'},
          'mine': {'ar': 'منجم', 'tier': 1, 'interior_policy': 'later'}, 'fishing': {'ar': 'صيد السمك', 'tier': 1, 'interior_policy': 'no'},
          'sawmill': {'ar': 'منشرة الخشب', 'tier': 1, 'interior_policy': 'no'}, 'ore_depot': {'ar': 'مستودع المعادن', 'tier': 1, 'interior_policy': 'no'},
          'farm_depot': {'ar': 'مستودع المحاصيل', 'tier': 1, 'interior_policy': 'no'}, 'owned_property': {'ar': 'ممتلكاتي', 'tier': 1, 'interior_policy': 'n/a'}})
for t in ('hospital', 'police_hq', 'fire_station', 'city_hall', 'mechanic', 'truck_depot', 'taxi', 'post_office', 'port', 'fish_market', 'warehouse', 'factory'): T[t]['tier'] = 1
for b in B: b['tier'] = T[b['type']]['tier']
BJ['legend'] = [
 {'cat': 'الفصائل', 'types': ['hospital', 'police_hq', 'fire_station', 'city_hall'], 'note': 'each faction is its own entry'},
 {'cat': 'الوظائف الرئيسية', 'types': ['mechanic', 'truck_depot', 'taxi', 'post_office', 'port', 'fish_market', 'warehouse', 'factory']},
 {'cat': 'وظائف أخرى', 'types': ['farm', 'farm_depot', 'logging', 'sawmill', 'mine', 'ore_depot', 'fishing']},
 {'cat': 'المتاجر', 'types': ['shop', 'clothes', 'barber']},
 {'cat': 'السيارات', 'types': ['fuel', 'parking', 'parking_garage', 'car_dealer']},
 {'cat': 'المال', 'types': ['bank', 'atm', 'real_estate'], 'note': 'real estate office = where players browse and buy villas / mansions / buildings'},
 {'cat': 'الخدمات', 'types': ['central_station', 'bus_terminal', 'school', 'mosque']},
 {'cat': 'الترفيه', 'types': ['gym', 'cinema', 'stadium']},
 {'cat': 'ممتلكاتي', 'types': ['owned_property'], 'conditional': 'only shown when the player owns at least one property'}]
BJ['jobs'] = JOBS
BJ['buildings'] = B; BJ['areas'] = areas
# clip real (OSM) roads to the current ground rectangle: the new terrain only gets designed roads
clipped = []
for r in R['roads']:
    if r.get('source') == 'design': clipped.append(r); continue
    ins = [p for p in r['pts'] if GX0 <= p[0] <= GX1 and GZ0 <= p[1] <= GZ1]
    if len(ins) == len(r['pts']): clipped.append(r)
    elif len(ins) >= 2: r['pts'] = ins; clipped.append(r)
print('osm roads clipped/dropped at the map edge:', len(R['roads']) - len(clipped), 'dropped')
R['roads'] = clipped
# ---------- 5. districts of the outer zone + roads
BJ['outer_zone'] = {'terrain': 'NEW: not in the current map files. Three new ground tiles g03/g13/g23 (x 1690..2825, z -1395..1375, 1.13 x 2.77 km) with a generated DEM: 8 m at the city edge rising to 60-70 m hills in the north-east',
                    'districts': {'black_forest': 'Black Forest (logging)', 'cornwall': 'Cornwall (mine)', 'tuscany': 'Tuscany (farms)'},
                    'existing_land_used': ['fishing: existing river-mouth water + pier at Docklands', 'all three selling depots: freed land in Docklands (Trade Yard)']}
def road(id_, cls, pts, width, lanes, name, **kw):
    r = {'id': id_, 'cls': cls, 'name': name, 'district': 'countryside', 'oneway': False, 'link': False, 'bridge': False, 'width': width, 'width_target': width, 'lanes': lanes,
         'sidewalk': 0.0, 'parking': False, 'median': 0.0, 'speed_kmh': kw.pop('speed', 60), 'narrow': False, 'gap_p20': None, 'from': None, 'to': None, 'internal': False, 'source': 'design', 'pts': pts}
    r.update(kw); R['roads'].append(r)
import numpy as np
def spline(cp, step=10):
    cp = [cp[0]] + cp + [cp[-1]]; out = []
    for i in range(1, len(cp) - 2):
        p0, p1, p2, p3 = map(np.array, cp[i - 1:i + 3]); n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False): out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(cp[-2])); return [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in out]
hw = spline([(1627.5, -305.5), (1700, -290), (1850, -220), (2050, -170), (2250, -150), (2500, -180), (2780, -240)], 12)
road('c_country_hwy', 'expressway', [[x, z, max(0.0, 22.0 - 0.06 * math.hypot(x - 1627.5, z + 305.5))] for x, z in hw], 23.0, 4, 'E6 Country Highway (designed)', level='ground', deck_height=0.0,
     speed=90, note='continues E6 east onto the new terrain; descends from the 22 m deck to grade over ~370 m; trumpet exit to the rural road at x 2200')
ex = spline([(2140, -175), (2180, -205), (2215, -200), (2235, -160), (2210, -130), (2200, -95)], 6)
road('c_exit_trumpet', 'ramp', [[x, z, 0.0] for x, z in ex], 6.0, 1, 'Country Highway exit (trumpet loop)', level='ground', deck_height=0.0, speed=40)
road('c_rural_north', 'street', spline([(2200, -95), (2210, -260), (2150, -420), (2080, -560)], 8), 7.0, 2, 'Forest Road', speed=50)
road('c_rural_mine', 'street', spline([(2210, -260), (2300, -300), (2420, -300)], 8), 7.0, 2, 'Mine Road', speed=50)
road('c_rural_south', 'street', spline([(2200, -95), (2180, 100), (2100, 260), (2050, 360), (2100, 700), (2300, 1000), (2500, 1300)], 8), 7.0, 2, 'Tuscany Road', speed=50)
road('c_city_link', 'street', spline([(1680, 40), (1760, 60), (1900, 40), (2050, -40), (2200, -95)], 8), 7.0, 2, 'Old Country Road (to the Trade Yard)', speed=50)
for i, (cp) in enumerate([[(2080, -560), (2000, -760), (2150, -980), (2050, -1250)], [(2080, -560), (2300, -700), (2550, -900), (2700, -1200)], [(2150, -980), (2400, -1050), (2550, -900)]]):
    road(f'c_track_forest{i}', 'track', spline(cp, 8), 4.0, 1, 'logging track (dirt)', speed=25)
for i, x in enumerate(range(1755, 2800, 135)): road(f'c_track_farm{i}', 'track', [[x, 460], [x, 1330]], 4.0, 1, 'farm track (dirt)', speed=25)
road('c_track_pit', 'track', spline([(2420, -300), (2520, -280), (2600, -230), (2680, -300), (2620, -380)], 6), 4.0, 1, 'mine haul road (dirt)', speed=25)
R['classes']['track'] = dict(width=4.0, lanes=1, sidewalk=0.0, parking=False, median=0.0, speed=25, note='unpaved; drawn as faint thin lines on the map')
json.dump(BJ, open(D + 'buildings.json', 'w'), ensure_ascii=False); json.dump(R, open(D + 'roads.json', 'w'), ensure_ascii=False)
DEL['count'] = len(DEL['buildings']); DEL['by_reason'] = Counter(d['reason'] for d in DEL['buildings']); json.dump(DEL, open(D + 'buildings_deleted.json', 'w'))
tc = Counter(b['type'] for b in B)
print('TOTAL', len(B), 'mapped (tier>=1)', sum(1 for b in B if b['tier'] >= 1)); print(sorted(tc.items(), key=lambda a: -a[1]))
print('deleted', DEL['count'], 'jobs', [(j['job_id'], j['kind']) for j in JOBS])
