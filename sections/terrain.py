"""One seamless adaptive triangulation of the ground along the route: 2.5 m detail beside the road, 320 m at the horizon."""
from common import *
from scipy.spatial import Delaunay,cKDTree
from scipy.interpolate import LinearNDInterpolator
import time
WIDE=11000.                             # ground is made this far from the motorway
NEAR_D=700.                             # solid, detailed ground up to here
def route():
    p=[]
    for ci,a,b in((0,S0,S1),(1,SB0,SB1)):s=np.arange(a,b,4.);p.append(at(chains[ci],s,0*s)[:,:2])
    return np.concatenate(p)
RT=cKDTree(route())
def nearch():
    out=[]
    for c in chains:
        if c['k']=='' and c['id']>1 and not c['cls'] and c['n']<3:continue
        if c['id']==0:out.append((c,S0,S1));continue
        if c['id']==1:out.append((c,SB0,SB1));continue
        d,_=RT.query(np.c_[c['x'],c['y']],distance_upper_bound=500);w=np.where(np.isfinite(d))[0]
        if len(w)<3 or c['k']=='':continue
        a,b=w[0],w[-1];out.append((c,a*c['st'],b*c['st']))
    return out
NEAR=nearch()
def road_samples(ds=2.,tunnels=False):
    P=[]
    for c,a,b in NEAR:
        s=np.arange(a,b,ds)
        if not tunnels:
            for ci,u,v,_ in BORES:
                if ci==c['id']:s=s[(s<u-.5)|(s>v+.5)]
        if not len(s):continue
        A=-lp(c,'L',s)-lp(c,'sl',s);B=lp(c,'R',s)+lp(c,'sr',s)
        for f in np.linspace(0,1,9):P.append(at(c,s,A+(B-A)*f))
    import sites,areas;return np.concatenate(P+([sites.PAVED] if len(sites.PAVED) else [])+([areas.POINTS] if len(areas.POINTS) else []))
def lat(s,dm,slack=0.):                  # a square lattice of points s apart, no further than dm from the motorway
    B=max(16*s,min(dm/2,2000));B=np.ceil(B/s)*s;lo,hi=RT.data.min(0)-dm-B,RT.data.max(0)+dm+B;i=np.arange(np.floor(lo[0]/B),np.ceil(hi[0]/B)+1);j=np.arange(np.floor(lo[1]/B),np.ceil(hi[1]/B)+1)
    g=np.stack(np.meshgrid(i,j),-1).reshape(-1,2)*B;g=g[RT.query(g+B/2,distance_upper_bound=dm+B)[0]<dm+B*.72];o=np.stack(np.meshgrid(np.arange(0,B-s/2,s),np.arange(0,B-s/2,s)),-1).reshape(-1,2)
    out=[]
    for k in range(0,len(g),max(1,int(4e6//len(o)))):
        q=(g[k:k+max(1,int(4e6//len(o)))][:,None]+o[None]).reshape(-1,2);out.append(q[np.isfinite(RT.query(q,distance_upper_bound=dm)[0])])
    return np.concatenate(out)
KEY=lambda q:(np.round(q[:,0]*2).astype(np.int64)<<24)+np.round(q[:,1]*2).astype(np.int64)
class Surf:                              # heights on the triangulation
    def __init__(s,pts):s.D=Delaunay(pts)
    def __call__(s,z,q):
        f=s.D.find_simplex(q);X=s.D.transform[f];b=np.einsum('nij,nj->ni',X[:,:2],q-X[:,2]);b=np.c_[b,1-b.sum(1)];r=(b*z[s.D.simplices[f]]).sum(1);r[f<0]=np.nan;return r,f
class Seam:                              # matching points on the lines where two sections meet
    def __init__(s):
        g=[0.]
        while g[-1]<WIDE+900:g.append(g[-1]+s.sp(g[-1]))
        l=np.array(g);s.l=np.r_[-l[:0:-1],l];s.S=seams();s.P=np.concatenate([p+np.outer(s.l,[-d[1],d[0]]) for p,d,_ in s.S]) if s.S else np.zeros((0,2))
        s.z=ground(s.P[:,0],s.P[:,1]) if len(s.P) else np.zeros(0)
        if len(s.P):                       # clear below every road that crosses the line
            RS=road_samples(1.);R2=[]
            for c in chains[:2]:
                for p,_,_ in s.S:
                    i=np.hypot(c['x']-p[0],c['y']-p[1]).argmin()*c['st'];q=np.arange(i-25,i+25,1.);A=-lp(c,'L',q)-lp(c,'sl',q);B=lp(c,'R',q)+lp(c,'sr',q);R2+=[at(c,q,A+(B-A)*f) for f in np.linspace(0,1,9)]
            RS=np.concatenate([RS]+R2);K=cKDTree(RS[:,:2])
            for i,w in enumerate(K.query_ball_point(s.P,3.6)):
                if w:s.z[i]=min(s.z[i],RS[w,2].min()-.3)
    @staticmethod
    def sp(l):return float(np.select([l<130,l<360,l<950,l<2100,l<4200],[2.5,5.,10.,20.,40.],80.))
    def ok(s,q):                           # points that may stay: not so close to a line that its edges would be lost
        k=np.ones(len(q),bool)
        for p,d,_ in s.S:
            v=q-p;al=np.abs(v@d);la=np.abs(v@np.array([-d[1],d[0]]));k&=(al>.56*np.select([la<131,la<365,la<960,la<2120,la<4240],[2.5,5.,10.,20.,40.],80.))|(la>s.l[-1])
        return k
def build():
    t0=time.time();RS=road_samples();SM=Seam() if UNB else None;pts=lat(320.,WIDE);pts=pts if not UNB else np.r_[SM.P,pts[SM.ok(pts)]];z=ground(pts[:,0],pts[:,1]);ns=len(SM.P) if UNB else 0
    if ns:z[:ns]=SM.z
    tol=lambda d:np.interp(d,[0,30,100,300,1000,3000,8000],[.13,.18,.6,1.5,5,10,18])
    for s,dm in((160.,WIDE-300),(80.,7000),(40.,4000),(20.,2000),(10.,900),(5.,300),(2.5,110)):
        c=lat(s,dm);c=c[SM.ok(c)] if UNB else c;have=np.sort(KEY(pts));k=KEY(c);i=np.searchsorted(have,k).clip(0,len(have)-1);c=c[have[i]!=k];S=Surf(pts);g=ground(c[:,0],c[:,1]);d,_=RT.query(c);e=np.abs(S(z,c)[0]-g);w=~(e<=tol(d));pts=np.r_[pts,c[w]];z=np.r_[z,g[w]]
        print(s,len(c),int(w.sum()),len(pts),round(time.time()-t0,1),flush=True)
    import bores as BO                    # tunnel mouths: a row of points just outside at road level, a row just inside on top of the tunnel
    for b in BO.HERE:
        for e,dr in((b['u'],1),(b['v'],-1)):
            if e in b['deep']:continue
            _,m,w=BO.arch(b['c'],e)
            for d,inside in((-3.,0),(-.35,0),(3.3,1)):
                l=np.r_[np.arange(-np.ceil(w)-5,np.ceil(w)+5.5,1.),-w-.35,w+.35,-w+.1,w-.1];q=at(b['c'],np.full(len(l),e+dr*d),m+l);g=ground(q[:,0],q[:,1]);zr=q[:,2]
                g=np.where(np.abs(l)<w+2.6,np.maximum(g,zr+9.3),g) if inside else np.where(np.abs(l)<w,np.minimum(g,zr-.08),g);pts=np.r_[pts,q[:,:2]];z=np.r_[z,g]
    # the ground must stay below every road surface: add survey points where a triangle pokes through
    for it in range(4):
        v=~(S.__class__(pts)(z,RS[:,:2])[0]<=RS[:,2]-.06);q=RS[v];c=np.unique(np.concatenate([np.floor(q[:,:2]/2.5)*2.5+np.array(o)*2.5 for o in((0,0),(1,0),(0,1),(1,1))]),axis=0) if len(q) else np.zeros((0,2))
        have=np.sort(KEY(pts))
        if len(c):k=KEY(c);c=c[have[np.searchsorted(have,k).clip(0,len(have)-1)]!=k]
        if UNB:c=c[SM.ok(c)]
        print('poke-through samples',int(v.sum()),'of',len(RS),'adding',len(c),flush=True)
        if len(c)<30:break
        pts=np.r_[pts,c];z=np.r_[z,ground(c[:,0],c[:,1])]
    # what is left is lowered at the corners of its triangle
    D=Surf(pts);tri=D.D.simplices
    for it in range(5):
        h,f=D(z,RS[:,:2]);o=h-(RS[:,2]-.055);w=o>0;print('ground above road:',int(w.sum()),round(float(np.nanmax(o)),3),flush=True)
        if not w.any():break
        low=np.zeros(len(z))
        for q in range(3):np.maximum.at(low,tri[f[w],q],o[w]+.01)
        low[:ns]=0;z=z-low
    t=tri.astype(np.int64);a,b,c=(pts[t[:,i]] for i in range(3));cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);t[cr<0]=t[cr<0][:,::-1];m=(a+b+c)/3
    t=t[(np.abs(cr)>1e-6)&(RT.query(m)[0]<WIDE)];P=np.c_[pts,z]
    n=np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]]);N=np.zeros_like(P)
    for i in range(3):np.add.at(N,t[:,i],n)
    N/=np.maximum(1e-9,np.linalg.norm(N,axis=1))[:,None];print('tris',len(t),'verts',len(P),round(time.time()-t0,1))
    np.savez(W+('terrain_u.npz' if UNB else 'terrain.npz'),P=P,N=N,t=t.astype(np.int32),full=tri)
if __name__=='__main__':build()
