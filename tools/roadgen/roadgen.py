#!/usr/bin/env python3
"""
Madinati3D procedural road generator.

Turns the planned network in roads.json into 3D road geometry (glb) plus a
street-prop placement JSON, for one district or an arbitrary bounding box.

    nice -n 10 python3 roadgen.py --district midtown
    nice -n 10 python3 roadgen.py --bbox -200 -600 200 -300 --name test

Runs under plain python3 with Blender's bpy module (Blender 5.x) + shapely 2.1+.
Coordinates: everything is computed in GODOT world metres (x east, y up,
z south).  Blender is Z-up, so Blender (x, y, z) = Godot (x, -z, y); the glTF
exporter converts back, so the glb loads in Godot at position (0, 0, 0).
See README.md for the full description.
"""
import argparse, json, math, os, sys, time, hashlib
import numpy as np
import shapely
from shapely.geometry import (Point, LineString, Polygon, MultiPolygon, box,
                              GeometryCollection)
from shapely.ops import unary_union, substring
from shapely.prepared import prep

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = '/home/claude/agents/design'
GAME = '/home/claude/godot/game'
TOKYO = GAME + '/world/tokyo'

# ----------------------------------------------------------------- config
CFG = dict(
    roads_json=DESIGN + '/roads.json',
    districts_py=DESIGN + '/tools/districts.py',
    hospital_box=(-10.0, -189.0, 66.0, -111.0),     # Godot x0, z0, x1, z1: never touched
    drive_side='right',      # which half of a two-way road gets the stop line
    road_lift=0.06,          # asphalt above the (smoothed) terrain
    kerb_h=0.15,             # kerb / sidewalk height above asphalt
    kerb_w=0.22,             # kerb stone width
    line_lift=0.025,         # paint above asphalt
    fillet=4.0,              # kerb return radius at junction corners
    grid_road=6.0,           # tessellation cell for asphalt (m)
    grid_walk=8.0,           # tessellation cell for sidewalks (m)
    tile=dict(RG_Asphalt=4.0, RG_Sidewalk=2.0, RG_Kerb=1.0, RG_Grass=3.0,
              RG_Concrete=4.0, RG_LineWhite=1.0, RG_LineYellow=1.0),
    light_spacing=25.0,
    pillar_spacing=25.0,
    deck_thickness=1.4,
    barrier_h=1.05,
    roundabout_ring_w=9.5,   # carriageway width of the ring
    max_ramp_grade=0.08,
)
CLASS_RANK = dict(boulevard=6, expressway=7, ramp=5, avenue=4, street=3, park_road=2,
                  local=2, pedestrian=0, site_access=1, private_access=1, track=0)
PAIR_W = dict(boulevard=11.5, avenue=9.5, street=6.25, local=4.5)   # per carriageway of a dual road
PARK_W = 2.3

def log(*a):
    print('[roadgen %6.1fs]' % (time.time() - T0), *a, flush=True)
T0 = time.time()

# ----------------------------------------------------------------- geometry helpers
def as_polys(g):
    """Flatten any geometry into a list of Polygons."""
    if g is None or g.is_empty: return []
    if isinstance(g, Polygon): return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        out = []
        for x in g.geoms: out += as_polys(x)
        return out
    return []

def clean(g, eps=0.05):
    g = shapely.make_valid(g)
    return unary_union([p for p in as_polys(g) if p.area > eps])

def densify(P, step=3.0):
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a)
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1): out.append(a + (b - a) * k / n)
    return np.array(out)

def chaikin(P, it=1):
    for _ in range(it):
        if len(P) < 3: return P
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q[1] = P[0] * 0.5 + Q[1] * 0.5 if len(P) > 2 else Q[1]
        Q.append(P[-1])
        P = np.array(Q)
    return P

def dedupe(P, tol=0.3):
    out = [P[0]]
    for p in P[1:]:
        if np.linalg.norm(p - out[-1]) > tol: out.append(p)
    if len(out) == 1: out.append(P[-1])
    return np.array(out)

def tangents(P):
    T = np.zeros_like(P)
    T[1:-1] = P[2:] - P[:-2]
    T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    return T

def right_normals(P):
    """'right' of travel direction in Godot top view (x east, z south): (-tz, tx)."""
    T = tangents(P)
    return np.stack([-T[:, 1], T[:, 0]], 1)

def offset_line(P, off):
    """Offset polyline P by per-vertex distance off (+ = right of travel)."""
    N = right_normals(P)
    # miter correction
    seg = np.diff(P, axis=0); seg /= np.maximum(np.linalg.norm(seg, axis=1, keepdims=True), 1e-9)
    corr = np.ones(len(P))
    if len(P) > 2:
        c = np.einsum('ij,ij->i', seg[:-1], seg[1:])
        corr[1:-1] = 1.0 / np.sqrt(np.clip((1 + c) / 2, 0.25, 1))
    return P + N * (np.asarray(off) * corr)[:, None]

def arclen(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])

def band_poly(P, left, right):
    """Polygon between offsets -left and +right of P."""
    A = offset_line(P, -np.asarray(left)); B = offset_line(P, np.asarray(right))
    ring = np.vstack([A, B[::-1]])
    g = Polygon(ring)
    if not g.is_valid: g = shapely.make_valid(g)
    return unary_union(as_polys(g))

def smooth1d(a, k=5):
    if len(a) < 3 or k <= 1: return a
    pad = k // 2
    ap = np.pad(a, pad, mode='edge')
    return np.convolve(ap, np.ones(k) / k, mode='valid')

def interp_at(P, S, s):
    s = np.clip(s, 0, S[-1])
    i = min(max(np.searchsorted(S, s) - 1, 0), len(P) - 2)
    t = (s - S[i]) / max(S[i + 1] - S[i], 1e-9)
    p = P[i] + (P[i + 1] - P[i]) * t
    d = P[i + 1] - P[i]; d = d / max(np.linalg.norm(d), 1e-9)
    return p, d, i, t

# ----------------------------------------------------------------- terrain
class Terrain:
    """Ground heights sampled from the game's g*.glb tiles (BVH ray casts in bpy).

    raw(x,z)  : the real ground (with pits / tile seams)
    road(x,z) : smooth surface the roads follow (median + gaussian, lifted where
                the ground would poke through)"""
    STEP = 2.0
    def __init__(self, bounds, cache_dir):
        x0, z0, x1, z1 = bounds
        self.x0 = math.floor(x0 / 10) * 10; self.z0 = math.floor(z0 / 10) * 10
        x1 = math.ceil(x1 / 10) * 10; z1 = math.ceil(z1 / 10) * 10
        self.nx = int((x1 - self.x0) / self.STEP) + 1; self.nz = int((z1 - self.z0) / self.STEP) + 1
        key = '%d_%d_%d_%d' % (self.x0, self.z0, x1, z1)
        fn = os.path.join(cache_dir, 'terrain_%s.npz' % key)
        if os.path.exists(fn):
            dat = np.load(fn); H = dat['H']
        else:
            H = self._sample(x1, z1); np.savez_compressed(fn, H=H)
        from scipy.ndimage import median_filter, gaussian_filter, maximum_filter, distance_transform_edt
        bad = np.isnan(H)
        if bad.any():
            idx = distance_transform_edt(bad, return_distances=False, return_indices=True)
            H = H[tuple(idx)]
        self.H = H.astype(np.float64)
        Hs = gaussian_filter(median_filter(self.H, size=9), 3.0)
        lift = gaussian_filter(maximum_filter(np.clip(self.H - Hs, 0, 0.6), size=5), 1.5)
        self.Hr = Hs + lift
        self.bad = bad

    def _sample(self, x1, z1):
        import bpy
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        bpy.ops.wm.read_factory_settings(use_empty=True)
        verts, tris = [], []
        xb = [-1702, -570, 561.5, 1694]; zb = [1378, 452.5, -472.5, -1398]   # tile edges
        for row in range(3):
            for col in range(3):
                if self.x0 > xb[col + 1] + 5 or x1 < xb[col] - 5: continue
                if self.z0 > zb[row] + 5 or z1 < zb[row + 1] - 5: continue
                f = '%s/g%d%d.glb' % (TOKYO, row, col)
                if not os.path.exists(f): continue
                before = set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=f)
                for o in set(bpy.data.objects) - before:
                    if o.type != 'MESH': continue
                    M = o.matrix_world; off = len(verts)
                    verts += [tuple(M @ v.co) for v in o.data.vertices]
                    tris += [tuple(off + i for i in p.vertices) for p in o.data.polygons]
                log('terrain tile', os.path.basename(f))
        bvh = BVHTree.FromPolygons(verts, tris)
        H = np.full((self.nz, self.nx), np.nan, np.float32)
        down = Vector((0, 0, -1))
        for i in range(self.nz):
            z = self.z0 + i * self.STEP
            for j in range(self.nx):
                hit = bvh.ray_cast(Vector((self.x0 + j * self.STEP, -z, 300.0)), down)
                if hit[0] is not None: H[i, j] = hit[0].z
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return H

    def _bil(self, G, x, z):
        x = np.asarray(x, float); z = np.asarray(z, float)
        fx = np.clip((x - self.x0) / self.STEP, 0, self.nx - 1.001)
        fz = np.clip((z - self.z0) / self.STEP, 0, self.nz - 1.001)
        i = fz.astype(int); j = fx.astype(int); u = fx - j; v = fz - i
        return (G[i, j] * (1 - u) * (1 - v) + G[i, j + 1] * u * (1 - v) +
                G[i + 1, j] * (1 - u) * v + G[i + 1, j + 1] * u * v)
    def raw(self, x, z): return self._bil(self.H, x, z)
    def road(self, x, z): return self._bil(self.Hr, x, z)

# ----------------------------------------------------------------- mesh accumulation
class MeshAcc:
    """Collects triangles in Godot coords (x, y, z) with UVs in world metres / tile."""
    def __init__(self, name, mat, tile):
        self.name, self.mat, self.tile = name, mat, tile
        self.V = []; self.F = []; self.UV = []; self.idx = {}
    def vert(self, x, y, z, u=None, v=None, share=True):
        key = (round(x, 3), round(z, 3), round(y, 3)) if share else None
        if key is not None and key in self.idx: return self.idx[key]
        self.V.append((x, y, z))
        self.UV.append((x / self.tile if u is None else u, z / self.tile if v is None else v))
        n = len(self.V) - 1
        if key is not None: self.idx[key] = n
        return n
    def tri_xz(self, tri, hfun, lift):
        """tri: 3x2 (x,z). Ensures upward facing (counter-clockwise seen from +y)."""
        (ax, az), (bx, bz), (cx, cz) = tri
        cross = (bx - ax) * (cz - az) - (bz - az) * (cx - ax)
        if abs(cross) < 1e-6: return
        # normal_y = -(cross_xz): a positive xz cross product faces DOWN in Godot -> swap
        if cross > 0: tri = [tri[0], tri[2], tri[1]]
        ids = [self.vert(x, float(hfun(x, z)) + lift, z) for x, z in tri]
        self.F.append(tuple(ids))
    def quad(self, p0, p1, p2, p3, uvs):
        ids = [self.vert(*p, u=uv[0], v=uv[1], share=False) for p, uv in zip((p0, p1, p2, p3), uvs)]
        self.F.append((ids[0], ids[1], ids[2])); self.F.append((ids[0], ids[2], ids[3]))
    def ntris(self): return len(self.F)

def poly_tris(poly):
    """Constrained Delaunay triangulation -> list of 3x2 arrays."""
    out = []
    for g in as_polys(poly):
        if g.area < 1e-4: continue
        try:
            tg = shapely.constrained_delaunay_triangles(g)
        except Exception:
            tg = shapely.constrained_delaunay_triangles(g.buffer(0))
        for t in getattr(tg, 'geoms', []):
            c = np.array(t.exterior.coords)[:3]
            out.append(c)
    return out

def tessellate(geom, cell):
    """Split geom into a regular grid (so the surface can follow the terrain) and
    triangulate.  Full cells -> 2 triangles, partial cells -> CDT."""
    tris = []
    for chunk_poly in as_polys(geom):
        minx, minz, maxx, maxz = chunk_poly.bounds
        gx0 = math.floor(minx / cell) * cell; gz0 = math.floor(minz / cell) * cell
        xs = np.arange(gx0, maxx + cell, cell); zs = np.arange(gz0, maxz + cell, cell)
        if len(xs) * len(zs) == 0: continue
        boxes = np.array([box(x, z, x + cell, z + cell) for z in zs for x in xs])
        pp = prep(chunk_poly)
        inside = shapely.contains(chunk_poly, boxes) if len(boxes) < 400000 else np.zeros(len(boxes), bool)
        for b, ins in zip(boxes, inside):
            if ins:
                x0, z0, x1, z1 = b.bounds
                tris.append(np.array([[x0, z0], [x1, z0], [x1, z1]]))
                tris.append(np.array([[x0, z0], [x1, z1], [x0, z1]]))
            elif pp.intersects(b):
                piece = chunk_poly.intersection(b)
                tris += poly_tris(piece)
    return tris

def add_surface(acc, geom, cell, hfun, lift):
    for t in tessellate(geom, cell): acc.tri_xz(t, hfun, lift)

def add_flat(acc, geom, hfun, lift):
    for t in poly_tris(geom): acc.tri_xz(t, hfun, lift)

def rings_of(geom):
    out = []
    for p in as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)   # exterior CCW (x,z maths), holes CW -> interior on the left
        out.append(np.array(p.exterior.coords))
        for r in p.interiors: out.append(np.array(r.coords))
    return out

def add_walls(acc, geom, top_fn, bot_fn, keep_edge=None, seg_max=8.0):
    """Vertical faces along every ring edge of geom (optionally filtered by keep_edge(mid))."""
    tile = acc.tile
    for R in rings_of(geom):
        R = densify(R, seg_max)
        s = 0.0
        for a, b in zip(R[:-1], R[1:]):
            L = float(np.linalg.norm(b - a))
            if L < 1e-3: continue
            m = (a + b) / 2
            if keep_edge is None or keep_edge(m):
                ta, tb = top_fn(*a), top_fn(*b); ba, bb = bot_fn(*a), bot_fn(*b)
                if max(ta - ba, tb - bb) > 0.005:
                    p0 = (a[0], ba, a[1]); p1 = (b[0], bb, b[1]); p2 = (b[0], tb, b[1]); p3 = (a[0], ta, a[1])
                    # orient so the face points away from the polygon interior handled by double check:
                    # order b,a,a',b' -> face normal points to the right of a->b = outside the polygon
                    acc.quad(p1, p0, p3, p2, [((s + L) / tile, bb / tile), (s / tile, ba / tile),
                                              (s / tile, ta / tile), ((s + L) / tile, tb / tile)])
            s += L

# ----------------------------------------------------------------- data
def load_districts():
    ns = {}
    src = open(CFG['districts_py']).read()
    exec(compile(src, CFG['districts_py'], 'exec'), ns)
    return ns['BY_ID']

class Road:
    def __init__(self, r):
        self.r = r; self.id = r['id']; self.cls = r['cls']
        pts = np.array(r['pts'], float)
        self.h3 = pts[:, 2] if pts.shape[1] > 2 else np.zeros(len(pts))
        self.oneway = bool(r.get('oneway')); self.lanes = int(r.get('lanes') or 1)
        self.width = float(r.get('width') or 6); self.sidewalk = float(r.get('sidewalk') or 0)
        self.parking = bool(r.get('parking')); self.median = float(r.get('median') or 0)
        self.frm, self.to = r.get('from'), r.get('to')
        self.internal = bool(r.get('internal'))
        self.elevated = bool(np.max(self.h3) > 0.6) if self.cls in ('expressway', 'ramp') else False
        self.tunnel = bool(r.get('tunnel')) or (self.cls in ('expressway', 'ramp') and np.min(self.h3) < -1)
        P = dedupe(pts[:, :2])
        self.P0 = P
        P = densify(chaikin(P, 1) if len(P) > 2 else P, 3.0)
        self.P = P
        self.S = arclen(P)
        self.line = LineString(P)
        n = len(P)
        self.L = np.full(n, self.width / 2); self.R = np.full(n, self.width / 2)
        self.paired = np.zeros(n, bool); self.gap = np.zeros(n)
        self.partner_side = 0; self.has_median = np.zeros(n, bool)

# ----------------------------------------------------------------- the generator
class RoadGen:
    def __init__(self, name, region, owner_poly=None, out_dir=None):
        self.name = name
        self.region = region                     # final clip polygon (Godot x, z)
        self.out = out_dir or os.path.join(HERE, 'out')
        os.makedirs(self.out, exist_ok=True)
        self.work = os.path.join(HERE, 'work'); os.makedirs(self.work, exist_ok=True)
        self.data = json.load(open(CFG['roads_json']))
        hb = CFG['hospital_box']; self.hosp = box(hb[0], hb[1], hb[2], hb[3])
        self.stats = {}; self.props = dict(traffic_lights=[], street_lights=[], crossings=[],
                                           stop_signs=[], give_way_signs=[], roundabout_monuments=[],
                                           pillars=[])

    # ---------------- selection
    def select(self):
        ctx = self.region.buffer(140)
        self.ctx = ctx
        J = {j['id']: j for j in self.data['junctions']}
        self.J = J
        roads = []
        for r in self.data['roads']:
            if r['cls'] in ('track',): continue
            pts = [p[:2] for p in r['pts']]
            if len(pts) < 2: continue
            if not LineString(pts).intersects(ctx): continue
            rd = Road(r)
            if rd.tunnel: continue
            roads.append(rd)
        self.roads = roads
        self.ground = [r for r in roads if not r.elevated]
        self.decks = [r for r in roads if r.elevated]
        self.rbt = [j for j in self.data['junctions'] if j['control'] == 'roundabout'
                    and ctx.contains(Point(j['x'], j['z']))]
        log('roads in context: %d ground, %d elevated, %d roundabouts' % (len(self.ground), len(self.decks), len(self.rbt)))

    # ---------------- dual carriageway pairing and per-sample widths
    def pair(self):
        ow = [r for r in self.ground if r.oneway and r.cls in PAIR_W]
        for r in self.ground:
            if r.oneway:
                # unpaired one-way: lanes + optional parking, never wider than the data width
                w = r.lanes * 3.4 + (2 * PARK_W if r.parking else 0) + 0.6
                if r.cls == 'local': w = r.width
                w = min(r.width, max(w, 4.0))
                r.L[:] = w / 2; r.R[:] = w / 2
        tree = shapely.STRtree([r.line for r in ow])
        for r in ow:
            T = tangents(r.P); N = right_normals(r.P)
            cand = [ow[i] for i in tree.query(r.line.buffer(24)) if ow[i] is not r]
            if not cand: continue
            wc = PAIR_W[r.cls]
            sgap = np.full(len(r.P), np.inf); side = np.zeros(len(r.P))
            for c in cand:
                ct = tangents(c.P)
                for k, p in enumerate(r.P):
                    d2 = np.sum((c.P - p) ** 2, axis=1); m = int(np.argmin(d2)); dist = math.sqrt(d2[m])
                    if dist > 22 or dist >= sgap[k]: continue
                    if np.dot(ct[m], T[k]) > -0.85: continue           # must be anti-parallel
                    # perpendicular component (not just an endpoint near a junction)
                    v = c.P[m] - p; perp = np.dot(v, N[k])
                    if abs(perp) < 0.7 * dist: continue
                    sgap[k] = abs(perp); side[k] = np.sign(perp)
            ok = np.isfinite(sgap)
            if ok.sum() < 3: continue
            r.partner_side = int(np.sign(np.sum(side[ok])) or 1)
            s = np.where(ok, sgap, np.nan)
            # fill & smooth spacing
            idx = np.arange(len(s)); s = np.interp(idx, idx[ok], s[ok])
            s = smooth1d(s, 7)
            inner = np.where(s - wc >= 1.2, wc / 2, np.maximum(s / 2, 1.5))
            outer = np.full(len(s), wc / 2)
            r.paired = ok.copy()
            r.gap = s
            r.has_median = ok & (s - wc >= 1.2)
            if r.partner_side > 0:   # partner on the right
                r.R = np.where(ok, inner, r.R); r.L = np.where(ok, outer, r.L)
            else:
                r.L = np.where(ok, inner, r.L); r.R = np.where(ok, outer, r.R)
            r.L = smooth1d(r.L, 5); r.R = smooth1d(r.R, 5)
        log('paired carriageways:', sum(1 for r in ow if r.paired.any()))

    # ---------------- roundabouts: cut arms, ring, island
    def roundabouts(self):
        self.rb_geo = []
        drop = set()
        for j in self.rbt:
            c = np.array([j['x'], j['z']]); ro = float(j.get('roundabout_radius') or 26.0)
            ri = ro - CFG['roundabout_ring_w']
            arms = []
            for r in self.ground:
                if r.frm == j['id'] and r.to == j['id']: drop.add(r.id); continue
                if j['id'] not in (r.frm, r.to): continue
                dist = np.linalg.norm(r.P - c, axis=1)
                keep = dist >= ri + 1.5
                if keep.sum() < 2: drop.add(r.id); continue
                # cut the polyline at the ring (exact intersection with circle)
                at_start = (r.frm == j['id'])
                P = r.P
                if at_start:
                    k = int(np.argmax(keep)); pin = P[k - 1] if k > 0 else P[0]
                else:
                    k = len(P) - 1 - int(np.argmax(keep[::-1])); pin = P[k + 1] if k < len(P) - 1 else P[-1]
                sel = slice(k, None) if at_start else slice(0, k + 1)
                newP = P[sel]
                # extend to radius ri+1.5 along the line into the ring
                tgt = ri + 1.5
                a, b = (newP[0], pin) if at_start else (newP[-1], pin)
                da, db = np.linalg.norm(a - c), np.linalg.norm(b - c)
                t = 0 if abs(da - db) < 1e-6 else np.clip((da - tgt) / (da - db), 0, 1)
                q = a + (b - a) * t
                newP = np.vstack([q, newP]) if at_start else np.vstack([newP, q])
                self._resample_road(r, newP, sel, at_start)
                arms.append((r, at_start))
            island = Point(c).buffer(ri, 64)
            ring = Point(c).buffer(ro, 96).difference(island)
            self.rb_geo.append(dict(j=j, c=c, ro=ro, ri=ri, ring=ring, island=island, arms=arms))
            self.props['roundabout_monuments'].append(dict(junction=j['id'], pos=[round(c[0], 2), None, round(c[1], 2)],
                                                          island_radius=round(ri, 2), note='fountain/monument placeholder'))
        self.ground = [r for r in self.ground if r.id not in drop]

    def _resample_road(self, r, newP, sel, at_start):
        Lk, Rk = r.L[sel], r.R[sel]; pk, gk, hk = r.paired[sel], r.gap[sel], r.has_median[sel]
        if at_start:
            Lk = np.r_[Lk[0], Lk]; Rk = np.r_[Rk[0], Rk]; pk = np.r_[pk[0], pk]; gk = np.r_[gk[0], gk]; hk = np.r_[hk[0], hk]
        else:
            Lk = np.r_[Lk, Lk[-1]]; Rk = np.r_[Rk, Rk[-1]]; pk = np.r_[pk, pk[-1]]; gk = np.r_[gk, gk[-1]]; hk = np.r_[hk, hk[-1]]
        r.P, r.L, r.R, r.paired, r.gap, r.has_median = newP, Lk, Rk, pk, gk, hk
        r.S = arclen(newP); r.line = LineString(newP)
        r.rb_end = 'start' if at_start else 'end'

    # ---------------- 2D layout
    def layout(self):
        cw = {}
        for r in self.ground:
            if len(r.P) < 2: continue
            cw[r.id] = band_poly(r.P, r.L, r.R)
        self.cw = cw
        paved = [cw[r.id] for r in self.ground if r.cls != 'pedestrian' and r.id in cw]
        ped = [cw[r.id] for r in self.ground if r.cls == 'pedestrian' and r.id in cw]
        for g in self.rb_geo: paved.append(g['ring'])
        A = unary_union(paved)
        R = CFG['fillet']
        A = A.buffer(R, quad_segs=6).buffer(-R, quad_segs=6)          # kerb returns
        A = A.buffer(-0.25, quad_segs=2).buffer(0.25, quad_segs=2)    # remove spikes
        A = clean(A.difference(self.hosp))
        self.A = A
        self.junctions()
        # medians
        bands = []
        for r in self.ground:
            if not r.has_median.any() or r.id not in cw: continue
            side = r.partner_side
            inner = r.R if side > 0 else r.L
            mid = r.gap / 2
            w0 = np.where(r.has_median, inner, mid)            # from inner edge ...
            w1 = np.where(r.has_median, mid + 0.05, mid)      # ... to the midline
            P = r.P
            A0 = offset_line(P, side * w0); A1 = offset_line(P, side * w1)
            # split into runs where has_median
            run = []
            for k in range(len(P)):
                if r.has_median[k]: run.append(k)
                if (not r.has_median[k] or k == len(P) - 1) and len(run) >= 2:
                    ring = np.vstack([A0[run], A1[run][::-1]])
                    bands += as_polys(shapely.make_valid(Polygon(ring)))
                    run = []
                elif not r.has_median[k]: run = []
        M = unary_union(bands) if bands else Polygon()
        # close tiny gaps between the two halves; end medians before junctions/crossings
        M = M.buffer(0.3).buffer(-0.3)
        M = M.difference(self.Jall.buffer(5.5)).difference(self.hosp)
        M = M.buffer(-0.5, quad_segs=4).buffer(0.5, quad_segs=4)
        M = unary_union([p for p in as_polys(M) if p.area > 6 and p.minimum_rotated_rectangle.length > 0])
        M = M.intersection(A.buffer(6))
        self.median = clean(M)
        # roundabout islands + splitters
        isl = [g['island'] for g in self.rb_geo]
        spl = self.splitters()
        self.islands = clean(unary_union(isl + spl)) if (isl or spl) else Polygon()
        self.asphalt = clean(A.difference(self.median).difference(self.islands))
        # sidewalks
        sw = []
        for r in self.ground:
            if r.sidewalk > 0 and r.id in cw:
                sw.append(cw[r.id].buffer(r.sidewalk, quad_segs=4))
        for g in self.rb_geo:
            sw.append(Point(g['c']).buffer(g['ro'] + 4.0, 64))
        S = unary_union(sw + ped)
        S = S.buffer(2.0, quad_segs=4).buffer(-2.0, quad_segs=4)
        S = S.difference(A).difference(self.median).difference(self.islands).difference(self.hosp.buffer(0.5))
        self.sidewalk_all = clean(S.buffer(-0.05).buffer(0.05), 0.5)
        kw = CFG['kerb_w']
        Ab = A.buffer(kw, quad_segs=3)
        self.kerb = clean(Ab.difference(A).intersection(self.sidewalk_all))
        self.sidewalk = clean(self.sidewalk_all.difference(self.kerb))
        self.isl_kerb = clean(unary_union([self.median, self.islands]).difference(
            unary_union([self.median, self.islands]).buffer(-kw)))
        self.isl_top = clean(unary_union([self.median, self.islands]).difference(self.isl_kerb))
        log('layout: asphalt %.0f m2, sidewalk %.0f m2, median %.0f m2, islands %.0f m2' % (
            self.asphalt.area, self.sidewalk.area, self.median.area, self.islands.area))

    def arms_of(self, jid):
        """Road ends at junction jid -> list of (road, oriented P, oriented L, oriented R, incoming, oneway)."""
        out = []
        for r in self.ground:
            if r.internal or getattr(r, 'rb_end', None): continue
            for end in ('from', 'to'):
                if (r.frm if end == 'from' else r.to) != jid: continue
                if end == 'from':
                    P, L, R = r.P, r.L, r.R; incoming = (not r.oneway) or False
                    inc = False if r.oneway else None
                else:
                    P, L, R = r.P[::-1], r.R[::-1], r.L[::-1]
                    inc = True if r.oneway else None
                out.append(dict(road=r, P=P, L=L, R=R, S=arclen(P), inc=inc))
        return out

    def junctions(self):
        """Per-junction arm cut distances + junction zone polygons (no markings inside)."""
        zones = []; self.jarms = {}
        rbids = {g['j']['id'] for g in self.rb_geo}
        for g in self.rb_geo:
            zones.append(Point(g['c']).buffer(g['ro'] + 1.0, 64))
        for jid, j in self.J.items():
            if jid in rbids: continue
            if not self.ctx.contains(Point(j['x'], j['z'])): continue
            arms = self.arms_of(jid)
            if len(arms) < 2: continue
            internal = [self.cw[r.id] for r in self.ground if r.internal and r.frm == jid and r.id in self.cw]
            for a in arms:
                a['dir'] = a['P'][min(3, len(a['P']) - 1)] - a['P'][0]
                a['dir'] = a['dir'] / max(np.linalg.norm(a['dir']), 1e-9)
            for a in arms:
                others = [self.cw[b['road'].id] for b in arms if b is not a and b['road'].id in self.cw
                          and np.dot(b['dir'], a['dir']) < 0.9 and b['road'] is not a['road']] + internal
                U = prep(unary_union(others)) if others else None
                P, S, L, R = a['P'], a['S'], a['L'], a['R']
                last = -1.0
                if U is not None:
                    N = right_normals(P)
                    for s in np.arange(0, min(S[-1], 70), 0.75):
                        p, d, i, t = interp_at(P, S, s)
                        n = np.array([-d[1], d[0]])
                        seg = LineString([p - n * (L[i] + 0.3), p + n * (R[i] + 0.3)])
                        if U.intersects(seg): last = s
                cut = 0.0 if last < 0 else last + CFG['fillet'] * 0.6 + 0.5
                a['cut'] = min(cut, S[-1])
            self.jarms[jid] = arms
            if all(a['cut'] <= 0 for a in arms): continue
            beyond = []
            rad = 0
            for a in arms:
                P, S = a['P'], a['S']
                if a['cut'] >= S[-1] - 0.1: continue
                ln = substring(LineString(P), a['cut'], S[-1])
                hw = float(max(a['L'].max(), a['R'].max())) + 0.4
                if ln.length > 0.05: beyond.append(ln.buffer(hw, cap_style='flat'))
                rad = max(rad, a['cut'] + hw)
            c = Point(j['x'], j['z'])
            Z = self.A.intersection(c.buffer(rad + 2))
            if beyond: Z = Z.difference(unary_union(beyond))
            parts = as_polys(Z)
            if not parts: continue
            best = min(parts, key=lambda p: p.distance(c))
            zones.append(best)
        self.Jall = unary_union(zones) if zones else Polygon()
        log('junction zones:', len(zones))

    def splitters(self):
        out = []
        for g in self.rb_geo:
            c, ro = g['c'], g['ro']
            arms = []
            for r, at_start in g['arms']:
                P = r.P if at_start else r.P[::-1]
                d = P[min(4, len(P) - 1)] - P[0]; ang = math.atan2(d[1], d[0])
                arms.append((ang, r, P, at_start))
            arms.sort(key=lambda a: a[0])
            used = set()
            for i in range(len(arms)):
                for k in range(i + 1, len(arms)):
                    a, b = arms[i], arms[k]
                    da = abs((a[0] - b[0] + math.pi) % (2 * math.pi) - math.pi)
                    if da < math.radians(40) and i not in used and k not in used and a[1].oneway and b[1].oneway:
                        used |= {i, k}
                        ann = Point(c).buffer(ro + 16).difference(Point(c).buffer(ro + 1.2))
                        sa = self.cw[a[1].id]; sb = self.cw[b[1].id]
                        hull = unary_union([sa.intersection(ann), sb.intersection(ann)]).convex_hull
                        gap = hull.difference(sa.buffer(0.1)).difference(sb.buffer(0.1))
                        gp = [p for p in as_polys(gap) if p.area > 3]
                        if gp:
                            sp = max(gp, key=lambda p: p.area).buffer(-0.6).buffer(0.6)
                            if sp.area > 3: out.append(sp); continue
                        # carriageways touch: painted-width teardrop on the bisector
                        mang = math.atan2(math.sin(a[0]) + math.sin(b[0]), math.cos(a[0]) + math.cos(b[0]))
                        u = np.array([math.cos(mang), math.sin(mang)]); n = np.array([-u[1], u[0]])
                        p0 = c + u * (ro + 1.5); p1 = c + u * (ro + 14)
                        tear = Polygon([p0 - n * 1.3, p0 + n * 1.3, p1 + n * 0.3, p1 - n * 0.3]).buffer(0.4)
                        out.append(tear)
            for i, a in enumerate(arms):
                if i in used or a[1].oneway: continue
                u = a[2][min(4, len(a[2]) - 1)] - a[2][0]; u /= np.linalg.norm(u); n = np.array([-u[1], u[0]])
                p0 = c + u * (ro + 1.5); p1 = c + u * (ro + 14)
                out.append(Polygon([p0 - n * 1.6, p0 + n * 1.6, p1 + n * 0.3, p1 - n * 0.3]).buffer(0.4))
        return out

    # ---------------- markings
    def markings(self):
        W = []; Y = []          # (geometry, clip-mode)
        ok = self.asphalt.intersection(self.region).difference(self.Jall.buffer(0.3)).difference(self.islands.buffer(0.3)).difference(self.median.buffer(0.3))
        self.mark_ok = ok
        def strip(pts, w):
            if len(pts) < 2: return None
            ln = LineString(pts)
            if ln.length < 0.2: return None
            return ln.buffer(w / 2, cap_style='flat', join_style='mitre', mitre_limit=3)
        def dashed(pts, w, on, off, phase=0.0):
            ln = LineString(pts); Ltot = ln.length; out = []
            s = phase
            while s < Ltot:
                e = min(s + on, Ltot)
                if e - s > 0.3:
                    seg = substring(ln, s, e)
                    out.append(seg.buffer(w / 2, cap_style='flat'))
                s += on + off
            return out
        for r in self.ground:
            if r.cls in ('pedestrian', 'track', 'private_access', 'site_access') or len(r.P) < 2: continue
            P, L, R = r.P, r.L, r.R
            cls = r.cls; big = cls in ('avenue', 'boulevard')
            if not r.oneway:
                hw = (L + R) / 2
                park = PARK_W if r.parking and hw.min() > 5 else 0.0
                n_side = max(1, r.lanes // 2)
                # centre line
                if big:
                    Y.append(strip(offset_line(P, np.full(len(P), -0.13)), 0.12))
                    Y.append(strip(offset_line(P, np.full(len(P), 0.13)), 0.12))
                else:
                    W += dashed(P, 0.12, 3.0 if cls == 'street' else 2.0, 5.0 if cls == 'street' else 4.0)
                lane_w = (hw - park) / n_side
                for sg in (-1, 1):
                    for k in range(1, n_side):
                        W += dashed(offset_line(P, sg * lane_w * k), 0.12, 3.0, 6.0)
                    if park > 0:
                        W.append(strip(offset_line(P, sg * (hw - park)), 0.12))
                    elif big:
                        W.append(strip(offset_line(P, sg * (hw - 0.35)), 0.15))
            else:
                ps = r.partner_side if r.paired.any() else 0
                # outer side (away from partner) may have parking, inner side not
                in_off = R if ps > 0 else L            # inner half-width
                out_sign = -1 if ps > 0 else 1         # outer edge direction
                if ps == 0:
                    parkL = parkR = (PARK_W if r.parking and (L + R).min() > 3.4 * r.lanes + 2 * PARK_W else 0.0)
                    left_edge = -L + parkL; right_edge = R - parkR
                    if parkL: W.append(strip(offset_line(P, left_edge), 0.12)); W.append(strip(offset_line(P, right_edge), 0.12))
                    elif cls not in ('local',):
                        W.append(strip(offset_line(P, -L + 0.35), 0.15)); W.append(strip(offset_line(P, R - 0.35), 0.15))
                else:
                    outer = L if ps > 0 else R
                    park = PARK_W if r.parking and (outer + in_off).min() > 3.2 * r.lanes + PARK_W else 0.0
                    o_edge = out_sign * (outer - (park if park else 0.35))
                    W.append(strip(offset_line(P, o_edge), 0.12 if park else 0.15))
                    # inner: double-yellow half where carriageways meet, white edge line at a median
                    inner_line = np.where(r.has_median, in_off - 0.35, in_off - 0.13)
                    pts_in = offset_line(P, -out_sign * inner_line)
                    runs_m = r.has_median
                    for flag, lst, w in ((False, Y, 0.12), (True, W, 0.15)):
                        run = []
                        for k in range(len(P)):
                            if bool(runs_m[k]) == flag and r.paired[k]: run.append(k)
                            elif run:
                                if len(run) >= 2: lst.append(strip(pts_in[run], w))
                                run = []
                        if len(run) >= 2: lst.append(strip(pts_in[run], w))
                    left_edge = -L + (park if out_sign < 0 else 0) + (0 if out_sign < 0 else 0.13)
                    right_edge = R - (park if out_sign > 0 else 0)
                    left_edge = np.where(out_sign < 0, -L + (park if park else 0.35), -in_off + 0.13)
                    right_edge = np.where(out_sign > 0, R - (park if park else 0.35), in_off - 0.13)
                # lane dividers
                if r.lanes > 1:
                    lw = (right_edge - left_edge) / r.lanes
                    for k in range(1, r.lanes):
                        W += dashed(offset_line(P, left_edge + lw * k), 0.12, 3.0, 6.0)
        # roundabout ring lane divider (drawn inside the junction zone -> separate list)
        RW = []
        for g in self.rb_geo:
            rm = (g['ro'] + g['ri']) / 2
            circ = np.array([g['c'] + rm * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 160)])
            RW += dashed(circ, 0.12, 2.0, 3.0)
            ci = np.array([g['c'] + (g['ri'] + 0.4) * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 160)])
            RW.append(strip(ci, 0.15))
        self.ring_marks = [g for g in RW if g is not None]
        W = [g for g in W if g is not None and not g.is_empty]
        Y = [g for g in Y if g is not None and not g.is_empty]
        okp = prep(ok)
        def clip(lst, region, regp):
            arr = np.array(lst, dtype=object)
            inside = np.array([regp.contains(g) for g in arr]) if len(arr) else np.zeros(0, bool)
            out = list(arr[inside]) if len(arr) else []
            rest = arr[~inside] if len(arr) else []
            if len(rest):
                cl = shapely.intersection(np.array(list(rest)), region)
                out += [c for c in cl if not c.is_empty and c.area > 0.02]
            return out
        self.mW = clip(W, ok, okp); self.mY = clip(Y, ok, okp)
        self.junction_marks()
        log('markings: %d white, %d yellow pieces' % (len(self.mW), len(self.mY)))

    def junction_marks(self):
        """Stop lines, zebra crossings, give-way lines + traffic-light / sign props."""
        area = self.asphalt.intersection(self.region).difference(self.islands.buffer(0.2))
        W = list(getattr(self, 'ring_marks', []))
        areap = prep(area)
        clear = []
        H = self.terr.road
        def rect(p, d, n, s0, s1, a0, a1):
            pts = [p + d * s0 + n * a0, p + d * s1 + n * a0, p + d * s1 + n * a1, p + d * s0 + n * a1]
            return Polygon(pts)
        for jid, arms in self.jarms.items():
            j = self.J[jid]
            if not self.region.buffer(5).contains(Point(j['x'], j['z'])): continue
            ctrl = j['control']
            ranks = [CLASS_RANK.get(a['road'].cls, 1) for a in arms]
            top = max(ranks)
            for a, rk in zip(arms, ranks):
                r = a['road']
                if r.cls in ('site_access', 'private_access'): continue
                P, S = a['P'], a['S']; cut = a['cut']
                if cut <= 0 and ctrl not in ('signals',): continue
                zebra = ctrl == 'signals' and j.get('crossings', True)
                s_z0 = cut + 0.6; s_z1 = s_z0 + 3.5
                s_stop = (s_z1 + 1.2) if zebra else cut + 0.8
                if s_stop + 3 > S[-1] * 0.5 + (S[-1] * 0.5 if r.to is None or r.frm is None else 0):
                    if s_stop + 2 > S[-1]: continue
                p, d, i, t = interp_at(P, S, (s_z0 + s_z1) / 2 if zebra else s_stop)
                n = np.array([-d[1], d[0]])                   # right of the arm direction (pointing away)
                L, R = a['L'][i], a['R'][i]
                if zebra:
                    clear.append(rect(p, d, n, -2.0, 2.0, -L - 0.5, R + 0.5))
                    for off in np.arange(-L + 0.5, R - 0.4, 1.0):
                        W.append(rect(p, d, n, -1.75, 1.75, off, off + 0.5))
                    self.props['crossings'].append(dict(junction=jid, pos=[round(p[0], 2), round(float(H(*p)) + CFG['road_lift'], 2), round(p[1], 2)],
                                                        heading_deg=round(math.degrees(math.atan2(d[0], d[1])), 1), width=round(L + R, 2)))
                # incoming lanes: traffic travels along -d; its right = (d[1], -d[0]) = -n
                inc = a['inc']
                if inc is False: lo, hi = None, None
                elif inc is True: lo, hi = -L + 0.3, R - 0.3
                else:
                    if CFG['drive_side'] == 'right': lo, hi = -L + 0.3, -0.2
                    else: lo, hi = 0.2, R - 0.3
                need_stop = ctrl == 'signals' or (ctrl == 'stop_minor' and rk < top) or (ctrl == 'stop_minor' and rk == top and len(set(ranks)) == 1)
                need_give = ctrl == 'give_way' and (rk < top or len(set(ranks)) == 1)
                if lo is None: continue
                p2, d2, i2, _ = interp_at(P, S, s_stop); n2 = np.array([-d2[1], d2[0]])
                if need_stop:
                    W.append(rect(p2, d2, n2, -0.2, 0.2, lo, hi))
                elif need_give:
                    for off in np.arange(lo, hi - 0.5, 0.9):
                        W.append(rect(p2, d2, n2, -0.15, 0.15, off, off + 0.55))
                else: continue
                # sign / signal on the driver's kerb (right of incoming traffic = -n side for right-hand)
                side = -1 if CFG['drive_side'] == 'right' else 1
                if inc is True: side = -1 if CFG['drive_side'] == 'right' else 1
                edge = (a['L'][i2] if side < 0 else a['R'][i2]) + 0.8
                q = p2 + n2 * side * edge + d2 * 0.5
                rec = dict(junction=jid, road=r.id, pos=[round(q[0], 2), round(float(H(*q)) + CFG['road_lift'] + CFG['kerb_h'], 2), round(q[1], 2)],
                           heading_deg=round(math.degrees(math.atan2(d2[0], d2[1])), 1),
                           facing='traffic approaching along -heading')
                key = 'traffic_lights' if ctrl == 'signals' else ('stop_signs' if need_stop else 'give_way_signs')
                self.props[key].append(rec)
        # roundabout entries: give-way lines
        for g in self.rb_geo:
            for r, at_start in g['arms']:
                if r.oneway and at_start: continue        # exit arm
                P = r.P if at_start else r.P[::-1]
                S = arclen(P)
                L = (r.L if at_start else r.R[::-1]); R = (r.R if at_start else r.L[::-1])
                # first point outside ring + 1 m
                dist = np.linalg.norm(P - g['c'], axis=1)
                k = int(np.argmax(dist > g['ro'] + 1.0))
                p, d, i, _ = interp_at(P, S, S[k]); n = np.array([-d[1], d[0]])
                if r.oneway: lo, hi = -L[i] + 0.3, R[i] - 0.3
                else: lo, hi = (-L[i] + 0.3, -0.2) if CFG['drive_side'] == 'right' else (0.2, R[i] - 0.3)
                for off in np.arange(lo, hi - 0.5, 0.9):
                    W.append(rect(p, d, n, -0.15, 0.15, off, off + 0.55))
            # zebra beyond the splitter islands on every arm
            for r, at_start in g['arms']:
                P = r.P if at_start else r.P[::-1]; S = arclen(P)
                L = (r.L if at_start else r.R[::-1]); R = (r.R if at_start else r.L[::-1])
                dist = np.linalg.norm(P - g['c'], axis=1)
                if dist.max() < g['ro'] + 22: continue
                k = int(np.argmax(dist > g['ro'] + 18.5))
                p, d, i, _ = interp_at(P, S, S[k]); n = np.array([-d[1], d[0]])
                clear.append(rect(p, d, n, -2.0, 2.0, -L[i] - 0.5, R[i] + 0.5))
                for off in np.arange(-L[i] + 0.5, R[i] - 0.4, 1.0):
                    W.append(rect(p, d, n, -1.75, 1.75, off, off + 0.5))
                self.props['crossings'].append(dict(junction=g['j']['id'], pos=[round(p[0], 2), round(float(H(*p)) + CFG['road_lift'], 2), round(p[1], 2)],
                                                    heading_deg=round(math.degrees(math.atan2(d[0], d[1])), 1), width=round(L[i] + R[i], 2)))
        # lane / centre lines must not run through the zebra crossings
        if clear:
            C = unary_union(clear); Cp = prep(C)
            fix = lambda lst: [g2 for g2 in (g.difference(C) if Cp.intersects(g) else g for g in lst) if not g2.is_empty and g2.area > 0.02]
            self.mW = fix(self.mW); self.mY = fix(self.mY)
        cl = [c for c in shapely.intersection(np.array(W, dtype=object), area) if not c.is_empty] if W else []
        self.mW += cl

    # ---------------- props: street lights
    def street_lights(self):
        walk = self.sidewalk.buffer(-0.2); wp = prep(walk)
        lights = []
        H = self.terr.road
        for r in self.ground:
            if r.sidewalk <= 0 or len(r.P) < 2: continue
            both = r.cls in ('avenue', 'boulevard') or (r.L + r.R).mean() > 15
            N = right_normals(r.P)
            sides = [(-1, r.L), (1, r.R)]
            if r.paired.any():
                sides = [s for s in sides if s[0] != r.partner_side]
            for si, (sg, hw) in enumerate(sides):
                phase = 0 if (both or si == 0) else CFG['light_spacing'] / 2
                if not both and si == 1 and len(sides) == 2: phase = CFG['light_spacing'] / 2
                for s in np.arange(6 + phase, r.S[-1] - 4, CFG['light_spacing'] if both or len(sides) == 1 else CFG['light_spacing'] * 2):
                    p, d, i, _ = interp_at(r.P, r.S, s)
                    n = np.array([-d[1], d[0]])
                    q = p + n * sg * (hw[i] + CFG['kerb_w'] + 0.55)
                    pt = Point(q)
                    if not wp.contains(pt) or not self.region.contains(pt): continue
                    if self.Jall.distance(pt) < 4: continue
                    yaw = math.degrees(math.atan2(-n[0] * sg, -n[1] * sg))
                    lights.append((q, yaw, r.id))
        # thin out duplicates
        kept = []
        for q, yaw, rid in lights:
            if any(np.hypot(*(q - k[0])) < 12 for k in kept): continue
            kept.append((q, yaw, rid))
        for q, yaw, rid in kept:
            self.props['street_lights'].append(dict(pos=[round(q[0], 2), round(float(H(*q)) + CFG['road_lift'] + CFG['kerb_h'], 2), round(q[1], 2)],
                                                    arm_heading_deg=round(yaw, 1), road=rid))

    # ---------------- elevated decks
    def build_decks(self, accs):
        H = self.terr
        A = self.asphalt.union(self.median)
        Ap = prep(A)
        reg = self.region
        nd = 0
        for r in self.decks:
            P0 = np.array(r.r['pts'], float)
            h = P0[:, 2]
            P = densify(P0[:, :2], 2.0)
            # interpolate h along densified line
            S0 = arclen(P0[:, :2]); S = arclen(P)
            hh = np.interp(S, S0, h)
            g = H.road(P[:, 0], P[:, 1])
            # decks ignore local dips (river, pits): heavy smoothing of the ground profile (~120 m)
            from scipy.ndimage import gaussian_filter1d, maximum_filter1d
            gs = gaussian_filter1d(maximum_filter1d(g, 31, mode='nearest'), 20, mode='nearest')
            y = gaussian_filter1d(np.where(hh > 0.6, gs, g) + hh, 6, mode='nearest')
            # grade check
            # clip to region by arclength runs
            inside = np.array([reg.contains(Point(p)) for p in P])
            if inside.sum() < 2: continue
            k0 = max(0, int(np.argmax(inside)) - 1); k1 = min(len(P) - 1, len(P) - 1 - int(np.argmax(inside[::-1])) + 1)
            P, y, S, hh = P[k0:k1 + 1], y[k0:k1 + 1], S[k0:k1 + 1] - S[k0], hh[k0:k1 + 1]
            nd += 1
            grade = np.abs(np.diff(y)) / np.maximum(np.diff(S), 1e-6)
            self.stats['deck_max_grade'] = round(max(self.stats.get('deck_max_grade', 0.0), float(grade.max()) if len(grade) else 0), 4)
            hw = r.width / 2
            N = right_normals(P)
            bw = 0.45                               # barrier thickness
            def off(o): return offset_line(P, np.full(len(P), o))
            Lr, Rr = off(-hw), off(hw)
            Lo, Ro = off(-hw - bw), off(hw + bw)
            th = CFG['deck_thickness']; bh = CFG['barrier_h']
            asp, con, lw = accs['RG_Asphalt'], accs['RG_Concrete'], accs['RG_LineWhite']
            lift = 0.0
            for k in range(len(P) - 1):
                a, b = k, k + 1
                # road top
                ya, yb = y[a], y[b]
                def V(p, yy): return (float(p[0]), float(yy), float(p[1]))
                # asphalt deck top (two tris)
                ia = [asp.vert(*V(Lr[a], ya)), asp.vert(*V(Rr[a], ya)), asp.vert(*V(Rr[b], yb)), asp.vert(*V(Lr[b], yb))]
                self._tri_up(asp, ia[0], ia[1], ia[2]); self._tri_up(asp, ia[0], ia[2], ia[3])
                # barriers (inner face, top, outer face) and slab sides + underside
                for E, O, sg in ((Lr, Lo, -1), (Rr, Ro, 1)):
                    sa, sb = S[a] / 4, S[b] / 4
                    con.quad(V(E[a], ya), V(E[b], yb), V(E[b], yb + bh), V(E[a], ya + bh), [(sa, 0), (sb, 0), (sb, bh / 4), (sa, bh / 4)])
                    con.quad(V(E[a], ya + bh), V(E[b], yb + bh), V(O[b], yb + bh), V(O[a], ya + bh), [(sa, 0), (sb, 0), (sb, .1), (sa, .1)])
                    con.quad(V(O[a], ya + bh), V(O[b], yb + bh), V(O[b], yb - th), V(O[a], ya - th), [(sa, 0), (sb, 0), (sb, (bh + th) / 4), (sa, (bh + th) / 4)])
                sa, sb = S[a] / 4, S[b] / 4
                con.quad(V(Lo[a], ya - th), V(Lo[b], yb - th), V(Ro[b], yb - th), V(Ro[a], ya - th), [(sa, 0), (sb, 0), (sb, 2.6), (sa, 2.6)])
            # markings on deck: edge lines + lane divider
            for o in (-hw + 0.4, hw - 0.4):
                self._deck_line(lw, P, y, o, 0.15, None)
            if r.lanes >= 2:
                for k in range(1, r.lanes):
                    self._deck_line(lw, P, y, -hw + 2 * hw * k / r.lanes, 0.15, (4.0, 8.0))
            # end caps of slab if deck ends inside region
            # pillars
            for s in np.arange(CFG['pillar_spacing'] / 2, S[-1], CFG['pillar_spacing']):
                if np.interp(s, S, hh) < 3.0: continue
                best = None
                for ds in (0, 4, -4, 8, -8, 12, -12):
                    ss = s + ds
                    if ss < 0 or ss > S[-1]: continue
                    p, d, i, _ = interp_at(P, S, ss)
                    if not Ap.contains(Point(p).buffer(1.2)):
                        best = (p, d, ss); break
                if best is None:
                    p, d, i, _ = interp_at(P, S, s); best = (p, d, s); onroad = True
                else: onroad = False
                p, d, ss = best
                ytop = float(np.interp(ss, S, y)) - th
                ybot = float(H.raw(*p)) - 0.5
                self._pillar(con, p, d, ybot, ytop, r.width)
                self.props['pillars'].append(dict(road=r.id, pos=[round(p[0], 2), round(ybot + 0.5, 2), round(p[1], 2)],
                                                  top=round(ytop, 2), on_carriageway=onroad))
        log('decks built:', nd)

    def _tri_up(self, acc, i0, i1, i2):
        a, b, c = (np.array(acc.V[i]) for i in (i0, i1, i2))
        n = np.cross(b - a, c - a)        # Godot coords, y up
        if n[1] < 0: acc.F.append((i0, i2, i1))
        else: acc.F.append((i0, i1, i2))

    def _deck_line(self, acc, P, y, o, w, dash):
        A = offset_line(P, np.full(len(P), o - w / 2)); B = offset_line(P, np.full(len(P), o + w / 2))
        S = arclen(P)
        for k in range(len(P) - 1):
            if dash:
                m = (S[k] + S[k + 1]) / 2 % (dash[0] + dash[1])
                if m > dash[0]: continue
            yy = [y[k] + 0.02, y[k + 1] + 0.02]
            ids = [acc.vert(A[k][0], yy[0], A[k][1], share=False), acc.vert(B[k][0], yy[0], B[k][1], share=False),
                   acc.vert(B[k + 1][0], yy[1], B[k + 1][1], share=False), acc.vert(A[k + 1][0], yy[1], A[k + 1][1], share=False)]
            self._tri_up(acc, ids[0], ids[1], ids[2]); self._tri_up(acc, ids[0], ids[2], ids[3])

    def _pillar(self, acc, p, d, y0, y1, deck_w):
        n = np.array([-d[1], d[0]])
        a, b = 0.9, 1.1            # half sizes along d / across
        cap_w = deck_w / 2 + 0.2
        def box3(c, hd, hn, ya, yb):
            pts = [c + d * sx * hd + n * sn * hn for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for i in range(4):
                p0, p1 = pts[i], pts[(i + 1) % 4]
                L = np.linalg.norm(p1 - p0) / 4
                acc.quad((p0[0], ya, p0[1]), (p1[0], ya, p1[1]), (p1[0], yb, p1[1]), (p0[0], yb, p0[1]),
                         [(0, ya / 4), (L, ya / 4), (L, yb / 4), (0, yb / 4)])
            ids = [acc.vert(q[0], ya, q[1], share=False) for q in pts]
            self._tri_down(acc, ids)
        box3(p, a, b, y0, y1 - 1.0)
        box3(p, a + 0.15, cap_w, y1 - 1.0, y1)   # pier cap

    def _tri_down(self, acc, ids):
        acc.F.append((ids[0], ids[2], ids[1])); acc.F.append((ids[0], ids[3], ids[2]))

    # ---------------- 3D build
    def build(self):
        tile = CFG['tile']
        accs = {m: MeshAcc(m, m, tile[m]) for m in tile}
        T = self.terr
        ry = lambda x, z: float(T.road(x, z))
        lift = CFG['road_lift']; kh = CFG['kerb_h']
        reg = self.region
        clipr = lambda g: clean(g.intersection(reg))
        asphalt = clipr(self.asphalt); walk = clipr(self.sidewalk); kerb = clipr(self.kerb)
        ik = clipr(self.isl_kerb); itop = clipr(self.isl_top)
        self.final = dict(asphalt=asphalt, walk=walk, kerb=kerb)
        add_surface(accs['RG_Asphalt'], asphalt, CFG['grid_road'], ry, lift)
        add_surface(accs['RG_Sidewalk'], walk, CFG['grid_walk'], ry, lift + kh)
        kerb = clean(kerb.simplify(0.04)); ik = clean(ik.simplify(0.04))
        add_flat(accs['RG_Kerb'], kerb, ry, lift + kh)
        add_flat(accs['RG_Kerb'], ik, ry, lift + kh)
        add_surface(accs['RG_Grass'], itop, CFG['grid_walk'], ry, lift + kh - 0.02)
        # kerb faces toward the road
        Ab = asphalt.boundary.buffer(0.03)
        Abp = prep(Ab)
        top = lambda x, z: ry(x, z) + lift + kh
        bot = lambda x, z: ry(x, z) + lift - 0.02
        add_walls(accs['RG_Kerb'], kerb, top, bot, keep_edge=lambda m: Abp.contains(Point(m)))
        add_walls(accs['RG_Kerb'], ik, top, bot, keep_edge=lambda m: Abp.contains(Point(m)) or True)
        # sidewalk outer skirt (edges not touching the kerb / the asphalt) down below terrain
        Kp = prep(kerb.buffer(0.05)); regb = prep(reg.boundary.buffer(0.05))
        sbot = lambda x, z: min(float(T.raw(x, z)), ry(x, z)) - 0.25
        add_walls(accs['RG_Sidewalk'], walk, top, sbot,
                  keep_edge=lambda m: not Kp.contains(Point(m)) and not Abp.contains(Point(m)) and not regb.contains(Point(m)))
        # asphalt skirt where the road meets bare ground (no kerb), e.g. site accesses
        Sp = prep(unary_union([walk, kerb, ik, itop]).buffer(0.05))
        add_walls(accs['RG_Asphalt'], asphalt, lambda x, z: ry(x, z) + lift, sbot,
                  keep_edge=lambda m: not Sp.contains(Point(m)) and not regb.contains(Point(m)))
        # markings
        ml = CFG['line_lift'] + lift
        for g in self.mW: add_flat(accs['RG_LineWhite'], g, ry, ml)
        for g in self.mY: add_flat(accs['RG_LineYellow'], g, ry, ml)
        self.build_decks(accs)
        self.accs = accs
        tot = 0
        for m, a in accs.items():
            log('  %-14s %7d tris' % (m, a.ntris())); tot += a.ntris()
        self.stats['triangles'] = tot
        self.stats['triangles_by_material'] = {m: a.ntris() for m, a in accs.items()}
        log('total triangles', tot)
        # quality checks: terrain poking through asphalt
        pts = np.array([v for v in accs['RG_Asphalt'].V])
        if len(pts):
            raw = T.raw(pts[:, 0], pts[:, 2]); top_y = pts[:, 1]
            self.stats['asphalt_verts_below_terrain_pct'] = round(float(np.mean(raw > top_y - 0.005) * 100), 2)
            self.stats['asphalt_max_float_m'] = round(float(np.percentile(top_y - raw, 99)), 3)

    # ---------------- export
    def export(self, path, collision_path=None):
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = make_materials()
        objs = []
        for m, a in self.accs.items():
            if not a.F: continue
            objs.append(self._make_obj('RG_' + self.name + '_' + m.split('_', 1)[1], a, mats[m]))
        root = bpy.data.objects.new('roads_' + self.name, None)
        bpy.context.scene.collection.objects.link(root)
        for o in objs: o.parent = root
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_image_format='JPEG',
                                  export_jpeg_quality=88, export_apply=True, export_yup=True,
                                  export_materials='EXPORT', export_texcoords=True, export_normals=True,
                                  export_extras=False)
        log('wrote', path, '%.1f MB' % (os.path.getsize(path) / 1e6))
        if collision_path:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            col = MeshAcc('col', 'col', 4.0)
            T = self.terr; ry = lambda x, z: float(T.road(x, z)); lift = CFG['road_lift']; kh = CFG['kerb_h']
            for t in tessellate(self.final['asphalt'].simplify(0.3), 10.0): col.tri_xz(t, ry, lift)
            for t in tessellate(unary_union([self.final['walk'], self.final['kerb']]).simplify(0.3), 10.0): col.tri_xz(t, ry, lift + kh)
            for k in ('RG_Concrete',):   # decks: reuse deck geometry as is
                a = self.accs[k]
                off = len(col.V); col.V += a.V; col.UV += a.UV; col.F += [(i + off, j + off, k2 + off) for i, j, k2 in a.F]
            a = self.accs['RG_Asphalt']
            o = self._make_obj('roads_' + self.name + '_col', col, None)
            bpy.ops.export_scene.gltf(filepath=collision_path, export_format='GLB', export_materials='NONE',
                                      export_texcoords=False, export_normals=False, export_yup=True)
            self.stats['collision_triangles'] = col.ntris()
            log('wrote', collision_path, col.ntris(), 'tris')

    def _make_obj(self, name, a, mat):
        import bpy
        V = np.array(a.V, float)
        Vb = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)       # Godot -> Blender
        me = bpy.data.meshes.new(name)
        me.from_pydata(Vb.tolist(), [], [list(f) for f in a.F])
        # Godot->Blender is a proper rotation (det +1): winding is preserved
        if a.UV:
            uvl = me.uv_layers.new(name='UVMap')
            UV = np.array(a.UV, float)
            loops = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', loops)
            uv = UV[loops]; uv[:, 1] = -uv[:, 1]
            uvl.data.foreach_set('uv', uv.ravel())
        me.validate(); me.update()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        if mat: me.materials.append(mat)
        bpy.context.scene.collection.objects.link(o)
        return o

    def run(self, glb, props_json, col_glb=None):
        self.select()
        b = self.ctx.bounds
        self.terr = Terrain(b, self.work)
        log('terrain ready', self.terr.H.shape)
        self.pair(); self.roundabouts(); self.layout(); self.markings(); self.street_lights()
        self.build()
        self.export(glb, col_glb)
        fp = unary_union([self.final['asphalt'], self.final['walk'], self.final['kerb'], self.isl_top.intersection(self.region)])
        open(os.path.join(self.work, self.name + '_footprint.wkb'), 'wb').write(shapely.to_wkb(fp.simplify(0.5)))
        for k in self.props:
            for rec in self.props[k]:
                if rec.get('pos') and rec['pos'][1] is None:
                    x, _, z = rec['pos']; rec['pos'][1] = round(float(self.terr.road(x, z)) + CFG['road_lift'] + CFG['kerb_h'], 2)
        out = dict(generator='roadgen.py', district_or_bbox=self.name, coords='Godot world metres [x, y, z]; heading_deg = atan2(dx, dz) of the arm direction pointing AWAY from the junction (yaw about +y)',
                   source=self.data.get('attribution'), counts={k: len(v) for k, v in self.props.items()}, stats=self.stats, **self.props)
        json.dump(out, open(props_json, 'w'), indent=1)
        log('wrote', props_json, out['counts'])
        log('stats', json.dumps(self.stats))

# ----------------------------------------------------------------- materials
def _jpeg(src, dst, size=1024, mode='RGB'):
    from PIL import Image
    if not os.path.exists(dst):
        im = Image.open(src).convert(mode)
        if max(im.size) > size: im = im.resize((size, size), Image.LANCZOS)
        im.save(dst, quality=90)
    return dst

def make_paint(dst, rgb):
    """Slightly worn road paint (own procedural texture, CC0)."""
    from PIL import Image
    if os.path.exists(dst): return dst
    rng = np.random.default_rng(7)
    n = 256
    base = np.ones((n, n, 3)) * np.array(rgb)[None, None]
    noise = rng.normal(0, 1, (n, n))
    from scipy.ndimage import gaussian_filter
    worn = gaussian_filter(rng.normal(0, 1, (n, n)), 6, mode='wrap')
    worn = (worn - worn.min()) / (worn.max() - worn.min())
    k = 1.0 - 0.10 * noise.clip(-2, 2) * 0.5 - 0.22 * np.clip(worn - 0.55, 0, 1) * 2.2
    img = np.clip(base * k[..., None], 0, 1)
    Image.fromarray((img * 255).astype(np.uint8)).save(dst, quality=92)
    return dst

def make_materials():
    import bpy
    td = os.path.join(HERE, 'textures'); os.makedirs(td, exist_ok=True)
    tex = dict(
        RG_Asphalt=_jpeg(TOKYO + '/hosp/asphalt.jpg', td + '/rg_asphalt.jpg'),
        RG_Sidewalk=_jpeg(GAME + '/tex/pavement_albedo.png', td + '/rg_sidewalk.jpg'),
        RG_Kerb=_jpeg(GAME + '/tex/kerb_albedo.png', td + '/rg_kerb.jpg', 512),
        RG_Grass=_jpeg(TOKYO + '/hosp/grass.jpg', td + '/rg_grass.jpg'),
        RG_Concrete=_jpeg(GAME + '/tex/plateau/Concrete034_Color.jpg', td + '/rg_concrete.jpg'),
        RG_LineWhite=make_paint(td + '/rg_line_white.jpg', (0.86, 0.86, 0.84)),
        RG_LineYellow=make_paint(td + '/rg_line_yellow.jpg', (0.85, 0.66, 0.16)),
    )
    rough = dict(RG_Asphalt=0.9, RG_Sidewalk=0.8, RG_Kerb=0.75, RG_Grass=0.95, RG_Concrete=0.85,
                 RG_LineWhite=0.6, RG_LineYellow=0.6)
    mats = {}
    for name, f in tex.items():
        m = bpy.data.materials.new(name)
        if not m.use_nodes: m.use_nodes = True
        nt = m.node_tree; bsdf = nt.nodes.get('Principled BSDF')
        img = bpy.data.images.load(f); img.name = os.path.basename(f)
        tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
        nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = rough[name]
        if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.3
        if name == 'RG_Concrete': m.use_backface_culling = False   # decks / pillars: double sided
        else: m.use_backface_culling = True
        mats[name] = m
    return mats

# ----------------------------------------------------------------- CLI
def region_for(args):
    hb = CFG['hospital_box']
    data = json.load(open(CFG['roads_json']))
    if args.district:
        D = load_districts()
        if args.district not in D: sys.exit('unknown district %r; known: %s' % (args.district, ', '.join(D)))
        base = Polygon(D[args.district]['poly'])
        name = args.name or args.district
    else:
        x0, z0, x1, z1 = args.bbox
        if x1 <= x0 or z1 <= z0: sys.exit('bbox must be x0 z0 x1 z1 with x1>x0, z1>z0')
        base = box(x0, z0, x1, z1); name = args.name or 'bbox_%d_%d_%d_%d' % (x0, z0, x1, z1)
    # junction ownership: a junction (and its roundabout) belongs to the tile containing its centre
    own, foreign = [], []
    for j in data['junctions']:
        p = Point(j['x'], j['z'])
        rad = (float(j.get('roundabout_radius') or 26) + 22) if j['control'] == 'roundabout' else 0
        if rad == 0: continue
        (own if base.contains(p) else foreign).append(p.buffer(rad, 48))
    reg = base
    if own: reg = reg.union(unary_union(own))
    if foreign: reg = reg.difference(unary_union(foreign))
    reg = reg.difference(box(*hb))
    return name, clean(reg)

def main():
    ap = argparse.ArgumentParser(description='Madinati3D procedural road generator')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--district', help='district id from districts.py (e.g. midtown)')
    g.add_argument('--bbox', nargs=4, type=float, metavar=('X0', 'Z0', 'X1', 'Z1'), help='Godot world bbox')
    ap.add_argument('--name', help='output base name (default: district id)')
    ap.add_argument('--out', default=os.path.join(HERE, 'out'))
    ap.add_argument('--drive-side', choices=['right', 'left'], default='right')
    ap.add_argument('--no-collision', action='store_true')
    a = ap.parse_args()
    CFG['drive_side'] = a.drive_side
    name, reg = region_for(a)
    log('region', name, 'area %.0f m2' % reg.area, 'bounds', [round(v) for v in reg.bounds])
    gen = RoadGen(name, reg, out_dir=a.out)
    os.makedirs(a.out, exist_ok=True)
    gen.run(os.path.join(a.out, name + '_roads.glb'), os.path.join(a.out, name + '_props.json'),
            None if a.no_collision else os.path.join(a.out, name + '_roads_col.glb'))
    # 2D debug plan
    try: debug_plan(gen, os.path.join(HERE, 'work', name + '_plan.png'))
    except Exception as e: log('debug plan failed', e)

def debug_plan(gen, fn, view=None):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from shapely.plotting import plot_polygon
    fig, ax = plt.subplots(figsize=(12, 18) if view is None else (12, 12), dpi=80)
    for g, c in ((gen.final['walk'], '#c8c0b0'), (gen.final['kerb'], '#777'), (gen.final['asphalt'], '#333'),
                 (gen.median, '#5a5'), (gen.islands, '#4a4'), (gen.Jall, '#a33')):
        for p in as_polys(g): plot_polygon(p, ax=ax, add_points=False, facecolor=c, edgecolor='none', alpha=0.85 if c != '#a33' else 0.25)
    for g in gen.mW:
        for p in as_polys(g): plot_polygon(p, ax=ax, add_points=False, facecolor='w', edgecolor='none')
    for g in gen.mY:
        for p in as_polys(g): plot_polygon(p, ax=ax, add_points=False, facecolor='y', edgecolor='none')
    for l in gen.props['street_lights']: ax.plot(l['pos'][0], l['pos'][2], '.', color='orange', ms=3)
    for l in gen.props['traffic_lights']: ax.plot(l['pos'][0], l['pos'][2], 'o', color='lime', ms=3)
    for l in gen.props['pillars']: ax.plot(l['pos'][0], l['pos'][2], 's', color='blue', ms=3)
    ax.set_aspect('equal'); ax.invert_yaxis()
    if view: ax.set_xlim(view[0], view[2]); ax.set_ylim(view[3], view[1])
    plt.savefig(fn, bbox_inches='tight'); plt.close(fig)

if __name__ == '__main__':
    main()
