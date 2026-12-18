import bpy, mathutils, sys, math
f=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=f)
ms=[o for o in bpy.data.objects if o.type=='MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active=ms[0]; bpy.ops.object.join(); ms=[bpy.context.view_layer.objects.active]; print('joined',len(ms[0].data.polygons))
pts=[]
o=ms[0]
pts=[o.matrix_world@v.co for i,v in enumerate(o.data.vertices) if i%20==0]
mn=mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx=mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
c=(mn+mx)/2; size=max(mx.x-mn.x,mx.y-mn.y); print('extent',[round(x,2) for x in (mx-mn)])
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=960; sc.render.resolution_y=540
cam=bpy.data.cameras.new('c'); cam.lens=28; cam.clip_start=size*1e-4; cam.clip_end=size*10; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
def shot(loc,tgt,name):
    co.location=loc; co.rotation_euler=(tgt-loc).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=name; bpy.ops.render.render(write_still=True)
shot(c+mathutils.Vector((size*.35,-size*.55,size*.35)),c,'/tmp/pl_air.png')
# street level: eye height ~1.7 m relative to size (tile ~1000 m)
u=size/1000.0
shot(c+mathutils.Vector((0,-size*.08,1.7*u+mn.z-c.z+c.z)),c+mathutils.Vector((0,size*.2,15*u)),'/tmp/pl_street.png')
