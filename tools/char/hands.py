# Hands like One State: wrist straight in line with the forearm, palm turned towards the thigh (same as the idle),
# fingers together and softly bent when standing/walking, a loose fist when running.
import bpy, math
from mathutils import Vector, Quaternion, Matrix
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R = bpy.data.objects['Human.rig']; sc = bpy.context.scene
for tr in R.animation_data.nla_tracks: tr.mute = True
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='POSE')
def use(name):
    a = bpy.data.actions[name]; R.animation_data.action = a
    try: R.animation_data.action_slot = a.slots[0]
    except Exception: pass
    return a
# reference palm orientation from the idle (hand X axis relative to the forearm frame)
use('idle'); sc.frame_set(1); bpy.context.view_layer.update()
ref = {}
for s in 'lr':
    fa = R.pose.bones['lowerarm_' + s].matrix.to_quaternion(); hd = R.pose.bones['hand_' + s].matrix.to_quaternion()
    ref[s] = fa.inverted() @ hd            # hand rotation expressed in the forearm frame
POSES = {   # degrees per joint: (_01, _02, _03), thumb separately
    'relaxed': {'f': (12, 22, 14), 'pinky_ring': 1.25, 'thumb': (8, 12, 10)},
    'fist': {'f': (62, 88, 58), 'pinky_ring': 1.05, 'thumb': (25, 35, 30)},
}
def fingers(pose, frames):
    p = POSES[pose]
    for pb in R.pose.bones:
        nm = pb.name
        for k in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            if nm.startswith(k + '_0'):
                j = int(nm[len(k) + 2]) - 1
                ang = (p['thumb'] if k == 'thumb' else p['f'])[j] * (p['pinky_ring'] if k in ('ring', 'pinky') else 1)
                pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
                for f in frames: pb.keyframe_insert('rotation_quaternion', frame=f)
for name, pose in (('idle', 'relaxed'), ('walk', 'relaxed'), ('run', 'fist'), ('jump', 'relaxed')):
    a = use(name); n = int(a.frame_range[1])
    keys = {}
    if name != 'idle':
        for f in range(1, n + 1):
            sc.frame_set(f); bpy.context.view_layer.update()
            for s in 'lr':
                fa = R.pose.bones['lowerarm_' + s].matrix.to_quaternion()
                tgt = fa @ ref[s]                           # same wrist/palm relation as when standing
                if name == 'run':                            # fists turn a little inwards when pumping
                    sx = 1 if s == 'l' else -1
                    ax = (R.pose.bones['lowerarm_' + s].tail - R.pose.bones['lowerarm_' + s].head).normalized()
                    tgt = Quaternion(ax, math.radians(-sx * 25)) @ tgt
                pb = R.pose.bones['hand_' + s]; M = pb.matrix.copy()
                pb.matrix = Matrix.Translation(M.translation) @ tgt.to_matrix().to_4x4(); bpy.context.view_layer.update()
                keys[(f, s)] = pb.rotation_quaternion.copy()
        for (f, s), q in keys.items():
            pb = R.pose.bones['hand_' + s]; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
    fingers(pose, [1, n])
bpy.ops.object.mode_set(mode='OBJECT'); R.animation_data.action = None
for tr in R.animation_data.nla_tracks: tr.mute = False
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend'); print('DONE')
