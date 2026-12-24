#!/usr/bin/env python3
"""rechunk.py - split the Madinati3D city tiles into a regular grid of streaming cells.

World coordinates, vertex data and material names are preserved exactly:
  * vertices are copied bit-for-bit (positions, normals, UVs, UV2) - no transform, no re-quantisation;
  * every output primitive keeps the material NAME of its source primitive (main.gd's tk_mat()
    and the road material code key on resource_name), materials are copied verbatim;
  * buildings (b??.glb, which have no NORMAL attribute, so Godot generates normals at import by
    smoothing over identical vertices) are assigned per connected group of triangles, grouped by
    *position-welded* vertices. A group is a superset of the triangles that can share a smoothed
    normal, so Godot regenerates exactly the same normals in the chunk as in the source tile.
    A group whose XZ extent exceeds --max-group metres is split per triangle (reported);
  * ground (g??.glb), road visuals and road collision are split per triangle centroid
    (ground and roads carry explicit normals, so splitting cannot change shading).

Outputs (into --out, e.g. res://world/tokyo/cells/):
  v_<ix>_<iz>.glb   visual cell (cell = --cell metres): nodes "Buildings", "Ground", "Roads_<district>"
  c_<ix>_<iz>.glb   collision cell (cell = --col-cell metres): "Ground"/{"g-colonly","r_<d>-colonly"},
                    "Buildings"/{"b-colonly"}. Godot's scene importer turns every "-colonly" node into a
                    StaticBody3D with a ConcavePolygonShape3D at IMPORT time (no runtime create_trimesh_shape()).
                    The parent node name "Ground" keeps main.gd's tokyo_spawn() test working.
  *.glb.import      import settings matching the source tiles (no auto-LOD, no shadow meshes).
  cells.json        manifest read by world_streamer.gd (AABBs in Godot/glTF world space, sizes, tris).

Usage (read-only on the source dir; writes only into --out):
  python3 -I rechunk.py --src /path/game/world/tokyo --out /path/proj/world/tokyo/cells \
      --cell 250 --col-cell 125 [--districts midtown] [--strip-uv2] [--verify]
Cell index: ix = floor(x / cell), iz = floor(z / cell) (Godot X and Z, metres; origin at world 0,0).
Requires: numpy, scipy, pygltflib.
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time

import numpy as np
from pygltflib import GLTF2, Accessor, Asset, Buffer, BufferView, Image, Mesh, Node, Primitive, Scene, Attributes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
ATTRS = ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0", "TEXCOORD_1", "COLOR_0")

TILE_IMPORT = """[remap]

importer="scene"
importer_version=1
type="PackedScene"

[params]

nodes/root_type=""
nodes/root_name=""
nodes/apply_root_scale=true
nodes/root_scale=1.0
nodes/import_as_skeleton_bones=false
nodes/use_name_suffixes=true
nodes/use_node_type_suffixes=true
meshes/ensure_tangents={tangents}
meshes/generate_lods=false
meshes/create_shadow_meshes=false
meshes/light_baking={baking}
meshes/lightmap_texel_size=0.2
meshes/force_disable_compression=false
skins/use_named_skins=true
animation/import=false
import_script/path=""
materials/extract=0
_subresources={{}}
gltf/naming_version=2
gltf/embedded_image_handling=1
"""


# ----------------------------------------------------------------------------- glTF reading
def read_accessor(g, blob, idx):
    a = g.accessors[idx]
    bv = g.bufferViews[a.bufferView]
    dt = np.dtype(CT[a.componentType])
    n = NC[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    stride = bv.byteStride or dt.itemsize * n
    if a.sparse is not None:
        raise SystemExit("sparse accessors not supported")
    if stride == dt.itemsize * n:
        arr = np.frombuffer(blob, dtype=dt, count=a.count * n, offset=off).reshape(a.count, n)
    else:
        raw = np.frombuffer(blob, dtype=np.uint8, count=stride * (a.count - 1) + dt.itemsize * n, offset=off)
        arr = np.lib.stride_tricks.as_strided(raw, shape=(a.count, dt.itemsize * n), strides=(stride, 1)).copy()
        arr = arr.view(dt).reshape(a.count, n)
    return arr.copy(), a


def load_prims(path):
    """Return (gltf, list of prim dicts) with world-space data. Asserts identity node transforms."""
    g = GLTF2().load(path)
    blob = g.binary_blob()
    prims = []
    for node in g.nodes:
        if node.mesh is None:
            continue
        if node.matrix or node.translation or node.rotation or (node.scale and node.scale != [1, 1, 1]):
            raise SystemExit(f"{path}: node {node.name} has a transform; this tool expects world-space vertices")
        mesh = g.meshes[node.mesh]
        for p in mesh.primitives:
            if p.mode not in (None, 4):
                raise SystemExit(f"{path}: non-triangle primitive")
            d = {"material": p.material, "mesh_name": mesh.name or node.name, "attrs": {}, "norm": {}}
            for k in ATTRS:
                ai = getattr(p.attributes, k, None)
                if ai is None:
                    continue
                arr, acc = read_accessor(g, blob, ai)
                d["attrs"][k] = arr
                d["norm"][k] = (acc.componentType, bool(acc.normalized))
            nv = len(d["attrs"]["POSITION"])
            if p.indices is not None:
                idx, _ = read_accessor(g, blob, p.indices)
                d["idx"] = idx.reshape(-1, 3).astype(np.uint32)
            else:
                d["idx"] = np.arange(nv, dtype=np.uint32).reshape(-1, 3)
            prims.append(d)
    return g, prims


# ----------------------------------------------------------------------------- grouping
def building_groups(prims, max_group):
    """Connected groups over ALL primitives of a tile (a building's facades and roof are different
    materials but share edge positions). Returns per-prim arrays of (group id per triangle) and per-group AABB."""
    pos_all = np.concatenate([p["attrs"]["POSITION"] for p in prims])
    q = np.round(pos_all.astype(np.float64) * 1000.0).astype(np.int64)  # 1 mm weld: superset of exact sharing
    _, weld = np.unique(q, axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    base = 0
    tri_w = []
    for p in prims:
        tri_w.append(weld[p["idx"].astype(np.int64) + base])
        base += len(p["attrs"]["POSITION"])
    tw = np.concatenate(tri_w)  # (T,3) welded vertex ids
    nverts = int(weld.max()) + 1
    rows = np.concatenate([tw[:, 0], tw[:, 1]])
    cols = np.concatenate([tw[:, 1], tw[:, 2]])
    adj = coo_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(nverts, nverts))
    ncomp, lab = connected_components(adj, directed=False)
    tri_lab = lab[tw[:, 0]]
    # group AABB (xz) via welded vertex positions
    wpos = np.zeros((nverts, 3)); wpos[weld] = pos_all
    gmin = np.full((ncomp, 3), np.inf); gmax = np.full((ncomp, 3), -np.inf)
    vlab = lab
    np.minimum.at(gmin, vlab, wpos); np.maximum.at(gmax, vlab, wpos)
    used = np.zeros(ncomp, bool); used[tri_lab] = True
    ext = np.maximum(gmax[:, 0] - gmin[:, 0], gmax[:, 2] - gmin[:, 2])
    big = used & (ext > max_group)
    out = []
    o = 0
    for p in prims:
        n = len(p["idx"])
        out.append(tri_lab[o:o + n]); o += n
    return out, (gmin + gmax) * 0.5, big, int(used.sum())


def cell_of(xz, size):
    return np.floor(xz / size).astype(np.int64)


def tri_centroids(p):
    pos = p["attrs"]["POSITION"]
    return pos[p["idx"]].mean(axis=1)  # (T,3)


def assign(prims, size, groups=None):
    """Return per-prim (T,2) int cell indices."""
    res = []
    for k, p in enumerate(prims):
        c = tri_centroids(p)
        if groups is not None:
            lab, gcen, big, _ = groups
            key = gcen[lab[k]]
            isbig = big[lab[k]]
            key = np.where(isbig[:, None], c, key)
        else:
            key = c
        res.append(np.stack([cell_of(key[:, 0], size), cell_of(key[:, 2], size)], axis=1))
    return res


# ----------------------------------------------------------------------------- glTF writing
class Writer:
    def __init__(self):
        self.g = GLTF2(asset=Asset(generator="madinati3d rechunk.py", version="2.0"))
        self.g.scenes = [Scene(nodes=[])]
        self.g.scene = 0
        self.blob = bytearray()
        self.mat_map = {}

    def _view(self, data, target=None):
        while len(self.blob) % 4:
            self.blob += b"\0"
        off = len(self.blob)
        self.blob += data.tobytes()
        self.g.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=data.nbytes, target=target))
        return len(self.g.bufferViews) - 1

    def accessor(self, arr, kind, ctype, normalized=False, minmax=False, target=34962):
        bv = self._view(np.ascontiguousarray(arr), target)
        acc = Accessor(bufferView=bv, componentType=ctype, count=len(arr), type=kind, normalized=normalized or None)
        if minmax:
            acc.min = arr.min(axis=0).astype(float).tolist(); acc.max = arr.max(axis=0).astype(float).tolist()
        self.g.accessors.append(acc)
        return len(self.g.accessors) - 1

    def material(self, src_g, mi, image_uri):
        """Copy a material (and its textures, as external URIs) once per output file."""
        if mi is None:
            return None
        key = (id(src_g), mi)          # material indices collide between source files
        if key in self.mat_map:
            return self.mat_map[key]
        m = src_g.materials[mi]
        md = m.to_dict() if hasattr(m, "to_dict") else json.loads(m.to_json())
        def fix_tex(t):
            if not isinstance(t, dict) or "index" not in t:
                return
            st = src_g.textures[t["index"]]
            img = src_g.images[st.source]
            self.g.images.append(Image(uri=image_uri(img), name=img.name))
            from pygltflib import Texture, Sampler
            samp = None
            if st.sampler is not None:
                self.g.samplers.append(Sampler(**{k: v for k, v in vars(src_g.samplers[st.sampler]).items()
                                                  if k in ("magFilter", "minFilter", "wrapS", "wrapT")}))
                samp = len(self.g.samplers) - 1
            self.g.textures.append(Texture(source=len(self.g.images) - 1, sampler=samp))
            t["index"] = len(self.g.textures) - 1
        for key in ("normalTexture", "occlusionTexture", "emissiveTexture"):
            fix_tex(md.get(key))
        pbr = md.get("pbrMetallicRoughness") or {}
        for key in ("baseColorTexture", "metallicRoughnessTexture"):
            fix_tex(pbr.get(key))
        from pygltflib import Material
        self.g.materials.append(Material.from_dict(md) if hasattr(Material, "from_dict") else Material(**md))
        self.mat_map[key] = len(self.g.materials) - 1
        return self.mat_map[key]

    def mesh_node(self, name, parts, parent=None, with_material=True):
        """parts: list of (src_gltf, src_prim, tri_mask, image_uri_fn). One output primitive per part."""
        prims = []
        for src_g, p, mask, uri in parts:
            tris = p["idx"][mask]
            used, inv = np.unique(tris.reshape(-1), return_inverse=True)
            nidx = inv.reshape(-1).astype(np.uint32 if len(used) > 65535 else np.uint16)
            at = Attributes()
            for k, arr in p["attrs"].items():
                sub = arr[used]
                ctype, normd = p["norm"][k]
                setattr(at, k, self.accessor(sub, {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[sub.shape[1]],
                                             ctype, normd, minmax=(k == "POSITION")))
            ia = self.accessor(nidx, "SCALAR", 5125 if nidx.dtype == np.uint32 else 5123, target=34963)
            prims.append(Primitive(attributes=at, indices=ia, mode=4,
                                   material=self.material(src_g, p["material"], uri) if with_material else None))
        self.g.meshes.append(Mesh(name=name, primitives=prims))
        self.g.nodes.append(Node(name=name, mesh=len(self.g.meshes) - 1))
        ni = len(self.g.nodes) - 1
        self._attach(ni, parent)
        return ni

    def group_node(self, name, parent=None):
        self.g.nodes.append(Node(name=name, children=[]))
        ni = len(self.g.nodes) - 1
        self._attach(ni, parent)
        return ni

    def _attach(self, ni, parent):
        if parent is None:
            self.g.scenes[0].nodes.append(ni)
        else:
            self.g.nodes[parent].children.append(ni)

    def save(self, path):
        while len(self.blob) % 4:
            self.blob += b"\0"
        self.g.buffers = [Buffer(byteLength=len(self.blob))]
        self.g.set_binary_blob(bytes(self.blob))
        self.g.save_binary(path)


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, help="world/tokyo directory of the game (read only)")
    ap.add_argument("--out", required=True, help="output directory (inside the Godot project, e.g. world/tokyo/cells)")
    ap.add_argument("--res-prefix", default="res://world/tokyo/cells", help="res:// path of --out, written to cells.json")
    ap.add_argument("--cell", type=float, default=250.0)
    ap.add_argument("--col-cell", type=float, default=125.0)
    ap.add_argument("--max-group", type=float, default=375.0, help="building groups wider than this (m) are split per triangle")
    ap.add_argument("--tiles", default="00,01,02,10,11,12,20,21,22")
    ap.add_argument("--districts", default="midtown")
    ap.add_argument("--strip-uv2", action="store_true", help="drop TEXCOORD_1 from city tiles (unused, no lightmaps)")
    ap.add_argument("--no-building-col", action="store_true", help="omit building collision (ground and roads only)")
    ap.add_argument("--verify", action="store_true", help="re-read outputs and check triangles are preserved")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()

    # sources: (kind, gltf, prims, groups-or-None, image_uri_fn)
    rel_src = os.path.relpath(a.src, a.out)
    vis = {}   # cell -> {"Buildings": [...parts], "Ground": [...], "Roads_x": [...]}
    col = {}   # col cell -> {"b": [...], "g": [...], "r_<d>": [...]}
    stats = {"building_groups": 0, "big_groups": 0, "src_tris": {}}
    no_uri = lambda img: None

    def add(target, cells, key, g, p, cellidx):
        for c in np.unique(cellidx, axis=0):
            m = np.all(cellidx == c, axis=1)
            target.setdefault((int(c[0]), int(c[1])), {}).setdefault(key, []).append((g, p, m, None))

    for t in a.tiles.split(","):
        for kind in ("b", "g"):
            path = os.path.join(a.src, f"{kind}{t}.glb")
            if not os.path.exists(path):
                continue
            g, prims = load_prims(path)
            if a.strip_uv2:
                for p in prims:
                    p["attrs"].pop("TEXCOORD_1", None)
            stats["src_tris"][f"{kind}{t}"] = int(sum(len(p["idx"]) for p in prims))
            if kind == "b":
                groups = building_groups(prims, a.max_group)
                stats["building_groups"] += groups[3]; stats["big_groups"] += int(groups[2].sum())
                vc = assign(prims, a.cell, groups); cc = assign(prims, a.col_cell, groups)
                for p, v, c in zip(prims, vc, cc):
                    add(vis, v, "Buildings", g, p, v)
                    if not a.no_building_col:
                        add(col, c, "b", g, p, c)
            else:
                vc = assign(prims, a.cell); cc = assign(prims, a.col_cell)
                for p, v, c in zip(prims, vc, cc):
                    add(vis, v, "Ground", g, p, v); add(col, c, "g", g, p, c)
            print(f"  read {kind}{t}: {stats['src_tris'][kind + t]} tris  ({time.time() - t0:.1f}s)", flush=True)

    for d in [x for x in a.districts.split(",") if x]:
        rdir = os.path.join(a.src, "roads")
        path = os.path.join(rdir, f"{d}_roads.glb")
        if os.path.exists(path):
            g, prims = load_prims(path)
            stats["src_tris"][f"{d}_roads"] = int(sum(len(p["idx"]) for p in prims))
            def uri(img, d=d, g=g):
                # Godot extracted the embedded images next to the glb as <glb>_<image name>.<ext>; reference them
                # so all cells share ONE texture resource each (embedding would duplicate the JPEGs in every cell)
                for ext in (".jpg", ".png"):
                    f = f"{d}_roads_{img.name}{ext}"
                    if os.path.exists(os.path.join(rdir, f)):
                        return os.path.relpath(os.path.join(rdir, f), a.out).replace(os.sep, "/")
                raise SystemExit(f"extracted image for {img.name} not found in {rdir}")
            for p in prims:
                v = assign([p], a.cell)[0]
                for c in np.unique(v, axis=0):
                    m = np.all(v == c, axis=1)
                    vis.setdefault((int(c[0]), int(c[1])), {}).setdefault("Roads_" + d, []).append((g, p, m, uri))
        cpath = os.path.join(rdir, f"{d}_roads_col.glb")
        if os.path.exists(cpath):
            g, prims = load_prims(cpath)
            stats["src_tris"][f"{d}_roads_col"] = int(sum(len(p["idx"]) for p in prims))
            for p in prims:
                c = assign([p], a.col_cell)[0]
                add(col, c, "r_" + d, g, p, c)

    manifest = {"format": 1, "cell": a.cell, "col_cell": a.col_cell, "visual": [], "collision": []}

    def aabb(parts):
        lo = np.full(3, np.inf); hi = np.full(3, -np.inf)
        for _, p, m, _ in parts:
            pos = p["attrs"]["POSITION"][np.unique(p["idx"][m].reshape(-1))]
            lo = np.minimum(lo, pos.min(0)); hi = np.maximum(hi, pos.max(0))
        return lo, hi

    for (ix, iz), groups in sorted(vis.items()):
        w = Writer(); lo = np.full(3, np.inf); hi = np.full(3, -np.inf); tris = {}
        for name in sorted(groups):
            parts = groups[name]
            fixed = [(g, p, m, u or no_uri) for g, p, m, u in parts]
            w.mesh_node(name, fixed)
            l, h = aabb(parts); lo = np.minimum(lo, l); hi = np.maximum(hi, h)
            tris[name] = int(sum(m.sum() for _, _, m, _ in parts))
        fn = f"v_{ix}_{iz}.glb"
        w.save(os.path.join(a.out, fn))
        with open(os.path.join(a.out, fn + ".import"), "w") as f:
            f.write(TILE_IMPORT.format(tangents="false", baking=1))
        manifest["visual"].append({"id": [ix, iz], "path": f"{a.res_prefix}/{fn}", "aabb": lo.tolist() + hi.tolist(),
                                   "tris": tris, "bytes": os.path.getsize(os.path.join(a.out, fn))})

    for (ix, iz), groups in sorted(col.items()):
        w = Writer(); lo = np.full(3, np.inf); hi = np.full(3, -np.inf); tris = 0
        gnode = bnode = None
        for name in sorted(groups):
            parts = [(g, p, m, no_uri) for g, p, m, _ in groups[name]]
            if name == "b":
                bnode = bnode if bnode is not None else w.group_node("Buildings")
                parent = bnode
            else:
                gnode = gnode if gnode is not None else w.group_node("Ground")
                parent = gnode
            # strip everything but POSITION for collision meshes (smaller files, faster import)
            slim = []
            for g, p, m, u in parts:
                q = dict(p); q["attrs"] = {"POSITION": p["attrs"]["POSITION"]}; q["norm"] = {"POSITION": p["norm"]["POSITION"]}
                slim.append((g, q, m, u))
            w.mesh_node(name + "-colonly", slim, parent=parent, with_material=False)
            l, h = aabb(parts); lo = np.minimum(lo, l); hi = np.maximum(hi, h)
            tris += int(sum(m.sum() for _, _, m, _ in parts))
        fn = f"c_{ix}_{iz}.glb"
        w.save(os.path.join(a.out, fn))
        with open(os.path.join(a.out, fn + ".import"), "w") as f:
            f.write(TILE_IMPORT.format(tangents="false", baking=0))
        manifest["collision"].append({"id": [ix, iz], "path": f"{a.res_prefix}/{fn}", "aabb": lo.tolist() + hi.tolist(),
                                      "tris": tris, "bytes": os.path.getsize(os.path.join(a.out, fn))})

    manifest["stats"] = stats
    with open(os.path.join(a.out, "cells.json"), "w") as f:
        json.dump(manifest, f, indent=0)
    vt = sum(sum(c["tris"].values()) for c in manifest["visual"])
    print(f"visual cells: {len(manifest['visual'])}  tris {vt}  MB {sum(c['bytes'] for c in manifest['visual'])/1e6:.1f}")
    print(f"collision cells: {len(manifest['collision'])}  tris {sum(c['tris'] for c in manifest['collision'])}"
          f"  MB {sum(c['bytes'] for c in manifest['collision'])/1e6:.1f}")
    print(f"building groups: {stats['building_groups']} (split per triangle: {stats['big_groups']})  time {time.time()-t0:.1f}s")
    if a.verify:
        verify(a, manifest)


def tri_hash(pos, idx):
    """Order-independent multiset hash of triangles by exact vertex bits (rotation-normalised)."""
    t = pos[idx]  # (T,3,3) float32
    b = t.view(np.uint32).reshape(len(t), 9)
    # rotate each triangle so the smallest vertex key comes first (keeps winding)
    keys = b.reshape(-1, 3, 3)
    k0 = keys[:, :, 0].astype(np.uint64) << 32 | keys[:, :, 1].astype(np.uint64)
    r = np.argmin(k0, axis=1)
    rows = np.arange(len(t))
    rot = np.stack([keys[rows, (r + i) % 3] for i in range(3)], axis=1).reshape(len(t), 9)
    rot = rot[np.lexsort(rot.T[::-1])]
    return hashlib.sha1(rot.tobytes()).hexdigest()


def verify(a, manifest):
    """Per material name: the multiset of triangles (exact float bits, winding kept) over all visual cells
    must equal the multiset over all source tiles. Collision: triangle counts per kind."""
    print("verify ...", flush=True)
    def collect(paths, by="material"):
        acc = {}
        for path in paths:
            g, prims = load_prims(path)
            for p in prims:
                name = g.materials[p["material"]].name if p["material"] is not None else "<none>"
                acc.setdefault(name, []).append(p["attrs"]["POSITION"][p["idx"]])
        return {k: np.concatenate(v) for k, v in acc.items()}
    def hashes(acc):
        out = {}
        for k, t in acc.items():
            flat = t.reshape(-1, 3)
            idx = np.arange(len(flat)).reshape(-1, 3)
            out[k] = (len(t), tri_hash(flat, idx))
        return out
    srcs = [os.path.join(a.src, f"{k}{t}.glb") for t in a.tiles.split(",") for k in ("b", "g")]
    srcs = [s for s in srcs if os.path.exists(s)]
    srcs += [os.path.join(a.src, "roads", f"{d}_roads.glb") for d in a.districts.split(",") if d]
    outs = [os.path.join(a.out, os.path.basename(c["path"])) for c in manifest["visual"]]
    hs, ho = hashes(collect(srcs)), hashes(collect(outs))
    ok = True
    for k in sorted(set(hs) | set(ho)):
        same = hs.get(k) == ho.get(k)
        ok &= same
        print(f"  {k:14s} src {hs.get(k, (0,))[0]:8d}  cells {ho.get(k, (0,))[0]:8d}  {'OK' if same else 'MISMATCH'}")
    ct = sum(c["tris"] for c in manifest["collision"])
    exp = sum(v for k, v in manifest["stats"]["src_tris"].items() if not k.endswith("_roads"))
    if a.no_building_col:
        exp -= sum(v for k, v in manifest["stats"]["src_tris"].items() if k.startswith("b"))
    print(f"  collision tris {ct} expected {exp} {'OK' if ct == exp else 'MISMATCH'}")
    ok &= ct == exp
    print("VERIFY", "PASSED" if ok else "FAILED")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
