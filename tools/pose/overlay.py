import json,cv2,sys,numpy as np
src,js,out=sys.argv[1],sys.argv[2],sys.argv[3]; idx=[int(x) for x in sys.argv[4].split(',')]
d=json.load(open(js));cap=cv2.VideoCapture(src)
E=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,31),(28,32),(0,11),(0,12)]
tiles=[]
for k in idx:
    cap.set(cv2.CAP_PROP_POS_FRAMES,k);ok,fr=cap.read();H,W=fr.shape[:2]
    f=d['frames'][k];n=np.array(f['n'])*[W,H];w=np.array(f['w'])[:,:3]
    for a,b in E: cv2.line(fr,tuple(map(int,n[a])),tuple(map(int,n[b])),(0,255,0),3)
    xs,ys=n[:,0],n[:,1];x0,x1=int(max(xs.min()-80,0)),int(min(xs.max()+80,W));y0,y1=int(max(ys.min()-80,0)),int(min(ys.max()+60,H))
    c=cv2.resize(fr[y0:y1,x0:x1],None,fx=360/(y1-y0),fy=360/(y1-y0))
    # side view of 3D world pose (z depth vs y)
    s=np.full((360,240,3),30,np.uint8);P=np.stack([w[:,2],w[:,1]],1)*160+[120,180]
    for a,b in E: cv2.line(s,tuple(map(int,P[a])),tuple(map(int,P[b])),(0,200,255) if a%2 else (255,120,0),2)
    tiles.append(np.hstack([c,s]))
mh=max(t.shape[1] for t in tiles);tiles=[cv2.copyMakeBorder(t,0,0,0,mh-t.shape[1],cv2.BORDER_CONSTANT) for t in tiles]
cv2.imwrite(out,np.vstack([np.hstack(tiles[:2]),np.hstack(tiles[2:4])]) if len(tiles)==4 else np.hstack(tiles))
