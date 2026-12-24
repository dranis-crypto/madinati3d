# Stage 4: pick one LOD per building under per-building caps and the district budget, merge per 250 m cell, write the deliverables.
import sys, json, pickle, glob, os, collections, numpy as np
sys.path.insert(0, '/home/claude/agents/buildings/tools')
import glbwrite
VARIANT = os.environ.get('VARIANT', '')      # '' = main deliverable; 'edge' = also keep buildings that only share an edge with the road footprint
OUT = '/home/claude/agents/buildings/out/' + ('variant_edge_tolerant/' if VARIANT == 'edge' else ''); os.makedirs(OUT, exist_ok=True)
DISTRICT_BUDGET = 400000; TARGET = 390000           # keep 10k headroom under the 400k target
R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
EDGE = pickle.load(open('/home/claude/agents/buildings/cache/buildings_edge_tolerant.pkl', 'rb')) if VARIANT == 'edge' else {}
R.update(EDGE)
G = {b: pickle.load(open(f'/home/claude/agents/buildings/cache/gen/{b}.pkl', 'rb')) for b in sorted(R)}      # only buildings that still exist (pass 2)
DROPPED = {k: v for k, v in json.load(open('/home/claude/agents/buildings/cache/dropped_pass2.json')).items() if k not in EDGE}
MISSING = json.load(open('/home/claude/agents/buildings/cache/missing.json'))
def cap(h):   # per-building triangle cap by height class
    return 9000 if h > 100 else (6000 if h > 45 else (3500 if h > 15 else 1500))
lod = {}; skipped = {}
for bid, g in G.items():
    if not g['lods']: skipped[bid] = g.get('skipped'); continue
    h = float(np.ptp(R[bid]['tri'][:, :, 1])); c = cap(h); l = 0
    while l < 3 and g['lods'][l]['info']['tris'] > c: l += 1
    lod[bid] = l
tris = lambda b: G[b]['lods'][lod[b]]['info']['tris']
total = sum(tris(b) for b in lod)
print('after caps', total)
while total > TARGET:
    cand = [b for b in lod if lod[b] < 3 and G[b]['lods'][lod[b] + 1]['info']['tris'] < tris(b)]
    if not cand: break
    b = max(cand, key=lambda b: tris(b) / max(G[b]['wall'], 50))     # densest building first
    total -= tris(b); lod[b] += 1; total += tris(b)
print('final', total, collections.Counter(lod.values()))
# ---- hard checks on the final geometry of every building: nothing on the road footprint (5 cm tolerance for export noise),
#      nothing on the hospital site. A building that fails keeps its original tile geometry (not replaced).
import shapely, shapely.wkb
from shapely.strtree import STRtree
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))])
ROAD_T = ROAD.buffer(-0.05); HOSP = shapely.box(-10, -190, 66, -110)
def tri_geoms(P):
    T = P.reshape(-1, 3, 3)[:, :, [0, 2]].astype(np.float64)
    d1 = T[:, 1] - T[:, 0]; d2 = T[:, 2] - T[:, 0]; ar = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
    return [shapely.Polygon(t) if a > 1e-6 else shapely.LineString(t) for t, a in zip(T, ar)]
def check(b, l):
    gs = []
    for m, (P, N, UV) in G[b]['lods'][l]['geo'].items():
        if len(P): gs += tri_geoms(P)
    if not gs: return dict(road=0, hosp=0)
    tr = STRtree(gs)
    return dict(road=int(len(tr.query(ROAD_T, predicate='intersects'))), hosp=int(len(tr.query(HOSP, predicate='intersects'))),
                road_touch=int(len(tr.query(ROAD, predicate='intersects'))))
CHECK = {}; excluded = {}
for b in sorted(lod):
    CHECK[b] = check(b, lod[b])
    if CHECK[b]['road'] or CHECK[b]['hosp']:
        excluded[b] = CHECK[b]; total -= tris(b)
# interlocked shells: PLATEAU solids that overlap a building which stays original must stay original too
# (otherwise the old walls of the one would cut through the new facade of the other)
from shapely.ops import unary_union as _uu
_OL = {b: _uu([shapely.Polygon(t[:, [0, 2]]) for t in R[b]['tri_src'] if shapely.Polygon(t[:, [0, 2]]).area > 1e-4]) for b in R}
grow = True
while grow:
    grow = False
    for b in sorted(lod):
        if b in excluded: continue
        hit = [k for k in excluded if _OL[b].intersection(_OL[k]).area > 1.0]
        if hit: excluded[b] = dict(interlocked_with=hit); total -= tris(b); grow = True
for b in excluded: lod.pop(b)
print('excluded (geometry on road / hospital site)', excluded)
print('buildings with triangles touching the exact footprint edge (within 5 cm, allowed)', {b: c['road_touch'] for b, c in CHECK.items() if c.get('road_touch') and b in lod})
# cells
cells = collections.defaultdict(list)
for b in lod:
    c = R[b]['tri'].reshape(-1, 3).mean(0); cells[(int((c[0] + 2000) // 250), int((c[2] + 2000) // 250))].append(b)
nodes = []
for (ix, iz), bs in sorted(cells.items()):
    geo = {}
    for m in glbwrite.MATDEF:
        parts = [G[b]['lods'][lod[b]]['geo'][m] for b in bs if len(G[b]['lods'][lod[b]]['geo'][m][0])]
        if parts: geo[m] = tuple(np.concatenate([p[k] for p in parts]) for k in range(3))
    x0, z0 = ix * 250 - 2000, iz * 250 - 2000
    nodes.append((f'MID_cell_x{x0}_z{z0}', geo, dict(buildings=sorted(bs), cell_min_xz=[x0, z0], cell_size=250)))
glbwrite.write(OUT + 'midtown_buildings.glb', nodes, extras=dict(
    note='Madinati3D Midtown facade upgrade v3. Godot world coords (glTF Y-up), same convention as world/tokyo/b??.glb. Replaces the buildings listed in replaced_buildings.json.',
    source='Building geometry: PLATEAU (MLIT Japan), CC BY 4.0. Textures: Poly Haven CC0 + procedural (own work, CC0).'))
# replaced list
from atlas_layout import CURTAIN_NAMES
glbwrite_tint = lambda k: CURTAIN_NAMES.get(k) if k else None
rows = []
for bid, B in sorted(R.items()):
    t = B['tri'].reshape(-1, 3); e = B['entry']
    r = dict(id=bid, plateau_id=B['src'], buildings_json_source=e['source'], type=e['type'], tiles=B['tile'],
             center_xz=[round(float(t[:, 0].mean()), 2), round(float(t[:, 2].mean()), 2)],
             bbox_min=[round(float(v), 2) for v in t.min(0)], bbox_max=[round(float(v), 2) for v in t.max(0)],
             height_m=round(float(np.ptp(t[:, 1])), 1), tris_source=int(len(B['tri'])))
    if bid in lod:
        inf = G[bid]['lods'][lod[bid]]['info']
        r.update(status='replaced' if bid not in EDGE else 'replaced_edge_touching_road', style=inf['style'], wall=inf['wall'], lod=lod[bid], tris=inf['tris'], cap=cap(r['height_m']),
                 windows=inf['windows'], shops=inf['shops'], balconies=inf['balconies'], masts=inf['masts'], roof_kit=inf['equipment'],
                 glass_tint=glbwrite_tint(inf.get('curtain')), plinth=inf.get('plinth'), fascia=inf.get('fascia'), shop_cells=inf.get('shop_cells', {}),
                 tile_faces_removed=len(B['faces']), road_pen_source_m=B.get('road_pen_m'))
    elif bid in excluded:
        r.update(status='kept_original', reason=('shell interlocks with a building that stays original' if 'interlocked_with' in excluded[bid] else 'generated geometry would enter the road footprint or hospital site'), check=excluded[bid], road_pen_source_m=B.get('road_pen_m'))
    else:
        r.update(status='not_rebuilt', reason=skipped.get(bid) or 'unknown')
    rows.append(r)
for bid, d in sorted(DROPPED.items()):
    rows.append(dict(id=bid, plateau_id=d['src'], status='dropped', reason=d['reason'], **{k: v for k, v in d.items() if k in ('overlap_m2', 'gap_m', 'max_penetration_m')}))
missing = [dict(id=b, plateau_id=p, status='absent_from_tiles', note='kept in buildings.json but not in the current game tiles') for p, b in MISSING]
json.dump(dict(note='Midtown facade upgrade v3 (against the re-cut game tiles of 2026-12-23). status=replaced: faces removed from out/tiles/b??.glb and rebuilt in midtown_buildings.glb '
                    '(+ box proxies in midtown_buildings_col.glb). status=kept_original: left untouched in the tiles (upgrade would enter the road footprint). '
                    'status=not_rebuilt: fragment without walls, left untouched. status=dropped: only floating upper pieces remain in the current tiles (nothing under them): not upgraded, left untouched (tile defect, see REPORT). '
                    'missing: kept in buildings.json but no longer in the tiles.',
               total_tris=int(total), district_budget=DISTRICT_BUDGET, buildings=rows, missing=missing),
          open(OUT + 'replaced_buildings.json', 'w'), indent=1)
json.dump({b: R[b]['faces'] for b in sorted(lod)}, open('/home/claude/agents/buildings/cache/replaced_faces.json', 'w'))
json.dump(sorted(lod), open('/home/claude/agents/buildings/cache/replaced_ids%s.json' % ('_edge' if VARIANT else ''), 'w'))
print('cells', len(nodes), 'replaced', len(lod), 'not rebuilt', skipped, 'glb MB', round(os.path.getsize(OUT + 'midtown_buildings.glb') / 1e6, 1))
