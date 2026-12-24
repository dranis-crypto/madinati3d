# Stage 6: choose preview cameras on real road centre lines (roads.json), heights from the ground tiles; write the render config.
import sys, json, math, pickle, numpy as np
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
roads = json.load(open('/home/claude/agents/design/roads.json'))['roads']
allb = json.load(open('/home/claude/agents/design/buildings.json'))['buildings']
fps = [Polygon(b['footprint']).buffer(3) for b in allb]; tree = STRtree(fps)
GV = np.concatenate([p['P'] for t in ('g01', 'g11', 'g21') for p in read_glb(f'/home/claude/godot/game/world/tokyo/{t}.glb')])
gtree = cKDTree(GV[:, [0, 2]])
def ground(x, z): _, i = gtree.query((x, z), k=4); return float(GV[i, 1].max())
S = []
for r in roads:
    if r['cls'] not in ('street', 'avenue', 'boulevard', 'local') or r.get('bridge'): continue
    p = np.array([q[:2] for q in r['pts']], float)
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 5))
        for k in range(n): S.append(a + (b - a) * k / n)
S = np.array(S)
def street_cam(name, T, dmin, dmax, prefer=None, lens=24, look_h=None):
    d = np.hypot(*(S - T[[0, 2]]).T); ok = np.flatnonzero((d > dmin) & (d < dmax))
    best = None
    for i in ok:
        x, z = S[i]
        if any(fps[k].contains(Point(x, z)) for k in tree.query(Point(x, z))): continue
        sc = abs(d[i] - (dmin + dmax) / 2)
        if prefer is not None: sc += 30 * (1 - np.dot((S[i] - T[[0, 2]]) / d[i], prefer))
        if best is None or sc < best[0]: best = (sc, x, z)
    _, x, z = best; y = ground(x, z) + 1.7
    return dict(name=name, pos=[float(x), y, float(z)], target=[float(T[0]), float(look_h if look_h is not None else T[1]), float(T[2])], lens=lens)
shots = [
    dict(name='01_hospital_street', pos=[-25.0, ground(-25, -97) + 1.7, -97.0], target=[105.0, 16.0, -150.0], lens=22),
    dict(name='02_hospital_aerial', pos=[230.0, 190.0, 40.0], target=[60.0, 10.0, -150.0], lens=30),
    street_cam('03_east_of_hospital_street', np.array([147.0, 22.0, -150.0]), 35, 70, prefer=np.array([0.0, 1.0]), lens=22),
    street_cam('04_towers_street', np.array([23.6, 45.0, -283.8]), 50, 90, lens=20),
    dict(name='05_towers_aerial', pos=[330.0, 260.0, -180.0], target=[30.0, 40.0, -400.0], lens=28),
    street_cam('06_residential_south_street', np.array([-198.0, 16.0, 474.0]), 30, 60, lens=22),
    street_cam('07_north_street', np.array([130.0, 16.0, -645.0]), 30, 60, lens=22),
    dict(name='08_district_aerial', pos=[520.0, 520.0, 420.0], target=[-60.0, 0.0, -80.0], lens=26),
    dict(name='09_towers_night', pos=[330.0, 260.0, -180.0], target=[30.0, 40.0, -400.0], lens=28, phases=['after_night']),
]
cfg = dict(after_glb='/home/claude/agents/buildings/out/midtown_buildings.glb', tiles=['b01', 'b11', 'b21'], ground=['g01', 'g11', 'g21'], hospital=True,
           shots=shots, res=[1280, 720], samples=24, out='/home/claude/agents/buildings/renders', phases=['before', 'after'],
           replaced_list='/home/claude/agents/buildings/cache/replaced_ids.json')
cfg['res'] = [800, 450]; cfg['samples'] = 10          # modest previews (shared machine)
if len(sys.argv) > 1 and sys.argv[1] == 'variant':      # edge-tolerant variant
    cfg['after_glb'] = '/home/claude/agents/buildings/out/variant_edge_tolerant/midtown_buildings.glb'; cfg['replaced_list'] = '/home/claude/agents/buildings/cache/replaced_ids_edge.json'
    cfg['out'] = '/home/claude/agents/buildings/renders/variant_edge_tolerant'; shots = [s for s in shots if s['name'] in ('05_towers_aerial', '08_district_aerial')]
import os; os.makedirs(cfg['out'], exist_ok=True)
for i, s in enumerate(shots):        # one Blender process per shot (low peak memory)
    c = dict(cfg, shots=[s]); json.dump(c, open(f"/home/claude/agents/buildings/cache/render_cfg_{'v' if cfg['out'].endswith('tolerant') else ''}{i:02d}.json", 'w'), indent=1)
for s in shots: print(s)
