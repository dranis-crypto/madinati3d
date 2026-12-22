# OSM highways -> game road network (Godot x,z) with classes, widths from real building gaps, junctions -> roads.json (draft, step 1)
import sys, math, json; sys.path.insert(0, '/home/claude/agents/design/tools')
from common import *
from PIL import Image, ImageDraw
from collections import defaultdict
ways, ntag = load_ways(); B = load_bldg()
# 1 m raster of real building footprints (hulls) for gap measurement, Godot coords
W, H = GX1 - GX0, GZ1 - GZ0
img = Image.new('L', (W, H), 0); d = ImageDraw.Draw(img)
for b in B: d.polygon([(x - GX0, -y - GZ0) for x, y in b['poly']], fill=1)
BM = np.array(img, dtype=bool)
CLS = {'trunk': 'boulevard', 'primary': 'boulevard', 'secondary': 'avenue', 'tertiary': 'street', 'residential': 'local', 'unclassified': 'local',
       'living_street': 'local', 'pedestrian': 'pedestrian'}
SPEC = {   # kerb-to-kerb carriageway width (m), lanes per direction, sidewalk each side (m), parking lane, median (m)
 'boulevard': dict(width=30.0, lanes=3, sidewalk=5.0, parking=False, median=4.0, speed=60),
 'avenue':    dict(width=19.0, lanes=2, sidewalk=4.0, parking=True,  median=0.0, speed=50),
 'street':    dict(width=12.5, lanes=1, sidewalk=3.0, parking=True,  median=0.0, speed=40),
 'local':     dict(width=7.5,  lanes=1, sidewalk=2.0, parking=False, median=0.0, speed=30),
 'pedestrian':dict(width=8.0,  lanes=0, sidewalk=0.0, parking=False, median=0.0, speed=0)}
def keep(t):
    h = t['highway'].replace('_link', '')
    if h not in CLS: return None
    if t.get('tunnel') in ('yes', 'building_passage') or t.get('covered') == 'yes': return None
    try: lay = int(t.get('layer', '0'))
    except ValueError: lay = 0
    if lay < 0 or lay >= 2: return None
    if t.get('area') == 'yes': return None
    return CLS[h]
segs = []; use = defaultdict(int)
for w in ways:
    c = keep(w['tags'])
    if not c: continue
    pts = [(x, -y, n) for x, y, n in w['pts']]
    if not any(GX0 < x < GX1 and GZ0 < z < GZ1 for x, z, n in pts): continue
    segs.append({'osm': w['id'], 'cls': c, 'oneway': w['tags'].get('oneway') in ('yes', '1', '-1'), 'link': w['tags']['highway'].endswith('_link'),
                 'bridge': w['tags'].get('bridge') == 'yes', 'pts': pts})
    for i, p in enumerate(pts): use[p[2]] += 1 if 0 < i < len(pts) - 1 else 1
# split ways at shared nodes -> edges
edges = []
for s in segs:
    cur = [s['pts'][0]]
    for p in s['pts'][1:]:
        cur.append(p)
        if use[p[2]] > 1 and p is not s['pts'][-1]: edges.append((s, cur)); cur = [p]
    edges.append((s, cur))
def dp(pts, eps=0.8):
    if len(pts) < 3: return pts
    a, b = np.array(pts[0][:2]), np.array(pts[-1][:2]); ab = b - a; L = np.linalg.norm(ab) + 1e-9
    dist = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / L for p in pts[1:-1]]; i = int(np.argmax(dist)) + 1
    return dp(pts[:i + 1], eps)[:-1] + dp(pts[i:], eps) if dist[i - 1] > eps else [pts[0], pts[-1]]
def gap_at(x, z, dx, dz, maxd=40.0):     # free distance to both sides along the normal
    nx, nz = -dz, dx; out = []
    for sgn in (1, -1):
        r = 0.0
        while r < maxd:
            px, pz = int(x + sgn * nx * r - GX0), int(z + sgn * nz * r - GZ0)
            if not (0 <= px < W and 0 <= pz < H) or BM[pz, px]: break
            r += 0.5
        out.append(r)
    return out
roads = []
for k, (s, pts) in enumerate(edges):
    pts = dp(pts)
    gaps = []
    for i in range(len(pts) - 1):
        (x0, z0, _), (x1, z1, _) = pts[i], pts[i + 1]; L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.1: continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L; t = 2.0
        while t < L - 1:
            a, b = gap_at(x0 + dx * t, z0 + dz * t, dx, dz); gaps.append(a + b); t += 6.0
    sp = SPEC[s['cls']]; g = float(np.percentile(gaps, 20)) if gaps else 80.0
    full = sp['width'] / (2 if (s['oneway'] and s['cls'] == 'boulevard') else 1)
    lanes = sp['lanes'] * (1 if (s['oneway'] and s['cls'] == 'boulevard') else 2) if s['cls'] != 'pedestrian' else 0
    if s['oneway'] and s['cls'] != 'boulevard': lanes = max(1, lanes // 2)
    avail = g - 2 * 1.5                                    # at least 1.5 m sidewalk each side
    width = round(min(full, max(3.5, avail)), 1)
    roads.append({'id': f'r{k}', 'cls': s['cls'], 'osm_way': s['osm'], 'oneway': s['oneway'], 'link': s['link'], 'bridge': s['bridge'],
                  'width': width, 'width_target': full, 'lanes': lanes, 'gap_p20': round(g, 1), 'narrow': width < full - 0.5,
                  'sidewalk': round(min(sp['sidewalk'], max(1.5, (g - width) / 2)), 1), 'parking': sp['parking'] and width >= full - 0.5,
                  'median': sp['median'] if (s['cls'] == 'boulevard' and not s['oneway']) else 0.0,
                  'speed_kmh': sp['speed'], 'pts': [[round(x, 1), round(z, 1)] for x, z, n in pts], 'nodes': [pts[0][2], pts[-1][2]]})
json.dump({'spec': SPEC, 'roads': roads}, open(D + 'osm/roads_stage1.json', 'w'))
from collections import Counter
print(len(roads), Counter(r['cls'] for r in roads), 'narrow', Counter(r['cls'] for r in roads if r['narrow']))
print('total km', {c: round(sum(sum(math.hypot(r['pts'][i+1][0]-r['pts'][i][0], r['pts'][i+1][1]-r['pts'][i][1]) for i in range(len(r['pts'])-1)) for r in roads if r['cls']==c)/1000,1) for c in SPEC})
