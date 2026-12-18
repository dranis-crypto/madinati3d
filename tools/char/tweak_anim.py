# Style pass on the mocap clips to get One State's look: legs a bit wider apart (no "running on a line"),
# arms swung out from the torso, stronger heel kick when running.
import bpy, math, json, os
from mathutils import Quaternion, Matrix, Vector
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R = bpy.data.objects['Human.rig']; sc = bpy.context.scene
P = json.loads(os.environ.get('TW', '{"walk":{"leg":3,"arm":9,"knee":0.0},"run":{"leg":5,"arm":14,"knee":0.3}}'))
for tr in R.animation_data.nla_tracks: tr.mute = True
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='POSE')
def wrot(pb, q):
    M = pb.matrix.copy(); pb.matrix = Matrix.Translation(M.translation) @ (q @ M.to_quaternion()).to_matrix().to_4x4()
    bpy.context.view_layer.update()
for name, p in P.items():
    a = bpy.data.actions[name]; R.animation_data.action = a
    try: R.animation_data.action_slot = a.slots[0]
    except Exception: pass
    n = int(a.frame_range[1]); keys = {}
    for f in range(1, n + 1):
        sc.frame_set(f)
        # posture: chest up, head up (the mocap actors look at the floor)
        for b, k in (('spine_03', .35), ('neck_01', .3), ('head', .35)):
            if p.get('head'):
                wrot(R.pose.bones[b], Quaternion((1, 0, 0), -math.radians(p['head'] * k)))
                keys[(f, b)] = R.pose.bones[b].rotation_quaternion.copy()
        for s, sx in (('l', 1), ('r', -1)):
            # outward = rotate about the forward axis so the limb end moves away from the body (+X on the left)
            wrot(R.pose.bones['thigh_' + s], Quaternion((0, 1, 0), math.radians(-sx * p['leg'])))
            wrot(R.pose.bones['upperarm_' + s], Quaternion((0, 1, 0), math.radians(-sx * p['arm'])))
            if p.get('knee'):
                th = R.pose.bones['thigh_' + s]; ca = R.pose.bones['calf_' + s]
                d1 = (th.tail - th.head).normalized(); d2 = (ca.tail - ca.head).normalized()
                ang = d1.angle(d2); ax = d1.cross(d2)
                if ax.length > 1e-4 and ang > .15:
                    wrot(ca, Quaternion(ax.normalized(), ang * p['knee']))
            for b in ('thigh_', 'upperarm_', 'calf_'):
                keys[(f, b + s)] = R.pose.bones[b + s].rotation_quaternion.copy()
    for (f, b), q in keys.items():
        pb = R.pose.bones[b]; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
bpy.ops.object.mode_set(mode='OBJECT'); R.animation_data.action = None
for tr in R.animation_data.nla_tracks: tr.mute = False
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend'); print('DONE')
