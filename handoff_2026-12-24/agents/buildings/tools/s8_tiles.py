# Stage 8: ready-to-drop game tiles. Copies of the CURRENT game tiles (read only) with the faces of every replaced building removed.
# Index-only, like /home/claude/roadint/cut_glb.py: only the index accessors are rewritten; POSITION/TEXCOORD data (bytes), materials,
# nodes and meshes stay identical (the binary chunk is compacted, so byte offsets move, contents do not).
# Faces are addressed exactly (tile, primitive, triangle) by stage 1 (cache/buildings.pkl 'faces'), for the ids in cache/replaced_faces.json.
# Usage: s8_tiles.py [out_dir]     (default out/tiles/)
import sys, json, struct, collections, hashlib, os, numpy as np
SRC = '/home/claude/godot/game/world/tokyo/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/agents/buildings/out/tiles/'
os.makedirs(OUT, exist_ok=True)
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
FACES = json.load(open('/home/claude/agents/buildings/cache/replaced_faces.json'))
kill = collections.defaultdict(set)                  # (tile, prim) -> triangle indices
for bid, fl in FACES.items():
    for t, pi, fi in fl: kill[(t, pi)].add(fi)
def load(path):
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); bo = 20 + jl; bl = struct.unpack('<I', b[bo:bo + 4])[0]
    return J, bytearray(b[bo + 8:bo + 8 + bl])
def acc(J, BIN, i, raw=False):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0); dt = CT[a['componentType']]; n = a['count'] * NC[a['type']]
    assert v.get('byteStride') in (None, np.dtype(dt).itemsize * NC[a['type']])
    if raw: return bytes(BIN[o:o + n * np.dtype(dt).itemsize])
    return np.frombuffer(bytes(BIN[o:o + n * np.dtype(dt).itemsize]), dt).reshape(a['count'], NC[a['type']])
rep = {}
for t in sorted({k[0] for k in kill}):
    J, BIN = load(SRC + t + '.glb')
    # stage 1 numbered primitives in node -> mesh -> primitive order (gltfio.read_glb); the tiles have 1 node / 1 mesh, check it
    assert len(J['nodes']) == 1 and J['nodes'][0].get('mesh') == 0 and len(J['meshes']) == 1, t
    assert not any(k in J['nodes'][0] for k in ('matrix', 'rotation', 'scale', 'translation')), t
    prims = J['meshes'][0]['primitives']; nrem = 0; empty = []
    for pi, p in enumerate(prims):
        K = kill.get((t, pi))
        if not K: continue
        I = acc(J, BIN, p['indices']).reshape(-1, 3).astype(np.int64)
        assert max(K) < len(I), (t, pi)
        m = np.ones(len(I), bool); m[sorted(K)] = False; nrem += len(K)
        NI = I[m].ravel()
        if NI.size == 0:            # glTF accessors need count >= 1: keep one degenerate triangle (renders nothing, Godot drops zero-area faces)
            NI = np.zeros(3, np.int64); empty.append(pi)
        NI = NI.astype(np.uint16 if NI.max() < 65535 else np.uint32)
        off = len(BIN); off += (-off) % 4; BIN.extend(b'\0' * (off - len(BIN))); BIN.extend(NI.tobytes())
        J['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': NI.nbytes, 'target': 34963})
        J['accessors'].append({'bufferView': len(J['bufferViews']) - 1, 'componentType': 5123 if NI.dtype == np.uint16 else 5125, 'count': int(NI.size), 'type': 'SCALAR'})
        p['indices'] = len(J['accessors']) - 1
    # compact: drop unused accessors / views (same as cut_glb.py)
    ua = set()
    for p in prims: ua.update(p['attributes'].values()); ua.add(p['indices'])
    amap = {}; nacc = []
    for i, a in enumerate(J['accessors']):
        if i in ua: amap[i] = len(nacc); nacc.append(a)
    J['accessors'] = nacc
    for p in prims: p['attributes'] = {k: amap[v] for k, v in p['attributes'].items()}; p['indices'] = amap[p['indices']]
    used = {a['bufferView'] for a in J['accessors']} | {im['bufferView'] for im in J.get('images', []) if 'bufferView' in im}
    nbin = bytearray(); remap = {}
    for i, v in enumerate(J['bufferViews']):
        if i not in used: continue
        o = v.get('byteOffset', 0); d = BIN[o:o + v['byteLength']]
        nbin.extend(b'\0' * ((-len(nbin)) % 4)); v['byteOffset'] = len(nbin); nbin.extend(d); remap[i] = len(remap)
    J['bufferViews'] = [v for i, v in enumerate(J['bufferViews']) if i in used]
    for a in J['accessors']: a['bufferView'] = remap[a['bufferView']]
    for im in J.get('images', []):
        if 'bufferView' in im: im['bufferView'] = remap[im['bufferView']]
    nbin.extend(b'\0' * ((-len(nbin)) % 4)); J['buffers'][0]['byteLength'] = len(nbin)
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(nbin)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(nbin), 0x004E4942) + nbin
    open(OUT + t + '.glb', 'wb').write(out)
    # ---- verify against the source tile
    J0, B0 = load(SRC + t + '.glb'); J1, B1 = load(OUT + t + '.glb')
    assert J0['materials'] == J1['materials'] and J0['nodes'] == J1['nodes'] and J0['scenes'] == J1['scenes'] and J0.get('asset') == J1.get('asset')
    p0s, p1s = J0['meshes'][0]['primitives'], J1['meshes'][0]['primitives']; assert len(p0s) == len(p1s)
    tri_before = tri_after = 0
    for pi, (p0, p1) in enumerate(zip(p0s, p1s)):
        assert p0['material'] == p1['material'] and p0.keys() == p1.keys() and p0['attributes'].keys() == p1['attributes'].keys()
        for k in p0['attributes']:       # vertex data byte-identical, same accessor header (count/type/min/max)
            assert acc(J0, B0, p0['attributes'][k], True) == acc(J1, B1, p1['attributes'][k], True), (t, pi, k)
            a0 = dict(J0['accessors'][p0['attributes'][k]]); a1 = dict(J1['accessors'][p1['attributes'][k]]); a0.pop('bufferView'); a1.pop('bufferView'); assert a0 == a1
        I0 = acc(J0, B0, p0['indices']).reshape(-1, 3); I1 = acc(J1, B1, p1['indices']).reshape(-1, 3)
        K = kill.get((t, pi), set()); m = np.ones(len(I0), bool); m[sorted(K)] = False
        exp = I0[m] if m.any() else np.zeros((1, 3), I0.dtype)
        assert np.array_equal(exp.astype(np.int64), I1.astype(np.int64)), (t, pi)       # remaining triangles: same order, same indices
        tri_before += len(I0); tri_after += len(I1) - (1 if pi in empty else 0)
    rep[t] = dict(faces_before=tri_before, faces_removed=nrem, faces_after=tri_after, empty_primitives=empty, bytes=len(out),
                  md5=hashlib.md5(out).hexdigest(), source_md5=hashlib.md5(open(SRC + t + '.glb', 'rb').read()).hexdigest())
    assert tri_before - nrem == tri_after
    print('TILE', t, rep[t], flush=True)
json.dump(dict(note='index-only copies of the current game tiles; replaced buildings removed', tiles=rep, buildings=len(FACES)), open(OUT + 'tiles_report.json', 'w'), indent=1)
