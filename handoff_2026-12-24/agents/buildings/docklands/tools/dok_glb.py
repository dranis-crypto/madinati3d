# GLB writer for Docklands: materials MID_Wall / MID_Glazing / MID_Roof (shared with Midtown: in the GAME file they are name-only,
# main.gd assigns the Midtown materials so the atlases are not loaded twice) + DOK_Industrial (textures embedded).
# embed_mid=True embeds the Midtown atlases too (preview / standalone file).
import numpy as np, pygltflib as G
MID_TEX = '/home/claude/agents/buildings/tex/'; DOK_TEX = '/home/claude/agents/buildings/docklands/tex/'
MATS = [('MID_Wall', MID_TEX, 'MID_Wall', 1.0), ('MID_Glazing', MID_TEX, 'MID_Glazing', 1.0), ('MID_Roof', MID_TEX, 'MID_Roof', 0.0), ('DOK_Industrial', DOK_TEX, 'DOK_Industrial', 1.0)]
def dedupe(P, N, UV):
    key = np.concatenate([np.round(P * 1000), np.round(N * 1000), np.round(UV * 100000)], 1).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P[first], N[first], UV[first], inv.ravel().astype(np.uint32)
def write(path, nodes, embed_mid=False, extras=None):
    blob = bytearray(); bvs = []; accs = []; images = []; textures = []; mats = []; midx = {}
    def add(arr, target, comp, typ, mm=False):
        arr = np.ascontiguousarray(arr)
        while len(blob) % 4: blob.append(0)
        off = len(blob); blob.extend(arr.tobytes()); bvs.append(G.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=target))
        a = G.Accessor(bufferView=len(bvs) - 1, componentType=comp, count=len(arr), type=typ)
        if mm: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    def img(fn):
        data = open(fn, 'rb').read()
        while len(blob) % 4: blob.append(0)
        off = len(blob); blob.extend(data); bvs.append(G.BufferView(buffer=0, byteOffset=off, byteLength=len(data)))
        images.append(G.Image(bufferView=len(bvs) - 1, mimeType='image/png' if fn.endswith('png') else 'image/jpeg', name=fn.rsplit('/', 1)[1].rsplit('.', 1)[0]))
        textures.append(G.Texture(source=len(images) - 1, sampler=0)); return len(textures) - 1
    for name, d, base, metal in MATS:
        if name.startswith('MID_') and not embed_mid:
            m = G.Material(name=name, extras=dict(shared='assigned at runtime from midtown_buildings.glb (same material name)'))
        else:
            ta, tn, to = img(d + base + '_albedo.jpg'), img(d + base + '_normal.png'), img(d + base + '_orm.jpg')
            m = G.Material(name=name, pbrMetallicRoughness=G.PbrMetallicRoughness(baseColorTexture=G.TextureInfo(index=ta), metallicRoughnessTexture=G.TextureInfo(index=to), roughnessFactor=1.0, metallicFactor=metal),
                           normalTexture=G.NormalMaterialTexture(index=tn), occlusionTexture=G.OcclusionTextureInfo(index=to) if name != 'MID_Glazing' else None)
        midx[name] = len(mats); mats.append(m)
    meshes = []; gnodes = []
    for name, geo, ex in nodes:
        prims = []
        for mname, (P, N, UV) in geo.items():
            if len(P) == 0: continue
            p, n, uv, idx = dedupe(P.astype(np.float64), N.astype(np.float64), UV.astype(np.float64))
            prims.append(G.Primitive(attributes=G.Attributes(POSITION=add(p.astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, G.VEC3, True), NORMAL=add(n.astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, G.VEC3),
                                                         TEXCOORD_0=add(uv.astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, G.VEC2)), indices=add(idx, G.ELEMENT_ARRAY_BUFFER, G.UNSIGNED_INT, G.SCALAR), material=midx[mname]))
        if not prims: continue
        meshes.append(G.Mesh(name=name, primitives=prims)); gnodes.append(G.Node(name=name, mesh=len(meshes) - 1, extras=ex or {}))
    g = G.GLTF2(asset=G.Asset(generator='Madinati3D buildings pipeline (Docklands)', version='2.0'), scene=0, scenes=[G.Scene(nodes=list(range(len(gnodes))))], nodes=gnodes, meshes=meshes,
                materials=mats, images=images, textures=textures, samplers=[G.Sampler(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)] if textures else [],
                accessors=accs, bufferViews=bvs, buffers=[G.Buffer(byteLength=len(blob))], extras=extras or {})
    g.set_binary_blob(bytes(blob)); g.save_binary(path)
