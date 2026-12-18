# Replace a clip in player_anim.blend with motion taken from a One State video (MediaPipe cycle JSON).
# env: CLIP=run  SRC=/home/claude/pose/run_cycle.json  KEY=comb  HARM=6
import bpy, json, math, os, numpy as np
from mathutils import Vector, Quaternion, Matrix
BLEND = os.environ.get('BLEND', '/home/claude/char/player_anim.blend')
bpy.ops.wm.open_mainfile(filepath=BLEND)
R = bpy.data.objects[os.environ.get('RIG', 'Human.rig')]; sc = bpy.context.scene; FPS = sc.render.fps
CLIP = os.environ.get('CLIP', 'run'); d = json.load(open(os.environ.get('SRC', '/home/claude/pose/run_cycle.json')))
A = np.array(d[os.environ.get('KEY', 'comb')]); N = len(A); dur = N / d['fps']
M = int(round(dur * FPS)); HARM = int(os.environ.get('HARM', 6))
LOOP = d.get('loop', True)
if LOOP:
    F = np.fft.rfft(A, axis=0); F[HARM + 1:] = 0           # periodic resample + low-pass
    B = np.fft.irfft(F * (M / N), n=M, axis=0)
else:                                             # one-shot: linear resample to the scene fps
    M = int(round(N * FPS / d['fps'])); t = np.linspace(0, N - 1, M); i0 = np.floor(t).astype(int); i1 = np.minimum(i0 + 1, N - 1); w_ = (t - i0)[:, None, None]
    B = A[i0] * (1 - w_) + A[i1] * w_
print('MW', [round(x, 3) for x in R.matrix_world.to_euler()], 'frames', M, 'dur', round(dur, 3))
W2A = R.matrix_world.to_3x3().normalized().inverted(); A2W = W2A.inverted()
Vw = lambda f, i: Vector(B[f, i].tolist())
V = lambda f, i: W2A @ Vw(f, i)          # armature space
mid = lambda f, a, b: (V(f, a) + V(f, b)) / 2
def frame(Lv, Uv):   # Lv, Uv in armature space -> rotation (armature space) taking the rest body frame to this one
    Lw = A2W @ Lv; Uw = A2W @ Uv
    x = Lw.normalized(); z = (Uw - Uw.dot(x) * x).normalized(); y = z.cross(x)
    m = Matrix((x, y, z)).transposed(); return W2A @ m @ A2W
rb = R.data.bones; REST = {b.name: b.matrix_local.to_3x3() for b in rb}
# leg length ratio rig / video
mp_leg = np.mean([(V(f, 23) - V(f, 25)).length + (V(f, 25) - V(f, 27)).length for f in range(M)])
rig_leg = (rb['thigh_l'].head_local - rb['calf_l'].head_local).length + (rb['calf_l'].head_local - rb['foot_l'].head_local).length
k = rig_leg / mp_leg; print('k', round(k, 3))
CHILD = {}
for s_ in 'lr':
    CHILD.update({'thigh_' + s_: 'calf_' + s_, 'calf_' + s_: 'foot_' + s_, 'upperarm_' + s_: 'lowerarm_' + s_, 'lowerarm_' + s_: 'hand_' + s_, 'foot_' + s_: 'ball_' + s_})
def bend_axis(name, bend):
    rd = (rb[CHILD[name]].head_local - rb[name].head_local).normalized(); n = rd.cross(W2A @ Vector(bend)).normalized()
    return REST[name].inverted() @ n
AX = {}
for s in 'lr':
    AX['thigh_' + s] = bend_axis('thigh_' + s, (0, 1, 0)); AX['upperarm_' + s] = bend_axis('upperarm_' + s, (0, -1, 0))
act = bpy.data.actions.get(CLIP)
if act is None:                                   # new clip: action + its own NLA track
    act = bpy.data.actions.new(CLIP); act.use_fake_user = True
    R.animation_data_create(); tr = R.animation_data.nla_tracks.new(); tr.name = CLIP; tr.strips.new(CLIP, 1, act); tr.mute = True
    R.animation_data.action = act
    try: R.animation_data.action_slot = act.slots.new('OBJECT', 'Rig') if not act.slots else act.slots[0]
    except Exception: pass
try:
    for fc in list(act.fcurves): act.fcurves.remove(fc)
except Exception:
    for l in act.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in list(cb.fcurves): cb.fcurves.remove(fc)
for tr in R.animation_data.nla_tracks: tr.mute = True
R.animation_data.action = act
try: R.animation_data.action_slot = act.slots[0]
except Exception: pass
bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode='POSE')
BONES = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'] + [b + s for s in ('_l', '_r') for b in ('thigh', 'calf', 'foot', 'upperarm', 'lowerarm')]
up = lambda: bpy.context.view_layer.update()
def setrot(pb, R3):
    h = pb.matrix.translation.copy(); pb.matrix = Matrix.Translation(h) @ R3.to_4x4(); up()
def dirof(pb): return (R.pose.bones[CHILD[pb.name]].head - pb.head).normalized()
def swing(pb, tgt, vec=None):
    C = pb.matrix.to_3x3(); y = (vec if vec is not None else dirof(pb)).normalized()
    setrot(pb, y.rotation_difference(tgt.normalized()).to_matrix() @ C)
def limb(pb, d1, d2):
    C = pb.matrix.to_3x3(); d1 = d1.normalized(); Rs = dirof(pb).rotation_difference(d1).to_matrix() @ C
    ang = math.degrees(d1.angle(d2.normalized())); w = min(1, max(0, (ang - 8) / 15))
    if w > 0:
        n = d1.cross(d2).normalized(); a = (Rs @ AX[pb.name]); a = (a - a.dot(d1) * d1).normalized()
        t = math.atan2(a.cross(n).dot(d1), a.dot(n)); Rs = Quaternion(d1, w * t).to_matrix() @ Rs
    setrot(pb, Rs)
slerp = lambda a, b, t: a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix()
HABS = os.environ.get('HABS') == '1'          # absolute hip height (jump / sitting clips whose ground is z = 0)
h = [((Vw(f, 23) + Vw(f, 24)).z / 2 - (0.0 if HABS else min(Vw(f, i).z for i in (27, 28, 29, 30, 31, 32)))) * k for f in range(M)]
thigh_z = rb['thigh_l'].head_local.z; pel_z = rb['pelvis'].head_local.z
US = 1 / R.matrix_world.to_scale().x      # armature units per metre
sole = min(rb['ball_l'].tail_local.z, rb['foot_l'].head_local.z - 0.08 * US)
print('hip height video*k', round(min(h), 3), round(max(h), 3), 'rig thigh above sole', round(thigh_z - sole, 3))
LEAN = float(os.environ.get('LEAN', 10)); DP = float(os.environ.get('DP', .45)); DC = float(os.environ.get('DC', .55)); HEADPITCH = float(os.environ.get('HP', 4)); EXF = float(os.environ.get('EXF', 0))
R0 = W2A @ Quaternion((1, 0, 0), math.radians(LEAN)).to_matrix() @ A2W      # mean torso: upright frame leaned forward
def damp(Mx, t):
    q = Mx.to_quaternion(); ax, an = q.to_axis_angle(); return Quaternion(ax, an * t).to_matrix()
# measured mean lean for info
Um = sum((mid(f, 11, 12) - mid(f, 23, 24) for f in range(M)), Vector()); Rpm = frame(sum((V(f, 23) - V(f, 24) for f in range(M)), Vector()), Um); Rcm = frame(sum((V(f, 11) - V(f, 12) for f in range(M)), Vector()), Um)
print('video lean deg', round(math.degrees(math.atan2(-Um.y, Um.z)), 1))
# every other bone (clavicles, hands, fingers...) keeps the idle pose, so the clip has a key for every bone
OTHER = {}
ia = bpy.data.actions.get('idle')
if ia is not None and CLIP != 'idle':
    R.animation_data.action = ia
    try: R.animation_data.action_slot = ia.slots[0]
    except Exception: pass
    sc.frame_set(int(ia.frame_range[0]) + 5); up()
    OTHER = {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in R.pose.bones if pb.name not in BONES}
    R.animation_data.action = act
    try: R.animation_data.action_slot = act.slots[0]
    except Exception: pass
for f in range(M + 1 if LOOP else M):
    g = f % M
    for bn, (q, l) in OTHER.items():
        pb = R.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = q; pb.location = l
        pb.keyframe_insert('rotation_quaternion', frame=f + 1); sc.frame_set(f + 1)
    for b in BONES:
        pb = R.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(); pb.location = Vector()
    up()
    U = mid(g, 11, 12) - mid(g, 23, 24)
    Rp = R0 @ damp(Rpm.inverted() @ frame(V(g, 23) - V(g, 24), U), DP)
    Rc = R0 @ damp(Rcm.inverted() @ frame(V(g, 11) - V(g, 12), U), DC)
    Lc = Rc @ (W2A @ Vector((1, 0, 0))); Rh = Quaternion(Lc, math.radians(HEADPITCH)).to_matrix() @ frame(Lc, W2A @ Vector((0, 0, 1)))
    P = R.pose.bones
    setrot(P['pelvis'], Rp @ REST['pelvis'])
    for i, b in enumerate(('spine_01', 'spine_02', 'spine_03')): setrot(P[b], slerp(Rp, Rc, (i + 1) / 3) @ REST[b])
    setrot(P['neck_01'], slerp(Rc, Rh, .5) @ REST['neck_01']); setrot(P['head'], Rh @ REST['head'])
    for s, (sh, el, wr, hp, kn, an, toe) in (('l', (11, 13, 15, 23, 25, 27, 31)), ('r', (12, 14, 16, 24, 26, 28, 32))):
        ua = V(g, el) - V(g, sh); fa = V(g, wr) - V(g, el); fa = Quaternion(ua.cross(fa).normalized(), math.radians(EXF)) @ fa
        limb(P['upperarm_' + s], ua, fa); swing(P['lowerarm_' + s], fa)
        limb(P['thigh_' + s], V(g, kn) - V(g, hp), V(g, an) - V(g, kn)); swing(P['calf_' + s], V(g, an) - V(g, kn))
        fb = P['foot_' + s]; bl = P['ball_' + s]
        swing(fb, V(g, toe) - V(g, an))
    pz = pel_z + (h[g] - (thigh_z - sole))
    pel = P['pelvis']; Mx = pel.matrix.copy(); Mx.translation = Vector((rb['pelvis'].head_local.x, rb['pelvis'].head_local.y, pz)); pel.matrix = Mx; up()
    for b in BONES:
        P[b].keyframe_insert('rotation_quaternion', frame=f + 1)
    P['pelvis'].keyframe_insert('location', frame=f + 1)
bpy.ops.object.mode_set(mode='OBJECT'); R.animation_data.action = None
for tr in R.animation_data.nla_tracks:
    tr.mute = False
    for st in tr.strips:
        if st.action == act:
            if len(act.slots):
                try: st.action_slot = act.slots[0]                  # without a slot the glTF exporter writes a frozen clip
                except Exception as e_: print('SLOTERR', e_)
            st.action_frame_start = 1; st.action_frame_end = (M + 1) if LOOP else M; st.frame_end = st.frame_start + (st.action_frame_end - 1)
print('SPEED', CLIP, round(abs(d.get('speed', 0)) * k, 3))
bpy.ops.wm.save_as_mainfile(filepath=BLEND); print('DONE')
