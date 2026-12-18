import bpy,sys,math,mathutils,addon_utils
addon_utils.enable('bl_ext.user_default.mpfb',default_set=True)
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2]);bpy.data.objects['Human.high-poly'].hide_render=False
out=sys.argv[-1]
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=40;sc.cycles.device='CPU';sc.render.resolution_x=720;sc.render.resolution_y=960
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Punchy';sc.view_settings.exposure=-0.2;sc.cycles.samples=64
w=bpy.data.worlds.new('W');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.45,.5,.56,1);bg.inputs[1].default_value=.35
def lamp(n,loc,e,s=1.5):
  l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=s;o=bpy.data.objects.new(n,l);o.location=loc;sc.collection.objects.link(o);d=mathutils.Vector((0,0,1.2))-o.location;o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
lamp('key',(1.6,-2.4,2.4),420);lamp('fill',(-2,-1.5,1.6),120,2.5);lamp('rim',(0.5,2.5,2.2),260)
for side,(x,y,f) in {'front':(0,-3.1,'f'),'side':(3.1,0,'s')}.items():
  cam=bpy.data.cameras.new('C');cam.lens=55;co=bpy.data.objects.new('C',cam);sc.collection.objects.link(co);co.location=(x*1.0,y*1.0,1.05);d=mathutils.Vector((0,0,.98))-co.location;co.rotation_euler=d.to_track_quat('-Z','Y').to_euler();sc.camera=co
  sc.render.filepath=out+'_'+side+'.png';bpy.ops.render.render(write_still=True)
