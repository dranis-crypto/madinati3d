import sys, pickle, json, numpy as np
sys.path.insert(0, '/home/claude/agents/buildings/tools'); import glbwrite
S = pickle.load(open('/home/claude/agents/buildings/cache/generated_test.pkl', 'rb'))
R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
glbwrite.write('/home/claude/agents/buildings/cache/test.glb', [(k, v, {}) for k, v in S['geo'].items()])
shots = []
for k in S['geo']:
    t = R[k]['tri'].reshape(-1, 3); c = t.mean(0); h = np.ptp(t[:, 1]); r = max(np.ptp(t[:, 0]), np.ptp(t[:, 2]))
    d = max(h, r) * 1.1 + 15; base = t[:, 1].min()
    for nm, ang, el in (('a', 0.6, 0.35), ('b', 3.8, 0.12)):
        pos = [float(c[0] + d * math.cos(ang)), float(base + 1.7 + d * el), float(c[2] + d * math.sin(ang))] if False else None
        import math
        pos = [float(c[0] + d * math.cos(ang)), float(base + 1.7 + d * el), float(c[2] + d * math.sin(ang))]
        shots.append(dict(name=f'{k}_{nm}', pos=pos, target=[float(c[0]), float(base + h * 0.4), float(c[2])], lens=28))
json.dump(dict(after_glb='/home/claude/agents/buildings/cache/test.glb', tiles=sys.argv[1].split(','), ground=[], hospital=False, shots=shots,
               res=[640, 400], samples=12, out='/home/claude/agents/buildings/cache/test_renders', phases=['after'], replaced_list=None),
          open('/home/claude/agents/buildings/cache/test_cfg.json', 'w'))
