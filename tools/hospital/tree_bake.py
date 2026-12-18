import bpy, math, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.film_transparent = True
sc.render.resolution_x = 1024; sc.render.resolution_y = 1024; sc.view_settings.view_transform = 'Standard'
bpy.ops.import_scene.gltf(filepath='/home/claude/assets/trees/island_tree_01/island_tree_01_1k.gltf')
o = [o for o in sc.objects if o.type == 'MESH'][0]
for m in o.data.materials: 
    if hasattr(m, 'blend_method'): m.blend_method = 'OPAQUE'
pts = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
print('BB', mn, mx)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.85, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 2.5; so = bpy.data.objects.new('s', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(35), 0, math.radians(20))
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; S = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z) * 1.02; cam.ortho_scale = S
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2; cz = mn.z + S / 2
open('/home/claude/hospital/tree/info.txt', 'w').write(f'{S} {mn.z} {cx} {cy}\n')
for i, a in enumerate((0, 90)):
    r = math.radians(a); co.location = (cx + 30 * math.sin(r), cy - 30 * math.cos(r), cz); co.rotation_euler = (math.radians(90), 0, r)
    sc.render.filepath = f'/home/claude/hospital/tree/card{i}.png'; bpy.ops.render.render(write_still=True)
# low poly trunk: keep only material 0, decimate
bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
for p in o.data.polygons: p.select = p.material_index != 0
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 0.08; bpy.ops.object.modifier_apply(modifier='d')
print('TRUNK', len(o.data.polygons))
bpy.ops.export_scene.gltf(filepath='/home/claude/hospital/tree/trunk.glb', use_selection=True, export_format='GLB')
