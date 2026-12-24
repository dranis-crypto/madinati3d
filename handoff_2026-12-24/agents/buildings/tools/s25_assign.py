# Stage 2.5: neighbour-aware wall finish + curtain-wall tint (art direction 2026-12-23: "neighbours differ").
#  - walls: buildings whose real outlines are closer than WALL_D (touching or across a lane) get different finishes,
#    inside the finishes allowed for their style; conflict-minimising colouring (DSatur order + local search),
#    the old seeded pick is the tie-break so the mix stays varied.
#  - tower glass: every curtain-wall building gets blue / silver / dark bronze-green; pairs closer than TINT_D are penalised
#    by proximity (closer = worse), so neighbouring towers differ.
# Output: cache/assign.json {id: {wall, curtain?}} + a printed conflict report.
import os, sys, json, pickle, itertools, numpy as np
os.environ['NO_ASSIGN'] = '1'
sys.path.insert(0, '/home/claude/agents/buildings/tools')
import s3_generate as S
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
WALL_D, TINT_D = 8.0, 160.0
R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
ids = sorted(R); sty = {}; outl = {}
for b in ids:
    tri = R[b]['tri']; h = float(np.ptp(tri[:, :, 1]))
    sty[b] = S.choose_style(R[b]['entry'], h, R[b]['entry']['area_m2'], b)
    outl[b] = unary_union([Polygon(t[:, [0, 2]]).buffer(0.05) for t in tri if Polygon(t[:, [0, 2]]).area > 1e-4])
ALLOWED = {'resi': ['tile', 'plaster', 'concrete'], 'grid': ['stone', 'concrete'], 'garage': ['concrete'],
           'curtain': ['stone', 'concrete', 'tile'], 'punched': ['stone', 'tile', 'concrete', 'plaster'], 'ribbon': ['stone', 'tile', 'concrete', 'plaster']}
tree = STRtree([outl[b] for b in ids])
def nbrs(D):
    E = {b: {} for b in ids}
    for i, b in enumerate(ids):
        for j in tree.query(outl[b].buffer(D)):
            c = ids[j]
            if c != b: d = outl[b].distance(outl[c]); E[b][c] = d if d < D else None
        E[b] = {c: d for c, d in E[b].items() if d is not None}
    return E
def colour(nodes, opts, E, pref, w, iters=4000, seed=1):
    """minimise sum of w(d) over same-colour neighbour pairs; returns dict"""
    order = sorted(nodes, key=lambda b: -len(E[b])); col = {}
    for b in order:      # greedy, most-constrained first
        cost = {o: sum(w(d) for c, d in E[b].items() if col.get(c) == o) + (0 if o == pref[b] else 1e-3) for o in opts[b]}
        col[b] = min(cost, key=cost.get)
    rng = np.random.default_rng(seed)
    def bc(b, o): return sum(w(d) for c, d in E[b].items() if c in col and col[c] == o)
    for _ in range(iters):    # local search: move a conflicting node to its cheapest option
        bad = [b for b in nodes if bc(b, col[b]) > 0]
        if not bad: break
        b = bad[int(rng.integers(len(bad)))]
        cost = {o: bc(b, o) + rng.random() * 1e-3 for o in opts[b]}
        col[b] = min(cost, key=cost.get)
    return col
# ---- walls
Ew = nbrs(WALL_D)
opts = {b: ALLOWED[sty[b]['style']] for b in ids}
pref = {b: sty[b]['wall'] if sty[b]['wall'] in opts[b] else opts[b][0] for b in ids}
walls = colour(ids, opts, Ew, pref, lambda d: 1.0)
wc = [(a, c, round(d, 1)) for a in ids for c, d in Ew[a].items() if a < c and walls[a] == walls[c]]
# ---- tower tints
cw = [b for b in ids if sty[b]['style'] == 'curtain']
_Et = nbrs(TINT_D); Et = {b: {c: d for c, d in _Et[b].items() if c in cw} for b in cw}
wt = lambda d: (1 - d / TINT_D) ** 3 + 1e-3
def tcost(col): return sum(wt(d) for a in cw for c, d in Et[a].items() if a < c and col[a] == col[c])
tints = min((colour(cw, {b: list(S.CURTAIN_KEYS) for b in cw}, Et, {b: sty[b]['curtain'] for b in cw}, wt, seed=k) for k in range(40)), key=tcost)
tc = [(a, c, round(d, 1)) for a in cw for c, d in Et[a].items() if a < c and tints[a] == tints[c]]
out = {b: dict(wall=walls[b]) for b in ids}
for b in cw: out[b]['curtain'] = tints[b]
json.dump(out, open('/home/claude/agents/buildings/cache/assign.json', 'w'), indent=0)
import collections
print('walls', collections.Counter(walls.values()), 'neighbour pairs', sum(len(v) for v in Ew.values()) // 2, 'same-finish neighbour pairs left', len(wc), wc[:20])
print('curtain buildings', len(cw), collections.Counter(S.CURTAIN_NAMES[t] for t in tints.values()))
print('same-tint tower pairs within', TINT_D, 'm:', len(tc), 'closest', sorted(tc, key=lambda x: x[2])[:8])
nn = {b: min([outl[b].distance(outl[c]) for c in cw if c != b and tints[c] == tints[b]] or [1e9]) for b in cw}
print('nearest same-tint tower distance per tower: min', round(min(nn.values()), 1), 'median', round(float(np.median(list(nn.values()))), 1))
print('b01516', sty.get('b01516', {}).get('style'), out.get('b01516'))
