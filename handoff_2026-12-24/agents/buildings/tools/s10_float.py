# Stage 10: remove floating building pieces from the city tiles (Midtown / Soho / Docklands), index-only.
#  1. the 24 floating Midtown kept-building pieces (stage 1 'dropped', floating), by PLATEAU ownership (only their own faces)
#  2. every welded piece whose bottom is > 1 m above everything under it (terrain, road decks, the new Midtown buildings, other pieces)
#  then rescan the result: no piece may float. Hospital site (x -10..66, z -190..-110) is never touched.
# usage: s10_float.py scan|cut     (cut writes out/tiles_v4/)
import sys, os, json, struct, collections, hashlib, pickle, numpy as np, shapely
sys.path.insert(0, '/home/claude/agents/buildings/tools')
from gltfio import read_glb
from scipy.spatial import cKDTree
B = '/home/claude/agents/buildings/'; T = '/home/claude/godot/game/world/tokyo/'
BASE = {'b01': B + 'out/tiles/b01.glb', 'b11': B + 'out/tiles/b11.glb', 'b21': B + 'out/tiles/b21.glb',
        'b02': '/home/claude/roadint/out/b02.glb', 'b12': '/home/claude/roadint/out/b12.glb', 'b22': T + 'b22.glb'}
SUPPORT = [T + 'g01.glb', T + 'g11.glb', T + 'g21.glb', T + 'g22.glb', '/home/claude/roadgen/out/terrain/g02.glb', '/home/claude/roadgen/out/terrain/g12.glb',
           T + 'roads/midtown_roads.glb', '/home/claude/roadgen/out/soho_roads.glb', '/home/claude/roadgen/out/docklands_roads.glb', B + 'out/midtown_buildings.glb']
HOSP = shapely.box(-10, -190, 66, -110)
GAP = 1.0
class Index:          # xz grid over triangles; height of the highest surface at (x, z) below a ceiling
    def __init__(s, tris, owner, cell=8.0):
        s.T = tris; s.own = owner; s.cell = cell; lo = tris[:, :, [0, 2]].min(1); hi = tris[:, :, [0, 2]].max(1)
        a = np.floor(lo / cell).astype(int); b = np.floor(hi / cell).astype(int); s.g = collections.defaultdict(list)
        for i in range(len(tris)):
            for gx in range(a[i, 0], b[i, 0] + 1):
                for gz in range(a[i, 1], b[i, 1] + 1): s.g[(gx, gz)].append(i)
        s.g = {k: np.array(v) for k, v in s.g.items()}
    def support(s, x, z, ceil, exclude):
        ids = s.g.get((int(np.floor(x / s.cell)), int(np.floor(z / s.cell))))
        if ids is None: return -1e9
        ids = ids[s.own[ids] != exclude]
        if not len(ids): return -1e9
        t = s.T[ids]; a, b, c = t[:, 0], t[:, 1], t[:, 2]
        d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2]); ok = np.abs(d) > 1e-9
        d = np.where(ok, d, 1.0)
        l1 = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d; l2 = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d; l3 = 1 - l1 - l2
        ins = ok & (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4); y = l1 * a[:, 1] + l2 * b[:, 1] + l3 * c[:, 1]
        y = y[ins & (y <= ceil)]
        return float(y.max()) if len(y) else -1e9
def load_tiles(paths):
    """-> per tile: prims [(tri array, prim index)], global tri list with (tile, prim, face), welded component per face"""
    F = []; addr = []
    for t, p in paths.items():
        for pi, pr in enumerate(read_glb(p)):
            tri = pr['P'][pr['I']]; F.append(tri); addr += [(t, pi, fi) for fi in range(len(tri))]
    F = np.concatenate(F)
    key = np.round(F.reshape(-1, 3) * 100).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.ravel().reshape(-1, 3)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = vid.max() + 1; _, lab = connected_components(coo_matrix((np.ones(len(vid) * 2), (np.r_[vid[:, 0], vid[:, 1]], np.r_[vid[:, 1], vid[:, 2]])), shape=(n, n)), directed=False)
    return F, addr, lab[vid[:, 0]]
def scan(F, comp, removed=np.zeros(0, bool)):
    keep = ~removed if len(removed) else np.ones(len(F), bool)
    S = [np.concatenate([p['P'][p['I']] for p in read_glb(f)]) for f in SUPPORT if os.path.exists(f)]
    S = np.concatenate(S)
    tris = np.concatenate([F[keep], S]); own = np.concatenate([comp[keep], np.full(len(S), -1)])
    IX = Index(tris, own)
    out = []
    for c in np.unique(comp[keep]):
        fi = np.flatnonzero((comp == c) & keep); V = F[fi].reshape(-1, 3); y0 = V[:, 1].min()
        bot = V[V[:, 1] < y0 + 0.3]; bot = bot[np.random.default_rng(int(c)).choice(len(bot), min(12, len(bot)), replace=False)]
        gaps = [y0 - IX.support(p[0], p[2], y0 + 0.3, c) for p in bot]
        g = float(np.median(gaps))
        if g > GAP:
            xz = V[:, [0, 2]]; out.append(dict(comp=int(c), faces=fi, gap=round(g, 2), y=[round(float(y0), 2), round(float(V[:, 1].max()), 2)], center=np.round(xz.mean(0), 1).tolist(),
                                               size=np.round(np.ptp(xz, 0), 1).tolist(), hosp=bool(HOSP.intersects(shapely.MultiPoint(xz).convex_hull))))
    return out
def owned_faces(F, addr, ids):
    """faces of the 24 dropped Midtown pieces in b01/b11, by PLATEAU LOD2 OBJ ownership (as stage 1)"""
    D = json.load(open(B + 'cache/dropped_pass2.json')); want = {D[i]['src'] for i in ids}
    ORG = json.load(open('/home/claude/plateau/origin.json')); OV = []; OO = []
    for t in sorted({s.split(':')[0][-2:] for s in want}):
        V = []; cur = None
        for line in open(f'/home/claude/plateau/obj/LOD2/533946{t}/533946{t}_bldg_6677.obj'):
            if line.startswith('v '): V.append([float(a) for a in line.split()[1:4]])
            elif line.startswith('usemtl'): cur = f'533946{t}:' + line.split()[1]
            elif line.startswith('f ') and cur in want:
                for a in line.split()[1:]:
                    x, y, z = V[int(a.split('/')[0]) - 1]; OV.append((x - ORG['x'], z - ORG['z'], -(y - ORG['y']))); OO.append(cur)
    tree = cKDTree(np.array(OV)); OO = np.array(OO)
    sel = np.array([a[0] in ('b01', 'b11', 'b21') for a in addr]); idx = np.flatnonzero(sel)
    d, _ = tree.query(F[idx].reshape(-1, 3), distance_upper_bound=0.02); hit = np.isfinite(d).reshape(-1, 3).all(1)
    return idx[hit]
CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}
def cut_tile(src, dst, kill):
    """index-only rewrite (same as s8_tiles.py / cut_glb.py): kill = {prim: set(face)}"""
    b = open(src, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); bo = 20 + jl; bl = struct.unpack('<I', b[bo:bo + 4])[0]; BIN = bytearray(b[bo + 8:bo + 8 + bl])
    prims = J['meshes'][0]['primitives']; assert len(J['meshes']) == 1 and len(J['nodes']) == 1
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(bytes(BIN[o:o + a['count'] * NC[a['type']] * np.dtype(CT[a['componentType']]).itemsize]), CT[a['componentType']]).reshape(a['count'], NC[a['type']])
    for pi, K in kill.items():
        I = acc(prims[pi]['indices']).reshape(-1, 3).astype(np.int64); m = np.ones(len(I), bool); m[sorted(K)] = False; NI = I[m].ravel()
        if NI.size == 0: NI = np.zeros(3, np.int64)
        NI = NI.astype(np.uint16 if NI.max() < 65535 else np.uint32)
        off = len(BIN); off += (-off) % 4; BIN.extend(b'\0' * (off - len(BIN))); BIN.extend(NI.tobytes())
        J['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': NI.nbytes, 'target': 34963})
        J['accessors'].append({'bufferView': len(J['bufferViews']) - 1, 'componentType': 5123 if NI.dtype == np.uint16 else 5125, 'count': int(NI.size), 'type': 'SCALAR'}); prims[pi]['indices'] = len(J['accessors']) - 1
    ua = set()
    for p in prims: ua.update(p['attributes'].values()); ua.add(p['indices'])
    amap = {}; nacc = []
    for i, a in enumerate(J['accessors']):
        if i in ua: amap[i] = len(nacc); nacc.append(a)
    J['accessors'] = nacc
    for p in prims: p['attributes'] = {k: amap[v] for k, v in p['attributes'].items()}; p['indices'] = amap[p['indices']]
    used = {a['bufferView'] for a in J['accessors']}; nbin = bytearray(); remap = {}
    for i, v in enumerate(J['bufferViews']):
        if i not in used: continue
        o = v.get('byteOffset', 0); d = BIN[o:o + v['byteLength']]; nbin.extend(b'\0' * ((-len(nbin)) % 4)); v['byteOffset'] = len(nbin); nbin.extend(d); remap[i] = len(remap)
    J['bufferViews'] = [v for i, v in enumerate(J['bufferViews']) if i in used]
    for a in J['accessors']: a['bufferView'] = remap[a['bufferView']]
    nbin.extend(b'\0' * ((-len(nbin)) % 4)); J['buffers'][0]['byteLength'] = len(nbin)
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(nbin)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(nbin), 0x004E4942) + nbin
    open(dst, 'wb').write(out)
    # verify: vertex data identical, remaining faces = source minus kill, same order
    P0 = read_glb(src); P1 = read_glb(dst)
    for pi, (p0, p1) in enumerate(zip(P0, P1)):
        assert np.array_equal(p0['P'], p1['P']) and p0['mat'] == p1['mat'] and (p0['UV'] is None or np.array_equal(p0['UV'], p1['UV']))
        m = np.ones(len(p0['I']), bool); m[sorted(kill.get(pi, ()))] = False
        exp = p0['I'][m] if m.any() else np.zeros((1, 3), np.int64)
        assert np.array_equal(exp, p1['I']), (dst, pi)
    return hashlib.md5(out).hexdigest()
if __name__ == '__main__':
    IDS = ['b01359', 'b01369', 'r02420', 'r02427', 'r02436', 'r02441', 'r02442', 'r02446', 'r02448', 'r02464', 'r02471', 'r02475', 'r02481', 'r02486', 'r02491', 'r02504',
           'r02508', 'r02514', 'r02517', 'r03005', 'r03358', 'r03428', 'r03430', 'r03454']
    F, addr, comp = load_tiles(BASE); print('faces', len(F), 'pieces', len(np.unique(comp)), flush=True)
    own = owned_faces(F, addr, IDS); print('faces owned by the 24 listed pieces', len(own), flush=True)
    fl = scan(F, comp); print('floating pieces before:', len(fl), flush=True)
    for f in sorted(fl, key=lambda f: -len(f['faces'])): print('  ', addr[f['faces'][0]][0], 'faces', len(f['faces']), 'gap', f['gap'], 'y', f['y'], 'c', f['center'], 'size', f['size'], 'HOSP' if f['hosp'] else '')
    rm = np.zeros(len(F), bool); rm[own] = True
    for f in fl:
        if not f['hosp']: rm[f['faces']] = True
    # iterate: removing a piece can leave something that rested on it
    for it in range(3):
        fl2 = scan(F, comp, rm); new = [f for f in fl2 if not f['hosp']]
        print('rescan', it, 'floating left:', len(fl2), [(addr[f['faces'][0]][0], f['center'], f['gap'], len(f['faces'])) for f in fl2][:10], flush=True)
        if not new: break
        for f in new: rm[f['faces']] = True
    pickle.dump(dict(rm=rm, addr=addr, own=own, fl=[{k: v for k, v in f.items() if k != 'faces'} | dict(n=len(f['faces']), tile=addr[f['faces'][0]][0]) for f in fl]), open(B + 'cache/float_cut.pkl', 'wb'))
    if len(sys.argv) > 1 and sys.argv[1] == 'cut':
        os.makedirs(B + 'out/tiles_v4', exist_ok=True); rep = {}
        for t in BASE:
            kill = collections.defaultdict(set)
            for i in np.flatnonzero(rm):
                if addr[i][0] == t: kill[addr[i][1]].add(addr[i][2])
            if not kill: rep[t] = 'unchanged'; continue
            md5 = cut_tile(BASE[t], B + f'out/tiles_v4/{t}.glb', kill)
            rep[t] = dict(base=BASE[t], base_md5=hashlib.md5(open(BASE[t], 'rb').read()).hexdigest(), out_md5=md5, faces_removed=int(sum(len(v) for v in kill.values())))
            print('TILE', t, rep[t], flush=True)
        json.dump(dict(removed_listed_ids=IDS, tiles=rep, floating_found=[{k: v for k, v in f.items() if k != 'faces'} | dict(n=len(f['faces']), tile=addr[f['faces'][0]][0]) for f in fl]),
                  open(B + 'out/tiles_v4/float_report.json', 'w'), indent=1)
