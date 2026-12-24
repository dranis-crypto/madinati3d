# Before/after facade upgrade demo on 3 real PLATEAU buildings (Blender, Cycles low samples). Output: renders/*.png
import bpy, bmesh, json, math, sys, random
import numpy as np
from mathutils import Vector
from matplotlib.path import Path
random.seed(2)
D = '/home/claude/agents/design/'; PT = '/home/claude/godot/game/tex/plateau/'
B = {b['source']: b for b in json.load(open(D + 'buildings.json'))['buildings']}
SAMPLES = [('plateau:53394611:tbfd1079', 'lowrise', 'brick'), ('plateau:53394611:tbfd2628', 'midrise', 'stone'), ('plateau:53394611:tkjp200230', 'tower', 'glass')]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/godot/game/world/tokyo/b11.glb')
src = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.render.resolution_x = 420; sc.render.resolution_y = 520; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.65, 0.8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35)); sc.collection.objects.link(sun)
def img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im
def old_mat(name):            # what the game shows today: Facade textures straight on the PLATEAU UVs (tk_mat)
    m = bpy.data.materials.new('old_' + name); m.use_nodes = True; N = m.node_tree.nodes; b = N['Principled BSDF']
    srcmap = {'F001': 'Facade001', 'F006': 'Facade006', 'F017': 'Facade017', 'F021A': 'Facade021A', 'F022A': 'Facade022A', 'F023A': 'Facade023A', 'F024A': 'Facade024A', 'F025A': 'Facade025A', 'Roof': 'Concrete034'}
    t = N.new('ShaderNodeTexImage'); t.image = img(PT + srcmap.get(name, 'Concrete034') + '_Color.jpg'); m.node_tree.links.new(t.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.6; return m
def new_wall(style, base_z):
    m = bpy.data.materials.new('new_' + style); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    uv = N.new('ShaderNodeUVMap'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sep.inputs[0])
    def op(t, a, bb=None, v=None):
        n = N.new('ShaderNodeMath'); n.operation = t
        if isinstance(a, float): n.inputs[0].default_value = a
        else: L.new(a, n.inputs[0])
        if bb is not None:
            if isinstance(bb, float): n.inputs[1].default_value = bb
            else: L.new(bb, n.inputs[1])
        return n.outputs[0]
    u, v = sep.outputs[0], sep.outputs[1]
    P = {'brick': (3.0, 3.1, 0.25, 0.75, 0.28, 0.78), 'stone': (3.2, 3.6, 0.22, 0.78, 0.25, 0.8), 'glass': (1.5, 3.8, 0.04, 0.96, 0.06, 0.94)}[style]
    pu, pv, u0, u1, v0, v1 = P
    fu = op('FRACT', op('DIVIDE', u, pu)); fv = op('FRACT', op('DIVIDE', op('SUBTRACT', v, base_z), pv))
    wu = op('MULTIPLY', op('GREATER_THAN', fu, u0), op('LESS_THAN', fu, u1)); wv = op('MULTIPLY', op('GREATER_THAN', fv, v0), op('LESS_THAN', fv, v1))
    upper = op('GREATER_THAN', v, base_z + 4.4)
    win = op('MULTIPLY', op('MULTIPLY', wu, wv), upper)
    # ground floor: shop fronts (big panes) for brick/stone, lobby glass for the tower
    gu = op('FRACT', op('DIVIDE', u, 4.5)); gwin = op('MULTIPLY', op('MULTIPLY', op('GREATER_THAN', gu, 0.06), op('LESS_THAN', gu, 0.94)),
                                                    op('MULTIPLY', op('GREATER_THAN', v, base_z + 0.35), op('LESS_THAN', v, base_z + 3.7)))
    glass = op('MAXIMUM', win, gwin)
    band = op('MULTIPLY', op('GREATER_THAN', v, base_z + 3.7), op('LESS_THAN', v, base_z + 4.4))          # sign band / cornice above the shops
    # wall base colour
    if style == 'brick':
        bt = N.new('ShaderNodeTexBrick'); bt.inputs['Scale'].default_value = 1.0; bt.inputs['Color1'].default_value = (0.42, 0.17, 0.10, 1); bt.inputs['Color2'].default_value = (0.5, 0.22, 0.13, 1)
        bt.inputs['Mortar'].default_value = (0.75, 0.72, 0.66, 1); bt.inputs['Brick Width'].default_value = 0.25; bt.inputs['Row Height'].default_value = 0.075; bt.inputs['Mortar Size'].default_value = 0.01
        mp = N.new('ShaderNodeMapping'); L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], bt.inputs['Vector']); wallc = bt.outputs['Color']
    else:
        t = N.new('ShaderNodeTexImage'); t.image = img(PT + 'Concrete034_Color.jpg'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.25, 0.25, 0.25)
        L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0])
        tint = N.new('ShaderNodeMixRGB'); tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0; L.new(t.outputs[0], tint.inputs[1])
        tint.inputs[2].default_value = (0.95, 0.88, 0.76, 1) if style == 'stone' else (0.55, 0.6, 0.65, 1); wallc = tint.outputs[0]
    gl = (0.07, 0.11, 0.15, 1) if style != 'glass' else (0.14, 0.22, 0.3, 1)
    mix = N.new('ShaderNodeMixRGB'); L.new(glass, mix.inputs[0]); L.new(wallc, mix.inputs[1]); mix.inputs[2].default_value = gl
    mix2 = N.new('ShaderNodeMixRGB'); L.new(band, mix2.inputs[0]); L.new(mix.outputs[0], mix2.inputs[1]); mix2.inputs[2].default_value = (0.12, 0.12, 0.13, 1)
    L.new(mix2.outputs[0], b.inputs['Base Color'])
    rough = N.new('ShaderNodeMapRange'); L.new(glass, rough.inputs[0]); rough.inputs[3].default_value = 0.75 if style != 'glass' else 0.3; rough.inputs[4].default_value = 0.05; L.new(rough.outputs[0], b.inputs['Roughness'])
    met = N.new('ShaderNodeMapRange'); L.new(glass, met.inputs[0]); met.inputs[3].default_value = 0.0; met.inputs[4].default_value = 0.6; L.new(met.outputs[0], b.inputs['Metallic'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; bump.inputs['Distance'].default_value = 0.15; L.new(op('SUBTRACT', 1.0, glass), bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])
    return m
def flat(name, c, r=0.8, met=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = met; return m
ROOF = flat('roof_gravel', (0.35, 0.34, 0.32), 0.95); PARA = flat('parapet', (0.55, 0.54, 0.5), 0.8); AC = flat('ac', (0.75, 0.76, 0.78), 0.5, 0.3); TANK = flat('tank', (0.82, 0.82, 0.8), 0.4, 0.2)
GROUND = flat('ground', (0.3, 0.3, 0.31), 0.9)
def cut(srcobj, poly_g):
    pg = Path([(x, -z) for x, z in poly_g]); ob = srcobj.copy(); ob.data = srcobj.data.copy(); sc.collection.objects.link(ob); ob.hide_render = False; ob.hide_viewport = False
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    # expand polygon test by checking face centre within 0.8 m of the hull
    xs = [p[0] for p in pg.vertices]; ys = [p[1] for p in pg.vertices]
    bigp = Path(np.array([[np.mean(xs) + (x - np.mean(xs)) * 1.04, np.mean(ys) + (y - np.mean(ys)) * 1.04] for x, y in pg.vertices]))
    dead = [f for f in bm.faces if not bigp.contains_point((f.calc_center_median().x, f.calc_center_median().y))]
    bmesh.ops.delete(bm, geom=dead, context='FACES'); ob.matrix_world.identity(); bm.to_mesh(ob.data); bm.free(); return ob
def wall_uvs(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) < 0.5:
            d = Vector((-n.y, n.x, 0)).normalized()
            for l in f.loops: l[uvl].uv = (l.vert.co.dot(d), l.vert.co.z)
        else:
            for l in f.loops: l[uvl].uv = (l.vert.co.x, l.vert.co.y)
    bm.to_mesh(ob.data); bm.free()
def box(c, s, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.data.materials.append(m); return o
def cyl(c, r, h, m):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, vertices=16); o = bpy.context.object; o.data.materials.append(m); return o
def roof_details(ob, kind, poly_g, ztop):
    pts = [(x, -z) for x, z in poly_g]; made = []
    cx, cy = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
    for i in range(len(pts)):                       # parapet on the hull outline
        a, b = Vector((*pts[i], 0)), Vector((*pts[(i + 1) % len(pts)], 0)); L = (b - a).length
        if L < 0.5: continue
        mid = (a + b) / 2; mid = mid + (Vector((cx, cy, 0)) - mid).normalized() * 0.25
        o = box((mid.x, mid.y, ztop + 0.5), (L, 0.3, 1.0), PARA); o.rotation_euler.z = math.atan2(b.y - a.y, b.x - a.x); made.append(o)
    inner = Path([(cx + (x - cx) * 0.6, cy + (y - cy) * 0.6) for x, y in pts]); n_ac = {'lowrise': 4, 'midrise': 7, 'tower': 6}[kind]
    tries = 0
    while n_ac and tries < 300:
        tries += 1; x = cx + random.uniform(-25, 25); y = cy + random.uniform(-25, 25)
        if inner.contains_point((x, y)): made.append(box((x, y, ztop + 0.6), (1.6, 1.0, 1.2), AC)); n_ac -= 1
    if kind == 'lowrise':
        for k in range(2): made.append(cyl((cx + 3 * k - 1.5, cy + 2, ztop + 1.6), 1.0, 2.2, TANK))
    if kind == 'midrise': made.append(box((cx - 2, cy - 2, ztop + 1.5), (4, 4, 3), PARA))
    if kind == 'tower': made.append(box((cx, cy, ztop + 3), (14, 10, 6), PARA))
    return made
out = []
for srcid, kind, style in SAMPLES:
    b = B[srcid]; poly = b['footprint']
    for phase in ('before', 'after'):
        for o in list(sc.collection.objects):
            if o.type in ('MESH', 'CAMERA') and o is not src: bpy.data.objects.remove(o, do_unlink=True)
        src.hide_render = True
        ob = cut(src, poly); zs = [v.co.z for v in ob.data.vertices]; zmin, zmax = min(zs), max(zs)
        if phase == 'before':
            for i, slot in enumerate(ob.material_slots):
                nm = slot.material.name.split('.')[0] if slot.material else 'Roof'; slot.material = old_mat(nm)
        else:
            wall_uvs(ob); wm = new_wall(style, zmin); ob.data.materials.clear(); ob.data.materials.append(wm); ob.data.materials.append(ROOF)
            for f in ob.data.polygons: f.material_index = 1 if f.normal.z > 0.7 else 0
            ups = [(f.area, f.center.z) for f in ob.data.polygons if f.normal.z > 0.9]
            roof_z = max(ups)[1] if ups else zmax             # main roof = largest flat roof face (not the antenna / stair-house top)
            roof_details(ob, kind, poly, roof_z)
        bpy.ops.mesh.primitive_plane_add(size=400, location=(np.mean([p[0] for p in poly]), -np.mean([p[1] for p in poly]), zmin - 0.02)); bpy.context.object.data.materials.append(GROUND)
        cx, cy = np.mean([p[0] for p in poly]), -np.mean([p[1] for p in poly]); hgt = zmax - zmin; size = max(hgt, math.sqrt(b['area_m2']) * 1.6)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
        dist = size * 1.55 + 10; cam.location = (cx - dist * 0.62, cy - dist * 0.78, zmin + hgt * 0.45 + dist * 0.18)
        dvec = Vector((cx, cy, zmin + hgt * 0.45)) - cam.location; cam.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = D + f'renders/{kind}_{phase}.png'; bpy.ops.render.render(write_still=True); out.append(sc.render.filepath); print('rendered', sc.render.filepath, flush=True)
print('done', out)
