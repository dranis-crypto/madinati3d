import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/ual/universal_animation_librarystandard/Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb')
print('fps',bpy.context.scene.render.fps)
for n in ['Jump_Start','Jump_Loop','Jump_Land','Driving_Loop','Sitting_Enter','Sitting_Exit','Interact']:
    a=bpy.data.actions[n]
    try: fcs=[f for l in a.layers for s in l.strips for cb in s.channelbags for f in cb.fcurves]
    except Exception: fcs=a.fcurves
    ks=[k.co.x for f in fcs for k in f.keyframe_points]
    print(n,a.frame_range[:],min(ks),max(ks),len(fcs))
