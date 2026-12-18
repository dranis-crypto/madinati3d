import bpy
bpy.ops.wm.open_mainfile(filepath='/home/claude/rb/work/rb_12.blend')
R=bpy.data.objects['Rig']
for nm in ('idle','walk'):
    a=bpy.data.actions[nm];R.animation_data.action=a;R.animation_data.action_slot=a.slots[0]
    cb=a.layers[0].strips[0].channelbags[0]
    print(nm,a.frame_range,len(cb.fcurves),[s.identifier for s in a.slots],[f.data_path for f in cb.fcurves if 'upperarm_l' in f.data_path][:2])
    bpy.context.scene.frame_set(20);print(' ',R.pose.bones['upperarm_l'].matrix_basis.to_euler())
