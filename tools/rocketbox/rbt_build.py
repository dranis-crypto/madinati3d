# Build one Rocketbox avatar with locomotion clips -> /home/claude/rb/work/rb_<N>.blend (+ .glb)
import bpy, sys, os, glob, math
from mathutils import Vector
N = sys.argv[sys.argv.index('--') + 1]
R = '/home/claude/rb/repo/Assets/'; OUT = '/home/claude/rb/work/'
A = R + 'Animations/all_animations_max_motextr_xy/'; AS = R + 'Animations/all_animations_max_motextr_static/'
CLIPS = {'idle': AS + 'm_idle_breathe_01.max.fbx', 'walk': A + 'm_walk_fast_01.max.fbx', 'run': A + 'm_run_neutral_01.max.fbx', 'run2': A + 'm_run_neutral_02.max.fbx', 'runslow': A + 'm_run_slow_01.max.fbx', 'runfast': A + 'm_run_fast_01.max.fbx'}
REN = {'Bip01 Pelvis': 'pelvis', 'Bip01 Spine': 'spine_01', 'Bip01 Spine1': 'spine_02', 'Bip01 Spine2': 'spine_03', 'Bip01 Neck': 'neck_01', 'Bip01 Head': 'head'}
for s_, t_ in (('L', 'l'), ('R', 'r')):
    REN.update({f'Bip01 {s_} Thigh': 'thigh_' + t_, f'Bip01 {s_} Calf': 'calf_' + t_, f'Bip01 {s_} Foot': 'foot_' + t_, f'Bip01 {s_} Toe0': 'ball_' + t_,
                f'Bip01 {s_} Clavicle': 'clavicle_' + t_, f'Bip01 {s_} UpperArm': 'upperarm_' + t_, f'Bip01 {s_} Forearm': 'lowerarm_' + t_, f'Bip01 {s_} Hand': 'hand_' + t_})
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30
d = R + f'Avatars/Adults/Male_Adult_{N}/'
bpy.ops.import_scene.fbx(filepath=d + f'Export/Male_Adult_{N}.fbx')
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; arm.name = 'Rig'
mesh = [o for o in bpy.data.objects if o.type == 'MESH'][0]; mesh.name = 'Body'
for o in list(bpy.data.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o)
# textures: 1024 px, color jpg + normal png
os.makedirs(OUT + f'tex{N}', exist_ok=True)
def img(path, kind):
    im = bpy.data.images.load(path); im.scale(1024, 1024)
    p = OUT + f'tex{N}/' + os.path.basename(path).replace('.tga', '.png' if kind != 'color' else '.jpg')
    im.filepath_raw = p; im.file_format = 'PNG' if kind != 'color' else 'JPEG'; im.save(); im2 = bpy.data.images.load(p)
    if kind != 'color': im2.colorspace_settings.name = 'Non-Color'
    return im2
for mat in mesh.data.materials:
    key = mat.name.split('_')[-1]                     # body / head
    tx = {k: (glob.glob(d + f'Textures/*_{key}_{k}.tga') or [None])[0] for k in ('color', 'normal', 'specular')}
    op = (glob.glob(d + 'Textures/*opacity*.tga') or [None])[0]
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Roughness'].default_value = .62 if key == 'head' else .8
    if key == 'opacity':                              # hair cards / see-through parts: colour + alpha cut-out
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tx['color'], 'alpha'); t.image.colorspace_settings.name = 'sRGB'
        nt.links.new(t.outputs[0], bs.inputs['Base Color']); nt.links.new(t.outputs[1], bs.inputs['Alpha'])
        try: mat.surface_render_method = 'DITHERED'
        except Exception: pass
        mat.blend_method = 'CLIP' if hasattr(mat, 'blend_method') else None
    elif tx['color']:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tx['color'], 'color'); nt.links.new(t.outputs[0], bs.inputs['Base Color'])
    if tx['normal']:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tx['normal'], 'normal'); nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    print('MAT', mat.name, {k: bool(v) for k, v in tx.items()}, 'opacity', bool(op))
# clips
arm.animation_data_create()
speeds = {}
for name, path in CLIPS.items():
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    src = [o for o in new if o.type == 'ARMATURE'][0]; act = src.animation_data.action; act.name = name
    helper = [o for o in new if o.name.startswith('MotionExtractionHelper')]
    if helper and helper[0].animation_data and helper[0].animation_data.action:
        h = helper[0]; f0, f1 = helper[0].animation_data.action.frame_range
        sc.frame_set(int(f0)); p0 = h.matrix_world.translation.copy(); sc.frame_set(int(f1)); p1 = h.matrix_world.translation.copy()
        speeds[name] = round((p1 - p0).length / ((f1 - f0) / 30), 3)
    # in place: flatten the travelling object-level location keys, measure ground speed from them
    try: fcs = act.layers[0].strips[0].channelbags[0].fcurves
    except Exception: fcs = act.fcurves
    trav = []
    for fc in fcs:
        if fc.data_path == 'location':
            ys = [k.co.y for k in fc.keyframe_points]
            if max(ys) - min(ys) > 0.3:       # travelling axis of the root object (metres)
                trav.append((fc.array_index, ys[-1] - ys[0]))
                for k in fc.keyframe_points: k.co.y = ys[0]; k.handle_left.y = ys[0]; k.handle_right.y = ys[0]
    f0, f1 = act.frame_range
    dist = sum(v * v for _, v in trav) ** .5
    speeds[name + '_obj'] = round(dist / ((f1 - f0) / 30), 3) if trav else 0
    # bake: copy every bone's world transform from the clip's own armature onto the avatar (bind poses can differ)
    src.animation_data.action = act
    try: src.animation_data.action_slot = act.slots[0]
    except Exception: pass
    newact = bpy.data.actions.new(name + '_b'); arm.animation_data.action = newact
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='POSE')
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    order = [b.name for b in arm.data.bones]
    for f in range(int(f0), int(f1) + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        for bn in order:
            sb = src.pose.bones.get(bn) or src.pose.bones.get(next((o for o, n_ in REN.items() if n_ == bn), bn))
            if sb is None: continue
            pb = arm.pose.bones[bn]
            pb.matrix = arm.matrix_world.inverted() @ src.matrix_world @ sb.matrix
            bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion', frame=f - int(f0) + 1)
            if bn in ('Bip01 Pelvis', 'pelvis'): pb.keyframe_insert('location', frame=f - int(f0) + 1)
    bpy.ops.object.mode_set(mode='OBJECT'); arm.animation_data.action = None
    bpy.data.actions.remove(act); newact.name = name; act = newact
    act.use_fake_user = True
    tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, int(act.frame_range[0]), act); tr.mute = True
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions):
    if a.name not in CLIPS: bpy.data.actions.remove(a)
for b in arm.data.bones:
    if b.name in REN: b.name = REN[b.name]          # action paths follow the rename
for a in bpy.data.actions:                         # make sure every clip's bone paths use the new names
    try: fcs = a.layers[0].strips[0].channelbags[0].fcurves
    except Exception: fcs = a.fcurves
    for fc in fcs:
        for o, n_ in REN.items():
            if f'"{o}"' in fc.data_path: fc.data_path = fc.data_path.replace(f'"{o}"', f'"{n_}"')
print('SPEEDS', speeds, 'height', round(mesh.dimensions.z, 3), 'scale', tuple(round(x, 3) for x in arm.scale))
bpy.ops.wm.save_as_mainfile(filepath=OUT + f'rbt_{N}.blend'); print('DONE')
