import bpy, numpy as np, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
X0,X1,Y0,Y1=-320,380,-170,530
out={}
for f in ['g11','b11']:
    bpy.ops.import_scene.gltf(filepath=f'/home/claude/godot/game/world/tokyo/{f}.glb')
tris=[];mats=[];kind=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    me=o.data; me.calc_loop_triangles()
    n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]
    t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
    mi=np.empty(len(me.loop_triangles),int); me.loop_triangles.foreach_get('material_index',mi)
    P=co[t]; c=P.mean(1)
    m=(c[:,0]>X0)&(c[:,0]<X1)&(c[:,1]>Y0)&(c[:,1]<Y1)
    names=[ (s.name if s else 'none') for s in me.materials]
    print(o.name, len(t), m.sum(), names)
    tris.append(P[m]); mats+= [names[i] if i<len(names) else 'none' for i in mi[m]]; kind+=[o.name]*int(m.sum())
np.savez('/home/claude/agents/design/tris.npz',P=np.concatenate(tris),mat=np.array(mats),obj=np.array(kind))
