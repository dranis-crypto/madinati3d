# Measure seat geometry per prop type in hospital_props.glb (mesh-local, node scale applied).
# usage: python3 -I seat_scan.py props.glb  -> JSON per type: seat_h, front axis (mesh-local), width, depth, seats
import json, struct, sys, numpy as np, re
f = open(sys.argv[1], 'rb').read(); ln = struct.unpack('<I', f[12:16])[0]; g = json.loads(f[20:20 + ln]); b0 = 20 + ln + 8
def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
    dt = {5126: 'f4', 5123: 'u2', 5125: 'u4', 5121: 'u1'}[a['componentType']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    st = bv.get('byteStride', 0); off = b0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    if st and st != n * np.dtype(dt).itemsize:
        raw = np.frombuffer(f, dtype='u1', count=st * a['count'], offset=off).reshape(a['count'], st)
        return raw[:, :n * np.dtype(dt).itemsize].copy().view(dt).reshape(a['count'], n)
    return np.frombuffer(f, dtype=dt, count=a['count'] * n, offset=off).reshape(a['count'], n)
parents = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}
TYPES = ['MeetChair', 'OfficeChair', 'Bench', 'Sofa', 'ArmChair', 'HChair', 'Lounge', 'LeatherChair']
out = {}
for t in TYPES:
    idx = [i for i, n in enumerate(g['nodes']) if re.match(rf'PR_{t}([._]\d+)?$', n.get('name', '')) and 'mesh' in n]
    if not idx: print('none', t); continue
    i = idx[0]; nd = g['nodes'][i]; sc = np.array(nd.get('scale', [1, 1, 1]))
    P = []; T = []
    for pr in g['meshes'][nd['mesh']]['primitives']:
        p = acc(pr['attributes']['POSITION']).astype(float) * sc; base = len(P) and sum(len(x) for x in P)
        P.append(p); ix = acc(pr['indices']).ravel().astype(int).reshape(-1, 3); T.append(ix + (sum(len(x) for x in P[:-1])))
    P = np.vstack(P); T = np.vstack(T)
    lo, hi = P.min(0), P.max(0)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; nrm = np.cross(b - a, c - a); area = np.linalg.norm(nrm, axis=1) / 2
    ny = nrm[:, 1] / np.maximum(np.linalg.norm(nrm, axis=1), 1e-9); cy = (a[:, 1] + b[:, 1] + c[:, 1]) / 3 - lo[1]
    ex, ez = hi[0] - lo[0], hi[2] - lo[2]; ctr = (lo + hi) / 2; H = hi[1] - lo[1]
    hiP = P[P[:, 1] - lo[1] > 0.75 * H]
    d = (hiP.mean(0) - ctr) if len(hiP) else np.array([0, 0, -1.0])
    if max(ex, ez) > 1.4 * min(ex, ez): ax = 0 if ex < ez else 2                # long seat: faces along its short axis
    else: ax = 0 if abs(d[0]) / ex > abs(d[2]) / ez else 2
    front = [0, 0, 0]; front[ax] = -1 if d[ax] > 0 else 1                         # away from the backrest
    lat = 2 - ax; width = float(hi[lat] - lo[lat]); depth = float(hi[ax] - lo[ax])
    cen = (a + b + c) / 3
    fpos = (cen[:, ax] - ctr[ax]) * front[ax] / (depth / 2)                         # +1 = front edge, -1 = back
    mid = np.abs(cen[:, lat] - ctr[lat]) < 0.25 * width if width < 1.2 else np.abs(cen[:, lat] - ctr[lat]) < 0.45 * width
    up = (ny > 0.8) & (cy > 0.2) & (cy < 0.75) & mid & (fpos > -0.5)
    hist, edges = np.histogram(cy[up], bins=55, range=(0.2, 0.75), weights=area[up])
    seat_h = float(edges[hist.argmax()] + 0.005) if hist.sum() > 0 else 0.45
    seat_area = float(hist.max())
    seats = max(1, int(width / 0.6)) if width > 1.15 else 1
    out[t] = {'count': len(idx), 'seat_h': round(seat_h, 3), 'front_local': front, 'width': round(width, 3), 'depth': round(depth, 3),
              'height': round(float(hi[1] - lo[1]), 3), 'seats': seats, 'seat_area': round(seat_area, 3), 'aabb_lo': [round(x, 3) for x in lo], 'aabb_hi': [round(x, 3) for x in hi],
              'node_rot': nd.get('rotation'), 'node_scale': nd.get('scale'), 'parent': g['nodes'][parents[i]]['name'] if i in parents else None}
    print(t, out[t])
json.dump(out, open('/home/claude/agents/character/integration/seat_types.json', 'w'), indent=1)
