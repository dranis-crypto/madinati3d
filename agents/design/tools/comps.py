import bpy, numpy as np, sys
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/godot/game/world/tokyo/b11.glb')
# query boxes in Godot coords (x0,z0,x1,z1) -> map y = -z
Q={'laneC':(66,-196,80,-110),'north':(15,-238,85,-196),'bar':(-10,-90,25,-55)}
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    me=o.data; n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]
    e=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
    k,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)
    for name,(x0,z0,x1,z1) in Q.items():
        y0,y1=-z1,-z0
        m=(co[:,0]>x0)&(co[:,0]<x1)&(co[:,1]>y0)&(co[:,1]<y1)
        for c in np.unique(lab[m]):
            p=co[lab==c]
            print(f'{name}: comp x {p[:,0].min():6.1f}..{p[:,0].max():6.1f}  godot z {-p[:,1].max():7.1f}..{-p[:,1].min():7.1f}  height {p[:,2].max()-p[:,2].min():5.1f} m  verts {len(p)}')
