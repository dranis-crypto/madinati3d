import bpy, bmesh, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/claude/cars/logan_src/source/dacia_logan.glb')
o=[x for x in bpy.data.objects if x.type=='MESH'][0]
me=o.data; M=o.matrix_world
from collections import defaultdict
st=defaultdict(lambda:[0,[1e9]*3,[-1e9]*3])
for p in me.polygons:
    s=st[me.materials[p.material_index].name]; s[0]+=1
    c=M@p.center
    for i in range(3): s[1][i]=min(s[1][i],c[i]); s[2][i]=max(s[2][i],c[i])
for k,v in st.items(): print(k,v[0],[round(x,2) for x in v[1]],[round(x,2) for x in v[2]])
# loose parts of wheel-ish geometry: polygons whose centre lies in wheel zones (low z, near corners)
bm=bmesh.new(); bm.from_mesh(me); bm.transform(M)
low=[f for f in bm.faces if f.calc_center_median().z<3.2 and abs(f.calc_center_median().x)>2.6]
print('low outer faces',len(low))
import collections
q=collections.Counter((round(f.calc_center_median().x>0), round(f.calc_center_median().y>0)) for f in low); print(q)
