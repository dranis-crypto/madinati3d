# Game-style running arms: elbows bent ~85 deg, arms pump forward/back along the body in opposition to the legs,
# hands near the waist on the back swing and at chest height on the front swing (no "zombie" reach).
import bpy, math, os
from mathutils import Vector, Quaternion, Matrix
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player_anim.blend')
R = bpy.data.objects['Human.rig']; sc = bpy.context.scene
NAME = os.environ.get('CLIP', 'run'); GAIN = float(os.environ.get('GAIN', '1.0')); ELB = float(os.environ.get('ELB', '85'))
OUT = float(os.environ.get('OUT', '10'))
for tr in R.animation_data.nla_tracks: tr.mute = True
a = bpy.data.actions[NAME]; R.animation_data.action = a
try: R.animation_data.action_slot = a.slots[0]
except Exception: pass
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='POSE')
def aim(bn, target):
    pb = R.pose.bones[bn]; bpy.context.view_layer.update()
    cur = (pb.tail - pb.head).normalized(); q = cur.rotation_difference(Vector(target).normalized())
    M = pb.matrix.copy(); pb.matrix = Matrix.Translation(M.translation) @ (q @ M.to_quaternion()).to_matrix().to_4x4()
    bpy.context.view_layer.update()
def swing(bn):
    pb = R.pose.bones[bn]; d = (pb.tail - pb.head).normalized()
    return math.atan2(-d.y, -d.z)     # >0 when the limb points forward (character faces -Y)
n = int(a.frame_range[1]); keys = {}
LEAN = float(os.environ.get('LEAN', '8'))
# pass 1: mean thigh swing per side (running thighs sit forward on average -> remove the bias)
mean = {'l': 0.0, 'r': 0.0}
for f in range(1, n + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    for s in 'lr': mean[s] += swing('thigh_' + s) / n
for f in range(1, n + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    sw = {s: swing('thigh_' + s) - mean[s] for s in 'lr'}
    if LEAN:   # straighten the torso a little (less forward lean)
        pb = R.pose.bones['spine_01']; M = pb.matrix.copy()
        pb.matrix = Matrix.Translation(M.translation) @ (Quaternion((1, 0, 0), -math.radians(LEAN)) @ M.to_quaternion()).to_matrix().to_4x4()
        bpy.context.view_layer.update(); keys[(f, 'spine_01')] = pb.rotation_quaternion.copy()
    for s, sx, other in (('l', 1, 'r'), ('r', -1, 'l')):
        ang = GAIN * 1.15 * sw[other]                 # arm follows the opposite leg
        ang = max(-float(os.environ.get('BACK','.75')), min(float(os.environ.get('FWD','.4')), ang))
        # upper arm: hanging down, a little out from the torso, swung forward/back
        up = Vector((sx * math.sin(math.radians(OUT)), 0, -1)).normalized()
        up = Quaternion((1, 0, 0), -ang) @ up       # rotate about the side axis: forward = towards -Y
        aim('upperarm_' + s, up)
        # forearm: bent at the elbow, pointing forward-up relative to the upper arm, slightly inwards
        fo = Quaternion((1, 0, 0), -math.radians(ELB)) @ up
        fo = (fo + Vector((-sx * float(os.environ.get('INW','.25')), 0, 0))).normalized()
        aim('lowerarm_' + s, fo)
        aim('hand_' + s, (fo + Vector((-sx * .15, 0, -.1))).normalized())
        for b in ('upperarm_', 'lowerarm_', 'hand_'): keys[(f, b + s)] = R.pose.bones[b + s].rotation_quaternion.copy()
for (f, b), q in keys.items():
    pb = R.pose.bones[b]; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
bpy.ops.object.mode_set(mode='OBJECT'); R.animation_data.action = None
for tr in R.animation_data.nla_tracks: tr.mute = False
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/char/player_anim.blend'); print('DONE')
