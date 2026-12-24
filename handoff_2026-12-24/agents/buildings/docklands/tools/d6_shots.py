# preview cameras for Docklands (road points near targets; factory shots from the interaction points)
import sys, json, pickle, numpy as np, shapely
sys.path.insert(0, '/home/claude/agents/buildings/docklands/tools'); from terrain import Terrain
D = '/home/claude/agents/buildings/docklands/'; T = Terrain(); S = pickle.load(open(D + 'cache/site.pkl', 'rb')); ROAD = S['road'].buffer(-2.0); DECK = S['deck'].buffer(3)
PL = {x['id']: x for x in json.load(open(D + 'cache/plan.json'))['buildings']}
def cen(bid): c = np.mean(PL[bid]['footprint'], 0); return np.array([c[0], PL[bid]['y_max'], c[1]])
def street(name, tgt, dmin, dmax, look=6.0, lens=22, prefer=None):
    best = None
    for ang in np.linspace(0, 2 * np.pi, 72, endpoint=False):
        for d in np.arange(dmin, dmax, 2.0):
            x, z = tgt[0] + d * np.cos(ang), tgt[2] + d * np.sin(ang)
            if ROAD.contains(shapely.Point(x, z)) and not DECK.contains(shapely.Point(x, z)):
                sc = abs(d - (dmin + dmax) / 2) + (0 if prefer is None else 20 * (1 - np.dot([np.cos(ang), np.sin(ang)], prefer)))
                if best is None or sc < best[0]: best = (sc, x, z)
                break
    _, x, z = best; y = T.h(x, z) + 1.8
    return dict(name=name, pos=[float(x), float(y), float(z)], target=[float(tgt[0]), float(tgt[1] + look), float(tgt[2])], lens=lens)
kinds = {}
for b, x in PL.items(): kinds.setdefault(x['kind'], []).append(b)
IP = json.load(open(D + 'out/factory_interaction_points.json'))
a = np.array(IP['meta']['hall_extent']['corner_a']); bb = np.array(IP['meta']['hall_extent']['corner_b']); e = np.array(IP['entrance']['door_center']); o = np.array(IP['entrance']['outside']); f = IP['meta']['floor_y']
d = o - e; d[1] = 0; d /= np.linalg.norm(d)
fr = e + d * 28; fr[1] = T.h(fr[0], fr[2]) + 1.8; fr = fr + np.cross([0, 1, 0], d) * 10
ins = a + (bb - a) * np.array([0.06, 0, 0.62]); ins[1] = f + 1.8; tgt = a + (bb - a) * np.array([0.85, 0, 0.2]); tgt[1] = f + 1.6
ins2 = a + (bb - a) * np.array([0.9, 0, 0.85]); ins2[1] = f + 1.8; tgt2 = a + (bb - a) * np.array([0.25, 0, 0.3]); tgt2[1] = f + 1.4
yard = np.array(IP['yard_gate']['center']) - d * 16; yard[1] = T.h(yard[0], yard[2]) + 1.8
lights = [[float((a + (bb - a) * np.array([fu, 0, fv]))[0]), f + 7.0, float((a + (bb - a) * np.array([fu, 0, fv]))[2]), 900, 8] for fu in (0.2, 0.5, 0.8) for fv in (0.3, 0.75)]
res_n = min(kinds['residential'], key=lambda b: cen(b)[2]); port = kinds['port_shed'][0]; wh = max(kinds['warehouse'], key=lambda b: PL[b]['area'])
shots = [dict(name='dk01_aerial_ne', pos=[1790.0, 330.0, 560.0], target=[1440.0, 0.0, 0.0], lens=24),
         dict(name='dk02_aerial_factory', pos=[1560.0, 120.0, 400.0], target=[1430.0, 5.0, 240.0], lens=30),
         street('dk03_street_residential_north', cen(res_n), 18, 45, 5.0, 22),
         street('dk04_street_warehouse', cen(wh), 25, 60, 5.0, 20),
         street('dk05_port_sheds_canal', cen(port), 25, 70, 4.0, 20),
         street('dk06_trade_yard_sawmill', cen(kinds['sawmill'][0]), 30, 70, 3.0, 20),
         dict(name='dk07_factory_front', pos=fr.tolist(), target=(e + np.array([0, 3.5, 0])).tolist(), lens=22),
         dict(name='dk08_factory_yard_docks', pos=yard.tolist(), target=((a + bb) / 2).tolist(), lens=20),
         dict(name='dk09_factory_inside', pos=ins.tolist(), target=tgt.tolist(), lens=18),
         dict(name='dk10_factory_inside_foreman', pos=ins2.tolist(), target=tgt2.tolist(), lens=20)]
cfg = dict(glb=D + 'cache/docklands_preview.glb', res=[960, 540], samples=16, out=D + 'renders', water_y=4.3, lights=lights)
for i in range(0, len(shots), 5): json.dump(dict(cfg, shots=shots[i:i + 5]), open(D + f'cache/render_{i // 5}.json', 'w'), indent=1)
for s in shots: print(s['name'], [round(v, 1) for v in s['pos']])
