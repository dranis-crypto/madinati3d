import bpy, mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc=bpy.context.scene; R=bpy.data.objects['Human.rig']
for tr in R.animation_data.nla_tracks: tr.mute=True
sc.render.engine='BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_WORKBENCH'
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=240; sc.render.resolution_y=360
cam=bpy.data.cameras.new('c'); cam.lens=50; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(0.25,3.6,1.9); co.rotation_euler=(mathutils.Vector((0,0,.95))-co.location).to_track_quat('-Z','Y').to_euler()
for name in ('walk','run'):
    a=bpy.data.actions[name]; R.animation_data.action=a
    try: R.animation_data.action_slot=a.slots[0]
    except Exception: pass
    n=int(a.frame_range[1])
    for i in range(4):
        sc.frame_set(1+i*n//4); sc.render.filepath=f'/tmp/bh_{name}_{i}.png'; bpy.ops.render.render(write_still=True)
