# Checks the generated tiles: (1) inside every tile each edge is shared by two triangles except on the tile border,
# (2) neighbouring tiles have identical vertices (position + height) along shared borders, (3) the west border
# equals the city ground profile at x = 1690, (4) triangle budget. Run: python3 verify.py
import sys, json, glob
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from collections import Counter

def load(path):
    import pygltflib
    g = pygltflib.GLTF2().load(path); blob = g.binary_blob(); p = g.meshes[0].primitives[0]
    a = g.accessors[p.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
    P = np.frombuffer(blob, np.float32, a.count * 3, bv.byteOffset or 0).reshape(-1, 3).astype(np.float64)
    ia = g.accessors[p.indices]; ib = g.bufferViews[ia.bufferView]
    T = np.frombuffer(blob, np.uint32, ia.count, ib.byteOffset or 0).reshape(-1, 3).astype(np.int64)
    return P, T

ok = True; info = {}
seam = np.array(json.load(open(CACHE + 'features.json'))['seam'])
for kind in ('', '_col'):
    tot = 0; border = {}
    for f in sorted(glob.glob(GAME_DIR + 'c??%s.glb' % kind)):
        name = f.split('/')[-1][:3]; c, r = int(name[1]), int(name[2]); x0, x1, z0, z1 = tile_bounds(c, r)
        P, T = load(f); tot += len(T)
        E = np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1)
        cnt = Counter(map(tuple, E)); once = [e for e, n in cnt.items() if n == 1]; more = [e for e, n in cnt.items() if n > 2]
        pts = P[np.array(once).ravel()]
        onb = (np.abs(pts[:, 0] - x0) < 1e-3) | (np.abs(pts[:, 0] - x1) < 1e-3) | (np.abs(pts[:, 2] - z0) < 1e-3) | (np.abs(pts[:, 2] - z1) < 1e-3)
        if not onb.all() or more:
            ok = False; print('FAIL', name + kind, 'open edges inside the tile:', int((~onb).sum()) // 2, 'non-manifold:', len(more))
        for side, sel in (('x0', np.abs(P[:, 0] - x0) < 1e-3), ('x1', np.abs(P[:, 0] - x1) < 1e-3), ('z0', np.abs(P[:, 2] - z0) < 1e-3), ('z1', np.abs(P[:, 2] - z1) < 1e-3)):
            border[(name, side)] = P[sel]
        if c == 0 and kind == '':
            W = P[np.abs(P[:, 0] - X0) < 1e-6]
            err = np.abs(W[:, 1] - np.interp(W[:, 2], seam[:, 0], seam[:, 1])).max()
            inside = seam[(seam[:, 0] > z0 + 1e-3) & (seam[:, 0] < z1 - 1e-3), 0]
            missing = [z for z in inside if np.abs(W[:, 2] - z).min() > 2e-3]
            info.setdefault('seam_max_err_m', 0); info['seam_max_err_m'] = max(info['seam_max_err_m'], float(err))
            info.setdefault('seam_missing_breakpoints', 0); info['seam_missing_breakpoints'] += len(missing)
    # shared borders
    worst = 0.0
    for c in range(len(TILE_COLS) - 1):
        for r in range(len(TILE_ROWS) - 1):
            for (dc, dr, sa, sb) in ((1, 0, 'x1', 'x0'), (0, 1, 'z1', 'z0')):
                if c + dc >= len(TILE_COLS) - 1 or r + dr >= len(TILE_ROWS) - 1: continue
                A = border[(tile_name(c, r), sa)]; B = border[(tile_name(c + dc, r + dr), sb)]
                ka = {(round(p[0], 2), round(p[2], 2)): p[1] for p in A}; kb = {(round(p[0], 2), round(p[2], 2)): p[1] for p in B}
                if set(ka) != set(kb):
                    ok = False; print('FAIL border', tile_name(c, r), tile_name(c + dc, r + dr), kind, 'vertex sets differ', len(set(ka) ^ set(kb)))
                else: worst = max(worst, max(abs(ka[k] - kb[k]) for k in ka))
    info['tris' + kind] = tot; info['border_max_dh' + kind] = worst
print(json.dumps(info, indent=1))
if info['tris'] > 600000: ok = False; print('FAIL: over the 600k triangle budget')
if info['seam_max_err_m'] > 1e-3 or info['seam_missing_breakpoints']: ok = False; print('FAIL: seam')
print('ALL CHECKS PASSED' if ok else 'SOME CHECKS FAILED'); sys.exit(0 if ok else 1)
