# Retarget Quaternius Universal Animation Library clips (CC0) onto a Rocketbox reference rig (from rb_avatar.py).
#   python3 ual_retarget.py -- <ref.blend> <out.glb> name=UALClip[:mode[:f0-f1]] ...
# Calibrated rotation transfer: both rigs are brought to a common calibration pose (each target bone swung so its rest
# direction matches the UAL rest direction), then per frame  R_t = R_s * R_s_cal^-1 * R_t_cal  (world rotations).
# Keeps twist, clavicles and fingers. Hip translation scaled by the hip-height ratio. Clips are in place (root at rest).
import bpy, sys, json, math
from mathutils import Vector, Matrix, Quaternion
args = sys.argv[sys.argv.index('--') + 1:]
REF, OUTG, SPECS = args[0], args[1], args[2:]
UAL = '/home/claude/ual/universal_animation_librarystandard/Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb'
UAL2 = '/home/claude/ual/universal_animation_library_2standard/Universal Animation Library 2 [Standard]/Unreal-Godot/UAL2_Standard.glb'
MAP = {'pelvis': 'DEF-hips', 'spine_01': 'DEF-spine.001', 'spine_02': 'DEF-spine.002', 'spine_03': 'DEF-spine.003', 'neck_01': 'DEF-neck', 'head': 'DEF-head'}
for s, S in (('l', 'L'), ('r', 'R')):
    MAP.update({f'clavicle_{s}': f'DEF-shoulder.{S}', f'upperarm_{s}': f'DEF-upper_arm.{S}', f'lowerarm_{s}': f'DEF-forearm.{S}', f'hand_{s}': f'DEF-hand.{S}',
                f'thigh_{s}': f'DEF-thigh.{S}', f'calf_{s}': f'DEF-shin.{S}', f'foot_{s}': f'DEF-foot.{S}', f'ball_{s}': f'DEF-toe.{S}'})
    for fi, fn in enumerate(['thumb', 'f_index', 'f_middle', 'f_ring', 'f_pinky']):
        for j in range(3):
            src = f'DEF-{fn}.0{j + 1}.{S}'
            MAP[f'Bip01 {S} Finger{fi}{"" if j == 0 else j}'] = src
# direction child per target bone (for calibration swing)
TCHILD = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'head'}
for s, S in (('l', 'L'), ('r', 'R')):
    TCHILD.update({f'clavicle_{s}': f'upperarm_{s}', f'upperarm_{s}': f'lowerarm_{s}', f'lowerarm_{s}': f'hand_{s}', f'hand_{s}': f'Bip01 {S} Finger2',
                   f'thigh_{s}': f'calf_{s}', f'calf_{s}': f'foot_{s}', f'foot_{s}': f'ball_{s}'})
    for fi in range(5):
        TCHILD[f'Bip01 {S} Finger{fi}'] = f'Bip01 {S} Finger{fi}1'; TCHILD[f'Bip01 {S} Finger{fi}1'] = f'Bip01 {S} Finger{fi}2'
bpy.ops.wm.open_mainfile(filepath=REF)
sc = bpy.context.scene; sc.render.fps = 30
R = bpy.data.objects['Rig']; RB = R.data.bones
ORDER = [b.name for b in RB]
REL = {b.name: (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy() for b in RB}
hip_t = RB['pelvis'].head_local.z
before = set(bpy.data.objects)
srcs = {}
for path in (UAL, UAL2):
    b0 = set(bpy.data.objects); a0 = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    arm = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
    for a_ in bpy.data.actions:
        if a_ not in a0: srcs[a_.name] = (arm, a_)
S0 = srcs['Walk_Loop'][0]
def src_rest_world(arm, n): return arm.matrix_world @ arm.data.bones[n].matrix_local
def sdir(arm, n): b = arm.data.bones[n]; return (arm.matrix_world.to_3x3() @ (b.tail_local - b.head_local)).normalized()
def rotonly(M): return M.to_quaternion().normalized()
# calibration (per source armature, identical skeletons in UAL1/UAL2 but compute per arm)
def calib(arm):
    Rt, Rs = {}, {}
    for tb, sb in MAP.items():
        if tb not in RB or sb not in arm.data.bones: continue
        rt = RB[tb].matrix_local.to_quaternion()
        if tb in TCHILD and TCHILD[tb] in RB:
            dt = (RB[TCHILD[tb]].head_local - RB[tb].head_local).normalized()
            rt = dt.rotation_difference(sdir(arm, sb)) @ rt
        Rt[tb] = rt; Rs[tb] = rotonly(src_rest_world(arm, sb))
    return Rt, Rs
CAL = {}
hip_s = S0.matrix_world @ S0.data.bones['DEF-hips'].head_local
k = hip_t / hip_s.z
R.animation_data_create(); meta = {}
for spec in SPECS:
    name, _, rest = spec.partition('='); parts = rest.split(':'); clip = parts[0]; mode = parts[1] if len(parts) > 1 else 'oneshot'
    arm, act = srcs[clip]
    if arm.name not in CAL: CAL[arm.name] = calib(arm)
    Rt_cal, Rs_cal = CAL[arm.name]
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
    f0, f1 = [int(round(x)) for x in act.frame_range]
    if len(parts) > 2: f0, f1 = [int(x) for x in parts[2].split('-')]
    nf = f1 - f0 + (0 if mode == 'loop' else 1)
    out = bpy.data.actions.new(name); out.use_fake_user = True; R.animation_data.action = out
    try: slot = out.slots.new('OBJECT', R.name); R.animation_data.action_slot = slot
    except Exception: pass
    curves = {}
    def fc(p, i):
        if (p, i) not in curves: curves[(p, i)] = out.fcurve_ensure_for_datablock(R, p, index=i)
        return curves[(p, i)]
    prevq = {}
    for fi in range(nf):
        sc.frame_set(f0 + fi)
        pose = {'root': RB['root'].matrix_local.copy()}
        for tb in ORDER:
            if tb == 'root': continue
            par = pose[RB[tb].parent.name]; rest_here = par @ REL[tb]
            if tb in Rt_cal:
                sb = MAP[tb]; Rs_f = rotonly(arm.matrix_world @ arm.pose.bones[sb].matrix)
                q = Rs_f @ Rs_cal[tb].inverted() @ Rt_cal[tb]
                pos = rest_here.to_translation()
                if tb == 'pelvis':
                    hp = arm.matrix_world @ arm.pose.bones[sb].head
                    pos = Vector((hp.x * k, hp.y * k, hp.z * k))
                pose[tb] = Matrix.LocRotScale(pos, q, None)
            else:
                pose[tb] = rest_here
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
    meta[name] = {'src': 'UAL:' + clip, 'mode': mode, 'frames': nf, 'length': round((nf if mode == 'loop' else nf - 1) / 30.0, 4), 'speed': 0.0, 'root_dist': 0.0, 'root_yaw_deg': 0.0, 'k': round(k, 4)}
    print('CLIP', name, meta[name])
R.animation_data.action = None
for o in list(bpy.data.objects):
    if o not in before: bpy.data.objects.remove(o, do_unlink=True)
for a_ in list(bpy.data.actions):
    if a_.name not in meta: bpy.data.actions.remove(a_)
for tb in ORDER:
    pb = R.pose.bones[tb]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUTG, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_yup=True,
                          export_force_sampling=True, export_optimize_animation_size=False, export_image_format='NONE', export_materials='NONE',
                          export_def_bones=False, export_anim_single_armature=True, export_reset_pose_bones=True)
json.dump(meta, open(OUTG.replace('.glb', '.json'), 'w'), indent=1); print('DONE', len(meta))
