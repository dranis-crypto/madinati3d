# Docklands kit: geometry helpers on top of the Midtown v3 generator (s3_generate.MB, emit_poly_pieces, boxgeo, choose_style ...).
# Materials: MID_Wall / MID_Glazing / MID_Roof (shared with Midtown) + DOK_Industrial (tools/dok_layout.py).
import sys, math, numpy as np, shapely
sys.path.insert(0, '/home/claude/agents/buildings/tools'); sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools')
import s3_generate as S
from atlas_layout import WALL, WALL_H, G, uv_strip
from dok_layout import *
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
S.MATS = ('MID_Wall', 'MID_Glazing', 'MID_Roof', 'DOK_Industrial')
Y = np.array([0.0, 1.0, 0.0])
def v3(p2, y): return np.array([p2[0], y, p2[1]], float)
class Frame:
    """rectangle footprint: W(u, v) = O + u*eu + v*ev (xz), u in [0, Lu] (long side), v in [0, Lv]"""
    def __init__(s, pts):
        P = np.array(pts[:4], float); e = [P[(i + 1) % 4] - P[i] for i in range(4)]; i = int(np.argmax([np.linalg.norm(x) for x in e[:2]]))
        s.O = P[i]; s.eu = e[i] / np.linalg.norm(e[i]); s.Lu = float(np.linalg.norm(e[i]))
        nxt = P[(i + 2) % 4] - P[(i + 1) % 4]; s.Lv = float(np.linalg.norm(nxt)); s.ev = nxt / s.Lv   # from corner i+1 towards i+2
        if abs(np.dot(s.eu, s.ev)) > 1e-3: raise ValueError('not a rectangle')
    def W(s, u, v): return s.O + s.eu * u + s.ev * v
    def side(s, name):
        """(a, b, outward normal xz, length) of a side: 'v0' (v=0), 'u1', 'v1', 'u0'; a->b runs so that the outward normal is on the right"""
        c = s.W(s.Lu / 2, s.Lv / 2)
        a, b = {'v0': (s.W(0, 0), s.W(s.Lu, 0)), 'u1': (s.W(s.Lu, 0), s.W(s.Lu, s.Lv)), 'v1': (s.W(s.Lu, s.Lv), s.W(0, s.Lv)), 'u0': (s.W(0, s.Lv), s.W(0, 0))}[name]
        t = (b - a) / np.linalg.norm(b - a); n = np.array([t[1], -t[0]])
        if np.dot(n, (a + b) / 2 - c) < 0: n = -n
        return a, b, n, float(np.linalg.norm(b - a))
def facet(a, b, n):
    t3 = np.array([b[0] - a[0], 0, b[1] - a[1]]); t3 /= np.linalg.norm(t3); n3 = np.array([n[0], 0, n[1]])
    # s3.P3 uses t = (n.z, 0, -n.x): keep its convention so u grows along t; we recompute the u range for a->b
    t = np.array([n3[2], 0, -n3[0]]); fc = dict(n=n3, t=t, d=float(np.dot(v3(a, 0), n3)))
    ua, ub = float(np.dot(v3(a, 0), t)), float(np.dot(v3(b, 0), t))
    return fc, min(ua, ub), max(ua, ub)
P3 = S.P3
# ---------------------------------------------------------------- UV functions (u absolute metres along the facet, y metres)
def uv_dok(key, y0, h):        return lambda u, y: uvk(key, u, min(1.0, max(0.0, (y - y0) / h)))
def uv_wall(key, y0, h=4.0):   return lambda u, y: uv_strip(WALL[key], WALL_H, u, min(1.0, max(0.0, (y - y0) / h)))
def uv_glz(key, y0, h):        return lambda u, y: uv_strip(G[key][0], G[key][1], u, min(1.0, max(0.0, (y - y0) / h)))
def emit(mb, fc, geom, mat, uvf, w=0.0): S.emit_poly_pieces(mb, fc, geom, mat, uvf, w)
def quad_uv_cell(mb, mat, pts, uv4, n):  mb.quad(mat, pts, uv4, n)
def door_cell_uv(cell):
    u0, u1 = DOOR_CELLS[cell]; return [uv_door_row(u0 + 0.02, 0), uv_door_row(u1 - 0.02, 0), uv_door_row(u1 - 0.02, 1), uv_door_row(u0 + 0.02, 1)]
def floor_cell_uv(fu0=0, fu1=1, fv0=0, fv1=1):
    u0, u1 = FLOOR_CELL; a, b = u0 + 0.03 + fu0 * (u1 - u0 - 0.06), u0 + 0.03 + fu1 * (u1 - u0 - 0.06)
    return [uv_door_row(a, fv0), uv_door_row(b, fv0), uv_door_row(b, fv1), uv_door_row(a, fv1)]
def prop_uv(name):
    u0, u1, v0, v1 = PROP_CELLS[name]; return [uv_door_row(u0 + 0.02, v0 + 0.01), uv_door_row(u1 - 0.02, v0 + 0.01), uv_door_row(u1 - 0.02, v1 - 0.01), uv_door_row(u0 + 0.02, v1 - 0.01)]
def sw(key): return lambda L, H: [uvk(key, 0, 0.2), uvk(key, L, 0.2), uvk(key, L, 0.8), uvk(key, 0, 0.8)]
def sw_top(key): return lambda sx, sz: [uvk(key, 0, 0.2), uvk(key, sx, 0.2), uvk(key, sx, 0.8), uvk(key, 0, 0.8)]
# ---------------------------------------------------------------- boxes (+ collision record)
class Ctx:
    def __init__(s, bid, nogo): s.bid = bid; s.nogo = nogo; s.col = []; s.blocked = 0; s.props = 0
    def clear(s, poly):
        if s.nogo.intersects(poly): s.blocked += 1; return False
        return True
def obox(mb, cx, cz, y0, sx, sy, sz, yaw, side_key='galv', top_key=None, mat='DOK_Industrial', bottom=False, ctx=None, col=False, side_uv=None, top_uv=None):
    """oriented box: centre (cx, cz), from y0 up sy, sizes along local x (yaw dir) / z; DOK swatch UVs by default"""
    S.boxgeo(mb, (cx, y0, cz), sx, sy, sz, yaw, mat, mat, side_uv or sw(side_key), top_uv or sw_top(top_key or side_key), bottom)
    if col and ctx is not None: ctx.col.append(dict(c=[cx, y0 + sy / 2, cz], size=[sx, sy, sz], yaw=yaw))
def box_poly(cx, cz, sx, sz, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw); ax, az = np.array([ca, sa]), np.array([-sa, ca]); c = np.array([cx, cz])
    return Polygon([c + ax * i * sx / 2 + az * j * sz / 2 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def yaw_of(eu): return math.atan2(eu[1], eu[0])
# ---------------------------------------------------------------- walls with bands and openings
def wall(mb, a, b, n, bands, openings=(), gable=None):
    """bands: list of (y0, y1, mat, uvf). openings: list of (u0, u1, y0, y1) in LOCAL u (0..L from a). gable: (y_eave, y_ridge) adds a triangle to the top band"""
    fc, ua, ub = facet(a, b, n); L = ub - ua
    # local u from a: depends on t direction
    sgn = 1 if np.dot(v3(b, 0) - v3(a, 0), fc['t']) > 0 else -1
    U = lambda ul: (float(np.dot(v3(a, 0), fc['t'])) + sgn * ul)
    holes = unary_union([sbox(min(U(o[0]), U(o[1])), o[2], max(U(o[0]), U(o[1])), o[3]) for o in openings]) if openings else None
    for k, (y0, y1, mat, uvf) in enumerate(bands):
        g = sbox(ua, y0, ub, y1)
        if gable is not None and k == len(bands) - 1:
            ye, yr = gable; g = unary_union([g, Polygon([(ua, ye), (ub, ye), ((ua + ub) / 2, yr)])])
        if holes is not None: g = g.difference(holes)
        emit(mb, fc, g, mat, uvf)
    return fc, U
def recess(mb, fc, U, o, depth, back_uv, back_mat='DOK_Industrial', reveal_key='galv', double=True):
    """recessed opening o = (u0, u1, y0, y1) local: 4 reveal quads + back panel"""
    u0, u1 = sorted((U(o[0]), U(o[1]))); y0, y1 = o[2], o[3]; n = fc['n']; t = fc['t']
    rv = lambda a_, b_: [uvk(reveal_key, a_, 0.2), uvk(reveal_key, b_, 0.2), uvk(reveal_key, b_, 0.8), uvk(reveal_key, a_, 0.8)]
    mb.quad('DOK_Industrial', [P3(fc, u0, y0, 0), P3(fc, u1, y0, 0), P3(fc, u1, y0, -depth), P3(fc, u0, y0, -depth)], rv(u0, u1), Y)
    mb.quad('DOK_Industrial', [P3(fc, u0, y1, 0), P3(fc, u1, y1, 0), P3(fc, u1, y1, -depth), P3(fc, u0, y1, -depth)], rv(u0, u1), -Y)
    mb.quad('DOK_Industrial', [P3(fc, u0, y0, 0), P3(fc, u0, y1, 0), P3(fc, u0, y1, -depth), P3(fc, u0, y0, -depth)], rv(y0, y1), t)
    mb.quad('DOK_Industrial', [P3(fc, u1, y0, 0), P3(fc, u1, y1, 0), P3(fc, u1, y1, -depth), P3(fc, u1, y0, -depth)], rv(y0, y1), -t)
    mb.quad(back_mat, [P3(fc, u0, y0, -depth), P3(fc, u1, y0, -depth), P3(fc, u1, y1, -depth), P3(fc, u0, y1, -depth)], back_uv, n)
    if double:   # back side of the leaf (seen from inside the building), same texture
        mb.quad(back_mat, [P3(fc, u0, y0, -depth - 0.005), P3(fc, u1, y0, -depth - 0.005), P3(fc, u1, y1, -depth - 0.005), P3(fc, u0, y1, -depth - 0.005)], back_uv, -n)
def flip_uv_if_needed(fc, uv4):   # door textures must not be mirrored: P3 u grows along t
    return uv4
# ---------------------------------------------------------------- pitched roof (duo-pitch along the long axis, ridge at v = Lv/2)
def duo_roof(mb, F, ye, pitch_deg=6.0, over=0.35, ctx=None, rooflights=True, key='seam'):
    tp = math.tan(math.radians(pitch_deg)); yr = ye + F.Lv / 2 * tp
    def P(u, v):
        vv = min(max(v, 0), F.Lv); y = ye + (F.Lv / 2 - abs(vv - F.Lv / 2)) * tp - (max(0, -v) + max(0, v - F.Lv)) * tp
        p = F.W(u, v); return v3(p, y)
    for v0, v1 in ((-over, F.Lv / 2), (F.Lv / 2, F.Lv + over)):
        q = [P(-over, v0), P(F.Lu + over, v0), P(F.Lu + over, v1), P(-over, v1)]
        nrm = np.cross(q[1] - q[0], q[3] - q[0]); nrm = nrm if nrm[1] > 0 else -nrm
        uvq = [uvk(key, -over, 0.2), uvk(key, F.Lu + over, 0.2), uvk(key, F.Lu + over, 0.8), uvk(key, -over, 0.8)]
        mb.quad('DOK_Industrial', q, uvq, nrm / np.linalg.norm(nrm))
        # underside (visible from below at the overhang + inside open sheds)
        mb.quad('DOK_Industrial', [x - Y * 0.04 for x in q], uvq, -nrm / np.linalg.norm(nrm))
        if rooflights and F.Lu > 18:
            nl = int(F.Lu // 9)
            for k in range(nl):
                uc = (k + 0.5) * F.Lu / nl; a_, b_ = uc - 0.6, uc + 0.6; va, vb = (v0 + 2.0, v1 - 1.5) if v0 < 0 else (v0 + 1.5, v1 - 2.0)
                lq = [P(a_, va) + Y * 0.06, P(b_, va) + Y * 0.06, P(b_, vb) + Y * 0.06, P(a_, vb) + Y * 0.06]
                mb.quad('DOK_Industrial', lq, [uvk('poly', 0, 0.1), uvk('poly', 1.2, 0.1), uvk('poly', 1.2, 0.9), uvk('poly', 0, 0.9)], nrm / np.linalg.norm(nrm))
    # ridge cap + gutters
    yaw = yaw_of(F.eu); c = F.W(F.Lu / 2, F.Lv / 2)
    obox(mb, c[0], c[1], yr - 0.05, F.Lu + 2 * over, 0.18, 0.5, yaw, 'galv')
    for v in (-over, F.Lv + over):
        g = F.W(F.Lu / 2, v); obox(mb, g[0], g[1], ye - over * tp - 0.22, F.Lu + 2 * over, 0.2, 0.22, yaw, 'galv')
    if ctx is not None: ctx.col.append(dict(c=[*F.W(F.Lu / 2, F.Lv / 2)[:1], (ye + yr) / 2, F.W(F.Lu / 2, F.Lv / 2)[1]], size=[F.Lu, yr - ye, F.Lv], yaw=yaw, roof=True))
    return yr
def flat_roof(mb, F, y, parapet=0.9, wall_key='concrete'):
    q = [v3(F.W(0, 0), y), v3(F.W(F.Lu, 0), y), v3(F.W(F.Lu, F.Lv), y), v3(F.W(0, F.Lv), y)]
    mb.quad('MID_Roof', q, [(p[0] / 2.1, p[2] / 2.1) for p in q], Y)
# ---------------------------------------------------------------- wall with an arbitrary silhouette (local ul from a, y), bands, openings; optional inner face
def wall_poly(mb, a, b, n, sil, bands, openings=(), inner=False, thick=0.12):
    """sil: shapely Polygon in local (ul, y) with ul measured from a. inner=True emits the face looking inwards (same holes)."""
    if inner:
        L = float(np.linalg.norm(np.array(b) - np.array(a)))
        sil = shapely.affinity.scale(sil, xfact=-1, yfact=1, origin=(L / 2, 0)); openings = [(L - o[1], L - o[0], o[2], o[3]) for o in openings]; a, b, n = b, a, -np.array(n)
    fc, ua, ub = facet(a, b, n)
    if inner: fc['d'] += thick          # inner face sits one wall thickness inside the outer face
    sgn = 1 if np.dot(v3(b, 0) - v3(a, 0), fc['t']) > 0 else -1; a0 = float(np.dot(v3(a, 0), fc['t']))
    U = lambda ul: a0 + sgn * ul
    g = shapely.affinity.affine_transform(sil, [sgn, 0, 0, 1, a0, 0])
    if openings: g = g.difference(unary_union([sbox(min(U(o[0]), U(o[1])), o[2], max(U(o[0]), U(o[1])), o[3]) for o in openings]))
    for (y0, y1, mat, uvf) in bands:
        piece = g.intersection(sbox(-1e6, y0, 1e6, y1))
        if not piece.is_empty: emit(mb, fc, piece, mat, uvf)
    return fc, U
def hquad(mb, mat, F, u0, u1, v0, v1, y, uv4, up=True):
    q = [v3(F.W(u0, v0), y), v3(F.W(u1, v0), y), v3(F.W(u1, v1), y), v3(F.W(u0, v1), y)]
    mb.quad(mat, q, uv4, Y if up else -Y)
