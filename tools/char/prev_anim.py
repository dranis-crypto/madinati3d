import bpy, mathutils, sys, math
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc=bpy.context.scene; R=bpy.data.objects['Human.rig']
for tr in R.animation_data.nla_tracks: tr.mute=True
a=bpy.data.actions['idle']; R.animation_data.action=a
try: R.animation_data.action_slot=a.slots[0]
except Exception: pass
sc.frame_set(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 20)
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.device='CPU'; sc.render.resolution_x=720; sc.render.resolution_y=960
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.5,.56,1); w.node_tree.nodes['Background'].inputs[1].default_value=.4
def lamp(n,loc,e,s=1.5):
  l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=s;o=bpy.data.objects.new(n,l);o.location=loc;sc.collection.objects.link(o);d=mathutils.Vector((0,0,1.2))-o.location;o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
lamp('key',(1.6,-2.4,2.4),420);lamp('fill',(-2,-1.5,1.6),120,2.5);lamp('rim',(0.5,2.5,2.2),260)
for o in bpy.data.objects:
    if o.type=='MESH' and o.name=='Human':
        if not any(m.type=='SUBSURF' for m in o.modifiers): o.modifiers.new('s','SUBSURF').levels=1
for name,(x,y,z,tz,lens) in {'front':(0,-3.2,1.05,.98,55),'side':(3.2,0,1.05,.98,55)}.items():
  cam=bpy.data.cameras.new('C');cam.lens=lens;co=bpy.data.objects.new('C',cam);sc.collection.objects.link(co);co.location=(x,y,z);d=mathutils.Vector((0,0,tz))-co.location;co.rotation_euler=d.to_track_quat('-Z','Y').to_euler();sc.camera=co
  sc.render.filepath='/tmp/p3_'+name+'.png';bpy.ops.render.render(write_still=True)
