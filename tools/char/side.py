import bpy, mathutils, sys
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
sc=bpy.context.scene; R=bpy.data.objects['Human.rig']
for tr in R.animation_data.nla_tracks: tr.mute=True
sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=int(__import__('os').environ.get('RX','220')); sc.render.resolution_y=int(__import__('os').environ.get('RY','320'))
cam=bpy.data.cameras.new('c'); cam.lens=45; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
args=sys.argv[sys.argv.index('--')+1:]; name=args[0]; view=args[1]
co.location={'side':(3.4,-0.3,1.1),'back':(0.0,2.6,1.75),'front':(0.3,-3.2,1.2)}[view]
co.rotation_euler=(mathutils.Vector((0,0,.95))-co.location).to_track_quat('-Z','Y').to_euler()
a=bpy.data.actions[name]; R.animation_data.action=a
try: R.animation_data.action_slot=a.slots[0]
except Exception: pass
n=int(a.frame_range[1])
for i in range(8):
    sc.frame_set(1+i*n//8); sc.render.filepath=f'/tmp/sd_{name}_{view}_{i}.png'; bpy.ops.render.render(write_still=True)
