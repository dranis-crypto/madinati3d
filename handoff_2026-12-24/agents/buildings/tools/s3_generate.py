# Stage 3: generate upgraded Midtown buildings (glTF coords: x, y up, z = Godot world coords).
# Input: cache/buildings.pkl (stage 1). Output: cache/generated.pkl {id: {mat: (P, N, UV) arrays}, stats}
import sys, json, pickle, hashlib, math, collections, numpy as np
import shapely.affinity
sys.path.insert(0, '/home/claude/agents/buildings/tools')
import shapely
from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree
from atlas_layout import *

MATS = ('MID_Wall', 'MID_Glazing', 'MID_Roof')
Y = np.array([0.0, 1.0, 0.0])
TOTAL_BUDGET = 400000

def rnd(bid, salt):
    return int(hashlib.md5(f'{bid}:{salt}'.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF

class MB:
    def __init__(s): s.d = {m: ([], [], []) for m in MATS}; s.n = 0
    def tri(s, m, ps, uvs, nexp):
        a, b, c = ps; fn = np.cross(b - a, c - a); l = np.linalg.norm(fn)
        if l < 1e-7: return
        if np.dot(fn, nexp) < 0: b, c = c, b; uvs = (uvs[0], uvs[2], uvs[1]); fn = -fn
        fn = fn / l; P, N, U = s.d[m]
        P += [a, b, c]; N += [fn, fn, fn]; U += list(uvs); s.n += 1
    def quad(s, m, ps, uvs, nexp):
        s.tri(m, (ps[0], ps[1], ps[2]), (uvs[0], uvs[1], uvs[2]), nexp)
        s.tri(m, (ps[0], ps[2], ps[3]), (uvs[0], uvs[2], uvs[3]), nexp)

def boxgeo(mb, c, sx, sy, sz, rot, mat_side, mat_top, side_uv, top_uv, bottom=False):
    """axis box centred at c (x,z), y from c[1] to c[1]+sy, rotated by rot around Y. side_uv(len_m, h_m)-> 4 uvs"""
    cr, sr = math.cos(rot), math.sin(rot); ax = np.array([cr, 0, sr]); az = np.array([-sr, 0, cr])
    base = np.array([c[0], c[1], c[2]])
    corners = [base + ax * (i * sx / 2) + az * (j * sz / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]; L = np.linalg.norm(b - a); mid = (a + b) / 2; nrm = mid - base; nrm[1] = 0; nrm /= np.linalg.norm(nrm)
        mb.quad(mat_side, (a, b, b + Y * sy, a + Y * sy), side_uv(L, sy), nrm)
    top = [p + Y * sy for p in corners]
    mb.quad(mat_top, top, top_uv(sx, sz), Y)
    if bottom: mb.quad(mat_top, corners, top_uv(sx, sz), -Y)

def strip_uv(key, u0, u1, f0, f1, atlas='G'):
    """4 uvs (u0,f0) (u1,f0) (u1,f1) (u0,f1) for a horizontal strip, u in metres, f = fraction of strip height"""
    row, h = (G[key] if atlas == 'G' else (WALL[key], WALL_H))
    return [uv_strip(row, h, u0, f0), uv_strip(row, h, u1, f0), uv_strip(row, h, u1, f1), uv_strip(row, h, u0, f1)]

# ------------------------------------------------------------------ analysis
def facets_of(tri, inward=False):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); a = np.linalg.norm(n, axis=1); nn = n / (a[:, None] + 1e-12)
    wall = (np.abs(nn[:, 1]) < 0.3) & (a > 1e-6)
    idx = np.flatnonzero(wall); out = []
    if not len(idx): return out, nn, a
    h = nn[idx][:, [0, 2]]; h /= np.linalg.norm(h, axis=1)[:, None]
    ang = np.degrees(np.arctan2(h[:, 1], h[:, 0]))
    order = np.argsort(ang); groups = []; cur = [order[0]]
    for i, j in zip(order[:-1], order[1:]):
        if ang[j] - ang[i] < 2.5: cur.append(j)
        else: groups.append(cur); cur = [j]
    groups.append(cur)
    if len(groups) > 1 and ang[order[0]] + 360 - ang[order[-1]] < 2.5: groups[0] += groups.pop()
    for g in groups:
        g = np.array(g); w = a[idx[g]]
        hv = (h[g] * w[:, None]).sum(0); hv /= np.linalg.norm(hv); nv = np.array([hv[0], 0, hv[1]])
        d = tri[idx[g]].mean(1) @ nv; o = np.argsort(d); sub = [[o[0]]]
        for i, j in zip(o[:-1], o[1:]):
            if d[j] - d[i] < 0.25: sub[-1].append(j)
            else: sub.append([j])
        for s_ in sub:
            ti = idx[g[np.array(s_)]]; dd = float(np.average(tri[ti].mean(1) @ nv, weights=a[ti]))
            t = np.array([nv[2], 0, -nv[0]])
            polys = []
            for T in tri[ti]:
                q = [(float(p @ t), float(p[1])) for p in T]
                pg = Polygon(q)
                if pg.area > 1e-5: polys.append(pg)
            if not polys: continue
            if inward:     # snapped shells: if the averaged plane enters the road, use the vertex extreme (min or max) that is clear of it
                ub = (min(p.bounds[0] for p in polys), max(p.bounds[2] for p in polys))
                seg = lambda d_: shapely.LineString([tuple((nv * d_ + t * u)[[0, 2]]) for u in ub])
                if ROAD_T.intersects(seg(dd)):
                    dv = tri[ti].reshape(-1, 3) @ nv
                    for cand in (float(dv.min()), float(dv.max())):
                        if not ROAD_T.intersects(seg(cand)): dd = cand; break
            U = unary_union([p.buffer(0.04, join_style='mitre') for p in polys]).buffer(-0.04, join_style='mitre')
            U = U.simplify(0.02)
            for pg in (U.geoms if isinstance(U, MultiPolygon) else [U]):
                if pg.area < 0.05: continue
                try: pq = shapely.set_precision(shapely.make_valid(pg).buffer(0), 0.001)
                except Exception: pq = pg.buffer(0)
                for pz in (pq.geoms if hasattr(pq, 'geoms') else [pq]):
                    if pz.geom_type == 'Polygon' and pz.area >= 0.05: out.append(dict(n=nv, t=t, d=dd, poly=pz))
    return out, nn, a

def roof_regions(tri, nn, a):
    idx = np.flatnonzero((nn[:, 1] > 0.95) & (a > 1e-6)); regs = []
    if not len(idx): return regs
    lv = tri[idx, :, 1].mean(1); o = np.argsort(lv); grp = [[o[0]]]
    for i, j in zip(o[:-1], o[1:]):
        if lv[j] - lv[i] < 0.3: grp[-1].append(j)
        else: grp.append([j])
    for g in grp:
        ti = idx[np.array(g)]
        U = unary_union([Polygon(T[:, [0, 2]]).buffer(0.02, join_style='mitre') for T in tri[ti] if Polygon(T[:, [0, 2]]).area > 1e-5])
        if U.is_empty: continue
        U = U.buffer(-0.02, join_style='mitre').simplify(0.03)
        for pg in (U.geoms if isinstance(U, MultiPolygon) else [U]):
            if pg.area > 0.5: regs.append(dict(y=float(tri[ti, :, 1].max()), poly=shapely.geometry.polygon.orient(pg, 1)))
    return regs

# ------------------------------------------------------------------ style
# level-design overrides: the car park moved to a lower building, so b01516 is an ordinary tower (decor) now
TYPE_OVERRIDE = {'b01516': 'decor'}
import os, glob as _glob, shapely.wkb
ASSIGN = {} if os.environ.get('NO_ASSIGN') else (json.load(open('/home/claude/agents/buildings/cache/assign.json')) if os.path.exists('/home/claude/agents/buildings/cache/assign.json') else {})
# road footprint (midtown + soho, the cut_glb reference) and the hospital site: no generated geometry may enter them
ROAD = shapely.unary_union([shapely.wkb.loads(open(f, 'rb').read()) for f in sorted(_glob.glob('/home/claude/roadgen/work/*_footprint.wkb'))])
NOGO = shapely.unary_union([ROAD, box(-10, -190, 66, -110)]); shapely.prepare(NOGO)
ROAD_T = ROAD.buffer(-0.05); shapely.prepare(ROAD_T)

def choose_style(e, h, area, bid):
    t = TYPE_OVERRIDE.get(bid, e['type']); r = rnd(bid, 'style'); rw = rnd(bid, 'wall')
    if t in ('lowrise',) or (t == 'decor' and h <= 40 and area < 650 and r < 0.28):
        st = 'resi'; wall = 'tile' if rw < 0.55 else 'plaster'
    elif h >= 90: st = 'curtain'; wall = 'stone'
    elif h >= 45: st = 'curtain' if r < 0.4 else ('ribbon' if r < 0.72 else 'grid'); wall = ['stone', 'tile', 'concrete'][int(rw * 3)]
    else:
        st = 'ribbon' if r < 0.33 else ('punched' if r < 0.8 else 'grid'); wall = ['stone', 'tile', 'concrete', 'plaster'][int(rw * 4)]
        if st == 'grid' and wall in ('tile', 'plaster'): wall = 'concrete'
    if t == 'parking_garage' and h <= 40: st, wall = 'garage', 'concrete'   # open decks only on a believable car-park height
    f = {'resi': 3.05, 'curtain': 4.0, 'ribbon': 3.7, 'grid': 3.8, 'punched': 3.6, 'garage': 3.0}[st]
    g = 3.5 if st == 'resi' else (5.0 if st == 'curtain' else 4.5)
    cw = CURTAIN_KEYS[int(rnd(bid, 'cwtint') * 3)]
    if bid in ASSIGN: wall = ASSIGN[bid]['wall']; cw = ASSIGN[bid].get('curtain', cw)
    # shopfront variety: each building has its own mix of 2-4 shop interiors, one entrance type, a plinth and a fascia finish
    rr = np.random.default_rng(int(rnd(bid, 'shopmix') * 1e9))
    mix = [int(x) for x in rr.choice(SHOP_TYPES, int(rr.integers(2, 5)), replace=False)]
    return dict(style=st, wall=wall, f=f, g=g, curtain=cw, win_var=int(rnd(bid, 'wv') * 8), resi_var=int(rnd(bid, 'rv') * 8),
                uoff=rnd(bid, 'uoff') * 16, bay={'punched': 3.2, 'grid': 3.2, 'resi': 3.4}.get(st, 3.2) + (rnd(bid, 'bay') - 0.5) * 0.4,
                shopmix=mix, entrance=SHOP_ENTRANCES[int(rnd(bid, 'entv') * 2)],
                plinth=['granite', 'granite', 'stone', 'darkmetal'][int(rnd(bid, 'plinth') * 4)] if wall != 'stone' else ['granite', 'darkmetal'][int(rnd(bid, 'plinth') * 2)],
                fascia=[None, 'darkmetal', 'alu', 'granite'][int(rnd(bid, 'fascia') * 4)])

# ------------------------------------------------------------------ geometry emitters
def P3(fc, u, y, w=0.0):
    return fc['n'] * fc['d'] + fc['t'] * u + Y * y + fc['n'] * w

def emit_poly_pieces(mb, fc, geom, mat, uvfun, w=0.0):
    """triangulate a (multi)polygon in facet (u,y) space; uvfun(u, y) -> uv"""
    if geom.is_empty: return
    gs = geom.geoms if hasattr(geom, 'geoms') else [geom]
    for g in gs:
        if g.geom_type != 'Polygon' or g.area < 1e-4: continue
        x0, y0, x1, y1 = g.bounds
        if abs(g.area - (x1 - x0) * (y1 - y0)) < 1e-4:
            q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            mb.quad(mat, [P3(fc, a, b, w) for a, b in q], [uvfun(a, b) for a, b in q], fc['n']); continue
        for T in shapely.constrained_delaunay_triangles(g).geoms:
            c = list(T.exterior.coords)[:3]
            mb.tri(mat, [P3(fc, a, b, w) for a, b in c], [uvfun(a, b) for a, b in c], fc['n'])

def local_bottom(pg, a, b):
    ys = []
    for u in np.linspace(a, b, 6):
        ln = pg.intersection(LineString([(u, -1e4), (u, 1e4)]))
        if not ln.is_empty: ys.append(ln.bounds[1])
    return max(ys) if ys else pg.bounds[1]

def slice_rows(geom, y0, y1, step):
    """cut a geometry into horizontal bands of max height `step`, starting at y0 -> list of (band_y0, piece)"""
    out = []; y = y0
    while y < y1 - 1e-3:
        yb = min(y1, y + step); pc = geom.intersection(box(-1e5, y, 1e5, yb))
        if not pc.is_empty and pc.area > 1e-4: out.append((y, pc))
        y = yb
    return out

def wall_uvf(sty, L, rowh, key=None):
    key = key or sty['wall']; sc = max(4.0, rowh)
    return lambda u, y: uv_strip(WALL[key], WALL_H, u + sty['uoff'], min(1.0, (y - L) / sc))

def granite_uvf(L, kind='granite'):
    if kind == 'stone': return lambda u, y: uv_strip(WALL['stone'], WALL_H, u, min(1.0, (y - L) / 4.0))
    if kind == 'darkmetal': row, h = G['darkmetal']; return lambda u, y: uv_strip(row, h, u, 0.5)
    row, h = G['granite']
    return lambda u, y: uv_strip(row, h, u, (y - L))

def opening(mb, fc, o, sty, glass_uv, depth, reveal_mat='MID_Wall', reveal_key=None, sill=False):
    u0, u1, v0, v1 = o[:4]; n = fc['n']; t = fc['t']
    if reveal_mat == 'MID_Wall':
        k = reveal_key or sty['wall']; rv = lambda a, b, f0, f1: [uv_strip(WALL[k], WALL_H, a, f0), uv_strip(WALL[k], WALL_H, b, f0), uv_strip(WALL[k], WALL_H, b, f1), uv_strip(WALL[k], WALL_H, a, f1)]
    else:
        rv = lambda a, b, f0, f1: strip_uv('granite', a, b, f0, f1)
    df = depth / 4.0 if reveal_mat == 'MID_Wall' else depth
    # sill/bottom (faces up), head (faces down), jambs
    mb.quad(reveal_mat, [P3(fc, u0, v0, 0), P3(fc, u1, v0, 0), P3(fc, u1, v0, -depth), P3(fc, u0, v0, -depth)], rv(u0, u1, 0, df), Y)
    mb.quad(reveal_mat, [P3(fc, u0, v1, 0), P3(fc, u1, v1, 0), P3(fc, u1, v1, -depth), P3(fc, u0, v1, -depth)], rv(u0, u1, 0, df), -Y)
    mb.quad(reveal_mat, [P3(fc, u0, v0, 0), P3(fc, u0, v1, 0), P3(fc, u0, v1, -depth), P3(fc, u0, v0, -depth)], rv(v0, v1, 0, df), t)
    mb.quad(reveal_mat, [P3(fc, u1, v0, 0), P3(fc, u1, v1, 0), P3(fc, u1, v1, -depth), P3(fc, u1, v0, -depth)], rv(v0, v1, 0, df), -t)
    mb.quad('MID_Glazing', [P3(fc, u0, v0, -depth), P3(fc, u1, v0, -depth), P3(fc, u1, v1, -depth), P3(fc, u0, v1, -depth)], glass_uv, n)
    if sill:
        a, b = u0 - 0.06, u1 + 0.06; y0, y1, w = v0 - 0.07, v0, 0.07
        mb.quad('MID_Glazing', [P3(fc, a, y0, w), P3(fc, b, y0, w), P3(fc, b, y1, w), P3(fc, a, y1, w)], strip_uv('alu', a, b, 0, 0.14), n)
        mb.quad('MID_Glazing', [P3(fc, a, y1, 0), P3(fc, b, y1, 0), P3(fc, b, y1, w), P3(fc, a, y1, w)], strip_uv('alu', a, b, 0.2, 0.34), Y)
        mb.quad('MID_Glazing', [P3(fc, a, y0, 0), P3(fc, b, y0, 0), P3(fc, b, y0, w), P3(fc, a, y0, w)], strip_uv('alu', a, b, 0.4, 0.54), -Y)

def hbox_facet(mb, fc, u0, u1, y0, y1, w0, w1, mat, uvk, atlas='G', ends=True):
    """projecting horizontal box on a facet (bands, cornices, canopies, balcony slabs)"""
    n = fc['n']; t = fc['t']
    if atlas == 'W': uvq = lambda a, b, f0, f1: [uv_strip(WALL[uvk], WALL_H, a, f0), uv_strip(WALL[uvk], WALL_H, b, f0), uv_strip(WALL[uvk], WALL_H, b, f1), uv_strip(WALL[uvk], WALL_H, a, f1)]
    else: uvq = lambda a, b, f0, f1: strip_uv(uvk, a, b, f0, f1)
    hs = 4.0 if atlas == 'W' else G[uvk][1] / PXM
    fr = lambda h: min(1.0, h / hs)
    mb.quad(mat, [P3(fc, u0, y0, w1), P3(fc, u1, y0, w1), P3(fc, u1, y1, w1), P3(fc, u0, y1, w1)], uvq(u0, u1, 0, fr(y1 - y0)), n)
    mb.quad(mat, [P3(fc, u0, y1, w0), P3(fc, u1, y1, w0), P3(fc, u1, y1, w1), P3(fc, u0, y1, w1)], uvq(u0, u1, 0, fr(w1 - w0)), Y)
    mb.quad(mat, [P3(fc, u0, y0, w0), P3(fc, u1, y0, w0), P3(fc, u1, y0, w1), P3(fc, u0, y0, w1)], uvq(u0, u1, 0, fr(w1 - w0)), -Y)
    if ends:
        for uu, sgn in ((u0, -1), (u1, 1)):
            mb.quad(mat, [P3(fc, uu, y0, w0), P3(fc, uu, y0, w1), P3(fc, uu, y1, w1), P3(fc, uu, y1, w0)], uvq(w0, w1, 0, fr(y1 - y0)), t * sgn)

def vbox_facet(mb, fc, u, y0, y1, half, w1, mat, key):
    """vertical fin / pier projecting from the facet (texture runs along the height)"""
    n = fc['n']; t = fc['t']; hs = G[key][1] / PXM; fr = min(1.0, w1 / hs)
    mb.quad(mat, [P3(fc, u - half, y0, w1), P3(fc, u + half, y0, w1), P3(fc, u + half, y1, w1), P3(fc, u - half, y1, w1)],
            [uv_strip(G[key][0], G[key][1], y0, 0), uv_strip(G[key][0], G[key][1], y0, min(1, 2 * half / hs)), uv_strip(G[key][0], G[key][1], y1, min(1, 2 * half / hs)), uv_strip(G[key][0], G[key][1], y1, 0)], n)
    for uu, sgn in ((u - half, -1), (u + half, 1)):
        mb.quad(mat, [P3(fc, uu, y0, 0), P3(fc, uu, y0, w1), P3(fc, uu, y1, w1), P3(fc, uu, y1, 0)],
                [uv_strip(G[key][0], G[key][1], y0, 0), uv_strip(G[key][0], G[key][1], y0, fr), uv_strip(G[key][0], G[key][1], y1, fr), uv_strip(G[key][0], G[key][1], y1, 0)], t * sgn)
    mb.quad(mat, [P3(fc, u - half, y1, 0), P3(fc, u + half, y1, 0), P3(fc, u + half, y1, w1), P3(fc, u - half, y1, w1)], strip_uv(key, u - half, u + half, 0, fr), Y)

# ------------------------------------------------------------------ main per-building generator
def build(bid, B, ctx, lod):
    e = B['entry']; tri = dedupe_tris(B['tri']); B = dict(B, tri=tri, parts=remap_parts(B, tri)); base = float(tri[:, :, 1].min()); top = float(tri[:, :, 1].max()); h = top - base
    fp = Polygon(e['footprint']).buffer(0); sty = choose_style(e, h, e['area_m2'], bid); st = sty['style']
    mb = MB(); info = dict(style=st, wall=sty['wall'], lod=lod, masts=0, rooftop=0, windows=0, shops=0, balconies=0, party=0)
    # ---- masts: separate welded parts with a tiny footprint (defect 2: never get windows)
    mast_faces = np.zeros(len(tri), bool)
    if len(B['parts']) > 1:
        big = max(B['parts'], key=len)
        for p in B['parts']:
            if p is big: continue
            xz = tri[p][:, :, [0, 2]].reshape(-1, 2); ext = np.ptp(xz, 0)
            if min(ext) < 3.0 and ext[0] * ext[1] < 14: mast_faces[p] = True; info['masts'] += 1
    fcs, nn, a = facets_of(tri[~mast_faces], inward=B.get('snap_m', 0) > 0)
    regs = roof_regions(tri[~mast_faces], nn, a)
    # main roof levels
    reg_tree = [(r, prep(r['poly'].buffer(0.4))) for r in regs]
    def region_at(x, z, y):
        best = None
        for r, pr in reg_tree:
            if abs(r['y'] - y) < 0.4 and pr.contains(Point(x, z)): best = r if best is None or r['poly'].area > best['poly'].area else best
        return best
    nb_geoms = ctx['nb_tree']
    def clear_poly(q):
        if not q.is_valid or q.area < 1e-6: q = q.buffer(0.005)
        if NOGO.intersects(q): info['blocked'] = info.get('blocked', 0) + 1; return False
        for k in nb_geoms.query(q):
            if ctx['nb_list'][k]['id'] != bid and ctx['nb_polys'][k].buffer(-0.05).intersects(q): info['blocked'] = info.get('blocked', 0) + 1; return False
        return True
    def clear(fc, u0, u1, w):
        a, b, c, d = (P3(fc, u0, 0, 0), P3(fc, u1, 0, 0), P3(fc, u1, 0, w), P3(fc, u0, 0, w))
        return clear_poly(Polygon([(p[0], p[2]) for p in (a, b, c, d)]))
    def neighbour_top(x, z):
        hits = nb_geoms.query(Point(x, z)); tops = []
        for k in hits:
            nb = ctx['nb_list'][k]
            if nb['id'] != bid and ctx['nb_polys'][k].contains(Point(x, z)): tops.append(base + nb['height_m'])
        return max(tops) if tops else None
    # floor lines
    def floor_lines(y_top):
        ls = [base, base + sty['g']]
        while ls[-1] + sty['f'] <= y_top + 0.01: ls.append(ls[-1] + sty['f'])
        return ls
    resi_front = None
    if st == 'resi':
        cands = [fc for fc in fcs if fc['poly'].bounds[1] < base + 1.5]
        if cands: resi_front = max(cands, key=lambda fc: fc['poly'].bounds[2] - fc['poly'].bounds[0])
    shop_ok_type = e['type'] not in ('lowrise',)
    for fc in fcs:
        pg = fc['poly']; pp = prep(pg); u0f, y0f, u1f, y1f = pg.bounds; W = u1f - u0f; Hf = y1f - y0f
        mid = P3(fc, (u0f + u1f) / 2, y0f, 0)
        # classify: rooftop structure / small volume (no windows)
        tr = region_at(*(P3(fc, (u0f + u1f) / 2, y1f, -0.3)[[0, 2]]), y1f)
        top_area = tr['poly'].area if tr is not None else 0
        rooftop = (y0f > base + 2.5) and top_area < max(60, 0.15 * fp.area) and Hf < 8.0
        tiny = W < 1.6 or (top_area < 14 and W < 3.2 and y0f > base + 2.5)
        out = P3(fc, (u0f + u1f) / 2, min(y0f + 2, y1f), 1.2)
        nt = neighbour_top(out[0], out[2])
        party_top = nt if nt is not None else -1e9
        if nt is not None: info['party'] += 1
        rows = floor_lines(y1f)
        def uvw(L, rowh, key=None): return wall_uvf(sty, L, rowh, key)
        if tiny or rooftop:
            info['rooftop'] += 1; k = 'concrete' if sty['wall'] != 'plaster' else 'plaster'
            for yb, pc in slice_rows(pg, y0f, y1f, 4.0): emit_poly_pieces(mb, fc, pc, 'MID_Wall', uvw(yb, 4.0, k))
            # louvre band on plant rooms
            if rooftop and not tiny and W > 2.5 and Hf > 2.4 and pp.contains(box(u0f + 0.4, y0f + 0.4, u1f - 0.4, y0f + 2.2)) and clear(fc, u0f + 0.5, u1f - 0.5, 0.04):
                mb.quad('MID_Glazing', [P3(fc, u0f + 0.5, y0f + 0.5, 0.03), P3(fc, u1f - 0.5, y0f + 0.5, 0.03), P3(fc, u1f - 0.5, y0f + 2.0, 0.03), P3(fc, u0f + 0.5, y0f + 2.0, 0.03)],
                        strip_uv('louvre', 0, W - 1.0, 0, 1), fc['n'])
            continue
        # -------- per row
        street = nt is None and W >= 4.5
        is_front = fc is resi_front
        for ri in range(len(rows)):
            L = rows[ri]; Lt = rows[ri + 1] if ri + 1 < len(rows) else y1f
            if ri == len(rows) - 1: Lt = y1f
            if Lt - L < 0.05: continue
            slab = pg.intersection(box(-1e5, L, 1e5, Lt))
            if slab.is_empty or slab.area < 1e-3: continue
            ground = ri == 0
            below_nb = Lt <= party_top + 0.3
            ops = []; kind = None; depth = 0.15; gl_uv = None
            corner = 0.7
            if below_nb:
                kind = None
            elif ground:
                Lg = max(L, y0f)
                if st == 'garage':
                    kind = 'garage'
                elif street and shop_ok_type and st != 'resi' or (st == 'resi' and street and W > 9 and rnd(bid, 'resishop') < 0.5):
                    kind = 'shop'; wu = W - 2 * 0.6; nbay = max(1, int(round(wu / 5.0))); bw = wu / nbay; gh = min(3.0, Lt - Lg - 0.6)
                    ent = nbay // 2 if is_front or rnd(bid, 'ent' + str(round(fc['d']))) < 0.6 else -1
                    Lg = y0f if y0f < L + 1.0 else Lg
                    if gh > 2.2:
                        for k in range(nbay):
                            a_ = u0f + 0.6 + k * bw + 0.3; b_ = u0f + 0.6 + (k + 1) * bw - 0.3
                            lb = local_bottom(pg, a_ - 0.2, b_ + 0.2) + 0.01
                            gh_k = min(3.0, Lt - lb - 0.6)
                            if gh_k > 2.2: ops.append((a_, b_, lb, lb + gh_k, k == ent))
                    depth = 0.3
                else:
                    kind = 'win_ground'
            else:
                kind = st if st != 'resi' else ('resi_bal' if is_front else 'resi')
                if lod >= 2 and kind in ('punched', 'grid', 'resi'): kind = 'ribbon'
            # build openings for upper kinds
            f_h = Lt - L
            if kind == 'garage' and not ground: kind = 'garage_deck'
            if kind in ('punched', 'grid', 'resi', 'resi_bal', 'win_ground'):
                if kind == 'win_ground':
                    ww, s0, s1 = 1.5, 1.0, min(2.9, f_h - 0.8); depth = 0.15
                elif kind == 'punched': ww, s0, s1 = 1.6, 0.85, min(0.85 + 2.0, f_h - 0.55); depth = 0.18
                elif kind == 'grid': ww, s0, s1 = sty['bay'] - 0.75, 0.75, f_h - 0.45; depth = 0.32
                elif kind == 'resi': ww, s0, s1 = 1.3, 1.0, min(2.3, f_h - 0.55); depth = 0.12
                elif kind == 'resi_bal': ww, s0, s1 = 1.8, 0.06, min(2.2, f_h - 0.45); depth = 0.12
                else: ww, s0, s1 = sty['bay'] - 0.5, 1.1, f_h - 0.35; depth = 0.6
                bay = sty['bay'] if kind != 'resi_bal' else 3.4
                if lod >= 2 and kind == 'punched': ww *= 1.0
                wu = W - 2 * corner; nbay = int(wu // bay) if wu >= bay * 0.8 else 0
                if nbay >= 1 and s1 - s0 > 0.8:
                    bw = wu / nbay
                    for k in range(nbay):
                        c = u0f + corner + (k + 0.5) * bw
                        if kind == 'win_ground':      # ground-floor windows follow the local pavement level
                            lb = local_bottom(pg, c - ww / 2 - 0.2, c + ww / 2 + 0.2)
                            if lb + s1 - L > Lt - L - 0.4: continue
                            ops.append((c - ww / 2, c + ww / 2, lb + s0, min(lb + s1, Lt - 0.4), False))
                        else: ops.append((c - ww / 2, c + ww / 2, L + s0, L + s1, False))
            elif kind == 'garage_deck':     # open car-park decks: one continuous opening per floor run, dark interior, deep slab edge
                s0, s1 = 1.05, f_h - 0.35; depth = 0.6 if lod < 3 else 0.0
                seg = pg.intersection(box(-1e5, L + s0 - 0.25, 1e5, L + s1 + 0.25))
                for sgm in (seg.geoms if hasattr(seg, 'geoms') else [seg]):
                    if sgm.geom_type == 'Polygon' and sgm.bounds[2] - sgm.bounds[0] > 2.4: ops.append((sgm.bounds[0] + 0.6, sgm.bounds[2] - 0.6, L + s0, L + s1, False))
            elif kind == 'ribbon':
                s0, s1 = 0.95, min(0.95 + 2.0, f_h - 0.45); depth = 0.14 if lod < 3 else 0.0
                if s1 - s0 > 0.8 and W > 2.5:
                    seg = pg.intersection(box(-1e5, L + s0 - 0.25, 1e5, L + s1 + 0.25))
                    for sgm in (seg.geoms if hasattr(seg, 'geoms') else [seg]):
                        if sgm.geom_type != 'Polygon': continue
                        a_, _, b_, _ = sgm.bounds
                        if b_ - a_ > 2.4: ops.append((a_ + 0.6, b_ - 0.6, L + s0, L + s1, False))
            elif kind == 'curtain':
                ops = []
            ppb = prep(pg.buffer(0.002))
            ops = [o for o in ops if ppb.contains(box(o[0] - 0.2, o[2] - 0.2 if kind != 'shop' else o[2], o[1] + 0.2, o[3] + 0.2))]
            # -------- emit wall pieces (slab minus openings)
            if kind == 'curtain':
                row, hp = G[sty['curtain']]
                sh = int(rnd(bid, f'cwrow{L:.1f}{fc["d"]:.1f}') * 10) * 1.6      # per-floor shift: lit rooms don't stack in columns at night
                emit_poly_pieces(mb, fc, slab, 'MID_Glazing', lambda u, y, L=L, fh=f_h, sh=sh: uv_strip(row, hp, u - u0f + sh, min(1.0, (y - L) / max(fh, 0.1))))
                info['windows'] += 1
                continue
            hole = unary_union([box(o[0], o[2], o[1], o[3]) for o in ops]) if ops else None
            piece = slab.difference(hole) if hole is not None else slab
            if ground and kind in ('shop', 'win_ground', 'garage') or (ground and st == 'curtain'):
                for yb, pc in slice_rows(piece, L, Lt, 1.0): emit_poly_pieces(mb, fc, pc, 'MID_Wall' if sty['plinth'] == 'stone' else 'MID_Glazing', granite_uvf(yb, sty['plinth']))
            else:
                emit_poly_pieces(mb, fc, piece, 'MID_Wall', uvw(L, f_h))
            # -------- openings
            prev = None; runs = []
            for o in ops:
                if kind == 'shop':
                    if o[4]: var = sty['entrance']
                    else:      # a shop spans 1-2 bays (same interior), next shop differs from the previous one
                        rs = rnd(bid, f'sv{o[0]:.1f}{fc["d"]:.1f}')
                        if prev is not None and prev not in SHOP_ENTRANCES and rs < 0.35: var = prev
                        else:
                            cand = [c for c in sty['shopmix'] if c != prev] or list(sty['shopmix'])
                            var = cand[int(rnd(bid, f'sc{o[0]:.1f}{fc["d"]:.1f}') * len(cand))]
                    if runs and runs[-1][0] == var and not o[4]: runs[-1][2] = o[1]; runs[-1][3] = max(runs[-1][3], o[3])
                    else: runs.append([var, o[0], o[1], o[3]])
                    prev = var; skey, su = shop_cell_key(var)
                    row, hp = G[skey]; fh = (o[3] - o[2]) / 3.0
                    guv = [uv_strip(row, hp, su + 0.02, 0), uv_strip(row, hp, su + 3.98, 0), uv_strip(row, hp, su + 3.98, fh), uv_strip(row, hp, su + 0.02, fh)]
                    opening(mb, fc, o, sty, guv, depth, reveal_mat='MID_Glazing'); info['shops'] += 1
                    info.setdefault('shop_cells', collections.Counter())[SHOP_CELLS[var]] += 1
                    if o[4] and clear(fc, o[0] - 0.3, o[1] + 0.3, 1.6):   # entrance canopy
                        hbox_facet(mb, fc, o[0] - 0.3, o[1] + 0.3, o[3] + 0.15, o[3] + 0.32, 0, 1.6, 'MID_Glazing', 'darkmetal')
                elif kind in ('garage', 'garage_deck'):
                    guv = strip_uv('darkmetal', 0, o[1] - o[0], 0, 1)
                    opening(mb, fc, o, sty, guv, depth)
                elif kind == 'ribbon':
                    row, hp = G['ribbon']; wdt = o[1] - o[0]; nm = max(1, round(wdt / 1.6)) * 1.6
                    sh = int(rnd(bid, f'rbrow{L:.1f}{o[0]:.1f}') * 10) * 1.6
                    guv = [uv_strip(row, hp, sh, 0), uv_strip(row, hp, sh + nm, 0), uv_strip(row, hp, sh + nm, 1), uv_strip(row, hp, sh, 1)]
                    opening(mb, fc, o, sty, guv, depth); info['windows'] += 1
                else:
                    if kind == 'resi_bal': key, var = 'resi', (sty['resi_var'] + int(rnd(bid, f'r{o[0]:.1f}{L:.1f}') * 3)) % 8
                    elif kind == 'resi': key, var = 'punched', (1 if sty['win_var'] % 2 else 3)
                    else: key, var = 'punched', sty['win_var'] if rnd(bid, f'w{o[0]:.1f}{L:.1f}') < 0.85 else (sty['win_var'] + 4) % 8
                    if kind == 'grid': var = 0 if sty['win_var'] < 4 else 4
                    row, hp = G[key]
                    guv = [uv_cell(row, hp, var, 8, 0, 0), uv_cell(row, hp, var, 8, 1, 0), uv_cell(row, hp, var, 8, 1, 1), uv_cell(row, hp, var, 8, 0, 1)]
                    rk = 'concrete' if kind == 'grid' else None
                    opening(mb, fc, o, sty, guv, depth, sill=(lod == 0 and kind in ('punched', 'resi', 'win_ground') and sty['wall'] in ('stone', 'plaster') and clear(fc, o[0] - 0.06, o[1] + 0.06, 0.08)))
                    info['windows'] += 1
            # -------- shop fascia (sign band, no lettering) over each run of the same shop, if the building has one
            if kind == 'shop' and ops and sty['fascia'] and lod < 3:
                for var, a_, b_, top_ in runs:
                    if var in SHOP_ENTRANCES: continue
                    y0b, y1b = top_ + 0.12, top_ + 0.62
                    if y1b > Lt - 0.1 or not pp.contains(box(a_ - 0.1, y0b, b_ + 0.1, y1b)) or not clear(fc, a_ - 0.1, b_ + 0.1, 0.08): continue
                    hbox_facet(mb, fc, a_ - 0.1, b_ + 0.1, y0b, y1b, 0, 0.07, 'MID_Glazing', sty['fascia']); info['fascias'] = info.get('fascias', 0) + 1
            # -------- balconies (residential front facade, upper floors)
            if kind == 'resi_bal' and ops:
                a_, b_ = u0f + 0.3, u1f - 0.3; yb = L
                if pp.contains(box(a_, yb - 0.3, b_, min(Lt, yb + 1.3))) and clear(fc, a_, b_, 1.32):
                    hbox_facet(mb, fc, a_, b_, yb - 0.18, yb, 0, 1.3, 'MID_Wall', 'concrete', atlas='W')
                    solid = rnd(bid, 'balsolid') < 0.5
                    # balustrade front panel (outer + inner + top), side panels
                    pk, pa = ('MID_Wall', 'W') if solid else ('MID_Glazing', 'G')
                    k2 = sty['wall'] if solid else 'frosted'
                    y1b = yb + 1.1; wv = 1.3
                    if pa == 'W': puv = lambda a, b: [uv_strip(WALL[k2], WALL_H, a, 0), uv_strip(WALL[k2], WALL_H, b, 0), uv_strip(WALL[k2], WALL_H, b, 1.1 / 4), uv_strip(WALL[k2], WALL_H, a, 1.1 / 4)]
                    else: puv = lambda a, b: strip_uv('frosted', a, b, 0, 1)
                    mb.quad(pk, [P3(fc, a_, yb, wv), P3(fc, b_, yb, wv), P3(fc, b_, y1b, wv), P3(fc, a_, y1b, wv)], puv(a_, b_), fc['n'])
                    mb.quad(pk, [P3(fc, a_, yb, wv - 0.08), P3(fc, b_, yb, wv - 0.08), P3(fc, b_, y1b, wv - 0.08), P3(fc, a_, y1b, wv - 0.08)], puv(a_, b_), -fc['n'])
                    mb.quad('MID_Glazing', [P3(fc, a_, y1b, wv - 0.1), P3(fc, b_, y1b, wv - 0.1), P3(fc, b_, y1b, wv + 0.02), P3(fc, a_, y1b, wv + 0.02)], strip_uv('alu', a_, b_, 0, 0.2), Y)
                    for uu, sg in ((a_, -1), (b_, 1)):
                        mb.quad(pk, [P3(fc, uu, yb, 0), P3(fc, uu, yb, wv), P3(fc, uu, y1b, wv), P3(fc, uu, y1b, 0)], puv(0, wv), fc['t'] * sg)
                        mb.quad(pk, [P3(fc, uu, yb, 0), P3(fc, uu, yb, wv), P3(fc, uu, y1b, wv), P3(fc, uu, y1b, 0)], puv(0, wv), -fc['t'] * sg)
                    # partition boards between dwellings (every 2 bays)
                    if lod == 0:
                        nbay = len(ops)
                        for k in range(2, nbay, 2):
                            uu = (ops[k - 1][1] + ops[k][0]) / 2
                            for sg in (1, -1):
                                mb.quad('MID_Glazing', [P3(fc, uu, yb, 0), P3(fc, uu, yb, wv - 0.1), P3(fc, uu, min(Lt - 0.3, yb + 2.2), wv - 0.1), P3(fc, uu, min(Lt - 0.3, yb + 2.2), 0)], strip_uv('frosted', 0, wv, 0, 1), fc['t'] * sg)
                    info['balconies'] += 1
        # -------- floor bands (string courses) on stone / plaster punched + resi facades
        if lod == 0 and st in ('punched', 'resi', 'grid') and sty['wall'] in ('stone', 'plaster', 'concrete'):
            for L in rows[1:]:
                if L <= party_top + 0.3 or L > y1f - 1.0: continue
                ln = pg.intersection(LineString([(u0f - 1, L), (u1f + 1, L)]))
                for sg in (ln.geoms if hasattr(ln, 'geoms') else [ln]):
                    if sg.is_empty or sg.length < 1.0: continue
                    a_, b_ = sg.bounds[0], sg.bounds[2]
                    if not pp.contains(box(a_, L - 0.2, b_, L + 0.2)) or not clear(fc, a_, b_, 0.1): continue
                    hbox_facet(mb, fc, a_ - 0.0, b_ + 0.0, L - 0.14, L + 0.12, 0, 0.09, 'MID_Wall', sty['wall'], atlas='W')
        # -------- curtain wall fins (every 2 modules) above the ground floor
        if st == 'curtain' and W > 3.5:
            k = 1
            while u0f + k * 3.2 < u1f - 0.5:
                uu = u0f + k * 3.2
                ln = pg.intersection(LineString([(uu, base + sty['g']), (uu, y1f + 1)]))
                for sg in (ln.geoms if hasattr(ln, 'geoms') else [ln]):
                    if sg.is_empty or sg.length < 3: continue
                    vy0, vy1 = sg.bounds[1], sg.bounds[3]
                    if vy1 <= party_top + 0.3 or not clear(fc, uu - 0.06, uu + 0.06, 0.39): continue
                    vbox_facet(mb, fc, uu, max(vy0, party_top + 0.3), vy1, 0.06, 0.38, 'MID_Glazing', 'alu')
                k += 1
    # ---- masts (metal, no windows)
    if mast_faces.any():
        for T in tri[mast_faces]:
            n_ = np.cross(T[1] - T[0], T[2] - T[0]); l = np.linalg.norm(n_)
            if l < 1e-9: continue
            uvs = strip_uv('darkmetal', 0, 1, 0, 1)[:3]
            mb.tri('MID_Glazing', [T[0], T[1], T[2]], [uv_strip(G['darkmetal'][0], 64, float(p[1]), 0.5) for p in T], n_ / l)
    # ---- roofs: original faces, planar UV in metres (MID_Roof), slopes too
    roofm = (nn[:, 1] >= 0.3) & (a > 1e-6); tt = tri[~mast_faces]
    for T, nrm in zip(tt[roofm], nn[roofm]):
        mb.tri('MID_Roof', [T[0], T[1], T[2]], [(float(p[0]) / 2.1, float(p[2]) / 2.1) for p in T], nrm)
    under = (nn[:, 1] <= -0.3) & (a > 1e-6)
    for T, nrm in zip(tt[under], nn[under]):
        mb.tri('MID_Wall', [T[0], T[1], T[2]], [uv_strip(WALL['concrete'], WALL_H, float(p[0]), 0.5) for p in T], nrm)
    # ---- parapets + cornices along the REAL roof outline of every roof region (defect 1)
    upper = [r for r in regs]
    crown = st == 'curtain'
    for r in regs:
        A_ = r['poly'].area
        if A_ < 12: continue
        rings = [list(r['poly'].exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in r['poly'].interiors]
        hp = 0.0
        is_top = all(o['y'] <= r['y'] + 0.5 or not o['poly'].intersects(r['poly'].buffer(0.5)) for o in regs if o is not r)
        hp = (3.0 if crown and A_ > 150 and is_top else 1.05) if A_ >= 40 else 0.6
        for ring in rings:
            pts = [np.array(p) for p in ring]; m = len(pts)
            if m < 3: continue
            sa = sum(pts[i][0] * pts[(i + 1) % m][1] - pts[(i + 1) % m][0] * pts[i][1] for i in range(m))
            # outward normal (x,z) of edge i: for CCW ring (sa>0) n = (dz,-dx)
            nrm = []
            for i in range(m):
                dv = pts[(i + 1) % m] - pts[i]; l = np.linalg.norm(dv)
                nrm.append(np.array([dv[1], -dv[0]]) / max(l, 1e-9) * (1 if sa > 0 else -1))
            # interior rings of a polygon: the ring orientation already gives the outward (away from roof) normal
            keep = []
            for i in range(m):
                a2, b2 = pts[i], pts[(i + 1) % m]; L = np.linalg.norm(b2 - a2)
                if L < 0.3: keep.append(False); continue
                mid2 = (a2 + b2) / 2 + nrm[i] * 0.35
                blocked = any(o['y'] > r['y'] + 0.8 and o['poly'].buffer(0.05).contains(Point(*mid2)) for o in regs)
                keep.append(not blocked)
            th = 0.22
            def miter(i, d):
                n1, n2 = nrm[i - 1], nrm[i]; den = 1 + float(n1 @ n2)
                v = (n1 + n2) / max(den, 0.35)
                return pts[i] - v * d
            for i in range(m):
                if not keep[i]: continue
                j = (i + 1) % m; a2, b2 = pts[i], pts[j]; L = float(np.linalg.norm(b2 - a2))
                ai, bi = miter(i, th), miter(j, th)
                if not clear_poly(shapely.MultiPoint([tuple(a2), tuple(b2), tuple(bi), tuple(ai)]).convex_hull): continue   # parapet piece would enter road / site
                y0, y1 = r['y'], r['y'] + hp
                n3 = np.array([nrm[i][0], 0, nrm[i][1]])
                A3 = lambda p2, y: np.array([p2[0], y, p2[1]])
                if crown and hp > 2:
                    ouv = strip_uv('louvre', 0, L, 0, 1); mo = 'MID_Glazing'
                else:
                    k = sty['wall']; mo = 'MID_Wall'; ouv = [uv_strip(WALL[k], WALL_H, sty['uoff'], 0.7), uv_strip(WALL[k], WALL_H, sty['uoff'] + L, 0.7), uv_strip(WALL[k], WALL_H, sty['uoff'] + L, 0.7 + hp / 4 * 0.3), uv_strip(WALL[k], WALL_H, sty['uoff'], 0.7 + hp / 4 * 0.3)]
                mb.quad(mo, [A3(a2, y0), A3(b2, y0), A3(b2, y1), A3(a2, y1)], ouv, n3)
                mb.quad('MID_Wall', [A3(ai, y0), A3(bi, y0), A3(bi, y1), A3(ai, y1)], strip_uv('concrete', 0, L, 0, hp / 4, atlas='W'), -n3)
                mb.quad('MID_Glazing', [A3(a2, y1), A3(b2, y1), A3(bi, y1), A3(ai, y1)], strip_uv('alu', 0, L, 0, 0.45), Y)
                for (pp_, ii_, other) in ((a2, ai, keep[i - 1]), (b2, bi, keep[j])):
                    if not other:
                        mb.quad('MID_Wall', [A3(pp_, y0), A3(ii_, y0), A3(ii_, y1), A3(pp_, y1)], strip_uv('concrete', 0, th, 0, hp / 4, atlas='W'), Y * 0 + np.array([-(b2 - a2)[0], 0, -(b2 - a2)[1]]) * (1 if pp_ is a2 else -1))
                # cornice below the parapet on stone / plaster styles
                if lod == 0 and st in ('punched', 'resi', 'grid') and sty['wall'] in ('stone', 'plaster') and hp > 0.9 and clear_poly(Polygon([tuple(a2), tuple(b2), tuple(miter(j, -0.29)), tuple(miter(i, -0.29))])):
                    ao, bo = miter(i, -0.28), miter(j, -0.28)
                    yc0, yc1 = y0 - 0.35, y0 + 0.05
                    mb.quad('MID_Wall', [A3(ao, yc0), A3(bo, yc0), A3(bo, yc1), A3(ao, yc1)], strip_uv(sty['wall'], 0, L, 0, 0.1, atlas='W'), n3)
                    mb.quad('MID_Wall', [A3(a2, yc0), A3(b2, yc0), A3(bo, yc0), A3(ao, yc0)], strip_uv(sty['wall'], 0, L, 0, 0.07, atlas='W'), -Y)
                    mb.quad('MID_Glazing', [A3(a2, yc1), A3(b2, yc1), A3(bo, yc1), A3(ao, yc1)], strip_uv('alu', 0, L, 0, 0.5), Y)
    # ---- roof equipment (shared kit: AC condenser rows, panel water tanks, plant rooms, gantry)
    eq = 0
    for r in sorted(regs, key=lambda r: -r['poly'].area):
        A_ = r['poly'].area
        if A_ < 45 or eq > 40: continue
        free = r['poly'].buffer(-1.3)
        if free.is_empty: continue
        mrr = r['poly'].minimum_rotated_rectangle; cc = list(mrr.exterior.coords)
        e1 = np.array(cc[1]) - np.array(cc[0]); e2 = np.array(cc[2]) - np.array(cc[1])
        ev = e1 if np.linalg.norm(e1) > np.linalg.norm(e2) else e2; rot = math.atan2(ev[1], ev[0])
        placed = []; rng = np.random.default_rng(int(rnd(bid, f'eq{r["y"]:.1f}') * 1e9))
        minx, minz, maxx, maxz = free.bounds
        def try_place(sx, sz, n_try=40):
            for _ in range(n_try):
                x, z = rng.uniform(minx, maxx), rng.uniform(minz, maxz)
                fpb = shapely.affinity.rotate(box(x - sx / 2, z - sz / 2, x + sx / 2, z + sz / 2), rot, origin=(x, z), use_radians=True)
                if free.contains(fpb) and not any(fpb.buffer(0.5).intersects(p) for p in placed):
                    placed.append(fpb); return (x, z)
            return None
        side_l = lambda L, H: strip_uv('louvre', 0, L, 0, 1)
        top_m = lambda sx, sz: strip_uv('darkmetal', 0, sx, 0, min(1, sz / 0.5))
        is_top = all(o['y'] <= r['y'] + 0.5 or not o['poly'].intersects(r['poly'].buffer(0.5)) for o in regs if o is not r)
        n_ac = int(min(12, A_ / 70)) if lod < 2 else (int(min(5, A_ / 150)) if lod < 3 else int(min(2, A_ / 300)))
        if (st == 'resi' or h < 25) and is_top:
            p = try_place(2.6, 2.1)
            if p:   # FRP panel water tank on a steel stand
                boxgeo(mb, (p[0], r['y'], p[1]), 2.7, 0.5, 2.2, rot, 'MID_Glazing', 'MID_Glazing', lambda L, H: strip_uv('darkmetal', 0, L, 0, 1), top_m)
                boxgeo(mb, (p[0], r['y'] + 0.5, p[1]), 2.5, 2.0, 2.0, rot, 'MID_Glazing', 'MID_Glazing', lambda L, H: strip_uv('alu', 0, L, 0, 1), lambda sx, sz: strip_uv('alu', 0, sx, 0, 1)); eq += 1
        if h > 15 and is_top and info['rooftop'] == 0 and A_ > 120:
            p = try_place(4.5, 3.6)
            if p:   # stair house / plant room
                boxgeo(mb, (p[0], r['y'], p[1]), 4.5, 3.0, 3.6, rot, 'MID_Wall', 'MID_Roof', lambda L, H: strip_uv('concrete', 0, L, 0, H / 4, atlas='W'), lambda sx, sz: [(0, 0), (sx / 2.1, 0), (sx / 2.1, sz / 2.1), (0, sz / 2.1)]); eq += 1
        for k in range(n_ac):
            nrow = int(rng.integers(2, 5)); p = try_place(1.0 * nrow + 0.2, 0.9)
            if not p: continue
            boxgeo(mb, (p[0], r['y'], p[1]), 0.95 * nrow, 0.12, 0.6, rot, 'MID_Glazing', 'MID_Glazing', lambda L, H: strip_uv('darkmetal', 0, L, 0, 0.3), top_m)
            boxgeo(mb, (p[0], r['y'] + 0.12, p[1]), 0.92 * nrow, 0.85, 0.45, rot, 'MID_Glazing', 'MID_Glazing', side_l, top_m); eq += 1
        if st == 'curtain' and is_top and A_ > 200:
            for k in range(2):
                p = try_place(6, 4)
                if p: boxgeo(mb, (p[0], r['y'], p[1]), 6, 2.6, 4, rot, 'MID_Glazing', 'MID_Glazing', side_l, top_m); eq += 1
    info['equipment'] = eq; info['tris'] = mb.n; info['curtain'] = sty['curtain'] if st == 'curtain' else None
    info['plinth'] = sty['plinth']; info['fascia'] = sty['fascia']
    if 'shop_cells' in info: info['shop_cells'] = dict(info['shop_cells'])
    return mb, info

def dedupe_tris(tri):
    key = np.sort(np.round(tri * 100).astype(np.int64).reshape(len(tri), 3, 3).view([('', np.int64)] * 3).reshape(len(tri), 3), axis=1)
    _, first = np.unique(key, axis=0, return_index=True)
    return tri[np.sort(first)]

def remap_parts(B, tri):
    # connectivity parts of the de-duplicated triangles (same welding as stage 1)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    key = np.round(tri.reshape(-1, 3) * 100).astype(np.int64); _, w = np.unique(key, axis=0, return_inverse=True); w = w.ravel().reshape(-1, 3); n = w.max() + 1
    nc, lab = connected_components(coo_matrix((np.ones(len(w) * 2), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(n, n)), directed=False)
    fl = lab[w[:, 0]]; return [np.flatnonzero(fl == k) for k in np.unique(fl)]

def budget_for(B):
    tri = B['tri']; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); a = np.linalg.norm(n, axis=1) / 2
    wall = a[np.abs(n[:, 1] / (2 * a + 1e-12)) < 0.3].sum(); h = np.ptp(tri[:, :, 1])
    cap = 9000 if h > 100 else (5000 if h > 45 else 3000)
    return int(min(cap, 500 + 0.42 * wall)), float(wall)

def main():
    R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
    allb = json.load(open('/home/claude/agents/design/buildings.json'))['buildings']
    nb_list = [b for b in allb if b['type'] != 'hospital' or True]
    nb_polys = [Polygon(b['footprint']).buffer(0) for b in nb_list]
    # the hospital (fixed asset) as a neighbour too
    ctx = dict(nb_list=nb_list, nb_polys=nb_polys, nb_tree=STRtree(nb_polys))
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    out = {}; stats = {}
    for i, (bid, B) in enumerate(sorted(R.items())):
        if only and bid not in only: continue
        wall_area = budget_for(B)[1]
        if wall_area < 5:      # fragments left by the road cut (no walls): not rebuilt, reported
            stats[bid] = dict(skipped='fragment without walls', tris_src=len(B['tri'])); continue
        bud, _ = budget_for(B)
        for lod in (0, 1, 2, 3):
            mb, info = build(bid, B, ctx, lod)
            if mb.n <= bud: break
        info.update(budget=bud, src=B['src'], tris_src=len(B['tri']), over_budget=mb.n > bud)
        out[bid] = {m: tuple(np.array(x, np.float32) for x in mb.d[m]) for m in MATS}
        stats[bid] = info
        if i % 20 == 0: print(i, bid, info, flush=True)
    tot = sum(s.get('tris', 0) for s in stats.values())
    print('TOTAL tris', tot, 'buildings', len(out), 'over budget', sum(1 for s in stats.values() if s.get('over_budget')))
    pickle.dump(dict(geo=out, stats=stats), open('/home/claude/agents/buildings/cache/generated%s.pkl' % ('_test' if only else ''), 'wb'))

def worker(k, n):
    import os
    R = pickle.load(open(os.environ.get('BPKL', '/home/claude/agents/buildings/cache/buildings.pkl'), 'rb'))
    allb = json.load(open('/home/claude/agents/design/buildings.json'))['buildings']
    nb_polys = [Polygon(b['footprint']).buffer(0) for b in allb]
    ctx = dict(nb_list=allb, nb_polys=nb_polys, nb_tree=STRtree(nb_polys))
    os.makedirs('/home/claude/agents/buildings/cache/gen', exist_ok=True)
    for i, (bid, B) in enumerate(sorted(R.items())):
        if i % n != k: continue
        if os.path.exists(f'/home/claude/agents/buildings/cache/gen/{bid}.pkl') and bid not in os.environ.get('FORCE', '').split(',') and os.environ.get('FORCE') != 'ALL': continue
        bud, wall = budget_for(B); res = dict(wall=wall, budget=bud, lods={})
        if wall < 5: res['skipped'] = 'fragment without walls (road-cut leftover)'
        else:
            for lod in (0, 1, 2, 3):
                mb, info = build(bid, B, ctx, lod)
                res['lods'][lod] = dict(info=info, geo={m: tuple(np.array(x, np.float32) for x in mb.d[m]) for m in MATS})
        pickle.dump(res, open(f'/home/claude/agents/buildings/cache/gen/{bid}.pkl', 'wb'))
        print(k, i, bid, {l: v['info']['tris'] for l, v in res['lods'].items()}, flush=True)

if __name__ == '__main__':
    import shapely.affinity
    if len(sys.argv) > 1 and sys.argv[1] == 'worker': worker(int(sys.argv[2]), int(sys.argv[3]))
    else: main()
