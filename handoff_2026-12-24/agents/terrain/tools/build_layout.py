# Stage 1.5: organic land layout on the final terrain (owner: "is countryside made of squares?").
# - field parcels: contour-aligned, warped Voronoi cells between the roads/tracks, varied sizes, 2-6 m margins,
#   hedgerows / tree lines on ~60 % of the boundaries; 32 arable plots + 15 harvest fields keep the design ids/crops
#   (olive harvest fields become olive groves), + 3 orchards, the rest is meadow
# - forest: the design forest area with an irregular edge, clearings, thinning on steep/high ground, copses and stream-side trees
# - zone outlines as polygons (forest, desert, mountains, lake, mine) for terrain_zones.json and the map
# Writes out/cache/layout.npz and out/cache/layout.json. Run after build_heights.py.
import sys, json, math, time
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from organic import make_noise, noise_std
from scipy import ndimage as nd
from scipy.optimize import linear_sum_assignment
from skimage import measure, morphology
import shapely.geometry as sg

t0 = time.time()
def log(*a): print('[%5.1fs]' % (time.time() - t0), *a, flush=True)
d = np.load(CACHE + 'heights.npz'); FE = json.load(open(CACHE + 'features.json'))
H = d['H']; AMAX = d['AMAX']; FLAT = d['FLAT']; STREAM_D = d['STREAM_D']; PIT_D = d['PIT_D']; LAKE = d['LAKE']; POND = d['POND']; DES_M = d['DES_M']
shape = H.shape; XS = X0 + np.arange(PW); ZS = Z0 + np.arange(PH)
Z = json.load(open(DESIGN + 'zones.json')); AREAS = {a['id']: a for a in Z['areas']}
rng = np.random.default_rng(2026)

def contours_to_polys(mask, step, min_area, simplify, holes=True):
    """binary mask on the 1 m raster (sampled every `step` m) -> list of shapely polygons (world x, z)"""
    m = np.pad(mask[::step, ::step].astype(np.float32), 1)
    rings = []
    for c in measure.find_contours(m, 0.5):
        xz = np.c_[X0 + (c[:, 1] - 1) * step, Z0 + (c[:, 0] - 1) * step]
        if len(xz) < 4: continue
        p = sg.Polygon(xz).buffer(0)
        if p.area >= min_area: rings.append(p)
    rings.sort(key=lambda p: -p.area); out = []
    for p in rings:                                                    # nested rings: inside an outer ring = hole
        host = [i for i, o in enumerate(out) if o.contains(p.representative_point())]
        if host and holes: out[host[0]] = out[host[0]].difference(p)
        elif not host: out.append(p)
    res = []
    for p in out:
        p = p.simplify(simplify)
        res += list(p.geoms) if p.geom_type == 'MultiPolygon' else [p]
    return [p for p in res if p.area >= min_area]

def poly_json(p, nd_=1):
    def ring(r): return [[round(x, nd_), round(z, nd_)] for x, z in list(r.coords)[:-1]]
    o = {'outer': ring(p.exterior)}
    if p.interiors: o['holes'] = [ring(i) for i in p.interiors]
    return o

# ------------------------------------------------------------------ 1. farm parcels (2 m working grid)
S2 = 2
fx0, fx1, fz0, fz1 = 1712, 2958, 240, 1375
gi0, gi1, gj0, gj1 = (fz0 - Z0), (fz1 - Z0), (fx0 - X0), (fx1 - X0)
Hs = H[gi0:gi1 + 1:S2, gj0:gj1 + 1:S2]; n_i, n_j = Hs.shape
gx = (fx0 + np.arange(n_j) * S2)[None, :].astype(np.float32); gz = (fz0 + np.arange(n_i) * S2)[:, None].astype(np.float32)
GX = np.broadcast_to(gx, Hs.shape); GZ = np.broadcast_to(gz, Hs.shape)
sub = lambda A: A[gi0:gi1 + 1:S2, gj0:gj1 + 1:S2]
nA = noise_std(shape, 90, 51)
# irregular farmland outline inside the box, away from the seam band, the forest and the desert
din = np.minimum.reduce([GX - fx0, fx1 - GX, GZ - fz0, (fz1 + 200) - GZ])
# farmland clusters along the Tuscany Road and the farm tracks (organic outline, not the old box)
farm_roads = [r for r in FE['roads'] if r['id'] == 'c_tuscany' or r['id'].startswith('c_farm_track')]
from organic import polyline_distance
dfr = np.full(shape, np.inf, np.float32)
for r in farm_roads:
    D_, _, _ = polyline_distance(shape, np.array(r['pts'])[:, :2], 330); dfr = np.minimum(dfr, D_)
reach = 185 + 100 * np.clip(sub(nA), -1.2, 1.8)
region = (sub(dfr) < reach) & (din > 20 + 80 * (np.clip(sub(noise_std(shape, 60, 55)), -1, 1.5) + 1))
corr = sub(AMAX) > 0.2
corr |= sub(nd.binary_dilation(FLAT, iterations=2))
office = np.hypot(GX - 2140, GZ - 560) < 48                            # farm office yard
gzs, gxs = np.gradient(nd.gaussian_filter(Hs.astype(np.float64), 8), S2)
slope_pct = 100 * np.hypot(gxs, gzs)
avail = region & ~corr & ~office & (slope_pct < 9)
log('farm region %.2f km2 available' % (avail.sum() * S2 * S2 / 1e6))
# seeds: Poisson-disk with a varying spacing
nS = noise_std(shape, 160, 52)
ii, jj = np.nonzero(avail); order = rng.permutation(len(ii))[:25000]; seeds = []
for k in order:
    x, z = float(GX[ii[k], jj[k]]), float(GZ[ii[k], jj[k]])
    r = 100 + 28 * float(np.clip(nS[int(z - Z0), int(x - X0)], -1.5, 1.5))
    if all((x - sx) ** 2 + (z - sz) ** 2 > (r * sr) for sx, sz, sr in seeds): seeds.append((x, z, r))
    if len(seeds) > 400: break
seeds = np.array(seeds)
# anisotropic distance: cells stretch along the contour (perpendicular to the slope), warped boundaries
gsx = nd.gaussian_filter(Hs.astype(np.float64), 25)
gzz, gxx = np.gradient(gsx, S2)
wx = 14 * sub(noise_std(shape, 22, 53)); wz = 14 * sub(noise_std(shape, 22, 54))
PX, PZ = GX + wx, GZ + wz
best = np.full(Hs.shape, np.inf, np.float32); LAB = np.zeros(Hs.shape, np.int32)
for k, (sx, sz, sr) in enumerate(seeds):
    i_, j_ = min(n_i - 1, max(0, int((sz - fz0) / S2))), min(n_j - 1, max(0, int((sx - fx0) / S2)))
    g = np.array([gxx[i_, j_], gzz[i_, j_]])
    ang = math.atan2(g[1], g[0]) + math.pi / 2 if np.hypot(*g) > 0.004 else rng.uniform(0, math.pi)
    ang += rng.normal(0, 0.25)
    el = rng.uniform(1.35, 1.9)
    ca, sa = math.cos(ang), math.sin(ang)
    dx, dz = PX - sx, PZ - sz
    u = dx * ca + dz * sa; v = -dx * sa + dz * ca
    dist = (u / el) ** 2 + v ** 2
    c = dist < best; best[c] = dist[c]; LAB[c] = k + 1
LAB[~avail] = 0
# keep the largest connected piece of every cell (tracks split some)
for k in range(1, len(seeds) + 1):
    m = LAB == k
    if not m.any(): continue
    lab, n = nd.label(m)
    if n > 1:
        sizes = nd.sum(m, lab, range(1, n + 1)); LAB[m & (lab != (1 + int(np.argmax(sizes))))] = 0
# boundaries and margins
mx = nd.maximum_filter(LAB, 3); mn = nd.minimum_filter(LAB, 3)
BOUND = (mx != mn)
# hedge decision per neighbour pair
pair_hedge = {}
def is_hedge(a, b):
    key = (min(a, b), max(a, b))
    if key not in pair_hedge:
        pair_hedge[key] = rng.random() < (0.45 if key[0] == 0 else 0.62)         # along tracks: tree line 45 %, between fields: hedge 62 %
    return pair_hedge[key]
bi, bj = np.nonzero(BOUND & ((mx > 0)))
HEDGE_S = np.zeros(Hs.shape, bool)
for i, j in zip(bi, bj):
    if is_hedge(int(mn[i, j]), int(mx[i, j])): HEDGE_S[i, j] = True
HEDGE_S = nd.binary_dilation(HEDGE_S, iterations=1) & ~corr
# parcel polygons (margin: erode 2 cells = 4 m from the boundary, hedges take part of it)
cells = []
for k in range(1, len(seeds) + 1):
    m = LAB == k
    if m.sum() * S2 * S2 < 2500: continue
    me = nd.binary_erosion(m, iterations=2)
    if me.sum() < 300: continue
    cs = measure.find_contours(np.pad(me.astype(np.float32), 1), 0.5)
    c = max(cs, key=len)
    poly = sg.Polygon(np.c_[fx0 + (c[:, 1] - 1) * S2, fz0 + (c[:, 0] - 1) * S2]).buffer(0).simplify(1.5)
    if poly.geom_type != 'Polygon' or poly.area < 2500: continue
    hh = Hs[me]; cx_, cz_ = poly.centroid.x, poly.centroid.y
    i_, j_ = int((cz_ - fz0) / S2), int((cx_ - fx0) / S2)
    g = np.array([gxx[min(n_i - 1, i_), min(n_j - 1, j_)], gzz[min(n_i - 1, i_), min(n_j - 1, j_)]])
    furrow = (math.degrees(math.atan2(g[1], g[0])) + 90) % 180 if np.hypot(*g) > 0.003 else None
    # road access: distance from the parcel outline to the nearest corridor
    ring = np.array(poly.exterior.coords)
    ri = np.clip(((ring[:, 1] - fz0) / S2).astype(int), 0, n_i - 1); rj = np.clip(((ring[:, 0] - fx0) / S2).astype(int), 0, n_j - 1)
    near_corr = nd.binary_dilation(corr, iterations=6)
    access = bool(near_corr[ri, rj].any())
    cells.append(dict(k=k, poly=poly, area=poly.area, h=float(hh.mean()), hmin=float(hh.min()), hmax=float(hh.max()),
                      slope_pct=float(slope_pct[me].mean()), furrow=furrow, access=access, cx=cx_, cz=cz_))
log('parcels %d (areas %.0f..%.0f m2, median %.0f)' % (len(cells), min(c['area'] for c in cells), max(c['area'] for c in cells), np.median([c['area'] for c in cells])))
# choose 50 working parcels (47 design + 3 orchards): accessible, 5000..32000 m2, gentle
design = [a for a in Z['areas'] if a['type'] in ('arable_plot', 'harvest_field')]
cand = [c for c in cells if c['access'] and 5000 <= c['area'] <= 32000 and c['slope_pct'] < 6]
need = len(design) + 3
if len(cand) < need: cand = sorted([c for c in cells if c['area'] >= 4000], key=lambda c: (not c['access'], abs(c['area'] - 12000)))[:max(need, len(cand))]
cand = sorted(cand, key=lambda c: abs(c['area'] - 13000))[:need] if len(cand) > need else cand
assert len(cand) >= need, 'not enough parcels: %d < %d' % (len(cand), need)
dc = np.array([np.mean(np.array(a['poly']), 0) for a in design]); cc = np.array([[c['cx'], c['cz']] for c in cand])
cost = np.hypot(dc[:, None, 0] - cc[None, :, 0], dc[:, None, 1] - cc[None, :, 1])
ri_, ci_ = linear_sum_assignment(cost)
used = set()
for a_i, c_i in zip(ri_, ci_):
    a = design[a_i]; c = cand[c_i]; used.add(c_i)
    # owner: every farm plot is ARABLE land ready for planting (tilled soil, no pre-filled crops)
    c['id'] = a['id']; c['type'] = 'arable_plot'; c['crop'] = None; c['name_ar'] = 'أرض صالحة للزراعة'; c['state'] = 'tilled: ready for planting'
    c['use'] = 'arable'; c['design_original'] = dict(type=a['type'], crop=a.get('crop'))
orch = [c for i, c in enumerate(cand) if i not in used][:3]
for n_, c in enumerate(orch):
    c.update(id='orchard_%02d' % n_, type='orchard', crop=['figs', 'apricots', 'oranges'][n_ % 3], name_ar='بستان', use='orchard', state='trees: pick when ripe (future job)')
rest = sorted([c for c in cells if 'id' not in c and c['area'] >= 2500], key=lambda c: (not c['access'], -c['area']))      # olive groves: southern, accessible meadows
for n_, c in enumerate(rest[:3]):
    c.update(id='olive_grove_%02d' % n_, type='olive_grove', crop='olives', name_ar='غابة زيتون', use='olive_grove', state='trees: pick olives when ripe (future job)')
for c in cells:
    if 'id' not in c: c.update(id='meadow_%03d' % c['k'], type='meadow', crop=None, use='meadow')
log('assigned: %d design plots, %d orchards, %d meadows; olive groves %d' % (len(ri_), len(orch), sum(c['type'] == 'meadow' for c in cells), sum(c.get('use') == 'olive_grove' for c in cells)))
# rasters (1 m) for the splat: field use + tone, hedges
USE_CODE = {'arable': 1, 'crop_field': 2, 'olive_grove': 3, 'orchard': 4, 'meadow': 5}
PARCEL = np.zeros(shape, np.uint8); TONE = np.zeros(shape, np.float32)
from PIL import Image, ImageDraw
im_use = Image.new('L', (PW, PH), 0); im_tone = Image.new('L', (PW, PH), 0); dr_u = ImageDraw.Draw(im_use); dr_t = ImageDraw.Draw(im_tone)
for c in cells:
    ring = [(x - X0, z - Z0) for x, z in list(c['poly'].exterior.coords)]
    dr_u.polygon(ring, fill=USE_CODE[c['use']]); c['tone'] = float(rng.uniform(0.15, 0.95)); dr_t.polygon(ring, fill=int(c['tone'] * 255))
PARCEL = np.asarray(im_use, np.uint8); TONE = np.asarray(im_tone, np.float32) / 255
HEDGE = np.zeros(shape, np.float32)
hz = nd.zoom(HEDGE_S.astype(np.float32), S2, order=1)[:gi1 - gi0 + 1, :gj1 - gj0 + 1]
HEDGE[gi0:gi0 + hz.shape[0], gj0:gj0 + hz.shape[1]] = hz
HEDGE = np.clip(nd.gaussian_filter(HEDGE, 1.2) * 1.6, 0, 1)
# hedgerow / tree-line planting points (every ~5 m along the hedge skeleton)
sk = morphology.skeletonize(HEDGE_S)
si, sj = np.nonzero(sk); pts = np.c_[fx0 + sj * S2, fz0 + si * S2].astype(float)
keep = []; occ = {}
for p in pts[rng.permutation(len(pts))]:
    key = (int(p[0] // 5), int(p[1] // 5))
    if any((key[0] + a, key[1] + b) in occ and np.hypot(*(occ[(key[0] + a, key[1] + b)] - p)) < 5 for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
    occ[key] = p; keep.append(p)
hedge_pts = np.array(keep)
log('hedgerow planting points %d (%.1f km of hedges)' % (len(hedge_pts), len(hedge_pts) * 5 / 1000))

# ------------------------------------------------------------------ 2. forest: irregular edge, clearings, copses, stream-side trees
fm = np.zeros(shape, np.uint8); im = Image.new('L', (PW, PH), 0); ImageDraw.Draw(im).polygon([(x - X0, z - Z0) for x, z in AREAS['z_forest']['poly']], fill=1)
fm = np.asarray(im, bool)
sd = (nd.distance_transform_edt(fm) - nd.distance_transform_edt(~fm)).astype(np.float32)      # >0 inside
gzH, gxH = np.gradient(nd.gaussian_filter(H, 2)); slope = np.degrees(np.arctan(np.hypot(gxH, gzH))).astype(np.float32)
e1 = noise_std(shape, 70, 61); e2 = noise_std(shape, 25, 62); cl = noise_std(shape, 32, 63); cp = noise_std(shape, 34, 64)
FOREST = sstep(sd + 55 * np.clip(e1, -1.6, 1.6) + 18 * e2, -12, 18)
FOREST *= 1 - sstep(cl, 1.15, 1.55)                                     # clearings
FOREST *= 1 - sstep(slope, 33, 42) * 0.8                                # cliffs stay bare
FOREST *= 1 - sstep(H, 150, 180)                                        # tree line
FOREST *= 1 - (np.hypot(XS[None, :] - 2080, ZS[:, None] + 620) < 45)    # logging camp yard
open_land = (PARCEL == 0) & (DES_M < 0.05) & (PIT_D < 1) & ~LAKE & ~POND & (H < 140) & (AMAX < 0.05)
grp = noise_std(shape, 220, 65)                                          # copses come in groups (some valleys wooded, others open)
COPSE = sstep(cp + 0.9 * np.clip(grp, -1, 2), 2.0, 2.4) * open_land * (np.hypot(XS[None, :] - 1690, 0) > 60)
RIPARIAN = sstep(STREAM_D, 16, 6) * (STREAM_D > 3.5) * sstep(cp, -0.3, 0.6) * (H < 140) * (AMAX < 0.05)
FOREST = np.clip(np.maximum.reduce([FOREST, COPSE, RIPARIAN * 0.85]), 0, 1).astype(np.float32)
FOREST[AMAX > 0.3] = 0
log('forest %.2f km2 (copses %.3f, stream-side %.3f)' % ((FOREST > 0.5).sum() / 1e6, (COPSE > 0.5).sum() / 1e6, (RIPARIAN > 0.5).sum() / 1e6))

# ------------------------------------------------------------------ 3. sand (desert material tiles only: x >= 2970, z >= 269)
xx = XS[None, :].astype(np.float32); zz = ZS[:, None].astype(np.float32)
SAND = (sstep(DES_M, 0.25, 0.75) * sstep(xx, 2975, 3000) * sstep(zz, 274, 300)).astype(np.float32)

# ------------------------------------------------------------------ 4. zone outlines
forest_polys = contours_to_polys(FOREST > 0.5, 2, 1500, 2.0)
desert_polys = contours_to_polys(SAND > 0.5, 2, 5000, 3.0)
mount_mask = (H > 140) & (xx > 2880) & (zz < -300)
mount_polys = contours_to_polys(mount_mask, 4, 20000, 6.0, holes=False)
lake_polys = contours_to_polys(LAKE, 1, 500, 0.8)
pond_polys = contours_to_polys(POND, 1, 100, 0.5)
mine_polys = contours_to_polys(PIT_D > 3, 2, 2000, 2.0, holes=False)
np.savez_compressed(CACHE + 'layout.npz', PARCEL=PARCEL, TONE=TONE.astype(np.float16), HEDGE=HEDGE.astype(np.float16), FOREST=FOREST.astype(np.float16), SAND=SAND.astype(np.float16))

def cell_json(c):
    o = dict(id=c['id'], type=c['type'], use=c['use'], crop=c.get('crop'), name_ar=c.get('name_ar'), state=c.get('state'),
             poly=poly_json(c['poly'])['outer'], area_m2=int(c['area']), centre=[round(c['cx'], 1), round(c['cz'], 1)],
             height_m=dict(mean=round(c['h'], 2), min=round(c['hmin'], 2), max=round(c['hmax'], 2)), slope_pct=round(c['slope_pct'], 2),
             furrow_dir_deg=None if c['furrow'] is None else round(c['furrow'], 1), road_access=c['access'], ground_tone=round(c['tone'], 2))
    if c.get('design_original'): o['design_original'] = c['design_original']
    ring = np.array(c['poly'].exterior.coords)                          # per edge: hedge/tree line on the outside?
    flags = []
    for a, b in zip(ring[:-1], ring[1:]):
        mid = (a + b) / 2; nrm_ = np.array([b[1] - a[1], -(b[0] - a[0])]); nrm_ /= (np.linalg.norm(nrm_) + 1e-9)
        q = mid + nrm_ * 3.0 * (1 if c['poly'].contains(sg.Point(*(mid - nrm_ * 1.0))) else -1)
        i_, j_ = int(q[1] - Z0), int(q[0] - X0)
        flags.append(bool(0 <= i_ < PH and 0 <= j_ < PW and HEDGE[i_, j_] > 0.4))
    o['edge_hedge'] = flags
    return o
L = dict(parcels=[cell_json(c) for c in cells], hedge_points=[[round(float(x), 1), round(float(z), 1)] for x, z in hedge_pts],
         forest=[poly_json(p) for p in forest_polys], desert=[poly_json(p) for p in desert_polys], mountains=[poly_json(p) for p in mount_polys],
         lake=[poly_json(p) for p in lake_polys], pond=[poly_json(p) for p in pond_polys], mine=[poly_json(p) for p in mine_polys],
         stats=dict(parcels=len(cells), working=len(cand), hedge_km=round(len(hedge_pts) * 5 / 1000, 1), forest_km2=round(float((FOREST > 0.5).sum()) / 1e6, 3)))
jdump(L, CACHE + 'layout.json')
log('done', L['stats'])
