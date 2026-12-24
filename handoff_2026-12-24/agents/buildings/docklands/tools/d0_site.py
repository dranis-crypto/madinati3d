# D0: site data for the empty Docklands NE (x > 1207, z < 443): road footprint, overhead decks, terrain sampler, lots -> cache/site.pkl + plan png
import sys, json, pickle, glob, numpy as np, shapely, shapely.wkb
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, box
RG = '/home/claude/roadgen/'
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(glob.glob(RG + 'work/*_footprint.wkb'))])
# terrain (corrected tiles): triangles for exact height queries
TER = []
for t in ('g02', 'g12'):
    for p in read_glb(RG + f'out/terrain/{t}.glb'): TER.append(p['P'][p['I']])
TER = np.concatenate(TER); TC = TER.mean(1)
# overhead road decks: road triangles well above the terrain under them
RD = np.concatenate([p['P'][p['I']] for p in read_glb(RG + 'out/docklands_roads.glb')])
tree = cKDTree(TER[:, :, [0, 2]].reshape(-1, 2)); TV = TER.reshape(-1, 3)
c = RD.mean(1); _, gi = tree.query(c[:, [0, 2]], k=3); gy = TV[gi, 1].min(1)
up = c[:, 1] - gy > 2.5
DECK = shapely.unary_union([Polygon(t[:, [0, 2]]).buffer(0.01) for t in RD[up] if Polygon(t[:, [0, 2]]).area > 1e-4]).buffer(1.0)
B = json.load(open('/home/claude/agents/design/buildings.json'))['buildings']
lots = [b for b in B if b['district'] == 'docklands' and b['action'] == 'new' and b['icon_pos'][0] > 1207 and b['icon_pos'][1] < 443]
AREA = box(1207, -470, 1700, 443)
pickle.dump(dict(road=ROAD, deck=DECK, lots=lots, area=AREA), open('cache/site.pkl', 'wb'))
np.savez_compressed('cache/terrain.npz', tri=TER.astype(np.float32))
print('road area in NE', round(ROAD.intersection(AREA).area), 'deck area', round(DECK.intersection(AREA).area), 'lots', len(lots))
for b in lots:
    p = Polygon(b['footprint']).buffer(0)
    print(b['id'], b['type'], round(p.area), 'on road m2', round(p.intersection(ROAD).area, 1), 'under deck m2', round(p.intersection(DECK).area, 1))
# plan image
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.plotting import plot_polygon
f, ax = plt.subplots(figsize=(14, 22))
plot_polygon(ROAD.intersection(AREA.buffer(40)), ax=ax, add_points=False, color='#999999', alpha=0.6)
plot_polygon(DECK.intersection(AREA.buffer(40)), ax=ax, add_points=False, color='#d06030', alpha=0.4)
col = {'factory': 'red', 'warehouse': 'blue', 'lowrise': 'green', 'villa': 'lime', 'fuel': 'orange', 'parking': 'gray', 'car_dealer': 'purple'}
for b in lots:
    p = Polygon(b['footprint']).buffer(0); plot_polygon(p, ax=ax, add_points=False, color=col.get(b['type'], 'brown'), alpha=0.5)
    ax.text(*b['icon_pos'], b['id'] + '\n' + b['type'], fontsize=6, ha='center')
ax.set_xlim(1180, 1710); ax.set_ylim(-480, 460); ax.invert_yaxis(); ax.set_aspect('equal'); ax.grid(True, lw=0.3)
plt.savefig('cache/site_plan.png', dpi=70, bbox_inches='tight')
