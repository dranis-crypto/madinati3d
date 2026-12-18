import bpy, mathutils, sys
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc=bpy.context.scene; R=bpy.data.objects['Human.rig']
for tr in R.animation_data.nla_tracks: tr.mute=True
for o in bpy.data.objects:
    if o.name in ('Guitar','Strap'): o.hide_render=True
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=360; sc.render.resolution_y=360
cam=bpy.data.cameras.new('c'); cam.lens=60; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
for name in ('walk','run','idle'):
    a=bpy.data.actions[name]; R.animation_data.action=a
    try: R.animation_data.action_slot=a.slots[0]
    except Exception: pass
    n=int(a.frame_range[1])
    for v,loc in (('back',(0.6,1.6,1.7)),('front',(0.6,-1.6,1.6))):
        co.location=loc; co.rotation_euler=(mathutils.Vector((0,0,1.35))-co.location).to_track_quat('-Z','Y').to_euler()
        for i in range(3):
            sc.frame_set(1+i*n//3); sc.render.filepath=f'/tmp/sh_{name}_{v}_{i}.png'; bpy.ops.render.render(write_still=True)
