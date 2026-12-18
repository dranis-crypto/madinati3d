# Dacia Logan 2009 (Sketchfab, Dave Love, CC-BY) -> game glb: Body + 4 wheel nodes, metres, ground at z=0, front = -Y
import bpy, bmesh, math
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/cars/logan_src/source/dacia_logan.glb')
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
for x in list(bpy.data.objects):
    if x is not o: bpy.data.objects.remove(x)
M = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data.transform(M)
me = o.data; bb = [v.co.copy() for v in me.vertices]
L = max(v.y for v in bb) - min(v.y for v in bb); s = 4.29 / L
mn = Vector([min(v[i] for v in bb) for i in range(3)]); mx = Vector([max(v[i] for v in bb) for i in range(3)])
c = (mn + mx) / 2
# headlights are at +Y: turn 180 deg so the front points -Y (Blender convention -> glTF +Z)
me.transform(Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation(Vector((-c.x, -c.y, -mn.z))))
# wheels: wheel-material faces in the four corners (re-found on the current mesh before each split)
wi = [i for i, m in enumerate(me.materials) if m.name == 'Wheelrb1Mtl'][0]
def corner(p):
    if abs(p.x) > 0.53 and 0.93 < abs(p.y) < 1.7: return ('F' if p.y < 0 else 'R') + ('L' if p.x > 0 else 'R')
info = {}
bpy.context.view_layer.objects.active = o
for k in ('FL', 'FR', 'RL', 'RR'):
    me = o.data
    for p in me.polygons: p.select = (p.material_index == wi and corner(p.center) == k)
    for e in me.edges: e.select = False
    for v in me.vertices: v.select = False
    for p in me.polygons:
        if p.select:
            for vi in p.vertices: me.vertices[vi].select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    w = [x for x in bpy.data.objects if x is not o and not x.name.startswith('Wheel_')][0]; w.name = 'Wheel_' + k
    vs = [v.co for v in w.data.vertices]; cmin = Vector([min(v[i] for v in vs) for i in range(3)]); cmax = Vector([max(v[i] for v in vs) for i in range(3)])
    ctr = (cmin + cmax) / 2; w.data.transform(Matrix.Translation(-ctr)); w.location = ctr
    info[k] = (tuple(round(x, 3) for x in ctr), round((cmax.z - cmin.z) / 2, 3), round(cmax.x - cmin.x, 3), len(w.data.polygons))
print('WHEELS', info)
for w in [x for x in bpy.data.objects if x.name.startswith('Wheel_')]:
    bpy.context.view_layer.objects.active = w; d_ = w.modifiers.new('d', 'DECIMATE'); d_.ratio = 0.3; bpy.ops.object.modifier_apply(modifier='d')
bpy.context.view_layer.objects.active = o
# driver door (front left = +X side): cut it out of the body so it can swing open on its front hinge
import bmesh as _bm
DOOR_Y = (-0.98, 0.12); DOOR_Z = (0.28, 1.32)
me = o.data
for p in me.polygons:
    c = p.center; mn_ = me.materials[p.material_index].name if me.materials else ''
    p.select = (c.x > 0.55 and DOOR_Y[0] < c.y < DOOR_Y[1] and DOOR_Z[0] < c.z < DOOR_Z[1] and 'Wheel' not in mn_)
for v in me.vertices: v.select = False
for p in me.polygons:
    if p.select:
        for vi in p.vertices: me.vertices[vi].select = True
bpy.context.view_layer.objects.active = o
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
d_ = [x for x in bpy.data.objects if x is not o and not x.name.startswith('Wheel_')][0]; d_.name = 'Door_FL'
dv = [v.co for v in d_.data.vertices]
hinge = Vector((max(v.x for v in dv) - 0.04, min(v.y for v in dv), (DOOR_Z[0] + DOOR_Z[1]) / 2))
d_.data.transform(Matrix.Translation(-hinge)); d_.location = hinge
print('DOOR', len(d_.data.polygons), 'hinge', [round(x, 3) for x in hinge])
o.name = 'Body'
print('WHEELS', info)
for w in [x for x in bpy.data.objects if x.name.startswith('Wheel_')]:
    bpy.context.view_layer.objects.active = w; d_ = w.modifiers.new('d', 'DECIMATE'); d_.ratio = 0.3; bpy.ops.object.modifier_apply(modifier='d')
bpy.context.view_layer.objects.active = o
# lighter body for phones
mod = o.modifiers.new('dec', 'DECIMATE'); mod.ratio = 0.55
bpy.ops.object.modifier_apply(modifier='dec')
print('body faces', len(o.data.polygons), 'dims', [round(x, 2) for x in o.dimensions])
for im in bpy.data.images:
    if im.size[0] > 1024: im.scale(1024, int(1024 * im.size[1] / im.size[0]))
bpy.ops.export_scene.gltf(filepath='/home/claude/godot/game/models/car_logan.glb', export_format='GLB', export_yup=True, export_apply=True, export_image_format='AUTO')
print('DONE')
