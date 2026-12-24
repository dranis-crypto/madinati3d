# D4b: THE job factory b00788 (Docklands): exterior (office wing + main entrance on the boulevard, sawtooth hall, docks + fenced yard),
# interior (lobby with the licence desk, open production hall with machines, foreman booth), walkable collision, interaction points.
# Local frame: u along the long side (0 = west end, yard at the east end), v from the boulevard front (0) to the back (Lv).
import sys, json, pickle, math, numpy as np, shapely
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools')
from dok_kit import *
from terrain import Terrain
from shapely.geometry import Polygon, Point, LineString
D = '/home/claude/agents/buildings/docklands/'
PLAN = json.load(open(D + 'cache/plan.json'))['buildings']; SITE = pickle.load(open(D + 'cache/site.pkl', 'rb')); LAND = pickle.load(open(D + 'cache/land.pkl', 'rb'))
TER = Terrain(); ROAD = SITE['road']; NOGO = unary_union([ROAD, SITE['deck']]); shapely.prepare(NOGO)
x = next(q for q in PLAN if q['kind'] == 'factory'); bid = x['id']
F0 = Frame(x['footprint'])
def road_width(a, b, n):
    m = (a + b) / 2; hit = [k for k in np.arange(0.5, 90, 0.5) if ROAD.contains(Point(*(m + n * k)))]
    if not hit: return 0, 999
    k0 = hit[0]; w = 0
    for k in np.arange(k0, k0 + 80, 0.5):
        if ROAD.contains(Point(*(m + n * k))): w = k - k0
        elif k - k0 - w > 3: break
    return w, k0
sides = {s: F0.side(s) for s in ('v0', 'u1', 'v1', 'u0')}
wid = {s: road_width(*sides[s][:3]) for s in sides}
front = max(('v0', 'v1'), key=lambda s: wid[s][0])                       # boulevard = the wider road
yard_end = max(('u0', 'u1'), key=lambda s: wid[s][1])                    # the end farthest from a road (towards the showroom)
# rebuild the frame: O at (front, non-yard end); eu towards the yard end; ev towards the back
fa, fb, fn, _ = sides[front]; ev = -fn / np.linalg.norm(fn)
ye_mid = (sides[yard_end][0] + sides[yard_end][1]) / 2; c0 = F0.W(F0.Lu / 2, F0.Lv / 2)
eu = (ye_mid - c0) / np.linalg.norm(ye_mid - c0); eu = eu - ev * np.dot(eu, ev); eu /= np.linalg.norm(eu)
corners = [F0.W(0, 0), F0.W(F0.Lu, 0), F0.W(F0.Lu, F0.Lv), F0.W(0, F0.Lv)]
O = min(corners, key=lambda p: np.dot(p - c0, eu) + np.dot(p - c0, ev))
Lu, Lv = F0.Lu, F0.Lv
F = Frame([tuple(O), tuple(O + eu * Lu), tuple(O + eu * Lu + ev * Lv), tuple(O + ev * Lv)])
assert np.allclose(F.eu, eu, atol=1e-6) and np.allclose(F.ev, ev, atol=1e-6)
W = F.W; yaw = yaw_of(eu)
mb = S.MB(); ctx = Ctx(bid, NOGO); IP = {}          # interaction points
HL = 44.0; WING = 9.0                                  # hall length (u), office wing depth (v)
grade = x['y_max']; floor = round(grade + 0.15, 3); y0 = x['y_min'] - 0.5
y_low, y_high = floor + 7.5, floor + 9.7; wing_top = floor + 8.0
def P(u, v, y): return v3(W(u, v), y)
def wp(u, v, y=None): p = W(u, v); return [round(float(p[0]), 3), round(float(floor if y is None else y), 3), round(float(p[1]), 3)]
def yaw_deg(du, dv):      # facing direction in the local frame -> Godot yaw (rotation about +Y, 0 = facing -Z)
    d = eu * du + ev * dv; return round(math.degrees(math.atan2(-d[0], -d[1])), 1)
def col_box(u0, u1, v0, v1, ya, yb, tag=''):
    c = W((u0 + u1) / 2, (v0 + v1) / 2); ctx.col.append(dict(c=[float(c[0]), (ya + yb) / 2, float(c[1])], size=[abs(u1 - u0), yb - ya, abs(v1 - v0)], yaw=yaw, tag=tag))
def lbox(u0, u1, v0, v1, ya, yb, key='galv', top=None, col=False, tag='', side_uv=None, top_uv=None, mat='DOK_Industrial'):
    c = W((u0 + u1) / 2, (v0 + v1) / 2)
    obox(mb, c[0], c[1], ya, abs(u1 - u0), yb - ya, abs(v1 - v0), yaw, key, top or key, mat=mat, side_uv=side_uv, top_uv=top_uv)
    if col: col_box(u0, u1, v0, v1, ya, yb, tag)
# ================================================================ EXTERIOR
CLAD = 'clad1'; ENT = (19.5, 24.5)                    # entrance doors (u) in the glazed lobby bay 17..27
def bands_hall(ytop):
    return [(y0, floor + 1.2, 'MID_Wall', uv_wall('concrete', y0)), (floor + 1.2, y_low - 1.7, 'DOK_Industrial', uv_dok(CLAD, floor + 1.2, 4.0)),
            (y_low - 1.7, y_low - 0.6, 'DOK_Industrial', uv_dok('poly', y_low - 1.7, 1.1)), (y_low - 0.6, ytop + 0.01, 'DOK_Industrial', uv_dok(CLAD, y_low - 0.6, 4.0))]
def bands_wing():
    return [(y0, floor + 0.6, 'MID_Wall', uv_wall('concrete', y0)), (floor + 0.6, wing_top + 0.9 + 0.01, 'DOK_Industrial', uv_dok('sandwich', floor + 0.6, 4.0))]
ribbon_uv = lambda w_, sh: [uv_strip(G['ribbon'][0], G['ribbon'][1], sh, 0), uv_strip(G['ribbon'][0], G['ribbon'][1], sh + max(1, round(w_ / 1.6)) * 1.6, 0),
                            uv_strip(G['ribbon'][0], G['ribbon'][1], sh + max(1, round(w_ / 1.6)) * 1.6, 1), uv_strip(G['ribbon'][0], G['ribbon'][1], sh, 1)]
# --- front (office wing facade, v = 0): ribbon windows on 2 floors, glazed double-height lobby bay with the main entrance
a, b = W(0, 0), W(HL, 0); n = -ev
wins = []
for (u0_, u1_) in ((1.2, 16.0), (28.0, HL - 1.2)):
    for yy in (floor + 1.1, floor + 5.0): wins.append((u0_, u1_, yy, yy + 1.6))
lobby_bay = (17.0, 27.0, floor, floor + 7.4)
sil = sbox(0, y0, HL, wing_top + 0.9)
fc, U = wall_poly(mb, a, b, n, sil, bands_wing(), wins + [lobby_bay])
for k, o in enumerate(wins): recess(mb, fc, U, o, 0.12, ribbon_uv(o[1] - o[0], (k * 3.2) % 16), back_mat='MID_Glazing')
# lobby bay: curtain glazing (silver) above the doors, doors = glass double-door shop entrance cell, frame reveals
ck = 'curtain1'; row, hp = G[ck]
gl = unary_union([sbox(U(17.0), floor + 3.1, U(27.0), floor + 7.4), sbox(U(17.0), floor, U(ENT[0]), floor + 3.1), sbox(U(ENT[1]), floor, U(27.0), floor + 3.1)])
fcl = dict(fc); fcl['d'] = fc['d'] - 0.25
emit(mb, fcl, gl, 'MID_Glazing', lambda u, y: uv_strip(row, hp, u, min(1.0, ((y - floor) % 4.0) / 4.0)))
er, ehp = G['shopA']
fcd = dict(fc); fcd['d'] = fc['d'] - 0.25
emit(mb, fcd, sbox(min(U(ENT[0]), U(ENT[1])), floor, max(U(ENT[0]), U(ENT[1])), floor + 3.0), 'MID_Glazing',
     lambda u, y: uv_strip(er, ehp, 12.0 + 0.5 + (u - min(U(ENT[0]), U(ENT[1]))) / (ENT[1] - ENT[0]) * 3.0, min(1.0, (y - floor) / 3.0)))
for side_u in (17.0, 27.0):                                                     # bay reveals (aluminium)
    q0 = U(side_u); mb.quad('MID_Glazing', [P3(fc, q0, floor, 0), P3(fc, q0, floor + 7.4, 0), P3(fc, q0, floor + 7.4, -0.25), P3(fc, q0, floor, -0.25)], [uv_strip(G['alu'][0], 16, 0, 0.2), uv_strip(G['alu'][0], 16, 7.4, 0.2), uv_strip(G['alu'][0], 16, 7.4, 0.8), uv_strip(G['alu'][0], 16, 0, 0.8)], fc['t'] * (1 if side_u == 17.0 else -1) * (1 if U(1) > U(0) else -1))
mb.quad('MID_Glazing', [P3(fc, U(17.0), floor + 7.4, 0), P3(fc, U(27.0), floor + 7.4, 0), P3(fc, U(27.0), floor + 7.4, -0.25), P3(fc, U(17.0), floor + 7.4, -0.25)], strip_uv_alu := [uv_strip(G['alu'][0], 16, 0, 0.2), uv_strip(G['alu'][0], 16, 10, 0.2), uv_strip(G['alu'][0], 16, 10, 0.8), uv_strip(G['alu'][0], 16, 0, 0.8)], -Y)
# entrance canopy (projecting, gated against the road) + entrance platform up to the floor level
gu = (U(ENT[0]) + U(ENT[1])) / 2; cdep = 3.0
cq = Polygon([tuple(P3(fc, gu - 4.5, 0, 0)[[0, 2]]), tuple(P3(fc, gu + 4.5, 0, 0)[[0, 2]]), tuple(P3(fc, gu + 4.5, 0, cdep)[[0, 2]]), tuple(P3(fc, gu - 4.5, 0, cdep)[[0, 2]])])
while not ctx.clear(cq) and cdep > 1.0:
    cdep -= 0.5; cq = Polygon([tuple(P3(fc, gu - 4.5, 0, 0)[[0, 2]]), tuple(P3(fc, gu + 4.5, 0, 0)[[0, 2]]), tuple(P3(fc, gu + 4.5, 0, cdep)[[0, 2]]), tuple(P3(fc, gu - 4.5, 0, cdep)[[0, 2]])])
S.hbox_facet(mb, fc, gu - 4.5, gu + 4.5, floor + 3.4, floor + 3.75, 0, cdep, 'MID_Glazing', 'darkmetal'); IP['canopy_depth_m'] = cdep
ent_ground = TER.h(*W(22.0, -1.5)); ent_ground = grade if np.isnan(ent_ground) else float(ent_ground)
pdep = min(2.4, cdep)
if floor - ent_ground > 0.05:
    pq = Polygon([tuple(W(ENT[0] - 1.5, 0)), tuple(W(ENT[1] + 1.5, 0)), tuple(W(ENT[1] + 1.5, -pdep)), tuple(W(ENT[0] - 1.5, -pdep))])
    if ctx.clear(pq):
        lbox(ENT[0] - 1.5, ENT[1] + 1.5, -pdep, 0.0, ent_ground - 0.3, floor, mat='MID_Wall', col=True, tag='entrance_platform',
             side_uv=lambda L, H: [uv_strip(WALL['stone'], WALL_H, 0, 0), uv_strip(WALL['stone'], WALL_H, L, 0), uv_strip(WALL['stone'], WALL_H, L, H / 4), uv_strip(WALL['stone'], WALL_H, 0, H / 4)],
             top_uv=lambda sx, sz: [uv_strip(WALL['stone'], WALL_H, 0, 0), uv_strip(WALL['stone'], WALL_H, sx, 0), uv_strip(WALL['stone'], WALL_H, sx, sz / 4), uv_strip(WALL['stone'], WALL_H, 0, sz / 4)])
IP['entrance'] = dict(door_center=wp(22.0, 0.0), outside=wp(22.0, -pdep - 1.0, ent_ground), facing_out=yaw_deg(0, -1), width_m=ENT[1] - ENT[0], note='glass double doors, open passage (no door leaf), canopy above')
# --- west end (u = 0): wing part + sawtooth gable, one roller door into the hall
teeth = [(WING + k * 7.5, WING + (k + 1) * 7.5) for k in range(4)]
def end_sil(L_total_v):
    g = unary_union([sbox(0, y0, WING, wing_top + 0.9), sbox(WING, y0, Lv, y_low)] + [Polygon([(va, y_low), (vb, y_low), (va, y_high)]) for va, vb in teeth] + [sbox(va - 0.001, y_low, va + 0.25, y_high) for va, vb in teeth])
    return g
a, b = W(0, Lv), W(0, 0); n = -eu                                                # side u0 runs back -> front, local ul = Lv - v
sil = shapely.affinity.scale(end_sil(Lv), xfact=-1, yfact=1, origin=(Lv / 2, 0))
roller_w = (Lv - 30.0, Lv - 25.0)                                                # v 25..30 -> ul
ops_w = [(Lv - 30.0, Lv - 25.0, floor, floor + 5.0), (Lv - 6.5, Lv - 4.5, floor, floor + 3.0)]   # roller door; staff door in the wing (v 4.5..6.5)
bw = [(y0, floor + 1.2, 'MID_Wall', uv_wall('concrete', y0)), (floor + 1.2, y_high + 1, 'DOK_Industrial', uv_dok(CLAD, floor + 1.2, 4.0))]
fc, U = wall_poly(mb, a, b, n, sil, bw, ops_w)
recess(mb, fc, U, ops_w[0], 0.12, door_cell_uv('roller')); recess(mb, fc, U, ops_w[1], 0.12, door_cell_uv('steel'))
# --- east end (u = HL): wing part + gable, 3 dock doors to the yard (hall floor = dock level)
a, b = W(HL, 0), W(HL, Lv); n = eu
docks_v = [17.0, 24.5, 32.0]
ops_e = [(v - 2.0, v + 2.0, floor - 0.1, floor + 2.9) for v in docks_v] + [(4.5, 6.5, floor, floor + 3.0)]
fc, U = wall_poly(mb, a, b, n, end_sil(Lv), bw, ops_e)
for o in ops_e[:3]:
    recess(mb, fc, U, o, 0.12, door_cell_uv('dock')); uc = (U(o[0]) + U(o[1])) / 2
    S.hbox_facet(mb, fc, uc - 2.4, uc + 2.4, floor + 3.3, floor + 3.55, 0, 2.2, 'MID_Glazing', 'alu')
    for du in (-1.45, 1.45):
        p = P3(fc, uc + du, 0, 0.06); obox(mb, p[0], p[2], floor - 0.75, 0.25, 0.45, 0.12, yaw_of(np.array([fc['t'][0], fc['t'][2]])), 'rubber')
recess(mb, fc, U, ops_e[3], 0.12, door_cell_uv('steel'))
IP['docks'] = [dict(id=f'dock_{k + 1}', door_inside=wp(HL - 1.5, v), truck_bay_outside=wp(HL + 9.0, v, TER.h(*W(HL + 9.0, v))), truck_facing=yaw_deg(-1, 0)) for k, v in enumerate(docks_v)]
# --- back (v = Lv): hall wall with clerestory band
a, b = W(HL, Lv), W(0, Lv); n = ev
fc, U = wall_poly(mb, a, b, n, sbox(0, y0, HL, y_low), bands_hall(y_low), [(HL - 8.0, HL - 6.0, floor, floor + 3.0)])
recess(mb, fc, U, (HL - 8.0, HL - 6.0, floor, floor + 3.0), 0.12, door_cell_uv('steel'))
for k in range(1, 4):
    uu = U(k * 11.0); p = P3(fc, uu, 0, 0.12); obox(mb, p[0], p[2], y0 + 0.4, 0.12, y_low - y0 - 0.6, 0.12, yaw, 'galv')
# --- office wing roof (flat, gravel) + parapet top caps; hall/wing junction wall above the wing roof (v = WING, faces the front)
hquad(mb, 'MID_Roof', F, 0, HL, 0, WING, wing_top, [(p[0] / 2.1, p[2] / 2.1) for p in [P(0, 0, 0), P(HL, 0, 0), P(HL, WING, 0), P(0, WING, 0)]])
for (u0_, u1_, v0_, v1_) in ((0, HL, 0, 0.25), (0, 0.25, 0, WING), (HL - 0.25, HL, 0, WING)):
    lbox(u0_, u1_, v0_, v1_, wing_top, wing_top + 0.9, mat='MID_Wall', side_uv=lambda L, H: [uv_strip(WALL['concrete'], WALL_H, 0, 0), uv_strip(WALL['concrete'], WALL_H, L, 0), uv_strip(WALL['concrete'], WALL_H, L, H / 4), uv_strip(WALL['concrete'], WALL_H, 0, H / 4)],
         top_uv=lambda sx, sz: [uv_strip(G['alu'][0], 16, 0, 0.2), uv_strip(G['alu'][0], 16, sx, 0.2), uv_strip(G['alu'][0], 16, sx, 0.8), uv_strip(G['alu'][0], 16, 0, 0.8)])
for k in range(3):                                                               # AC units on the wing roof
    lbox(4 + k * 5.0, 6.5 + k * 5.0, 3.0, 4.2, wing_top, wing_top + 1.0, 'galv', side_uv=lambda L, H: [uvk('louvre' if False else 'galv', 0, 0.2), uvk('galv', L, 0.2), uvk('galv', L, 0.8), uvk('galv', 0, 0.8)])
# --- sawtooth roof: sloped seam roof (low at the back of each tooth) + north-light glazing facing the front; double-sided (visible from inside)
for va, vb in teeth:
    q = [P(0, vb, y_low), P(HL, vb, y_low), P(HL, va, y_high), P(0, va, y_high)]
    nrm = np.cross(q[1] - q[0], q[3] - q[0]); nrm = nrm / np.linalg.norm(nrm); nrm = nrm if nrm[1] > 0 else -nrm
    uvq = [uvk('seam', 0, 0.2), uvk('seam', HL, 0.2), uvk('seam', HL, 0.8), uvk('seam', 0, 0.8)]
    mb.quad('DOK_Industrial', q, uvq, nrm); mb.quad('DOK_Industrial', [p - Y * 0.05 for p in q], uvq, -nrm)
    g = [P(0, va, y_low), P(HL, va, y_low), P(HL, va, y_high), P(0, va, y_high)]
    gv = lambda: [uv_strip(G['ribbon'][0], G['ribbon'][1], 0, 0), uv_strip(G['ribbon'][0], G['ribbon'][1], HL, 0), uv_strip(G['ribbon'][0], G['ribbon'][1], HL, 1), uv_strip(G['ribbon'][0], G['ribbon'][1], 0, 1)]
    mb.quad('MID_Glazing', g, gv(), v3(-ev, 0)); mb.quad('MID_Glazing', [p + v3(ev, 0) * 0.03 for p in g], gv(), v3(ev, 0))
    lbox(0, HL, va - 0.15, va + 0.15, y_high, y_high + 0.2, 'galv')              # ridge flashing
    lbox(0, HL, vb - 0.25, vb + 0.25, y_low - 0.25, y_low + 0.02, 'galv')        # valley gutter
col_box(0, HL, WING, Lv, y_low, y_high + 0.2, 'hall_roof'); col_box(0, HL, 0, WING, wing_top, wing_top + 0.9, 'wing_roof')
# ================================================================ INTERIOR
# floor (epoxy cells 3 x 3 m) over hall + lobby, floor collision slab
def floor_cells(u0, u1, v0, v1, y):
    for uu in np.arange(u0, u1 - 1e-6, 3.0):
        for vv in np.arange(v0, v1 - 1e-6, 3.0):
            a_, b_ = min(uu + 3.0, u1), min(vv + 3.0, v1)
            hquad(mb, 'DOK_Industrial', F, uu, a_, vv, b_, y, floor_cell_uv(0, (a_ - uu) / 3.0, 0, (b_ - vv) / 3.0))
floor_cells(0.2, HL - 0.2, WING + 0.2, Lv - 0.2, floor + 0.005); floor_cells(17.2, 26.8, 0.3, WING - 0.1, floor + 0.005)
col_box(0, HL, WING, Lv, floor - 0.6, floor, 'hall_floor'); col_box(17.0, 27.0, 0.0, WING, floor - 0.6, floor, 'lobby_floor')
# inner faces of the hall walls (sandwich panels with the same openings)
ib = [(floor - 0.1, y_high + 1, 'DOK_Industrial', uv_dok('sandwich', floor, 4.0))]
wall_poly(mb, W(HL, Lv), W(0, Lv), ev, sbox(0, floor, HL, y_low), ib, [(HL - 8.0, HL - 6.0, floor, floor + 3.0)], inner=True)
hall_end = unary_union([sbox(WING, floor, Lv, y_low)] + [Polygon([(va, y_low), (vb, y_low), (va, y_high)]) for va, vb in teeth])
wall_poly(mb, W(HL, 0), W(HL, Lv), eu, hall_end, ib, ops_e[:3], inner=True)
wall_poly(mb, W(0, Lv), W(0, 0), -eu, shapely.affinity.scale(hall_end, xfact=-1, yfact=1, origin=(Lv / 2, 0)), ib, ops_w[:1], inner=True)
# partition wall hall | office wing at v = WING (hall side faces +v; door 20..24 into the lobby; foreman booth next to it)
a, b = W(0, WING), W(HL, WING); n = -ev
wall_poly(mb, a, b, n, sbox(0, floor, HL, y_high), [(floor, y_high + 0.01, 'DOK_Industrial', uv_dok('sandwich', floor, 4.0))], [(20.0, 24.0, floor, floor + 3.2)], inner=True)
col_box(0, 20.0, WING - 0.15, WING + 0.15, floor, wing_top, 'partition'); col_box(24.0, HL, WING - 0.15, WING + 0.15, floor, wing_top, 'partition')
col_box(20.0, 24.0, WING - 0.15, WING + 0.15, floor + 3.2, wing_top, 'partition_lintel')
# lobby box (u 17..27, v 0..9): side walls, partition face, ceiling; the rest of the wing is closed (offices, not enterable)
lb = [(floor, floor + 4.01, 'DOK_Industrial', uv_dok('sandwich', floor, 4.0))]
wall_poly(mb, W(17.0, WING), W(17.0, 0.25), -eu, sbox(0, floor, WING - 0.25, floor + 4.0), lb, inner=True)
wall_poly(mb, W(27.0, 0.25), W(27.0, WING), eu, sbox(0, floor, WING - 0.25, floor + 4.0), lb, inner=True)
wall_poly(mb, W(17.0, WING), W(27.0, WING), ev, sbox(0, floor, 10.0, floor + 4.0), lb, [(3.0, 7.0, floor, floor + 3.2)])
hquad(mb, 'DOK_Industrial', F, 17.0, 27.0, 0.25, WING, floor + 4.0, [uvk('white', 0, 0.2), uvk('white', 10, 0.2), uvk('white', 10, 0.8), uvk('white', 0, 0.8)], up=False)
col_box(0, 17.0, 0, WING, floor, wing_top, 'wing_west_closed'); col_box(27.0, HL, 0, WING, floor, wing_top, 'wing_east_closed')
col_box(17.0, 27.0, 0, WING, floor + 4.0, wing_top, 'lobby_ceiling')
col_box(17.0, ENT[0], -0.15, 0.25, floor, floor + 4.0, 'front_glass'); col_box(ENT[1], 27.0, -0.15, 0.25, floor, floor + 4.0, 'front_glass')
# reception / licence desk (job_offices desk rule: desk = entrance - 4.0 m along the door normal, NPC 0.8 m further in, player 1.2 m towards the door)
lbox(20.5, 23.5, 3.6, 4.4, floor, floor + 1.05, 'white', top='galv', col=True, tag='licence_desk')
lbox(20.4, 23.6, 3.55, 4.45, floor + 1.05, floor + 1.1, 'galv')
IP['licence_desk'] = dict(npc_desk=wp(22.0, 4.0), npc_stand=wp(22.0, 4.8), npc_facing=yaw_deg(0, -1), player_spot=wp(22.0, 2.8), player_facing=yaw_deg(0, 1),
                          job_id='factory_worker', note='work licence (رخصة العمل) is issued here')
IP['worker_spawn'] = dict(pos=wp(22.0, 7.0), facing=yaw_deg(0, 1))
IP['hall_door'] = dict(center=wp(22.0, WING), width_m=4.0)
# steel structure: columns on the tooth lines, beams under the valleys, light rows
for va, vb in teeth[1:]:
    for uu in (11.0, 22.0, 33.0):
        lbox(uu - 0.2, uu + 0.2, va - 0.2, va + 0.2, floor, y_low, 'blue', col=True, tag='column')
for va, vb in teeth:
    lbox(0.3, HL - 0.3, vb - 0.15, vb + 0.15, y_low - 0.7, y_low - 0.25, 'blue')
    for uu in np.arange(4.0, HL - 2, 6.0): lbox(uu - 0.8, uu + 0.8, (va + vb) / 2 - 0.12, (va + vb) / 2 + 0.12, y_low - 0.6, y_low - 0.45, 'white')
# aisle markings (yellow lines) and the forklift bay
def yline(u0, u1, v0, v1): hquad(mb, 'DOK_Industrial', F, u0, u1, v0, v1, floor + 0.012, [uvk('yellow', 0, 0.2), uvk('yellow', abs(u1 - u0), 0.2), uvk('yellow', abs(u1 - u0), 0.8), uvk('yellow', 0, 0.8)])
for vv in (20.0, 23.0): yline(0.5, HL - 0.5, vv - 0.06, vv + 0.06)
for uu in (19.5, 24.5): yline(uu - 0.06, uu + 0.06, WING + 0.3, 20.0); yline(uu - 0.06, uu + 0.06, 23.0, Lv - 4.0)
for (u0_, u1_, v0_, v1_) in ((33.0, 37.0, 32.9, 33.0), (33.0, 37.0, 37.0, 37.1), (33.0, 33.1, 33.0, 37.0), (36.9, 37.0, 33.0, 37.0)):
    hquad(mb, 'DOK_Industrial', F, u0_, u1_, v0_, v1_, floor + 0.012, [uvk('hazard', 0, 0.2), uvk('hazard', 4, 0.2), uvk('hazard', 4, 0.8), uvk('hazard', 0, 0.8)])
IP['forklift_spawn'] = dict(pos=wp(35.0, 35.0), facing=yaw_deg(0, -1), note='marked forklift bay (hazard stripes); docks are at the east wall')
# ---- machines (simple, realistic proportions; DOK swatches + control panel cell)
WS = []
def panel(u, v, facing):           # control pedestal: panel face towards the operator
    lbox(u - 0.3, u + 0.3, v - 0.2, v + 0.2, floor, floor + 1.1, 'galv')
    c = W(u, v); fd = -1 if facing < 0 else 1
    p = [P(u - 0.3, v + 0.21 * fd, floor + 1.15), P(u + 0.3, v + 0.21 * fd, floor + 1.15), P(u + 0.3, v + 0.21 * fd, floor + 1.75), P(u - 0.3, v + 0.21 * fd, floor + 1.75)]
    lbox(u - 0.3, u + 0.3, v - 0.2, v + 0.2, floor + 1.1, floor + 1.8, 'white')
    mb.quad('DOK_Industrial', p if fd < 0 else [p[1], p[0], p[3], p[2]], prop_uv('panel'), v3(ev * fd, 0))
def cnc(u, v, k):                  # CNC machining centre, operator side towards the aisle (+v)
    lbox(u - 1.6, u + 1.6, v - 1.1, v + 1.1, floor, floor + 0.35, 'galv', col=True, tag='cnc')
    lbox(u - 1.6, u + 1.6, v - 1.1, v + 1.1, floor + 0.35, floor + 2.3, 'white', col=True, tag='cnc')
    lbox(u - 1.6, u + 1.6, v - 1.1, v + 1.1, floor + 2.3, floor + 2.45, 'blue')
    g = [P(u - 1.0, v + 1.12, floor + 1.0), P(u + 0.6, v + 1.12, floor + 1.0), P(u + 0.6, v + 1.12, floor + 1.9), P(u - 1.0, v + 1.12, floor + 1.9)]
    mb.quad('MID_Glazing', [g[1], g[0], g[3], g[2]], [uv_strip(G['ribbon'][0], G['ribbon'][1], 0, 0.1), uv_strip(G['ribbon'][0], G['ribbon'][1], 1.6, 0.1), uv_strip(G['ribbon'][0], G['ribbon'][1], 1.6, 0.9), uv_strip(G['ribbon'][0], G['ribbon'][1], 0, 0.9)], v3(ev, 0))
    panel(u + 1.25, v + 1.45, 1)
    WS.append(dict(id=f'cnc_{k}', type='cnc_machining_centre', operate=wp(u + 1.25, v + 2.2), facing=yaw_deg(0, -1)))
def press(u, v, k):                # hydraulic press: two columns, crown, bed
    lbox(u - 1.4, u + 1.4, v - 1.0, v + 1.0, floor, floor + 0.9, 'green', col=True, tag='press')
    for du in (-1.15, 1.15): lbox(u + du - 0.25, u + du + 0.25, v - 0.6, v + 0.6, floor + 0.9, floor + 3.4, 'green')
    lbox(u - 1.5, u + 1.5, v - 0.8, v + 0.8, floor + 3.4, floor + 4.4, 'green'); lbox(u - 0.5, u + 0.5, v - 0.4, v + 0.4, floor + 2.2, floor + 3.4, 'galv')
    col_box(u - 1.5, u + 1.5, v - 1.0, v + 1.0, floor + 0.9, floor + 4.4, 'press')
    for du in (-1.6, 1.6): lbox(u + du - 0.05, u + du + 0.05, v + 1.1, v + 1.2, floor, floor + 1.6, 'yellow')            # light-curtain posts
    panel(u + 2.0, v + 1.3, 1)
    WS.append(dict(id=f'press_{k}', type='hydraulic_press', operate=wp(u, v + 2.0), facing=yaw_deg(0, -1)))
for k, uu in enumerate((3.5, 9.0, 14.5)): cnc(uu, 13.0, k + 1)
for k, uu in enumerate((34.0, 40.0)): press(uu, 13.5, k + 1)
# conveyor line (v 27..28.2, u 3..18) with two assembly stations on the aisle side
lbox(3.0, 18.0, 26.95, 28.25, floor + 0.85, floor + 0.95, 'rubber', col=False)
lbox(3.0, 18.0, 26.9, 27.0, floor + 0.7, floor + 1.05, 'galv'); lbox(3.0, 18.0, 28.2, 28.3, floor + 0.7, floor + 1.05, 'galv')
for uu in np.arange(3.5, 18.0, 2.5):
    for vv in (27.0, 28.15): lbox(uu - 0.05, uu + 0.05, vv - 0.05, vv + 0.05, floor, floor + 0.7, 'galv')
col_box(3.0, 18.0, 26.9, 28.3, floor, floor + 1.05, 'conveyor')
for k, uu in enumerate((7.0, 13.0)):
    WS.append(dict(id=f'assembly_{k + 1}', type='conveyor_station', operate=wp(uu, 26.2), facing=yaw_deg(0, 1)))
WS.append(dict(id='conveyor_load', type='conveyor_start', operate=wp(2.2, 27.6), facing=yaw_deg(1, 0)))
WS.append(dict(id='conveyor_unload', type='conveyor_end', operate=wp(18.8, 27.6), facing=yaw_deg(-1, 0)))
# workbenches (u 27..39, v 27) with tool boards
for k, uu in enumerate((28.0, 31.5, 35.0, 38.5)):
    lbox(uu - 1.0, uu + 1.0, 27.0, 27.8, floor + 0.85, floor + 0.92, side_uv=lambda L, H: prop_uv('timber'), top_uv=lambda sx, sz: prop_uv('timber'))
    for du in (-0.9, 0.9):
        for dv in (27.05, 27.75): lbox(uu + du - 0.04, uu + du + 0.04, dv - 0.04, dv + 0.04, floor, floor + 0.85, 'blue')
    lbox(uu - 1.0, uu + 1.0, 27.75, 27.82, floor + 0.92, floor + 1.9, 'galv')
    col_box(uu - 1.0, uu + 1.0, 27.0, 27.85, floor, floor + 1.9, 'workbench')
    WS.append(dict(id=f'bench_{k + 1}', type='workbench', operate=wp(uu, 26.3), facing=yaw_deg(0, 1)))
# pallet racking along the back wall (u 3..19, v 35.5..38.5): blue uprights, orange beams, pallets with wrapped loads
for bay in range(6):
    u0_ = 3.0 + bay * 2.7
    for uu in (u0_, u0_ + 2.7):
        for vv in (35.6, 38.4): lbox(uu - 0.05, uu + 0.05, vv - 0.05, vv + 0.05, floor, floor + 5.5, 'blue')
    for lvl, yy in enumerate((floor + 0.15, floor + 1.9, floor + 3.65)):
        if lvl: lbox(u0_, u0_ + 2.7, 35.55, 35.65, yy - 0.12, yy, 'orange'); lbox(u0_, u0_ + 2.7, 38.35, 38.45, yy - 0.12, yy, 'orange')
        for pk in range(2):
            pu = u0_ + 0.2 + pk * 1.3
            lbox(pu, pu + 1.2, 36.2, 37.8, yy, yy + 0.15, side_uv=lambda L, H: prop_uv('timber'), top_uv=lambda sx, sz: prop_uv('timber'))
            if (bay + lvl + pk) % 4: lbox(pu + 0.05, pu + 1.15, 36.25, 37.75, yy + 0.15, yy + 1.25, 'white')
col_box(3.0, 19.2, 35.5, 38.5, floor, floor + 5.5, 'racking')
IP['racking'] = dict(pick_points=[wp(3.0 + b_ * 2.7 + 1.35, 34.6) for b_ in range(6)], facing=yaw_deg(0, 1))
# foreman booth (glazed office in the hall next to the lobby door): u 26.5..31.5, v 9.2..12.7, door on the hall side
fu0, fu1, fv0, fv1, fh = 26.5, 31.5, WING + 0.15, WING + 3.6, floor + 2.8
gl_uv = lambda L_: [uv_strip(G['ribbon'][0], G['ribbon'][1], 0, 0), uv_strip(G['ribbon'][0], G['ribbon'][1], L_, 0), uv_strip(G['ribbon'][0], G['ribbon'][1], L_, 1), uv_strip(G['ribbon'][0], G['ribbon'][1], 0, 1)]
for (a_, b_, nrm_) in ((W(fu1, fv1), W(fu0, fv1), ev), (W(fu0, fv1), W(fu0, fv0), -eu), (W(fu1, fv0), W(fu1, fv1), eu)):
    L_ = float(np.linalg.norm(b_ - a_)); door = [(L_ - 2.1, L_ - 1.1, floor, floor + 2.1)] if np.allclose(nrm_, ev) else []
    fcb, Ub = wall_poly(mb, a_, b_, nrm_, sbox(0, floor, L_, fh), [(floor, floor + 1.0, 'DOK_Industrial', uv_dok('white', floor, 1.0)), (floor + 1.0, fh, 'MID_Glazing', lambda u, y: uv_strip(G['ribbon'][0], G['ribbon'][1], u, (y - floor - 1.0) / 1.8))], door)
    wall_poly(mb, a_, b_, nrm_, sbox(0, floor, L_, fh), [(floor, fh, 'DOK_Industrial', uv_dok('white', floor, 2.8))], door, inner=True)
hquad(mb, 'DOK_Industrial', F, fu0, fu1, fv0, fv1, fh, [uvk('galv', 0, 0.2), uvk('galv', 5, 0.2), uvk('galv', 5, 0.8), uvk('galv', 0, 0.8)])
hquad(mb, 'DOK_Industrial', F, fu0, fu1, fv0, fv1, fh - 0.02, [uvk('white', 0, 0.2), uvk('white', 5, 0.2), uvk('white', 5, 0.8), uvk('white', 0, 0.8)], up=False)
lbox(fu0 + 0.4, fu0 + 2.0, fv0 + 0.3, fv0 + 1.1, floor, floor + 0.75, 'white', top='galv')      # desk
col_box(fu0, fu0 + 0.1, fv0, fv1, floor, fh, 'booth'); col_box(fu1 - 0.1, fu1, fv0, fv1, floor, fh, 'booth')
col_box(fu0, fu1 - 2.6, fv1 - 0.1, fv1, floor, fh, 'booth'); col_box(fu1 - 1.6, fu1, fv1 - 0.1, fv1, floor, fh, 'booth'); col_box(fu0, fu1, fv0, fv1, fh - 0.1, fh, 'booth_roof')
IP['foreman'] = dict(npc_stand=wp(fu1 - 1.6, fv1 + 0.9), npc_facing=yaw_deg(0, 1), player_spot=wp(fu1 - 1.6, fv1 + 2.2), player_facing=yaw_deg(0, -1),
                     booth_desk=wp(fu0 + 1.2, fv0 + 0.7), note='foreman stands at the booth door facing the hall; gives the shift tasks')
IP['workstations'] = WS
# ================================================================ YARD: fence with truck gate + guard booth
land = LAND['land'].get(x['block']); yard = Polygon([tuple(W(HL + 0.3, 0.5)), tuple(W(Lu + 0.3, 0.5)), tuple(W(Lu + 0.3, Lv - 0.5)), tuple(W(HL + 0.3, Lv - 0.5))])
fence = [((HL, 0.6), (Lu, 0.6)), ((Lu, 0.6), (Lu, Lv - 0.6)), ((Lu, Lv - 0.6), (HL + 9.5, Lv - 0.6)), ((HL + 3.0, Lv - 0.6), (HL, Lv - 0.6))]   # gate gap u HL+3 .. HL+9.5 on the south side
fence_n = 0
for (u0_, v0_), (u1_, v1_) in fence:
    L_ = math.hypot(u1_ - u0_, v1_ - v0_); nseg = max(1, int(L_ // 2.5))
    for k in range(nseg + 1):
        uu, vv = u0_ + (u1_ - u0_) * k / nseg, v0_ + (v1_ - v0_) * k / nseg; gy_ = TER.h(*W(uu, vv)); gy_ = grade if np.isnan(gy_) else gy_
        c = W(uu, vv)
        if ctx.clear(box_poly(c[0], c[1], 0.12, 0.12, yaw)): obox(mb, c[0], c[1], gy_ - 0.3, 0.08, 2.5, 0.08, yaw, 'galv')
    cs = W((u0_ + u1_) / 2, (v0_ + v1_) / 2); gy_ = TER.h(*cs); gy_ = grade if np.isnan(gy_) else gy_; ang = yaw + math.atan2(v1_ - v0_, u1_ - u0_) * 1.0
    d2 = eu * (u1_ - u0_) + ev * (v1_ - v0_); ang = math.atan2(d2[1], d2[0])
    if ctx.clear(box_poly(cs[0], cs[1], L_, 0.2, ang)):
        for hy in (0.15, 1.15, 2.15): obox(mb, cs[0], cs[1], gy_ + hy, L_, 0.06, 0.05, ang, 'galv')
        obox(mb, cs[0], cs[1], gy_ - 0.3, L_, 0.5, 0.18, ang, mat='MID_Wall', side_uv=lambda L, H: [uv_strip(WALL['concrete'], WALL_H, 0, 0), uv_strip(WALL['concrete'], WALL_H, L, 0), uv_strip(WALL['concrete'], WALL_H, L, H / 4), uv_strip(WALL['concrete'], WALL_H, 0, H / 4)],
             top_uv=lambda sx, sz: [uv_strip(WALL['concrete'], WALL_H, 0, 0), uv_strip(WALL['concrete'], WALL_H, sx, 0), uv_strip(WALL['concrete'], WALL_H, sx, 0.05), uv_strip(WALL['concrete'], WALL_H, 0, 0.05)])
        ctx.col.append(dict(c=[float(cs[0]), gy_ + 1.1, float(cs[1])], size=[L_, 2.8, 0.15], yaw=ang, tag='fence')); fence_n += 1
gb = W(HL + 1.6, Lv - 2.4); gby = TER.h(*gb); gby = grade if np.isnan(gby) else gby               # guard booth at the gate
obox(mb, gb[0], gb[1], gby - 0.2, 2.4, 3.0, 2.4, yaw, side_uv=lambda L, H: [uvk('sandwich', 0, 0), uvk('sandwich', L, 0), uvk('sandwich', L, H / 4), uvk('sandwich', 0, H / 4)], top_uv=sw_top('galv'), col=True, ctx=ctx)
IP['yard_gate'] = dict(center=wp(HL + 6.25, Lv - 0.6, TER.h(*W(HL + 6.25, Lv - 0.6))), width_m=6.5, facing_in=yaw_deg(0, -1), note='truck gate from the south street into the dock yard')
# yard pallet stacks
for k in range(3):
    c = W(Lu - 2.5, 6.0 + k * 2.0); gy_ = TER.h(*c); gy_ = grade if np.isnan(gy_) else gy_
    for lv in range(3 - k % 2): obox(mb, c[0], c[1], gy_ + lv * 0.15, 1.2, 0.15, 1.0, yaw, side_uv=lambda L, H: prop_uv('timber'), top_uv=lambda sx, sz: prop_uv('timber'))
# exterior wall collision (thin boxes; the entrance and the hall door are open passages)
col_box(0, ENT[0], -0.15, 0.25, floor, wing_top + 0.9, 'front_wall') if False else None
col_box(0, 17.0, -0.15, 0.25, y0, wing_top + 0.9, 'front_wall'); col_box(27.0, HL, -0.15, 0.25, y0, wing_top + 0.9, 'front_wall')
col_box(17.0, 27.0, -0.15, 0.25, floor + 4.0, wing_top + 0.9, 'front_wall_top')
col_box(-0.15, 0.25, WING, Lv, y0, y_high, 'west_wall'); col_box(HL - 0.25, HL + 0.15, WING, Lv, y0, y_high, 'east_wall'); col_box(0, HL, Lv - 0.25, Lv + 0.15, y0, y_low, 'back_wall')
col_box(-0.15, 0.25, 0, WING, y0, wing_top + 0.9, 'west_wing_wall'); col_box(HL - 0.25, HL + 0.15, 0, WING, y0, wing_top + 0.9, 'east_wing_wall')
# ================================================================ save
info = dict(kind='factory', hall_m=[HL, Lv - WING], wing_depth_m=WING, floor_y=floor, docks=len(docks_v), workstations=len(WS), fence_segments=fence_n, tris=mb.n, blocked=ctx.blocked)
geo = {m: tuple(np.array(v, np.float32) for v in mb.d[m]) for m in S.MATS}
pickle.dump(dict(geo=geo, col=ctx.col, info=info), open(D + f'cache/gen/{bid}.pkl', 'wb'))
IP.update(meta=dict(building='b00788 Factory Docklands 1 (THE factory, job factory_worker)', generated_id=bid, coords='Godot world metres [x, y, z]; y = floor/ground height at that point',
                    yaw='degrees about +Y, 0 = facing -Z (Godot forward)', floor_y=floor, hall_extent=dict(corner_a=wp(0, WING), corner_b=wp(HL, Lv))))
json.dump(IP, open(D + 'out/factory_interaction_points.json', 'w'), indent=1, ensure_ascii=False)
print(info, 'front', front, 'yard_end', yard_end, 'road widths', {k: v for k, v in wid.items()})
