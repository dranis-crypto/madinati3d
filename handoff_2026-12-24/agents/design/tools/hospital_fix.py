# Stage 5: keep the hospital site intact (Godot x -10..66, z -189..-111) and add the east street / back street / staff garage access.
# in: osm/*_prehosp.json   out: roads.json, buildings.json, buildings_deleted.json
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
R = json.load(open(D + 'osm/roads_prehosp.json')); BJ = json.load(open(D + 'osm/buildings_prehosp.json')); DEL = json.load(open(D + 'osm/buildings_deleted_prehosp.json'))
X0, X1, Z0, Z1 = -10, 66, -189, -111
def hits(r):
    for i in range(len(r['pts']) - 1):
        a, b = r['pts'][i], r['pts'][i + 1]
        for t in [k / 20 for k in range(21)]:
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            hw = r['width'] / 2
            if X0 - hw < x < X1 + hw and Z0 - hw < z < Z1 + hw: return True
    return False
removed = [r for r in R['roads'] if hits(r) and r['cls'] not in ('expressway', 'ramp')]
print('removed roads', [(r['id'], r['cls']) for r in removed])
R['roads'] = [r for r in R['roads'] if r not in removed]
R['junctions'] = [j for j in R['junctions'] if not (X0 - 5 < j['x'] < X1 + 5 and Z0 - 5 < j['z'] < Z1 + 5)]
def road(id_, cls, pts, width, lanes, sidewalk, parking, name, frm, to, **kw):
    r = {'id': id_, 'cls': cls, 'name': name, 'district': 'midtown', 'oneway': kw.pop('oneway', False), 'link': False, 'bridge': False, 'width': width, 'width_target': width,
         'lanes': lanes, 'sidewalk': sidewalk, 'parking': parking, 'median': 0.0, 'speed_kmh': kw.pop('speed', 40), 'narrow': False, 'gap_p20': None, 'from': frm, 'to': to,
         'internal': False, 'source': 'design', 'pts': pts}
    r.update(kw); R['roads'].append(r); return r
# keep r2285 (north avenue) but start it at the back street, and r2391 at the east street
old = {r['id']: r for r in removed}
r2285 = dict(old['r2285']); r2285['pts'] = [[44.1, -205.0]] + r2285['pts'][1:]; r2285['from'] = 'jh_back_west'; R['roads'].append(r2285)     # north avenue, trimmed to start behind the site
road('h_east_link', 'street', [[74.0, -130.0], [84.0, -125.0]], 12.5, 2, 3.0, True, 'East Street link (to the east blocks)', 'jh_east_er', None)
road('h_front', 'avenue', [[82.0, -104.0], [72.0, -99.0], [58.0, -99.0], [34.0, -99.0], [10.0, -99.0], [-14.0, -99.0], [-30.0, -94.0]], 19.0, 4, 4.0, True,
     'Hospital Avenue (front)', 'j856', 'jh_front_west', note='main street in front of the hospital: drop-off loop entry/exit, visitor parking and ER road all connect here; parking lane on the south side only')
road('h_sw', 'avenue', [[-30.0, -94.0], [-38.0, -64.0], [-44.0, -32.0]], 19.0, 4, 4.0, True, 'Hospital Avenue (south-west)', 'jh_front_west', None)
road('h_j715', 'avenue', [[-6.0, -73.0], [-10.0, -93.0], [-14.0, -99.0]], 19.0, 4, 4.0, False, 'Plaza link', 'j715', 'jh_front_west')
road('h_east', 'street', [[72.0, -99.0], [74.0, -108.0], [74.0, -130.0], [74.0, -183.0], [74.0, -197.0]], 12.5, 2, 3.0, False, 'Hospital East Street', 'jh_front_east', 'jh_back',
     note='replaces the 48 m office tower east of the hospital (deleted); serves the ER side and the private staff garage gate; sidewalk on the east side only, 2 m green strip on the hospital side')
road('h_back', 'street', [[44.1, -205.0], [56.0, -198.5], [74.0, -197.0]], 12.5, 2, 3.0, False, 'Hospital Back Street', 'jh_back_west', 'jh_back',
     note='behind (north of) the hospital, outside its wall: links the east street to the north avenue')
road('h_east_north', 'street', [[74.0, -197.0], [72.0, -210.0], [70.0, -221.0]], 12.5, 2, 3.0, False, 'Hospital East Street (north)', 'jh_back', 'j744')
road('h_staff', 'private_access', [[74.0, -183.0, 0.0], [66.0, -183.0, 0.0]], 6.0, 2, 0.0, False,
     'Staff garage access (private)', 'jh_staff', None, speed=15, gated=True, access='staff_only', level='ramp_down',
     note='gate + barrier at the site edge (Godot 66,-183 = local x 38, y 33). The ramp itself is part of hospital.glb: see hospital_site.staff_ramp')
for (x, oneway_in, nm) in ((10.0, True, 'Drop-off loop entry'), (34.0, False, 'Drop-off loop exit'), (58.0, True, 'ER road (ambulances)')):
    pts = [[x, -99.0], [x, -111.0]] if oneway_in else [[x, -111.0], [x, -99.0]]
    road('h_site_' + nm.split()[0].lower() + str(int(x)), 'site_access', pts, 6.0, 1, 0.0, False, nm, f'jh_site{int(x)}', None, oneway=True, speed=20,
         note='hospital grounds entrance; the lanes inside the site are part of hospital.glb (exterior.py)')
J = [('jh_front_west', -14.0, -99.0, 'signals', ['avenue']), ('jh_site10', 10.0, -99.0, 'give_way', ['avenue', 'site_access']),
     ('jh_site34', 34.0, -99.0, 'give_way', ['avenue', 'site_access']), ('jh_site58', 58.0, -99.0, 'signals', ['avenue', 'site_access']),
     ('jh_front_east', 72.0, -99.0, 'stop_minor', ['avenue', 'street']), ('jh_east_er', 74.0, -130.0, 'stop_minor', ['street']),
     ('jh_staff', 74.0, -183.0, 'private_gate', ['street', 'private_access']), ('jh_back', 74.0, -197.0, 'give_way', ['street']),
     ('jh_back_west', 44.1, -205.0, 'stop_minor', ['avenue', 'street'])]
for jid, x, z, c, cls in J:
    R['junctions'].append({'id': jid, 'x': x, 'z': z, 'arms': 3, 'classes': cls, 'district': 'midtown', 'free_radius': None, 'control': c, 'crossings': c == 'signals',
                           'note': 'ambulance priority (pre-emption) for the ER road' if jid == 'jh_site58' else ''})
R['classes']['private_access'] = dict(width=6.0, lanes=2, sidewalk=0.0, parking=False, median=0.0, speed=15, note='gated, staff only')
R['classes']['site_access'] = dict(width=6.0, lanes=1, sidewalk=0.0, parking=False, median=0.0, speed=20)
R['hospital_site'] = {'box_godot': {'x': [X0, X1], 'z': [Z0, Z1]}, 'rule': 'no public road or building inside; only the hospital grounds',
                      'removed_roads': [r['id'] for r in removed],
                      'staff_ramp': {'replaces': 'west ramp trench (local x -37.5..-30.5, y -39..-10): fill it in and turn it into visitor parking / lawn',
                                     'path_local_xy': [[38, 33], [33, 33], [30, 32], [24, 31], [8, 31]], 'path_godot_xz': [[66, -183], [61, -183], [58, -182], [52, -181], [36, -181]],
                                     'profile': 'flat for the first 8 m inside the gate (barrier + bend at the NE corner), then 16 % down over ~28 m to the garage level -4.6 m at local x ~8, y 31',
                                     'width_m': 6.0, 'fits': 'between the north wing (y <= 26) and the site wall (y = 39); the existing barrier / roll door code moves to the new gate (local 38, 33)'}}
# buildings: drop anything (except the hospital) touching the site or the new east street corridor
gone = []
def touches(b, x0, x1, z0, z1): return any(x0 < p[0] < x1 and z0 < p[1] < z1 for p in b['footprint']) or (x0 < b['icon_pos'][0] < x1 and z0 < b['icon_pos'][1] < z1)
keep = []
for b in BJ['buildings']:
    if b['type'] != 'hospital' and (touches(b, X0, X1, Z0, Z1) or touches(b, 64, 82, -205, -95)):
        gone.append({'id': b['id'], 'type': b['type'], 'source': b['source']})
        if b['source'].startswith('plateau:') and b['action'] in ('keep', 'replace'):
            DEL['buildings'].append({'src': b['source'][8:], 'tile': b['source'][8:].split(':')[0][-2:], 'reason': 'hospital_east_street', 'center': b['icon_pos']})
    else: keep.append(b)
BJ['buildings'] = keep
BJ['areas'] = [a for a in BJ['areas'] if not (a['type'] == 'garden' and any(X0 < p[0] < X1 and Z0 < p[1] < Z1 for p in a['poly']))]
for a in BJ['areas']:
    if a['id'] == 'a_central_plaza': a['poly'] = [[-40, -86], [140, -86], [150, -30], [60, 60], [-60, 60], [-70, -40]]
BJ.setdefault('road_changes', {})['hospital'] = {'removed_buildings': gone, 'note': 'east street needs the 48 m PLATEAU office tower east of the hospital removed'}
DEL['count'] = len(DEL['buildings']); from collections import Counter; DEL['by_reason'] = Counter(d['reason'] for d in DEL['buildings'])
json.dump(R, open(D + 'roads.json', 'w'), ensure_ascii=False); json.dump(BJ, open(D + 'buildings.json', 'w'), ensure_ascii=False); json.dump(DEL, open(D + 'buildings_deleted.json', 'w'))
# verify
bad = [r['id'] for r in R['roads'] if r['cls'] not in ('site_access', 'private_access') and hits(r)]
print('roads still touching the site:', bad, '| buildings removed:', gone, '| total buildings', len(keep), '| deleted', DEL['count'])
