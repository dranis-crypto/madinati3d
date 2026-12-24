#!/usr/bin/env python3
"""glbstat.py - quick structural stats for glTF binary files (read-only).

Usage: python3 -I glbstat.py file1.glb [file2.glb ...]
Prints per file: nodes, meshes, primitives, materials, attribute sets, vertex and
triangle counts, world AABB (Y-up, glTF space), node transforms present.
"""
import sys
import numpy as np
from pygltflib import GLTF2

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def stat(path):
    g = GLTF2().load(path)
    tris = verts = prims = 0
    attrs = set()
    lo = np.full(3, np.inf); hi = np.full(3, -np.inf)
    mats = [m.name for m in g.materials]
    xf = 0
    for n in g.nodes:
        if n.matrix or n.translation or n.rotation or n.scale:
            xf += 1
    per_mat = {}
    for m in g.meshes:
        for p in m.primitives:
            prims += 1
            a = p.attributes
            attrs.add(tuple(k for k, v in vars(a).items() if v is not None))
            pa = g.accessors[a.POSITION]
            verts += pa.count
            lo = np.minimum(lo, pa.min); hi = np.maximum(hi, pa.max)
            t = (g.accessors[p.indices].count if p.indices is not None else pa.count) // 3
            tris += t
            mn = mats[p.material] if p.material is not None else "<none>"
            per_mat[mn] = per_mat.get(mn, 0) + t
    print(f"{path}: nodes={len(g.nodes)} (with transform {xf}) meshes={len(g.meshes)} prims={prims} "
          f"verts={verts} tris={tris} images={len(g.images)}")
    print(f"   aabb min={np.round(lo,1).tolist()} max={np.round(hi,1).tolist()}")
    print(f"   attrs={sorted(attrs)}")
    print(f"   materials={per_mat}")
    if xf:
        for n in g.nodes[:5]:
            print("   node", n.name, n.translation, n.rotation, n.scale, n.matrix, n.mesh, n.children[:5])


if __name__ == "__main__":
    for f in sys.argv[1:]:
        stat(f)
