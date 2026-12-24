import bpy, sys, math
from mathutils import Vector
glb, out, z, d = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
cam = bpy.data.cameras.new('c'); cam.lens = 50; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co)
tgt = Vector((0, 0, z)); v = Vector((-0.8, -1.6, 0.25)).normalized()
co.location = tgt + v * d; co.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 3.5; so = bpy.data.objects.new('s', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(50), 0, math.radians(-35))
w = bpy.data.worlds.new('w'); sc.world = w; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.65, 0.8, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x = 600; sc.render.resolution_y = 600
sc.view_settings.view_transform = 'AgX'; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
