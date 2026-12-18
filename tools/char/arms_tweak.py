import bpy, math
from mathutils import Quaternion, Matrix
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R=bpy.data.objects['Human.rig']; sc=bpy.context.scene
# drop the unused run candidate
for tr in list(R.animation_data.nla_tracks):
    if tr.name=='run2': R.animation_data.nla_tracks.remove(tr)
if 'run2' in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions['run2'])
for tr in R.animation_data.nla_tracks: tr.mute=True
bpy.context.view_layer.objects.active=R; bpy.ops.object.mode_set(mode='POSE')
for name,deg in (('walk',7.0),('run',5.0)):
    a=bpy.data.actions[name]; R.animation_data.action=a
    try: R.animation_data.action_slot=a.slots[0]
    except Exception: pass
    n=int(a.frame_range[1]); keys={}
    for f in range(1,n+1):
        sc.frame_set(f)
        for s,sx in (('l',1),('r',-1)):
            pb=R.pose.bones['upperarm_'+s]; M=pb.matrix.copy()
            rot=Quaternion((0,1,0),math.radians(sx*deg))@M.to_quaternion()   # swing the arm out from the torso
            pb.matrix=Matrix.Translation(M.translation)@rot.to_matrix().to_4x4(); bpy.context.view_layer.update()
            keys[(f,s)]=pb.rotation_quaternion.copy()
    for (f,s),q in keys.items():
        pb=R.pose.bones['upperarm_'+s]; pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=f)
bpy.ops.object.mode_set(mode='OBJECT'); R.animation_data.action=None
for tr in R.animation_data.nla_tracks: tr.mute=False
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend'); print('DONE')
