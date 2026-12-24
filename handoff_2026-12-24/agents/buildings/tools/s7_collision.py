# Stage 7: simple box collision proxies for the replaced buildings -> out/midtown_buildings_col.glb
# Per building: height raster (0.5 m cells) of the real source shell in the building's main-axis frame, merged into <= 4 height
# levels, each level covered by greedy maximal rectangles that lie inside the shell (no box over courtyards, lanes or roads).
# Every box = one glTF node (translation + Y rotation, NO scale) with an 8-vertex box mesh centred on the node; size = mesh AABB.
# Boxes go from 1.5 m below the lowest shell point to the level height. Checked: no box on the road footprint / hospital site.
import sys, json, pickle, math, collections, numpy as np, shapely, shapely.wkb, glob
import pygltflib as GL
from shapely.geometry import Polygon
from shapely.ops import unary_union
R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
IDS = json.load(open('/home/claude/agents/buildings/cache/replaced_ids.json'))
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))])
NOGO = shapely.unary_union([ROAD.buffer(-0.05), shapely.box(-10, -190, 66, -110)]); shapely.prepare(NOGO)
CELL = 0.5; MAXLEV = 3; MINCELLS = 12; MAXBOX = 16   # rectangles smaller than 3 m2 are ignored (masts, slivers); <= 16 boxes per building
def max_rect(M):
    """largest all-True axis rectangle in boolean grid M -> (area, r0, c0, r1, c1) (histogram method)"""
    h = np.zeros(M.shape[1], int); best = (0, 0, 0, 0, 0)
    for r in range(M.shape[0]):
        h = np.where(M[r], h + 1, 0); st = []
        for c in range(M.shape[1] + 1):
            cur = h[c] if c < M.shape[1] else 0; start = c
            while st and st[-1][1] >= cur:
                s, hh = st.pop(); a = hh * (c - s)
                if a > best[0]: best = (a, r - hh + 1, s, r + 1, c)
                start = s
            st.append((start, cur))
    return best
def boxes_for(bid):
    tri = R[bid]['tri']; base = float(tri[:, :, 1].min()) - 1.5
    outline = unary_union([Polygon(t[:, [0, 2]]) for t in tri if Polygon(t[:, [0, 2]]).area > 1e-4])
    mrr = outline.minimum_rotated_rectangle; cc = np.array(mrr.exterior.coords)
    e1, e2 = cc[1] - cc[0], cc[2] - cc[1]; ev = e1 if np.linalg.norm(e1) >= np.linalg.norm(e2) else e2; ang = math.atan2(ev[1], ev[0])
    ca, sa = math.cos(ang), math.sin(ang)
    to_l = lambda xz: np.c_[xz[:, 0] * ca + xz[:, 1] * sa, -xz[:, 0] * sa + xz[:, 1] * ca]        # world xz -> local (u along main axis)
    to_w = lambda uv: np.c_[uv[:, 0] * ca - uv[:, 1] * sa, uv[:, 0] * sa + uv[:, 1] * ca]
    L = to_l(tri.reshape(-1, 3)[:, [0, 2]]).reshape(-1, 3, 2); lo = L.reshape(-1, 2).min(0) - CELL; hi = L.reshape(-1, 2).max(0) + CELL
    nu, nv = int(np.ceil((hi[0] - lo[0]) / CELL)), int(np.ceil((hi[1] - lo[1]) / CELL))
    H = np.full((nv, nu), -1e9)
    uc = lo[0] + (np.arange(nu) + 0.5) * CELL; vc = lo[1] + (np.arange(nv) + 0.5) * CELL
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); upf = np.abs(n[:, 1]) / (np.linalg.norm(n, axis=1) + 1e-12) > 0.3     # roofs (winding-independent; max height wins)
    for T2, T3 in zip(L[upf], tri[upf]):       # rasterise roof (up-facing) triangles: top height per cell
        a, b, c = T2; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-9: continue
        i0, i1 = np.searchsorted(uc, [T2[:, 0].min(), T2[:, 0].max()]); j0, j1 = np.searchsorted(vc, [T2[:, 1].min(), T2[:, 1].max()])
        if i1 <= i0 or j1 <= j0: continue
        U, V = np.meshgrid(uc[i0:i1], vc[j0:j1])
        l1 = ((b[1] - c[1]) * (U - c[0]) + (c[0] - b[0]) * (V - c[1])) / d; l2 = ((c[1] - a[1]) * (U - c[0]) + (a[0] - c[0]) * (V - c[1])) / d; l3 = 1 - l1 - l2
        ins = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6); y = l1 * T3[0, 1] + l2 * T3[1, 1] + l3 * T3[2, 1]
        sub = H[j0:j1, i0:i1]; H[j0:j1, i0:i1] = np.where(ins, np.maximum(sub, y), sub)
    occ = H > base + 2.0
    if not occ.any(): return [], outline
    # height levels: cluster roof heights (area weighted) so that <= MAXLEV levels remain; a level's height = max in its cluster
    hs = np.sort(np.unique(np.round(H[occ], 1))); cl = [[hs[0]]]
    tol = 2.5
    while True:
        cl = [[hs[0]]]
        for v in hs[1:]:
            if v - cl[-1][0] <= tol: cl[-1].append(v)
            else: cl.append([v])
        if len(cl) <= MAXLEV: break
        tol *= 1.5
    lev = [max(c) for c in cl]; out = []
    prev_top = base
    for k, top in enumerate(lev):
        thr = cl[k][0] - 0.06              # levels are rounded to 0.1 m
        M = (H >= thr) & occ               # everything at least this high: box band [prev_top, top]
        covered = 0; tot = M.sum()
        while M.sum() >= MINCELLS and covered < 0.95 * tot and len(out) < MAXBOX:
            a, r0, c0, r1, c1 = max_rect(M)
            if a < MINCELLS: break
            M[r0:r1, c0:c1] = False; covered += a
            u0, u1 = lo[0] + c0 * CELL + 0.05, lo[0] + c1 * CELL - 0.05; v0, v1 = lo[1] + r0 * CELL + 0.05, lo[1] + r1 * CELL - 0.05
            cw = to_w(np.array([[(u0 + u1) / 2, (v0 + v1) / 2]]))[0]
            out.append(dict(c=[float(cw[0]), (prev_top + top) / 2, float(cw[1])], size=[u1 - u0, top - prev_top, v1 - v0], yaw=ang,
                            poly=Polygon(to_w(np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]])))))
            out[-1]['poly0'] = out[-1]['poly']; out[-1]['size0'] = list(out[-1]['size'])
        prev_top = top
    return out, outline
nodes = []; meshes = []; accs = []; bvs = []; blob = bytearray(); rep = {}; bad = []
UNIT = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], np.float32)
IDX = np.array([0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5], np.uint16)
def add(arr, target, comp, typ, mm=False):
    while len(blob) % 4: blob.append(0)
    off = len(blob); blob.extend(arr.tobytes()); bvs.append(GL.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=target))
    a = GL.Accessor(bufferView=len(bvs) - 1, componentType=comp, count=len(arr), type=typ)
    if mm: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
    accs.append(a); return len(accs) - 1
ia = add(IDX, GL.ELEMENT_ARRAY_BUFFER, GL.UNSIGNED_SHORT, GL.SCALAR)
roots = []
for bid in IDS:
    bx, outline = boxes_for(bid); kids = []
    cover = unary_union([b['poly'] for b in bx]).area / max(outline.area, 1e-6) if bx else 0
    for k, b in enumerate(bx):
        sh = 0.0
        while NOGO.intersects(b['poly']) and sh < 0.6:          # near the road: shrink the box until it is clear (max 0.6 m per side)
            sh += 0.1; b['poly'] = b['poly0'].buffer(-sh, join_style='mitre'); b['size'][0] = b['size0'][0] - 2 * sh; b['size'][2] = b['size0'][2] - 2 * sh
        if b['size'][0] < 0.5 or b['size'][2] < 0.5: continue              # slivers (one raster cell wide): not worth a box
        if NOGO.intersects(b['poly']): bad.append((bid, k)); continue
        P = (UNIT * np.array(b['size'], np.float32)).astype(np.float32)
        pa = add(P, GL.ARRAY_BUFFER, GL.FLOAT, GL.VEC3, True)
        meshes.append(GL.Mesh(name=f'COL_{bid}_{k}', primitives=[GL.Primitive(attributes=GL.Attributes(POSITION=pa), indices=ia)]))
        q = [0.0, math.sin(-b['yaw'] / 2), 0.0, math.cos(-b['yaw'] / 2)]     # glTF: rotation about +Y; local u axis -> world (cos, sin) in x/z
        nodes.append(GL.Node(name=f'COL_{bid}_{k}', mesh=len(meshes) - 1, translation=b['c'], rotation=q)); kids.append(len(nodes) - 1)
    nodes.append(GL.Node(name=f'COL_{bid}', children=kids)); roots.append(len(nodes) - 1)
    rep[bid] = dict(boxes=len(kids), footprint_cover=round(cover, 3))
g = GL.GLTF2(asset=GL.Asset(generator='Madinati3D buildings pipeline (collision proxies)', version='2.0'), scene=0, scenes=[GL.Scene(nodes=roots)],
             nodes=nodes, meshes=meshes, accessors=accs, bufferViews=bvs, buffers=[GL.Buffer(byteLength=len(blob))],
             extras=dict(note='Box collision proxies for the buildings replaced by midtown_buildings.glb. One node per box: translation + Y rotation, no scale; box size = mesh AABB. Not for rendering.'))
g.set_binary_blob(bytes(blob)); g.save_binary('/home/claude/agents/buildings/out/midtown_buildings_col.glb')
json.dump(rep, open('/home/claude/agents/buildings/cache/collision_report.json', 'w'), indent=0)
nb = [v['boxes'] for v in rep.values()]; cv = [v['footprint_cover'] for v in rep.values()]
print('buildings', len(rep), 'boxes', sum(nb), 'max/bldg', max(nb), 'rejected (road/hospital)', bad, 'cover min/median', min(cv), np.median(cv), 'zero-box', [b for b, v in rep.items() if not v['boxes']])
