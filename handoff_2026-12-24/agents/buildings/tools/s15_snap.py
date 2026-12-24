# Stage 1.5: keep the rebuilt shells off the road footprint.
# Some kept PLATEAU shells reach 5 cm - 1.1 m into the road footprint (cut_glb tolerates small overlaps). The rebuilt building must not:
# every shell vertex inside / within 6 cm of the footprint is moved to the nearest point >= 8 cm outside it (xz only, height kept);
# triangles that still cross the footprint (road corners) are split 1->4 and snapped again (max 4 rounds).
# Moves larger than MAXMOVE are not done: such a building stays original (reported by s4).
# In:  cache/buildings.pkl (stage 1)   Out: same file, 'tri' snapped, 'tri_src' = original, 'snap_m' = largest move
import glob, pickle, numpy as np, shapely, shapely.wkb
from shapely.strtree import STRtree
P = '/home/claude/agents/buildings/cache/buildings.pkl'
R = pickle.load(open(P, 'rb'))
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))])
NEAR = ROAD.buffer(0.06); OUTB = ROAD.buffer(0.08).boundary; RT = ROAD.buffer(-0.01)
shapely.prepare(NEAR); shapely.prepare(RT)
MAXMOVE = 1.2
def snap(tri):
    V = tri.reshape(-1, 3).copy(); inside = shapely.contains_xy(NEAR, V[:, 0], V[:, 2]); mv = 0.0
    for i in np.flatnonzero(inside):
        p = shapely.Point(V[i, 0], V[i, 2]); q = OUTB.interpolate(OUTB.project(p))
        d = p.distance(q); mv = max(mv, d); V[i, 0], V[i, 2] = q.x, q.y
    return V.reshape(-1, 3, 3), mv
def crossing(tri):
    T = tri[:, :, [0, 2]]; return np.array([RT.intersects(shapely.LineString(np.r_[t, t[:1]])) for t in T], bool)
def split4(t):
    a, b, c = t; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return [np.array(x) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]
rep = {}
for bid, B in R.items():
    src = B.get('tri_src', B['tri']); B['tri_src'] = src
    x0, z0 = src[:, :, [0, 2]].reshape(-1, 2).min(0); x1, z1 = src[:, :, [0, 2]].reshape(-1, 2).max(0)
    if not NEAR.intersects(shapely.box(x0, z0, x1, z1)) or not shapely.contains_xy(NEAR, src[:, :, 0].ravel(), src[:, :, 2].ravel()).any() and not crossing(src).any():
        B['tri'] = src; B['snap_m'] = 0.0; continue
    tri, mv = snap(src); rounds = 0
    while rounds < 4:
        bad = crossing(tri)
        if not bad.any(): break
        new = [t for t, b_ in zip(tri, bad) if not b_]
        for t in tri[bad]: new += split4(t)
        tri, m2 = snap(np.array(new)); mv = max(mv, m2); rounds += 1
    left = int(crossing(tri).sum())
    B['tri'] = tri; B['snap_m'] = round(float(mv), 3); B['snap_left'] = left
    # parts (welded connectivity) must be recomputed by s3 (remap_parts does it from 'tri'); stage-1 parts index the old list
    B['parts'] = [np.arange(len(tri))] if len(B['parts']) <= 1 else B['parts'] if len(tri) == len(src) else [np.arange(len(tri))]
    rep[bid] = (B['snap_m'], len(src), len(tri), left)
pickle.dump(R, open(P, 'wb'))
for k, v in sorted(rep.items(), key=lambda x: -x[1][0]): print(k, 'max move m', v[0], 'tris', v[1], '->', v[2], 'still crossing', v[3])
print('snapped', len(rep), 'over MAXMOVE', [k for k, v in rep.items() if v[0] > MAXMOVE], 'with crossings left', [k for k, v in rep.items() if v[3]])
