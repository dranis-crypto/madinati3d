import json,numpy as np,cv2,sys
d=json.load(open(sys.argv[1]));A=np.array(d[sys.argv[2]]);N=len(A)
E=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,31),(28,32),(0,11),(0,12)]
rows=[]
for view in ('front','side'):
    tiles=[]
    for i in range(0,N,max(1,N//8))[:8]:
        im=np.full((260,160,3),25,np.uint8);p=A[i]
        xy=np.stack([p[:,0] if view=='front' else -p[:,1], -p[:,2]],1)*150+[80,130]
        for a,b in E:
            col=(0,200,255) if a%2 else (255,140,0)
            cv2.line(im,tuple(map(int,xy[a])),tuple(map(int,xy[b])),col,2,cv2.LINE_AA)
        cv2.putText(im,view+str(i),(4,14),0,.4,(255,255,255),1);tiles.append(im)
    rows.append(np.hstack(tiles))
cv2.imwrite(sys.argv[3],np.vstack(rows))
