# Build one averaged, looping run cycle (canonical body frame: +X = body left, +Z = up, -Y = forward)
import json,numpy as np,sys
d=json.load(open('os_front.json'));fps=d['fps']
W=np.array([f['w'] for f in d['frames']])[:,:,:3]  # T,33,3
V=np.array([f['w'] for f in d['frames']])[:,:,3]
# MP world: x image-right, y down, z away from camera. -> blender-ish
P=np.stack([W[...,0],W[...,2],-W[...,1]],-1)
def nrm(v): return v/np.linalg.norm(v,axis=-1,keepdims=True)
# handedness check: forward from cross must agree with nose ahead of ears
L=P[:,23]-P[:,24];U=(P[:,11]+P[:,12])/2-(P[:,23]+P[:,24])/2
F=-np.cross(U,L);nose=P[:,0]-(P[:,7]+P[:,8])/2
s=np.sign(np.mean(np.sum(nrm(F)*nrm(nose),-1)));print('handedness dot',np.mean(np.sum(nrm(F)*nrm(nose),-1)))
if s<0: P[...,0]*=-1
def smooth(a,w):
    k=np.ones(w)/w;return np.stack([np.convolve(np.pad(a[:,i],(w//2,w-1-w//2),mode='edge'),k,'valid') for i in range(a.shape[1])],1)
def canon(seg):
    Q=P[seg].copy();T=len(Q)
    L=smooth(Q[:,23]-Q[:,24],int(fps*.7));yaw=np.arctan2(L[:,1],L[:,0])
    c,s_=np.cos(-yaw),np.sin(-yaw)
    R=np.zeros((T,3,3));R[:,0,0]=c;R[:,0,1]=-s_;R[:,1,0]=s_;R[:,1,1]=c;R[:,2,2]=1
    return np.einsum('tij,tkj->tki',R,Q)
def cycles(Q):
    sig=Q[:,27,1]-Q[:,28,1]   # ankle fore-aft difference (L-R)
    sig=np.convolve(sig-np.mean(sig),np.ones(3)/3,'same');z=list(np.where((sig[:-1]<0)&(sig[1:]>=0))[0])
    m=np.median(np.diff(z));zz=[z[0]]
    for v in z[1:]:
        if v-zz[-1]>.6*m: zz.append(v)
    return sig,np.array(zz)
def average(Q,z,N):
    cs=[]
    for a,b in zip(z[:-1],z[1:]):
        if b-a>1.5*np.median(np.diff(z)): continue
        t=np.linspace(a,b,N,endpoint=False);i0=np.floor(t).astype(int);fr=(t-i0)[:,None,None]
        cs.append(Q[i0]*(1-fr)+Q[np.minimum(i0+1,len(Q)-1)]*fr)
    cs=np.array(cs);return cs.mean(0),cs.std(0).mean(),len(cs)
seg_side=slice(int(5.2*fps),int(10.8*fps));seg_front=slice(int(1.3*fps),int(4.4*fps))
S=canon(seg_side);Fr=canon(seg_front)
ss,zs=cycles(S);sf,zf=cycles(Fr)
ps=np.diff(zs);pf=np.diff(zf);print('side periods',ps,'front periods',pf)
N=int(round(np.median(ps)));AS,sd1,n1=average(S,zs,N);AF,sd2,n2=average(Fr,zf,N)
print('N',N,'cycles',n1,n2,'spread',sd1,sd2)
# align front phase to side via ankle height difference
hs=AS[:,27,2]-AS[:,28,2];hf=AF[:,27,2]-AF[:,28,2]
sh=max(range(N),key=lambda k:np.dot(hs,np.roll(hf,-k)));AF=np.roll(AF,-sh,0);print('phase shift',sh,'corr',np.corrcoef(hs,np.roll(hf,0))[0,1])
# level the sagittal plane: stance ankle path should be horizontal (in side clip)
low=np.minimum(AS[:,27,2],AS[:,28,2]);st=np.where(AS[:,27,2]<AS[:,28,2],27,28)
pts=np.array([AS[i,st[i],1:] for i in range(N) if AS[i,st[i],2]<np.percentile(low,40)])
slope=np.polyfit(pts[:,0],pts[:,1],1)[0];ang=np.arctan(slope);print('ground tilt deg',np.degrees(ang))
def rotx(A,a):
    c,s_=np.cos(a),np.sin(a);R=np.array([[1,0,0],[0,c,-s_],[0,s_,c]]);return A@R.T
AS=rotx(AS,-ang)
# front clip: level using its own up average vs side
uS=np.mean((AS[:,11]+AS[:,12])/2-(AS[:,23]+AS[:,24])/2,0);uF=np.mean((AF[:,11]+AF[:,12])/2-(AF[:,23]+AF[:,24])/2,0)
aS=np.arctan2(uS[1],uS[2]);aF=np.arctan2(uF[1],uF[2]);AF=rotx(AF,aS-aF)
print('lean deg side',np.degrees(aS),'front was',np.degrees(aF))
# combine: lateral X from front clip, Y/Z from side
C=AS.copy();C[...,0]=AF[...,0]
# speed: stance foot backward speed
vel=[];
for i in range(N):
    j=(i+1)%N;k=st[i]
    if AS[i,k,2]<np.percentile(low,30): vel.append((AS[j,k,1]-AS[i,k,1])*fps)
print('stance foot speed m/s',np.median(vel),'cycle s',N/fps)
json.dump({'fps':fps,'N':N,'side':AS.tolist(),'front':AF.tolist(),'comb':C.tolist(),'speed':float(np.median(vel))},open('run_cycle.json','w'))
