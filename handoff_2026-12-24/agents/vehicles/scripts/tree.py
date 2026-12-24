import bpy, sys, mathutils
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
def tris(o): return sum(len(pl.vertices)-2 for pl in o.data.polygons) if o.type=='MESH' else 0
def bb(o):
    v=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]; return [round(min(x[i] for x in v),2) for i in range(3)]+[round(max(x[i] for x in v),2) for i in range(3)]
def walk(o,d):
    t=tris(o); kids=o.children
    sub=sum(tris(c) for c in o.children_recursive)+t
    if d<=int(sys.argv[-1]):
        print('  '*d+f"{o.name} [{o.type}] tris={t} sub={sub}"+(f" bb={bb(o)}" if o.type=='MESH' else '')+(f" mats={[m.name for m in o.data.materials][:6]}" if o.type=='MESH' else ''))
    for c in kids: walk(c,d+1)
for o in bpy.data.objects:
    if o.parent is None: walk(o,0)
print('TOTAL',sum(tris(o) for o in bpy.data.objects),'imgs',[(i.name,i.size[0]) for i in bpy.data.images][:60])
