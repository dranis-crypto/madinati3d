# PLATEAU LOD2 OBJ (one usemtl block = one building) -> per-building summary in local metres -> osm/plateau_bldg.json
import json, numpy as np
from scipy.spatial import ConvexHull
ORG = json.load(open('/home/claude/plateau/origin.json'))
out = []
for t in ['00', '01', '02', '10', '11', '12', '20', '21', '22']:
    V = []; cur = '_none'; blocks = {'_none': []}
    for line in open(f'/home/claude/plateau/obj/LOD2/533946{t}/533946{t}_bldg_6677.obj'):
        if line.startswith('v '): V.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('usemtl'): cur = line.split()[1]; blocks.setdefault(cur, [])
        elif line.startswith('f '): blocks[cur].append([int(a.split('/')[0]) - 1 for a in line.split()[1:]])
    V = np.array(V); V[:, 0] -= ORG['x']; V[:, 1] -= ORG['y']; V[:, 2] -= ORG['z']
    groups = []
    for m, F in blocks.items():
        if m != '_none': groups.append((m, F)); continue
        if not F: continue
        from scipy.sparse.csgraph import connected_components
        from scipy.sparse import coo_matrix
        r = []; c = []
        for f in F:
            for k in range(1, len(f)): r.append(f[0]); c.append(f[k])
        k, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(len(V), len(V))), directed=False)
        comp = {}
        for f in F: comp.setdefault(lab[f[0]], []).append(f)
        for i, (cid, FF) in enumerate(comp.items()): groups.append((f'u{i}', FF))
        print('untextured faces', len(F), 'components', len(comp))
    for m, F in groups:
        idx = sorted({i for f in F for i in f}); P = V[idx]
        if len(P) < 4: continue
        roof = 0.0
        for f in F:
            p = V[f]
            for k in range(1, len(p) - 1):
                n = np.cross(p[k] - p[0], p[k + 1] - p[0])
                if n[2] > 0 and n[2] / (np.linalg.norm(n) + 1e-9) > 0.5: roof += n[2] / 2
        try: h = ConvexHull(P[:, :2]); hull = P[h.vertices, :2]; harea = h.volume
        except Exception: continue
        # minimum-area rectangle from hull edges
        best = None
        for i in range(len(hull)):
            e = hull[(i + 1) % len(hull)] - hull[i]; a = np.arctan2(e[1], e[0]); c, s = np.cos(-a), np.sin(-a)
            R = hull @ np.array([[c, -s], [s, c]]).T; w = np.ptp(R[:, 0]); d = np.ptp(R[:, 1])
            if best is None or w * d < best[0]:
                ctr = np.array([(R[:, 0].max() + R[:, 0].min()) / 2, (R[:, 1].max() + R[:, 1].min()) / 2])
                ci, si = np.cos(a), np.sin(a); cw = np.array([ctr[0] * ci - ctr[1] * si, ctr[0] * si + ctr[1] * ci])
                best = (w * d, w, d, a, cw)
        out.append({'src': f'533946{t}:{m}', 'tile': t, 'cx': round(float(best[4][0]), 1), 'cy': round(float(best[4][1]), 1),
                    'w': round(float(best[1]), 1), 'd': round(float(best[2]), 1), 'rot': round(float(np.degrees(best[3])), 1),
                    'zmin': round(float(P[:, 2].min()), 1), 'zmax': round(float(P[:, 2].max()), 1),
                    'roof': round(float(roof), 1), 'hull': round(float(harea), 1),
                    'poly': [[round(float(a), 1), round(float(b), 1)] for a, b in hull]})
    print(t, len(blocks), flush=True)
json.dump(out, open('/home/claude/agents/design/osm/plateau_bldg.json', 'w'))
print('total', len(out))
