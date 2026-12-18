import bpy
bpy.ops.wm.open_mainfile(filepath='/home/claude/rb/work/rb_12.blend')
R=bpy.data.objects['Rig'];a=bpy.data.actions['walk']
print('slots',[ (s.identifier,s.target_id_type) for s in a.slots], 'layers',len(a.layers))
R.animation_data.action=a
print('slot now',R.animation_data.action_slot, 'suitable',[s.identifier for s in R.animation_data.action_suitable_slots] if hasattr(R.animation_data,'action_suitable_slots') else '')
try: R.animation_data.action_slot=a.slots[0]
except Exception as e: print('ERR',e)
print('slot after',R.animation_data.action_slot)
cb=a.layers[0].strips[0].channelbags[0]; print('fc',len(cb.fcurves),[f.data_path for f in cb.fcurves[:4]])
bpy.context.scene.frame_set(10); print(R.pose.bones['Bip01 L Thigh'].matrix_basis.to_euler())
print([t.name for t in R.animation_data.nla_tracks])
