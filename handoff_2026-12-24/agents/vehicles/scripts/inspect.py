import bpy, sys, mathutils
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
tot=0
for o in bpy.data.objects:
    tris=0
    if o.type=='MESH':
        tris=sum(len(pl.vertices)-2 for pl in o.data.polygons); tot+=tris
    bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box] if o.type=='MESH' else []
    mn=[min(v[i] for v in bb) for i in range(3)] if bb else None
    mx=[max(v[i] for v in bb) for i in range(3)] if bb else None
    print(o.name,o.type,'parent=',o.parent.name if o.parent else None,'loc=',tuple(round(x,3) for x in o.matrix_world.translation),'tris=',tris,'bb=',[round(x,2) for x in mn] if mn else '', [round(x,2) for x in mx] if mx else '')
print('TOTAL tris',tot)
for i in bpy.data.images: print('IMG',i.name,i.size[:])
for m in bpy.data.materials: print('MAT',m.name)
