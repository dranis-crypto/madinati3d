import numpy as np, json
from PIL import Image, ImageDraw, ImageFont
B='/home/claude/agents/design/'
d=np.load(B+'tris.npz'); P=d['P']; obj=d['obj']
GX0,GX1,GZ0,GZ1=-95,150,-250,70; S=3.4
W,H=int((GX1-GX0)*S),int((GZ1-GZ0)*S)
im=Image.new('RGB',(W,H),(62,66,72)); dr=ImageDraw.Draw(im,'RGBA')
px=lambda x,y:((x-GX0)*S,(-y-GZ0)*S); g=lambda x,z:((x-GX0)*S,(z-GZ0)*S)
b=P[obj=='Buildings']; n=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]); up=n[:,2]/(np.linalg.norm(n,axis=1)+1e-9)>0.5
bz=b[up]
for t in bz[np.argsort(bz[:,:,2].mean(1))]:
    h=t[:,2].mean(); c=int(min(225,135+h*0.5)); dr.polygon([px(*a[:2]) for a in t],fill=(c,c-4,c-12))
F=ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf',12); FB=ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf',15)
R=lambda r:(g(r[0],r[1]),g(r[2],r[3]))
S_=json.load(open(B+'sites.json'))
for s in S_:
    if s['kind']=='street':
        dr.rectangle(R(s['rect']),fill=(88,90,96)); x0,z0,x1,z1=s['rect']
        if x1-x0>z1-z0:
            for x in np.arange(x0+2,x1-2,6): dr.line([g(x,(z0+z1)/2),g(x+3,(z0+z1)/2)],fill=(240,240,240),width=2)
        else:
            for z in np.arange(z0+2,z1-2,6): dr.line([g((x0+x1)/2,z),g((x0+x1)/2,z+3)],fill=(240,240,240),width=2)
        dr.text(g(x0+2,z0+1),s['id'],font=F,fill=(235,235,235))
for s in S_:
    k=s['kind']; r=s['rect']
    if k=='square':
        dr.rectangle(R(r),fill=(196,186,160)); dr.ellipse((g(4,-10),g(16,2)),outline=(80,120,200),width=3)
        for (x,z) in [(-10,-27),(31,-27),(-10,15),(31,15),(10,-27),(10,15)]: dr.ellipse((g(x-1.5,z-1.5),g(x+1.5,z+1.5)),fill=(70,120,60))
        dr.text(g(r[0]+2,r[1]+1),s['id'],font=FB,fill=(40,40,40))
    if k=='remove':
        dr.rectangle(R(r),outline=(255,60,60),width=2); dr.line([g(r[0],r[1]),g(r[2],r[3])],fill=(255,60,60),width=2); dr.line([g(r[0],r[3]),g(r[2],r[1])],fill=(255,60,60),width=2)
        dr.text(g(r[0],r[3]+0.5),s['id'],font=F,fill=(255,120,120))
    if k=='future':
        dr.rectangle(R(r),outline=(200,200,200),width=2); dr.text(g(r[0]+2,r[1]+2),s['id'],font=F,fill=(220,220,220))
    if k=='lot':
        col=tuple(s['col']); dr.rectangle(R(r),fill=(210,205,195,60),outline=col,width=3)
        for p in s.get('park',[]):
            dr.rectangle(R(p),fill=(78,80,86),outline=(240,240,240),width=1)
        for q in s.get('bld',[]): dr.rectangle(R(q),fill=col+(255,),outline=(255,255,255),width=1)
        ex,ez,f=s['entry']; a=3
        tri={'n':[(ex,ez-a),(ex-a,ez+a/2),(ex+a,ez+a/2)],'e':[(ex+a,ez),(ex-a/2,ez-a),(ex-a/2,ez+a)]}[f]
        dr.polygon([g(*p) for p in tri],fill=(255,255,255),outline=(0,0,0))
        cx=(r[0]+r[2])/2; dr.text(g(r[0]+1,r[3]-5),s['id'],font=FB,fill='white',stroke_width=2,stroke_fill=(0,0,0))
for (x,y,w,h) in [(-20,-4,40,18),(-38,14,60,12),(-38,-4,14,18),(22,-18,14,14)]:
    dr.rectangle((g(28+x,-150-y-h),g(28+x+w,-150-y)),fill=(215,60,60))
dr.rectangle((g(-10,-189),g(66,-111)),outline=(255,140,140),width=2); dr.text(g(0,-130),'HOSPITAL (done)',font=FB,fill='white',stroke_width=2,stroke_fill=(0,0,0))
dr.ellipse((g(-2,-2),g(2,2)),fill=(255,220,40),outline=(0,0,0))
for x in range(-80,151,20):
    dr.line([g(x,GZ0),g(x,GZ0+4)],fill=(150,190,255),width=1); dr.text((g(x,GZ0)[0]+2,14),f'x{x}',font=F,fill=(150,190,255))
for z in range(-240,71,20):
    dr.line([g(GX0,z),g(GX0+4,z)],fill=(150,190,255),width=1); dr.text((2,g(GX0,z)[1]-7),f'z{z}',font=F,fill=(150,190,255))
dr.text((W-210,H-24),'N up (-z) | Godot coords | triangle = entrance',font=F,fill='white')
dr.line([(W-200,H-36),(W-200+20*S,H-36)],fill='white',width=3); dr.text((W-200,H-56),'20 m',font=F,fill='white')
im.save(B+'site_plan.png'); print(W,H)
