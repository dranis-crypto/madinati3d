import bpy, sys
N = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.open_mainfile(filepath=f'/home/claude/rb/work/rb_{N}.blend')
R = bpy.data.objects['Rig']
for tr in R.animation_data.nla_tracks: tr.mute = False
R.animation_data.action = None
bpy.ops.export_scene.gltf(filepath=f'/home/claude/godot/game/models/rb_{N}.glb', export_format='GLB', export_animation_mode='NLA_TRACKS',
                          export_image_format='AUTO', export_yup=True, export_apply=False, export_force_sampling=True, export_optimize_animation_size=True)
print('DONE')
