import bpy
bpy.ops.wm.open_mainfile(filepath='/home/claude/rb/work/rb_12.blend')
a=bpy.data.actions['walk'];cb=a.layers[0].strips[0].channelbags[0]
for f in cb.fcurves:
    if 'location' in f.data_path:
        ys=[k.co.y for k in f.keyframe_points]
        if max(ys)-min(ys)>0.5: print(f.data_path,f.array_index,round(min(ys),2),round(max(ys),2),round(ys[-1]-ys[0],2))
R=bpy.data.objects['Rig'];print('rig loc',R.location,R.rotation_euler,R.scale)
