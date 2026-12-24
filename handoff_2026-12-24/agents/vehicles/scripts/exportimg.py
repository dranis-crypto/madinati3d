import bpy, sys, os
a=sys.argv[sys.argv.index('--')+1:]; src,outdir,names=a[0],a[1],a[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); os.makedirs(outdir,exist_ok=True)
for n in names:
    i=bpy.data.images[n]; i.filepath_raw=os.path.join(outdir,n+'.png'); i.file_format='PNG'; i.save(); print('saved',n,i.size[:])
