import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/rb/repo/Assets/Animations/all_animations_max_motextr_static/m_idle_breathe_01.max.fbx')
for o in bpy.data.objects: print(o.type,o.name, o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
for a in bpy.data.actions:
    try: fcs=a.layers[0].strips[0].channelbags[0].fcurves
    except Exception: fcs=[]
    print(a.name,a.frame_range,len(fcs),[f.data_path for f in fcs][:3])
