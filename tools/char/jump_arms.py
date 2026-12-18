# One State-style jump: arms open out to the sides while in the air (balance), back down on landing.
import bpy, math
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R = bpy.data.objects['Human.rig']; sc = bpy.context.scene
for tr in R.animation_data.nla_tracks: tr.mute = True
a = bpy.data.actions['jump']; R.animation_data.action = a
try: R.animation_data.action_slot = a.slots[0]
except Exception: pass
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='POSE')
def aim(bn, target):
    pb = R.pose.bones[bn]; bpy.context.view_layer.update()
    cur = (pb.tail - pb.head).normalized(); q = cur.rotation_difference(Vector(target).normalized())
    M = pb.matrix.copy(); pb.matrix = Matrix.Translation(M.translation) @ (q @ M.to_quaternion()).to_matrix().to_4x4()
    bpy.context.view_layer.update()
n = int(a.frame_range[1]); keys = {}
for f in range(1, n + 1):
    t = (f - 1) / (n - 1)
    w = max(0.0, min(1.0, (t - .18) / .17)) * max(0.0, min(1.0, (.85 - t) / .2)); w = w * w * (3 - 2 * w)
    sc.frame_set(f); bpy.context.view_layer.update()
    for s, sx in (('l', 1), ('r', -1)):
        up = R.pose.bones['upperarm_' + s]; d0 = (up.tail - up.head).normalized()
        aim('upperarm_' + s, d0.lerp(Vector((sx * .92, .05, .12)).normalized(), w).normalized())
        lo = R.pose.bones['lowerarm_' + s]; e0 = (lo.tail - lo.head).normalized()
        aim('lowerarm_' + s, e0.lerp(Vector((sx * .8, -.2, .45)).normalized(), w).normalized())
        for b in ('upperarm_', 'lowerarm_'): keys[(f, b + s)] = R.pose.bones[b + s].rotation_quaternion.copy()
for (f, b), q in keys.items():
    pb = R.pose.bones[b]; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
bpy.ops.object.mode_set(mode='OBJECT'); R.animation_data.action = None
for tr in R.animation_data.nla_tracks: tr.mute = False
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend'); print('DONE')
