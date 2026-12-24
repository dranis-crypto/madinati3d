# Stage 3: expressways (OSM Shuto network, elevated/tunnel flags, deck heights), ramps, designed riverside expressway + cloverleaf,
# Hyde Park drives, central roundabouts.  Reads osm/*_base.json, writes roads.json, buildings.json, buildings_deleted.json
import sys, json, math; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from districts import district_of
from collections import defaultdict, Counter
from matplotlib.path import Path
R = json.load(open(D + 'osm/roads_base.json')); BJ = json.load(open(D + 'osm/buildings_base.json')); DEL = json.load(open(D + 'osm/buildings_deleted_base.json'))
ways, ntag = load_ways()
W, H = GX1 - GX0, GZ1 - GZ0
WAT = np.unpackbits(np.load(D + 'osm/water_mask.npy'))[:H * W].reshape(H, W).astype(bool)
def inwater(x, z):
    i, j = int(z - GZ0), int(x - GX0)
    return 0 <= i < H and 0 <= j < W and WAT[i, j]
def inside(x, z, m=0): return GX0 + m < x < GX1 - m and GZ0 + m < z < GZ1 - m
def plen(p): return sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))
def dp(pts, eps=1.2):
    if len(pts) < 3: return pts
    a, b = np.array(pts[0][:2]), np.array(pts[-1][:2]); ab = b - a; L = np.linalg.norm(ab) + 1e-9
    dist = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / L for p in pts[1:-1]]; i = int(np.argmax(dist)) + 1
    return dp(pts[:i + 1], eps)[:-1] + dp(pts[i:], eps) if dist[i - 1] > eps else [pts[0], pts[-1]]
NAMES = {'首都高速都心環状線': 'R1 Inner Ring Expressway', '首都高速都心環状線(第2通行帯)': 'R1 Inner Ring Expressway', '首都高速6号向島線': 'E6 East Expressway',
         '首都高速5号池袋線': 'E5 North-West Expressway', '首都高速1号上野線': 'E1 North Expressway', '首都高速9号深川線': 'E9 Docklands Expressway', '首都高速4号新宿線': 'E4 West Expressway'}
def deck(t):
    if t.get('tunnel') == 'yes': return 'tunnel', -8.0
    try: lay = int(t.get('layer', '0'))
    except ValueError: lay = 0
    if lay < 0: return 'tunnel', -8.0
    if t.get('bridge') == 'yes' or lay > 0: return 'elevated', {0: 7.0, 1: 7.0, 2: 12.0, 3: 17.0, 4: 22.0}.get(lay, 27.0)
    return 'ground', 0.0      # Tokyo's C1 south runs in an open cut / at grade: build at ground level with walls
# surface road node set (to find ramp terminals)
CLS_OK = {'trunk', 'primary', 'secondary', 'tertiary', 'residential', 'unclassified', 'living_street'}
surf_nodes = {}
for w in ways:
    if w['tags']['highway'].replace('_link', '') in CLS_OK and w['tags'].get('tunnel') != 'yes':
        for x, y, n in w['pts']: surf_nodes[n] = (x, -y)
# --------- 1. OSM expressways, clipped to the rectangle
ex = []
for w in ways:
    h = w['tags']['highway']
    if h not in ('motorway', 'motorway_link'): continue
    lvl, dh = deck(w['tags']); cur = []
    for x, y, n in w['pts']:
        if inside(x, -y): cur.append((x, -y, n))
        else:
            if len(cur) >= 2: ex.append((w, cur, lvl, dh))
            cur = []
    if len(cur) >= 2: ex.append((w, cur, lvl, dh))
# node heights = mean of the decks meeting there (smooth transitions between layers)
nh = defaultdict(list)
for w, pts, lvl, dh in ex:
    nh[pts[0][2]].append(dh); nh[pts[-1][2]].append(dh)
roads_x = []; k = 0
for w, pts, lvl, dh in ex:
    link = w['tags']['highway'] == 'motorway_link'
    p = dp(pts); Ltot = plen(p); acc = 0; out = []
    h0 = 0.0 if (link and p[0][2] in surf_nodes) else float(np.mean(nh[p[0][2]])); h1 = 0.0 if (link and p[-1][2] in surf_nodes) else float(np.mean(nh[p[-1][2]]))
    for i, (x, z, n) in enumerate(p):
        if i: acc += math.hypot(x - p[i - 1][0], z - p[i - 1][1])
        if link: hh = h0 + (h1 - h0) * (acc / max(Ltot, 1))           # ramps climb along their length
        else:
            hh = dh
            if acc < 60: hh = h0 + (dh - h0) * acc / 60
            if Ltot - acc < 60: hh = h1 + (hh - h1) * (Ltot - acc) / 60
        out.append([round(x, 1), round(z, 1), round(hh, 1)])
    ow = w['tags'].get('oneway', 'yes') != 'no'
    lanes = int(w['tags'].get('lanes', '1' if link else '2').split(';')[0]) if w['tags'].get('lanes', '').split(';')[0].isdigit() else (1 if link else 2)
    roads_x.append({'id': f'x{k}', 'cls': 'ramp' if link else 'expressway', 'name': NAMES.get(w['tags'].get('name'), 'Expressway ramp' if link else 'Expressway'),
                    'district': district_of(*out[len(out) // 2][:2]), 'oneway': ow, 'level': lvl, 'deck_height': dh, 'bridge': lvl == 'elevated', 'tunnel': lvl == 'tunnel',
                    'width': 3.5 * lanes + 2.5, 'width_target': 3.5 * lanes + 2.5, 'lanes': lanes, 'sidewalk': 0.0, 'parking': False, 'median': 0.0, 'speed_kmh': 50 if link else 80,
                    'narrow': False, 'source': 'osm', 'osm_way': w['id'], 'nodes': [p[0][2], p[-1][2]], 'pts': out,
                    'terminal': [p[0][2] in surf_nodes, p[-1][2] in surf_nodes] if link else [False, False]})
    k += 1
# keep connected pieces (by shared OSM nodes) longer than 400 m
adj = defaultdict(set)
for r in roads_x:
    a, b = r['nodes']; adj[a].add(b); adj[b].add(a)
comp = {}; cid = 0
for n in adj:
    if n in comp: continue
    st = [n]
    while st:
        x = st.pop()
        if x in comp: continue
        comp[x] = cid; st += list(adj[x])
    cid += 1
clen = Counter()
for r in roads_x: clen[comp[r['nodes'][0]]] += plen(r['pts'])
roads_x = [r for r in roads_x if clen[comp[r['nodes'][0]]] > 400]
print('expressway pieces', len(roads_x), 'components kept', len({comp[r['nodes'][0]] for r in roads_x}), Counter(r['level'] for r in roads_x))
# interchanges: nodes where >=3 expressway pieces meet, or a motorway meets a link (merge/diverge), clustered 120 m
endc = Counter(); endp = {}
for r in roads_x:
    for n, p in zip(r['nodes'], (r['pts'][0], r['pts'][-1])): endc[n] += 1; endp[n] = p
jn = [n for n, c in endc.items() if c >= 3]
P = np.array([endp[n][:2] for n in jn]); groups = []
from scipy.spatial import cKDTree
used = set()
for i in range(len(jn)):
    if i in used: continue
    g = [j for j in cKDTree(P).query_ball_point(P[i], 150) if j not in used]; used |= set(g); groups.append(g)
interchanges = []
for gi, g in enumerate(groups):
    names = set()
    for r in roads_x:
        if any(n in (jn[j] for j in g) for n in r['nodes']) and r['cls'] == 'expressway': names.add(r['name'])
    c = P[g].mean(0); kind = 'expressway junction (JCT, stacked flyovers)' if len(names) >= 2 else 'merge / diverge'
    interchanges.append({'id': f'ix{gi}', 'x': round(float(c[0]), 1), 'z': round(float(c[1]), 1), 'kind': kind, 'routes': sorted(names), 'district': district_of(*c), 'source': 'osm'})
ramp_terms = [{'id': f'rt{i}', 'x': r['pts'][0 if s == 0 else -1][0], 'z': r['pts'][0 if s == 0 else -1][1], 'ramp': r['id'], 'kind': 'ramp terminal (signals)'}
              for i, (r, s) in enumerate((r, s) for r in roads_x if r['cls'] == 'ramp' for s in (0, 1) if r['terminal'][s])]
print('interchanges', len(interchanges), Counter(i['kind'] for i in interchanges), 'ramp terminals', len(ramp_terms))
# --------- 2. designed Riverside Expressway on the Docklands bank + cloverleaf at the Docklands boulevard
def catmull(cp, step=8.0):
    cp = [cp[0]] + cp + [cp[-1]]; out = []
    for i in range(1, len(cp) - 2):
        p0, p1, p2, p3 = map(np.array, cp[i - 1:i + 3]); n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(cp[-2])); return [list(map(float, p)) for p in out]
bank = []; prev = 995.0
for z in range(-420, 1300, 45):
    row = WAT[int(z - GZ0), int(850 - GX0):int(1650 - GX0)]
    runs = []; s = None
    for i, v in enumerate(list(row) + [False]):
        if v and s is None: s = i
        if not v and s is not None:
            if i - s >= 25: runs.append((850 + s, 850 + i))
            s = None
    if not runs: continue
    r = min(runs, key=lambda q: abs((q[0] + q[1]) / 2 - prev))       # track the same channel
    if abs((r[0] + r[1]) / 2 - prev) > 160: continue
    prev = (r[0] + r[1]) / 2; bank.append((min(r[1], r[0] + 90) + 26, z))   # 26 m east of the channel's east bank
bank = [bank[0]] + [((bank[i - 1][0] + bank[i][0] + bank[i + 1][0]) / 3, bank[i][1]) for i in range(1, len(bank) - 1)] + [bank[-1]]
rv = catmull(bank, 10.0)
# Docklands boulevard: the longest boulevard piece east of x=1100 crossing the riverside line
def seg_x(a, b, c, d):
    r = (b[0] - a[0], b[1] - a[1]); s = (d[0] - c[0], d[1] - c[1]); den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-9: return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den; u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
    return (a[0] + t * r[0], a[1] + t * r[1], t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None
cross = []
for r in R['roads']:
    if r['cls'] != 'boulevard': continue
    for i in range(len(r['pts']) - 1):
        for j in range(len(rv) - 1):
            q = seg_x(rv[j], rv[j + 1], r['pts'][i], r['pts'][i + 1])
            if q and inside(q[0], q[1], 200):
                wi, wj = int(q[1] - GZ0), int(q[0] - GX0); wf = float(WAT[wi - 130:wi + 130, wj - 130:wj + 130].mean())
                cross.append((wf, q[0], q[1], j, r['pts'][i], r['pts'][i + 1], r['id']))
cross.sort(); _, cx, cz, jidx, ba, bb, bid = cross[0]
print('cloverleaf at', round(cx), round(cz), 'boulevard', bid)
u = np.array(rv[min(jidx + 1, len(rv) - 1)]) - np.array(rv[max(jidx - 1, 0)]); u /= np.linalg.norm(u)
v = np.array(bb) - np.array(ba); v /= np.linalg.norm(v)
if np.dot(np.array([-u[1], u[0]]), v) < 0: v = -v
C = np.array([cx, cz]); RL = 38.0; off = 14.0
def HP(p, top=9.0):      # height profile: highway deck over the boulevard
    d = abs(np.dot(p - C, u)); return round(float(top if d < 140 else max(0.0, top * (1 - (d - 140) / 160))), 1)
rvh = [[round(p[0], 1), round(p[1], 1), 9.0 if inwater(*p) else HP(np.array(p))] for p in rv]
for p in rvh:
    if inwater(p[0], p[1]): p[2] = max(p[2], 9.0)
designed = [{'id': 'd_riverside', 'cls': 'expressway', 'name': 'Riverside Expressway', 'district': 'docklands', 'oneway': False, 'level': 'elevated', 'deck_height': 9.0,
             'bridge': True, 'tunnel': False, 'width': 23.0, 'width_target': 23.0, 'lanes': 4, 'sidewalk': 0.0, 'parking': False, 'median': 1.0, 'speed_kmh': 80, 'narrow': False,
             'source': 'design', 'pts': rvh, 'note': 'curving waterfront viaduct on piers along the Docklands bank; at grade where the land allows, 9 m deck over the cloverleaf'}]
loops = []; outer = []
for su in (1, -1):
    for sv in (1, -1):
        cc = C + su * (RL + off) * u + sv * (RL + off) * v
        a0 = math.atan2(*(np.array([-sv * v[0], -sv * v[1]]))[::-1]) ; pts = []
        # 270-degree loop: from the highway side to the boulevard side of the quadrant
        start = math.atan2((C + su * (RL + off) * u - cc)[1], (C + su * (RL + off) * u - cc)[0])
        dirn = -1 if su * sv > 0 else 1
        for t in np.linspace(0, 1.5 * math.pi, 28):
            ang = start + dirn * t; p = cc + RL * np.array([math.cos(ang), math.sin(ang)]); pts.append([round(float(p[0]), 1), round(float(p[1]), 1), round(9.0 * (1 - t / (1.5 * math.pi)), 1)])
        loops.append({'id': f'd_clover_loop_{su}_{sv}', 'cls': 'ramp', 'name': 'Docklands Cloverleaf loop ramp', 'district': 'docklands', 'oneway': True, 'level': 'elevated', 'deck_height': 9.0,
                      'bridge': True, 'tunnel': False, 'width': 6.0, 'width_target': 6.0, 'lanes': 1, 'sidewalk': 0.0, 'parking': False, 'median': 0.0, 'speed_kmh': 40, 'narrow': False, 'source': 'design', 'pts': pts})
        a = C + su * (2 * RL + off + 45) * u + sv * 13 * v; b = C + sv * (2 * RL + off + 45) * v + su * 13 * u; ctrl = C + su * (2 * RL + off + 40) * u + sv * (2 * RL + off + 40) * v
        bz = [((1 - t) ** 2) * a + 2 * (1 - t) * t * ctrl + t * t * b for t in np.linspace(0, 1, 24)]
        outer.append({'id': f'd_clover_outer_{su}_{sv}', 'cls': 'ramp', 'name': 'Docklands Cloverleaf outer ramp', 'district': 'docklands', 'oneway': True, 'level': 'elevated', 'deck_height': 9.0,
                      'bridge': True, 'tunnel': False, 'width': 6.0, 'width_target': 6.0, 'lanes': 1, 'sidewalk': 0.0, 'parking': False, 'median': 0.0, 'speed_kmh': 50, 'narrow': False, 'source': 'design',
                      'pts': [[round(float(p[0]), 1), round(float(p[1]), 1), round(9.0 * (1 - i / 23), 1)] for i, p in enumerate(bz)]})
designed += loops + outer
interchanges.append({'id': 'ix_clover', 'x': round(float(cx), 1), 'z': round(float(cz), 1), 'kind': 'full cloverleaf (designed): Riverside Expressway over the Docklands boulevard',
                     'routes': ['Riverside Expressway', bid], 'district': 'docklands', 'source': 'design', 'radius_m': round(2 * RL + off + 50)})
# connect the riverside expressway's north end to the nearest OSM expressway point (short link)
allx = [(p, r) for r in roads_x if r['cls'] == 'expressway' for p in r['pts']]
n0 = np.array(rvh[0][:2]); best = min(allx, key=lambda pr: (pr[0][0] - n0[0]) ** 2 + (pr[0][1] - n0[1]) ** 2)
lk = catmull([list(best[0][:2]), [(best[0][0] + n0[0]) / 2 + 20, (best[0][1] + n0[1]) / 2], list(n0)], 8.0)
designed.append({'id': 'd_riverside_link', 'cls': 'ramp', 'name': 'Riverside link to ' + best[1]['name'], 'district': district_of(*n0), 'oneway': False, 'level': 'elevated',
                 'deck_height': 9.0, 'bridge': True, 'tunnel': False, 'width': 12.0, 'width_target': 12.0, 'lanes': 2, 'sidewalk': 0.0, 'parking': False, 'median': 0.0, 'speed_kmh': 60,
                 'narrow': False, 'source': 'design', 'pts': [[round(p[0], 1), round(p[1], 1), round(best[0][2] + (9.0 - best[0][2]) * i / max(1, len(lk) - 1), 1)] for i, p in enumerate(lk)]})
print('riverside length', round(plen(rvh)), 'link', round(plen(designed[-1]['pts'])))
# designed West Ring: closes the R1 ring inside the map (the real ring runs off-map west of the palace) -> one drivable loop
wr_cp = [(-1672.6, -1127.3), (-1640, -950), (-1655, -650), (-1640, -300), (-1610, 50), (-1560, 380), (-1470, 640), (-1250, 820), (-950, 960), (-640, 1080), (-330, 1180), (-120, 1215), (54.0, 1143.0)]
bpts = np.array([p[:2] for r in R['roads'] if r['cls'] in ('boulevard', 'avenue') for p in r['pts']])
from scipy.spatial import cKDTree as _T
_bt = _T(bpts); snapped = []
for i, (x, z) in enumerate(wr_cp):
    if 0 < i < len(wr_cp) - 1 and z > 500:
        dd, ii = _bt.query((x, z))
        if dd < 140: x, z = float(bpts[ii][0]), float(bpts[ii][1])      # ride above an existing boulevard / avenue
    snapped.append((x, z))
wr_cp = snapped
wr = catmull(wr_cp, 10.0); Lw = plen(wr); acc = 0; wrh = []
for i, p in enumerate(wr):
    if i: acc += math.hypot(p[0] - wr[i - 1][0], p[1] - wr[i - 1][1])
    hh = 12.0 if p[0] > -1500 or p[1] > 500 else 0.0                     # at grade along the park's west edge, elevated through Chelsea
    if inwater(*p): hh = max(hh, 9.0)
    wrh.append([round(p[0], 1), round(p[1], 1), hh])
for i in range(1, len(wrh)):                                            # smooth the climbs (max ~6 %)
    d_ = math.hypot(wrh[i][0] - wrh[i - 1][0], wrh[i][1] - wrh[i - 1][1]); wrh[i][2] = round(min(wrh[i][2], wrh[i - 1][2] + 0.06 * d_), 1)
for i in range(len(wrh) - 2, -1, -1):
    d_ = math.hypot(wrh[i][0] - wrh[i + 1][0], wrh[i][1] - wrh[i + 1][1]); wrh[i][2] = round(min(wrh[i][2], wrh[i + 1][2] + 0.06 * d_), 1)
designed.append({'id': 'd_west_ring', 'cls': 'expressway', 'name': 'R1 West Ring (designed)', 'district': 'chelsea', 'oneway': False, 'level': 'elevated', 'deck_height': 12.0,
                 'bridge': True, 'tunnel': False, 'width': 23.0, 'width_target': 23.0, 'lanes': 4, 'sidewalk': 0.0, 'parking': False, 'median': 1.0, 'speed_kmh': 80, 'narrow': False,
                 'source': 'design', 'pts': wrh, 'note': 'closes the R1 ring inside the map: at grade along the west edge of Hyde Park, 12 m viaduct through Chelsea, joins the R1 south section near Mayfair'})
wr_tree = _T(np.array([p[:2] for p in wrh]))
viaduct_removed = []
print('west ring length', round(Lw))
# --------- 3. Hyde Park scenic drives (curvy, bridges where they cross the moats)
def nudge(p):
    x, z = p
    if not inwater(x, z): return p
    for r in range(10, 160, 10):
        for a in range(0, 360, 30):
            q = (x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)))
            if not inwater(*q): return q
    return p
drives = {'Lakeside Drive': [(-1640, -1300), (-1560, -1120), (-1620, -930), (-1500, -760), (-1580, -560), (-1470, -380), (-1560, -200), (-1450, -30), (-1540, 150), (-1430, 330), (-1520, 520)],
          'Stadium Loop': [(-1440, 450), (-1380, 300), (-1220, 260), (-1080, 330), (-1040, 470), (-1110, 590), (-1270, 610), (-1420, 560), (-1440, 450)],
          'Palace Garden Way': [(-1430, 330), (-1300, 180), (-1180, 60), (-1040, -10), (-930, -120), (-860, -300), (-800, -480)]}
for name, cp in drives.items():
    pts = catmull([nudge(p) for p in cp], 6.0)
    out = [[round(p[0], 1), round(p[1], 1), 3.0 if inwater(*p) else 0.0] for p in pts]
    designed.append({'id': 'd_' + name.lower().replace(' ', '_'), 'cls': 'park_road', 'name': name, 'district': 'hyde_park', 'oneway': False, 'level': 'ground', 'deck_height': 0.0,
                     'bridge': any(p[2] > 0 for p in out), 'tunnel': False, 'width': 6.5, 'width_target': 6.5, 'lanes': 2, 'sidewalk': 2.0, 'parking': False, 'median': 0.0, 'speed_kmh': 30,
                     'narrow': False, 'source': 'design', 'pts': out, 'note': 'curvy tree-lined park drive; short bridges (z=3 m) where it crosses a moat'})
# --------- 4. central roundabouts on major boulevard junctions (delete what is in the way)
J = R['junctions']; roads = R['roads']
cands = [j for j in J if j['district'] in ('manhattan', 'midtown', 'soho', 'mayfair', 'montmartre') and inside(j['x'], j['z'], 300) and j['arms'] >= 4
         and 'boulevard' in j['classes'] and j['control'] != 'roundabout']
cands.sort(key=lambda j: (-min(j['free_radius'], 45), -j['arms']))
central = []
for dname in ('midtown', 'manhattan', 'soho', 'mayfair', 'montmartre'):
    for j in cands:
        if j['district'] == dname and all(math.hypot(j['x'] - c['x'], j['z'] - c['z']) > 450 for c in central): central.append(j); break
RAD = 26.0; removed = []
bset = BJ['buildings']
for j in central:
    j['control'] = 'roundabout'; j['roundabout_radius'] = RAD; j['note'] = 'central roundabout (designed): fountain/monument island, 2-lane ring, buildings within 40 m removed'
    keep = []
    for b in bset:
        poly = Path(b['footprint'])
        cpts = [(j['x'] + 40 * math.cos(a), j['z'] + 40 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24)] + [(j['x'], j['z'])]
        hit = any(poly.contains_point(p) for p in cpts) or any(math.hypot(px - j['x'], pz - j['z']) < 40 for px, pz in b['footprint'])
        if hit and b['type'] not in ('hospital', 'central_station', 'city_hall', 'police_hq'):
            removed.append({'id': b['id'], 'type': b['type'], 'source': b['source'], 'junction': j['id']})
            if b['source'].startswith('plateau:'):
                DEL['buildings'].append({'src': b['source'][8:], 'tile': b['source'][8:].split(':')[0][-2:], 'reason': 'roundabout_space', 'center': b['icon_pos']})
        else: keep.append(b)
    bset = keep
print('central roundabouts', [(j['id'], j['district'], j['x'], j['z'], j['free_radius']) for j in central], 'buildings removed', len(removed))
# buildings under the cloverleaf / riverside viaduct footprint (new lots only)
clear = []
for b in bset:
    c = np.array(b['icon_pos'])
    if np.linalg.norm(c - C) < 2 * RL + off + 55 and b['action'] == 'new': clear.append(b['id']); continue
    if b['action'] == 'new' and min(math.hypot(c[0] - p[0], c[1] - p[1]) for p in rvh[::3]) < 18 + math.sqrt(b['area_m2']) / 2: clear.append(b['id'])
bset = [b for b in bset if b['id'] not in set(clear)]
keep2 = []
for b in bset:
    dmin = min(wr_tree.query(p)[0] for p in b['footprint'] + [b['icon_pos']])
    if dmin < 13 and [p for p in wrh if p[2] > 0] and b['type'] not in ('hospital', 'central_station', 'city_hall', 'police_hq', 'stadium'):
        viaduct_removed.append(b['id'])
        if b['source'].startswith('plateau:'): DEL['buildings'].append({'src': b['source'][8:], 'tile': b['source'][8:].split(':')[0][-2:], 'reason': 'viaduct_space', 'center': b['icon_pos']})
    else: keep2.append(b)
bset = keep2
print('removed under the West Ring viaduct', len(viaduct_removed))
print('new lots cleared for cloverleaf/viaduct', len(clear))
BJ['buildings'] = bset
BJ['road_changes'] = {'central_roundabouts': [{'junction': j['id'], 'district': j['district'], 'x': j['x'], 'z': j['z']} for j in central],
                      'removed_for_roundabouts': removed, 'removed_for_cloverleaf_and_viaduct': clear, 'removed_for_west_ring': viaduct_removed}
DEL['count'] = len(DEL['buildings']); DEL['by_reason'] = Counter(d['reason'] for d in DEL['buildings'])
R['roads'] = roads + roads_x + designed
R['junctions'] = J
R['interchanges'] = interchanges; R['ramp_terminals'] = ramp_terms
R['classes']['expressway'] = dict(width=9.5, lanes=2, sidewalk=0.0, parking=False, median=1.0, speed=80, note='per carriageway (OSM ways are one-way); elevated decks: layer 1-2 7-12 m, 3 17 m, 4 22 m, 5 27 m')
R['classes']['ramp'] = dict(width=6.0, lanes=1, sidewalk=0.0, parking=False, median=0.0, speed=50)
R['classes']['park_road'] = dict(width=6.5, lanes=1, sidewalk=2.0, parking=False, median=0.0, speed=30)
R['coords'] = 'Godot world [x, z] metres; expressway/ramp/park_road points are [x, z, h] with h = deck height above local terrain (negative = tunnel)'
json.dump(R, open(D + 'roads.json', 'w'), ensure_ascii=False)
json.dump(BJ, open(D + 'buildings.json', 'w'), ensure_ascii=False)
json.dump(DEL, open(D + 'buildings_deleted.json', 'w'))
km = defaultdict(float)
for r in R['roads']: km[r['cls']] += plen(r['pts'])
print({k: round(v / 1000, 1) for k, v in km.items()}, 'buildings', len(bset), 'deleted', DEL['count'])
