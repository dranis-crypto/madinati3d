# bake the in-game map texture (roads + water only, no buildings) and the routing graph, from the city-plan data
import sys, json, math
src = open('/home/claude/agents/design/tools/map_mock.py').read().split('# ---- full map')[0]
# the designer's full map (owner: draw it as designed, then update it as things are built)
g = {'__name__': 'mm'}; exec(src, g)
render = g['render']; R = g['R']
ROUTE_OK = lambda r: r.get('osm_way') or r.get('district') in ('midtown', 'soho')   # routing only on roads that exist in the game
X0, Z0, MPP = -1823.611328125, -1445.0078125, 1.5
W, H = int((3990 - X0) / MPP), int(1962 * 1.5 / MPP)
cx, cz = X0 + W * MPP / 2, Z0 + H * MPP / 2
im, n = render(W, H, cx, cz, 1 / MPP, ss=2, tiers=(), labels=False)
im.convert('RGB').save('/home/claude/godot/game/world/tokyo/map2.png')
exec(open('/home/claude/agents/design/tools/districts.py').read().split('def ')[0], g)
BJ = g['BJ']
ATL = json.load(open('/home/claude/agents/design/map_icons_atlas.json'))['icons']
icons = []
for bb in BJ['buildings']:
    t = bb['type']
    if t == 'owned_property' or 'icon_pos' not in bb or t not in ATL: continue
    icons.append([t, round(bb['icon_pos'][0], 1), round(bb['icon_pos'][1], 1), bb.get('name_ar', ''), BJ['types'][t]['tier']])
leg = [{'cat': c['cat'], 'types': c['types']} for c in BJ['legend'] if c['cat'] != 'ممتلكاتي']
names = {t: v['ar'] for t, v in BJ['types'].items()}
dist = [[d['name'].upper(), d['label'][0], d['label'][1]] for d in g['DISTRICTS'] if 'label' in d]
json.dump({'x0': X0, 'y1': -Z0, 'mpp': MPP, 'w': W, 'h': H, 'icons': icons, 'legend': leg, 'type_ar': names, 'districts': dist},
          open('/home/claude/godot/game/world/tokyo/map2.json', 'w'), ensure_ascii=False)
print('icons', len(icons))
# routing graph: junction nodes + road shape points, drivable classes inside the current map
DRIVE = {'local', 'street', 'avenue', 'boulevard', 'expressway', 'ramp', 'park_road', 'site_access'}
XMAX = 1690.0    # city edge: no game roads beyond it yet
nodes, idx, edges = [], {}, set()
def nid(key, x, z):
    if key not in idx: idx[key] = len(nodes); nodes.append([round(x, 1), round(z, 1)])
    return idx[key]
J = {j['id']: j for j in R['junctions']}
for r in R['roads']:
    if r['cls'] not in DRIVE or not ROUTE_OK(r): continue
    pts = r['pts']
    if any(p[0] > XMAX - 5 for p in pts): continue
    ids = []
    for k, p in enumerate(pts):
        if k == 0 and r.get('from') in J: ids.append(nid(r['from'], J[r['from']]['x'], J[r['from']]['z']))
        elif k == len(pts) - 1 and r.get('to') in J: ids.append(nid(r['to'], J[r['to']]['x'], J[r['to']]['z']))
        else: ids.append(nid((round(p[0], 1), round(p[1], 1)), p[0], p[1]))
    for a, b in zip(ids, ids[1:]):
        if a != b: edges.add((min(a, b), max(a, b)))
json.dump({'n': nodes, 'e': sorted(edges)}, open('/home/claude/godot/game/world/tokyo/roadgraph.json', 'w'), separators=(',', ':'))
print(W, H, len(nodes), len(edges))
