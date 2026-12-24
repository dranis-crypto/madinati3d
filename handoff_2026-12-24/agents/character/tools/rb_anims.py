# Bake Microsoft Rocketbox clips (MIT) onto a reference avatar rig built by rb_avatar.py -> one GLB with every clip.
#   python3 rb_anims.py -- <ref.blend> <clips.json> <out.glb>
# clips.json: [{"name": "walk", "file": ".../m_walk_neutral_01.max.fbx", "mode": "loop"|"oneshot", "trim": [f0, f1]?}, ...]
# loop    : in place. Body expressed relative to the MotionExtractionHelper (keeps sway, removes travel). root bone stays at rest.
#           Ground speed measured from the helper -> meta (for speed-synced blending).
# oneshot : root bone carries the helper's ground motion (x, y, yaw) relative to frame 0 -> Godot root motion.
# Positions (root, pelvis) are scaled by k = avatar leg length / clip skeleton leg length.
import bpy, sys, json, math, os
from mathutils import Vector, Matrix, Quaternion
args = sys.argv[sys.argv.index('--') + 1:]
REF, CLIPS, OUTG = args[0], args[1], args[2]
REN = {'Bip01 Pelvis': 'pelvis', 'Bip01 Spine': 'spine_01', 'Bip01 Spine1': 'spine_02', 'Bip01 Spine2': 'spine_03', 'Bip01 Neck': 'neck_01', 'Bip01 Head': 'head'}
for s_, t_ in (('L', 'l'), ('R', 'r')):
    REN.update({f'Bip01 {s_} Thigh': 'thigh_' + t_, f'Bip01 {s_} Calf': 'calf_' + t_, f'Bip01 {s_} Foot': 'foot_' + t_, f'Bip01 {s_} Toe0': 'ball_' + t_,
                f'Bip01 {s_} Clavicle': 'clavicle_' + t_, f'Bip01 {s_} UpperArm': 'upperarm_' + t_, f'Bip01 {s_} Forearm': 'lowerarm_' + t_, f'Bip01 {s_} Hand': 'hand_' + t_})
INV = {v: k for k, v in REN.items()}
bpy.ops.wm.open_mainfile(filepath=REF)
sc = bpy.context.scene; sc.render.fps = 30
R = bpy.data.objects['Rig']; RB = R.data.bones
assert R.matrix_world == Matrix.Identity(4)
leg_t = (RB['thigh_l'].head_local - RB['calf_l'].head_local).length + (RB['calf_l'].head_local - RB['foot_l'].head_local).length
ORDER = [b.name for b in RB]                     # parents before children
REL = {b.name: (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy() for b in RB}
R.animation_data_create()
spec = json.load(open(CLIPS)); meta = {}
def planar(M):                                    # ground projection of a helper matrix: x, y and yaw only, unit scale
    t = M.to_translation(); fwd = M.to_3x3() @ Vector((1, 0, 0)); yaw = math.atan2(fwd.y, fwd.x)
    return Matrix.Translation((t.x, t.y, 0)) @ Matrix.Rotation(yaw, 4, 'Z'), yaw
HREF = Matrix.Rotation(-math.pi / 2, 4, 'Z')      # the helper's rest orientation (local +X = character forward = world -Y)
def unit(M):
    q = M.to_quaternion(); return Matrix.LocRotScale(M.to_translation(), q, None)
for c in spec:
    name, mode = c['name'], c['mode']
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=c['file'])
    new = [o for o in bpy.data.objects if o not in before]
    S = [o for o in new if o.type == 'ARMATURE'][0]
    H = next((o for o in new if o.name.startswith('MotionExtractionHelper')), None)
    sa = S.animation_data.action; f0, f1 = [int(round(x)) for x in sa.frame_range]
    if 'trim' in c: f0, f1 = c['trim']
    SB = S.data.bones
    leg_s = ((SB['Bip01 L Thigh'].head_local - SB['Bip01 L Calf'].head_local).length + (SB['Bip01 L Calf'].head_local - SB['Bip01 L Foot'].head_local).length) * S.matrix_world.to_scale().x
    k = leg_t / leg_s
    # sample
    frames = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        hp, yaw = planar(H.matrix_world) if H else (Matrix.Identity(4), 0.0)
        W = {}
        for tb in ORDER:
            sb = S.pose.bones.get(INV.get(tb, tb))
            if sb is not None: W[tb] = unit(S.matrix_world @ sb.matrix)
        frames.append((hp, yaw, W))
    # loop seam: drop the last frame when it repeats the first
    if mode == 'loop' and len(frames) > 3:
        def pose_d(a, b): return sum(a[2][n].to_quaternion().rotation_difference(b[2][n].to_quaternion()).angle for n in a[2] if n in b[2])
        d_end = pose_d(frames[0], frames[-1]); d_step = pose_d(frames[0], frames[1])
        if d_end < d_step * 0.6: frames = frames[:-1]
        meta_seam = round(d_end / max(d_step, 1e-6), 2)
    else:
        meta_seam = None
    H0inv = frames[0][0].inverted()
    act = bpy.data.actions.new(name); act.use_fake_user = True
    R.animation_data.action = act
    try:
        slot = act.slots.new('OBJECT', R.name); R.animation_data.action_slot = slot
    except Exception: pass
    curves = {}
    def fc(path, i):
        key = (path, i)
        if key not in curves: curves[key] = act.fcurve_ensure_for_datablock(R, path, index=i)
        return curves[key]
    prevq = {}
    for fi, (hp, yaw, W) in enumerate(frames):
        if mode == 'loop':
            base = HREF @ hp.inverted(); D = Matrix.Identity(4)
        else:
            base = HREF @ H0inv; D = HREF @ H0inv @ hp @ HREF.inverted()
        Dk = D.copy(); Dk.translation = D.translation * k
        pose = {}
        root_pose = Dk @ RB['root'].matrix_local
        pose['root'] = root_pose
        for tb in ORDER:
            if tb == 'root': continue
            if tb not in W: pose[tb] = pose[RB[tb].parent.name] @ REL[tb]; continue
            Mw = base @ W[tb]
            if tb == 'pelvis':
                Mw = Mw.copy(); Mw.translation = Mw.translation * k       # hip height / sway scaled to this avatar
                if mode != 'loop': pass
            else:
                par = pose[RB[tb].parent.name]; Mw = Matrix.LocRotScale((par @ REL[tb]).to_translation(), Mw.to_quaternion(), None)
            pose[tb] = Mw
        for tb in ORDER:
            par = pose[RB[tb].parent.name] if RB[tb].parent else Matrix.Identity(4)
            basis = (par @ REL[tb]).inverted() @ pose[tb]
            q = basis.to_quaternion().normalized()
            if tb in prevq and prevq[tb].dot(q) < 0: q = -q
            prevq[tb] = q
            for i in range(4): fc(f'pose.bones["{tb}"].rotation_quaternion', i).keyframe_points.insert(fi + 1, q[i], options={'FAST'})
            if tb in ('root', 'pelvis'):
                t = basis.to_translation()
                for i in range(3): fc(f'pose.bones["{tb}"].location', i).keyframe_points.insert(fi + 1, t[i], options={'FAST'})
    for cv in curves.values():
        for kp in cv.keyframe_points: kp.interpolation = 'LINEAR'
        cv.update()
    n = len(frames); dur = (n if mode == 'loop' else n - 1) / 30.0
    tr0 = frames[0][0].to_translation(); tr1 = frames[-1][0].to_translation()
    dist = (tr1 - tr0).length * k
    if mode == 'loop':
        # helper travel over the whole loop (incl. the dropped seam frame) -> ground speed
        sc.frame_set(f0); a0 = planar(H.matrix_world)[0].to_translation() if H else Vector()
        sc.frame_set(f1); a1 = planar(H.matrix_world)[0].to_translation() if H else Vector()
        speed = (a1 - a0).length * k / ((f1 - f0) / 30.0)
    else:
        speed = dist / max(dur, 1e-6)
    meta[name] = {'src': os.path.basename(c['file']), 'mode': mode, 'frames': n, 'length': round(dur, 4), 'speed': round(speed, 3),
                  'root_dist': round(dist, 3), 'root_yaw_deg': round((math.degrees(frames[-1][1] - frames[0][1]) + 180.0) % 360.0 - 180.0 if abs((math.degrees(frames[-1][1] - frames[0][1]) + 180.0) % 360.0 - 180.0) < 179.0 else math.copysign(180.0, -1 if '_r' in name else 1), 1), 'k': round(k, 4), 'seam': meta_seam}
    print('CLIP', name, meta[name])
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    for a_ in list(bpy.data.actions):
        if a_ is not act and a_.name not in meta: bpy.data.actions.remove(a_)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)   # keep memory flat (shared 8 GB box)
R.animation_data.action = None
for tb in ORDER:
    pb = R.pose.bones[tb]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUTG, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_yup=True,
                          export_force_sampling=True, export_optimize_animation_size=False, export_image_format='NONE', export_materials='NONE',
                          export_def_bones=False, export_anim_single_armature=True, export_reset_pose_bones=True)
json.dump(meta, open(OUTG.replace('.glb', '.json'), 'w'), indent=1)
print('DONE', len(meta))
