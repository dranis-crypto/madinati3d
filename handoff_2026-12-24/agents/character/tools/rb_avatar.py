# Microsoft Rocketbox avatar (MIT) -> game-ready GLB: mesh + skeleton only (animations live in a shared AnimationLibrary).
#   python3 rb_avatar.py -- <AvatarName> <out_id> [tex_px=1024]
# - armature object transform applied: Rig at identity, bones in metres, Godot +Z forward
# - extra "root" bone at the feet (ground) -> root motion; pelvis parented to it
# - bone names = the game's (pelvis, spine_01.., thigh_l, calf_l, foot_l ...) so FootPlacer keeps working
# - textures: colour jpg, normal png, roughness png derived from the Rocketbox specular map, hair/lash cut-out png
import bpy, sys, os, glob, math, json
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
NAME, OID = a[0], a[1]; PX = int(a[2]) if len(a) > 2 else 1024
SRC = '/home/claude/agents/character/src/rb/Assets/Avatars/'
ALT = '/home/claude/rb/repo/Assets/Avatars/'
OUT = '/home/claude/agents/character/out/avatars/'; os.makedirs(OUT + 'tex_' + OID, exist_ok=True)
REN = {'Bip01 Pelvis': 'pelvis', 'Bip01 Spine': 'spine_01', 'Bip01 Spine1': 'spine_02', 'Bip01 Spine2': 'spine_03', 'Bip01 Neck': 'neck_01', 'Bip01 Head': 'head'}
for s_, t_ in (('L', 'l'), ('R', 'r')):
    REN.update({f'Bip01 {s_} Thigh': 'thigh_' + t_, f'Bip01 {s_} Calf': 'calf_' + t_, f'Bip01 {s_} Foot': 'foot_' + t_, f'Bip01 {s_} Toe0': 'ball_' + t_,
                f'Bip01 {s_} Clavicle': 'clavicle_' + t_, f'Bip01 {s_} UpperArm': 'upperarm_' + t_, f'Bip01 {s_} Forearm': 'lowerarm_' + t_, f'Bip01 {s_} Hand': 'hand_' + t_})
d = next(os.path.dirname(os.path.dirname(f)) + '/' for r in (SRC, ALT) for f in glob.glob(r + f'*/{NAME}/Export/{NAME}.fbx'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30
bpy.ops.import_scene.fbx(filepath=d + f'Export/{NAME}.fbx')
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; arm.name = 'Rig'; arm.data.name = 'Rig'
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in list(bpy.data.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o)
# FBX import: armature data in cm under an object transform (loc .895 m, scale .01, -90 deg) that gives correct world metres.
# Bake that into the data: unparent meshes (keep world), apply each object's transform separately, re-parent with identity.
for o in bpy.data.objects: o.animation_data_clear()        # the avatar FBX keys the object transform: it would re-apply after we bake it
for a_ in list(bpy.data.actions): bpy.data.actions.remove(a_)
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
for m in meshes:
    mw = m.matrix_world.copy(); m.parent = None; m.matrix_world = mw
for objs in ([arm], meshes):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for m in meshes:
    m.parent = arm; m.matrix_parent_inverse = Matrix.Identity(4)
    for md in m.modifiers:
        if md.type == 'ARMATURE': md.object = arm
bpy.context.view_layer.update()
_toe = arm.data.bones['Bip01 L Toe0'].head_local; _ft = arm.data.bones['Bip01 L Foot'].head_local
assert _toe.y < _ft.y, 'avatar does not face -Y'
assert abs(arm.data.bones['Bip01 Pelvis'].head_local.z - 0.9) < 0.15, 'pelvis height not in metres'
bpy.context.view_layer.objects.active = arm
# root bone at the ground under the pelvis, pelvis parented to it
bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
pel = eb['Bip01 Pelvis']; r = eb.new('root'); r.head = Vector((0, 0, 0)); r.tail = Vector((0, 0, 0.25)); r.roll = 0
pel.parent = r; pel.use_connect = False
bpy.ops.object.mode_set(mode='OBJECT')
for b in arm.data.bones:
    if b.name in REN: b.name = REN[b.name]
# feet line: the lowest vertex of the body = ground (z = 0) -> shift everything so soles touch z = 0
dg = bpy.context.evaluated_depsgraph_get()
zmin = min((m.evaluated_get(dg).matrix_world @ v.co).z for m in meshes for v in m.evaluated_get(dg).data.vertices)
info = {'name': NAME, 'sole_z': round(zmin, 4)}
# textures
def img(path, kind, px):
    im = bpy.data.images.load(path); im.scale(px, px)
    ext = '.jpg' if kind == 'color' else '.png'
    p = OUT + f'tex_{OID}/' + os.path.basename(path).replace('.tga', ext)
    im.filepath_raw = p; im.file_format = 'JPEG' if kind == 'color' else 'PNG'
    if kind == 'color': sc.render.image_settings.quality = 92
    im.save(); im2 = bpy.data.images.load(p)
    if kind in ('normal', 'rough'): im2.colorspace_settings.name = 'Non-Color'
    return im2
def rough_from_spec(spec_path, key, px):
    # Rocketbox specular = grey specular intensity. roughness = hi - (hi - lo) * spec  (skin keeps a soft sheen, cloth stays matte)
    import numpy as np
    im = bpy.data.images.load(spec_path); im.scale(px, px)
    p = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)
    s = p[:, :3].mean(1); s = s / max(1e-3, float(np.percentile(s, 99.5)))
    lo, hi = (0.42, 0.78) if key == 'head' else (0.45, 0.95)
    rgh = np.clip(hi - (hi - lo) * s, 0.0, 1.0)
    out = np.stack([np.ones_like(rgh), rgh, np.zeros_like(rgh), np.ones_like(rgh)], 1)   # glTF: G = roughness, B = metallic
    im2 = bpy.data.images.new(f'{key}_rough', px, px); im2.pixels = out.ravel().tolist()
    pth = OUT + f'tex_{OID}/' + os.path.basename(spec_path).replace('specular.tga', 'rough.png')
    im2.filepath_raw = pth; im2.file_format = 'PNG'; im2.save(); im3 = bpy.data.images.load(pth); im3.colorspace_settings.name = 'Non-Color'
    info[key + '_rough_mean'] = round(float(rgh.mean()), 3)
    return im3
for m in meshes:
    for mat in m.data.materials:
        key = mat.name.split('_')[-1].lower()                     # body / head / opacity
        tx = {k: (glob.glob(d + f'Textures/*_{key}_{k}.tga') or [None])[0] for k in ('color', 'normal', 'specular')}
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(bs.outputs[0], out.inputs[0])
        bs.inputs['Roughness'].default_value = .6 if key == 'head' else .85
        if key == 'opacity':
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tx['color'], 'alpha', min(PX, 1024))
            nt.links.new(t.outputs[0], bs.inputs['Base Color']); nt.links.new(t.outputs[1], bs.inputs['Alpha'])
            mat.use_backface_culling = False
        else:
            if tx['color']:
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tx['color'], 'color', PX); nt.links.new(t.outputs[0], bs.inputs['Base Color'])
            if tx['specular']:
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = rough_from_spec(tx['specular'], key, PX // 2)
                sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], sp.inputs[0])
                nt.links.new(sp.outputs[1], bs.inputs['Roughness']); nt.links.new(sp.outputs[2], bs.inputs['Metallic'])
            mat.use_backface_culling = True                       # skin / clothes are closed meshes: no double-sided cost
        if tx['normal']:
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tx['normal'], 'normal', PX); nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
        mat.name = f'{OID}_{key}'
# stats
info['tris'] = sum(sum(len(p.vertices) - 2 for p in m.data.polygons) for m in meshes)
info['height'] = round(max((m.evaluated_get(dg).matrix_world @ v.co).z for m in meshes for v in m.evaluated_get(dg).data.vertices) - zmin, 3)
rb = arm.data.bones
info['hip_h'] = round(rb['pelvis'].head_local.z - zmin, 4)
info['leg'] = round((rb['thigh_l'].head_local - rb['calf_l'].head_local).length + (rb['calf_l'].head_local - rb['foot_l'].head_local).length, 4)
info['bones'] = len(rb)
bpy.ops.wm.save_as_mainfile(filepath=OUT + f'{OID}.blend')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=OUT + f'{OID}.glb', export_format='GLB', export_animations=False, export_yup=True, export_apply=False,
                          export_image_format='AUTO', export_skins=True, export_def_bones=False)
json.dump(info, open(OUT + f'{OID}.json', 'w'), indent=1); print('INFO', json.dumps(info))
