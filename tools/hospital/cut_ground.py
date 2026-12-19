import bpy, bmesh, glob, mathutils
X0, X1, Y0, Y1 = 28 - 38 + 0.3, 28 + 38 - 0.3, 150 - 39 + 0.3, 150 + 39 - 0.3      # map coords, a little inside the slab edge
f = '/home/claude/godot/game/world/tokyo/g11.glb'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    n0 = len(bm.faces)
    for (co, no) in (((X0, 0, 0), (1, 0, 0)), ((X1, 0, 0), (1, 0, 0)), ((0, Y0, 0), (0, 1, 0)), ((0, Y1, 0), (0, 1, 0))):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    dead = [fc for fc in bm.faces if X0 < fc.calc_center_median().x < X1 and Y0 < fc.calc_center_median().y < Y1]
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data)
    print('CUT faces', n0, '->', len(bm.faces), 'removed', len(dead))
bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', export_materials='EXPORT')
