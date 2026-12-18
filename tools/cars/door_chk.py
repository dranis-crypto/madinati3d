import bpy, mathutils, math
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/godot/game/models/car_logan.glb')
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=640; sc.render.resolution_y=400
d=bpy.data.objects['Door_FL']
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(5.0,-2.5,1.6); co.rotation_euler=(mathutils.Vector((0,0,0.7))-co.location).to_track_quat('-Z','Y').to_euler()
for k,a in enumerate((0,65)):
    d.rotation_mode='XYZ'; d.rotation_euler=(0,0,math.radians(a)); sc.render.filepath=f'/tmp/door_{k}.png'; bpy.ops.render.render(write_still=True)
