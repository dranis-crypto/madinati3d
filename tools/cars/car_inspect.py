import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/cars/logan_src/source/dacia_logan.glb')
import mathutils
for o in bpy.data.objects:
    if o.type=='MESH':
        bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box];mn=[min(v[i] for v in bb) for i in range(3)];mx=[max(v[i] for v in bb) for i in range(3)]
        print('MESH',o.name,len(o.data.polygons),[m.name for m in o.data.materials][:6],[round(x,2) for x in mn],[round(x,2) for x in mx], o.parent.name if o.parent else '')
    else: print(o.type,o.name,[round(x,3) for x in o.scale])
