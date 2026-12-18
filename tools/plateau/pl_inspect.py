import bpy, mathutils, sys
f=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=f)
ms=[o for o in bpy.data.objects if o.type=='MESH']
mn=[1e18]*3;mx=[-1e18]*3;tot=0
for o in ms:
    tot+=len(o.data.polygons)
    for c in o.bound_box:
        v=o.matrix_world@mathutils.Vector(c)
        for i in range(3): mn[i]=min(mn[i],v[i]); mx[i]=max(mx[i],v[i])
print('objs',len(ms),'faces',tot,'mats',len(bpy.data.materials),'imgs',len(bpy.data.images),[ (i.name,i.size[:]) for i in list(bpy.data.images)[:3]])
print('min',[round(x,1) for x in mn],'max',[round(x,1) for x in mx])
print([o.name for o in ms[:5]], [round(x,3) for x in ms[0].scale])
