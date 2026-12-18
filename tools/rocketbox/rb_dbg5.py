import bpy
bpy.ops.wm.open_mainfile(filepath='/home/claude/rb/work/rb_12.blend')
R=bpy.data.objects['Rig']
for t in R.animation_data.nla_tracks:
    for st in t.strips: print(t.name, st.name, st.action.name if st.action else None, st.frame_start, st.frame_end, st.action_frame_start, st.action_frame_end, st.action.frame_range[:] if st.action else '', getattr(st,'action_slot',None))
