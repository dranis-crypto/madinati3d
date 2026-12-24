# Retarget CMU Graphics Lab mocap (BVH, free for any use) onto a Rocketbox reference rig, in place.
#   python3 cmu_retarget.py -- <ref.blend> <out.glb> name=file.bvh:f0-f1[:oneshot|loop|pingpong] ...
# Frames are 30 fps frames (the BVH is resampled to 30 fps on import).
# Same calibrated rotation transfer as ual_retarget.py. CMU has no fingers -> fingers take the relaxed hand pose of
# Rocketbox m_idle_breathe_01 (relative to the hand), so hands never go stiff/flat.
import bpy, sys, json, math
from mathutils import Vector, Matrix, Quaternion
args = sys.argv[sys.argv.index('--') + 1:]
REF, OUTG, SPECS = args[0], args[1], args[2:]
FINGER_SRC = '/home/claude/agents/character/src/rb/Assets/Animations/all_animations_max_motextr_static/{}_idle_breathe_01.max.fbx'
MAP = {'pelvis': 'Hips', 'spine_01': 'LowerBack', 'spine_02': 'Spine', 'spine_03': 'Spine1', 'neck_01': 'Neck', 'head': 'Head'}
SCHILD = {'Hips': 'LowerBack', 'LowerBack': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Neck', 'Neck': 'Neck1', 'Neck1': 'Head'}
TCHILD = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'head'}
for s, S, C in (('l', 'L', 'Left'), ('r', 'R', 'Right')):
    MAP.update({f'clavicle_{s}': f'{C}Shoulder', f'upperarm_{s}': f'{C}Arm', f'lowerarm_{s}': f'{C}ForeArm', f'hand_{s}': f'{C}Hand',
                f'thigh_{s}': f'{C}UpLeg', f'calf_{s}': f'{C}Leg', f'foot_{s}': f'{C}Foot', f'ball_{s}': f'{C}ToeBase'})
    SCHILD.update({f'{C}Shoulder': f'{C}Arm', f'{C}Arm': f'{C}ForeArm', f'{C}ForeArm': f'{C}Hand', f'{C}Hand': f'{C}FingerBase',
                   f'{C}UpLeg': f'{C}Leg', f'{C}Leg': f'{C}Foot', f'{C}Foot': f'{C}ToeBase'})
    TCHILD.update({f'clavicle_{s}': f'upperarm_{s}', f'upperarm_{s}': f'lowerarm_{s}', f'lowerarm_{s}': f'hand_{s}', f'hand_{s}': f'Bip01 {S} Finger2',
                   f'thigh_{s}': f'calf_{s}', f'calf_{s}': f'foot_{s}', f'foot_{s}': f'ball_{s}'})
bpy.ops.wm.open_mainfile(filepath=REF)
sc = bpy.context.scene; sc.render.fps = 30
R = bpy.data.objects['Rig']; RB = R.data.bones; ORDER = [b.name for b in RB]
REL = {b.name: (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy() for b in RB}
hip_t = RB['pelvis'].head_local.z
sex = 'f' if RB['thigh_l'].head_local.z > 0.91 else 'm'
# relaxed fingers relative to the hand, from a Rocketbox idle clip (same biped -> same bone frames)
b0 = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=FINGER_SRC.format(sex))
FA = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]; sc.frame_set(1)
def wq(arm, n): return (arm.matrix_world @ arm.pose.bones[n].matrix).to_quaternion().normalized()
FREL = {}
HREL = {s_: wq(FA, f'Bip01 {S_} Forearm').inverted() @ wq(FA, f'Bip01 {S_} Hand') for s_, S_ in (('l', 'L'), ('r', 'R'))}
for b in RB:
    if 'Finger' in b.name:
        hand = 'Bip01 L Hand' if ' L ' in b.name else 'Bip01 R Hand'
        FREL[b.name] = (hand[6].lower(), wq(FA, hand).inverted() @ wq(FA, b.name))
for o in [o for o in bpy.data.objects if o not in b0]: bpy.data.objects.remove(o, do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
R.animation_data_create(); meta = {}; cache = {}
def load_bvh(path):
    if path in cache: return cache[path]
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path, global_scale=0.056444, frame_start=1, use_fps_scale=True, rotate_mode='NATIVE', axis_forward='-Z', axis_up='Y')
    A = [o for o in bpy.data.objects if o not in before and o.type == 'ARMATURE'][0]
    # calibration in the BVH rest (T-pose)
    Rt, Rs = {}, {}
    for tb, sb in MAP.items():
        rt = RB[tb].matrix_local.to_quaternion()
        # limbs only: CMU's clavicle/spine joint placement differs from the biped -> direction matching there shrugs the shoulders
        if tb in TCHILD and sb in SCHILD and SCHILD[sb] in A.data.bones and not tb.startswith(('clavicle', 'spine', 'neck', 'pelvis')):
            dt = (RB[TCHILD[tb]].head_local - RB[tb].head_local).normalized()
            ds = (A.matrix_world.to_3x3() @ (A.data.bones[SCHILD[sb]].head_local - A.data.bones[sb].head_local)).normalized()
            rt = dt.rotation_difference(ds) @ rt
        Rt[tb] = rt; Rs[tb] = (A.matrix_world @ A.data.bones[sb].matrix_local).to_quaternion().normalized()
    sc.frame_set(1); hip_s = (A.matrix_world @ A.pose.bones['Hips'].head).z      # standing height at the first frame (BVH rest has hips at 0)
    cache[path] = (A, Rt, Rs, hip_s); return cache[path]
for spec in SPECS:
    name, _, rest = spec.partition('='); parts = rest.split(':'); path = parts[0]
    f0, f1 = [int(x) for x in parts[1].split('-')]; mode = parts[2] if len(parts) > 2 else 'oneshot'
    A, Rt_cal, Rs_cal, hip_s = load_bvh(path)
    # facing: subject's hips left->right at the first frame -> rotate so he faces -Y; in place: subtract mean hips x/y
    sc.frame_set(f0)
    lr = (A.matrix_world @ A.pose.bones['RightUpLeg'].head) - (A.matrix_world @ A.pose.bones['LeftUpLeg'].head); lr.z = 0
    # facing -Y means left->right = -X ... (left hip at +X)
    yaw = math.atan2(lr.y, lr.x) - math.pi; Y = Matrix.Rotation(-yaw, 4, 'Z')
    hs = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); hs.append(A.matrix_world @ A.pose.bones['Hips'].head)
    mean = sum(hs, Vector()) / len(hs); k = hip_t / hip_s
    frames = list(range(f0, f1 + 1))
    if mode == 'pingpong': frames = frames + frames[-2:0:-1]
    out = bpy.data.actions.new(name); out.use_fake_user = True; R.animation_data.action = out
    try: slot = out.slots.new('OBJECT', R.name); R.animation_data.action_slot = slot
    except Exception: pass
    curves = {}; prevq = {}
    def fc(p, i):
        if (p, i) not in curves: curves[(p, i)] = out.fcurve_ensure_for_datablock(R, p, index=i)
        return curves[(p, i)]
    nkeys = len(frames) if mode == 'oneshot' else len(frames)
    for fi, f in enumerate(frames):
        sc.frame_set(f)
        pose = {'root': RB['root'].matrix_local.copy()}
        Yq = Y.to_quaternion()
        for tb in ORDER:
            if tb == 'root': continue
            par = pose[RB[tb].parent.name]; rest_here = par @ REL[tb]
            if tb.startswith('hand_'):          # CMU wrists carry almost no data and their twist does not match: relaxed idle wrist
                q = pose['lowerarm_' + tb[-1]].to_quaternion() @ HREL[tb[-1]]
                pose[tb] = Matrix.LocRotScale(rest_here.to_translation(), q, None)
            elif tb in Rt_cal:
                sb = MAP[tb]; q = Yq @ wq(A, sb) @ Rs_cal[tb].inverted() @ Rt_cal[tb]
                pos = rest_here.to_translation()
                if tb == 'pelvis':
                    hp = A.matrix_world @ A.pose.bones[sb].head; d = hp - mean; d.z = hp.z
                    d = Y.to_3x3() @ Vector((d.x, d.y, 0)) + Vector((0, 0, hp.z)); pos = d * k
                pose[tb] = Matrix.LocRotScale(pos, q, None)
            elif tb in FREL:
                side, rq = FREL[tb]; hq = pose['hand_' + side].to_quaternion()
                pose[tb] = Matrix.LocRotScale(rest_here.to_translation(), hq @ rq, None)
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
    n = len(frames); loop = mode != 'oneshot'
    meta[name] = {'src': 'CMU:' + path.split('/')[-1] + f':{f0}-{f1}', 'mode': 'loop' if loop else 'oneshot', 'frames': n,
                  'length': round((n if loop else n - 1) / 30.0, 4), 'speed': 0.0, 'root_dist': 0.0, 'root_yaw_deg': 0.0, 'k': round(k, 4)}
    print('CLIP', name, meta[name])
R.animation_data.action = None
for o in list(bpy.data.objects):
    if o.type == 'ARMATURE' and o is not R: bpy.data.objects.remove(o, do_unlink=True)
for a_ in list(bpy.data.actions):
    if a_.name not in meta: bpy.data.actions.remove(a_)
for tb in ORDER:
    pb = R.pose.bones[tb]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUTG, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_yup=True,
                          export_force_sampling=True, export_optimize_animation_size=False, export_image_format='NONE', export_materials='NONE',
                          export_def_bones=False, export_anim_single_armature=True, export_reset_pose_bones=True)
json.dump(meta, open(OUTG.replace('.glb', '.json'), 'w'), indent=1); print('DONE', len(meta))
