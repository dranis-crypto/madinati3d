# bake the in-game map texture (roads + water only, no buildings) and the routing graph, from the city-plan data
import sys, json, math
src = open('/home/claude/agents/design/tools/map_mock.py').read().split('# ---- full map')[0]
src = src.replace("for a in BJ['areas']:", "for a in []:").replace("if j['control'] == 'roundabout':", "if False:").replace("b = band(k)", "b = 2")   # only what exists in the game now: roads + water
g = {'__name__': 'mm'}; exec(src, g)
render = g['render']; R = g['R']
R['roads'] = [r for r in R['roads'] if r.get('osm_way') or r.get('district') in ('midtown', 'soho')]   # planned roads exist in the game only where they are built (Midtown)
X0, Z0, MPP = -1823.611328125, -1445.0078125, 1.0
W, H = int(2363 * 1.5 / MPP), int(1962 * 1.5 / MPP)
cx, cz = X0 + W * MPP / 2, Z0 + H * MPP / 2
im, n = render(W, H, cx, cz, 1 / MPP, ss=2, tiers=(), labels=False)
im.convert('RGB').save('/home/claude/godot/game/world/tokyo/map2.png')
json.dump({'x0': X0, 'y1': -Z0, 'mpp': MPP, 'w': W, 'h': H}, open('/home/claude/godot/game/world/tokyo/map2.json', 'w'))
# routing graph: junction nodes + road shape points, drivable classes inside the current map
DRIVE = {'local', 'street', 'avenue', 'boulevard', 'expressway', 'ramp', 'park_road', 'site_access'}
XMAX = X0 + W * MPP
nodes, idx, edges = [], {}, set()
def nid(key, x, z):
    if key not in idx: idx[key] = len(nodes); nodes.append([round(x, 1), round(z, 1)])
    return idx[key]
J = {j['id']: j for j in R['junctions']}
for r in R['roads']:
    if r['cls'] not in DRIVE: continue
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
