import bpy, mathutils
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc=bpy.context.scene; R=bpy.data.objects['Human.rig']
for tr in R.animation_data.nla_tracks: tr.mute=True
for o in bpy.data.objects:
    if o.name in ('Guitar','Strap'): o.hide_render=True
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'
sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=3.0
sc.render.resolution_x=360; sc.render.resolution_y=420
cam=bpy.data.cameras.new('c'); cam.lens=85; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
for name in ('idle','walk','run'):
    a=bpy.data.actions[name]; R.animation_data.action=a
    try: R.animation_data.action_slot=a.slots[0]
    except Exception: pass
    n=int(a.frame_range[1])
    for i,(f,loc) in enumerate(((1,(0.6,1.6,1.05)),(1+n//2,(0.6,-1.6,1.05)))):
        sc.frame_set(f); co.location=loc; co.rotation_euler=(mathutils.Vector((0,0,0.95))-co.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=f'/tmp/hd_{name}_{i}.png'; bpy.ops.render.render(write_still=True)
