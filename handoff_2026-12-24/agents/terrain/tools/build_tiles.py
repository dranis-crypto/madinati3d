# Stage 2: tiles. Restricted (2:1 balanced) quadtree over the final height raster -> crack-free adaptive meshes,
# 30 tiles (render + coarser collision), per-tile splat (RGBA = forest, rock, dirt, farmland|sand; grass = rest),
# vertex colours (R aridity, G wetness), lake/pond/stream water mesh, per-tile JSON, terrain_zones.json.
# Run after build_heights.py:  nice -n 10 python3 build_tiles.py
import sys, json, math, time, os, shutil
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from PIL import Image, ImageDraw
from scipy import ndimage as nd
import weights

t0 = time.time()
def log(*a): print('[%5.1fs]' % (time.time() - t0), *a, flush=True)
os.makedirs(GAME_DIR, exist_ok=True)
d = np.load(CACHE + 'heights.npz'); FE = json.load(open(CACHE + 'features.json'))
H = d['H']; AMAX = d['AMAX']; ROAD_C = d['ROAD_C']; FLAT = d['FLAT']; CUT = d['CUT']; STREAM_D = d['STREAM_D']
LAY = np.load(CACHE + 'layout.npz'); LJ = json.load(open(CACHE + 'layout.json'))
PARCEL = LAY['PARCEL']; WORK = (PARCEL >= 1) & (PARCEL <= 4); PIT_D = d['PIT_D']; LAKE = d['LAKE']; POND = d['POND']
SEAM = np.array(FE['seam'])
XS = X0 + np.arange(PW); ZS = Z0 + np.arange(PH)
INSIDE = np.zeros(H.shape, bool); INSIDE[:Z1 - Z0 + 1, :X1 - X0 + 1] = True

# ------------------------------------------------------------------ size / tolerance fields (1 m), pooled later
def poly_mask(poly, blur=0):
    im = Image.new('L', (PW, PH), 0); ImageDraw.Draw(im).polygon([(x - X0, z - Z0) for x, z in poly], fill=255)
    m = np.asarray(im, np.float32) / 255
    return nd.gaussian_filter(m, blur) if blur else m

Z = json.load(open(DESIGN + 'zones.json')); AREAS = {a['id']: a for a in Z['areas']}
MOUNT = poly_mask(AREAS['z_mountains']['poly'])
xx = XS[None, :].astype(np.float32); zz = ZS[:, None].astype(np.float32)
fine_road = FLAT & np.isin(ROAD_C, [2, 4])                              # ramps + mountain road: 2 m
plot_b = np.zeros(H.shape, bool)
plot_b = nd.binary_dilation(WORK, iterations=4) & ~nd.binary_erosion(WORK, iterations=4)          # working-field edges

# mesh density knobs (render / collision): tolerance in m for flat road strips + plots, road banks, open ground, high mountains
TOL_R = dict(flat=0.08, bank=0.25, gen=0.25, high=0.5)
TOL_C = dict(flat=0.12, bank=0.6, gen=0.6, high=1.0)
COL_MIN = 4                                                             # collision leaves never below 4 m

def size_field(collision=False):
    S = np.full(H.shape, 32, np.float32)
    if not collision:
        S[nd.binary_dilation(FLAT, iterations=4)] = 4
        S[nd.binary_dilation(fine_road, iterations=4)] = 2
        S[plot_b] = np.minimum(S[plot_b], 4)
        S[STREAM_D < 15] = np.minimum(S[STREAM_D < 15], 4); S[STREAM_D < 6] = 2
        S[(PIT_D > 3)] = np.minimum(S[PIT_D > 3], 4)
        sh = nd.binary_dilation(LAKE | POND, iterations=12) & ~nd.binary_erosion(LAKE | POND, iterations=6); S[sh] = np.minimum(S[sh], 4)
        S[:, :4] = 2; S[:, 4:30] = np.minimum(S[:, 4:30], 4)
    else:
        S[nd.binary_dilation(FLAT, iterations=2)] = 8
        S[nd.binary_dilation(fine_road, iterations=2)] = 4
        S[STREAM_D < 4] = 4
        S[:, :12] = 4
    return S

def tol_field(collision=False):
    K = TOL_C if collision else TOL_R
    T = np.full(H.shape, K['gen'], np.float32)
    T[(MOUNT > 0.5) & (H > 120)] = K['high']
    T[(AMAX > 0.01) | (PIT_D > 3) | (STREAM_D < 15)] = K['bank']
    T[nd.binary_dilation(FLAT, iterations=2)] = K['flat']
    return T

# ------------------------------------------------------------------ quadtree on the 2 m cell grid
NCI, NCJ = (PH - 1) // 2, (PW - 1) // 2                                # 1408 x 1152 cells of 2 m
SIZES = [64, 32, 16, 8, 4, 2]

def level_error(s):
    """max |approx - H| for every s-block with the better of the two diagonals"""
    ni, nj = (PH - 1) // s, (PW - 1) // s
    C = H[::s, ::s][:ni + 1, :nj + 1].astype(np.float32)
    h00, h10, h01, h11 = C[:-1, :-1, None, None], C[:-1, 1:, None, None], C[1:, :-1, None, None], C[1:, 1:, None, None]
    best = np.zeros((ni, nj), np.float32); errA = np.zeros((ni, nj), np.float32); errB = np.zeros((ni, nj), np.float32)
    # include the far edges by sampling s+1 points: process in row strips to bound memory
    v = (np.arange(s + 1) / s).astype(np.float32)[:, None]; u = (np.arange(s + 1) / s).astype(np.float32)[None, :]
    for r0 in range(0, ni, max(1, 4096 // s)):
        r1 = min(ni, r0 + max(1, 4096 // s))
        blk = np.lib.stride_tricks.sliding_window_view(H[r0 * s:r1 * s + 1, :nj * s + 1], (s + 1, s + 1))[::s, ::s]   # (r, nj, s+1, s+1)
        a00, a10, a01, a11 = h00[r0:r1], h10[r0:r1], h01[r0:r1], h11[r0:r1]
        A = np.where(u >= v, a00 + u * (a10 - a00) + v * (a11 - a10), a00 + v * (a01 - a00) + u * (a11 - a01))
        eA = np.abs(A - blk).max(axis=(2, 3)); del A
        B = np.where(u + v <= 1, a00 + u * (a10 - a00) + v * (a01 - a00), a11 + (1 - u) * (a01 - a11) + (1 - v) * (a10 - a11))
        eB = np.abs(B - blk).max(axis=(2, 3)); del B
        errA[r0:r1] = eA; errB[r0:r1] = eB
    return np.minimum(errA, errB)

def pool_min(F, s):
    ni, nj = (PH - 1) // s, (PW - 1) // s
    return F[:ni * s, :nj * s].reshape(ni, s, nj, s).min(axis=(1, 3))

def pool_any(F, s):
    ni, nj = (PH - 1) // s, (PW - 1) // s
    return F[:ni * s, :nj * s].reshape(ni, s, nj, s).any(axis=(1, 3))

ERR = {s: level_error(s) for s in SIZES[:-1]}
log('level errors done')

def build_S(collision):
    SF, TF = size_field(collision), tol_field(collision)
    S = np.full((NCI, NCJ), 64, np.int16)
    for s in SIZES[:-1]:
        if collision and s <= COL_MIN: break
        need = (ERR[s] > pool_min(TF, s)) | (pool_min(SF, s) < s)
        need &= pool_any(INSIDE, s)                                     # blocks fully outside the extent stay coarse
        c = s // 2                                                      # block size in cells
        cur = S[::c, ::c] == s
        split = np.repeat(np.repeat(need & cur, c, 0), c, 1)
        S[split] = s // 2
    # 2:1 balance across edges
    it = 0
    while True:
        it += 1
        P = np.pad(S, 1, mode='edge')
        M = np.minimum.reduce([P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]])
        bad = S > 2 * M
        if not bad.any(): break
        S0 = S.copy()                                                   # test against the grid at the start of the pass
        for s in SIZES[:-1]:
            c = s // 2; bb = bad.reshape(NCI // c, c, NCJ // c, c).any(axis=(1, 3)) & (S0[::c, ::c] == s)
            S[np.repeat(np.repeat(bb, c, 0), c, 1)] = s // 2
    return S, it

def triangulate(S, rect, seam_pts=None):
    """triangles of all leaves inside rect (cell coords r0, r1, c0, c1) -> (verts (n,2) world xz, tris (m,3))"""
    r0, r1, c0, c1 = rect; vid = {}; V = []; T = []
    def v(x, z):
        x = min(float(x), X1); z = min(float(z), Z1); k = (round(x, 3), round(z, 3))
        if k not in vid: vid[k] = len(V); V.append(k)
        return vid[k]
    for s in SIZES:
        c = s // 2
        rr = np.arange(r0, r1, c); cc = np.arange(c0, c1, c)
        sub = S[r0:r1:c, c0:c1:c]
        for i, j in zip(*np.nonzero(sub == s)):
            R, Cc = rr[i], cc[j]
            x, z = X0 + 2 * Cc, Z0 + 2 * R
            if x >= X1 or z >= Z1: continue
            hang = [s > 2 and R > 0 and S[R - 1, Cc] < s, s > 2 and Cc + c < NCJ and S[R, Cc + c] < s,
                    s > 2 and R + c < NCI and S[R + c, Cc] < s, s > 2 and Cc > 0 and S[R, Cc - 1] < s]          # N, E, S, W
            west_extra = []
            if seam_pts is not None and x == X0:
                west_extra = [zz for zz in seam_pts if z + 1e-3 < zz < z + s - 1e-3 and not (hang[3] and abs(zz - (z + s / 2)) < 1e-3)]
            # boundary ring, counter-clockwise seen from +y: (x,z) -> (x,z+s) -> (x+s,z+s) -> (x+s,z)  [west, south, east, north]
            ring = [(x, z)]
            wpts = sorted(west_extra + ([z + s / 2] if hang[3] else []))
            ring += [(x, q) for q in wpts]
            ring.append((x, z + s))
            if hang[2]: ring.append((x + s / 2, z + s))
            ring.append((x + s, z + s))
            if hang[1]: ring.append((x + s, z + s / 2))
            ring.append((x + s, z))
            if hang[0]: ring.append((x + s / 2, z))
            if len(ring) == 4:
                ids = [v(*p) for p in ring]
                hc = H[int(z - Z0) + s // 2, int(x - X0) + s // 2]
                a = abs(hc - (H[int(z - Z0), int(x - X0)] + H[min(PH - 1, int(z - Z0) + s), min(PW - 1, int(x - X0) + s)]) / 2)
                b = abs(hc - (H[min(PH - 1, int(z - Z0) + s), int(x - X0)] + H[int(z - Z0), min(PW - 1, int(x - X0) + s)]) / 2)
                if a <= b: T += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])]
                else: T += [(ids[0], ids[1], ids[3]), (ids[1], ids[2], ids[3])]
            else:
                cid = v(x + s / 2, z + s / 2); ids = [v(*p) for p in ring]
                for k in range(len(ids)): T.append((cid, ids[k], ids[(k + 1) % len(ids)]))
    return np.array(V, np.float64), np.array(T, np.int64)

# ------------------------------------------------------------------ per-vertex attributes
GZ, GX = np.gradient(nd.gaussian_filter(H, 1.5), 1.0)
def height_at(V):
    h = bilinear(H, V[:, 1] - Z0, V[:, 0] - X0).astype(np.float64)
    w = np.abs(V[:, 0] - X0) < 1e-6
    if w.any(): h[w] = np.interp(V[w, 1], SEAM[:, 0], SEAM[:, 1])     # exact city profile on the seam
    return h
def normal_at(V):
    gx = bilinear(GX, V[:, 1] - Z0, V[:, 0] - X0); gz = bilinear(GZ, V[:, 1] - Z0, V[:, 0] - X0)
    n = np.c_[-gx, np.ones(len(V)), -gz]; return n / np.linalg.norm(n, axis=1)[:, None]

# ------------------------------------------------------------------ material weights (1 m), shared with the map layer
W, AUX = weights.compute(d, LAY)
ARID, WET, TONE = AUX['ARID'], AUX['WET'], AUX['TONE']
log('weights done')

# ------------------------------------------------------------------ tiles
S_R, it_r = build_S(False); S_C, it_c = build_S(True)
log('quadtrees built (balance passes %d / %d)' % (it_r, it_c))
seam_z = [float(z) for z in SEAM[:, 0] if Z0 < z < Z1]
TILES = []; tot = dict(tris=0, verts=0, col_tris=0)
for c in range(len(TILE_COLS) - 1):
    for r in range(len(TILE_ROWS) - 1):
        name = tile_name(c, r); x0, x1, z0, z1 = tile_bounds(c, r)
        rect = (TILE_ROWS[r] * 32, TILE_ROWS[r + 1] * 32, TILE_COLS[c] * 32, TILE_COLS[c + 1] * 32)
        V2, T = triangulate(S_R, rect, seam_z)
        P = np.c_[V2[:, 0], height_at(V2), V2[:, 1]]
        # drop degenerate (clamped) triangles, check orientation
        a, b, cc = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = np.cross(b - a, cc - a)
        T = T[np.abs(n[:, 1]) > 1e-6]; n = n[np.abs(n[:, 1]) > 1e-6]
        assert (n[:, 1] > 0).all(), name + ': flipped triangle'
        used = np.unique(T); remap = -np.ones(len(P), np.int64); remap[used] = np.arange(len(used)); P = P[used]; V2 = V2[used]; T = remap[T]
        N = normal_at(V2)
        uv = np.c_[(V2[:, 0] - x0) / (x1 - x0) * (SPLAT_N - 1) / SPLAT_N + 0.5 / SPLAT_N, (V2[:, 1] - z0) / (z1 - z0) * (SPLAT_N - 1) / SPLAT_N + 0.5 / SPLAT_N]
        col = np.c_[bilinear(ARID, V2[:, 1] - Z0, V2[:, 0] - X0), bilinear(WET, V2[:, 1] - Z0, V2[:, 0] - X0), bilinear(TONE, V2[:, 1] - Z0, V2[:, 0] - X0), np.ones(len(V2))]
        col = np.round(np.clip(col, 0, 1) * 255).astype(np.uint8)
        desert = tile_is_desert(c, r); matn = 'Terrain_Desert' if desert else 'Terrain_Green'
        write_glb(GAME_DIR + name + '.glb', [dict(name='Ground_' + name, pos=P, idx=T.ravel(), nrm=N, uv=uv, col=col, material=matn)])
        # collision
        V2c, Tc = triangulate(S_C, rect, seam_z)
        Pc = np.c_[V2c[:, 0], height_at(V2c), V2c[:, 1]]
        a, b, cc = Pc[Tc[:, 0]], Pc[Tc[:, 1]], Pc[Tc[:, 2]]; nc = np.cross(b - a, cc - a); Tc = Tc[np.abs(nc[:, 1]) > 1e-6]
        write_glb(GAME_DIR + name + '_col.glb', [dict(name='Col_' + name, pos=Pc, idx=Tc.ravel())])
        # splat: texel k samples the global field at x0 + k/(N-1)*(x1-x0) (borders shared exactly with the neighbour)
        gx = x0 + np.arange(SPLAT_N) / (SPLAT_N - 1) * (x1 - x0); gz = z0 + np.arange(SPLAT_N) / (SPLAT_N - 1) * (z1 - z0)
        GXg, GZg = np.meshgrid(gx, gz)
        ch = [bilinear(W[k], GZg - Z0, GXg - X0) for k in ('forest', 'rock', 'dirt', 'special')]
        sp = np.round(np.clip(np.stack(ch, -1), 0, 1) * 255).astype(np.uint8)
        Image.fromarray(sp, 'RGBA').save(GAME_DIR + name + '_splat.png')
        lv = {s: int((S_R[rect[0]:rect[1]:max(1, s // 2), rect[2]:rect[3]:max(1, s // 2)] == s).sum()) for s in SIZES}
        info = dict(name=name, col=c, row=r, bounds=dict(x=[x0, x1], z=[z0, z1]), y_range=[round(float(P[:, 1].min()), 2), round(float(P[:, 1].max()), 2)],
                    material=matn, special_layer='sand' if desert else 'farmland', splat=name + '_splat.png', splat_px=SPLAT_N,
                    render=dict(file=name + '.glb', tris=int(len(T)), verts=int(len(P))), collision=dict(file=name + '_col.glb', tris=int(len(Tc)), verts=int(len(Pc))),
                    leaves_by_size_m={str(k): v for k, v in lv.items() if v}, west_seam_with_city=(c == 0),
                    neighbours=[tile_name(c + dc, r + dr) for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= c + dc < len(TILE_COLS) - 1 and 0 <= r + dr < len(TILE_ROWS) - 1])
        jdump(info, GAME_DIR + name + '.json'); TILES.append(info)
        tot['tris'] += len(T); tot['verts'] += len(P); tot['col_tris'] += len(Tc)
        log('%s %s tris %6d col %6d y %.0f..%.0f' % (name, matn[8:], len(T), len(Tc), P[:, 1].min(), P[:, 1].max()))
log('TOTAL', tot)

# ------------------------------------------------------------------ water: lake + pond grids (4 m) + stream ribbon
def water_grid(mask, level, cell=4):
    m = nd.binary_dilation(mask, iterations=3)
    ii, jj = np.nonzero(m[::cell, ::cell] | nd.binary_dilation(m, iterations=cell)[::cell, ::cell])
    vid = {}; V = []; T = []
    def v(i, j):
        if (i, j) not in vid: vid[(i, j)] = len(V); V.append((X0 + j * cell, level, Z0 + i * cell))
        return vid[(i, j)]
    for i, j in zip(ii, jj):
        a, b, c_, e = v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1); T += [(a, b, c_), (a, c_, e)]
    return np.array(V, float), np.array(T, np.int64)
Vl, Tl = water_grid(LAKE, LAKE_LEVEL); Vp, Tp = water_grid(POND, FE['pond']['level'])
SPs = np.array(FE['stream']['pts']); WL = np.array(FE['stream']['water']); SS = np.array(FE['stream']['s'])
tg = np.gradient(SPs, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nr = np.c_[-tg[:, 1], tg[:, 0]]
HW = 1.5 + FE['stream']['water_depth_m'] / 0.5 + 0.4
culv = np.zeros(len(SPs), bool)
for cr in FE['stream']['crossings']:
    if cr['type'] == 'culvert': culv |= np.abs(SS - cr['s_stream']) < 9
inlake = LAKE[np.clip((SPs[:, 1] - Z0).astype(int), 0, PH - 1), np.clip((SPs[:, 0] - X0).astype(int), 0, PW - 1)]
Vs = []; Ts = []
for k in range(len(SPs)):
    for sgn in (-1, 1):
        p = SPs[k] + sgn * HW * nr[k]; Vs.append((p[0], WL[k], p[1]))
for k in range(len(SPs) - 1):
    if culv[k] or culv[k + 1]: continue
    a, b, c_, e = 2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2
    Ts += [(a, b, c_), (a, c_, e)]
Vs = np.array(Vs); Ts = np.array(Ts, np.int64)
def fix_orient(V, T):
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T.copy(); f = n[:, 1] < 0; T[f] = T[f][:, [0, 2, 1]]; return T
Vw = np.r_[Vl, Vp, Vs]; Tw = np.r_[fix_orient(Vl, Tl), fix_orient(Vp, Tp) + len(Vl), fix_orient(Vs, Ts) + len(Vl) + len(Vp)]
uvw = np.c_[Vw[:, 0] / 8.0, Vw[:, 2] / 8.0]
colw = np.zeros((len(Vw), 4), np.uint8); colw[:, 3] = 255; colw[len(Vl) + len(Vp):, 0] = 255        # R = flowing (stream)
write_glb(GAME_DIR + 'water.glb', [dict(name='Water', pos=Vw, idx=Tw.ravel(), nrm=np.tile([0, 1, 0], (len(Vw), 1)), uv=uvw, col=colw, material='Water')])
log('water tris', len(Tw), '(lake %d, pond %d, stream %d)' % (len(Tl), len(Tp), len(Ts)))

# ------------------------------------------------------------------ heights export for other tools (2 m, 16-bit cm)
h2 = np.round(np.clip(H[:Z1 - Z0 + 1:2, :X1 - X0 + 1:2], 0, 655) * 100).astype(np.uint16)
Image.fromarray(h2).save(GAME_DIR + 'heights_2m.png')
np.savez_compressed(OUT + 'heights_1m.npz', H=H[:Z1 - Z0 + 1, :X1 - X0 + 1].astype(np.float32))

# ------------------------------------------------------------------ terrain_zones.json (data for gameplay / roads / vegetation)
BJ = json.load(open(DESIGN + 'buildings.json'))
def hq(x, z): return round(float(bilinear(H, np.array([z - Z0]), np.array([x - X0]))[0]), 2)
depots = []
for j in BJ.get('jobs', []):
    for k in ('depot', 'depots', 'sell_at', 'depot_pos'):
        if k in j: depots.append(dict(job=j.get('job_id'), key=k, value=j[k]))
offices = [dict(id=b['id'], name=b.get('name'), district=b.get('district'), pos=b.get('icon_pos')) for b in BJ['buildings'] if b['id'] in ('s_farm', 's_logging', 's_mine')]
for o in offices: o['height_m'] = hq(*o['pos'])
P_ = LJ['parcels']
def pick(t): return [p for p in P_ if p['type'] == t]
zones = dict(
    note='Countryside terrain data (Godot x, z; heights in m). Organic layout (v2). Generated by /home/claude/agents/terrain/tools/build_layout.py + build_tiles.py '
         'from the design zones.json/roads.json and the final terrain. Polygons: lists of [x, z]; "outer" ring + optional "holes".',
    extent=dict(x=[X0, X1], z=[Z0, Z1]), heights_png=dict(file='heights_2m.png', cell_m=2, origin=[X0, Z0], unit='cm (uint16)'),
    farm_plots=pick('arable_plot'), harvest_fields=pick('harvest_field'), orchards=pick('orchard'), meadows=pick('meadow'),
    parcel_note='ids/types/crops of the 47 design plots are kept (each moved to the nearest organic parcel); harvest fields with crop "olives" are olive groves (use = olive_grove). '
                'edge_hedge[i] = hedge or tree line outside edge i (poly[i] -> poly[i+1]). furrow_dir_deg: plough direction along the contour (0 = +x, 90 = +z).',
    hedgerows=dict(planting_points=LJ['hedge_points'], spacing_m=5, note='bushes/trees along ~60 % of the parcel boundaries; tree lines along some tracks'),
    forest=dict(areas=LJ['forest'], job_area_design=AREAS['z_forest']['poly'], fellable_within_m_of_dirt_roads=60, tree_line_m=165,
                note='areas = organic forest (irregular edge, clearings as holes) + copses and stream-side trees; plant trees inside, not on road corridors'),
    mine=dict(outline=LJ['mine'], design_poly=AREAS['z_mine_pit']['poly'], **FE['pit'],
              haul_ramp=[r for r in FE['roads'] if r['id'] == 'c_pit_ramp'][0]['pts'],
              note='irregular lobed pit; benches are flat at the listed heights (ore nodes on them); haul ramp is cut into the benches (proposed road)'),
    lake=dict(outline=LJ['lake'], water_level_m=LAKE_LEVEL, area_m2=int(LAKE.sum()), max_depth_m=round(float(LAKE_LEVEL - H[LAKE].min()), 2)),
    stream=dict(pts=FE['stream']['pts'][::3], water_m=FE['stream']['water'][::3], bed_m=FE['stream']['bed'][::3], length_m=FE['stream']['s'][-1],
                bed_width_m=3.0, water_depth_m=FE['stream']['water_depth_m'], crossings=FE['stream']['crossings']),
    pond=dict(FE['pond'], outline=LJ['pond']), desert=dict(outline=LJ['desert'], canyon_centreline=FE['canyon']),
    mountains=dict(outline=LJ['mountains']),
    viewpoints=[dict(p, height_m=hq(*p['pos'])) for p in Z['points']], job_offices=offices,
    depots=dict(note='selling depots are on CITY ground (Docklands Trade Yard), not on the countryside terrain',
                produce=[1530, 100], sawmill=[1560, -50], ore=[1625, 40], from_buildings_json=depots),
    road_corridors=dict(note='terrain is cut/filled to pts[i][2] - terrain_sink_m inside +-flat_half_width_m; build road meshes at pts[i][2]. bridge[i]=1: viaduct/bridge, terrain untouched. '
                             'proposed=true: not in roads.json yet (organic farm tracks replace c_dirt_farm0..5; c_pit_ramp).',
                        removed_from_design=['c_dirt_farm%d' % k for k in range(6)], roads=FE['roads']),
    tiles=[dict(name=t['name'], bounds=t['bounds'], material=t['material']) for t in TILES])
jdump(zones, GAME_DIR + 'terrain_zones.json')
summary = dict(tiles=len(TILES), totals=tot, water_tris=int(len(Tw)), tile_grid=dict(cols_x=[tile_bounds(c, 0)[0] for c in range(len(TILE_COLS) - 1)] + [X1],
               rows_z=[tile_bounds(0, r)[2] for r in range(len(TILE_ROWS) - 1)] + [Z1]))
jdump(summary, OUT + 'summary.json'); log('done', summary)
