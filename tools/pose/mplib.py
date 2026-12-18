import json,numpy as np
def load(path):
    d=json.load(open(path));fps=d['fps']
    W=np.array([f['w'] for f in d['frames']])[:,:,:3]
    P=np.stack([W[...,0],W[...,2],-W[...,1]],-1)
    return P,fps
def smooth(a,w):
    k=np.ones(w)/w;return np.stack([np.convolve(np.pad(a[:,i],(w//2,w-1-w//2),mode='edge'),k,'valid') for i in range(a.shape[1])],1)
def canon(P,fps,seg,win=.7):
    Q=P[seg].copy();T=len(Q)
    L=smooth(Q[:,23]-Q[:,24],max(1,int(fps*win)));yaw=np.arctan2(L[:,1],L[:,0])
    c,s_=np.cos(-yaw),np.sin(-yaw);R=np.zeros((T,3,3));R[:,0,0]=c;R[:,0,1]=-s_;R[:,1,0]=s_;R[:,1,1]=c;R[:,2,2]=1
    return np.einsum('tij,tkj->tki',R,Q)
def cycles(Q):
    sig=Q[:,27,1]-Q[:,28,1];sig=np.convolve(sig-np.mean(sig),np.ones(3)/3,'same');z=list(np.where((sig[:-1]<0)&(sig[1:]>=0))[0])
    m=np.median(np.diff(z));zz=[z[0]]
    for v in z[1:]:
        if v-zz[-1]>.6*m: zz.append(v)
    return np.array(zz)
def average(Q,z,N):
    cs=[];md=np.median(np.diff(z))
    for a,b in zip(z[:-1],z[1:]):
        if b-a>1.5*md: continue
        t=np.linspace(a,b,N,endpoint=False);i0=np.floor(t).astype(int);fr=(t-i0)[:,None,None]
        cs.append(Q[i0]*(1-fr)+Q[np.minimum(i0+1,len(Q)-1)]*fr)
    return np.array(cs).mean(0),len(cs)
def rotx(A,a):
    c,s_=np.cos(a),np.sin(a);R=np.array([[1,0,0],[0,c,-s_],[0,s_,c]]);return A@R.T
def level(A):
    N=len(A);low=np.minimum(A[:,27,2],A[:,28,2]);st=np.where(A[:,27,2]<A[:,28,2],27,28)
    pts=np.array([A[i,st[i],1:] for i in range(N) if A[i,st[i],2]<np.percentile(low,40)])
    ang=np.arctan(np.polyfit(pts[:,0],pts[:,1],1)[0]);return rotx(A,-ang),np.degrees(ang)
def speed(A,fps):
    N=len(A);low=np.minimum(A[:,27,2],A[:,28,2]);st=np.where(A[:,27,2]<A[:,28,2],27,28);v=[]
    for i in range(N):
        k=st[i]
        if A[i,k,2]<np.percentile(low,30): v.append((A[(i+1)%N,k,1]-A[i,k,1])*fps)
    return float(abs(np.median(v)))
