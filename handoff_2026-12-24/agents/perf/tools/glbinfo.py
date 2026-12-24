import sys,json,struct,os
for p in sys.argv[1:]:
    d=open(p,'rb').read()
    jl=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+jl])
    acc=j.get('accessors',[]); bv=j.get('bufferViews',[])
    tris=0; verts=0; prims=0
    for m in j.get('meshes',[]):
        for pr in m['primitives']:
            prims+=1
            if 'indices' in pr: tris+=acc[pr['indices']]['count']//3
            verts+=acc[pr['attributes']['POSITION']]['count']
    imgb=sum(bv[i['bufferView']]['byteLength'] for i in j.get('images',[]) if 'bufferView' in i)
    mimes={}
    for i in j.get('images',[]): mimes[i.get('mimeType',i.get('uri','?')[-4:])]=mimes.get(i.get('mimeType',i.get('uri','?')[-4:]),0)+1
    print(f"{os.path.basename(p):24s} {os.path.getsize(p)/2**20:6.1f}MB nodes={len(j.get('nodes',[])):5d} meshes={len(j.get('meshes',[])):4d} prims={prims:5d} tris={tris:8d} verts={verts:8d} mats={len(j.get('materials',[])):3d} imgs={len(j.get('images',[])):3d} {mimes} imgMB={imgb/2**20:.1f} ext={j.get('extensionsUsed',[])}")
