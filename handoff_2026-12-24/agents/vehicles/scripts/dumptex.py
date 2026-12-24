import bpy, sys, os
a=sys.argv[sys.argv.index('--')+1:]; src,outdir=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
os.makedirs(outdir,exist_ok=True)
# map image -> materials/sockets using it
use={}
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:
            for l in n.outputs[0].links: use.setdefault(n.image.name,[]).append(m.name+':'+l.to_socket.name)
for i in bpy.data.images:
    if i.size[0]==0: continue
    i.scale(min(512,i.size[0]),min(512,i.size[1]) if i.size[0]>=i.size[1] else min(512,i.size[1]))
    i.filepath_raw=os.path.join(outdir,i.name+'.png'); i.file_format='PNG'; i.save()
    print('IMG',i.name,use.get(i.name))
