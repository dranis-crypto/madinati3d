import bpy, mathutils, sys
NAMES=['r_09_01','r_09_06','r_35_17','r_02_03','r_16_35','i_111','i_113']
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/cand.blend')
sc=bpy.context.scene; RIG=bpy.data.objects['Human.rig']
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='MATERIAL'
sc.render.resolution_x=360; sc.render.resolution_y=480
cam=bpy.data.cameras.new('c'); cam.lens=50; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=tuple(map(float,sys.argv[-1].split(','))); co.rotation_euler=(mathutils.Vector((0,0,.95))-co.location).to_track_quat('-Z','Y').to_euler()
RIG.animation_data_create()
for tr in RIG.animation_data.nla_tracks: tr.mute=True
for name in NAMES:
    a=bpy.data.actions[name]; RIG.animation_data.action=a
    try: RIG.animation_data.action_slot=a.slots[0]
    except Exception: pass
    n=int(a.frame_range[1])
    for i,f in enumerate([1, n//4+1, n//2+1, 3*n//4+1]):
        sc.frame_set(f); sc.render.filepath=f'/tmp/an_{name}_{i}.png'; bpy.ops.render.render(write_still=True)
