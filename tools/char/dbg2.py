import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R=bpy.data.objects['Human.rig']; sc=bpy.context.scene
for tr in R.animation_data.nla_tracks: tr.mute=True
a=bpy.data.actions['walk']; R.animation_data.action=a
try: R.animation_data.action_slot=a.slots[0]
except Exception: pass
sc.frame_set(1)
for b in ('upperarm_l','lowerarm_l','hand_l','clavicle_l'):
    pb=R.pose.bones[b]; d=(pb.tail-pb.head).normalized(); print('T',b,[round(x,2) for x in d])
bpy.ops.import_anim.bvh(filepath='/home/claude/mocap/cmu-mocap/data/016/16_15.bvh', global_scale=0.056, axis_forward='-Z', axis_up='Y', use_fps_scale=False)
S=bpy.context.active_object; sc.frame_set(1+30*4)
lr=(S.matrix_world@S.pose.bones['LeftUpLeg'].head)-(S.matrix_world@S.pose.bones['RightUpLeg'].head); print('S left',[round(x,2) for x in lr])
for b in ('LeftArm','LeftForeArm','LeftHand','LeftShoulder'):
    pb=S.pose.bones[b]; d=(S.matrix_world.to_3x3()@(pb.tail-pb.head)).normalized(); print('S',b,[round(x,2) for x in d], 'len',round((pb.tail-pb.head).length,3))
print([b.name for b in S.data.bones])
