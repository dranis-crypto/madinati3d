import json, struct, numpy as np, pickle
f = open('/home/claude/roadgen/out/midtown_roads.glb','rb').read()
L = struct.unpack('<I', f[12:16])[0]; js = json.loads(f[20:20+L]); bin0 = 20 + L + 8
mats = [m.get('name') for m in js['materials']]
out = {}
for node in js['nodes']:
    if 'mesh' not in node: continue
    me = js['meshes'][node['mesh']]
    for p in me['primitives']:
        mn = mats[p.get('material', 0)]
        acc = js['accessors'][p['attributes']['POSITION']]; bv = js['bufferViews'][acc['bufferView']]
        off = bin0 + bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
        P = np.frombuffer(f, dtype='<f4', count=acc['count'] * 3, offset=off).reshape(-1, 3)
        ia = js['accessors'][p['indices']]; ib = js['bufferViews'][ia['bufferView']]
        dt = {5123: '<u2', 5125: '<u4'}[ia['componentType']]
        I = np.frombuffer(f, dtype=dt, count=ia['count'], offset=bin0 + ib.get('byteOffset', 0) + ia.get('byteOffset', 0)).reshape(-1, 3)
        # local coords
        x = P[:, 0] - 28; y = -150 - P[:, 2]; z = P[:, 1] - 8.45
        T = np.stack([x[I], y[I], z[I]], -1)  # (n,3,3)
        c = T.mean(1); m = (np.abs(c[:, 0]) < 85) & (np.abs(c[:, 1]) < 85)
        out.setdefault(mn, []).append(T[m])
        print(node.get('name'), mn, m.sum())
out = {k: np.concatenate(v) for k, v in out.items()}
pickle.dump(out, open('road_tris_local.pkl', 'wb'))
