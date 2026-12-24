import bpy, sys, mathutils
a=sys.argv[sys.argv.index('--')+1:]; src,out,names=a[0],a[1],a[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.render.threads=2; sc.render.resolution_x=400; sc.render.resolution_y=300
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.8,0.85,0.9,1)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3; sun.rotation_euler=(0.6,0.2,0.8); sc.collection.objects.link(sun)
for n in names:
    for o in bpy.data.objects:
        if o.type=='MESH': o.hide_render = not (o.name==n or (o.parent and o.parent.name==n))
    vis=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
    pts=[o.matrix_world@mathutils.Vector(c) for o in vis for c in o.bound_box]
    mn=mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx=mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    c=(mn+mx)/2; r=(mx-mn).length/2
    cam.location=c+mathutils.Vector((1,-1.2,0.6)).normalized()*r*2.6; cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.clip_end=r*20
    sc.render.filepath=out+'_'+n.replace(' ','_')+'.png'; bpy.ops.render.render(write_still=True)
