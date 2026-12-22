# remove the PLATEAU buildings (and their facade pieces) that stand on the new Midtown roads / sidewalks
import sys, json, bpy, bmesh, numpy as np, shapely, shapely.wkb
from shapely.geometry import MultiPoint, Point
from shapely.strtree import STRtree
SRC = '/home/claude/godot/game/world/tokyo/'; OUT = '/home/claude/roadint/out/'
FP = shapely.wkb.loads(open('/home/claude/roadgen/work/midtown_footprint.wkb', 'rb').read())
FPs = FP.buffer(-1.0)                      # road core: anything standing in it must go
report = {}
for t in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC + 'b%s.glb' % t)
    dele_b = dele_t = keep_b = 0
    for ob in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = ob.data; mw = ob.matrix_world
        V = np.array([tuple(mw @ v.co) for v in me.vertices])          # blender z-up: godot x = x, godot z = -y
        GX, GZ = V[:, 0], -V[:, 1]
        if GX.max() < FP.bounds[0] - 50 or GX.min() > FP.bounds[2] + 50 or GZ.max() < FP.bounds[1] - 50 or GZ.min() > FP.bounds[3] + 50: continue
        # weld by position -> connected parts (one building, or one facade piece)
        key = {}; vid = np.zeros(len(V), int)
        for i, p in enumerate(np.round(V, 2)):
            vid[i] = key.setdefault(tuple(p), len(key))
        par = list(range(len(key)))
        def f(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        polys = [list(p.vertices) for p in me.polygons]
        for vs in polys:
            r0 = f(vid[vs[0]])
            for v in vs[1:]:
                r = f(vid[v])
                if r != r0: par[r] = r0
        comp = {}
        for pi, vs in enumerate(polys): comp.setdefault(f(vid[vs[0]]), []).append(pi)
        info = []
        for c, pis in comp.items():
            vv = sorted({v for pi in pis for v in polys[pi]})
            hull = MultiPoint(list(zip(GX[vv], GZ[vv]))).convex_hull
            info.append([c, pis, hull, hull.area])
        big = [x for x in info if x[3] >= 4.0]; thin = [x for x in info if x[3] < 4.0]
        rem = set()
        for x in big:
            if x[2].intersection(FP).area > 4.0: rem.add(x[0])
        tree = STRtree([x[2] for x in big]) if big else None
        for x in thin:
            hit = x[2].buffer(0.2).intersection(FPs).area > 0.5
            if not hit and tree is not None:
                j = tree.nearest(x[2].centroid)
                if big[j][0] in rem and big[j][2].distance(x[2]) < 1.5: hit = True
            if hit: rem.add(x[0])
        dele_b += sum(1 for x in big if x[0] in rem); keep_b += sum(1 for x in big if x[0] not in rem); dele_t += sum(1 for x in thin if x[0] in rem)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        kill = [bm.faces[pi] for x in info if x[0] in rem for pi in x[1]]
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
    report[t] = {'buildings_removed': dele_b, 'buildings_kept_near': keep_b, 'pieces_removed': dele_t}
    bpy.ops.export_scene.gltf(filepath=OUT + 'b%s.glb' % t, export_format='GLB', export_materials='EXPORT', export_normals=True, export_apply=False, export_yup=True)
    print('TILE', t, report[t], flush=True)
json.dump(report, open(OUT + 'report_%s.json' % '_'.join(sys.argv[1:]), 'w'))
