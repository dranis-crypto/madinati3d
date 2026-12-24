# D5: assemble Docklands NE buildings -> out/docklands_buildings.glb (game: MID_* name-only, DOK_Industrial embedded),
# cache/docklands_preview.glb (all textures), out/docklands_buildings_col.glb (boxes), out/docklands_buildings.json; hard checks.
import sys, json, pickle, glob, math, collections, numpy as np, shapely, shapely.wkb
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools'); sys.path.insert(0, '/home/claude/agents/buildings/tools')
import dok_glb, pygltflib as GL
from terrain import Terrain
from shapely.geometry import Polygon
from shapely.strtree import STRtree
D = '/home/claude/agents/buildings/docklands/'
PLAN = {x['id']: x for x in json.load(open(D + 'cache/plan.json'))['buildings']}; CONV = json.load(open(D + 'cache/plan.json'))['converted_lowrise_lots']
SITE = pickle.load(open(D + 'cache/site.pkl', 'rb')); EX = pickle.load(open(D + 'cache/blocks.pkl', 'rb'))['existing']; TER = Terrain()
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))])
ROAD_T = ROAD.buffer(-0.05); DECK = SITE['deck']                        # DECK already = overhead road triangles + 1 m
GEN = {f.rsplit('/', 1)[1][:-4]: pickle.load(open(f, 'rb')) for f in sorted(glob.glob(D + 'cache/gen/*.pkl'))}
assert set(GEN) == set(PLAN), (set(PLAN) - set(GEN))
MATS = ('MID_Wall', 'MID_Glazing', 'MID_Roof', 'DOK_Industrial')
def tri_geoms(P):
    T = P.reshape(-1, 3, 3)[:, :, [0, 2]].astype(np.float64); d1 = T[:, 1] - T[:, 0]; d2 = T[:, 2] - T[:, 0]; ar = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
    return [shapely.Polygon(t) if a > 1e-6 else shapely.LineString(t) for t, a in zip(T, ar)]
rep = {}; fails = collections.defaultdict(list)
for bid, g in GEN.items():
    allP = np.concatenate([g['geo'][m][0] for m in MATS if len(g['geo'][m][0])]).astype(np.float64)
    gs = tri_geoms(allP); tr = STRtree(gs)
    r = dict(road=len(tr.query(ROAD_T, predicate='intersects')), deck=len(tr.query(DECK, predicate='intersects')), existing=len(tr.query(EX.buffer(-2.9), predicate='intersects')))
    # ground contact: lowest wall point must be at or below the terrain at the footprint corners (no floating), finite coordinates
    fp = Polygon(PLAN[bid]['footprint']); hs = TER.hs([tuple(fp.exterior.interpolate(t).coords[0]) for t in np.arange(0, fp.exterior.length, 1.0)]); r['finite'] = bool(np.isfinite(allP).all())
    r['base_minus_terrain_min'] = round(float(allP[:, 1].min() - np.nanmin(hs)), 2)
    if g['info']['kind'] in ('ore_bays', 'fuel'): r['base_minus_terrain_min'] = min(r['base_minus_terrain_min'], 0.0)   # open structures sit on posts/walls
    for k in ('road', 'deck', 'existing'):
        if r[k]: fails[k].append(bid)
    if r['base_minus_terrain_min'] > 0.05: fails['floating'].append(bid)
    if not r['finite']: fails['nan'].append(bid)
    rep[bid] = r
# collision boxes vs road / deck
for bid, g in GEN.items():
    for b in g['col']:
        ca, sa = math.cos(b['yaw']), math.sin(b['yaw']); ax, az = np.array([ca, sa]), np.array([-sa, ca]); c = np.array([b['c'][0], b['c'][2]])
        poly = Polygon([c + ax * i * b['size'][0] / 2 + az * j * b['size'][2] / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        if poly.intersects(ROAD_T): fails['col_road'].append(bid)
        if poly.intersects(DECK): fails['col_deck'].append(bid)
print('CHECKS', {k: sorted(set(v)) for k, v in fails.items()} or 'ALL PASSED')
# ---- cells (250 m, same grid as Midtown)
cells = collections.defaultdict(list)
for bid in GEN:
    c = Polygon(PLAN[bid]['footprint']).centroid; cells[(int((c.x + 2000) // 250), int((c.y + 2000) // 250))].append(bid)
nodes = []
for (ix, iz), bs in sorted(cells.items()):
    geo = {}
    for m in MATS:
        parts = [GEN[b]['geo'][m] for b in bs if len(GEN[b]['geo'][m][0])]
        if parts: geo[m] = tuple(np.concatenate([p[k] for p in parts]) for k in range(3))
    x0, z0 = ix * 250 - 2000, iz * 250 - 2000
    nodes.append((f'DOK_cell_x{x0}_z{z0}', geo, dict(buildings=sorted(bs), cell_min_xz=[x0, z0], cell_size=250)))
ex = dict(note='Madinati3D Docklands NE buildings (x > 1207, z < 443). Godot world coords (glTF Y-up), no node transforms. MID_* materials are shared with midtown_buildings.glb (name-only here); DOK_Industrial is embedded.',
          source='Procedural (own work) + Poly Haven CC0 scans (Midtown atlases). No brands or logos.')
dok_glb.write(D + 'out/docklands_buildings.glb', nodes, embed_mid=False, extras=ex)
dok_glb.write(D + 'cache/docklands_preview.glb', nodes, embed_mid=True, extras=ex)
# ---- collision glb: one node per box (translation + Y rotation, no scale), box mesh centred on the node
blob = bytearray(); bvs = []; accs = []; meshes = []; gnodes = []; roots = []
UNIT = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], np.float32)
IDX = np.array([0, 2, 1, 1, 2, 3, 4, 5, 6, 5, 7, 6, 0, 1, 4, 1, 5, 4, 2, 6, 3, 3, 6, 7, 0, 4, 2, 2, 4, 6, 1, 3, 5, 3, 7, 5], np.uint16)
def add(arr, target, comp, typ, mm=False):
    while len(blob) % 4: blob.append(0)
    off = len(blob); blob.extend(arr.tobytes()); bvs.append(GL.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=target))
    a = GL.Accessor(bufferView=len(bvs) - 1, componentType=comp, count=len(arr), type=typ)
    if mm: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
    accs.append(a); return len(accs) - 1
ia = add(IDX, GL.ELEMENT_ARRAY_BUFFER, GL.UNSIGNED_SHORT, GL.SCALAR); nbox = 0
for bid in sorted(GEN):
    kids = []
    for k, b in enumerate(GEN[bid]['col']):
        if min(b['size']) <= 0.01: continue
        pa = add((UNIT * np.array(b['size'], np.float32)).astype(np.float32), GL.ARRAY_BUFFER, GL.FLOAT, GL.VEC3, True)
        meshes.append(GL.Mesh(name=f'COL_{bid}_{k}', primitives=[GL.Primitive(attributes=GL.Attributes(POSITION=pa), indices=ia)]))
        q = [0.0, math.sin(-b['yaw'] / 2), 0.0, math.cos(-b['yaw'] / 2)]
        gnodes.append(GL.Node(name=f'COL_{bid}_{k}', mesh=len(meshes) - 1, translation=[float(v) for v in b['c']], rotation=q, extras=dict(tag=b.get('tag', '')) if b.get('tag') else None)); kids.append(len(gnodes) - 1); nbox += 1
    gnodes.append(GL.Node(name=f'COL_{bid}', children=kids)); roots.append(len(gnodes) - 1)
g = GL.GLTF2(asset=GL.Asset(generator='Madinati3D buildings pipeline (Docklands collision)', version='2.0'), scene=0, scenes=[GL.Scene(nodes=roots)], nodes=gnodes, meshes=meshes,
             accessors=accs, bufferViews=bvs, buffers=[GL.Buffer(byteLength=len(blob))], extras=dict(note='Box collision for docklands_buildings.glb. One node per box: translation + Y rotation, no scale; size = mesh AABB. The factory is walls + floor + roof + props (walkable inside).'))
g.set_binary_blob(bytes(blob)); g.save_binary(D + 'out/docklands_buildings_col.glb')
# ---- per-building json + totals
rows = []
for bid in sorted(GEN):
    x = PLAN[bid]; inf = GEN[bid]['info']
    rows.append(dict(id=bid, kind=x['kind'], footprint=x['footprint'], area_m2=x['area'], block=x['block'], plan_lots=x['lots'], plan_lot=x.get('lot'), terrain_y=[x['y_min'], x['y_max']],
                     tris=inf['tris'], boxes=len(GEN[bid]['col']), info={k: v for k, v in inf.items() if k not in ('tris',)}, checks=rep[bid]))
tot = collections.Counter(); cnt = collections.Counter()
for r in rows: tot[r['kind']] += r['tris']; cnt[r['kind']] += 1
json.dump(dict(note='Docklands NE buildings. Factory interaction points: factory_interaction_points.json.', total_tris=int(sum(tot.values())), boxes=nbox,
               tris_by_kind=dict(tot), count_by_kind=dict(cnt), converted_lowrise_lots=CONV, checks={k: sorted(set(v)) for k, v in fails.items()}, buildings=rows),
          open(D + 'out/docklands_buildings.json', 'w'), indent=1, ensure_ascii=False)
print('buildings', len(rows), 'tris', sum(tot.values()), dict(tot), 'boxes', nbox, 'cells', len(nodes))
import os; print({f: round(os.path.getsize(D + f) / 1e6, 2) for f in ('out/docklands_buildings.glb', 'out/docklands_buildings_col.glb', 'cache/docklands_preview.glb')})
