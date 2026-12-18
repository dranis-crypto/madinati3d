import bpy, sys, mathutils
N, clip, view = sys.argv[sys.argv.index('--') + 1:][:3]
bpy.ops.wm.open_mainfile(filepath=f'/home/claude/rb/work/rbt_{N}.blend')
sc = bpy.context.scene; R = bpy.data.objects['Rig']
sc.render.engine = 'BLENDER_EEVEE' if '--eevee' in sys.argv else 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 300; sc.render.resolution_y = 460
cam = bpy.data.cameras.new('c'); cam.lens = 50; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = {'side': (3.6, 0, 1.0), 'front': (0.0, -3.8, 1.0), 'q': (2.2, -3.0, 1.2)}[view]
co.rotation_euler = (mathutils.Vector((0, 0, .9)) - co.location).to_track_quat('-Z', 'Y').to_euler()
a = bpy.data.actions[clip]; R.animation_data.action = a
try: R.animation_data.action_slot = a.slots[0]
except Exception: pass
n = int(a.frame_range[1]); k = int(sys.argv[sys.argv.index('--') + 4]) if len(sys.argv) > sys.argv.index('--') + 4 else 4
for i in range(k):
    sc.frame_set(int(a.frame_range[0]) + 10 + i * (n - 10) // k); sc.render.filepath = f'/tmp/rbp_{N}_{clip}_{view}_{i}.png'; bpy.ops.render.render(write_still=True)
