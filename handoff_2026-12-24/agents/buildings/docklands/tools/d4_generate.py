# D4: generate every planned Docklands building (except the factory: d4b_factory.py) -> cache/gen/<id>.pkl {geo, col, info}
# usage: d4_generate.py [ids...]
import sys, os, json, pickle, math, collections, numpy as np, shapely
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools')
from dok_kit import *
from terrain import Terrain
from shapely.geometry import Polygon, Point, LineString
from shapely.strtree import STRtree
D = '/home/claude/agents/buildings/docklands/'
PLAN = json.load(open(D + 'cache/plan.json'))['buildings']; SITE = pickle.load(open(D + 'cache/site.pkl', 'rb')); LAND = pickle.load(open(D + 'cache/land.pkl', 'rb'))
TER = Terrain(); ROAD = SITE['road']; DECK = SITE['deck']
NOGO = unary_union([ROAD, DECK]); shapely.prepare(NOGO)
S.NOGO = unary_union([S.NOGO, DECK]); shapely.prepare(S.NOGO)            # s3 projections (balconies, canopies ...) also stay off the decks
ALLP = {x['id']: Polygon(x['footprint']) for x in PLAN}
os.makedirs(D + 'cache/gen', exist_ok=True)
rnd = S.rnd
def street_dist(F, name, maxd=40):
    a, b, n, L = F.side(name); m = (a + b) / 2
    for k in np.arange(1.0, maxd, 1.0):
        p = Point(*(m + n * k))
        if ROAD.contains(p): return k
        if any(ALLP[o].contains(p) for o in ALLP): return k + 100       # another building first: not a street side
    return maxd + 50
def finish(mb, ctx, info, bid):
    geo = {m: tuple(np.array(x, np.float32) for x in mb.d[m]) for m in S.MATS}
    info.update(tris=mb.n, blocked=ctx.blocked)
    pickle.dump(dict(geo=geo, col=ctx.col, info=info), open(D + f'cache/gen/{bid}.pkl', 'wb'))
    print(bid, info.get('kind'), 'tris', mb.n, 'boxes', len(ctx.col), flush=True)
# ---------------------------------------------------------------- industrial shed
def shed(x, kind):
    bid = x['id']; F = Frame(x['footprint']); mb = S.MB(); ctx = Ctx(bid, NOGO)
    grade = x['y_max']; y0 = x['y_min'] - 0.5
    dock_high = kind in ('warehouse', 'produce_depot') and F.Lu > 25
    floor = grade + (1.2 if dock_high else 0.15)
    eave = floor + x.get('eave', 9.0) - (1.2 if dock_high else 0.0)
    clad = ['clad0', 'clad1', 'clad2', 'clad3'][int(rnd(bid, 'clad') * 4)] if kind != 'produce_depot' else 'clad2'
    sides = ['v0', 'u1', 'v1', 'u0']; dist = {s_: street_dist(F, s_) for s_ in sides}
    front = min(('v0', 'v1'), key=lambda s_: dist[s_]); back = 'v1' if front == 'v0' else 'v0'
    dock_side = front if kind == 'port_shed' or dist[front] < 20 else back     # docks on the street/quay side
    if kind == 'port_shed':     # quay side = side closest to the canal
        dc = {s_: Point(*((F.side(s_)[0] + F.side(s_)[1]) / 2)).distance(LAND['canal']) for s_ in ('v0', 'v1')}; dock_side = min(dc, key=dc.get)
    tp = math.tan(math.radians(6.0)); yr = eave + F.Lv / 2 * tp
    plinth_top = floor + 0.9
    info = dict(kind=kind, clad=CLAD_NAMES[clad], eave=round(eave - grade, 1), dock_high=dock_high, docks=0, doors=0)
    for s_ in sides:
        a, b, n, L = F.side(s_); long_ = s_ in ('v0', 'v1'); ops = []
        if long_ and s_ == dock_side:
            if kind == 'port_shed':
                nd = max(1, int((L - 8) // 14))
                for k in range(nd): uc = 4 + (k + 0.5) * (L - 8) / nd; ops.append(('roller', uc - 2.5, uc + 2.5, floor, floor + 5.0))
            elif dock_high:
                nd = min(8, max(1, int((L - 10) // 5.5))); span = nd * 5.0; st = (L - span) / 2
                for k in range(nd): uc = st + (k + 0.5) * 5.0; ops.append(('dock', uc - 2.0, uc + 2.0, floor - 0.1, floor + 2.9))
            else:
                nd = max(1, min(3, int(L // 12)))
                for k in range(nd): uc = (k + 0.5) * L / nd; ops.append(('roller', uc - 2.0, uc + 2.0, floor, floor + 4.5))
        if long_ and s_ != dock_side and L > 15:
            ops.append(('steel', L - 4.0, L - 2.0, grade + 0.15 if not dock_high else floor, (grade + 0.15 if not dock_high else floor) + 3.0))
            if L > 24 and kind != 'workshop':      # office corner: two rows of ribbon windows next to the staff door
                wl = min(16.0, L * 0.3); fl0 = grade + 0.15
                for yy in (fl0 + 1.0, fl0 + 4.2):
                    if yy + 1.3 < eave - 1.8: ops.append(('win', L - 5.0 - wl, L - 5.0, yy, yy + 1.3))
        if not long_:
            ops.append(('steel', 1.5, 3.5, grade + 0.15, grade + 3.15))
            if L > 14: ops.append(('louvre', L / 2 - 1.0, L / 2 + 1.0, eave - 3.6, eave - 0.6))
        bands = [(y0, plinth_top, 'MID_Wall', uv_wall('concrete', y0)), (plinth_top, eave, 'DOK_Industrial', uv_dok(clad, plinth_top, max(1.0, eave - plinth_top)))]
        if long_ and L > 20:
            bands = [(y0, plinth_top, 'MID_Wall', uv_wall('concrete', y0)), (plinth_top, eave - 1.6, 'DOK_Industrial', uv_dok(clad, plinth_top, max(1.0, eave - 1.6 - plinth_top))),
                     (eave - 1.6, eave - 0.5, 'DOK_Industrial', uv_dok('poly', eave - 1.6, 1.1)), (eave - 0.5, eave, 'DOK_Industrial', uv_dok(clad, eave - 0.5, 0.5))]
        fc, U = wall(mb, a, b, n, bands, [o[1:] for o in ops], gable=None if long_ else (eave, yr))
        for typ, u0, u1, oy0, oy1 in ops:
            uc = (U(u0) + U(u1)) / 2
            if typ == 'win':
                row, hp = G['ribbon']; nm = max(1, round((u1 - u0) / 1.6)) * 1.6; sh = int(rnd(bid, f'w{oy0:.1f}') * 10) * 1.6
                recess(mb, fc, U, (u0, u1, oy0, oy1), 0.1, [uv_strip(row, hp, sh, 0), uv_strip(row, hp, sh + nm, 0), uv_strip(row, hp, sh + nm, 1), uv_strip(row, hp, sh, 1)], back_mat='MID_Glazing'); continue
            cell = {'dock': 'dock', 'roller': 'roller', 'steel': 'steel', 'louvre': 'louvre'}[typ]
            recess(mb, fc, U, (u0, u1, oy0, oy1), 0.12 if typ != 'louvre' else 0.05, door_cell_uv(cell)); info['doors'] += 1
            if typ == 'steel':                                 # small canopy over staff doors
                q = Polygon([tuple(P3(fc, uc - 1.4, 0, 0)[[0, 2]]), tuple(P3(fc, uc + 1.4, 0, 0)[[0, 2]]), tuple(P3(fc, uc + 1.4, 0, 1.2)[[0, 2]]), tuple(P3(fc, uc - 1.4, 0, 1.2)[[0, 2]])])
                if ctx.clear(q): S.hbox_facet(mb, fc, uc - 1.4, uc + 1.4, oy1 + 0.25, oy1 + 0.4, 0, 1.2, 'MID_Glazing', 'alu')
            if typ == 'dock':
                info['docks'] += 1
                for du in (-1.45, 1.45):                       # rubber bumpers
                    p = P3(fc, uc + du, oy0 - 0.45, 0.06)
                    if ctx.clear(box_poly(p[0], p[2], 0.35, 0.25, yaw_of(np.array([fc['t'][0], fc['t'][2]])))): obox(mb, p[0], p[2], oy0 - 0.75, 0.25, 0.45, 0.12, yaw_of(np.array([fc['t'][0], fc['t'][2]])), 'rubber')
            if typ == 'dock' or (typ == 'roller' and kind != 'port_shed'):
                cy = oy1 + 0.35; dep = 2.2                        # canopy over each door (cantilever)
                q = Polygon([tuple(P3(fc, uc - 2.4, cy, 0)[[0, 2]]), tuple(P3(fc, uc + 2.4, cy, 0)[[0, 2]]), tuple(P3(fc, uc + 2.4, cy, dep)[[0, 2]]), tuple(P3(fc, uc - 2.4, cy, dep)[[0, 2]])])
                if ctx.clear(q): S.hbox_facet(mb, fc, uc - 2.4, uc + 2.4, cy, cy + 0.25, 0, dep, 'MID_Glazing', 'alu')
        # downpipes on long sides
        if long_:
            for k in range(1, int(L // 12) + 1):
                uu = U(min(L - 0.5, k * 12.0)); p = P3(fc, uu, 0, 0.12)
                if ctx.clear(box_poly(p[0], p[2], 0.14, 0.14, 0)) and not any(min(U(o[1]), U(o[2])) - 0.4 < uu < max(U(o[1]), U(o[2])) + 0.4 for o in ops):
                    obox(mb, p[0], p[2], y0 + 0.4, 0.12, eave - y0 - 0.6, 0.12, yaw_of(np.array([fc['t'][0], fc['t'][2]])), 'galv')
    for (uu, vv) in ((0, 0), (F.Lu, 0), (F.Lu, F.Lv), (0, F.Lv)):      # corner flashings
        p = F.W(uu, vv); obox(mb, p[0], p[1], plinth_top, 0.16, eave - plinth_top, 0.16, yaw_of(F.eu), 'galv')
    duo_roof(mb, F, eave, ctx=None)
    ctx.col.append(dict(c=[*F.W(F.Lu / 2, F.Lv / 2)[:1], (y0 + yr) / 2, F.W(F.Lu / 2, F.Lv / 2)[1]], size=[F.Lu, yr - y0, F.Lv], yaw=yaw_of(F.eu)))
    # port apron: container stacks on the quay side, inside the block land and clear of roads
    if kind == 'port_shed':
        a, b, n, L = F.side(dock_side); land = LAND['land'].get(x['block'])
        yawc = yaw_of(F.eu); k = 0
        for uc in np.arange(8.0, L - 8.0, 13.5):
            for row in (12.0, 15.0):
                p = a + (b - a) / L * uc + n * row; poly = box_poly(p[0], p[1], 12.3, 2.5, yawc)
                if land is None or not land.buffer(-0.5).contains(poly) or not ctx.clear(poly.buffer(0.5)): continue
                hy = TER.h(p[0], p[1]); hy = grade if np.isnan(hy) else hy
                nst = 1 + int(rnd(bid, f'ct{uc}{row}') * 3)
                for lvl in range(nst):
                    ck = ['clad3', 'clad1', 'clad0', 'clad3'][int(rnd(bid, f'cc{uc}{row}{lvl}') * 4)]
                    obox(mb, p[0], p[1], hy - 0.05 + lvl * 2.6, 12.19, 2.59, 2.44, yawc, side_uv=lambda L_, H_, ck=ck: [uvk(ck, 0, 0.0), uvk(ck, L_, 0.0), uvk(ck, L_, 0.65), uvk(ck, 0, 0.65)], top_uv=sw_top('galv'))
                ctx.col.append(dict(c=[p[0], hy - 0.05 + nst * 1.3, p[1]], size=[12.19, nst * 2.6, 2.44], yaw=yawc)); k += 1
        info['containers'] = k
    finish(mb, ctx, info, bid)
# ---------------------------------------------------------------- s3 buildings on extruded shells (offices, residential, villa, showroom, car park)
_orig_style = S.choose_style
FORCE = {}
def style_dk(e, h, area, bid):
    sty = _orig_style(e, h, area, bid); f = FORCE.get(bid)
    if f: sty.update(f)
    return sty
S.choose_style = style_dk
def shell(F, base, top):
    c = [v3(F.W(0, 0), 0), v3(F.W(F.Lu, 0), 0), v3(F.W(F.Lu, F.Lv), 0), v3(F.W(0, F.Lv), 0)]; T = []
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        T += [[a + Y * base, b + Y * base, b + Y * top], [a + Y * base, b + Y * top, a + Y * top]]
    r = [p + Y * top for p in c]; T += [[r[0], r[1], r[2]], [r[0], r[2], r[3]]]
    T = np.array(T)
    for t in T[-2:]:      # roof faces up
        if np.cross(t[1] - t[0], t[2] - t[0])[1] < 0: t[[1, 2]] = t[[2, 1]]
    return T
NB = [dict(id=x['id'], height_m=30.0, footprint=x['footprint'], type='decor') for x in PLAN]
CTX3 = dict(nb_list=NB, nb_polys=[Polygon(x['footprint']) for x in NB], nb_tree=STRtree([Polygon(x['footprint']) for x in NB]))
def s3_building(x, kind):
    bid = x['id']; F = Frame(x['footprint']); base = x['y_min'] - 0.1
    if kind == 'residential':
        fl = int(x.get('floors', 3)); sty = dict(style='resi', g=3.5, f=3.05, wall=['tile', 'plaster', 'concrete'][int(rnd(bid, 'dkw') * 3)]); h = 3.5 + (fl - 1) * 3.05 + 0.35; typ = 'lowrise'
    elif kind == 'villa':
        sty = dict(style='resi', g=3.5, f=3.05, wall='plaster'); h = 3.5 + 3.05 + 0.35; typ = 'lowrise'
    elif kind == 'office':
        st = ['ribbon', 'ribbon', 'grid', 'punched'][int(rnd(bid, 'dks') * 4)]; f_ = {'ribbon': 3.7, 'grid': 3.8, 'punched': 3.6}[st]; fl = int(x.get('floors', 3))
        sty = dict(style=st, g=4.5, f=f_, wall=['concrete', 'concrete', 'tile', 'stone'][int(rnd(bid, 'dkw') * 4)] if st != 'grid' else 'concrete'); h = 4.5 + (fl - 1) * f_ + 0.35; typ = 'decor'
    elif kind == 'showroom':
        sty = dict(style='curtain', g=5.0, f=4.0, wall='stone', curtain='curtain1'); h = 5.0 + 4.0 + 0.4; typ = 'car_dealer'
    else:   # carpark: open decks
        sty = dict(style='garage', g=4.5, f=3.0, wall='concrete'); h = 4.5 + 3.0 + 0.6; typ = 'parking_garage'
    FORCE[bid] = sty
    tri = shell(F, base, x['y_max'] + h)
    e = dict(id=bid, type=typ, footprint=x['footprint'], area_m2=F.Lu * F.Lv, height_m=h)
    B = dict(entry=e, tri=tri, parts=[np.arange(len(tri))], src='docklands:' + bid)
    mb, info = S.build(bid, B, CTX3, 0)
    # s3 MB has the Midtown 3 materials only if MATS was read at class creation: re-wrap into our 4-material dict
    info = dict(kind=kind, style=info['style'], wall=info['wall'], floors=round((h - 0.35) / 3.2), shops=info['shops'], windows=info['windows'], balconies=info['balconies'], blocked_s3=info.get('blocked', 0))
    ctx = Ctx(bid, NOGO); top = float(tri[:, :, 1].max())
    ctx.col.append(dict(c=[*F.W(F.Lu / 2, F.Lv / 2)[:1], (base - 1.0 + top) / 2, F.W(F.Lu / 2, F.Lv / 2)[1]], size=[F.Lu - 0.1, top - base + 1.0, F.Lv - 0.1], yaw=yaw_of(F.eu)))
    finish(mb, ctx, info, bid)
# ---------------------------------------------------------------- fuel station: canopy, pump islands, kiosk shop
def fuel(x):
    bid = x['id']; F = Frame(x['footprint']); mb = S.MB(); ctx = Ctx(bid, NOGO); g = x['y_max'] + 0.15; yaw = yaw_of(F.eu)
    cu, cv = F.Lu * 0.45, F.Lv / 2; cw, cd = min(26.0, F.Lu * 0.7), min(16.0, F.Lv * 0.8)
    c = F.W(cu, cv); ch = 5.4
    obox(mb, c[0], c[1], g - 0.4, cw + 0.4, 0.4, cd + 0.4, yaw, 'galv')                                              # forecourt slab edge
    obox(mb, c[0], c[1], g + ch, cw, 0.9, cd, yaw, 'white', top_key='seam', bottom=True, col=True, ctx=ctx)            # canopy (plain fascia, no brand)
    for i in (-1, 1):
        for j in (-1, 1):
            p = F.W(cu + i * (cw / 2 - 3.5), cv + j * (cd / 2 - 3.0)); obox(mb, p[0], p[1], g, 0.45, ch, 0.45, yaw, 'white', col=True, ctx=ctx)
    for j in (-1, 1):                                                                                                  # 2 islands x 2 dispensers
        p = F.W(cu, cv + j * 3.0); obox(mb, p[0], p[1], g, cw - 8, 0.2, 1.2, yaw, 'galv', col=True, ctx=ctx)
        for i in (-1, 1):
            q = F.W(cu + i * (cw / 4), cv + j * 3.0)
            obox(mb, q[0], q[1], g + 0.2, 0.9, 1.9, 0.5, yaw, 'white', top_key='galv', col=True, ctx=ctx)
            obox(mb, q[0], q[1], g + 1.0, 0.95, 0.6, 0.52, yaw, 'rubber')
    # kiosk shop: shopfront (convenience cell) on the canopy side, sandwich panels elsewhere, flat roof
    ku = F.Lu * 0.45 + cw / 2 + 2.0; kw = min(F.Lu - ku - 0.5, 14.0)
    if kw > 6:
        kd = min(10.0, F.Lv - 2); kc = F.W(ku + kw / 2, F.Lv / 2); KF = Frame([tuple(F.W(ku, F.Lv / 2 - kd / 2)), tuple(F.W(ku + kw, F.Lv / 2 - kd / 2)), tuple(F.W(ku + kw, F.Lv / 2 + kd / 2)), tuple(F.W(ku, F.Lv / 2 + kd / 2))])
        top = g + 4.2
        for s_ in ('v0', 'u1', 'v1', 'u0'):
            a, b, n, L = KF.side(s_); front = np.dot(n, -F.eu) > 0.7
            ops = [(0.6, L - 0.6, g + 0.1, g + 3.0)] if front else []
            fc, U = wall(mb, a, b, n, [(x['y_min'] - 0.3, g + 0.4, 'MID_Wall', uv_wall('concrete', x['y_min'] - 0.3)), (g + 0.4, top, 'DOK_Industrial', uv_dok('sandwich', g + 0.4, 4.0))] if not front else
                         [(x['y_min'] - 0.3, top, 'DOK_Industrial', uv_dok('sandwich', g, 4.0))], ops)
            if front:
                key, su = 'shopA', 4.0; row, hp = G[key]
                recess(mb, fc, U, ops[0], 0.2, [uv_strip(row, hp, su + 0.02, 0), uv_strip(row, hp, su + 3.98, 0), uv_strip(row, hp, su + 3.98, 0.97), uv_strip(row, hp, su + 0.02, 0.97)], back_mat='MID_Glazing')
        flat_roof(mb, KF, top)
        ctx.col.append(dict(c=[kc[0], (x['y_min'] + top) / 2, kc[1]], size=[kw, top - x['y_min'] + 0.5, kd], yaw=yaw))
    finish(mb, ctx, dict(kind='fuel'), bid)
# ---------------------------------------------------------------- ore bays: concrete bunker bays with aggregate heaps (roof texture = gravel)
def ore_bays(x):
    bid = x['id']; F = Frame(x['footprint']); mb = S.MB(); ctx = Ctx(bid, NOGO); yaw = yaw_of(F.eu)
    nb = max(2, int(F.Lu // 14)); bw = F.Lu / nb; hw = 4.0; th = 0.6
    for k in range(nb + 1):                      # dividing walls (along v)
        u = min(F.Lu - th / 2, max(th / 2, k * bw)); c = F.W(u, F.Lv / 2); hy = np.nanmin(TER.hs([tuple(F.W(u, 0)), tuple(F.W(u, F.Lv))]))
        obox(mb, c[0], c[1], hy - 0.4, th, hw + 0.4, F.Lv, yaw, mat='MID_Wall', side_uv=lambda L, H: [uv_strip(WALL['concrete'], WALL_H, 0, 0), uv_strip(WALL['concrete'], WALL_H, L, 0), uv_strip(WALL['concrete'], WALL_H, L, H / 4), uv_strip(WALL['concrete'], WALL_H, 0, H / 4)],
             top_uv=lambda sx, sz: [uv_strip(WALL['concrete'], WALL_H, 0, 0), uv_strip(WALL['concrete'], WALL_H, sx, 0), uv_strip(WALL['concrete'], WALL_H, sx, 0.1), uv_strip(WALL['concrete'], WALL_H, 0, 0.1)], col=True, ctx=ctx)
    c = F.W(F.Lu / 2, F.Lv - th / 2); hy = np.nanmin(TER.hs([tuple(F.W(0, F.Lv)), tuple(F.W(F.Lu, F.Lv))]))
    obox(mb, c[0], c[1], hy - 0.4, F.Lu, hw + 0.4, th, yaw, mat='MID_Wall', side_uv=lambda L, H: [uv_strip(WALL['concrete'], WALL_H, 0, 0), uv_strip(WALL['concrete'], WALL_H, L, 0), uv_strip(WALL['concrete'], WALL_H, L, H / 4), uv_strip(WALL['concrete'], WALL_H, 0, H / 4)], col=True, ctx=ctx)
    for k in range(nb):                          # heaps: 8-sided low cones, gravel texture
        uc = (k + 0.5) * bw; vc = F.Lv * 0.6; r = min(bw / 2 - 1.0, F.Lv * 0.45); hh = min(3.6, r * 0.6) * (0.7 + 0.3 * rnd(bid, f'h{k}'))
        cc = F.W(uc, vc); hy = TER.h(*cc); hy = x['y_min'] if np.isnan(hy) else hy
        ring = [np.array([cc[0] + r * math.cos(a), hy - 0.2, cc[1] + r * 0.8 * math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
        apex = np.array([cc[0], hy + hh, cc[1]])
        for i in range(10):
            a_, b_ = ring[i], ring[(i + 1) % 10]; nrm = np.cross(b_ - a_, apex - a_); nrm = nrm if nrm[1] > 0 else -nrm
            mb.tri('MID_Roof', [a_, b_, apex], [(p[0] / 2.1, p[2] / 2.1) for p in (a_, b_, apex)], nrm / np.linalg.norm(nrm))
    finish(mb, ctx, dict(kind='ore_bays', bays=nb), bid)
# ---------------------------------------------------------------- sawmill: open-sided saw shed (columns, roof, back wall) + log and timber stacks in the yard
def sawmill(x):
    bid = x['id']; F0 = Frame(x['footprint']); mb = S.MB(); ctx = Ctx(bid, NOGO); yaw = yaw_of(F0.eu); g = x['y_max'] + 0.15
    # shed over the front 45 % of the lot, log yard behind
    sv = F0.Lv * 0.5; F = Frame([tuple(F0.W(0, 0)), tuple(F0.W(F0.Lu, 0)), tuple(F0.W(F0.Lu, sv)), tuple(F0.W(0, sv))]); eave = g + 7.5
    a, b, n, L = F.side('v1'); wall(mb, a, b, n, [(x['y_min'] - 0.5, g + 1.0, 'MID_Wall', uv_wall('concrete', x['y_min'] - 0.5)), (g + 1.0, eave, 'DOK_Industrial', uv_dok('clad1', g + 1.0, 6.5))])
    a, b, n, L = F.side('v1'); wall(mb, b, a, -n, [(g, eave, 'DOK_Industrial', uv_dok('clad1', g, 6.5))])   # inside face of the back wall
    for u in np.arange(0, F.Lu + 0.1, F.Lu / max(1, round(F.Lu / 8))):
        for v in (0.3, F.Lv - 0.3):
            p = F.W(min(max(u, 0.3), F.Lu - 0.3), v); obox(mb, p[0], p[1], g - 0.3, 0.35, eave - g + 0.3, 0.35, yaw, 'blue', col=True, ctx=ctx)
    duo_roof(mb, F, eave, ctx=ctx, rooflights=False)
    # saw line inside: long table + saw housing
    p = F.W(F.Lu / 2, F.Lv * 0.45); obox(mb, p[0], p[1], g, F.Lu * 0.6, 0.9, 1.6, yaw, 'galv', col=True, ctx=ctx)
    p = F.W(F.Lu * 0.45, F.Lv * 0.45); obox(mb, p[0], p[1], g, 3.0, 2.6, 2.6, yaw, 'green', col=True, ctx=ctx)
    # log stacks (8-sided cylinders along u) and timber packs in the yard
    nlog = 0
    for row in range(3):
        for k in range(4):
            uc = F0.Lu * (0.15 + 0.23 * k); vc = sv + 6 + row * 7.5
            if vc + 3 > F0.Lv - 2: continue
            c = F0.W(uc, vc); hy = TER.h(*c); hy = g if np.isnan(hy) else hy
            if (k + row) % 3 == 2:                                                         # timber pack
                obox(mb, c[0], c[1], hy, 6.0, 1.3, 1.2, yaw, side_uv=lambda L, H: prop_uv('timber'), top_uv=lambda sx, sz: prop_uv('timber'), col=True, ctx=ctx); continue
            for lv, cnt in ((0, 4), (1, 3), (2, 2)):
                for j in range(cnt):
                    off = (j - (cnt - 1) / 2) * 0.62; cc2 = F0.W(uc, vc + off); yb = hy + 0.31 + lv * 0.54
                    ring = []
                    for a_ in np.linspace(0, 2 * math.pi, 9)[:-1]:
                        w_ = F0.ev * math.cos(a_) * 0.31; ring.append((np.array([w_[0], math.sin(a_) * 0.31, w_[1]])))
                    e0 = v3(cc2 - F0.eu * 3.0, yb); e1 = v3(cc2 + F0.eu * 3.0, yb)
                    for i in range(8):
                        r0, r1 = ring[i], ring[(i + 1) % 8]; nrm = (r0 + r1) / 2; nrm /= np.linalg.norm(nrm)
                        mb.quad('DOK_Industrial', [e0 + r0, e0 + r1, e1 + r1, e1 + r0], prop_uv('timber'), nrm)
                    for e_, sgn in ((e0, -1), (e1, 1)):
                        lu = prop_uv('logend'); cu_ = ((lu[0][0] + lu[1][0]) / 2, (lu[0][1] + lu[2][1]) / 2)
                        for i in range(8):
                            r0, r1 = ring[i], ring[(i + 1) % 8]
                            mb.tri('DOK_Industrial', [e_, e_ + r0, e_ + r1], [cu_, (cu_[0] + 0.5 * (lu[1][0] - lu[0][0]) * math.cos(i * math.pi / 4), cu_[1] + 0.5 * (lu[2][1] - lu[0][1]) * math.sin(i * math.pi / 4)),
                                                                              (cu_[0] + 0.5 * (lu[1][0] - lu[0][0]) * math.cos((i + 1) * math.pi / 4), cu_[1] + 0.5 * (lu[2][1] - lu[0][1]) * math.sin((i + 1) * math.pi / 4))], np.array([F0.eu[0], 0, F0.eu[1]]) * sgn)
                    nlog += 1
            ctx.col.append(dict(c=[c[0], hy + 0.9, c[1]], size=[6.0, 1.8, 2.6], yaw=yaw))
    finish(mb, ctx, dict(kind='sawmill', logs=nlog), bid)
if __name__ == '__main__':
    only = set(sys.argv[1:])
    for x in PLAN:
        if only and x['id'] not in only: continue
        k = x['kind']
        if k == 'factory': continue
        if k in ('warehouse', 'port_shed', 'workshop', 'yard_shed', 'produce_depot'): shed(x, k)
        elif k in ('office', 'residential', 'villa', 'showroom', 'carpark'): s3_building(x, k)
        elif k == 'fuel': fuel(x)
        elif k == 'ore_bays': ore_bays(x)
        elif k == 'sawmill': sawmill(x)
        else: print('SKIP', x['id'], k)
