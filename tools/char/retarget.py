# Retarget CMU BVH clips (walk / run / idle) onto the player's game_engine rig, in place, as looping actions.
# usage: python3 retarget.py  -> saves /home/claude/char/player_anim.blend
import bpy, math, addon_utils
from mathutils import Matrix, Vector, Quaternion
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.open_mainfile(filepath='/home/claude/char/player.blend')
RIG = bpy.data.objects['Human.rig']
D = '/home/claude/mocap/cmu-mocap/data/'
import os, json
CLIPS = json.loads(os.environ['CLIPS']) if os.environ.get('CLIPS') else {'walk': (D + '016/16_15.bvh', 'cycle'), 'run': (D + '016/16_35.bvh', 'cycle'), 'idle': (D + '137/137_28.bvh', 'idle')}
MAP = {'Hips': 'pelvis', 'LowerBack': 'spine_01', 'Spine': 'spine_02', 'Spine1': 'spine_03', 'Neck1': 'neck_01', 'Head': 'head'}
for s, t in (('Left', 'l'), ('Right', 'r')):
    MAP.update({s + 'Arm': 'upperarm_' + t, s + 'ForeArm': 'lowerarm_' + t,
                s + 'UpLeg': 'thigh_' + t, s + 'Leg': 'calf_' + t, s + 'Foot': 'foot_' + t, s + 'ToeBase': 'ball_' + t})
FPS = 30

def q_of(m): return m.to_quaternion().normalized()

def import_bvh(path):
    bpy.ops.import_anim.bvh(filepath=path, global_scale=0.056, frame_start=1, use_fps_scale=False, update_scene_fps=False,
                            update_scene_duration=False, axis_forward='-Z', axis_up='Y', rotate_mode='NATIVE')
    src = bpy.context.active_object
    return src

def sample(src, frames):
    """armature-space rotation of each mapped source bone + hips position per frame"""
    out = []
    for f in frames:
        bpy.context.scene.frame_set(int(f))
        fr = {}
        for sb in MAP:
            pb = src.pose.bones.get(sb)
            if pb: fr[sb] = (src.matrix_world @ pb.matrix)
        out.append(fr)
    return out

def yaw_of(m):
    """facing direction of the hips (left-right axis -> forward), as an angle around Z"""
    x = m.to_3x3() @ Vector((1, 0, 0)); return math.atan2(x.y, x.x)

def pose_dist(a, b):
    return sum((q_of(a[k]).rotation_difference(q_of(b[k])).angle) ** 2 for k in a if k != 'Hips' and k in b)

def build(name, path, kind):
    src = import_bvh(path)
    act = src.animation_data.action; f0, f1 = [int(x) for x in act.frame_range]
    step = 120 / FPS
    allf = [f0 + i * step for i in range(int((f1 - f0) / step))]
    S = sample(src, allf)
    # source rest (armature space) per bone
    SR = {b.name: src.matrix_world @ b.matrix_local for b in src.data.bones if b.name in MAP}
    # choose a loop: for cycles start near the middle and find the closest return pose 0.8-1.6 s later
    if kind in ('cycle', 'run'):
        lo_t = .8 if kind == 'cycle' else .5
        best = None
        for s in range(len(S) // 6, max(len(S) // 6 + 1, len(S) // 2)):
            for e in range(s + int(lo_t * FPS), min(len(S), s + int(1.6 * FPS))):
                d = pose_dist(S[s], S[e])
                if best is None or d < best[0]: best = (d, s, e)
        _, s, e = best
    elif kind == 'jump':   # from the deepest crouch before take-off to the deepest crouch after landing
        hz_ = [fr['Hips'].translation.z for fr in S]
        pk = max(range(len(S)), key=lambda i: hz_[i])
        s = min(range(max(0, pk - int(.8 * FPS)), pk), key=lambda i: hz_[i])
        e = min(range(pk, min(len(S), pk + int(.9 * FPS))), key=lambda i: hz_[i])
        e = min(len(S) - 1, e + int(.25 * FPS))
    else:  # idle: a quiet 4 s window
        mv = [pose_dist(S[i], S[i + 1]) for i in range(len(S) - 1)]; Wn = 4 * FPS
        s = min(range(0, len(mv) - Wn - FPS), key=lambda i: sum(mv[i:i + Wn]))
        e = min(range(s + Wn - FPS, min(len(S), s + Wn + FPS)), key=lambda j: pose_dist(S[s], S[j]))
    seg = S[s:e + 1]
    print(name, 'loop frames', s, e, 'len', len(seg))
    d0 = seg[0]['Hips'].translation; d1 = seg[-1]['Hips'].translation
    _k = (RIG.data.bones['thigh_l'].head_local - RIG.data.bones['foot_l'].head_local).length / (SR_tmp := (src.matrix_world @ src.data.bones['LeftUpLeg'].matrix_local).translation - (src.matrix_world @ src.data.bones['LeftFoot'].matrix_local).translation).length
    print('SPEED', name, round(((d1 - d0).to_2d().length) * _k / ((len(seg) - 1) / FPS), 3))
    # cancel the average heading so the clip faces the target's forward (-Y in Blender)
    def lvec(fr):
        v = fr['LeftUpLeg'].translation - fr['RightUpLeg'].translation; return math.atan2(v.y, v.x)
    yaws = [lvec(fr) for fr in seg]
    ay = math.atan2(sum(math.sin(y) for y in yaws), sum(math.cos(y) for y in yaws))
    # target's left-right axis points +X (thigh_l is on +X); after the fix the source hips X must point +X as well
    Ry = Matrix.Rotation(-ay, 4, 'Z')
    # alignment of each target bone direction to the source rest direction (both rest poses)
    lr = SR['LeftUpLeg'].translation - SR['RightUpLeg'].translation
    Rr = Matrix.Rotation(-math.atan2(lr.y, lr.x), 4, 'Z')
    TR = {t: RIG.matrix_world @ RIG.data.bones[t].matrix_local for t in MAP.values()}
    ALN = {}
    for sb, tb in MAP.items():
        sd = (Rr @ SR[sb]).to_3x3() @ Vector((0, 1, 0)); td = TR[tb].to_3x3() @ Vector((0, 1, 0))
        ALN[tb] = td.rotation_difference(sd) if sb != 'Hips' else Quaternion()
    # leg length ratio for the root height
    s_leg = (SR['LeftUpLeg'].translation - SR['LeftFoot'].translation).length
    t_leg = (RIG.data.bones['thigh_l'].head_local - RIG.data.bones['foot_l'].head_local).length
    k = t_leg / s_leg
    h0 = sum((Ry @ fr['Hips']).translation.z for fr in seg) / len(seg)
    global JZ0
    JZ0 = (Ry @ SR['LeftUpLeg']).translation.z * 0 + max((Ry @ fr['Hips']).translation.z for fr in S[:max(1, s)] or seg) if kind == 'jump' else 0
    # bake onto the target
    action = bpy.data.actions.new(name); RIG.animation_data_create(); RIG.animation_data.action = action
    bpy.context.view_layer.objects.active = RIG; bpy.ops.object.mode_set(mode='POSE')
    for pb in RIG.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(); pb.location = Vector()
    order = [b.name for b in RIG.data.bones if b.name in MAP.values()]   # bones are listed parents first
    inv = {v: k2 for k2, v in MAP.items()}
    for i, fr in enumerate(seg):
        bpy.context.scene.frame_set(i + 1)
        for tb in order:
            sb = inv[tb]; pb = RIG.pose.bones[tb]
            Sw = Ry @ fr[sb]; Sr = Rr @ SR[sb]
            delta = q_of(Sw) @ q_of(Sr).inverted()
            Tw = delta @ ALN[tb] @ q_of(TR[tb])
            M = pb.matrix.copy(); M = Matrix.Translation(M.translation) @ Tw.to_matrix().to_4x4()
            pb.matrix = M
            bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion', frame=i + 1)
        # root: vertical bob only (in place)
        hz = (Ry @ fr['Hips']).translation.z - h0
        if kind == 'jump': hz = min(0.0, (Ry @ fr['Hips']).translation.z - (Ry @ seg[0]['Hips']).translation.z * 0 - JZ0)
        pel = RIG.pose.bones['pelvis']; M = pel.matrix.copy(); M.translation.z = RIG.data.bones['pelvis'].head_local.z + hz * k
        pel.matrix = M; bpy.context.view_layer.update(); pel.keyframe_insert('location', frame=i + 1)
    # make the loop seamless: last key = first key
    for fc in action.fcurves if hasattr(action, 'fcurves') else []:
        if len(fc.keyframe_points) > 2: fc.keyframe_points[-1].co.y = fc.keyframe_points[0].co.y
    bpy.ops.object.mode_set(mode='OBJECT')
    action.use_fake_user = True
    tr = RIG.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, action)
    RIG.animation_data.action = None
    bpy.data.objects.remove(src, do_unlink=True)
    return len(seg)

bpy.context.scene.render.fps = FPS
for n, (p, kd) in CLIPS.items(): build(n, p, kd)
bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('OUTBLEND', '/home/claude/char/player_anim.blend'))
print('DONE')
