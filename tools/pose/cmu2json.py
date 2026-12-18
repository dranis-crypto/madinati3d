# CMU BVH clip -> landmark JSON (MediaPipe indices) for mp_retarget.  usage: python3 cmu2json.py in.bvh out.json t0 t1
import bpy, sys, json, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; src, out = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_anim.bvh(filepath=src, global_scale=0.056, frame_start=1, use_fps_scale=False, update_scene_fps=False, update_scene_duration=False, axis_forward='-Z', axis_up='Y', rotate_mode='NATIVE')
S = bpy.context.active_object; sc = bpy.context.scene
f0, f1 = [int(x) for x in S.animation_data.action.frame_range]
step = 4  # 120 fps -> 30 fps
def J(n, tail=False):
    pb = S.pose.bones[n]; return S.matrix_world @ (pb.tail if tail else pb.head)
M = {11: 'LeftArm', 12: 'RightArm', 13: 'LeftForeArm', 14: 'RightForeArm', 15: 'LeftHand', 16: 'RightHand', 23: 'LeftUpLeg', 24: 'RightUpLeg',
     25: 'LeftLeg', 26: 'RightLeg', 27: 'LeftFoot', 28: 'RightFoot', 31: 'LeftToeBase', 32: 'RightToeBase'}
frames = []
for f in range(f0, f1 + 1, step):
    sc.frame_set(f); p = [[0, 0, 0]] * 33
    for i, n in M.items(): p[i] = list(J(n))
    p[31] = list(J('LeftToeBase', True)); p[32] = list(J('RightToeBase', True))
    p[29] = list(J('LeftFoot') + Vector((0, 0, -0.05))); p[30] = list(J('RightFoot') + Vector((0, 0, -0.05)))
    h = J('Head'); p[0] = list(h); p[7] = list(h + Vector((0.07, 0, 0))); p[8] = list(h - Vector((0.07, 0, 0)))
    frames.append(p)
import numpy as np
P = np.array(frames)
# window: deepest crouch before the highest hips -> deepest crouch after landing (+0.25 s)
hz = (P[:, 23, 2] + P[:, 24, 2]) / 2; pk = int(np.argmax(hz))
s = int(np.argmin(hz[max(0, pk - 24):pk])) + max(0, pk - 24); e = int(np.argmin(hz[pk:pk + 27])) + pk; e = min(len(P) - 1, e + 8)
s = max(0, s - 6)
P = P[s:e + 1]
# canonical: face -Y, hips centred horizontally
L = (P[:, 23] - P[:, 24]).mean(0); yaw = math.atan2(L[1], L[0]); c, sn = math.cos(-yaw), math.sin(-yaw)
Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]); P = P @ Rz.T
mid = (P[:, 23] + P[:, 24]) / 2; P[:, :, :2] -= mid[:, None, :2]
json.dump({'fps': 30, 'N': len(P), 'comb': P.tolist(), 'speed': 0, 'loop': False}, open(out, 'w'))
print('JUMP frames', s, e, 'len', len(P), 'dur', len(P) / 30)
