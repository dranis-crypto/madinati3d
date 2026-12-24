# D2: land use + building footprints for the empty Docklands NE.
# buildable = blocks (d1) - canal water (terrain < 5.0 m, +3 m quay margin) ; use per block from the plan lots + location rules;
# footprints = maximal oriented rectangles inside the buildable land (1 m raster in the block's main-axis frame) with setbacks.
# Out: cache/plan.json (buildings: id, kind, footprint, floors/eave, lot ids, block) + cache/plan.png
import sys, json, pickle, math, numpy as np, shapely
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools')
from terrain import Terrain
TER = Terrain(); BL = pickle.load(open('cache/blocks.pkl', 'rb'))['blocks']; S = pickle.load(open('cache/site.pkl', 'rb'))
DIST = Polygon([(1000, -450), (1690, -450), (1690, 1375), (1060, 1375), (1010, 700), (950, 350), (1000, -100), (900, -250)])
H = np.load('cache/hmap.npy'); xs = np.arange(1200, 1692, 3.0); zs = np.arange(-452, 446, 3.0)
wet = [box(x - 1.5, z - 1.5, x + 1.5, z + 1.5) for j, z in enumerate(zs) for i, x in enumerate(xs) if not (H[j, i] >= 5.0)]
WATER = unary_union(wet).buffer(3.0)                                      # canal + quay margin (also NaN = off-terrain)
CANAL = unary_union([g for g in getattr(unary_union(wet), 'geoms', [unary_union(wet)]) if g.area > 2000])   # real canals only (not small pits)
TRADE = box(1470, -90, 1690, 140)
rng = np.random.default_rng(20261223)
def frame(poly):
    m = poly.minimum_rotated_rectangle; c = np.array(m.exterior.coords)
    e1, e2 = c[1] - c[0], c[2] - c[1]; ev = e1 if np.linalg.norm(e1) >= np.linalg.norm(e2) else e2
    return math.degrees(math.atan2(ev[1], ev[0]))
def max_rect(poly, ang, cell=1.0, exclude=None):
    """largest axis rectangle (in the frame rotated by ang) inside poly -> world Polygon, (w, d)"""
    c0 = poly.centroid; P = affinity.rotate(poly, -ang, origin=c0)
    if exclude is not None: P = P.difference(affinity.rotate(exclude, -ang, origin=c0))
    if P.is_empty: return None, (0, 0)
    x0, z0, x1, z1 = P.bounds; nx, nz = int((x1 - x0) / cell) + 1, int((z1 - z0) / cell) + 1
    X, Z = np.meshgrid(x0 + (np.arange(nx) + 0.5) * cell, z0 + (np.arange(nz) + 0.5) * cell)
    M = shapely.contains_xy(P.buffer(-cell * 0.5), X, Z)
    h = np.zeros(nx, int); best = (0, 0, 0, 0, 0)
    for r in range(nz):
        h = np.where(M[r], h + 1, 0); st = []
        for cc in range(nx + 1):
            cur = h[cc] if cc < nx else 0; start = cc
            while st and st[-1][1] >= cur:
                s_, hh = st.pop(); a = hh * (cc - s_)
                if a > best[0]: best = (a, r - hh + 1, s_, r + 1, cc)
                start = s_
            st.append((start, cur))
    a, r0, s0, r1, s1 = best
    if a == 0: return None, (0, 0)
    R = box(x0 + s0 * cell, z0 + r0 * cell, x0 + s1 * cell, z0 + r1 * cell)
    return affinity.rotate(R, ang, origin=c0), ((s1 - s0) * cell, (r1 - r0) * cell)
def shrink_rect(R, ang, dx, dz):
    c = R.centroid; L = affinity.rotate(R, -ang, origin=c); x0, z0, x1, z1 = L.bounds
    if x1 - x0 <= 2 * dx + 4 or z1 - z0 <= 2 * dz + 4: return None
    return affinity.rotate(box(x0 + dx, z0 + dz, x1 - dx, z1 - dz), ang, origin=c)
def split_long(R, ang, maxlen, gap):
    """split a rectangle along its long side into pieces <= maxlen with gaps"""
    c = R.centroid; L = affinity.rotate(R, -ang, origin=c); x0, z0, x1, z1 = L.bounds; w = x1 - x0
    n = max(1, int(math.ceil((w + gap) / (maxlen + gap)))); pw = (w - gap * (n - 1)) / n; out = []
    for k in range(n):
        a = x0 + k * (pw + gap); out.append(affinity.rotate(box(a, z0, a + pw, z1), ang, origin=c))
    return out
def fill(land, ang, setback, gap, min_area, cov=0.6, maxn=6):
    """several maximal rectangles inside land (inset by setback), separated by gap, until coverage cov of land or min_area"""
    L = land.buffer(-setback, join_style='mitre'); out = []; used = 0.0
    if L.is_empty: return out
    for _ in range(maxn):
        ex = unary_union([r.buffer(gap, join_style='mitre') for r in out]) if out else None
        R, (w, d) = max_rect(L, ang, exclude=ex)
        if R is None or R.area < min_area or min(w, d) < 7: break
        out.append(R); used += R.area
        if used > cov * land.area: break
    return out
blds = []; conv = []
def add(kind, poly, block, **kw):
    blds.append(dict(id=f'DK{len(blds):03d}', kind=kind, footprint=[list(map(lambda v: round(v, 2), p)) for p in list(poly.exterior.coords)[:-1]],
                     block=block['id'], lots=[l[1] for l in block['lots']], **kw))
for b in BL:
    land = b['poly'].intersection(DIST).difference(WATER)
    land = max(getattr(land, 'geoms', [land]), key=lambda g: g.area) if not land.is_empty else land
    if land.is_empty or land.area < 180: continue
    types = [t for t, *_ in b['lots']]; lots = b['lots']; c = land.centroid
    d_canal = land.distance(CANAL); ang = frame(land); A = land.area
    # ---- use
    if 'factory' in types: use = 'factory_block'
    elif 'fuel' in types and A > 1200: use = 'fuel'
    elif TRADE.contains(c) or any(t in ('sawmill', 'ore_depot', 'farm_depot') for t in types): use = 'trade_yard'
    elif 'parking' in types and A > 1500: use = 'parking'
    elif d_canal < 40: use = 'port'
    elif 'warehouse' in types: use = 'warehouse'
    elif ('lowrise' in types or 'villa' in types) and (c.y < -150 or c.y > 280 or c.x > 1600): use = 'residential'
    elif 'villa' in types: use = 'villa'
    elif 'lowrise' in types: use = 'office'; conv.append((b['id'], [l for l in lots if l[0] == 'lowrise']))
    else: use = ['warehouse', 'workshop', 'office', 'warehouse'][int(rng.integers(4))] if A > 700 else ('workshop' if A > 350 else 'none')
    b['use'] = use
    # ---- footprints
    if use == 'factory_block':
        fac = unary_union([Polygon(L['footprint']).buffer(0) for L in S['lots'] if L['id'] == 'b00788']).intersection(land)
        car = land.difference(fac.buffer(4))
        R, _ = max_rect(fac, frame(fac)); R = shrink_rect(R, frame(fac), 2.0, 2.0)
        add('factory', R, b, eave=9.0, lot='b00788', ang=frame(fac))
        if car.area > 400:
            car = max(getattr(car, 'geoms', [car]), key=lambda g: g.area); R2, _ = max_rect(car, frame(car)); R2 = shrink_rect(R2, frame(car), 6.0, 5.0)
            if R2 is not None: add('showroom', R2, b, floors=2, lot='b00787', ang=frame(car))
    elif use == 'fuel':
        R, (w, d) = max_rect(land, ang); R = shrink_rect(R, ang, 5.0, 5.0)
        if R is not None: add('fuel', R, b, lot=[l[1] for l in lots if l[0] == 'fuel'][0], ang=ang)
        rest = land.difference(R.buffer(6)) if R is not None else land
        if 'lowrise' in types and rest.area > 600:
            rest = max(getattr(rest, 'geoms', [rest]), key=lambda g: g.area); R2, _ = max_rect(rest, frame(rest)); R2 = shrink_rect(R2, frame(rest), 3, 3)
            if R2 is not None: add('residential', R2, b, floors=3, ang=frame(rest))
    elif use == 'parking':
        R, _ = max_rect(land, ang); R = shrink_rect(R, ang, 4.0, 4.0)
        if R is not None: add('carpark', R, b, floors=2, lot=[l[1] for l in lots if l[0] == 'parking'][0], ang=ang)
    elif use in ('port', 'warehouse', 'trade_yard'):
        R, (w, d) = max_rect(land, ang)
        if R is None: continue
        if use == 'port':        # long quay sheds parallel to the canal, apron on the quay side
            Rs = fill(land, ang, 6.0, 14.0, 400, 0.5, 4)
            for R in Rs:
                for P in split_long(R, ang, 110, 12): add('port_shed', P, b, eave=9.5, ang=ang)
            if not Rs: use = b['use'] = 'workshop'
        elif use == 'trade_yard':
            kind = 'sawmill' if 'sawmill' in types else ('produce_depot' if 'farm_depot' in types else ('ore_depot' if c.x > 1590 or 'ore_depot' in types else 'yard_shed'))
            if kind == 'ore_depot':          # open bunker bays + a covered hopper, not one big building
                R = shrink_rect(R, ang, 8.0, 8.0)
                if R is not None:
                    cc = R.centroid; LR = affinity.rotate(R, -ang, origin=cc); x0, z0, x1, z1 = LR.bounds
                    add('ore_bays', affinity.rotate(box(x0, z0, x1, z0 + min(16, (z1 - z0) / 2)), ang, origin=cc), b, eave=4.0, ang=ang, lot='s_ore')
                    add('yard_shed', affinity.rotate(box(x0, z1 - min(24, (z1 - z0) / 2 - 8), min(x1, x0 + 50), z1), ang, origin=cc), b, eave=9.0, ang=ang)
            else:
                Rs = fill(land, ang, 6.0, 14.0, 400, 0.45, 2) if A > 1500 else fill(land, ang, 3.0, 8.0, 120, 0.55, 2)
                for k, R in enumerate(Rs):
                    add(kind if k == 0 else 'yard_shed', R if R.area < 2600 or kind == 'sawmill' else shrink_rect(R, ang, 0, 0) or R, b, eave=8.0, ang=ang,
                        lot=[l[1] for l in lots if l[0] in ('sawmill', 'farm_depot')][:1])
        else:
            Rs = fill(land, ang, 5.0, 12.0, 350, 0.55, 3)
            for R in Rs:
                for P in split_long(R, ang, 90, 14): add('warehouse', P, b, eave=float(rng.choice([8.5, 10.0, 11.5])), ang=ang)
            if not Rs: use = b['use'] = 'workshop'
        # small office annex in what is left (logistics office) on bigger blocks
        if A > 2500 and R is not None:
            rest = land.difference(unary_union([Polygon(x['footprint']) for x in blds if x['block'] == b['id']]).buffer(8))
            if not rest.is_empty:
                rest = max(getattr(rest, 'geoms', [rest]), key=lambda g: g.area); R2, (w2, d2) = max_rect(rest, frame(rest)); R2 = shrink_rect(R2, frame(rest), 2, 2) if R2 is not None else None
                if R2 is not None and R2.area > 150: add('office', R2, b, floors=2 + int(rng.integers(2)), ang=frame(rest))
    if use == 'workshop':
        for R in fill(land, ang, 3.0, 8.0, 110, 0.6, 4):
            for P in split_long(R, ang, 40, 8): add('workshop', P, b, eave=float(rng.choice([6.0, 7.0])), ang=ang)
    elif use in ('office', 'residential', 'villa'):
        inset = 3.0 if use != 'villa' else 5.0
        L_ = land.buffer(-inset, join_style='mitre')
        if L_.is_empty: continue
        L_ = max(getattr(L_, 'geoms', [L_]), key=lambda g: g.area)
        fl = max([int(round(float(x))) for x in [3]] + [0])
        if use == 'residential':
            floors = max([l.get('floors', 3) for l in S['lots'] if l['id'] in [q[1] for q in lots]] or [3])
            for R in fill(land, ang, 3.0, 9.0, 140, 0.6, 4):
              c_ = R.centroid; LR = affinity.rotate(R, -ang, origin=c_); x0, z0, x1, z1 = LR.bounds; w, d = x1 - x0, z1 - z0
              if d > w: ang2 = ang + 90; R = affinity.rotate(R, 0, origin=c_); LR = affinity.rotate(R, -ang2, origin=c_); x0, z0, x1, z1 = LR.bounds; w, d = x1 - x0, z1 - z0
              else: ang2 = ang
              if d > 30:           # deep block: two parallel slabs with a courtyard
                for zz in ((z0, z0 + 14), (z1 - 14, z1)):
                    for P in split_long(affinity.rotate(box(x0, zz[0], x1, zz[1]), ang2, origin=c_), ang2, 60, 8): add('residential', P, b, floors=floors, ang=ang2)
              else:
                if d > 18: R = affinity.rotate(box(x0, (z0 + z1) / 2 - 8, x1, (z0 + z1) / 2 + 8), ang2, origin=c_)
                for P in split_long(R, ang2, 60, 8): add('residential', P, b, floors=floors, ang=ang2)
        elif use == 'villa':
            R, (w, d) = max_rect(L_, ang); R = shrink_rect(R, ang, max(0, (w - 16) / 2), max(0, (d - 12) / 2)) if R is not None else None
            if R is not None: add('villa', R, b, floors=2, ang=ang)
        else:
            for R in fill(land, ang, 3.0, 10.0, 140, 0.55, 3):
                c_ = R.centroid; LR = affinity.rotate(R, -ang, origin=c_); x0, z0, x1, z1 = LR.bounds
                if z1 - z0 > 22: R = affinity.rotate(box(x0, (z0 + z1) / 2 - 10, x1, (z0 + z1) / 2 + 10), ang, origin=c_)
                for P in split_long(R, ang, 55, 10): add('office', P, b, floors=int(rng.integers(3, 6)), ang=ang)
# infill: blocks still under 25 % covered get workshops / small warehouses in the remaining land (yards stay open)
LAND = {}
for b in BL:
    land = b['poly'].intersection(DIST).difference(WATER)
    if land.is_empty or b.get('use') in (None, 'fuel', 'factory_block'): continue
    land = max(getattr(land, 'geoms', [land]), key=lambda g: g.area)
    placed = [Polygon(x['footprint']) for x in blds if x['block'] == b['id']]
    covd = sum(p.area for p in placed) / land.area
    if covd > 0.35 or land.area < 300: continue
    rest = land.difference(unary_union(placed).buffer(10)) if placed else land
    rest = max(getattr(rest, 'geoms', [rest]), key=lambda g: g.area) if not rest.is_empty else rest
    if rest.is_empty: continue
    ang = frame(rest); big = rest.area > 2500
    for R in fill(rest, ang, 4.0 if big else 3.0, 10.0, 300 if big else 110, max(0.2, 0.55 - covd), 3):
        for P in split_long(R, ang, 80 if big else 40, 10): add('warehouse' if big and P.area > 600 else 'workshop', P, b, eave=float(rng.choice([7.0, 8.5, 10.0])), ang=ang, infill=True)
# drop tiny pieces, compute terrain stats
keep = []
for x in blds:
    P = Polygon(x['footprint'])
    if P.area < 60: continue
    # dense terrain sampling: 1 m along the edges + 1.5 m grid inside (corner-only sampling missed humps and dips)
    ring = P.exterior; pts = [tuple(ring.interpolate(t).coords[0]) for t in np.arange(0, ring.length, 1.0)]
    x0_, z0_, x1_, z1_ = P.bounds; gx, gz = np.meshgrid(np.arange(x0_, x1_, 1.5), np.arange(z0_, z1_, 1.5)); inside = shapely.contains_xy(P, gx, gz)
    pts += list(zip(gx[inside], gz[inside]))
    hs = TER.hs(pts); x['area'] = round(P.area, 1); x['y_min'] = round(float(np.nanmin(hs)), 2); x['y_max'] = round(float(np.nanmax(hs)), 2)
    assert not S['road'].intersects(P) and not S['deck'].intersects(P), x['id']
    keep.append(x)
json.dump(dict(buildings=keep, converted_lowrise_lots=conv), open('cache/plan.json', 'w'), indent=0)
LANDS = {}
for b in BL:
    land = b['poly'].intersection(DIST).difference(WATER)
    if not land.is_empty: LANDS[b['id']] = max(getattr(land, 'geoms', [land]), key=lambda g: g.area)
pickle.dump(dict(land=LANDS, water=WATER, canal=CANAL), open('cache/land.pkl', 'wb'))
import collections
print('buildings', len(keep), collections.Counter(x['kind'] for x in keep), 'total footprint m2', round(sum(x['area'] for x in keep)))
print('uses', collections.Counter(b.get('use') for b in BL))
print('lowrise lots converted to office (canal belt / core):', conv)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.plotting import plot_polygon
f, ax = plt.subplots(figsize=(14, 22))
plot_polygon(S['road'].intersection(S['area'].buffer(30)), ax=ax, add_points=False, color='#bbbbbb', alpha=0.5)
plot_polygon(S['deck'].intersection(S['area'].buffer(30)), ax=ax, add_points=False, color='#d06030', alpha=0.3)
plot_polygon(CANAL.intersection(S['area'].buffer(30)), ax=ax, add_points=False, color='#3070c0', alpha=0.4)
C = dict(factory='red', showroom='purple', fuel='orange', carpark='gray', port_shed='navy', warehouse='steelblue', sawmill='saddlebrown', ore_depot='black',
         produce_depot='olive', yard_shed='peru', office='teal', workshop='cadetblue', residential='green', villa='lime')
for x in keep:
    plot_polygon(Polygon(x['footprint']), ax=ax, add_points=False, color=C.get(x['kind'], 'pink'), alpha=0.7)
    ax.text(*Polygon(x['footprint']).centroid.coords[0], x['id'] + '\n' + x['kind'][:6], fontsize=5, ha='center', color='white')
ax.set_xlim(1190, 1700); ax.set_ylim(-460, 450); ax.invert_yaxis(); ax.set_aspect('equal'); plt.savefig('cache/plan.png', dpi=70, bbox_inches='tight')
