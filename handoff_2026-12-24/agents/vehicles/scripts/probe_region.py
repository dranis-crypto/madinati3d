# list faces by object/material whose centre lies in a box (Godot coords: x, y_up, z_forward) -> helps target emblem geometry
import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; glb = a[0]; boxes = [list(map(float, b.split(','))) for b in a[1:]]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
for b in boxes:
    x0, x1, y0, y1, z0, z1 = b
    print('BOX', b)
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        M = o.matrix_world; me = o.data; agg = {}
        for p in me.polygons:
            c = M @ p.center; gx, gy, gz = c.x, c.z, -c.y
            if x0 <= gx <= x1 and y0 <= gy <= y1 and z0 <= gz <= z1:
                k = me.materials[p.material_index].name if me.materials else '-'
                s = agg.setdefault(k, [0, [9, -9], [9, -9], [9, -9]]); s[0] += 1
                for i, v in enumerate((gx, gy, gz)): s[i + 1][0] = min(s[i + 1][0], v); s[i + 1][1] = max(s[i + 1][1], v)
        for k, s in agg.items(): print('  ', o.name, k, s[0], 'x', [round(v, 2) for v in s[1]], 'y', [round(v, 2) for v in s[2]], 'z', [round(v, 2) for v in s[3]])
