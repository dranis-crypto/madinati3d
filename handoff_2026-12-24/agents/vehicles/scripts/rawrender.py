import bpy, sys, mathutils, math
a=sys.argv[sys.argv.index('--')+1:]; src,out=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ms=[o for o in bpy.data.objects if o.type=='MESH']
pts=[o.matrix_world@mathutils.Vector(c) for o in ms for c in o.bound_box]
mn=mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx=mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
c=(mn+mx)/2; r=(mx-mn).length/2
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'; sc.render.threads=2
try: sc.cycles.use_denoising=True
except: pass
sc.render.resolution_x=640; sc.render.resolution_y=400; sc.render.filepath=out
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.8,0.85,0.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.lens=50; cam.data.clip_end=r*20; cam.data.clip_start=r*0.01
d=mathutils.Vector((1.0,-1.3,0.7)).normalized()*r*3.0
cam.location=c+d; cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3; sun.rotation_euler=(0.6,0.2,0.8); sc.collection.objects.link(sun)
bpy.ops.render.render(write_still=True)
