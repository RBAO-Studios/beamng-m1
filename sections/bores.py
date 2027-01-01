"""Tunnels: rock tunnels (0), planted arches (1), the NorthConnex mouths (2), tunnels with stone mouths (3) and box tunnels (4). Lining, portal walls, and the hole in the ground."""
from common import chains,at,lp,BORES,CX,CY,S0,S1
import numpy as np
from scipy.spatial import cKDTree
import common as C
def arch(c,s,grow=0.,box=False):                    # cross-section from the left kerb over the crown: (across, height), middle, half width
    a=-lp(c,'L',s)-lp(c,'sl',s)-.5;b=lp(c,'R',s)+lp(c,'sr',s)+.5;m=(a+b)/2;w=(b-a)/2+grow;o=[(m-w,-.5),(m-w-.02,.9),(m-w-.06,2.2),(m-w,3.4)]
    if box:o+=[(m+np.sign(np.cos(t))*min(1,abs(np.cos(t))*1.45)*w,3.4+min(1,np.sin(t)*1.45)*(2.35+grow)) for k in range(1,14) for t in [np.pi*(1-k/14)]]
    else:o+=[(m+np.cos(np.pi*(1-k/14))*w,3.4+np.sin(np.pi*(1-k/14))*(5+grow)) for k in range(1,14)]
    return o+[(m+w,3.4),(m+w+.06,2.2),(m+w+.02,.9),(m+w,-.5)],m,w
_r=slice(int(S0/4),int(S1/4),10);_RT=cKDTree(np.c_[chains[0]['x'][_r],chains[0]['y'][_r]])
HERE=[]
for ci,u,v,kind in BORES:
    c=chains[ci];p=at(c,(u+v)/2,0.)
    if _RT.query(p[:2])[0]>800:continue
    s=np.arange(u-30,v+30.5,1.);s=s[(s>=0)&(s<=C.length(c))];A=[arch(c,q) for q in s];m=np.array([a[1] for a in A]);w=np.array([a[2] for a in A]);q=np.array([at(c,x,y) for x,y in zip(s,m)]);n=np.stack([lp(c,'nx',s),lp(c,'ny',s)],-1);n/=np.hypot(*n.T)[:,None]
    HERE.append(dict(c=c,u=u,v=v,kind=kind,s=s,m=m,w=w,p=q,n=n,box=kind==4,top=6.7 if kind==4 else 9.3,T=cKDTree(q[:,:2]),lo=q[:,:2].min(0)-30,hi=q[:,:2].max(0)+30,deep=([u] if kind==2 and u<1 else [v] if kind==2 else [])))
def local(b,x,y):
    j=b['T'].query(np.c_[x,y])[1];d=np.c_[x,y]-b['p'][j,:2];la=(d*b['n'][j]).sum(1);al=(d[:,0]*-b['n'][j,1]+d[:,1]*b['n'][j,0]);return b['s'][j]+np.clip(al,-9,9),la,b['p'][j,2],b['w'][j]
def lift(x,y,h):                          # the ground always covers a tunnel
    for b in HERE:
        k=np.where((x>b['lo'][0])&(x<b['hi'][0])&(y>b['lo'][1])&(y<b['hi'][1]))[0]
        if not len(k):continue
        s,la,z,w=local(b,x[k],y[k]);q=(s>b['u']+3)&(s<b['v']-3)&(np.abs(la)<w+2.5);h=h.copy();h[k[q]]=np.maximum(h[k[q]],z[q]+b['top'])
    return h
def blocks(A,B,C_):                       # triangles that hang across a tunnel's inside
    out=np.zeros(len(A),bool);M=(A+B+C_)/3
    for b in HERE:
        k=np.where((M[:,0]>b['lo'][0])&(M[:,0]<b['hi'][0])&(M[:,1]>b['lo'][1])&(M[:,1]<b['hi'][1]))[0]
        def test(k,F):
            for f in F:
                p=A[k]*f[0]+B[k]*f[1]+C_[k]*f[2];s,la,z,w=local(b,p[:,0],p[:,1]);e=p[:,2]-z
                out[k]|=(s>b['u']+.1)&(s<b['v']-.1)&(np.abs(la)<w+.3)&(e<b['top']-.8)|(s>b['u']-4)&(s<b['v']+4)&(np.abs(la)<w-.3)&(e>.25)&(e<b['top']-.8)
        test(k,[[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[0,.5,.5],[.5,0,.5],[.34,.33,.33],[.7,.15,.15],[.15,.7,.15],[.15,.15,.7]])
        s=local(b,M[k,0],M[k,1])[0];near=k[((np.abs(s-b['u'])<14)|(np.abs(s-b['v'])<14))&~out[k]]     # at the mouths look much closer
        test(near,[[i/14,j/14,(14-i-j)/14] for i in range(15) for j in range(15-i)])
    return out
def ends():return [(b['c'],e+(1.5 if e<1 else -1.5)) for b in HERE for e in b['deep']]
def lining(HI,LO,COL,cell,ground0,stats):
    import terrain as TR
    if not HERE:return
    RS=TR.road_samples(1.5);K=cKDTree(RS[:,:2])
    for b in HERE:
        c,u,v,kind,box=b['c'],b['u'],b['v'],b['kind'],b['box'];n=max(2,int(np.ceil((v-u)/6)));S=np.linspace(u,v,n+1);stats['tunnels']+=1
        sec=lambda s,g=0.:np.array([at(c,s,l,z) for l,z in arch(c,s,g,box)[0]])
        for i in range(n):
            A,B=sec(S[i]),sec(S[i+1]);k=cell(*A.mean(0)[:2]);low=(0,1,2,3,10,17,18,19,20)
            for M,ix in((HI,range(21)),(LO,range(21)),(COL,(0,3,7,13,17,20))):
                ix=list(ix)
                for a,d in zip(ix[:-1],ix[1:]):
                    z=min(arch(c,S[i],0.,box)[0][a][1],arch(c,S[i],0.,box)[0][d][1]);M[k].quad([A[a],B[a],B[d],A[d]],'m1_concrete' if z<3 or kind in(1,2) else 'm1_tunnel',[(0,a/2),(1.5,a/2),(1.5,d/2),(0,d/2)])
            if kind!=1:                    # lamps along the roof
                m=arch(c,S[i])[1];hl=5.62 if box else 7.2
                for l in((m-4.6,m-1.6,m+1.6,m+4.6) if box else (m-3.1,m+3.1)):
                    q=[at(c,s,l+o,hl) for s,o in((S[i],-.17),(S[i],.17),(S[i]+1.8,.17),(S[i]+1.8,-.17))]
                    for M in(HI,LO):M[k].quad(q[::-1],'m1_lamp')
        for e,dr in((u,1),(v,-1)):
            if e in b['deep']:
                A=sec(e);k=cell(*A[0][:2]);m=A.mean(0)
                for M in(HI,LO,COL):
                    for a in range(20):M[k].quad([A[a],A[a+1],m,m],'m1_tunnel')
                continue
            _,m,w=arch(c,e);cols=[]
            def top(l):
                q=np.array([at(c,e+dr*d,l) for d in(3.5,6.,9.)]);h=float(ground0(q[:,0],q[:,1]).max())
                if abs(l-m)<w+2.6:h=max(h,float(q[0][2])+b['top'])
                return h
            A,O=arch(c,e,0.,box)[0],arch(c,e,.6,box)[0];face='m1_concrete' if box else 'm1_shotcrete'
            def col(l,z0):
                f=at(c,e,l);g=at(c,e+dr*7,l);t=max(top(l)+.3,f[2]+z0+.05);return [f+[0,0,z0],np.array([*f[:2],t]),np.array([*g[:2],t-.5])]
            left,right=[],[]
            for sd,L in((-1,left),(1,right)):
                L.append(col(m+sd*w,-1.5))
                for d in np.arange(1.2,26,1.6):
                    l=m+sd*(w+d);p=at(c,e,l)
                    if K.query(p[:2])[0]<2.2:break
                    def over(o):
                        s_,la,_,w_=local(o,p[:1],p[1:2]);return o['u']-2<s_[0]<o['v']+2 and abs(la[0])<w_[0]+1.7
                    if any(over(o) for o in HERE if o is not b):break
                    q=col(l,-1.5);L.append(q)
                    if q[1][2]<p[2]+.4:break
            crown=[col(l,z) for l,z in O[3:18]];row=left[::-1]+crown+right          # one calm top edge along the whole face
            t=np.array([q[1][2] for q in row]);xy=np.array([q[1][:2] for q in row]);pos_=np.r_[0,np.cumsum(np.hypot(*np.diff(xy,axis=0).T))]
            top_=np.array([t[np.abs(pos_-u_)<3.5].max() for u_ in pos_]);cap=np.array([(top_*np.exp(-((pos_-u_)/3.)**2)).sum()/np.exp(-((pos_-u_)/3.)**2).sum() for u_ in pos_])
            for q,z_,g_ in zip(row,cap,t):z_=max(z_,q[0][2]+.05);q[1][2]=z_;q[2][2]=min(z_-.15,g_-.5)
            for L in(left,right,crown):
                for p,q in zip(L[:-1],L[1:]):
                    k=cell(*p[0][:2]);uv=lambda P:[((x[0]+x[1])/24,x[2]/12) for x in P]
                    for M in(HI,LO,COL):
                        for Q in([p[0],q[0],q[1],p[1]],[p[1],q[1],q[2],p[2]]):M[k].quad(Q,face,uv(Q))
            for a in range(20):             # concrete ring around the mouth
                P=[at(c,e+dr*x,l,z) for x,(l,z) in((.3,A[a]),(-1.2,A[a]),(-1.2,O[a]),(0,O[a]),(.3,A[a+1]),(-1.2,A[a+1]),(-1.2,O[a+1]),(0,O[a+1]))];k=cell(*P[0][:2])
                for j in range(3):
                    for M in(HI,LO,COL):M[k].quad([P[j],P[j+4],P[j+5],P[j+1]],'m1_concrete',[(0,a/3),(0,a/3+.33),(.3,a/3+.33),(.3,a/3)])
