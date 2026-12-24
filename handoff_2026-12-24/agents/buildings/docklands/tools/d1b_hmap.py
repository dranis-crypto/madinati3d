import sys, pickle, numpy as np
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools'); from terrain import Terrain
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.plotting import plot_polygon
T = Terrain(); S = pickle.load(open('/home/claude/agents/buildings/docklands/cache/site.pkl', 'rb'))
xs = np.arange(1200, 1692, 3.0); zs = np.arange(-452, 446, 3.0)
H = np.array([[T.h(x, z) for x in xs] for z in zs]); np.save('/home/claude/agents/buildings/docklands/cache/hmap.npy', H)
f, ax = plt.subplots(figsize=(12, 20)); im = ax.imshow(H, extent=(xs[0], xs[-1], zs[-1], zs[0]), cmap='terrain', vmin=2, vmax=12); plt.colorbar(im)
plot_polygon(S['road'].intersection(S['area'].buffer(10)), ax=ax, add_points=False, color='k', alpha=0.15, facecolor='none')
ax.set_aspect('equal'); plt.savefig('/home/claude/agents/buildings/docklands/cache/hmap.png', dpi=60, bbox_inches='tight')
print(np.nanpercentile(H, [1, 5, 50, 95, 99]))
