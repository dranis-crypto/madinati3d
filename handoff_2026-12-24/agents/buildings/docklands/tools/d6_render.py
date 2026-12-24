# Docklands preview renderer (Blender bpy module, Cycles CPU). Usage: python3 d6_render.py config.json
# Scene: corrected terrain g02/g12, Docklands roads glb, cut building tiles b02/b12 (game look), the new Docklands buildings glb (preview copy).
import bpy, sys, json, math
from mathutils import Vector
cfg = json.load(open(sys.argv[1]))
PT = '/home/claude/godot/game/tex/plateau/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = cfg.get('samples', 16); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.cycles.glossy_bounces = 2; sc.cycles.diffuse_bounces = 2
sc.render.resolution_x, sc.render.resolution_y = cfg.get('res', [960, 540]); sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load('/home/claude/agents/buildings/tex_src/hdri/sky_2k.hdr')
nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.2; sun.data.angle = math.radians(1.0)
sun.rotation_euler = (math.radians(48), 0, math.radians(cfg.get('sun_az', -40))); sc.collection.objects.link(sun)
def img(p): return bpy.data.images.load(p, check_existing=True)
OLD = {'F001': 'Facade001', 'F006': 'Facade006', 'F017': 'Facade017', 'F021A': 'Facade021A', 'F022A': 'Facade022A', 'F023A': 'Facade023A', 'F024A': 'Facade024A', 'F025A': 'Facade025A', 'Roof': 'Concrete034'}
def old_mat(name):
    m = bpy.data.materials.get('old_' + name)
    if m: return m
    m = bpy.data.materials.new('old_' + name); m.use_nodes = True; N = m.node_tree.nodes; b = N['Principled BSDF']
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + OLD.get(name, 'Concrete034') + '_Color.jpg'); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6
    return m
def ground_mat():
    m = bpy.data.materials.new('ground'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    geo = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.2, 0.2, 0.2)
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + 'Asphalt012_Color.jpg'); t.projection = 'BOX'
    L.new(geo.outputs['Position'], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); L.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    return m
def water_mat():
    m = bpy.data.materials.new('water'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.03, 0.06, 0.07, 1); b.inputs['Roughness'].default_value = 0.05; return m
def imp(p):
    bef = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in bef and o.type == 'MESH']
gm = ground_mat()
for t in ('g02', 'g12'):
    for o in imp(f'/home/claude/roadgen/out/terrain/{t}.glb'): o.data.materials.clear(); o.data.materials.append(gm)
for t in ('b02', 'b12'):
    for o in imp(f'/home/claude/roadint/out/{t}.glb'):
        for s in o.material_slots: s.material = old_mat(s.material.name.split('.')[0] if s.material else 'Roof')
imp('/home/claude/roadgen/out/docklands_roads.glb')
if cfg.get('water_y'):       # preview-only canal water plane (the game's water is not in these files)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(1450, -100, cfg['water_y'])); pl = bpy.context.active_object; pl.scale = (700, 1300, 1); pl.data.materials.append(water_mat())
imp(cfg['glb'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 5000; cam.data.clip_start = 0.1
B3 = lambda p: Vector((p[0], -p[2], p[1]))
for lt in cfg.get('lights', []):          # interior shots: area lights under the hall roof
    L = bpy.data.objects.new('L', bpy.data.lights.new('L', 'AREA')); L.data.energy = lt[3]; L.data.size = lt[4]; L.location = B3(lt[:3]); L.rotation_euler = (0, 0, 0); sc.collection.objects.link(L)
for shot in cfg['shots']:
    cam.location = B3(shot['pos']); d = B3(shot['target']) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = shot.get('lens', 24)
    sc.render.filepath = f"{cfg['out']}/{shot['name']}.png"; bpy.ops.render.render(write_still=True); print('rendered', sc.render.filepath, flush=True)
import resource; print('PEAK_MB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, flush=True)
