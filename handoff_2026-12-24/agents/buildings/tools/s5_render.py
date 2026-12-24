# Preview renderer (Blender bpy module, Cycles CPU). Usage: python3 s5_render.py config.json
# v3: 'before' = the current game tiles (world/tokyo/b??.glb), 'after' = out/tiles/b??.glb (replaced buildings removed, index-only)
#     + out/midtown_buildings.glb. Both scenes share ground tiles, the game's road glbs and the hospital (context only, untouched).
# config: {"tiles": [...], "context_tiles": [...], "ground": [...], "roads": [...], "hospital": true, "shots": [{name,pos,target,lens,phases?}],
#          "res": [w,h], "samples": n, "out": dir}. Positions in Godot/glTF coords (x, y up, z); Blender = (x, -z, y).
import bpy, sys, json, math
from mathutils import Vector
cfg = json.load(open(sys.argv[1]))
PT = '/home/claude/godot/game/tex/plateau/'; TW = '/home/claude/godot/game/world/tokyo/'; OUTT = '/home/claude/agents/buildings/out/tiles/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = cfg.get('samples', 16)
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 4; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.diffuse_bounces = 2
sc.render.resolution_x, sc.render.resolution_y = cfg.get('res', [960, 540]); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load('/home/claude/agents/buildings/tex_src/hdri/sky_2k.hdr')
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.2; sun.data.angle = math.radians(1.0)
sun.rotation_euler = (math.radians(48), 0, math.radians(cfg.get('sun_az', -40))); sc.collection.objects.link(sun)
def img(path):
    return bpy.data.images.load(path, check_existing=True)
OLD = {'F001': 'Facade001', 'F006': 'Facade006', 'F017': 'Facade017', 'F021A': 'Facade021A', 'F022A': 'Facade022A', 'F023A': 'Facade023A', 'F024A': 'Facade024A', 'F025A': 'Facade025A', 'Roof': 'Concrete034'}
def old_mat(name):          # what the game shows on the PLATEAU tiles: ambientCG facade textures on the tile UVs (as tk_mat in main.gd)
    m = bpy.data.materials.get('old_' + name)
    if m: return m
    m = bpy.data.materials.new('old_' + name); m.use_nodes = True; N = m.node_tree.nodes; b = N['Principled BSDF']
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + OLD.get(name, 'Concrete034') + '_Color.jpg'); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85 if name == 'Roof' else 0.55; return m
def ground_mat():
    m = bpy.data.materials.new('ground'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.2, 0.2, 0.2)
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + 'Asphalt012_Color.jpg'); t.projection = 'BOX'
    L.new(geo.outputs['Position'], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); L.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    return m
def import_glb(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); return [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
def tiles(dirpath, names):
    objs = []
    for t in names:
        for o in import_glb(dirpath + t + '.glb'):
            for s in o.material_slots: s.material = old_mat(s.material.name.split('.')[0] if s.material else 'Roof')
            objs.append(o)
    return objs
before = tiles(TW, cfg['tiles']); after = tiles(OUTT, cfg['tiles']); tiles(TW, cfg.get('context_tiles', []))
gm = ground_mat()
for t in cfg.get('ground', []):
    for o in import_glb(TW + t + '.glb'): o.data.materials.clear(); o.data.materials.append(gm)
for r in cfg.get('roads', []): import_glb(TW + 'roads/' + r + '_roads.glb')
if cfg.get('hospital'):
    bef = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=TW + 'hospital.glb')
    for o in bpy.data.objects:
        if o not in bef and o.parent is None: o.location = Vector((28.0, 150.0, 8.45))     # HOSP_POS (28, 8.45, -150) in Blender axes
after += import_glb('/home/claude/agents/buildings/out/midtown_buildings.glb')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000
B3 = lambda p: Vector((p[0], -p[2], p[1]))
for shot in cfg['shots']:
    cam.location = B3(shot['pos']); d = B3(shot['target']) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = shot.get('lens', 24)
    for ph in shot.get('phases', ['before', 'after']):
        for o in before: o.hide_render = ph != 'before'
        for o in after: o.hide_render = ph != 'after'
        sc.render.filepath = f"{cfg['out']}/{shot['name']}_{ph}.png"; bpy.ops.render.render(write_still=True); print('rendered', sc.render.filepath, flush=True)
import resource; print('PEAK_MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, flush=True)
