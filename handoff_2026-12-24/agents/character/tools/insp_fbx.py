# Inspect a Rocketbox clip fbx: objects, bones, fcurves summary, helper motion.  python3 insp_fbx.py -- file.fbx
import bpy, sys, math
p = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=p)
sc = bpy.context.scene
for o in bpy.data.objects:
    ad = o.animation_data; act = ad.action if ad else None
    print('OBJ', o.name, o.type, 'parent', o.parent.name if o.parent else None, 'loc', tuple(round(x, 3) for x in o.location), 'rot', tuple(round(math.degrees(x), 1) for x in o.rotation_euler), 'scale', tuple(round(x, 3) for x in o.scale), 'act', act.name if act else None)
    if o.type == 'ARMATURE': print('  bones', len(o.data.bones), [b.name for b in o.data.bones][:6])
for a in bpy.data.actions:
    try: fcs = [f for l in a.layers for s in l.strips for cb in s.channelbags for f in cb.fcurves]
    except Exception: fcs = list(a.fcurves)
    print('ACT', a.name, a.frame_range[:], len(fcs), 'fps', sc.render.fps)
    for f in fcs:
        if f.data_path in ('location', 'rotation_euler', 'rotation_quaternion') or 'Pelvis' in f.data_path and 'location' in f.data_path or '"Bip01"' in f.data_path:
            ys = [k.co.y for k in f.keyframe_points]
            print('   ', f.data_path, f.array_index, 'n', len(ys), 'first', round(ys[0], 3), 'last', round(ys[-1], 3), 'min', round(min(ys), 3), 'max', round(max(ys), 3))
