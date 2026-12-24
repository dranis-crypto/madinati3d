# exact terrain height lookup on the corrected g02/g12 triangles (barycentric, grid-indexed)
import numpy as np
class Terrain:
    def __init__(s, path='/home/claude/agents/buildings/docklands/cache/terrain.npz', cell=10.0):
        s.T = np.load(path)['tri'].astype(np.float64); s.cell = cell
        lo = s.T[:, :, [0, 2]].min(1); hi = s.T[:, :, [0, 2]].max(1)
        s.o = lo.min(0); s.grid = {}
        for i, (a, b) in enumerate(zip(((lo - s.o) // cell).astype(int), ((hi - s.o) // cell).astype(int))):
            for gx in range(a[0], b[0] + 1):
                for gz in range(a[1], b[1] + 1): s.grid.setdefault((gx, gz), []).append(i)
    def h(s, x, z):
        k = (int((x - s.o[0]) // s.cell), int((z - s.o[1]) // s.cell))
        for i in s.grid.get(k, []):
            t = s.T[i]; a, b, c = t[:, [0, 2]]
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12: continue
            l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (z - c[1])) / d; l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (z - c[1])) / d; l3 = 1 - l1 - l2
            if min(l1, l2, l3) >= -1e-7: return l1 * t[0, 1] + l2 * t[1, 1] + l3 * t[2, 1]
        return np.nan
    def hs(s, pts): return np.array([s.h(x, z) for x, z in pts])
