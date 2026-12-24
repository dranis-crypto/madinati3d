# Shared constants and helpers for the countryside terrain build (Madinati3D).
# Godot coords: x east, z south, y up. All rasters are 1 m, index [i, j] = (z - Z0, x - X0).
import json, math, struct
import numpy as np

ROOT = '/home/claude/agents/terrain/'
DESIGN = '/home/claude/agents/design/'
CITY = '/home/claude/godot/game/world/tokyo/'
OUT = ROOT + 'out/'
CACHE = ROOT + 'out/cache/'
GAME_DIR = ROOT + 'godot_test/world/countryside/'     # copy this folder to game/world/countryside/
RES = 'res://world/countryside/'

X0, X1, Z0, Z1 = 1690, 3960, -1395, 1375              # countryside extent (Godot x, z)
SEAM_X = 1690
ROOT_SIZE = 64                                        # quadtree root cell (m)
NRX, NRZ = 36, 44                                     # roots: 36*64 = 2304 >= 2270, 44*64 = 2816 >= 2770 (padded, clamped later)
PW, PH = NRX * ROOT_SIZE + 1, NRZ * ROOT_SIZE + 1     # padded raster samples (x, z)
TILE_COLS = [0, 7, 14, 20, 28, 36]                    # tile edges in roots (x): 1690, 2138, 2586, 2970, 3482, 3960
TILE_ROWS = [0, 7, 14, 20, 26, 35, 44]                # tile edges in roots (z): -1395, -947, -499, -115, 269, 845, 1375
DESERT_X, DESERT_Z = 2970, 269                        # tiles with x >= 2970 and z >= 269 use the desert material
SPLAT_N = 256                                         # splat texels per tile side
LAKE_LEVEL = 85.5


def tile_bounds(c, r):
    x0 = X0 + TILE_COLS[c] * ROOT_SIZE; x1 = min(X1, X0 + TILE_COLS[c + 1] * ROOT_SIZE)
    z0 = Z0 + TILE_ROWS[r] * ROOT_SIZE; z1 = min(Z1, Z0 + TILE_ROWS[r + 1] * ROOT_SIZE)
    return x0, x1, z0, z1


def tile_name(c, r): return 'c%d%d' % (c, r)


def tile_is_desert(c, r):
    x0, x1, z0, z1 = tile_bounds(c, r); return x0 >= DESERT_X and z0 >= DESERT_Z


def sstep(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def bilinear(A, fi, fj):
    """sample raster A at fractional indices (clamped)"""
    fi = np.clip(fi, 0, A.shape[0] - 1.000001); fj = np.clip(fj, 0, A.shape[1] - 1.000001)
    i0 = np.floor(fi).astype(np.int64); j0 = np.floor(fj).astype(np.int64); a = fi - i0; b = fj - j0
    return (A[i0, j0] * (1 - a) * (1 - b) + A[i0 + 1, j0] * a * (1 - b) + A[i0, j0 + 1] * (1 - a) * b + A[i0 + 1, j0 + 1] * a * b)


def h_at(H, x, z): return bilinear(H, np.asarray(z, float) - Z0, np.asarray(x, float) - X0)


# ---------------------------------------------------------------- glTF read (city ground)
def read_glb(path):
    import pygltflib
    g = pygltflib.GLTF2().load(path); blob = g.binary_blob(); out = []
    for node in g.nodes:
        if node.mesh is None: continue
        for p in g.meshes[node.mesh].primitives:
            a = g.accessors[p.attributes.POSITION]; bv = g.bufferViews[a.bufferView]
            pos = np.frombuffer(blob, np.float32, a.count * 3, (bv.byteOffset or 0) + (a.byteOffset or 0)).reshape(-1, 3)
            ia = g.accessors[p.indices]; ibv = g.bufferViews[ia.bufferView]
            dt = {5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[ia.componentType]
            idx = np.frombuffer(blob, dt, ia.count, (ibv.byteOffset or 0) + (ia.byteOffset or 0)).astype(np.int64)
            assert node.translation in (None, [0, 0, 0]) and node.rotation in (None, [0, 0, 0, 1]) and node.scale in (None, [1, 1, 1])
            out.append(pos[idx].reshape(-1, 3, 3).astype(np.float64))
    return np.concatenate(out)


def city_seam_tris():
    T = np.concatenate([read_glb(CITY + 'g%s.glb' % t) for t in ('02', '12', '22')])
    return T[T[:, :, 0].max(1) >= SEAM_X - 6]


def city_seam_polyline(T):
    """exact city ground profile along x = SEAM_X: every point where a city triangle edge crosses the plane, sorted by z"""
    pts = []
    for tri in T:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            p, q = tri[a], tri[b]
            if (p[0] - SEAM_X) * (q[0] - SEAM_X) < 0:
                t = (SEAM_X - p[0]) / (q[0] - p[0]); pts.append((p[2] + t * (q[2] - p[2]), p[1] + t * (q[1] - p[1])))
            elif p[0] == SEAM_X: pts.append((p[2], p[1]))
    pts = np.array(sorted(pts)); keep = [0]
    for k in range(1, len(pts)):
        if pts[k, 0] - pts[keep[-1], 0] > 1e-3: keep.append(k)
    return pts[keep]                                                     # [[z, y], ...]


def city_height_grid(T, xs, zs):
    """city ground height at integer (x, z) points (nan where the city does not cover)"""
    out = np.full((len(zs), len(xs)), np.nan)
    for tri in T:
        x0, x1 = tri[:, 0].min(), tri[:, 0].max(); z0, z1 = tri[:, 2].min(), tri[:, 2].max()
        jx = [k for k, x in enumerate(xs) if x0 - 1e-6 <= x <= x1 + 1e-6]
        iz = [k for k, z in enumerate(zs) if z0 - 1e-6 <= z <= z1 + 1e-6]
        if not jx or not iz: continue
        a, b, c = tri
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-12: continue
        for i in iz:
            for j in jx:
                x, z = xs[j], zs[i]
                l1 = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
                l2 = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
                l3 = 1 - l1 - l2
                if min(l1, l2, l3) >= -1e-6:
                    y = l1 * a[1] + l2 * b[1] + l3 * c[1]
                    out[i, j] = y if np.isnan(out[i, j]) else max(out[i, j], y)
    return out


# ---------------------------------------------------------------- glTF write
def write_glb(path, meshes, extras=None):
    """meshes: list of dict(name, pos float32[n,3], idx uint32[m], nrm?, uv?, col? uint8[n,4], material?)"""
    import pygltflib as G
    blob = bytearray(); views = []; accs = []; gl_meshes = []; nodes = []; mats = []; mat_ix = {}

    def add(arr, target, comp, typ, minmax=False):
        arr = np.ascontiguousarray(arr)
        while len(blob) % 4: blob.append(0)
        off = len(blob); blob.extend(arr.tobytes())
        views.append(G.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=target))
        a = G.Accessor(bufferView=len(views) - 1, componentType=comp, count=len(arr), type=typ)
        if comp == G.UNSIGNED_BYTE and typ == 'VEC4': a.normalized = True
        if minmax: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1

    for m in meshes:
        attr = G.Attributes(POSITION=add(m['pos'].astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, 'VEC3', True))
        if m.get('nrm') is not None: attr.NORMAL = add(m['nrm'].astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, 'VEC3')
        if m.get('uv') is not None: attr.TEXCOORD_0 = add(m['uv'].astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, 'VEC2')
        if m.get('col') is not None: attr.COLOR_0 = add(m['col'].astype(np.uint8), G.ARRAY_BUFFER, G.UNSIGNED_BYTE, 'VEC4')
        ia = add(m['idx'].astype(np.uint32), G.ELEMENT_ARRAY_BUFFER, G.UNSIGNED_INT, 'SCALAR')
        prim = G.Primitive(attributes=attr, indices=ia, mode=4)
        if m.get('material'):
            if m['material'] not in mat_ix:
                mat_ix[m['material']] = len(mats)
                mats.append(G.Material(name=m['material'], pbrMetallicRoughness=G.PbrMetallicRoughness(baseColorFactor=[0.5, 0.5, 0.5, 1], metallicFactor=0, roughnessFactor=1)))
            prim.material = mat_ix[m['material']]
        gl_meshes.append(G.Mesh(name=m['name'], primitives=[prim])); nodes.append(G.Node(name=m['name'], mesh=len(gl_meshes) - 1))
    while len(blob) % 4: blob.append(0)
    g = G.GLTF2(asset=G.Asset(version='2.0', generator='madinati3d terrain tools'), scene=0,
                scenes=[G.Scene(nodes=list(range(len(nodes))))], nodes=nodes, meshes=gl_meshes, accessors=accs,
                bufferViews=views, buffers=[G.Buffer(byteLength=len(blob))], materials=mats)
    if extras: g.scenes[0].extras = extras
    g.set_binary_blob(bytes(blob)); g.save_binary(path)


GLB_IMPORT = '''[remap]

importer="scene"
importer_version=1
type="PackedScene"

[deps]

source_file="{src}"

[params]

nodes/root_type=""
nodes/root_name=""
nodes/apply_root_scale=true
nodes/root_scale=1.0
nodes/import_as_skeleton_bones=false
nodes/use_name_suffixes=true
nodes/use_node_type_suffixes=true
meshes/ensure_tangents=false
meshes/generate_lods=false
meshes/create_shadow_meshes=false
meshes/light_baking=1
meshes/lightmap_texel_size=0.2
meshes/force_disable_compression=true
skins/use_named_skins=true
animation/import=false
materials/extract=0
_subresources={{}}
gltf/naming_version=2
gltf/embedded_image_handling=1
'''

TEX_IMPORT = '''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="{src}"

[params]

compress/mode={mode}
compress/high_quality=false
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map={nm}
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/fix_alpha_border=true
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/size_limit=0
detect_3d/compress_to=0
'''


def write_import(path, kind, res_path, normal=False, lossless=False):
    if kind == 'glb': s = GLB_IMPORT.format(src=res_path)
    else: s = TEX_IMPORT.format(src=res_path, mode=0 if lossless else 2, nm=1 if normal else 2)
    open(path + '.import', 'w').write(s)


def jdump(obj, path): json.dump(obj, open(path, 'w'), ensure_ascii=False, indent=1)
