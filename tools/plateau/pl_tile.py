# PLATEAU (MLIT Japan, CC BY 4.0) LOD2 tile -> game tile glb: merged buildings, our facade materials, metres, origin-shifted
import bpy, bmesh, sys, json, math, os, random
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; src, out = A[0], A[1]
ORG = json.load(open('/home/claude/plateau/origin.json')) if os.path.exists('/home/claude/plateau/origin.json') else None
S = 100.0                                        # file units -> metres (building heights check out: tallest ~ 200 m)
FAC = [('F001', 24), ('F006', 30), ('F017', 22), ('F021A', 20), ('F022A', 20), ('F023A', 22), ('F024A', 22), ('F025A', 22)]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
o.parent = None
me = o.data; Mw = o.matrix_world.copy(); me.transform(Mw); o.matrix_world.identity()
for x in list(bpy.data.objects):
    if x is not o: bpy.data.objects.remove(x)
me.transform(__import__('mathutils').Matrix.Scale(S, 4))
vs = [v.co for v in me.vertices]
mn = Vector([min(v[i] for v in vs) for i in range(3)]); mx = Vector([max(v[i] for v in vs) for i in range(3)])
if ORG is None:
    ORG = {'x': (mn.x + mx.x) / 2, 'y': (mn.y + mx.y) / 2, 'z': mn.z}; json.dump(ORG, open('/home/claude/plateau/origin.json', 'w'))
me.transform(__import__('mathutils').Matrix.Translation(Vector((-ORG['x'], -ORG['y'], -ORG['z']))))
for m in list(me.materials): pass
me.materials.clear()
for n, _ in FAC: me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
me.materials.append(bpy.data.materials.new('Roof'))
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.03)
bm.normal_update()
for f in [f for f in bm.faces if f.normal.z < -0.7]: bm.faces.remove(f)      # undersides nobody sees
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
uv = bm.loops.layers.uv.verify()
# one facade per building (connected island)
seen = set(); nb = 0
for f0 in bm.faces:
    if f0.index in seen: continue
    stack = [f0]; isl = []
    seen.add(f0.index)
    while stack:
        f = stack.pop(); isl.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); stack.append(g)
    c = sum((f.calc_center_median() for f in isl), Vector()) / len(isl)
    h = max(v.co.z for f in isl for v in f.verts) - min(v.co.z for f in isl for v in f.verts)
    random.seed(int(c.x * 7.3) * 1000003 + int(c.y * 3.1))
    k = random.randrange(len(FAC)) if h > 9 else random.choice([3, 4])
    nb += 1
    W = FAC[k][1]
    for f in isl:
        if abs(f.normal.z) < 0.35:
            t = Vector((0, 0, 1)).cross(f.normal); t.normalize() if t.length > 1e-6 else None
            f.material_index = k
            for l in f.loops: l[uv].uv = (l.vert.co.dot(t) / W, l.vert.co.z / W)
        else:
            f.material_index = len(FAC)
            for l in f.loops: l[uv].uv = (l.vert.co.x / 8.0, l.vert.co.y / 8.0)
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
vs = [v.co for v in me.vertices]
mn = Vector([min(v[i] for v in vs) for i in range(3)]); mx = Vector([max(v[i] for v in vs) for i in range(3)])
o.name = 'Buildings_' + os.path.basename(src)[:8]
print('TILE', os.path.basename(src)[:8], 'buildings', nb, 'faces', len(me.polygons), 'min', [round(x) for x in mn], 'max', [round(x) for x in mx])
json.dump({'min': list(mn), 'max': list(mx)}, open(out.replace('.glb', '.json'), 'w'))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_materials='PLACEHOLDER')
