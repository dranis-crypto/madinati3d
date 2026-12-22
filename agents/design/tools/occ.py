import numpy as np
from PIL import Image, ImageDraw
d=np.load('tris.npz'); P=d['P']; obj=d['obj']
X0,X1,Y0,Y1=-320,380,-170,530; S=1.0
W,H=int(X1-X0),int(Y1-Y0)
occ=Image.new('L',(W,H),0); dr=ImageDraw.Draw(occ)
px=lambda x,y:((x-X0)*S,(Y1-y)*S)
for t in P[obj=='Buildings']: dr.polygon([px(*a[:2]) for a in t],fill=255)
for (x,y,w,h) in [(-38,-39,76,78)]:
    dr.rectangle((px(28+x,150+y+h),px(28+x+w,150+y)),fill=128)
O=np.array(occ)
# ground z grid via barycentric-free approx: nearest triangle centroid
g=P[obj=='Ground']; gc=g.mean(1)
def gz(x,y):
    i=np.argmin((gc[:,0]-x)**2+(gc[:,1]-y)**2); return gc[i,2]
print('cols = Godot x; rows = Godot z; # building, H hospital, number = ground y (rounded)')
xs=range(-60,221,10); print('      '+''.join(f'{x:>4}' for x in xs))
for zg in range(-320,61,10):
    y=-zg; row=''
    for x in xs:
        c=O[int(Y1-y)-5:int(Y1-y)+5, int(x-X0)-5:int(x-X0)+5]
        if (c==128).mean()>0.5: row+='   H'
        elif (c==255).mean()>0.3: row+='   #'
        else: row+=f'{gz(x,y):4.0f}'
    print(f'{zg:5} '+row)
np.save('occ.npy',O)
