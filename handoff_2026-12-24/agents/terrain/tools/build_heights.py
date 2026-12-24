# Stage 1: final 1 m height raster for the countryside (x 1690..3960, z -1395..1375).
# DEM (design) -> organic edits (desert dunes/canyon/buttes, lobed pit, lake shore) -> seam blend to the measured city ground
# -> mine benches -> stream + pond
# -> road profiles (junction fixes, fords/culverts, highway viaduct) -> road corridors cut/filled.
# Writes out/cache/heights.npz and out/cache/features.json. Run: nice -n 10 python3 build_heights.py
import sys, json, math, heapq, time
sys.path.insert(0, '/home/claude/agents/terrain/tools')
from tcommon import *
from PIL import Image
from scipy import ndimage as nd
from organic import *

t0 = time.time()
def log(*a): print('[%5.1fs]' % (time.time() - t0), *a, flush=True)
import os; os.makedirs(CACHE, exist_ok=True)

# ------------------------------------------------------------------ 1. DEM -> 1 m padded raster
DEM = np.array(Image.open(DESIGN + 'countryside_dem.png')).astype(np.float32) / 100.0
assert DEM.shape == (555, 455)
H = np.empty((PH, PW), np.float32)
jj = np.arange(PW) / 5.0
for i0 in range(0, PH, 256):
    ii = np.arange(i0, min(PH, i0 + 256)) / 5.0
    I, J = np.meshgrid(ii, jj, indexing='ij')
    H[i0:i0 + len(ii)] = nd.map_coordinates(DEM, [I.ravel(), J.ravel()], order=3, mode='nearest').reshape(I.shape)
H = np.maximum(H, 3.0)
XS = X0 + np.arange(PW); ZS = Z0 + np.arange(PH)
log('DEM upsampled', H.shape, float(H.min()), float(H.max()))
XX, ZZ = np.meshgrid(XS.astype(np.float32), ZS.astype(np.float32))

# ------------------------------------------------------------------ 1b. organic shapes (replace the box/Gaussian design features)
dD, DES_M, CANYON, CANYON_P = desert_terms(XX, ZZ, H.shape); H += dD; del dD
dP, PIT_D = pit_terms(XX, ZZ, H.shape); H += dP; del dP
rl = np.hypot(XX - 3420, ZZ + 1160)                                    # irregular lake shore: bays and points near the water line
H += (2.4 * make_noise(H.shape, 14, 41) * sstep(320 - rl, 0, 120) * (1 - sstep(np.abs(H - LAKE_LEVEL), 2, 7))).astype(np.float32)
# mountain spurs and gullies: the design peaks are smooth round cones; ridged noise breaks them up (high ground only)
mtn_w = sstep(H, 100, 170) * sstep(XX, 2880, 2980) * sstep(-ZZ, 330, 420) * sstep(np.hypot(XX - 3420, ZZ + 1160), 250, 360)
rn = noise_std(H.shape, 45, 81); rn2 = noise_std(H.shape, 16, 82)
H += (mtn_w * (14 * (0.8 - np.abs(np.clip(rn, -2, 2))) + 4 * rn2)).astype(np.float32)
H = np.maximum(H, 3.0)
log('organic: desert %.2f km2, canyon %.0f m, pit max depth %.1f m' % ((DES_M > 0.5).sum() / 1e6, float(np.hypot(*np.diff(CANYON_P, axis=0).T).sum()), float(PIT_D.max())))

# ------------------------------------------------------------------ 2. seam: blend to the measured city ground over 150 m
T = city_seam_tris()
seam = city_seam_polyline(T)                                           # exact city profile at x = 1690
c_z = np.interp(ZS, seam[:, 0], seam[:, 1])
delta = c_z - H[:, 0]
BAND = 150
for j in range(BAND + 1):
    sig = 0.25 * j
    dj = nd.gaussian_filter1d(delta, sig, mode='nearest') if sig > 0.3 else delta
    H[:, j] += (1 - sstep(np.float32(j), 0, BAND)) * dj
# the city mesh overhangs up to x 1693.7: keep our ground 8 cm under it there (no z-fighting)
cg = city_height_grid(T, list(range(1691, 1695)), list(ZS[:2771]))
for k in range(4):
    col = H[:2771, 1 + k]; m = ~np.isnan(cg[:, k]); col[m] = np.minimum(col[m], cg[m, k] - 0.08)
H_seam = H[:, :40].copy()
log('seam: city profile %d breakpoints, %.2f..%.2f m; max |delta| %.2f m' % (len(seam), seam[:, 1].min(), seam[:, 1].max(), np.abs(delta[:2771]).max()))

# ------------------------------------------------------------------ 3. open-pit mine benches
BENCH = 7.0
q = H / BENCH; fl = np.floor(q); Ht = BENCH * (fl + sstep(q - fl, 0.72, 1.0))
mpit = sstep(PIT_D, 3, 10)
H = H + mpit * (Ht - H)
pit_floor = float(H[(PIT_D > 46)].mean())
bench_levels = sorted(set(round(float(BENCH * k), 1) for k in range(int(pit_floor // BENCH), int(H[PIT_D > 3].max() // BENCH) + 1)))
log('pit benches', bench_levels, 'floor %.1f' % pit_floor)

# ------------------------------------------------------------------ 5. roads: load + resample to <= 4 m
R = [r for r in json.load(open(DESIGN + 'roads.json'))['roads'] if r['id'].startswith('c_') and not r['id'].startswith('c_dirt_farm')]
# proposed replacements (not in roads.json): curved farm tracks instead of the 6 straight ones, and a haul ramp into the pit
for tid, cp in FARM_TRACKS.items():
    P_ = spline(cp, 6.0); R.append(dict(id=tid, cls='dirt', name='farm track (organic, proposed)', width=4.0, pts=[[x, z, 0.0] for x, z in P_], proposed=True))
_loop = np.array([r for r in R if r['id'] == 'c_dirt_pit'][0]['pts']); _k = int(np.argmin(np.hypot(_loop[:, 0] - 2890, _loop[:, 1] + 110)))
def _crosses(P2, Q2):                                                   # any proper crossing beyond the first 20 m
    a0, a1 = P2[:-1], P2[1:]
    for k in range(5, len(a0)):
        for j in range(len(Q2) - 1):
            p, r_ = a0[k], a1[k] - a0[k]; q, s_ = Q2[j], Q2[j + 1] - Q2[j]; den = r_[0] * s_[1] - r_[1] * s_[0]
            if abs(den) < 1e-12: continue
            t = ((q[0] - p[0]) * s_[1] - (q[1] - p[1]) * s_[0]) / den; u = ((q[0] - p[0]) * r_[1] - (q[1] - p[1]) * r_[0]) / den
            if 0 <= t <= 1 and 0 <= u <= 1: return True
    return False
for _k in sorted(range(len(_loop)), key=lambda k: np.hypot(_loop[k, 0] - 2890, _loop[k, 1] + 110)):
    ok_ = False
    for _dir in (-1, 1):
        RAMP, ramp_grade = pit_ramp(H, start=(float(_loop[_k, 0]), float(_loop[_k, 1])), h0=float(_loop[_k, 2]), direction=_dir)   # starts on the rim loop, at its height
        if not _crosses(RAMP[:, :2], _loop[:, :2]) and 0.03 < ramp_grade < 0.11: ok_ = True; break
    if ok_: break
assert ok_, 'no clean pit ramp'
R.append(dict(id='c_pit_ramp', cls='dirt', name='open-pit haul ramp (proposed)', width=8.0, pts=RAMP.tolist(), proposed=True, keep_profile=True))
log('pit ramp %.0f m at %.1f %%' % (float(np.hypot(*np.diff(RAMP[:, :2], axis=0).T).sum()), 100 * ramp_grade))
PRIO = {'c_country_hwy': 0, 'c_old_country': 1, 'c_tuscany': 2, 'c_desert_rd': 3, 'c_forest_rd': 4, 'c_mine_rd': 5, 'c_gotthard': 6}
SHOULDER = {'expressway': 2.5, 'ramp': 1.5, 'rural_paved': 1.5, 'mountain_road': 1.0, 'dirt': 0.75, 'desert_track': 0.5}
PAVED = ('expressway', 'ramp', 'rural_paved', 'mountain_road')
ORDER = {r['id']: k for k, r in enumerate(R)}
def prio(r): return (PRIO.get(r['id'], {'ramp': 7, 'dirt': 8, 'desert_track': 9}.get(r['cls'], 9)), ORDER[r['id']])
R.sort(key=prio)

def resample(P, step=4.0):
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    n = max(2, int(math.ceil(s[-1] / step)) + 1); sn = np.linspace(0, s[-1], n)
    return np.c_[np.interp(sn, s, P[:, 0]), np.interp(sn, s, P[:, 1]), np.interp(sn, s, P[:, 2])], sn

def smooth_profile(h, s, win):
    out = h.copy()
    for _ in range(2): out = np.array([out[(s > d - win / 2) & (s < d + win / 2)].mean() for d in s])
    return out

roads = []
for r in R:
    P, s = resample(r['pts'])
    orig = np.asarray(r['pts'], float); so = np.r_[0, np.cumsum(np.hypot(*np.diff(orig[:, :2], axis=0).T))]
    note = []
    if r.get('proposed') and not r.get('keep_profile'):                 # new farm tracks: drape on the ground + smooth
        P[:, 2] = smooth_profile(h_at(H, P[:, 0], P[:, 1]), s, 60); note.append('proposed track, draped on the ground')
    elif len(r['pts']) <= 2:
        P[:, 2] = smooth_profile(h_at(H, P[:, 0], P[:, 1]), s, 60); note.append('draped on the ground (design had 2 points)')
    if r['cls'] == 'expressway':                                        # design grade <= 5 %: raise-only limiter (fixes the 4.6 m step at x ~1975)
        h0 = P[:, 2].copy(); g = 0.05
        for k in range(1, len(P)): P[k, 2] = max(P[k, 2], P[k - 1, 2] - g * (s[k] - s[k - 1]))
        for k in range(len(P) - 2, -1, -1): P[k, 2] = max(P[k, 2], P[k + 1, 2] - g * (s[k + 1] - s[k]))
        if np.abs(P[:, 2] - h0).max() > 0.05: note.append('grade limited to 5 %% (design profile had a %.1f m step); max raise %.2f m' % (np.abs(np.diff(h0)).max(), np.abs(P[:, 2] - h0).max()))
    roads.append(dict(id=r['id'], cls=r['cls'], name=r['name'], width=r['width'], P=P, s=s, h_design=P[:, 2].copy(),
                      f=r['width'] / 2 + SHOULDER[r['cls']] + 1.0, bridge=np.zeros(len(P), bool), cons=[], notes=note, so=so, proposed=bool(r.get('proposed'))))
log('roads', len(roads), 'segments', sum(len(r['P']) - 1 for r in roads))

# ------------------------------------------------------------------ 6. stream: lake outlet -> side valley -> pond north of the highway
C5 = 5
Hc = H[::C5, ::C5].copy(); nci, ncj = Hc.shape
pen = np.zeros(Hc.shape, np.float32)                                   # avoid running along/under paved roads
for r in roads:
    if r['cls'] not in PAVED: continue
    for x, z, _ in r['P'][::2]:
        i, j = int(round((z - Z0) / C5)), int(round((x - X0) / C5))
        pen[max(0, i - 3):i + 4, max(0, j - 3):j + 4] = 400
lab, _ = nd.label(Hc < LAKE_LEVEL); li, lj = int((-1150 - Z0) / C5), int((3420 - X0) / C5); lake_c = lab == lab[li, lj]
POND_C = (2700.0, -245.0); POND_R = 18.0
ti, tj = int((POND_C[1] - Z0) / C5), int((POND_C[0] - X0) / C5)
dist = np.full(Hc.shape, np.inf); prev = -np.ones(Hc.shape + (2,), np.int32); pq = []
for i, j in zip(*np.nonzero(nd.binary_dilation(lake_c) & ~lake_c)): dist[i, j] = 0; heapq.heappush(pq, (0.0, i, j))
while pq:
    d, i, j = heapq.heappop(pq)
    if d > dist[i, j]: continue
    if (i, j) == (ti, tj): break
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        a, b = i + di, j + dj
        if not (0 <= a < nci and 0 <= b < ncj) or lake_c[a, b]: continue
        L = C5 * math.hypot(di, dj); up = max(0.0, float(Hc[a, b] - Hc[i, j]))
        c = d + L * (1 + 1.2 * up) + 30 * up + pen[a, b] * (1 if pen[i, j] == 0 else 0)
        if c < dist[a, b]: dist[a, b] = c; prev[a, b] = (i, j); heapq.heappush(pq, (c, a, b))
path = [(ti, tj)]
while prev[path[-1]][0] >= 0: path.append(tuple(prev[path[-1]]))
path = path[::-1]
sp = np.array([(X0 + C5 * j, Z0 + C5 * i) for i, j in path], float)
sp = np.c_[nd.gaussian_filter1d(sp[:, 0], 6, mode='nearest'), nd.gaussian_filter1d(sp[:, 1], 6, mode='nearest')]
sp[-1] = POND_C
SP, ss = resample(np.c_[sp, np.zeros(len(sp))], 2.0); SP = SP[:, :2]
# gentle meanders (amplitude 6 m, wavelength ~85 m), faded out at the lake outlet and at the pond
tg = np.gradient(SP, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; nrm_ = np.c_[-tg[:, 1], tg[:, 0]]
amp = 7.0 * sstep(ss, 0, 60) * sstep(ss[-1] - ss, 0, 60)
off = amp * (np.sin(2 * np.pi * ss / 110.0) + 0.3 * np.sin(2 * np.pi * ss / 67.0 + 1.3))
SP = SP + nrm_ * off[:, None]
SP, ss = resample(np.c_[SP, np.zeros(len(SP))], 2.0); SP = SP[:, :2]
# start just inside the lake so the channel connects
ground = h_at(H, SP[:, 0], SP[:, 1])
DEPTH, WATER = 0.9, 0.35
bed = np.empty(len(SP)); cm = np.inf
for k in range(len(SP)):
    cm = min(cm, ground[k]); bed[k] = min(LAKE_LEVEL - 0.6, cm - DEPTH)
    if k: bed[k] = min(bed[k], bed[k - 1] - 0.002 * (ss[k] - ss[k - 1]))
# pond level: lowest ground on its rim minus 0.4 m
ang = np.linspace(0, 2 * np.pi, 72, endpoint=False)
rim = h_at(H, POND_C[0] + (POND_R + 4) * np.cos(ang), POND_C[1] + (POND_R + 4) * np.sin(ang))
POND_LEVEL = float(rim.min() - 0.4)
endb = POND_LEVEL - 0.3
if bed[-1] > endb:
    need = bed[-1] - endb; L = max(60.0, need / 0.01); m = ss > ss[-1] - L
    bed[m] -= need * (ss[m] - (ss[-1] - L)) / L
water = bed + WATER
log('stream %.0f m, bed %.1f -> %.1f, max cut %.1f m, pond level %.2f' % (ss[-1], bed[0], bed[-1], (ground - bed).max(), POND_LEVEL))

def carve_polyline(Hr, P2, prof_fn, radius_fn):
    """lower Hr to prof_fn(dist, k, t) near the polyline (only lowers)"""
    for k in range(len(P2) - 1):
        p0, p1 = P2[k], P2[k + 1]; R_ = radius_fn(k)
        x0, x1 = min(p0[0], p1[0]) - R_, max(p0[0], p1[0]) + R_; z0, z1 = min(p0[1], p1[1]) - R_, max(p0[1], p1[1]) + R_
        j0, j1 = max(0, int(x0 - X0)), min(PW - 1, int(x1 - X0) + 1); i0, i1 = max(0, int(z0 - Z0)), min(PH - 1, int(z1 - Z0) + 1)
        if j1 <= j0 or i1 <= i0: continue
        gx = XS[j0:j1 + 1][None, :].astype(np.float64); gz = ZS[i0:i1 + 1][:, None].astype(np.float64)
        d = p1 - p0; L2 = max(1e-9, d @ d)
        t = np.clip(((gx - p0[0]) * d[0] + (gz - p0[1]) * d[1]) / L2, 0, 1)
        dist = np.hypot(gx - (p0[0] + t * d[0]), gz - (p0[1] + t * d[1]))
        tgt = prof_fn(dist, k, t)
        Hr[i0:i1 + 1, j0:j1 + 1] = np.minimum(Hr[i0:i1 + 1, j0:j1 + 1], tgt)

cut = np.maximum(0, ground - bed)
carve_polyline(H, SP, lambda d, k, t: (bed[k] + t * (bed[k + 1] - bed[k])) + np.maximum(0, d - 1.5) * 0.5,
               lambda k: 2.5 + 2.0 * max(cut[k], cut[k + 1]) + 2)
# pond bowl
I_, J_ = np.mgrid[int(POND_C[1] - Z0 - POND_R - 12):int(POND_C[1] - Z0 + POND_R + 13), int(POND_C[0] - X0 - POND_R - 12):int(POND_C[0] - X0 + POND_R + 13)]
rr = np.hypot(J_ + X0 - POND_C[0], I_ + Z0 - POND_C[1])
bowl = POND_LEVEL - 1.4 * np.clip(1 - (rr / POND_R) ** 2, 0, 1) + np.maximum(0, rr - POND_R) * 0.35
H[I_, J_] = np.minimum(H[I_, J_], bowl)
STREAM_D = np.full(H.shape, 99, np.float32)
def sd_fn(d, k, t): return d
# distance raster for splat/wetness
for k in range(len(SP) - 1):
    p0, p1 = SP[k], SP[k + 1]; R_ = 14
    j0, j1 = max(0, int(min(p0[0], p1[0]) - R_ - X0)), min(PW - 1, int(max(p0[0], p1[0]) + R_ - X0) + 1)
    i0, i1 = max(0, int(min(p0[1], p1[1]) - R_ - Z0)), min(PH - 1, int(max(p0[1], p1[1]) + R_ - Z0) + 1)
    gx = XS[j0:j1 + 1][None, :].astype(np.float64); gz = ZS[i0:i1 + 1][:, None].astype(np.float64)
    d = p1 - p0; t = np.clip(((gx - p0[0]) * d[0] + (gz - p0[1]) * d[1]) / max(1e-9, d @ d), 0, 1)
    STREAM_D[i0:i1 + 1, j0:j1 + 1] = np.minimum(STREAM_D[i0:i1 + 1, j0:j1 + 1], np.hypot(gx - (p0[0] + t * d[0]), gz - (p0[1] + t * d[1])))
STREAM_D = np.minimum(STREAM_D, np.maximum(0, np.hypot(XX - POND_C[0], ZZ - POND_C[1]) - POND_R + 2.2))

# ------------------------------------------------------------------ 7. road profiles: viaduct, junctions, stream crossings
H_pre = H.copy()                                                       # ground before the road cuts
hw = roads[0]; assert hw['id'] == 'c_country_hwy'
fill = hw['P'][:, 2] - h_at(H_pre, hw['P'][:, 0], hw['P'][:, 1])
k = 0
while k < len(fill) and (fill[k] > 6.0 or hw['P'][k, 0] < X0): hw['bridge'][k] = True; k += 1
hw['notes'].append('viaduct from the city deck to x %.0f (fill > 6 m); embankment after' % hw['P'][k, 0])
log('highway viaduct to x %.0f (%d pts)' % (hw['P'][k, 0], k))
CAN_I = lambda P_: bilinear(CANYON, P_[:, 1] - Z0, P_[:, 0] - X0)
for r in roads:                                                         # roads over the canyon: bridge where the fill would exceed 8 m
    fill_ = r['P'][:, 2] - h_at(H_pre, r['P'][:, 0], r['P'][:, 1]); cz_ = CAN_I(r['P'])
    br = (fill_ > 8.0) & (cz_ > 3.0)
    if br.any():
        br = nd.binary_dilation(br, iterations=2); r['bridge'] |= br
        r['notes'].append('bridge over the canyon: %d m' % int(round((np.diff(r['s'])[br[:-1]]).sum())))
        log('  canyon bridge', r['id'], r['notes'][-1])

def seg_intersections(A, B):
    """proper intersections between polylines A, B (n,2): returns list of (ia, ta, ib, tb)"""
    out = []
    a0, a1 = A[:-1], A[1:]; b0, b1 = B[:-1], B[1:]
    ok = (np.minimum(a0[:, 0], a1[:, 0])[:, None] <= np.maximum(b0[:, 0], b1[:, 0])[None]) & (np.maximum(a0[:, 0], a1[:, 0])[:, None] >= np.minimum(b0[:, 0], b1[:, 0])[None]) & \
         (np.minimum(a0[:, 1], a1[:, 1])[:, None] <= np.maximum(b0[:, 1], b1[:, 1])[None]) & (np.maximum(a0[:, 1], a1[:, 1])[:, None] >= np.minimum(b0[:, 1], b1[:, 1])[None])
    for i, j in zip(*np.nonzero(ok)):
        p, r_ = a0[i], a1[i] - a0[i]; q, s_ = b0[j], b1[j] - b0[j]
        den = r_[0] * s_[1] - r_[1] * s_[0]
        if abs(den) < 1e-12: continue
        t = ((q[0] - p[0]) * s_[1] - (q[1] - p[1]) * s_[0]) / den; u = ((q[0] - p[0]) * r_[1] - (q[1] - p[1]) * r_[0]) / den
        if 0 <= t <= 1 and 0 <= u <= 1: out.append((i, t, j, u))
    return out

def nearest_on(P2, pt):
    a, b = P2[:-1], P2[1:]; d = b - a; L2 = np.maximum(1e-9, (d ** 2).sum(1))
    t = np.clip(((pt - a) * d).sum(1) / L2, 0, 1); Q = a + t[:, None] * d; dd = np.hypot(*(Q - pt).T); k = int(dd.argmin())
    return k, float(t[k]), float(dd[k])

def s_of(r, k, t): return r['s'][k] + t * (r['s'][k + 1] - r['s'][k])
def h_of(r, s): return float(np.interp(s, r['s'], r['P'][:, 2]))

crossings = []
for r in roads:
    P2 = r['P'][:, :2]
    # stream crossings
    for (ia, ta, ib, tb) in seg_intersections(SP, P2):
        sb = s_of(r, ib, tb); ks = ia; bed_x = bed[ks] + ta * (bed[ks + 1] - bed[ks]); pos = (P2[ib] + tb * (P2[ib + 1] - P2[ib])).tolist()
        ford_h = bed_x + WATER - 0.15
        if r['cls'] in PAVED or abs(h_of(r, sb) - ford_h) > 3.0:      # paved, or a ford would need a > 3 m dip: culvert / small bridge
            tgt = max(h_of(r, sb), bed_x + 1.8); kind = 'culvert'
        else:
            tgt = ford_h; kind = 'ford'
        r['cons'].append(dict(s=sb, h=tgt, src='stream ' + kind, hard=True))
        crossings.append(dict(type=kind, road=r['id'], pos=[round(pos[0], 1), round(pos[1], 1)], stream_bed_m=round(bed_x, 2),
                              water_m=round(bed_x + WATER, 2), road_h_m=None, s_stream=round(float(ss[ia] + ta * (ss[ia + 1] - ss[ia])), 1)))
    # higher-priority roads (already final)
    for A in roads[:roads.index(r)]:
        A2 = A['P'][:, :2]
        for (ia, ta, ib, tb) in seg_intersections(A2, P2):
            if A['bridge'][ia] and A['bridge'][min(ia + 1, len(A2) - 1)]: continue            # passes under the viaduct
            r['cons'].append(dict(s=s_of(r, ib, tb), h=h_of(A, s_of(A, ia, ta)), src=A['id']))
        for e in (0, len(P2) - 1):                                                          # my ends on A
            k, t, d = nearest_on(A2, P2[e])
            if d < 15 and not A['bridge'][k]: r['cons'].append(dict(s=r['s'][e], h=h_of(A, s_of(A, k, t)), src=A['id'] + ' (end)'))
        for e in (0, len(A2) - 1):                                                          # A's ends on me
            k, t, d = nearest_on(P2, A2[e])
            if d < 15: r['cons'].append(dict(s=s_of(r, k, t), h=float(A['P'][e, 2]), src=A['id'] + ' (its end)'))
    if np.hypot(*(P2[0] - P2[-1])) < 15:                                                   # closed loop
        r['cons'].append(dict(s=r['s'][-1], h=float(r['P'][0, 2]), src='loop closure'))
    # dedupe: keep the first (highest priority / hard) constraint within 10 m
    cons = []
    for c in sorted(r['cons'], key=lambda c: (not c.get('hard', False))):
        if all(abs(c['s'] - o['s']) > 10 for o in cons): cons.append(c)
    if r['id'] == 'c_pit_ramp': cons = [c for c in cons if c['s'] < 10]   # the ramp keeps its constant grade; only the rim junction binds it
    r['cons'] = cons
    # apply (Gauss-Seidel, raised-cosine bumps, 60 m or longer when the step would exceed 12 %)
    h = r['P'][:, 2].copy()
    for c in cons: c['dh0'] = c['h'] - float(np.interp(c['s'], r['s'], h))
    for it in range(8):
        for c in cons:
            dh = c['h'] - float(np.interp(c['s'], r['s'], h))
            L = max(60.0, abs(c['dh0']) / 0.12); c['L'] = L
            u = np.abs(r['s'] - c['s']) / L; h += dh * np.where(u < 1, 0.5 * (1 + np.cos(np.pi * np.minimum(u, 1))), 0)
    r['P'][:, 2] = h
    r['fix'] = [dict(at_s=round(c['s'], 1), pos=[round(float(np.interp(c['s'], r['s'], r['P'][:, 0])), 1), round(float(np.interp(c['s'], r['s'], r['P'][:, 1])), 1)],
                     source=c['src'], design_dh_m=round(float(c['dh0']), 2), blend_m=round(float(c['L']), 0), over_60m=bool(c['L'] > 60.5)) for c in cons if abs(c['dh0']) > 0.05]
for c in crossings:
    r = [r for r in roads if r['id'] == c['road']][0]; k, t, _ = nearest_on(r['P'][:, :2], np.array(c['pos'])); c['road_h_m'] = round(h_of(r, s_of(r, k, t)), 2)
    c['clearance_m'] = round(c['road_h_m'] - c['stream_bed_m'], 2)
log('crossings', [(c['type'], c['road']) for c in crossings])
for r in roads:
    big = [f for f in r['fix'] if abs(f['design_dh_m']) > 1]
    if big: log('  fix', r['id'], [(f['source'], f['design_dh_m'], f['blend_m']) for f in big])

# ------------------------------------------------------------------ 8. cut the road corridors
NUM = np.zeros(H.shape, np.float64); DEN = np.zeros(H.shape, np.float64); AMAX = np.zeros(H.shape, np.float32)
FLAT_H = np.full(H.shape, np.nan, np.float32); FLAT_D = np.full(H.shape, np.inf, np.float32)
ROAD_D = np.full(H.shape, 99, np.float32); ROAD_C = np.zeros(H.shape, np.uint8)        # distance to the carriageway edge (<0 = on it), class id
CLS_ID = {'expressway': 1, 'ramp': 2, 'rural_paved': 3, 'mountain_road': 4, 'dirt': 5, 'desert_track': 6}
SIG = 4.5; SINK = 0.10
for r in roads:
    P = r['P']; f = r['f']; hw_ = r['width'] / 2
    for k in range(len(P) - 1):
        if r['bridge'][k] and r['bridge'][k + 1]: continue
        p0, p1 = P[k, :2], P[k + 1, :2]; Rr = f + 46
        j0, j1 = max(0, int(min(p0[0], p1[0]) - Rr - X0)), min(PW - 1, int(max(p0[0], p1[0]) + Rr - X0) + 1)
        i0, i1 = max(0, int(min(p0[1], p1[1]) - Rr - Z0)), min(PH - 1, int(max(p0[1], p1[1]) + Rr - Z0) + 1)
        if j1 <= j0 or i1 <= i0: continue
        gx = XS[j0:j1 + 1][None, :].astype(np.float64); gz = ZS[i0:i1 + 1][:, None].astype(np.float64)
        d = p1 - p0; t = np.clip(((gx - p0[0]) * d[0] + (gz - p0[1]) * d[1]) / max(1e-9, d @ d), 0, 1)
        dist = np.hypot(gx - (p0[0] + t * d[0]), gz - (p0[1] + t * d[1]))
        hs = P[k, 2] + t * (P[k + 1, 2] - P[k, 2]) - SINK
        sl = (slice(i0, i1 + 1), slice(j0, j1 + 1))
        dh = H_pre[sl] - hs
        b = np.clip(np.where(dh > 0, 2.2 * dh, 2.8 * -dh), 3, 45)
        a = np.where(dist <= f, 1.0, 1 - sstep(dist, f, f + b))
        dd = np.maximum(0, dist - f); w = a * np.exp(-(dd / SIG) ** 2) * np.exp(-dist / 50.0)
        NUM[sl] += w * hs; DEN[sl] += w; AMAX[sl] = np.maximum(AMAX[sl], a)
        inflat = (dist <= f) & (dist < FLAT_D[sl])
        FLAT_H[sl] = np.where(inflat, hs, FLAT_H[sl]); FLAT_D[sl] = np.where(inflat, dist, FLAT_D[sl])
        ed = dist - hw_; closer = ed < ROAD_D[sl]
        ROAD_D[sl] = np.where(closer, ed, ROAD_D[sl]); ROAD_C[sl] = np.where(closer, CLS_ID[r['cls']], ROAD_C[sl])
tgt = np.where(DEN > 0, NUM / np.maximum(DEN, 1e-300), H_pre)
tgt = np.where(np.isnan(FLAT_H), tgt, FLAT_H)
H = (H_pre + AMAX * (tgt - H_pre)).astype(np.float32)
del NUM, DEN, tgt
# protect the seam: the first 2 m are the exact city match, blend back in by x 1710
w = sstep(np.arange(40, dtype=np.float32), 2, 20)[None, :]
H[:, :40] = H_seam + w * (H[:, :40] - H_seam)
# rock roughness: break up smooth steep faces (road cut banks, hairpin walls, cliffs) with 0.4-0.9 m relief; never on road flats/water
rng_ = np.random.default_rng(11)
def _noise(sig, n=4):
    a = nd.gaussian_filter(rng_.standard_normal((PH // n + 2, PW // n + 2)).astype(np.float32), sig / n)
    a = nd.zoom(a, n, order=1)[:PH, :PW]; return a / (np.abs(a).max() + 1e-9)
gzz, gxx = np.gradient(nd.gaussian_filter(H, 1.0)); slope_ = np.degrees(np.arctan(np.hypot(gxx, gzz)))
keep = nd.binary_dilation(FLAT_D < np.inf, iterations=3) | nd.binary_dilation(H < LAKE_LEVEL + 0.5, iterations=4) & (np.abs(H - LAKE_LEVEL) < 3)
rough = sstep(slope_, 33, 48) * (~keep) * (STREAM_D > 4)
rough = nd.gaussian_filter(rough, 2)
H = H + (rough * (0.7 * noise_std(H.shape, 7, 83) + 0.3 * noise_std(H.shape, 2.5, 84)) * 0.9).astype(np.float32)   # ~0.9 m std relief
H[:, :40] = H_seam + w * (H[:, :40] - H_seam)
log('rock relief on %.2f km2' % ((rough > 0.2).sum() / 1e6))
CUT = np.clip(H_pre - H, -127, 127).astype(np.float32)                 # >0 cut, <0 fill
log('roads cut; max cut %.1f m, max fill %.1f m' % (CUT.max(), -CUT.min()))

# ------------------------------------------------------------------ 9. water bodies
lab, _ = nd.label(H < LAKE_LEVEL); li, lj = int(-1150 - Z0), int(3420 - X0)
LAKE = lab == lab[li, lj]; assert LAKE.sum() < 60000, 'lake leaks'
labp, _ = nd.label(H < POND_LEVEL); POND = labp == labp[int(POND_C[1] - Z0), int(POND_C[0] - X0)]; assert POND.sum() < 5000, 'pond leaks'
log('lake %d m2 (depth %.1f), pond %d m2' % (LAKE.sum(), LAKE_LEVEL - H[LAKE].min(), POND.sum()))

np.savez(CACHE + 'heights.npz', H=H, H_pre=H_pre, AMAX=AMAX, ROAD_D=ROAD_D, ROAD_C=ROAD_C, CUT=CUT, STREAM_D=STREAM_D,
         PIT_D=PIT_D.astype(np.float32), LAKE=LAKE, POND=POND, FLAT=(FLAT_D < np.inf), DES_M=DES_M, CANYON=CANYON)
feat = dict(seam=seam.tolist(), lake_level=LAKE_LEVEL, pond=dict(centre=list(POND_C), radius=POND_R, level=round(POND_LEVEL, 2)),
            stream=dict(pts=[[round(float(x), 2), round(float(z), 2)] for x, z in SP], bed=[round(float(v), 3) for v in bed], water=[round(float(v), 3) for v in water],
                        s=[round(float(v), 1) for v in ss], depth_m=DEPTH, water_depth_m=WATER, bed_width_m=3.0, crossings=crossings),
            pit=dict(centre=[2960, -60], bench_height_m=BENCH, bench_levels_m=bench_levels, floor_m=round(pit_floor, 1)),
            canyon=[[round(float(x), 1), round(float(z), 1)] for x, z in CANYON_P[::3]], pit_ramp=dict(grade_pct=round(100 * ramp_grade, 1)),
            roads=[dict(id=r['id'], cls=r['cls'], proposed=r['proposed'], name=r['name'], width=r['width'], flat_half_width_m=round(r['f'], 2), terrain_sink_m=SINK, notes=r['notes'],
                        pts=[[round(float(x), 2), round(float(z), 2), round(float(h), 2)] for x, z, h in r['P']],
                        bridge=[int(b) for b in r['bridge']], fixes=r['fix'],
                        max_change_vs_design_m=round(float(np.abs(r['P'][:, 2] - r['h_design']).max()), 2)) for r in roads])
jdump(feat, CACHE + 'features.json')
log('done')
