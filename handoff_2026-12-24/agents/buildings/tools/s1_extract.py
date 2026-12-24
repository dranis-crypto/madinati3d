# Stage 1: extract the kept Midtown PLATEAU buildings from the game tiles b01/b11/b21 (read-only).
#  - every tile triangle gets its PLATEAU building id: a face belongs to the building that owns all 3 of its vertices
#    in the LOD2 OBJ (vertex multimap at 1 cm); the tiles weld neighbouring buildings together, so pure connectivity
#    would merge whole blocks.
#  - inside one building, faces are split again by welded connectivity (main mass, separate masts, detached parts).
# Output: cache/buildings.pkl  {id: dict(entry, parts=[tri arrays (n,3,3) glTF coords], mats)}
import sys, json, pickle, collections, numpy as np
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import box, Polygon
T = '/home/claude/godot/game/world/tokyo/'; ORG = json.load(open('/home/claude/plateau/origin.json'))
HOSP_SITE = box(-10, -190, 66, -110)          # hospital site (Godot x -10..66, z -190..-110): never touched
B = json.load(open('/home/claude/agents/design/buildings.json'))['buildings']
keep = {b['source'].split(':', 1)[1]: b for b in B if b['district'] == 'midtown' and b['source'].startswith('plateau') and b['action'] == 'keep'}
# vertex -> owners from the OBJs (KD-tree, 2 cm tolerance: tile vertices sit ~2 mm off the OBJ after export)
from scipy.spatial import cKDTree
OV = []; OO = []
for t in ['01', '11', '21']:
    V = []; cur = '_none'
    for line in open(f'/home/claude/plateau/obj/LOD2/533946{t}/533946{t}_bldg_6677.obj'):
        if line.startswith('v '): V.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('usemtl'): cur = line.split()[1]
        elif line.startswith('f '):
            ids = [int(a.split('/')[0]) - 1 for a in line.split()[1:]]
            for i in ids:
                x, y, z = V[i]; OV.append((x - ORG['x'], z - ORG['z'], -(y - ORG['y']))); OO.append(f'533946{t}:{cur}')
OV = np.array(OV); OO = np.array(OO, dtype=object); OTREE = cKDTree(OV)
print('obj face-vertices', len(OV), flush=True)
out = {}; stats = collections.Counter(); tile_faces = {}; UP = []
for t in ['b01', 'b11', 'b21']:
    prims = read_glb(T + t + '.glb')
    for pi, p in enumerate(prims):
        nb = OTREE.query_ball_point(p['P'], 0.02)
        vo = [set(OO[n]) for n in nb]
        Pf = p['P'][p['I']]; nrm = np.cross(Pf[:, 1] - Pf[:, 0], Pf[:, 2] - Pf[:, 0]); ln = np.linalg.norm(nrm, axis=1) + 1e-12; upf = (nrm[:, 1] / ln > 0.9) & (ln > 1e-3)
        for fi, f in enumerate(p['I']):
            s = vo[f[0]] & vo[f[1]] & vo[f[2]]
            if not s: stats['no_owner'] += 1; continue
            if upf[fi]: UP.append((Pf[fi], sorted(s)[0]))
            stats['ambiguous' if len(s) > 1 else 'ok'] += 1
            hit = [o for o in s if o in keep]
            if not hit: continue
            o = sorted(hit)[0]
            d = out.setdefault(o, dict(tri=[], mat=[], uv=[], tile=set(), faces=[]))
            d['tri'].append(p['P'][f]); d['mat'].append(p['mat']); d['uv'].append(p['UV'][f]); d['tile'].add(t)
            d['faces'].append((t, pi, fi))           # exact face address in the game tile (tile, primitive, triangle) for the index-only cut
print(stats)
res = {}
for o, d in out.items():
    tri = np.array(d['tri']); key = np.round(tri.reshape(-1, 3) * 100).astype(np.int64)
    _, w = np.unique(key, axis=0, return_inverse=True); w = w.ravel().reshape(-1, 3); n = w.max() + 1
    nc, lab = connected_components(coo_matrix((np.ones(len(w) * 2), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(n, n)), directed=False)
    fl = lab[w[:, 0]]
    parts = [np.flatnonzero(fl == k) for k in np.unique(fl)]
    e = keep[o]; xz = tri.reshape(-1, 3)[:, [0, 2]]
    bb = box(*xz.min(0), *xz.max(0))
    res[e['id']] = dict(entry=e, src=o, tile=sorted(d['tile']), faces=d['faces'], tri=tri, mat=np.array(d['mat']), uv=np.array(d['uv']), parts=parts,
                        hosp=bool(HOSP_SITE.intersects(bb)))
# ---- pass 2 (widened roads): drop buildings that touch the road footprint or float above the ground
import shapely, shapely.wkb
from shapely.ops import unary_union
from scipy.spatial import cKDTree as _KD
import glob as _glob
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(_glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))]); shapely.prepare(ROAD)
print('road footprints', sorted(_glob.glob('/home/claude/roadgen/work/*_footprint.wkb')), round(ROAD.area))
GV = np.concatenate([p['P'] for t in ('g01', 'g11', 'g21') for p in read_glb(T + t + '.glb')]); GT = _KD(GV[:, [0, 2]])
from shapely.strtree import STRtree as _ST
from shapely.geometry import Point as _Pt
UPP = [Polygon(t[:, [0, 2]]) for t, _ in UP]; UPT = _ST(UPP)
DEL = {d['src'] for d in json.load(open('/home/claude/agents/design/buildings_deleted.json'))['buildings']}
KEPT_ALL = {b['source'].split(':', 1)[1] for b in B if b['source'].startswith('plateau')}
def supporter(bid, outline, ymin):
    # which other building's roof lies directly under this one (within 1.5 m below its base)?
    pts = [outline.representative_point()] + [_Pt(*c) for c in list(outline.buffer(-0.8).exterior.coords)[::max(1, len(outline.buffer(-0.8).exterior.coords) // 6)]] if outline.buffer(-0.8).geom_type == 'Polygon' else [outline.representative_point()]
    hits = collections.Counter()
    for pt in pts:
        for k in UPT.query(pt):
            t, own_ = UP[k]
            if own_ != res[bid]['src'] and UPP[k].contains(pt) and ymin - 1.5 <= t[:, 1].max() <= ymin + 0.3: hits[own_] += 1
    return hits.most_common(1)[0][0] if hits else None
dropped = {}
for bid in list(res):
    tri = res[bid]['tri']
    outline = unary_union([Polygon(t[:, [0, 2]]) for t in tri if Polygon(t[:, [0, 2]]).area > 1e-4])
    inner = outline.buffer(-0.1)
    ov = inner.intersection(ROAD).area if not inner.is_empty and ROAD.intersects(inner) else 0.0
    lo = tri.reshape(-1, 3)[np.argmin(tri.reshape(-1, 3)[:, 1])]
    _, gi = GT.query(lo[[0, 2]], k=6); gy = float(GV[gi, 1].min())
    pen = 0.0
    if ov > 0:     # how deep the shell reaches into the road (outer outline only; edge-sharing slivers measure ~0)
        ext = unary_union([Polygon(q.exterior) for q in (outline.geoms if hasattr(outline, 'geoms') else [outline]) if q.geom_type == 'Polygon'])
        ix = ext.intersection(ROAD); pts = []
        for g_ in (ix.geoms if hasattr(ix, 'geoms') else [ix]):
            if hasattr(g_, 'exterior'): pts += list(g_.exterior.coords)
        pen = max([_Pt(q).distance(ext.boundary) for q in pts] or [0.0])
    res[bid]['road_overlap_m2'] = round(float(ov), 3); res[bid]['road_pen_m'] = round(float(pen), 3)
    if pen >= 0.3: dropped[bid] = dict(reason='enters the road footprint', overlap_m2=round(ov, 2), max_penetration_m=round(pen, 2), src=res[bid]['src'])
    elif lo[1] - gy > 2.5:
        ol = outline if outline.geom_type == 'Polygon' else max(outline.geoms, key=lambda g: g.area)
        sp = supporter(bid, ol, float(lo[1]))
        if sp is None: dropped[bid] = dict(reason='floating (no ground contact, nothing under it)', gap_m=round(float(lo[1] - gy), 2), src=res[bid]['src'])
        elif sp in DEL: dropped[bid] = dict(reason='stands on a building that is scheduled for deletion', supporter=sp, gap_m=round(float(lo[1] - gy), 2), src=res[bid]['src'])
        elif sp not in KEPT_ALL: dropped[bid] = dict(reason='stands on a building not in the plan', supporter=sp, gap_m=round(float(lo[1] - gy), 2), src=res[bid]['src'])
        else: res[bid]['on_top_of'] = sp
for bid in dropped: res.pop(bid)
print('dropped', len(dropped), dropped)
json.dump(dropped, open('/home/claude/agents/buildings/cache/dropped_pass2.json', 'w'), indent=1)
missing = [(k, b['id']) for k, b in keep.items() if b['id'] not in res and b['id'] not in dropped]
json.dump(missing, open('/home/claude/agents/buildings/cache/missing.json', 'w'))
print('kept entries', len(keep), 'extracted', len(res), 'missing (not in tiles any more)', missing)
print('touching hospital site', [k for k, v in res.items() if v['hosp']])
print('tris total', sum(len(v['tri']) for v in res.values()), 'parts hist', collections.Counter(min(len(v['parts']), 5) for v in res.values()))
pickle.dump(res, open('/home/claude/agents/buildings/cache/buildings.pkl', 'wb'))
