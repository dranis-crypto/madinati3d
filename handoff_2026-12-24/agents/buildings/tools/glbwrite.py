# Minimal GLB writer (pygltflib): nodes with one mesh each, shared materials with embedded atlas textures.
import numpy as np, pygltflib as G, os
TEX = '/home/claude/agents/buildings/tex/'
MATDEF = {  # name: (albedo, normal, orm, roughness factor, metallic factor)
    'MID_Wall': ('MID_Wall_albedo.jpg', 'MID_Wall_normal.png', 'MID_Wall_orm.jpg', 1.0, 1.0),
    'MID_Glazing': ('MID_Glazing_albedo.jpg', 'MID_Glazing_normal.png', 'MID_Glazing_orm.jpg', 1.0, 1.0),   # + MID_Glazing_emission.jpg (night)
    'MID_Roof': ('MID_Roof_albedo.jpg', 'MID_Roof_normal.png', 'MID_Roof_orm.jpg', 1.0, 0.0),
}
def dedupe(P, N, UV):
    key = np.concatenate([np.round(P * 1000), np.round(N * 1000), np.round(UV * 100000)], 1).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P[first], N[first], UV[first], inv.ravel().astype(np.uint32)
def write(path, nodes, textures=True, extras=None):
    """nodes: list of (name, {mat: (P,N,UV)}, extras_dict)"""
    blob = bytearray(); bvs = []; accs = []
    def add(arr, target, comp, typ, minmax=False):
        arr = np.ascontiguousarray(arr)
        while len(blob) % 4: blob.append(0)
        off = len(blob); blob.extend(arr.tobytes())
        bvs.append(G.BufferView(buffer=0, byteOffset=off, byteLength=arr.nbytes, target=target))
        a = G.Accessor(bufferView=len(bvs) - 1, componentType=comp, count=len(arr), type=typ)
        if minmax: a.min = arr.min(0).tolist(); a.max = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1
    images = []; textures_ = []; mats = []; matidx = {}
    for mname, (al, nm, orm, rf, mf) in MATDEF.items():
        def img(fn):
            data = open(TEX + fn, 'rb').read()
            while len(blob) % 4: blob.append(0)
            off = len(blob); blob.extend(data); bvs.append(G.BufferView(buffer=0, byteOffset=off, byteLength=len(data)))
            images.append(G.Image(bufferView=len(bvs) - 1, mimeType='image/png' if fn.endswith('png') else 'image/jpeg', name=fn.rsplit('.', 1)[0]))
            textures_.append(G.Texture(source=len(images) - 1, sampler=0)); return len(textures_) - 1
        if textures:
            ta, tn, to = img(al), img(nm), img(orm)
            m = G.Material(name=mname, pbrMetallicRoughness=G.PbrMetallicRoughness(baseColorTexture=G.TextureInfo(index=ta), metallicRoughnessTexture=G.TextureInfo(index=to), roughnessFactor=rf, metallicFactor=mf),
                           normalTexture=G.NormalMaterialTexture(index=tn), occlusionTexture=G.OcclusionTextureInfo(index=to) if mname != 'MID_Glazing' else None)
            if mname == 'MID_Glazing':      # night window light: emission mask, factor 0 = off by day (the game drives the energy)
                m.emissiveTexture = G.TextureInfo(index=img('MID_Glazing_emission.jpg')); m.emissiveFactor = [0.0, 0.0, 0.0]
                m.extras = {'night_emission': 'emissiveTexture holds lit rooms; set emission on with energy > 0 at night'}
        else: m = G.Material(name=mname)
        matidx[mname] = len(mats); mats.append(m)
    meshes = []; gnodes = []
    for name, geo, ex in nodes:
        prims = []
        for mname, (P, N, UV) in geo.items():
            if len(P) == 0: continue
            p, n, uv, idx = dedupe(P.astype(np.float64), N.astype(np.float64), UV.astype(np.float64))
            pa = add(p.astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, G.VEC3, True)
            na = add(n.astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, G.VEC3)
            ua = add(uv.astype(np.float32), G.ARRAY_BUFFER, G.FLOAT, G.VEC2)
            ia = add(idx, G.ELEMENT_ARRAY_BUFFER, G.UNSIGNED_INT, G.SCALAR)
            prims.append(G.Primitive(attributes=G.Attributes(POSITION=pa, NORMAL=na, TEXCOORD_0=ua), indices=ia, material=matidx[mname]))
        if not prims: continue
        meshes.append(G.Mesh(name=name, primitives=prims)); gnodes.append(G.Node(name=name, mesh=len(meshes) - 1, extras=ex or {}))
    g = G.GLTF2(asset=G.Asset(generator='Madinati3D buildings pipeline', version='2.0'), scene=0,
                scenes=[G.Scene(nodes=list(range(len(gnodes))))], nodes=gnodes, meshes=meshes, materials=mats,
                images=images, textures=textures_, samplers=[G.Sampler(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)] if textures else [],
                accessors=accs, bufferViews=bvs, buffers=[G.Buffer(byteLength=len(blob))], extras=extras or {})
    g.set_binary_blob(bytes(blob)); g.save_binary(path)
