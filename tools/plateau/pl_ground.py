import bpy, bmesh, sys, json, os, numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; src, out = A[0], A[1]
ORG = json.load(open('/home/claude/plateau/origin.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; me = o.data
me.transform(Matrix.Translation(Vector((-ORG['x'], -ORG['y'], -ORG['z']))))
f0 = len(me.polygons)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.05)
bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts, edges=bm.edges); bmesh.ops.triangulate(bm, faces=bm.faces)
bm.to_mesh(me); bm.free()
me.materials.clear(); me.materials.append(bpy.data.materials.new('Ground'))
L = len(me.loops); lv = np.empty(L, int); me.loops.foreach_get('vertex_index', lv)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
uvl = me.uv_layers.new(name='UV'); uvl.data.foreach_set('uv', (co[lv][:, :2] / 6.0).ravel())
o.name = 'Ground'
print('GROUND', os.path.basename(src)[:8], f0, '->', len(me.polygons), 'z', co[:, 2].min().round(1), co[:, 2].max().round(1))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_materials='EXPORT', export_normals=True)
