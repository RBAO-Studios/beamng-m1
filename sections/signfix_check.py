"""Checks signfix.py without using its box search: anything that is not a sign face but shows in front of one (0.5 to 60 mm), before and after; and that only posts moved.
Usage: signfix_check.py OUT_U SECTION [folder with the built levels]"""
import sys,json,os,numpy as np
from geo import load
from pierfix import part
from signfix import faces,FRONT
S=np.array([(i,j,12-i-j) for i in range(13) for j in range(13-i)])/12
def shows(P):
    n=[];Q=[q for q in P if not q[0].startswith('Colmesh')];T=np.concatenate([v[t][:,:,:3] for _,v,t,m in Q]);M=np.concatenate([m for *_,m in Q]);T=T[[not FRONT(x) for x in M]];M=[x for x in M if not FRONT(x)];M=np.array(M)
    for a,d,R,o,u0,u1,z0,z1 in (x for q in Q for x in faces(*q[1:])):
        x=T[:,:,:2]@d-o;u=T[:,:,:2]@R;z=T[:,:,2];k=(x.max(1)>.0005)&(x.min(1)<.06)&(u.max(1)>u0)&(u.min(1)<u1)&(z.max(1)>z0)&(z.min(1)<z1)
        for t,mm in zip(T[k],M[k]):
            p=S@t;e=p[:,:2]@d-o;w=p[:,:2]@R;h=(e>.0005)&(e<.06)&(w>u0+.02)&(w<u1-.02)&(p[:,2]>z0+.02)&(p[:,2]<z1-.02)
            if h.any():n.append((a,mm,round(float(e[h].max())*1000,1)))
    return n
B,N=sys.argv[1],int(sys.argv[2]);H=sys.argv[3] if len(sys.argv)>3 else 'out';I=json.load(open(B+'/levels/m1_unbroken/index.json'));X=json.load(open(f'{B}/signfix_{N}.json'));Y={v:k for k,v in X.items()}
b=[];a=[];ms=0
for o in sorted({Y.get(p['f'],p['f']) for p in I['pieces'] if p['s']==N and p['k']=='sign'}):
    P=[part(g) for g in load(next(r+o for r in(B,H) if os.path.exists(r+o)))[1]];s=shows(P);b+=s
    if o in X:
        Q=[part(g) for g in load(B+X[o])[1]]
        for p,q in zip(P,Q):assert p[0]==q[0] and (p[2]==q[2]).all() and (p[3]==q[3]).all() and np.abs(p[1][:,[2,5,6,7]]-q[1][:,[2,5,6,7]]).max()<.002,(o,p[0]);ms=max(ms,np.abs(p[1][:,:2]-q[1][:,:2]).max());f=np.unique(p[2][[FRONT(x) or x=='m1_sign_back' for x in p[3]]]);assert np.abs(p[1][f]-q[1][f]).max()<.002 if len(f) else 1
        s=shows(Q)
    a+=s
c=lambda L:(len({x[0] for x in L}),'pictures',len(L),'triangles')
print(N,'before',*c(b),'| after',*c(a),sorted(set(a))[:6],'| largest move m',round(float(ms),3))
