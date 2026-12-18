# Replace the mocap idle with a clean "standing still" idle like One State's: upright, feet at hip width,
# arms relaxed along the body, slight elbow bend, gentle breathing and a tiny weight shift. 4 s seamless loop.
import bpy, math
from mathutils import Vector, Quaternion, Matrix
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R = bpy.data.objects['Human.rig']; sc = bpy.context.scene; FPS = 30; N = 4 * FPS
old = bpy.data.actions.get('idle')
for tr in list(R.animation_data.nla_tracks):
    if tr.name == 'idle': R.animation_data.nla_tracks.remove(tr)
if old: bpy.data.actions.remove(old)
act = bpy.data.actions.new('idle'); R.animation_data.action = act
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='POSE')
for pb in R.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(); pb.location = Vector()

def aim(bn, target, extra=None):
    """rotate a pose bone so it points along a world direction (parents already posed)"""
    pb = R.pose.bones[bn]; bpy.context.view_layer.update()
    cur = (pb.tail - pb.head).normalized(); q = cur.rotation_difference(Vector(target).normalized())
    if extra is not None: q = extra @ q
    M = pb.matrix.copy(); rot = q @ M.to_quaternion()
    pb.matrix = Matrix.Translation(M.translation) @ rot.to_matrix().to_4x4()
def rot_world(bn, axis, deg):
    pb = R.pose.bones[bn]; bpy.context.view_layer.update()
    M = pb.matrix.copy(); rot = Quaternion(axis, math.radians(deg)) @ M.to_quaternion()
    pb.matrix = Matrix.Translation(M.translation) @ rot.to_matrix().to_4x4()

order = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r',
         'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r']
for f in range(N + 1):
    t = f / N; br = math.sin(t * 2 * math.pi); sway = math.sin(t * 2 * math.pi + .6)
    for pb in R.pose.bones: pb.rotation_quaternion = Quaternion(); pb.location = Vector()
    bpy.context.view_layer.update()
    # weight shift: pelvis sways a little side to side, chest breathes
    pel = R.pose.bones['pelvis']; pel.location = Vector((0, 0, 0)); rot_world('pelvis', (0, 1, 0), 1.0 * sway)
    rot_world('spine_02', (1, 0, 0), -1.2 * br); rot_world('spine_03', (1, 0, 0), -1.0 * br)
    rot_world('neck_01', (1, 0, 0), .8 * br); rot_world('head', (0, 0, 1), 1.2 * math.sin(t * 2 * math.pi + 1.4))
    for s, sx in (('l', 1), ('r', -1)):
        rot_world('clavicle_' + s, (0, 1, 0), -sx * (3 + .8 * br))
        aim('upperarm_' + s, (sx * .13, .03, -1))
        aim('lowerarm_' + s, (sx * .10, -.16, -1))
        aim('hand_' + s, (sx * .06, -.08, -1), extra=Quaternion((0, 0, 1), math.radians(sx * float(__import__('os').environ.get('HT','-20')))))
        aim('thigh_' + s, (sx * .06, .0, -1)); aim('calf_' + s, (sx * .03, .02, -1))
        aim('foot_' + s, (sx * .12, -1, -.45))
    for bn in order:
        pb = R.pose.bones[bn]; pb.keyframe_insert('rotation_quaternion', frame=f + 1)
    pel.keyframe_insert('location', frame=f + 1)
bpy.ops.object.mode_set(mode='OBJECT')
act.use_fake_user = True
tr = R.animation_data.nla_tracks.new(); tr.name = 'idle'; tr.strips.new('idle', 1, act)
R.animation_data.action = None
# relaxed finger curl in every clip (mocap has no finger data)
import os
CURL = float(os.environ.get('CURL', '20'))
for a in [x for x in bpy.data.actions if x.name in ('walk', 'run', 'idle')]:
    R.animation_data.action = a
    try: R.animation_data.action_slot = a.slots[0]
    except Exception: pass
    n = int(a.frame_range[1])
    for pb in R.pose.bones:
        nm = pb.name
        if any(nm.startswith(k) for k in ('index', 'middle', 'ring', 'pinky', 'thumb')):
            ang = CURL * (0.5 if nm.startswith('thumb') else 1.0) * (1.25 if nm.startswith(('ring', 'pinky')) else 1.0)
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(ang))
            for fr in (1, n): pb.keyframe_insert('rotation_quaternion', frame=fr)
R.animation_data.action = None
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend')
print('DONE')
