import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/cars/logan_src/source/dacia_logan.glb')
o=[x for x in bpy.data.objects if x.type=='MESH'][0]; me=o.data; M=o.matrix_world
wi=[i for i,m in enumerate(me.materials) if m.name=='Wheelrb1Mtl'][0]
C=np.array([list(M@p.center) for p in me.polygons if p.material_index==wi])
h,e=np.histogram(C[:,1],bins=40); print('y hist',list(zip(np.round(e[:-1],1),h)))
h,e=np.histogram(C[:,0],bins=20); print('x hist',list(zip(np.round(e[:-1],1),h)))
