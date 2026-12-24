# cast a grid of camera rays over a screen rect of a 640x400 closeup render and report the UV bounding box per image hit
import bpy, sys, json
from mathutils import Vector, geometry
a = sys.argv[sys.argv.index('--') + 1:]; glb = a[0]; cam = [float(x) for x in a[1].split(',')]; rects = [list(map(int, r.split(','))) for r in a[2:]]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
cpos, tgt = Vector(cam[:3]), Vector(cam[3:6]); rot = (tgt - cpos).to_track_quat('-Z', 'Y').to_matrix()
for r in rects:
    u0, v0, u1, v1 = r; res = {}
    for u in range(u0, u1 + 1, 2):
        for v in range(v0, v1 + 1, 2):
            xn = (u + 0.5) / 640 - 0.5; yn = 0.5 - (v + 0.5) / 400
            d = rot @ Vector((xn * 36 / 35, yn * 36 * 400 / 640 / 35, -1)).normalized()
            hit, loc, n, fi, ob, _ = sc.ray_cast(dg, cpos, d)
            if not hit: continue
            me = ob.data; me.calc_loop_triangles(); lp = ob.matrix_world.inverted() @ loc
            mat = ob.material_slots[me.polygons[fi].material_index].material
            img = None
            for nd in mat.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image and any(l.to_socket.name == 'Base Color' for l in nd.outputs[0].links): img = nd.image.name
            best = None
            for lt in me.loop_triangles:
                if lt.polygon_index != fi: continue
                vs = [me.vertices[me.loops[i].vertex_index].co for i in lt.loops]
                w = geometry.barycentric_transform(lp, *vs, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
                e = -min(min(w), 0)
                if best is None or e < best[0]: best = (e, lt, w)
            _, lt, w = best; uv = sum((me.uv_layers.active.data[i].uv * w[k] for k, i in enumerate(lt.loops)), Vector((0, 0)))
            key = (ob.name, mat.name, img)
            b = res.setdefault(key, [9, 9, -9, -9, 0]); b[0] = min(b[0], uv.x); b[1] = min(b[1], 1 - uv.y); b[2] = max(b[2], uv.x); b[3] = max(b[3], 1 - uv.y); b[4] += 1
    print('RECT', r)
    for k, b in sorted(res.items(), key=lambda kv: -kv[1][4]): print('   ', k, 'uv(top-left) x0,y0,x1,y1 =', [round(x, 4) for x in b[:4]], 'n', b[4])
