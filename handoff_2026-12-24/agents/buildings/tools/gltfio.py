# minimal GLB reader: returns per-primitive (material name, positions, normals, uvs, indices) in glTF coords
import numpy as np, pygltflib
_CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def _acc(g, blob, i):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]
    dt = _CT[a.componentType]; n = _NC[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    stride = bv.byteStride or n * np.dtype(dt).itemsize
    if stride == n * np.dtype(dt).itemsize:
        return np.frombuffer(blob, dt, a.count * n, off).reshape(a.count, n) if n > 1 else np.frombuffer(blob, dt, a.count, off)
    raw = np.frombuffer(blob, np.uint8, stride * (a.count - 1) + n * np.dtype(dt).itemsize, off)
    out = np.lib.stride_tricks.as_strided(raw.view(np.uint8), (a.count, n * np.dtype(dt).itemsize), (stride, 1)).copy().view(dt)
    return out.reshape(a.count, n)
def read_glb(path):
    g = pygltflib.GLTF2().load(path); blob = g.binary_blob()
    prims = []
    for ni, node in enumerate(g.nodes):
        if node.mesh is None: continue
        if node.matrix or node.translation or node.rotation or node.scale:
            if node.matrix and node.matrix != [1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1] or node.translation not in (None, [0,0,0]) or node.rotation not in (None, [0,0,0,1]) or node.scale not in (None, [1,1,1]):
                print('WARNING node transform', node.name, node.matrix, node.translation, node.rotation, node.scale)
        for p in g.meshes[node.mesh].primitives:
            mat = g.materials[p.material].name if p.material is not None else None
            P = _acc(g, blob, p.attributes.POSITION).astype(np.float64)
            N = _acc(g, blob, p.attributes.NORMAL) if p.attributes.NORMAL is not None else None
            UV = _acc(g, blob, p.attributes.TEXCOORD_0) if p.attributes.TEXCOORD_0 is not None else None
            I = _acc(g, blob, p.indices).astype(np.int64).reshape(-1, 3) if p.indices is not None else np.arange(len(P)).reshape(-1, 3)
            prims.append(dict(node=node.name, mat=mat, P=P, N=N, UV=UV, I=I))
    return prims
