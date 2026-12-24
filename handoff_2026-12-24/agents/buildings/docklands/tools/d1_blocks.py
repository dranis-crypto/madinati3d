# D1: buildable blocks in the empty NE = area - road footprint - decks - existing tile buildings; land use per block from the plan lots.
import sys, json, pickle, numpy as np, shapely
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
S = pickle.load(open('cache/site.pkl', 'rb')); T = np.load('cache/terrain.npz')['tri']
DISTRICT_E = 1688.0
AREA = box(1207, -470, DISTRICT_E, 443)
# existing buildings in the cut tiles near the NE edges (anything there must not be overlapped)
EX = []
for t in ('b12', 'b02'):
    for p in read_glb(f'/home/claude/roadint/out/{t}.glb'):
        tri = p['P'][p['I']]; c = tri.mean(1)
        m = (c[:, 0] > 1150) & (c[:, 2] < 500)
        EX += [Polygon(q[:, [0, 2]]) for q in tri[m] if Polygon(q[:, [0, 2]]).area > 1e-3]
EXU = unary_union(EX).buffer(3.0) if EX else Polygon()
free = AREA.difference(S['road'].buffer(1.5)).difference(S['deck'].buffer(3.0)).difference(EXU)
blocks = [g for g in getattr(free, 'geoms', [free]) if g.geom_type == 'Polygon' and g.area > 150]
# terrain per block
TC = T.mean(1)
from shapely import contains_xy
out = []
for k, g in enumerate(sorted(blocks, key=lambda g: (round(g.centroid.y, -1), g.centroid.x))):
    m = contains_xy(g, TC[:, 0], TC[:, 2]); ys = TC[m, 1] if m.any() else np.array([np.nan])
    # roundabout islands: holes of the road footprint that are small and round
    iso = g.area / (g.length ** 2 / (4 * np.pi))
    out.append(dict(id=f'D{k:03d}', poly=g, area=g.area, y_min=float(np.nanmin(ys)), y_max=float(np.nanmax(ys)), y_med=float(np.nanmedian(ys)), compact=float(iso)))
lots = S['lots']
for b in out:
    hits = []
    for L in lots:
        a = Polygon(L['footprint']).buffer(0).intersection(b['poly']).area
        if a > 0.15 * min(b['area'], Polygon(L['footprint']).buffer(0).area): hits.append((L['type'], L['id'], round(a)))
    b['lots'] = sorted(hits, key=lambda x: -x[2])
pickle.dump(dict(blocks=out, existing=EXU), open('cache/blocks.pkl', 'wb'))
print('existing-building exclusion area', round(EXU.area), 'blocks', len(out), 'total m2', round(sum(b['area'] for b in out)))
for b in out: print(b['id'], round(b['area']), 'c', np.round(b['poly'].centroid.coords[0]), 'y', round(b['y_min'], 1), round(b['y_max'], 1), 'cmp', round(b['compact'], 2), b['lots'][:3])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.plotting import plot_polygon
f, ax = plt.subplots(figsize=(14, 22))
plot_polygon(S['road'].intersection(AREA.buffer(30)), ax=ax, add_points=False, color='#aaaaaa', alpha=0.5)
plot_polygon(S['deck'].intersection(AREA.buffer(30)), ax=ax, add_points=False, color='#d06030', alpha=0.35)
for b in out:
    c = 'red' if any(t == 'factory' for t, *_ in b['lots']) else ('green' if any(t in ('lowrise', 'villa') for t, *_ in b['lots']) else ('orange' if b['lots'] else 'steelblue'))
    plot_polygon(b['poly'], ax=ax, add_points=False, color=c, alpha=0.5); ax.text(*b['poly'].representative_point().coords[0], b['id'] + f"\n{b['y_min']:.0f}-{b['y_max']:.0f}", fontsize=5, ha='center')
ax.set_xlim(1190, 1700); ax.set_ylim(-480, 455); ax.invert_yaxis(); ax.set_aspect('equal'); plt.savefig('cache/blocks.png', dpi=70, bbox_inches='tight')
