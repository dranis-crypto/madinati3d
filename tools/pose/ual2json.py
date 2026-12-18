# Quaternius UAL (CC0) clips -> landmark JSON for mp_retarget.  args: out.json loop(0/1) clip[:a-b] [clip ...]
import bpy, sys, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out, loop, clips = a[0], a[1] == '1', a[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/ual/universal_animation_librarystandard/Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb')
R = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; sc = bpy.context.scene
M = {11: 'DEF-upper_arm.L', 12: 'DEF-upper_arm.R', 13: 'DEF-forearm.L', 14: 'DEF-forearm.R', 15: 'DEF-hand.L', 16: 'DEF-hand.R',
     23: 'DEF-thigh.L', 24: 'DEF-thigh.R', 25: 'DEF-shin.L', 26: 'DEF-shin.R', 27: 'DEF-foot.L', 28: 'DEF-foot.R', 31: 'DEF-toe.L', 32: 'DEF-toe.R'}
P = lambda n, tail=False: R.matrix_world @ (R.pose.bones[n].tail if tail else R.pose.bones[n].head)
frames = []
for c in clips:
    name, _, rng = c.partition(':'); act = bpy.data.actions[name]
    R.animation_data.action = act
    try: R.animation_data.action_slot = act.slots[0]
    except Exception: pass
    f0, f1 = [int(x) for x in act.frame_range]
    if rng: f0, f1 = [int(x) for x in rng.split('-')]
    sc.frame_set(f0 + 1); sc.frame_set(f0)
    for f in range(f0, f1 + (0 if loop else 1)):
        sc.frame_set(f); p = [[0, 0, 0]] * 33
        for i, n in M.items(): p[i] = list(P(n))
        p[31] = list(P('DEF-toe.L', True)); p[32] = list(P('DEF-toe.R', True))
        p[29] = list(P('DEF-foot.L') + Vector((0, 0.05, -0.06))); p[30] = list(P('DEF-foot.R') + Vector((0, 0.05, -0.06)))
        h = P('DEF-head'); p[0] = list(h + Vector((0, -0.1, 0.05))); p[7] = list(h + Vector((0.07, 0, 0.05))); p[8] = list(h + Vector((-0.07, 0, 0.05)))
        frames.append(p)
    print('CLIP', name, f0, f1)
import numpy as np
A = np.array(frames)
L = (A[:, 23] - A[:, 24]).mean(0); yaw = math.atan2(L[1], L[0]); c_, s_ = math.cos(-yaw), math.sin(-yaw)
A = A @ np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]]).T
nose = (A[:, 0] - (A[:, 7] + A[:, 8]) / 2).mean(0); print('nose dir (want -Y)', nose.round(3))
mid = (A[:, 23] + A[:, 24]) / 2; A[:, :, :2] -= mid[:, None, :2]
json.dump({'fps': sc.render.fps / sc.render.fps_base, 'N': len(A), 'comb': A.tolist(), 'speed': 0, 'loop': loop}, open(out, 'w'))
print('OUT', out, len(A), 'fps', sc.render.fps, 'hips z', round(float(mid[:, 2].min()), 3), round(float(mid[:, 2].max()), 3))
