#!/usr/bin/env python3
"""Midtown placement plans: checks midtown_places.json against the real road footprint
and draws the top-down PNGs.

Run (CPU light, ~10-20 s, no Blender, no Godot):
    nice -n 10 python3 /home/claude/agents/level/midtown_plans.py      (no -I: shapely is in the user site)

Reads (read-only):
    /home/claude/roadgen/work/midtown_footprint.wkb   road footprint (asphalt+sidewalk), Godot x/z
    /home/claude/agents/design/buildings.json          kept/new buildings (footprints)
    /home/claude/agents/design/roads.json              roads of the neighbouring districts
    /home/claude/agents/level/midtown_places.json      the plan (single source of truth)
Writes ONLY into /home/claude/agents/level/:
    midtown_places_check.json       entrance / bay checks + suggested doors (nearest road-facing edge)
    midtown_open_areas_resolved.json exact plaza + gardens polygons, every tree/bench/lamp instance
    plan_midtown_overview.png, plan_central_plaza.png, plan_station_gardens.png
Requirements: shapely >= 2.0, Pillow.
"""
import json, math, os, sys
from shapely import wkb
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from PIL import Image, ImageDraw, ImageFont

OUT = '/home/claude/agents/level'
FOOT = '/home/claude/roadgen/work/midtown_footprint.wkb'
BLD = '/home/claude/agents/design/buildings.json'
ROADS = '/home/claude/agents/design/roads.json'
PLACES = os.path.join(OUT, 'midtown_places.json')
HOSP_BOX = box(-10, -189, 66, -111)

def font(sz):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
F10, F12, F14, F18 = font(10), font(12), font(14), font(18)

def polys(g):
    if g is None or g.is_empty: return []
    if isinstance(g, Polygon): return [g]
    if hasattr(g, 'geoms'): return [p for x in g.geoms for p in polys(x)]
    return []

# ------------------------------------------------------------------ load
foot = wkb.loads(open(FOOT, 'rb').read())
if not foot.is_valid: foot = foot.buffer(0)
B = json.load(open(BLD))
R = json.load(open(ROADS))
P = json.load(open(PLACES))
OA = P['open_areas']

bld = {}
for b in B['buildings']:
    fp = b.get('footprint')
    if not fp or len(fp) < 3: continue
    pg = Polygon(fp)
    if not pg.is_valid: pg = pg.buffer(0)
    if pg.is_empty: continue
    bld[b['id']] = (b, pg)

AREA_BOX = box(-260, -520, 200, 140)          # plaza + gardens neighbourhood
other = []
for r in R['roads']:
    if r.get('district') == 'midtown': continue
    if r.get('cls') in ('expressway', 'ramp', 'tunnel'): continue
    pts = r.get('pts') or []
    if len(pts) < 2: continue
    if any(len(p) > 2 and abs(p[2]) > 0.6 for p in pts): continue
    ln = LineString([(p[0], p[1]) for p in pts])
    if not ln.intersects(AREA_BOX): continue
    other.append(ln.buffer(r.get('width', 8) / 2 + r.get('sidewalk', 2), cap_style=2, join_style=2))
other = unary_union(other) if other else Polygon()
roads_all = unary_union([foot, other])
bld_near = unary_union([pg for (b, pg) in bld.values() if pg.intersects(AREA_BOX) and b['type'] != 'hospital'])

# ------------------------------------------------------------------ entrance checks
def edge_candidates(fp):
    pg = orient(Polygon(fp), 1.0)
    c = list(pg.exterior.coords)
    out = []
    for (x1, z1), (x2, z2) in zip(c[:-1], c[1:]):
        L = math.hypot(x2 - x1, z2 - z1)
        if L < 6: continue
        nx, nz = (z2 - z1) / L, -(x2 - x1) / L          # outward normal of a CCW ring
        mx, mz = (x1 + x2) / 2, (z1 + z2) / 2
        d = foot.distance(Point(mx + nx, mz + nz))
        out.append(dict(mid=[round(mx, 1), round(mz, 1)], door=[round(mx + 0.5 * nx, 1), round(mz + 0.5 * nz, 1)],
                        heading_deg=round(math.degrees(math.atan2(nx, nz)), 1), len=round(L, 1), dist_to_road=round(d, 1)))
    out.sort(key=lambda e: (round(e['dist_to_road'] / 2), -e['len']))
    return out

check = {'note': 'dist_to_road = metres from the point to the Midtown road footprint (asphalt+sidewalk). Doors: not on the road and <= 6 m from it (<= 12 m = forecourt, still OK). '
                 'removed_by_roads uses the roadint/cut_glb.py rule: convex hull of the building overlaps the footprint by > 4 m2 -> the building was cut from the tile.',
         'places': [], 'buildings': [], 'open_areas': {}}

def bld_status(bid):
    if bid not in bld:
        return dict(bld_id=bid, in_buildings_json=False)
    b, pg = bld[bid]
    ov = pg.convex_hull.intersection(foot).area
    is_lot = str(b.get('source', '')).startswith('new:') and b['type'] in ('parking', 'fuel')
    return dict(bld_id=bid, in_buildings_json=True, type_now=b['type'], overlap_m2=round(ov, 1),
                removed_by_roads=(ov > 4.0 and not is_lot),
                note=('lot (no mesh): clip the lot by the road footprint' if is_lot and ov > 0.5 else ''))

def is_lot(pl):
    a = str(pl['building'].get('action', ''))
    return 'lot' in a or 'canopy' in a

final = json.loads(json.dumps(P))           # deep copy -> midtown_places_final.json
for pl, fpl in zip(P['places'], final['places']):
    rec = dict(id=pl['id'])
    bid = pl['building'].get('bld_id', '') or ''
    if bid in bld or bid.startswith(('b', 'r')) and not bid.startswith('new'):
        rec['building'] = bld_status(bid)
        check['buildings'].append(rec['building'])
    alt = pl.get('alternative', {}).get('bld_id')
    if alt: check['buildings'].append(dict(bld_status(alt), role='alternative for ' + pl['id']))
    fp = pl['building'].get('footprint')
    # rev3: building cut by the roads -> rebuild on the rest of the plot
    ir = pl['building'].get('if_removed') or {}
    if rec.get('building', {}).get('removed_by_roads') and ir.get('mode') == 'rebuild_on_cut_plot' and fp:
        rest = max(polys(Polygon(fp).difference(foot.buffer(1.0))), key=lambda p: p.area, default=None)
        if rest is not None and rest.area >= ir.get('min_area_m2', 150):
            rest = orient(rest.simplify(0.3), 1.0)
            fp = [[round(x, 1), round(z, 1)] for x, z in rest.exterior.coords]
            fpl['building'].update(bld_id='new:on_cut_plot_of_' + bid, action='NEW %d-storey building on the cut plot of %s (original minus road + 1 m)' % (ir.get('floors', 2), bid),
                                   floors=ir.get('floors', 2), area_m2=round(rest.area), footprint=fp)
            fpl['icon_pos'] = [round(rest.centroid.x, 1), round(rest.centroid.y, 1)]
            fpl['entrance']['pos'] = None
            rec['rebuilt'] = dict(from_bld=bid, new_area_m2=round(rest.area), lost_m2=round(Polygon(pl['building']['footprint']).area - rest.area, 1))
            rec['building'] = dict(rec['building'], removed_by_roads=False, note='rebuilt on the cut plot')
    # rev3: lots are clipped to the road (+0.5 m); a driveway may touch the footprint
    if fp and is_lot(pl):
        lp = Polygon(fp); cl = max(polys(lp.difference(foot.buffer(0.5))), key=lambda p: p.area, default=None)
        if cl is not None and cl.area < lp.area - 1:
            cl = orient(cl.simplify(0.3), 1.0); fp = [[round(x, 1), round(z, 1)] for x, z in cl.exterior.coords]
            fpl['building']['footprint'] = fp; rec['lot_clipped_m2'] = round(lp.area - cl.area, 1)
            if fpl['entrance'].get('pos') and foot.contains(Point(fpl['entrance']['pos'])): fpl['entrance']['pos'] = None
    e = fpl['entrance']['pos']
    roadless = str(pl['entrance'].get('faces_road', '')).startswith('none')
    cands = edge_candidates(fp) if fp else []
    rec['suggested'] = cands[0] if cands else None
    rec['edges'] = cands[:4]
    if e is None:
        if cands and cands[0]['dist_to_road'] <= 6.0:
            s = cands[0]; fpl['entrance'].update(pos=s['door'], heading_deg=s['heading_deg'], confidence='auto: nearest road-facing edge (midtown_plans.py)')
            e = s['door']; rec['verdict'] = 'OK (auto)'
        else:
            rec['verdict'] = 'REVIEW: no road-facing edge within 6 m'
    d0 = foot.distance(Point(e)) if e else 99; on = foot.contains(Point(e)) if e else False
    rec.update(plan_door=pl['entrance']['pos'], final_door=e, final_heading=fpl['entrance'].get('heading_deg'),
               door_dist_to_road=round(d0, 1), door_on_road=on)
    if 'verdict' in rec: pass
    elif roadless:
        rec['verdict'] = 'OK' if not on else 'REVIEW: kiosk on the road'
    elif is_lot(pl):
        rec['verdict'] = 'OK (lot driveway)' if d0 <= 3.0 else 'REVIEW: driveway %.1f m from road' % d0
    else:
        if on: rec['verdict'] = 'REVIEW: door point lies on the road footprint'
        elif d0 <= 6.0: rec['verdict'] = 'OK'
        elif d0 <= 12.0: rec['verdict'] = 'OK (forecourt %.0f m)' % d0
        else: rec['verdict'] = 'REVIEW: door %.0f m from any road' % d0
        if rec['verdict'].startswith('REVIEW') and cands and cands[0]['dist_to_road'] <= 6.0:
            s = cands[0]
            fpl['entrance'].update(pos=s['door'], heading_deg=s['heading_deg'], confidence='auto: nearest road-facing edge (midtown_plans.py)')
            rec['final'] = 'replaced by suggested door in midtown_places_final.json'; e = s['door']
    if rec.get('building', {}).get('removed_by_roads'):
        rec['verdict'] = 'BLOCKER: building cut by the pass-2 roads - choose another building'
        fpl['status'] = 'BLOCKER: building removed by roads'
    # rev3: job office - auto desk, kerb_auto bus row; then checks
    jo = fpl.get('job_office')
    if jo and jo.get('auto') and fpl['entrance'].get('pos'):
        dx, dz = fpl['entrance']['pos']; hd = fpl['entrance']['heading_deg']; nx, nz = math.sin(math.radians(hd)), math.cos(math.radians(hd))
        desk = [round(dx - 4.0 * nx, 1), round(dz - 4.0 * nz, 1)]
        jo.update(npc_desk=desk, npc_stand=[round(desk[0] - .8 * nx, 1), round(desk[1] - .8 * nz, 1)], npc_heading_deg=hd,
                  player_spot=[round(desk[0] + 1.2 * nx, 1), round(desk[1] + 1.2 * nz, 1)])
        if isinstance(fpl.get('job'), dict) and isinstance(fpl['job'].get('licence_point'), str): fpl['job']['licence_point'] = desk
        vs = jo.get('vehicle_spawn')
        if isinstance(vs, dict) and vs.get('kind') == 'kerb_auto':
            s0 = 0.0
            while s0 < 30 and not foot.contains(Point(dx + s0 * nx, dz + s0 * nz)): s0 += 0.25
            off = s0 + 5.0 + vs['bay_w_m'] / 2      # road starts at s0; + boulevard sidewalk 5 m + half bay
            # right-hand traffic: the building (at -n) must be on the driver's right. right(f) = (-fz, fx) = -n  ->  f = (-nz, nx)
            fx, fz = -nz, nx
            L = vs['count'] * vs['bay_len_m']; cx, cz = dx + off * nx, dz + off * nz
            vs.update(**{'from': [round(cx - fx * L / 2, 1), round(cz - fz * L / 2, 1)], 'to': [round(cx + fx * L / 2, 1), round(cz + fz * L / 2, 1)],
                         'vehicle_heading_deg': round(math.degrees(math.atan2(fx, fz)), 1), 'kerb_offset_m': round(off, 2),
                         'note_drive_side': 'flip heading by 180 deg and swap from/to if the game chooses left-hand traffic'})
    jo = fpl.get('job_office')
    if jo:
        jr = {}
        if fp and isinstance(jo.get('npc_desk'), list): jr['npc_desk_inside_building'] = Polygon(fp).contains(Point(jo['npc_desk']))
        vs = jo.get('vehicle_spawn')
        if isinstance(vs, dict) and 'from' in vs:
            w = 3.5 if 'bus' in jo.get('vehicle', '') else 2.5
            g = LineString([vs['from'], vs['to']]).buffer(w / 2, cap_style=2)
            jr['spawn_row'] = dict(length_m=round(LineString([vs['from'], vs['to']]).length, 1),
                                   on_road_m2=round(g.intersection(foot).area, 1), area_m2=round(g.area, 1),
                                   on_buildings_m2=round(g.intersection(bld_near if g.intersects(AREA_BOX) else unary_union([pg for (b, pg) in bld.values() if pg.intersects(g)])).area, 1))
            want_road = 'lay-by' in vs.get('kind', '') or 'kerb' in vs.get('kind', '')
            ok = jr['spawn_row']['on_buildings_m2'] < 1.0 and ((jr['spawn_row']['on_road_m2'] > 0.5 * g.area) if want_road else (jr['spawn_row']['on_road_m2'] < 0.2 * g.area))
            jr['spawn_verdict'] = 'OK' if ok else 'REVIEW: spawn row %s' % ('not on the kerb lane' if want_road else 'overlaps road/buildings')
        rec['job_office'] = jr
    check['places'].append(rec)

# ------------------------------------------------------------------ open areas
def along(line, spacing, offsets=(0.0,), start=0.0, alternate=False):
    ln = LineString(line); pts = []; s = start; i = 0
    while s <= ln.length + 1e-6:
        p = ln.interpolate(s); q = ln.interpolate(min(s + 0.5, ln.length)); r0 = ln.interpolate(max(s - 0.5, 0))
        dx, dz = q.x - r0.x, q.y - r0.y; L = math.hypot(dx, dz) or 1
        nx, nz = -dz / L, dx / L                      # +offset = right of travel direction (x east, z south)
        offs = [offsets[i % len(offsets)]] if alternate else offsets
        for o in offs:
            pts.append(((p.x + nx * o, p.y + nz * o), (dx / L, dz / L), o))
        s += spacing; i += 1
    return pts

def resolve(key, area, a):
    paved = []
    for pth in a['paths']:
        paved.append(LineString(pth['line']).buffer(pth['width'] / 2, cap_style=2, join_style=2))
    for d in a['discs']:
        if d['kind'] != 'water': paved.append(Point(d['c']).buffer(d['r']))
    water = unary_union([Point(d['c']).buffer(d['r']) for d in a['discs'] if d['kind'] == 'water'])
    paved = unary_union(paved).intersection(area)
    lawn = area.difference(paved).difference(water)
    res = dict(area_m2=round(area.area), bounds=[round(v, 1) for v in area.bounds],
               polygon=[[[round(x, 2), round(z, 2)] for x, z in p.exterior.coords] for p in polys(area)],
               paved_m2=round(paved.area), lawn_m2=round(lawn.area), water_m2=round(water.area), issues=[])
    # paths clipped by roads / buildings
    for pth in a['paths']:
        g = LineString(pth['line']).buffer(pth['width'] / 2, cap_style=2)
        g = g.difference(Point(pth['line'][0]).buffer(pth['width'])).difference(Point(pth['line'][-1]).buffer(pth['width']))  # ends may touch the sidewalk
        bad = g.intersection(roads_all).area + g.intersection(bld_near).area
        if bad > 1.0 and pth['id'] not in ('front_walk',):
            res['issues'].append('%s: %.0f m2 of the path lies on a road/building (expected only at its ends)' % (pth['id'], bad))
    # trees
    trees = []
    clear = paved.buffer(2.0)
    tspec = a['trees']
    for name, t in tspec.items():
        if 'pts' in t:
            for p in t['pts']:
                ok = area.buffer(-0.5).contains(Point(p))
                trees.append(dict(group=name, species=t['species'], pos=p, ok=ok))
                if not ok: res['issues'].append('tree %s %s outside the area' % (name, p))
        elif 'offsets' in t:
            spine = a['paths'][0]['line']
            skip = unary_union([Point(d['c']).buffer(d['r'] + 4) for d in a['discs']] +
                               [Point(pp['line'][0]).buffer(8) for pp in a['paths'][1:]])
            for (pos, _, _) in along(spine, t['spacing'], t['offsets'], start=6):
                P_ = Point(pos)
                if area.buffer(-1.5).contains(P_) and not skip.contains(P_):
                    trees.append(dict(group=name, species=t['species'], pos=[round(pos[0], 1), round(pos[1], 1)], ok=True))
        elif 'grid' in t:
            g = t['grid']; minx, minz, maxx, maxz = area.bounds
            keep_out = paved.buffer(t['clear_path']).union(water.buffer(3))
            if key == 'central_plaza':
                keep_out = keep_out.union(Point(0, 0).buffer(12))
            inner = area.buffer(-2.0)
            existing = [Point(tr['pos']) for tr in trees]
            z = minz + g / 2
            row = 0
            while z < maxz:
                x = minx + g / 2 + (g / 2 if row % 2 else 0)
                while x < maxx:
                    q = Point(x, z)
                    if inner.contains(q) and not keep_out.contains(q) and all(q.distance(e) > 5 for e in existing):
                        trees.append(dict(group=name, species=t['species'], pos=[round(x, 1), round(z, 1)], ok=True))
                    x += g
                z += g * 0.866; row += 1
    res['trees'] = trees
    # benches
    benches = []
    if isinstance(a['benches'], list):
        for bb in a['benches']:
            ok = area.contains(Point(bb['pos']))
            benches.append(dict(bb, ok=ok))
            if not ok: res['issues'].append('bench %s outside the area' % bb['pos'])
    else:
        r_ = a['benches']; spine = a['paths'][0]['line']
        for (pos, (dx, dz), o) in along(spine, r_['spacing'], [r_['offset'], -r_['offset']], start=12, alternate=True):
            fx, fz = (dz, -dx) if o > 0 else (-dz, dx)   # face back towards the spine
            if area.contains(Point(pos)):
                benches.append(dict(pos=[round(pos[0], 1), round(pos[1], 1)], heading_deg=round(math.degrees(math.atan2(fx, fz)), 0), ok=True))
        for d in a['discs']:
            if d['kind'] == 'water' and r_.get('fountain_n'):
                for k in range(r_['fountain_n']):
                    ang = 2 * math.pi * (k + 0.5) / r_['fountain_n']
                    px, pz = d['c'][0] + r_['fountain_r'] * math.sin(ang), d['c'][1] + r_['fountain_r'] * math.cos(ang)
                    benches.append(dict(pos=[round(px, 1), round(pz, 1)], heading_deg=round(math.degrees(math.atan2(-math.sin(ang), -math.cos(ang))), 0), ok=True))
        for gt in a.get('gates', []):
            benches.append(dict(pos=gt['pos'], heading_deg=None, ok=True, note='2 benches at gate %s, place by eye' % gt['id']))
    res['benches'] = benches
    # lamps
    lamps = []
    sp = a['lamps']['spacing']
    for pth in a['paths']:
        off = pth['width'] / 2 + 0.6
        for (pos, _, _) in along(pth['line'], sp, [off, -off], start=sp / 2, alternate=True):
            q = Point(pos)
            if area.contains(q) and not (key == 'central_plaza' and q.distance(Point(0, 0)) < 9):
                lamps.append([round(pos[0], 1), round(pos[1], 1)])
    res['lamps'] = lamps
    # taxi rank / car bays
    def bay_check(tr):
        L = LineString([tr['from'], tr['to']])
        g = L.buffer(tr['bay'][1] / 2, cap_style=2)
        return dict(id=tr['id'], length_m=round(L.length, 1), needed_m=tr['count'] * tr['bay'][0],
                    dist_to_road=round(foot.distance(g), 2), on_road_m2=round(g.intersection(foot).area, 1),
                    in_area_m2=round(g.intersection(area).area, 1))
    if 'taxi_rank' in a: res['taxi_rank'] = bay_check(a['taxi_rank'])
    res['counts'] = dict(trees=len(trees), benches=len(benches), lamps=len(lamps))
    return res, paved, lawn, water

# exact Central Plaza: road-free face containing spawn, minus buildings, inside the design outline + 12 m
face = None
for pg in polys(box(-140, -140, 180, 140).difference(foot)):
    if pg.contains(Point(0, 0)): face = pg
cp_design = Polygon(OA['central_plaza']['boundary_design'])
if face is None:
    check['open_areas']['central_plaza_warning'] = 'spawn (0,0) lies on the road footprint or no closed face found; using boundary_design'
    face = cp_design
cp_area = face.intersection(cp_design.buffer(12)).difference(bld_near.buffer(0.5)).difference(HOSP_BOX)
cp_area = max(polys(cp_area), key=lambda p: p.area)
cp_res, cp_paved, cp_lawn, cp_water = resolve('central_plaza', cp_area, OA['central_plaza'])
cp_res['spawn_clear_radius_m'] = round(Point(0, 0).distance(cp_area.exterior), 1)
if 'central_plaza_warning' in check['open_areas']:
    cp_res['issues'].insert(0, check['open_areas']['central_plaza_warning'])

sg = OA['station_gardens']
sg_raw = Polygon(sg['poly_orig']).union(Polygon(sg['wedge_east']))
sg_area = sg_raw.difference(roads_all.buffer(0.3)).difference(bld_near.buffer(1.0)).difference(HOSP_BOX)
pieces = sorted(polys(sg_area), key=lambda p: -p.area)
sg_area = pieces[0]
sg_res, sg_paved, sg_lawn, sg_water = resolve('station_gardens', sg_area, sg)
sg_res['pieces_dropped'] = [round(p.area) for p in pieces[1:] if p.area > 20]
sg_res['roads_crossing_orig_m2'] = round(Polygon(sg['poly_orig']).intersection(roads_all).area)

check['open_areas'] = dict(central_plaza={k: v for k, v in cp_res.items() if k not in ('trees', 'benches', 'lamps', 'polygon')},
                           station_gardens={k: v for k, v in sg_res.items() if k not in ('trees', 'benches', 'lamps', 'polygon')})
json.dump(check, open(os.path.join(OUT, 'midtown_places_check.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(dict(central_plaza=cp_res, station_gardens=sg_res), open(os.path.join(OUT, 'midtown_open_areas_resolved.json'), 'w'), ensure_ascii=False, indent=1)
final['meta']['final_note'] = 'generated by midtown_plans.py: midtown_places.json with REVIEW entrances replaced by the checked road-facing door; builders use THIS file'
json.dump(final, open(os.path.join(OUT, 'midtown_places_final.json'), 'w'), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ drawing
CAT_COL = {'الفصائل': (220, 60, 60), 'الوظائف الرئيسية': (40, 150, 230), 'وظائف أخرى': (60, 170, 90), 'المتاجر': (0, 160, 150),
           'السيارات': (240, 140, 30), 'المال': (60, 170, 70), 'الخدمات': (130, 100, 200), 'الترفيه': (230, 90, 170)}
CAT_EN = {'الفصائل': 'Factions', 'الوظائف الرئيسية': 'Main jobs', 'وظائف أخرى': 'Other jobs', 'المتاجر': 'Shops',
          'السيارات': 'Cars', 'المال': 'Money', 'الخدمات': 'Services', 'الترفيه': 'Leisure'}

class Canvas:
    def __init__(s, x0, z0, x1, z1, k, panel=300, title=''):
        s.x0, s.z0, s.k = x0, z0, k
        s.W, s.H = int((x1 - x0) * k), int((z1 - z0) * k)
        s.img = Image.new('RGB', (s.W, s.H), (238, 236, 230))        # map only; anything outside is clipped
        s.d = ImageDraw.Draw(s.img)
        s.pan = Image.new('RGB', (panel, s.H), (28, 29, 32))        # side panel, separate (rev2: map no longer paints over it)
        s.dp = ImageDraw.Draw(s.pan)
        s.px = 12; s.py = 12
        s.text_panel(title, F18, (255, 255, 255)); s.py += 6
    def T(s, x, z): return ((x - s.x0) * s.k, (z - s.z0) * s.k)
    def poly(s, g, fill=None, outline=None, width=1, hole=(238, 236, 230)):
        # hole=None: do not paint interiors (use for overlays drawn piecewise)
        for p in polys(g):
            s.d.polygon([s.T(*c) for c in p.exterior.coords], fill=fill, outline=outline)
            if width > 1 and outline: s.d.line([s.T(*c) for c in p.exterior.coords], fill=outline, width=width)
            if hole is not None and fill is not None:
                for i in p.interiors:
                    s.d.polygon([s.T(*c) for c in i.coords], fill=hole)
    def line(s, pts, col, w=1): s.d.line([s.T(*p) for p in pts], fill=col, width=max(1, int(w)))
    def dot(s, p, r, col, outline=None):
        x, y = s.T(*p); s.d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=outline)
    def arrow(s, p, hdg, L, col, w=2):
        a = math.radians(hdg); q = (p[0] + L * math.sin(a), p[1] + L * math.cos(a))
        s.line([p, q], col, w)
        for da in (150, -150):
            b = math.radians(hdg + da); r = (q[0] + L * 0.35 * math.sin(b), q[1] + L * 0.35 * math.cos(b)); s.line([q, r], col, w)
    def label(s, p, t, col=(20, 20, 20), f=None, dx=6, dy=-6):
        x, y = s.T(*p); s.d.text((x + dx, y + dy), t, fill=col, font=f or F12)
    def grid(s, step, x1, z1):
        x = math.ceil(s.x0 / step) * step
        while x < x1:
            X = (x - s.x0) * s.k; s.d.line([X, 0, X, s.H], fill=(215, 212, 205)); s.d.text((X + 2, 2), '%d' % x, fill=(120, 120, 120), font=F10); x += step
        z = math.ceil(s.z0 / step) * step
        while z < z1:
            Y = (z - s.z0) * s.k; s.d.line([0, Y, s.W, Y], fill=(215, 212, 205)); s.d.text((2, Y + 2), '%d' % z, fill=(120, 120, 120), font=F10); z += step
    def scalebar(s, m):
        x, y = 20, s.H - 30; L = m * s.k
        s.d.rectangle([x, y, x + L, y + 6], fill=(20, 20, 20)); s.d.text((x, y - 16), '%d m' % m, fill=(20, 20, 20), font=F12)
        s.d.text((s.W - 40, 10), 'N', fill=(20, 20, 20), font=F18); s.d.line([s.W - 34, 32, s.W - 34, 60], fill=(20, 20, 20), width=3)
        s.d.polygon([(s.W - 40, 38), (s.W - 34, 28), (s.W - 28, 38)], fill=(20, 20, 20))
    def text_panel(s, t, f=None, col=(210, 210, 210)):
        s.dp.text((s.px, s.py), t, fill=col, font=f or F12); s.py += (f.size if hasattr(f, 'size') else 12) + 5
    def key(s, col, t, shape='box'):
        x, y = s.px, s.py + 2
        if shape == 'dot': s.dp.ellipse([x, y, x + 10, y + 10], fill=col)
        elif shape == 'line': s.dp.line([x, y + 5, x + 14, y + 5], fill=col, width=3)
        else: s.dp.rectangle([x, y, x + 12, y + 10], fill=col)
        s.dp.text((x + 20, s.py), t, fill=(210, 210, 210), font=F12); s.py += 17
    def save(s, name):
        out = Image.new('RGB', (s.W + s.pan.width, s.H)); out.paste(s.img, (0, 0)); out.paste(s.pan, (s.W, 0))
        out.save(os.path.join(OUT, name)); print('wrote', name)

ROAD_COL = (120, 123, 128)
def base(c, bbox_g):          # roads only; buildings come after the open areas (rev2 draw order)
    c.poly(roads_all.intersection(bbox_g), fill=ROAD_COL)

def base_buildings(c, bbox_g):
    for (b, pg) in bld.values():
        if pg.intersects(bbox_g):
            col = (200, 196, 188) if b['type'] in ('decor', 'tower') else (214, 200, 170) if b['type'] in ('lowrise', 'villa', 'mansion') else (190, 190, 200)
            c.poly(pg, fill=col, outline=(150, 146, 138))
    c.poly(HOSP_BOX, outline=(200, 40, 40), width=2, fill=None)

def draw_places(c, bbox_g, big=False):
    for pl in final['places']:              # resolved entrances
        col = CAT_COL[pl['legend_cat']]
        if str(pl.get('status', '')).startswith('BLOCKER'): col = (255, 0, 0)
        fp = pl['building'].get('footprint')
        if fp and Polygon(fp).intersects(bbox_g):
            c.poly(Polygon(fp), fill=tuple(int(v * 0.45 + 255 * 0.55) for v in col), outline=col, width=2)
        if not bbox_g.contains(Point(pl['icon_pos'])): continue
        c.dot(pl['icon_pos'], 7 if big else 5, col, outline=(255, 255, 255))
        e = pl['entrance']
        c.dot(e['pos'], 3, (230, 0, 0)); c.arrow(e['pos'], e.get('heading_deg') or 0, 6 if big else 25, (230, 0, 0))
        for se in pl.get('secondary_entrances', []):
            c.dot(se['pos'], 3, (255, 120, 0))
            if se.get('heading_deg') is not None: c.arrow(se['pos'], se['heading_deg'], 5 if big else 20, (255, 120, 0))
        c.label(pl['icon_pos'], pl['name_en'], f=F12 if big else F10)
        jo = pl.get('job_office') or {}
        if 'npc_desk' in jo: c.dot(jo['npc_desk'], 3, (0, 90, 255))           # blue = NPC licence/mission desk
        vs = jo.get('vehicle_spawn')
        if isinstance(vs, dict) and 'from' in vs: c.line([vs['from'], vs['to']], (0, 90, 255), max(2, int(2.5 * c.k)))

def bays(c, tr, col=(255, 210, 0)):
    a, b = tr['from'], tr['to']; L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, nz = -uz, ux; w = tr['bay'][1] / 2; n = tr['count']; bl = L / n
    for i in range(n):
        p0 = (a[0] + ux * bl * i, a[1] + uz * bl * i); p1 = (a[0] + ux * bl * (i + 1), a[1] + uz * bl * (i + 1))
        q = [(p0[0] + nx * w, p0[1] + nz * w), (p1[0] + nx * w, p1[1] + nz * w), (p1[0] - nx * w, p1[1] - nz * w), (p0[0] - nx * w, p0[1] - nz * w)]
        c.d.polygon([c.T(*p) for p in q], outline=col, fill=None); c.d.line([c.T(*q[0]), c.T(*q[3])], fill=col, width=2)

def open_ground(c, a, area):
    # rev2: lawn = whole area, then each paved piece separately (a union of paths can enclose a lawn -> its hole must not be painted)
    c.poly(area, fill=(150, 190, 120), hole=None)
    for pth in a['paths']:
        c.poly(LineString(pth['line']).buffer(pth['width'] / 2, cap_style=2, join_style=2).intersection(area), fill=(226, 214, 186), hole=None)
    for d in a['discs']:
        if d['kind'] not in ('water',): c.poly(Point(d['c']).buffer(d['r']).intersection(area), fill=(226, 214, 186), hole=None)
    for d in a['discs']:
        if d['kind'] == 'water': c.poly(Point(d['c']).buffer(d['r']), fill=(80, 150, 210), outline=(40, 90, 150), hole=None)

def open_area(c, a, res, area, paved, lawn, water):
    c.poly(area, outline=(40, 120, 40), width=2, fill=None)
    for pth in a['paths']: c.line(pth['line'], (170, 150, 110), 1)
    for d in a['discs']:
        if d['kind'] == 'spawn':
            c.dot(d['c'], d['r'] * c.k, None, outline=(200, 0, 160)); c.dot(d['c'], 4, (200, 0, 160)); c.label(d['c'], 'SPAWN (0,0) r 8 m clear', (200, 0, 160), F12)
    for t in res['trees']:
        palm = 'palm' in t['species']
        c.dot(t['pos'], (2.2 if palm else 3.5) * c.k / 2.5 if c.k < 4 else (2.5 if palm else 4.0) * c.k / 2, (40, 120, 50) if not palm else (90, 140, 40), outline=(20, 70, 30) if t['ok'] else (255, 0, 0))
    for b in res['benches']:
        c.dot(b['pos'], max(2, 0.9 * c.k), (120, 70, 30))
        if b.get('heading_deg') is not None: c.arrow(b['pos'], b['heading_deg'], 1.6, (120, 70, 30), 1)
    for l in res['lamps']: c.dot(l, max(1.5, 0.35 * c.k), (240, 200, 0), outline=(60, 60, 60))
    if 'taxi_rank' in a: bays(c, a['taxi_rank']); c.label(a['taxi_rank']['from'], 'TAXI RANK x%d' % a['taxi_rank']['count'], (150, 110, 0))
    for g in a.get('gates', []): c.dot(g['pos'], 5, (40, 120, 40), outline=(255, 255, 255)); c.label(g['pos'], g['id'], (20, 80, 20), F14)

# --- 1. overview
X0, Z0, X1, Z1 = -380, -1120, 300, 740
c = Canvas(X0, Z0, X1, Z1, 0.75, panel=330, title='Midtown places - overview')
bb = box(X0, Z0, X1, Z1)
c.grid(100, X1, Z1); base(c, bb)
c.poly(cp_area, fill=(170, 200, 140), outline=(40, 120, 40), hole=None); c.poly(sg_area, fill=(150, 190, 120), outline=(40, 120, 40), hole=None)
base_buildings(c, bb)
c.label((cp_area.centroid.x, cp_area.centroid.y), 'Central Plaza', (20, 90, 20), F12, dx=-30, dy=12)
c.label((sg_area.centroid.x, sg_area.centroid.y), 'Station Gardens', (20, 90, 20), F12, dx=-50)
draw_places(c, bb); c.scalebar(200)
c.text_panel('Godot x/z, north up, 1 px = %.2f m' % (1 / c.k))
c.text_panel('roads = roadgen footprint (+ other districts)')
for cat, col in CAT_COL.items():
    if any(p['legend_cat'] == cat for p in P['places']): c.key(col, '%s  (%d)' % (CAT_EN[cat], sum(p['legend_cat'] == cat for p in P['places'])), 'dot')
c.key((230, 0, 0), 'main entrance + facing', 'line'); c.key((255, 120, 0), 'secondary entrance', 'line')
c.key((0, 90, 255), 'job office: NPC desk (dot), vehicle spawn (line)', 'line')
c.key((200, 40, 40), 'hospital site (fixed)', 'line'); c.py += 8
for pl in P['places']: c.text_panel('%-22s %s' % (pl['id'][3:], pl['building']['bld_id']), F10)
c.save('plan_midtown_overview.png')

# --- 2. Central Plaza (+ hospital front)
X0, Z0, X1, Z1 = -75, -200, 125, 80
c = Canvas(X0, Z0, X1, Z1, 4.0, panel=320, title='Central Plaza (spawn) + hospital front')
bb = box(X0, Z0, X1, Z1)
c.grid(10, X1, Z1); base(c, bb)
open_ground(c, OA['central_plaza'], cp_area); base_buildings(c, bb)
open_area(c, OA['central_plaza'], cp_res, cp_area, cp_paved, cp_lawn, cp_water)
cb = OA['central_plaza']['car_bays']; c.dot(cb['around'], 6, (255, 210, 0)); c.label(cb['around'], 'player car bays x3', (150, 110, 0))
pl_by = {p['id']: p for p in P['places']}
bays(c, pl_by['mt_taxi']['parking'][0]); c.label(pl_by['mt_taxi']['parking'][0]['from'], 'taxi fleet x6', (150, 110, 0))
h = pl_by['mt_hospital']
for pk in h['parking']:
    if 'rect' in pk: r_ = pk['rect']; c.d.rectangle([*c.T(r_[0], r_[1]), *c.T(r_[2], r_[3])], outline=(230, 0, 0), width=2); c.label((r_[0], r_[1]), 'ER bay', (200, 0, 0))
draw_places(c, bb, big=True); c.scalebar(20)
for t in ['Area %d m2  (paved %d, lawn %d, water %d)' % (cp_res['area_m2'], cp_res['paved_m2'], cp_res['lawn_m2'], cp_res['water_m2']),
          'Bounds x %.0f..%.0f  z %.0f..%.0f' % tuple(cp_res['bounds'][i] for i in (0, 2, 1, 3)),
          'Trees %d  Benches %d  Lamps %d' % (cp_res['counts']['trees'], cp_res['counts']['benches'], cp_res['counts']['lamps']),
          'Promenade 8 m, Fountain Walk 6 m', 'Fountain basin r 5.5 m @ (34,0), ring r 10',
          'Taxi rank 6 x 6 m on h_front (x 20..56)', 'ATM kiosk (14,-4.5)', 'grid 10 m, 1 px = 0.25 m']:
    c.text_panel(t, F12)
c.py += 6
for k_, col, sh in [((150, 190, 120), 'lawn', 'box'), ((226, 214, 186), 'paving', 'box'), ((80, 150, 210), 'water', 'box'), ((90, 140, 40), 'palm', 'dot'),
                    ((40, 120, 50), 'shade tree', 'dot'), ((120, 70, 30), 'bench (arrow = faces)', 'dot'), ((240, 200, 0), 'lamp', 'dot'), ((255, 210, 0), 'bays', 'line')]:
    c.key(k_, col, sh)
for iss in cp_res['issues'][:12]: c.text_panel('! ' + iss[:46], F10, (255, 120, 120))
c.save('plan_central_plaza.png')

# --- 3. Station Gardens
X0, Z0, X1, Z1 = -215, -470, -25, 30
c = Canvas(X0, Z0, X1, Z1, 2.5, panel=320, title='Station Gardens')
bb = box(X0, Z0, X1, Z1)
c.grid(25, X1, Z1); base(c, bb)
open_ground(c, sg, sg_area)
c.poly(cp_area.intersection(bb), fill=(190, 210, 170), outline=(40, 120, 40), hole=None)
base_buildings(c, bb)
open_area(c, sg, sg_res, sg_area, sg_paved, sg_lawn, sg_water); c.scalebar(50)
for t in ['Area %d m2  (paved %d, lawn %d)' % (sg_res['area_m2'], sg_res['paved_m2'], sg_res['lawn_m2']),
          'Bounds x %.0f..%.0f  z %.0f..%.0f' % tuple(sg_res['bounds'][i] for i in (0, 2, 1, 3)),
          'Trees %d  Benches %d  Lamps %d' % (sg_res['counts']['trees'], sg_res['counts']['benches'], sg_res['counts']['lamps']),
          'Old Tracks Walk 10 m, cross paths 4 m', 'Fountain r 8 m @ (-120,-245), plaza r 16',
          'Taxi lay-by 6 x 6 m, Plaza link west side', 'grid 25 m, 1 px = 0.4 m']:
    c.text_panel(t, F12)
tr = sg_res.get('taxi_rank', {})
c.text_panel('taxi lay-by: dist to road %s m, on road %s m2' % (tr.get('dist_to_road'), tr.get('on_road_m2')), F10)
for iss in sg_res['issues'][:14]: c.text_panel('! ' + iss[:46], F10, (255, 120, 120))
c.save('plan_station_gardens.png')

bad = [p['id'] for p in check['places'] if p.get('verdict', 'OK') != 'OK']
print('entrances to review:', bad or 'none')
print('plaza', cp_res['area_m2'], 'm2, issues', len(cp_res['issues']), '| gardens', sg_res['area_m2'], 'm2, issues', len(sg_res['issues']))
