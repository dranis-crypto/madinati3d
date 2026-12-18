import bpy, mathutils, sys
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc=bpy.context.scene; R=bpy.data.objects['Human.rig']
for tr in R.animation_data.nla_tracks: tr.mute=True
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=300; sc.render.resolution_y=400
cam=bpy.data.cameras.new('c'); cam.lens=35; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(0.0,2.6,1.75); co.rotation_euler=(mathutils.Vector((0,0,1.0))-co.location).to_track_quat('-Z','Y').to_euler()
for o in bpy.data.objects:
    if o.name.startswith(('gbody','Guitar','Strap','Headstock','Neck')) or 'Guitar' in o.name: o.hide_render=True
names=sys.argv[sys.argv.index('--')+1:]
for name in names:
    a=bpy.data.actions[name]; R.animation_data.action=a
    try: R.animation_data.action_slot=a.slots[0]
    except Exception: pass
    n=int(a.frame_range[1])
    for i in range(8):
        sc.frame_set(1+i*n//8); sc.render.filepath=f'/tmp/b2_{name}_{i}.png'; bpy.ops.render.render(write_still=True)
