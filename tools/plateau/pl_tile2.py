# PLATEAU LOD2 OBJ tile (MLIT Japan, CC BY 4.0) -> light game tile: merged flat walls, our facade materials, origin-shifted metres
import bpy, bmesh, sys, json, os, numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; src, out = A[0], A[1]
OP = '/home/claude/plateau/origin.json'
FAC = [('F001', 24), ('F006', 30), ('F017', 22), ('F021A', 20), ('F022A', 20), ('F023A', 22), ('F024A', 22), ('F025A', 22)]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; me = o.data
n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
if not os.path.exists(OP):
    json.dump({'x': float((co[:, 0].min() + co[:, 0].max()) / 2), 'y': float((co[:, 1].min() + co[:, 1].max()) / 2), 'z': float(co[:, 2].min())}, open(OP, 'w'))
ORG = json.load(open(OP))
me.transform(Matrix.Translation(Vector((-ORG['x'], -ORG['y'], -ORG['z']))))
f0 = len(me.polygons)
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02)
bmesh.ops.dissolve_limit(bm, angle_limit=0.035, verts=bm.verts, edges=bm.edges, delimit={'NORMAL'})
bm.normal_update()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.7], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(me); bm.free()
me.materials.clear()
for nm, _ in FAC: me.materials.append(bpy.data.materials.get(nm) or bpy.data.materials.new(nm))
me.materials.append(bpy.data.materials.new('Roof'))
# buildings = connected parts (union-find over shared vertices)
P = len(me.polygons); ls_ = np.empty(P, int); lt = np.empty(P, int); me.polygons.foreach_get('loop_start', ls_); me.polygons.foreach_get('loop_total', lt)
L = len(me.loops); lv = np.empty(L, int); me.loops.foreach_get('vertex_index', lv)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
pid = np.repeat(np.arange(P), lt)
g = coo_matrix((np.ones(L), (pid, lv)), shape=(P, len(me.vertices))).tocsr()
_, vlab = connected_components((g.T @ g), directed=False)       # vertex graph via shared faces
plab = vlab[lv[ls_]]
nrm = np.empty(P * 3); me.polygons.foreach_get('normal', nrm); nrm = nrm.reshape(-1, 3)
cen = np.empty(P * 3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
nb = plab.max() + 1
zmin = np.full(nb, 1e9); zmax = np.full(nb, -1e9); np.minimum.at(zmin, plab, cen[:, 2]); np.maximum.at(zmax, plab, cen[:, 2])
cx = np.zeros(nb); np.add.at(cx, plab, cen[:, 0]); cnt = np.bincount(plab, minlength=nb); cx /= np.maximum(cnt, 1)
h = (zmax - zmin)
rng = (np.abs((cx * 7.31).astype(np.int64) * 2654435761) % 1000003)
fac = np.where(h > 9, rng % len(FAC), 3 + rng % 2)
wall = np.abs(nrm[:, 2]) < 0.35
mi = np.where(wall, fac[plab], len(FAC)); me.polygons.foreach_set('material_index', mi.astype(np.int32))
# UVs: walls by their own horizontal direction, roofs from above
t = np.cross(np.array([0, 0, 1.0]), nrm); tl = np.linalg.norm(t, axis=1, keepdims=True); t = np.where(tl > 1e-6, t / np.maximum(tl, 1e-9), np.array([1.0, 0, 0]))
W = np.array([w for _, w in FAC] + [8.0])[mi]
pv = co[lv]; lp = pid
u = np.where(wall[lp], (pv * t[lp]).sum(1) / W[lp], pv[:, 0] / 8.0)
v = np.where(wall[lp], pv[:, 2] / W[lp], pv[:, 1] / 8.0)
uvl = me.uv_layers.new(name='UV'); uvl.data.foreach_set('uv', np.stack([u, v], 1).ravel())
me.polygons.foreach_set('use_smooth', np.zeros(P, bool))
mn = co.min(0); mx = co.max(0)
print('TILE', os.path.basename(src)[:8], 'faces', f0, '->', P, 'buildings', nb, 'min', mn.round(), 'max', mx.round())
json.dump({'min': mn.tolist(), 'max': mx.tolist(), 'faces': P}, open(out.replace('.glb', '.json'), 'w'))
o.name = 'Buildings'
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_materials='EXPORT', export_normals=False)
print('SIZE', os.path.getsize(out) // 1024, 'KB')
