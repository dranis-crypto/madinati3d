import numpy as np, json, sys
from PIL import Image, ImageDraw, ImageFont
d=np.load('tris.npz'); P=d['P']; obj=d['obj']
GX0,GX1,GZ0,GZ1=-90,210,-310,80     # Godot x, z window
S=2.8
W,H=int((GX1-GX0)*S),int((GZ1-GZ0)*S)
im=Image.new('RGB',(W,H),(58,62,68)); dr=ImageDraw.Draw(im)
px=lambda x,y:((x-GX0)*S,(-y-GZ0)*S)      # map (x,y north) -> pixels; Godot z=-y
gpx=lambda x,z:((x-GX0)*S,(z-GZ0)*S)
b=P[obj=='Buildings']
n=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]); ln=np.linalg.norm(n,axis=1)+1e-9; up=n[:,2]/ln>0.5
bz=b[up]; order=np.argsort(bz[:,:,2].mean(1))
for t in bz[order]:
    h=t[:,2].mean(); c=int(min(235,140+h*0.5)); dr.polygon([px(*a[:2]) for a in t],fill=(c,c-4,c-12))
F=ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf',12)
FB=ImageFont.truetype('/home/claude/hospital/tex/IBMPlexSansArabic-Bold.ttf',15)
for x in range(-80,211,20):
    dr.line([gpx(x,GZ0),gpx(x,GZ1)],fill=(80,110,150),width=1); dr.text((gpx(x,GZ0)[0]+2,2),f'{x}',font=F,fill=(150,190,255))
for z in range(-300,81,20):
    dr.line([gpx(GX0,z),gpx(GX1,z)],fill=(80,110,150),width=1); dr.text((2,gpx(GX0,z)[1]+1),f'{z}',font=F,fill=(150,190,255))
# hospital (Godot: x=28+lx, z=-150-ly)
for (x,y,w,h) in [(-20,-4,40,18),(-38,14,60,12),(-38,-4,14,18),(22,-18,14,14)]:
    dr.rectangle((gpx(28+x,-150-y-h),gpx(28+x+w,-150-y)),fill=(215,70,70))
dr.rectangle((gpx(28-38,-150-39),gpx(28+38,-150+39)),outline=(255,140,140),width=2)
dr.text(gpx(10,-160),'HOSPITAL',font=FB,fill='white')
# spawn
dr.ellipse((gpx(-3,-3),gpx(3,3)),fill=(255,220,40)); dr.text(gpx(4,-4),'spawn (0,0)',font=F,fill=(255,230,90))
SITES=json.load(open('sites.json')) if len(sys.argv)>1 else []
for s in SITES:
    x0,z0,x1,z1=s['rect']; col=tuple(s['col'])
    dr.rectangle((gpx(x0,z0),gpx(x1,z1)),outline=col,width=3)
    for r in s.get('bld',[]): dr.rectangle((gpx(r[0],r[1]),gpx(r[2],r[3])),fill=col)
    for r in s.get('park',[]): dr.rectangle((gpx(r[0],r[1]),gpx(r[2],r[3])),outline=(240,240,240),width=1)
    ex,ez=s['entry']; dr.polygon([gpx(ex,ez-3),gpx(ex-3,ez+3),gpx(ex+3,ez+3)] if s.get('face','s')=='s' else [gpx(ex-3,ez),gpx(ex+3,ez-3),gpx(ex+3,ez+3)],fill='white')
    dr.text((gpx(x0,z0)[0]+3,gpx(x0,z0)[1]+2),s['id'],font=FB,fill='white',stroke_width=2,stroke_fill=(0,0,0))
dr.text((W-60,H-24),'N ↑  20 m grid',font=F,fill='white')
im.save(sys.argv[2] if len(sys.argv)>2 else 'site_zoom.png'); print(W,H)
