# Stage 6 (v3): preview cameras on real road centre lines (design/roads.json), heights from the ground tiles; one render config per shot.
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
roads = json.load(open('/home/claude/agents/design/roads.json'))['roads']
allb = json.load(open('/home/claude/agents/design/buildings.json'))['buildings']
REP = {r['id']: r for r in json.load(open('/home/claude/agents/buildings/out/replaced_buildings.json'))['buildings'] if r.get('status') == 'replaced'}
fps = [Polygon(b['footprint']).buffer(3) for b in allb]; tree = STRtree(fps)
GV = np.concatenate([p['P'] for t in ('g01', 'g11', 'g21') for p in read_glb(f'/home/claude/godot/game/world/tokyo/{t}.glb')]); gtree = cKDTree(GV[:, [0, 2]])
def ground(x, z): _, i = gtree.query((x, z), k=4); return float(GV[i, 1].max())
S = []
for r in roads:
    if r['cls'] not in ('street', 'avenue', 'boulevard', 'local') or r.get('bridge'): continue
    p = np.array([q[:2] for q in r['pts']], float)
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 5))
        for k in range(n): S.append(a + (b - a) * k / n)
S = np.array(S)
HOSP = (-10, -190, 66, -110)
def street_cam(name, T, dmin, dmax, lens=24, look_h=None, eye=1.7):
    d = np.hypot(*(S - T[[0, 2]]).T); best = None
    for grow in (1.0, 1.5, 2.2, 3.3):          # widen the distance band until a free road point is found
        ok = np.flatnonzero((d > dmin) & (d < dmax * grow))
        best = _pick(ok, d, dmin, dmax * grow)
        if best: break
    _, x, z = best
    return dict(name=name, pos=[float(x), ground(x, z) + eye, float(z)], target=[float(T[0]), float(look_h if look_h is not None else T[1]), float(T[2])], lens=lens)
def _pick(ok, d, dmin, dmax):
    best = None
    for i in ok:
        x, z = S[i]
        if HOSP[0] - 5 < x < HOSP[2] + 5 and HOSP[1] - 5 < z < HOSP[3] + 5: continue
        if any(fps[k].contains(Point(x, z)) for k in tree.query(Point(x, z))): continue
        sc = abs(d[i] - (dmin + dmax) / 2)
        if best is None or sc < best[0]: best = (sc, x, z)
    return best
C = lambda b: np.array([REP[b]['center_xz'][0], (REP[b]['bbox_min'][1] + REP[b]['bbox_max'][1]) / 2, REP[b]['center_xz'][1]])
shopiest = max(REP, key=lambda b: REP[b].get('shops', 0)); resi = max((b for b in REP if REP[b]['style'] == 'resi'), key=lambda b: REP[b].get('balconies', 0))
towers = [b for b in REP if REP[b]['style'] == 'curtain']; tc = np.mean([C(b) for b in towers], 0)
shots = [
    dict(name='01_hospital_edge_street', pos=[-25.0, ground(-25, -97) + 1.7, -97.0], target=[105.0, 16.0, -150.0], lens=22),
    dict(name='02_hospital_aerial', pos=[230.0, 190.0, 40.0], target=[60.0, 10.0, -150.0], lens=30),
    street_cam('03_b01516_tower', C('b01516'), 90, 160, lens=20, look_h=40.0),
    street_cam('04_towers_street', tc, 70, 140, lens=18, look_h=32.0),
    dict(name='05_towers_aerial_tints', pos=[float(tc[0] + 300), 260.0, float(tc[2] + 220)], target=[float(tc[0]), 40.0, float(tc[2])], lens=28),
    street_cam('06_shopfronts_' + shopiest, C(shopiest), 14, 28, lens=24, look_h=C(shopiest)[1] - 2 if REP[shopiest]['height_m'] < 12 else REP[shopiest]['bbox_min'][1] + 4),
    street_cam('07_residential_' + resi, C(resi), 40, 80, lens=26, look_h=float(REP[resi]['bbox_min'][1] + 0.45 * REP[resi]['height_m'])),
    dict(name='08_district_aerial', pos=[520.0, 520.0, 420.0], target=[-60.0, 0.0, -80.0], lens=26),
]
cfg = dict(tiles=['b01', 'b11', 'b21'], context_tiles=['b02', 'b12'], ground=['g01', 'g11', 'g21', 'g02', 'g12'], roads=['midtown', 'soho'], hospital=True,
           res=[960, 540], samples=16, out='/home/claude/agents/buildings/renders/v3')
import os; os.makedirs(cfg['out'], exist_ok=True)
for i, s in enumerate(shots):        # one Blender process per shot (low peak memory)
    json.dump(dict(cfg, shots=[s]), open(f"/home/claude/agents/buildings/cache/render_cfg_v3_{i:02d}.json", 'w'), indent=1)
for s in shots: print(s)
