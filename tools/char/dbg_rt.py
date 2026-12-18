import bpy, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R=bpy.data.objects['Human.rig']; sc=bpy.context.scene
for tr in R.animation_data.nla_tracks: tr.mute=True
for n in ('walk','idle'):
    a=bpy.data.actions[n]; R.animation_data.action=a
    try: R.animation_data.action_slot=a.slots[0]
    except Exception: pass
    sc.frame_set(1)
    pb=R.pose.bones
    L=(R.matrix_world@pb['thigh_l'].head)-(R.matrix_world@pb['thigh_r'].head)
    hd=R.matrix_world@pb['head'].head; ft=R.matrix_world@pb['ball_l'].head; fl=R.matrix_world@pb['foot_l'].head
    print(n,'left',[round(x,2) for x in L],'toe-foot',[round(x,2) for x in (ft-fl)], 'hand_l',[round(x,2) for x in R.matrix_world@pb['hand_l'].head])
print('rest thigh_l', R.data.bones['thigh_l'].head_local, 'ball-foot rest', R.data.bones['ball_l'].head_local-R.data.bones['foot_l'].head_local)
