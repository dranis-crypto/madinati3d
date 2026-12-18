import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/claude/plateau/lod2/53394611_bldg_6677.fbx')
ims=sorted([i for i in bpy.data.images if i.size[0]>0],key=lambda i:-i.size[0]*i.size[1])
print('n',len(ims),'largest',[i.size[:] for i in ims[:5]],'median',ims[len(ims)//2].size[:])
for k,i in enumerate(ims[:6]+ims[len(ims)//2:len(ims)//2+6]):
    i.filepath_raw=f'/tmp/plt_{k:02d}.png'; i.file_format='PNG'; i.save()
