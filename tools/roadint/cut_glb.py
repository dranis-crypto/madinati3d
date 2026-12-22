# remove PLATEAU buildings standing on the new Midtown roads, directly in the glb: only the triangle index list changes
import sys, json, struct, numpy as np, shapely, shapely.wkb
from shapely.geometry import MultiPoint
from shapely.strtree import STRtree
SRC = '/home/claude/godot/game/world/tokyo/'; OUT = '/home/claude/roadint/out/'
FP = shapely.wkb.loads(open('/home/claude/roadgen/work/midtown_footprint.wkb', 'rb').read()); FPs = FP.buffer(-1.0)
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
rep = {}
for t in sys.argv[1:]:
    b = open(SRC + 'b%s.glb' % t, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl])
    bo = 20 + jl; bl = struct.unpack('<I', b[bo:bo + 4])[0]; BIN = bytearray(b[bo + 8:bo + 8 + bl])
    for n in J['nodes']: assert not any(k in n for k in ('matrix', 'rotation', 'scale')) and n.get('translation', [0, 0, 0]) == [0, 0, 0] or 'mesh' not in n, n
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); n = a['count'] * NC[a['type']]
        assert v.get('byteStride') in (None, np.dtype(CT[a['componentType']]).itemsize * NC[a['type']])
        return np.frombuffer(bytes(BIN[o:o + n * np.dtype(CT[a['componentType']]).itemsize]), CT[a['componentType']]).reshape(a['count'], NC[a['type']])
    nb = nt = 0; prims = []; info = []
    for m in J['meshes']:
        for p in m['primitives']:
            P = acc(p['attributes']['POSITION']); I = acc(p['indices']).reshape(-1, 3).astype(np.int64)
            _, vid = np.unique(np.round(P, 2), axis=0, return_inverse=True); vid = vid.ravel()
            par = np.arange(vid.max() + 1)
            def f(a):
                r = a
                while par[r] != r: r = par[r]
                while par[a] != r: par[a], a = r, par[a]
                return r
            T = vid[I]
            for a0, a1, a2 in T:
                r0 = f(a0)
                for x in (a1, a2):
                    r = f(x)
                    if r != r0: par[r] = r0
            lab = np.array([f(x) for x in T[:, 0]])
            order = np.argsort(lab, kind='stable'); ls = lab[order]
            groups = np.split(order, np.flatnonzero(np.diff(ls)) + 1)
            pi = len(prims); prims.append((p, I))
            for g in groups:
                vv = np.unique(I[g].ravel()); xz = P[vv][:, [0, 2]]
                if xz[:, 0].max() < FP.bounds[0] - 60 or xz[:, 0].min() > FP.bounds[2] + 60 or xz[:, 1].max() < FP.bounds[1] - 60 or xz[:, 1].min() > FP.bounds[3] + 60:
                    continue
                h = MultiPoint([tuple(q) for q in xz]).convex_hull; info.append([pi, g, h, h.area, False])
    # decide over the whole tile (walls, roofs and facade pieces are in different primitives)
    big = [x for x in info if x[3] >= 4.0]; thin = [x for x in info if x[3] < 4.0]
    for x in big: x[4] = x[2].intersection(FP).area > 4.0
    rem_h = [x[2] for x in big if x[4]]; keep_h = [x[2] for x in big if not x[4]]
    tr_rem = STRtree(rem_h) if rem_h else None; tr_keep = STRtree(keep_h) if keep_h else None
    for x in thin:
        hit = x[2].buffer(0.2).intersection(FPs).area > 0.5
        if not hit and tr_rem is not None:
            dr = rem_h[tr_rem.nearest(x[2])].distance(x[2])
            dk = keep_h[tr_keep.nearest(x[2])].distance(x[2]) if tr_keep is not None else 1e9
            hit = dr < 1.5 and dr <= dk
        x[4] = hit
    nb = sum(x[4] for x in big); nt = sum(x[4] for x in thin)
    for pi, (p, I) in enumerate(prims):
        kill = np.zeros(len(I), bool)
        for x in info:
            if x[0] == pi and x[4]: kill[x[1]] = True
        if not kill.any(): continue
        NI = I[~kill].ravel(); NI = NI.astype(np.uint16 if NI.max() < 65535 else np.uint32)
        off = len(BIN); off += (-off) % 4; BIN.extend(b'\0' * (off - len(BIN))); BIN.extend(NI.tobytes())
        J['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': NI.nbytes, 'target': 34963})
        J['accessors'].append({'bufferView': len(J['bufferViews']) - 1, 'componentType': 5123 if NI.dtype == np.uint16 else 5125, 'count': int(NI.size), 'type': 'SCALAR'})
        p['indices'] = len(J['accessors']) - 1
    # drop the now unused old index views to keep the file small: rebuild buffer from used views
    ua = set()
    for m in J['meshes']:
        for p in m['primitives']:
            ua.update(p['attributes'].values()); ua.add(p['indices'])
    amap = {}; nacc = []
    for i, a in enumerate(J['accessors']):
        if i in ua: amap[i] = len(nacc); nacc.append(a)
    J['accessors'] = nacc
    for m in J['meshes']:
        for p in m['primitives']:
            p['attributes'] = {k: amap[v] for k, v in p['attributes'].items()}; p['indices'] = amap[p['indices']]
    used = set()
    for a in J['accessors']: used.add(a['bufferView'])
    nbin = bytearray(); remap = {}
    for i, v in enumerate(J['bufferViews']):
        if i not in used: continue
        o = v.get('byteOffset', 0); d = BIN[o:o + v['byteLength']]
        pad = (-len(nbin)) % 4; nbin.extend(b'\0' * pad); v['byteOffset'] = len(nbin); nbin.extend(d); remap[i] = len(remap)
    J['bufferViews'] = [v for i, v in enumerate(J['bufferViews']) if i in used]
    for a in J['accessors']: a['bufferView'] = remap[a['bufferView']]
    for im in J.get('images', []):
        if 'bufferView' in im: im['bufferView'] = remap[im['bufferView']]
    nbin.extend(b'\0' * ((-len(nbin)) % 4)); J['buffers'][0]['byteLength'] = len(nbin)
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(nbin)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(nbin), 0x004E4942) + nbin
    open(OUT + 'b%s.glb' % t, 'wb').write(out)
    rep[t] = {'buildings_removed': int(nb), 'pieces_removed': int(nt)}; print('TILE', t, rep[t], len(out), flush=True)
json.dump(rep, open(OUT + 'report_glb.json', 'w'))
