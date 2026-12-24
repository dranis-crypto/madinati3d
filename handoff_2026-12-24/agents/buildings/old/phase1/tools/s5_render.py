# Preview renderer (Blender bpy module, Cycles CPU). Usage: python3 s5_render.py config.json
# config: {"after_glb": path, "tiles": ["b11", ...], "ground": ["g11", ...], "hospital": true,
#          "shots": [{"name":..., "pos":[x,y,z], "target":[x,y,z], "lens":24}], "res":[w,h], "samples":24, "out": dir, "phases":["before","after"]}
# All positions in Godot/glTF coords (x, y up, z). Blender = (x, -z, y).
import bpy, bmesh, sys, json, math, pickle, numpy as np
from mathutils import Vector
cfg = json.load(open(sys.argv[1]))
PT = '/home/claude/godot/game/tex/plateau/'; TW = '/home/claude/godot/game/world/tokyo/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = cfg.get('samples', 24)
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 4; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.diffuse_bounces = 2
sc.render.resolution_x, sc.render.resolution_y = cfg.get('res', [1280, 720]); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items_static] else 'None'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load('/home/claude/agents/buildings/tex_src/hdri/sky_2k.hdr')
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.2; sun.data.angle = math.radians(1.0)
sun.rotation_euler = (math.radians(48), 0, math.radians(cfg.get('sun_az', -40))); sc.collection.objects.link(sun)
def img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im
OLD = {'F001': 'Facade001', 'F006': 'Facade006', 'F017': 'Facade017', 'F021A': 'Facade021A', 'F022A': 'Facade022A', 'F023A': 'Facade023A', 'F024A': 'Facade024A', 'F025A': 'Facade025A', 'Roof': 'Concrete034'}
def old_mat(name):          # what the game shows today: ambientCG Facade textures on the PLATEAU UVs
    m = bpy.data.materials.get('old_' + name)
    if m: return m
    m = bpy.data.materials.new('old_' + name); m.use_nodes = True; N = m.node_tree.nodes; b = N['Principled BSDF']
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + OLD.get(name, 'Concrete034') + '_Color.jpg'); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6; return m
def ground_mat():
    m = bpy.data.materials.new('ground'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.2, 0.2, 0.2)
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + 'Asphalt012_Color.jpg'); t.projection = 'BOX'
    L.new(geo.outputs['Position'], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); L.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    return m
def import_glb(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); return [o for o in bpy.data.objects if o not in before]
# replaced faces: centroids (cm) of the source triangles of every rebuilt building
R = pickle.load(open('/home/claude/agents/buildings/cache/buildings.pkl', 'rb'))
gen_ids = set(json.load(open(cfg['replaced_list']))) if cfg.get('replaced_list') else set(R)
keys = set()
for bid, B in R.items():
    if bid not in gen_ids: continue
    c = B['tri'].mean(1)
    for x, y, z in np.round(c * 50).astype(np.int64): keys.add((x, y, z))
old_objs = []; repl_objs = []
for t in cfg.get('tiles', []):
    for o in import_glb(TW + t + '.glb'):
        if o.type != 'MESH': continue
        for s in o.material_slots: s.material = old_mat(s.material.name.split('.')[0] if s.material else 'Roof')
        me = o.data; n = len(me.polygons); cen = np.zeros(n * 3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
        g = np.c_[cen[:, 0], cen[:, 2], -cen[:, 1]]          # Blender -> glTF coords
        sel = np.array([tuple(k) in keys for k in np.round(g * 50).astype(np.int64)])
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for v in bm.verts: v.select = False
        for e_ in bm.edges: e_.select = False
        for f, s_ in zip(bm.faces, sel): f.select = False
        for i in np.flatnonzero(sel): bm.faces[int(i)].select_set(True)
        bm.select_mode = {'FACE'}; bm.select_flush_mode(); bm.to_mesh(me); bm.free()
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
        new = [x for x in bpy.context.selected_objects if x is not o]
        old_objs.append(o); repl_objs += new; print(t, 'faces', n, 'replaced', int(sel.sum()), 'separated', sum(len(x.data.polygons) for x in new), flush=True)
        for x in bpy.context.selected_objects: x.select_set(False)
gm = ground_mat()
for t in cfg.get('ground', []):
    for o in import_glb(TW + t + '.glb'):
        if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(gm)
if cfg.get('hospital'):
    for o in import_glb(TW + 'hospital.glb'):
        if o.parent is None: o.location = Vector((28.0, 150.0, 8.45))     # HOSP_POS (28, 8.45, -150) in Blender axes
new_objs = import_glb(cfg['after_glb']) if cfg.get('after_glb') else []
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
B3 = lambda p: Vector((p[0], -p[2], p[1]))
def set_night(on):
    nt.nodes['Background'].inputs[1].default_value = 0.025 if on else 0.9; sun.data.energy = 0.0 if on else 3.2
    for m in bpy.data.materials:
        if not m.name.startswith('MID_Glazing') or not m.use_nodes: continue
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        em = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'emission' in n.image.name.lower()), None)
        if b is None: continue
        if on and em is not None: m.node_tree.links.new(em.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 2.5 if on else 0.0
for shot in cfg['shots']:
    cam.location = B3(shot['pos']); d = B3(shot['target']) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = shot.get('lens', 24)
    for ph in shot.get('phases', cfg.get('phases', ['before', 'after'])):
        set_night(ph.endswith('night'))
        for o in repl_objs: o.hide_render = ph.startswith('after')
        for o in new_objs: o.hide_render = ph.startswith('before')
        sc.render.filepath = f"{cfg['out']}/{shot['name']}_{ph}.png"; bpy.ops.render.render(write_still=True); print('rendered', sc.render.filepath, flush=True)

import resource; print('PEAK_MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, flush=True)
