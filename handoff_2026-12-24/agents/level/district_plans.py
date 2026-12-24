#!/usr/bin/env python3
"""Generic district placement check + overview plan (Soho first; works for any <district>_places.json).

Run (CPU light):  nice -n 10 python3 /home/claude/agents/level/district_plans.py soho     (no -I: shapely is in the user site)

Road footprint: /home/claude/roadgen/work/<district>_footprint.wkb if it exists (roadgen output), otherwise built
from /home/claude/agents/design/roads.json (each surface road buffered by width/2 + sidewalk; decks, ramps, tunnels skipped).
Writes ONLY into /home/claude/agents/level/:
  <d>_places_check.json   every place: building exists?, removed_by_roads (WKB only), edge candidates, verdict
  <d>_places_final.json   entrances resolved (null or REVIEW -> best road-facing edge), picks resolved (cafe, night walk)
  <d>_office_gardens.json former offices (restored_from = office_removed) that become gardens
  plan_<d>_overview.png
Requirements: shapely >= 2.0, Pillow.
"""
import json, math, os, sys
from shapely import wkb
from shapely.geometry import Polygon, Point, LineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1] if len(sys.argv) > 1 else 'soho'
OUT = '/home/claude/agents/level'
SUF = '_dp' if D == 'midtown' else ''   # midtown_plans.py owns midtown_places_check/final + plan_midtown_overview; do not overwrite
P = json.load(open(os.path.join(OUT, '%s_places.json' % D)))
B = json.load(open('/home/claude/agents/design/buildings.json'))
R = json.load(open('/home/claude/agents/design/roads.json'))
X0, Z0, X1, Z1 = P['meta']['bbox']
DPOLY = Polygon(P['meta']['district_poly'])
BB = box(X0 - 120, Z0 - 120, X1 + 120, Z1 + 120)

def polys(g):
    if g is None or g.is_empty: return []
    if isinstance(g, Polygon): return [g]
    return [p for x in getattr(g, 'geoms', []) for p in polys(x)]

# ---------------- roads
road_items = []
for r in R['roads']:
    pts = r.get('pts') or []
    if len(pts) < 2 or r.get('cls') in ('expressway', 'ramp', 'tunnel'): continue
    if any(len(p) > 2 and abs(p[2]) > 0.6 for p in pts): continue
    ln = LineString([(p[0], p[1]) for p in pts])
    if not ln.intersects(BB): continue
    road_items.append((r, ln, ln.buffer(r.get('width', 8) / 2 + r.get('sidewalk', 2), cap_style=2, join_style=2)))
WKB = '/home/claude/roadgen/work/%s_footprint.wkb' % D
if os.path.exists(WKB):
    foot = wkb.loads(open(WKB, 'rb').read()); foot = foot if foot.is_valid else foot.buffer(0); FOOT_SRC = 'roadgen WKB'
else:
    foot = unary_union([g for (_, _, g) in road_items]); FOOT_SRC = 'roads.json (width/2 + sidewalk)'
decks = [LineString([(p[0], p[1]) for p in r['pts']]) for r in R['roads']
         if r.get('cls') in ('expressway', 'ramp') and len(r.get('pts') or []) > 1 and LineString([(p[0], p[1]) for p in r['pts']]).intersects(BB)]

def nearest_road(pt):
    best = None
    for (r, ln, g) in road_items:
        d = g.distance(pt)
        if best is None or d < best[0]: best = (d, r)
    return dict(road=best[1]['id'], cls=best[1]['cls'], parking_lane=best[1].get('parking'), dist=round(best[0], 1)) if best else None

# ---------------- buildings
bld = {}
for b in B['buildings']:
    fp = b.get('footprint')
    if not fp or len(fp) < 3: continue
    pg = Polygon(fp); pg = pg if pg.is_valid else pg.buffer(0)
    if not pg.is_empty and pg.intersects(BB): bld[b['id']] = (b, pg)

def edges(pg):
    pg = orient(pg, 1.0); c = list(pg.exterior.coords); out = []
    for (x1, z1), (x2, z2) in zip(c[:-1], c[1:]):
        L = math.hypot(x2 - x1, z2 - z1)
        if L < 6: continue
        nx, nz = (z2 - z1) / L, -(x2 - x1) / L
        mx, mz = (x1 + x2) / 2, (z1 + z2) / 2
        out.append(dict(mid=[round(mx, 1), round(mz, 1)], door=[round(mx + .5 * nx, 1), round(mz + .5 * nz, 1)],
                        heading_deg=round(math.degrees(math.atan2(nx, nz)), 1), len=round(L, 1),
                        dist_to_road=round(foot.distance(Point(mx + nx, mz + nz)), 1)))
    out.sort(key=lambda e: (round(e['dist_to_road'] / 2), -e['len']))
    return out

def place_poly(pl):
    fp = pl['building'].get('footprint'); bid = pl['building'].get('bld_id')
    if isinstance(fp, list): return Polygon(fp)
    if bid in bld: return bld[bid][1]
    return None

check = dict(district=D, footprint_source=FOOT_SRC, places=[], picks={}, replacements={})
final = json.loads(json.dumps(P))
used_ids = {pl['building'].get('bld_id') for pl in P['places']}

def survives(pg):
    """roadint/cut_glb.py rule: a mesh whose hull overlaps the road footprint by > 4 m2 is cut from the tile (WKB only)."""
    return FOOT_SRC != 'roadgen WKB' or pg.convex_hull.intersection(foot).area <= 4.0

def is_lot(pl):
    a = str(pl['building'].get('action', ''))
    return 'lot' in a or 'canopy' in a

def run_pick(pk):
    cands = []
    for centre in [pk['near']] + pk.get('alt_near', []):
        c = Point(centre)
        for bid, (b, pg) in bld.items():
            if bid in used_ids or b['type'] not in pk['types'] or b.get('district') not in (D, pk.get('district_also')): continue
            if b.get('floors', 99) > pk.get('max_floors', 99) or not (pk.get('min_area_m2', 0) <= b.get('area_m2', 0) <= pk.get('max_area_m2', 1e9)): continue
            d = pg.distance(c)
            if d > pk['radius_m'] or not survives(pg): continue
            e = edges(pg)
            if e and e[0]['dist_to_road'] <= pk.get('max_edge_dist', 3.0):
                cands.append(dict(bld_id=bid, source=b.get('source'), floors=b.get('floors'), area_m2=b.get('area_m2'), dist_m=round(d, 1),
                                  near=centre, restored_from=b.get('restored_from'), centroid=[round(pg.centroid.x, 1), round(pg.centroid.y, 1)]))
        if cands: break
    cands.sort(key=lambda x: x['dist_m'])
    return cands

def adopt(fpl, ch, how):
    fpl['building'].update(bld_id=ch['bld_id'], chosen_by=how, source=ch['source'], floors=ch['floors'], area_m2=ch['area_m2'],
                           footprint=[[round(x, 1), round(z, 1)] for x, z in bld[ch['bld_id']][1].exterior.coords])
    fpl['icon_pos'] = ch['centroid']; fpl['entrance']['pos'] = None; used_ids.add(ch['bld_id'])

# picks first (cafe, scooter office ...)
for pl, fpl in zip(P['places'], final['places']):
    pk = pl['building'].get('pick')
    if not pk: continue
    cands = run_pick(pk); check['picks'][pl['id']] = cands[:8]
    if cands: adopt(fpl, cands[0], 'district_plans.py pick rule')
    else: fpl['status'] = 'BLOCKER: no surviving building matches the pick rule - widen radius/floors'

for pl, fpl in zip(P['places'], final['places']):
    bid = fpl['building'].get('bld_id')
    rec = dict(id=pl['id'], bld_id=bid, in_buildings_json=bid in bld)
    if bid in bld and FOOT_SRC == 'roadgen WKB' and not is_lot(pl):
        ov = bld[bid][1].convex_hull.intersection(foot).area
        rec.update(overlap_m2=round(ov, 1), removed_by_roads=ov > 4.0)
    # building cut by the roads -> (a) rebuild on the cut plot, or (b) nearest surviving similar building (if_removed spec or default)
    if rec.get('removed_by_roads'):
        ir = pl['building'].get('if_removed') or {}
        old = bld[bid][1]
        if ir.get('mode') == 'rebuild_on_cut_plot':
            rest = max(polys(old.difference(foot.buffer(1.0))), key=lambda p: p.area, default=None)
            if rest is not None and rest.area >= ir.get('min_area_m2', 150):
                rest = rest.simplify(0.3)
                fpl['building'].update(bld_id='new:on_cut_plot_of_' + bid, action='NEW building on the cut plot (original minus road + 1 m)',
                                       floors=ir.get('floors', 2), area_m2=round(rest.area), footprint=[[round(x, 1), round(z, 1)] for x, z in rest.exterior.coords])
                fpl['icon_pos'] = [round(rest.centroid.x, 1), round(rest.centroid.y, 1)]; fpl['entrance']['pos'] = None
                check['replacements'][pl['id']] = dict(old=bid, new='rebuild on cut plot', area_m2=round(rest.area))
        else:
            b0 = bld[bid][0]; a0 = b0.get('area_m2', 300)
            spec = dict(near=pl['icon_pos'], radius_m=ir.get('radius_m', 120), types=ir.get('types', ['decor']),
                        min_area_m2=ir.get('min_area_m2', 0.5 * a0 if a0 > 200 else 60), max_area_m2=ir.get('max_area_m2', 2.5 * a0),
                        max_floors=ir.get('max_floors', 99), max_edge_dist=ir.get('max_edge_dist', 3.0))
            cands = run_pick(spec); check['replacements'][pl['id']] = dict(old=bid, candidates=cands[:6])
            if cands: adopt(fpl, cands[0], 'replacement: %s was cut by the roads' % bid)
        if fpl['building'].get('bld_id') != bid:
            rec.update(replaced_from=bid, bld_id=fpl['building']['bld_id'], removed_by_roads=False)
    pg = place_poly(fpl) if fpl['building'].get('bld_id') else None
    if pg is not None and is_lot(pl):          # lots: clip to the road (+0.5 m); the driveway may touch the footprint
        clipped = max(polys(pg.difference(foot.buffer(0.5))), key=lambda p: p.area, default=None)
        if clipped is not None and clipped.area < pg.area - 1:
            rec['lot_clipped_m2'] = round(pg.area - clipped.area, 1); pg = clipped.simplify(0.3)
            fpl['building']['footprint'] = [[round(x, 1), round(z, 1)] for x, z in pg.exterior.coords]; fpl['entrance']['pos'] = None
    if pg is None:
        if pl['entrance'].get('pos') and not foot.contains(Point(pl['entrance']['pos'])):
            rec['verdict'] = 'OK (no building: kiosk / free-standing)'
        else:
            rec['verdict'] = 'BLOCKER: no footprint'
        check['places'].append(rec); continue
    if bld.get(bid) and bld[bid][1].intersection(DPOLY).area < 0.5 * bld[bid][1].area:
        rec['note'] = 'building mostly outside the district polygon'
    e = edges(pg); rec['edges'] = e[:4]
    under_deck = any(dk.distance(Point(e[0]['door'])) < 12 for dk in decks) if e else False
    door = fpl['entrance'].get('pos')
    lot = is_lot(pl)
    if door is None or rec.get('removed_by_roads'):
        if e and e[0]['dist_to_road'] <= 6:
            fpl['entrance'].update(pos=e[0]['door'], heading_deg=e[0]['heading_deg'], confidence='auto: nearest road-facing edge (%s)' % FOOT_SRC)
            rec['verdict'] = 'OK (auto%s)' % (', replaced building' if rec.get('replaced_from') else '')
        else:
            rec['verdict'] = 'REVIEW: no edge within 6 m of a road'
    else:
        d0 = foot.distance(Point(door))
        if lot: rec['verdict'] = 'OK (lot driveway)' if d0 <= 6 else 'REVIEW: driveway %.1f m from road' % d0
        else: rec['verdict'] = 'OK' if 0 < d0 <= 6 else 'REVIEW: door %.1f m from road' % d0
    if e:
        rec['door_road'] = nearest_road(Point(fpl['entrance']['pos'] or e[0]['door']))
        if len(e) > 1: rec['second_edge'] = e[1]
    if under_deck: rec['warning'] = 'door within 12 m of an expressway deck line: check pillars / headroom on the PNG'
    # job office (owner rule): NPC desk 4 m inside the door, NPC 0.8 m behind it facing the door, player 1.2 m in front
    jo = fpl.get('job_office')
    if jo and jo.get('auto') and fpl['entrance'].get('pos'):
        dx, dz = fpl['entrance']['pos']; hd = fpl['entrance']['heading_deg']; nx, nz = math.sin(math.radians(hd)), math.cos(math.radians(hd))
        desk = [round(dx - 4.0 * nx, 1), round(dz - 4.0 * nz, 1)]
        jo.update(npc_desk=desk, npc_stand=[round(desk[0] - .8 * nx, 1), round(desk[1] - .8 * nz, 1)], npc_heading_deg=hd,
                  player_spot=[round(desk[0] + 1.2 * nx, 1), round(desk[1] + 1.2 * nz, 1)])
        if isinstance(fpl.get('job'), dict) and fpl['job'].get('licence_point', '').__class__ is str: fpl['job']['licence_point'] = desk
        vs = jo.get('vehicle_spawn')
        vs = vs if isinstance(vs, dict) else {}          # may be a text note (e.g. Midtown taxi)
        if vs.get('kind') == 'rack':
            tx, tz = -nz, nx; L = vs['count'] * vs['slot_m']; cx, cz = dx + vs['offset_m'] * nx, dz + vs['offset_m'] * nz
            vs.update(**{'from': [round(cx - tx * L / 2, 1), round(cz - tz * L / 2, 1)], 'to': [round(cx + tx * L / 2, 1), round(cz + tz * L / 2, 1)],
                         'vehicle_heading_deg': hd})
            g = LineString([vs['from'], vs['to']]).buffer(1.0, cap_style=2)
            rec['spawn_on_road_m2'] = round(g.intersection(foot).area, 1)   # a sidewalk rack should be inside the footprint (sidewalk)
        rec['npc_desk_inside_building'] = pg.contains(Point(desk))
    if rec.get('removed_by_roads'):
        rec['verdict'] = 'BLOCKER: building cut by the new roads and no replacement found'; fpl['status'] = rec['verdict']
    check['places'].append(rec)

# night walk pick
nw = P.get('open_areas', {}).get('night_walk')
if nw:
    peds = [(ln.length, r, ln) for (r, ln, g) in road_items if r['cls'] == 'pedestrian' and DPOLY.contains(ln.interpolate(0.5, normalized=True))]
    peds.sort(key=lambda t: -t[0])
    check['picks']['night_walk'] = [dict(road=r['id'], length_m=round(L, 1)) for (L, r, ln) in peds[:6]]
    if peds:
        L, r, ln = peds[0]
        final['open_areas']['night_walk']['chosen'] = dict(road=r['id'], length_m=round(L, 1), width_m=r.get('width'),
                                                          polyline=[[round(x, 1), round(z, 1)] for x, z in ln.coords])
    else:
        final['open_areas']['night_walk']['chosen'] = 'NONE: no pedestrian road in the district - pick a local street to close to traffic'

# former offices -> gardens
og = []
for bid, (b, pg) in bld.items():
    if b.get('district') != D or b.get('restored_from') != 'office_removed' or bid in used_ids: continue
    og.append(dict(bld_id=bid, source=b.get('source'), area_m2=b.get('area_m2'), floors=b.get('floors'), height_m=b.get('height_m'),
                   frontage=b.get('frontage'), centroid=[round(pg.centroid.x, 1), round(pg.centroid.y, 1)],
                   garden_kind='plaza garden (paved + trees)' if b.get('frontage') in ('boulevard', 'avenue') and b.get('area_m2', 0) < 2500 else 'garden (lawn + trees)'))
og.sort(key=lambda x: -x['area_m2'])
n_dist = sum(1 for (b, pg) in bld.values() if b.get('district') == D)
json.dump(dict(district=D, rule='owner: former offices become gardens (unless reused as a functional place)', count=len(og),
               area_m2=round(sum(o['area_m2'] for o in og)), district_buildings_total=n_dist, gardens=og),
          open(os.path.join(OUT, '%s_office_gardens.json' % D), 'w'), ensure_ascii=False, indent=1)
check['office_gardens'] = dict(count=len(og), area_m2=round(sum(o['area_m2'] for o in og)), of_district_buildings=n_dist)
json.dump(check, open(os.path.join(OUT, '%s_places_check%s.json' % (D, SUF)), 'w'), ensure_ascii=False, indent=1)
final['meta']['final_note'] = 'generated by district_plans.py (%s): entrances and picks resolved; builders use THIS file' % FOOT_SRC
json.dump(final, open(os.path.join(OUT, '%s_places_final%s.json' % (D, SUF)), 'w'), ensure_ascii=False, indent=1)

# ---------------- overview PNG
def font(sz):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
F10, F12, F18 = font(10), font(12), font(18)
k = min(1.0, 1400.0 / (Z1 - Z0)); W, H = int((X1 - X0) * k), int((Z1 - Z0) * k)
img = Image.new('RGB', (W, H), (238, 236, 230)); d = ImageDraw.Draw(img)
pan = Image.new('RGB', (340, H), (28, 29, 32)); dp = ImageDraw.Draw(pan)
T = lambda x, z: ((x - X0) * k, (z - Z0) * k)
def fillp(g, fill, outline=None, hole=(238, 236, 230)):
    for p in polys(g):
        d.polygon([T(*c) for c in p.exterior.coords], fill=fill, outline=outline)
        if hole is not None:
            for i in p.interiors: d.polygon([T(*c) for c in i.coords], fill=hole)
for x in range(int(math.ceil(X0 / 100) * 100), int(X1), 100):
    d.line([T(x, Z0), T(x, Z1)], fill=(215, 212, 205)); d.text((T(x, Z0)[0] + 2, 2), str(x), fill=(120, 120, 120), font=F10)
for z in range(int(math.ceil(Z0 / 100) * 100), int(Z1), 100):
    d.line([T(X0, z), T(X1, z)], fill=(215, 212, 205)); d.text((2, T(X0, z)[1] + 2), str(z), fill=(120, 120, 120), font=F10)
fillp(foot.intersection(box(X0, Z0, X1, Z1)), (120, 123, 128))
for a in B.get('areas', []):
    if a.get('district') == D and a.get('poly'): fillp(Polygon(a['poly']), (170, 200, 140), None, None)
ogids = {o['bld_id'] for o in og}
for bid, (b, pg) in bld.items():
    fillp(pg, (150, 200, 120) if bid in ogids else (200, 196, 188), (150, 146, 138), None)
for dk in decks: d.line([T(*c) for c in dk.coords], fill=(217, 174, 79), width=3)
d.line([T(*c) for c in DPOLY.exterior.coords], fill=(220, 150, 60), width=2)
CAT = {'المتاجر': (0, 160, 150), 'المال': (60, 170, 70), 'السيارات': (240, 140, 30), 'الترفيه': (230, 90, 170), 'الخدمات': (130, 100, 200),
       'الفصائل': (220, 60, 60), 'الوظائف الرئيسية': (40, 150, 230), 'وظائف أخرى': (60, 170, 90)}
nwc = final.get('open_areas', {}).get('night_walk', {}).get('chosen')
if isinstance(nwc, dict): d.line([T(*c) for c in nwc['polyline']], fill=(255, 200, 40), width=5)
for pl in final['places']:
    col = CAT.get(pl['legend_cat'], (100, 100, 100))
    if str(pl.get('status', '')).startswith(('BLOCKER',)): col = (255, 0, 0)
    pg = place_poly(pl) if pl['building'].get('bld_id') else None
    if pg is not None: fillp(pg, tuple(int(v * .45 + 255 * .55) for v in col), col, None)
    ip = pl['icon_pos'] if isinstance(pl['icon_pos'], list) else None
    if ip:
        x, y = T(*ip); d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=col, outline=(255, 255, 255))
        d.text((x + 8, y - 7), pl['name_en'][:30], fill=(20, 20, 20), font=F10)
    e = pl['entrance'].get('pos')
    if e:
        x, y = T(*e); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(230, 0, 0))
        a = math.radians(pl['entrance'].get('heading_deg') or 0); d.line([x, y, x + 14 * math.sin(a), y + 14 * math.cos(a)], fill=(230, 0, 0), width=2)
    jo = pl.get('job_office') or {}
    if isinstance(jo.get('npc_desk'), list):
        x, y = T(*jo['npc_desk']); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(0, 90, 255))
    vs = jo.get('vehicle_spawn')
    vs = vs if isinstance(vs, dict) else {}
    if isinstance(vs.get('from'), list): d.line([T(*vs['from']), T(*vs['to'])], fill=(0, 90, 255), width=4)
d.rectangle([20, H - 30, 20 + 100 * k, H - 24], fill=(20, 20, 20)); d.text((20, H - 46), '100 m', fill=(20, 20, 20), font=F12)
py = 12
def t(s, f=F12, c=(210, 210, 210)):
    global py; dp.text((12, py), s, fill=c, font=f); py += (f.size if hasattr(f, 'size') else 12) + 5
t('%s places - overview' % D.capitalize(), F18, (255, 255, 255)); t('roads: ' + FOOT_SRC, F10); t('1 px = %.2f m, north up' % (1 / k), F10)
t('orange line = district boundary; gold = expressway decks', F10); t('green buildings = former offices -> gardens (%d)' % len(og), F10)
t('yellow = Night Walk (pick)', F10); py += 6
for pl, rec in zip(final['places'], check['places']):
    t('%-20s %-8s %s' % (pl['id'][3:][:20], str(pl['building'].get('bld_id'))[:8], rec.get('verdict', '')[:22]), F10,
      (255, 120, 120) if not rec.get('verdict', '').startswith('OK') else (210, 210, 210))
out = Image.new('RGB', (W + 340, H)); out.paste(img, (0, 0)); out.paste(pan, (W, 0))
out.save(os.path.join(OUT, 'plan_%s_overview%s.png' % (D, SUF)))
print('wrote plan_%s_overview.png; places' % D, len(final['places']), '| review/blocker:',
      [r['id'] for r in check['places'] if not r.get('verdict', '').startswith('OK')], '| office gardens', len(og))
