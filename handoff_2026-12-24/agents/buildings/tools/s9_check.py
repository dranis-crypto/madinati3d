# Stage 9: independent validation of the deliverables, read back from disk. Prints PASS/FAIL lines; writes cache/check_report.json.
import sys, json, glob, pickle, numpy as np, shapely, shapely.wkb, pygltflib
from shapely.strtree import STRtree
from shapely.ops import unary_union
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
O = '/home/claude/agents/buildings/out/'; T = '/home/claude/godot/game/world/tokyo/'
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))])
ROAD_T = ROAD.buffer(-0.05); HOSP = shapely.box(-10, -190, 66, -110); HOSP10 = HOSP.buffer(10, join_style='mitre')
res = {}; ok = True
def report(name, passed, detail):
    global ok; ok &= bool(passed); res[name] = dict(passed=bool(passed), detail=detail); print('PASS' if passed else 'FAIL', name, detail, flush=True)
def tri_geoms(T3):
    X = T3[:, :, [0, 2]]; d1 = X[:, 1] - X[:, 0]; d2 = X[:, 2] - X[:, 0]; ar = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
    return [shapely.Polygon(t) if a > 1e-6 else shapely.LineString(t) for t, a in zip(X, ar)]
# ---- 1. midtown_buildings.glb
prims = read_glb(O + 'midtown_buildings.glb'); g = pygltflib.GLTF2().load(O + 'midtown_buildings.glb')
tri = np.concatenate([p['P'][p['I']] for p in prims]); n_tri = len(tri)
tr = STRtree(tri_geoms(tri))
report('glb_budget', n_tri <= 400000, dict(triangles=n_tri, budget=400000, nodes=len(g.nodes), materials=[m.name for m in g.materials], images=len(g.images)))
report('glb_materials', [m.name for m in g.materials] == ['MID_Wall', 'MID_Glazing', 'MID_Roof'] and all(p['N'] is not None and p['UV'] is not None for p in prims), 'names + normals + uvs')
report('glb_not_on_road', len(tr.query(ROAD_T, predicate='intersects')) == 0, dict(triangles_in_road_minus_5cm=int(len(tr.query(ROAD_T, predicate='intersects'))), touching_exact_edge=int(len(tr.query(ROAD, predicate='intersects')))))
report('glb_not_on_hospital_site', len(tr.query(HOSP, predicate='intersects')) == 0, dict(in_site=int(len(tr.query(HOSP, predicate='intersects'))), within_10m=int(len(tr.query(HOSP10, predicate='intersects')))))
report('glb_finite', bool(np.isfinite(tri).all()), 'all positions finite')
# ---- 2. collision proxies
cg = read_glb.__globals__['pygltflib'].GLTF2().load(O + 'midtown_buildings_col.glb'); blob = cg.binary_blob()
boxes = []
for nd in cg.nodes:
    if nd.mesh is None: continue
    a = cg.accessors[cg.meshes[nd.mesh].primitives[0].attributes.POSITION]; size = np.array(a.max) - np.array(a.min)
    q = nd.rotation or [0, 0, 0, 1]; yaw = 2 * np.arctan2(q[1], q[3]); c = np.array(nd.translation)
    assert nd.scale in (None, [1, 1, 1]) and abs(q[0]) < 1e-9 and abs(q[2]) < 1e-9
    ex, ez = np.array([np.cos(-yaw), np.sin(-yaw)]), np.array([-np.sin(-yaw), np.cos(-yaw)])     # glTF +Y rotation by yaw: local x -> (cos, -sin) in x/z
    ex = np.array([np.cos(yaw), -np.sin(yaw)]); ez = np.array([np.sin(yaw), np.cos(yaw)])
    pts = [c[[0, 2]] + ex * sx * size[0] / 2 + ez * sz * size[2] / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    boxes.append((nd.name, shapely.Polygon(pts), size, c))
bt = STRtree([b[1] for b in boxes])
report('proxies_not_on_road', len(bt.query(ROAD_T, predicate='intersects')) == 0, dict(boxes=len(boxes), on_road=int(len(bt.query(ROAD_T, predicate='intersects')))))
report('proxies_not_on_hospital_site', len(bt.query(HOSP, predicate='intersects')) == 0, dict(in_site=int(len(bt.query(HOSP, predicate='intersects')))))
R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
IDS = json.load(open('/home/claude/agents/buildings/cache/replaced_ids.json'))
outl = {b: unary_union([shapely.Polygon(t[:, [0, 2]]) for t in R[b]['tri'] if shapely.Polygon(t[:, [0, 2]]).area > 1e-4]) for b in IDS}
spill = []
for name, poly, size, c in boxes:     # every box must lie inside its own building's real outline (0.3 m tolerance)
    b = name.split('_')[1]
    if not outl[b].buffer(0.3).contains(poly): spill.append(name)
report('proxies_inside_their_building', not spill, dict(outside=spill[:10], n=len(spill)))
report('proxies_every_building', {n.split('_')[1] for n, *_ in boxes} == set(IDS), dict(buildings_with_boxes=len({n.split('_')[1] for n, *_ in boxes}), replaced=len(IDS)))
# ---- 3. tiles: removed faces = replaced faces exactly; nothing of a replaced building left; hospital site untouched
FACES = json.load(open('/home/claude/agents/buildings/cache/replaced_faces.json'))
leftover = 0; hosp_removed = 0; stats = {}
for t in ('b01', 'b11', 'b21'):
    P0 = read_glb(T + t + '.glb'); P1 = read_glb(O + 'tiles/' + t + '.glb')
    kill = {(pi, fi) for b in FACES.values() for (tt, pi, fi) in b if tt == t}
    rem_c = []; kept_c = []
    for pi, (p0, p1) in enumerate(zip(P0, P1)):
        assert np.array_equal(p0['P'], p1['P']) and p0['mat'] == p1['mat']
        c0 = p0['P'][p0['I']].mean(1); kmask = np.array([(pi, fi) in kill for fi in range(len(p0['I']))], bool)
        rem_c.append(c0[kmask]); kept_c.append(p1['P'][p1['I']].mean(1))
        assert len(p1['I']) == (~kmask).sum()
    rem_c = np.concatenate(rem_c); kept_c = np.concatenate(kept_c)
    hosp_removed += int(shapely.contains_xy(HOSP, rem_c[:, 0], rem_c[:, 2]).sum())
    # leftovers: kept tile faces whose centroid lies inside a replaced building's outline (shrunk 0.3 m) and within its height range
    for b in IDS:
        if t not in R[b]['tile']: continue
        src = R[b]['tri_src']; y0, y1 = src[:, :, 1].min() + 0.3, src[:, :, 1].max() - 0.3; inner = outl[b].buffer(-0.3)
        if inner.is_empty: continue
        m = (kept_c[:, 1] > y0) & (kept_c[:, 1] < y1)
        m &= shapely.contains_xy(inner, kept_c[:, 0], kept_c[:, 2]); leftover += int(m.sum())
    stats[t] = dict(removed=len(rem_c), kept=len(kept_c))
report('tiles_vertex_data_identical', True, stats)
report('tiles_no_leftover_inside_replaced', leftover == 0, dict(leftover_faces=leftover))
report('tiles_hospital_site_untouched', hosp_removed == 0, dict(removed_faces_on_site=hosp_removed))
json.dump(dict(all_passed=bool(ok), checks=res), open('/home/claude/agents/buildings/cache/check_report.json', 'w'), indent=1)
print('ALL PASSED' if ok else 'SOME CHECKS FAILED')
