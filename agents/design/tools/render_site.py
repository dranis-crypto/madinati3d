import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
d=np.load('tris.npz'); P=d['P']; obj=d['obj']
X0,X1,Y0,Y1=-320,380,-170,530; S=1.6   # px per m
W,H=int((X1-X0)*S),int((Y1-Y0)*S)
im=Image.new('RGB',(W,H),(48,52,58)); dr=ImageDraw.Draw(im)
px=lambda x,y:((x-X0)*S,(Y1-y)*S)
# ground elevation tint
g=P[obj=='Ground']
for t in g:
    z=t[:,2].mean(); v=int(np.clip(40+(z-2)*3,30,110)); dr.polygon([px(*a[:2]) for a in t],fill=(v,v+4,v+10))
b=P[obj=='Buildings']
n=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]); ln=np.linalg.norm(n,axis=1)+1e-9; up=n[:,2]/ln>0.5
bz=b[up]; order=np.argsort(bz[:,:,2].mean(1))
for t in bz[order]:
    h=t[:,2].mean(); c=int(min(240,150+h*0.5)); dr.polygon([px(*a[:2]) for a in t],fill=(c,c-4,c-12))
# hospital footprint (local -> map: +28,+150)
for (x,y,w,h) in [(-20,-4,40,18),(-38,14,60,12),(-38,-4,14,18),(22,-18,14,14)]:
    a=px(28+x,150+y+h); bb=px(28+x+w,150+y); dr.rectangle((a,bb),fill=(220,60,60))
a=px(28-38,150+39);bb=px(28+38,150-39); dr.rectangle((a,bb),outline=(255,120,120),width=2)
F=ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf',13)
for x in range(-300,381,50):
    dr.line([px(x,Y0),px(x,Y1)],fill=(90,140,200),width=1); dr.text((px(x,Y1)[0]+2,2),f'x{x}',font=F,fill=(140,190,255))
for y in range(-150,531,50):
    dr.line([px(X0,y),px(X1,y)],fill=(90,140,200),width=1); dr.text((2,px(X0,y)[1]+1),f'z{-y}',font=F,fill=(140,190,255))
dr.text(px(28-10,150+2),'HOSP',font=F,fill='white')
im.save('site_overview.png')
print(W,H)
