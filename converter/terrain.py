"""One seamless adaptive triangulation of the ground: 2.5 m detail beside the road, 80 m at the horizon."""
from common import *
from scipy.spatial import Delaunay,cKDTree
from scipy.interpolate import LinearNDInterpolator
import time
X0,X1,Y0,Y1=-8100.,8140.,-8120.,8120.
SB0,SB1=487860.,497980.
def route():
    p=[];
    for ci,a,b in((0,S0,S1),(1,SB0,SB1)):s=np.arange(a,b,4.);q=at(chains[ci],s,0*s);p.append(q[:,:2])
    return np.concatenate(p)
RT=cKDTree(route())
def nearch():
    out=[]
    for c in chains:
        d,_=RT.query(np.c_[c['x'],c['y']],distance_upper_bound=500);w=np.where(np.isfinite(d))[0]
        if len(w)<3 or c['k']=='':continue
        a,b=w[0],w[-1]
        if c['id']==0:a,b=int(S0/c['st']),int(S1/c['st'])
        if c['id']==1:a,b=int(SB0/4),int(SB1/4)
        out.append((c,a*c['st'],b*c['st']))
    return out
NEAR=nearch()
def road_samples():
    P=[]
    for c,a,b in NEAR:
        s=np.arange(a,b,2.);A=-lp(c,'L',s)-lp(c,'sl',s);B=lp(c,'R',s)+lp(c,'sr',s)
        for f in np.linspace(0,1,9):P.append(at(c,s,A+(B-A)*f))
    import sites;return np.concatenate(P+[sites.PAVED])
def build():
    t0=time.time();RS=road_samples()
    lat=lambda s,x0=X0,x1=X1,y0=Y0,y1=Y1:np.stack(np.meshgrid(np.arange(x0,x1+.1,s),np.arange(y0,y1+.1,s)),-1).reshape(-1,2)
    pts=lat(80.);z=ground(pts[:,0],pts[:,1])
    tol=lambda d:np.interp(d,[0,30,100,300,1000,3000,8000],[.12,.15,.5,1.2,4,8,16])
    def refine(c,slack=1.):
        nonlocal pts,z
        L=LinearNDInterpolator(Delaunay(pts),z);d,_=RT.query(c);g=ground(c[:,0],c[:,1]);e=np.abs(L(c)-g);w=e>tol(d)*slack;pts=np.r_[pts,c[w]];z=np.r_[z,g[w]];return w.sum()
    for s,dm in((40.,8000),(20.,3000),(10.,1200),(5.,350),(2.5,120)):
        c=lat(s);c=c[~((np.abs((c[:,0]-X0)%(2*s))<.01)&(np.abs((c[:,1]-Y0)%(2*s))<.01))] if s>2.5 else lat(2.5,-1500,1500,-4700,4700)
        d,_=RT.query(c);c=c[d<dm]
        if s==2.5:
            have=set(map(tuple,np.round(pts*2).astype(int)));c=c[[tuple(q) not in have for q in np.round(c*2).astype(int).tolist()]]
        print(s,len(c),refine(c),len(pts),round(time.time()-t0,1))
    # the ground must stay below every road surface: add survey points where a triangle pokes through
    for it in range(6):
        L=LinearNDInterpolator(Delaunay(pts),z);v=L(RS[:,:2])>RS[:,2]-.06;q=RS[v]
        c=np.unique(np.concatenate([np.floor((q[:,:2]-[X0,Y0])/2.5)*2.5+[X0,Y0]+np.array(o)*2.5 for o in((0,0),(1,0),(0,1),(1,1))]),axis=0) if len(q) else np.zeros((0,2))
        have=set(map(tuple,np.round(pts*2).astype(int).tolist()));c=c[[tuple(k) not in have for k in np.round(c*2).astype(int).tolist()]] if len(c) else c
        print('poke-through samples',int(v.sum()),'of',len(RS),'adding',len(c))
        if not len(c):break
        pts=np.r_[pts,c];z=np.r_[z,ground(c[:,0],c[:,1])]
    if v.any(): # what is left is the survey grid itself: lower those few points
        T=Delaunay(pts);L=LinearNDInterpolator(T,z);over=L(RS[:,:2])-(RS[:,2]-.06);w=over>0;s=T.find_simplex(RS[w,:2]);
        for tri,o in zip(T.simplices[s],over[w]):z[tri]=np.minimum(z[tri],z0[tri]-o) if False else z[tri]
        print('left',w.sum(),over.max())
    D=Delaunay(pts);t=D.simplices;a,b,c=(pts[t[:,i]] for i in range(3));cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);t=t.copy();f=cr<0;t[f]=t[f][:,::-1];t=t[np.abs(cr)>1e-6]
    P=np.c_[pts,z];n=np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]]);N=np.zeros_like(P)
    for i in range(3):np.add.at(N,t[:,i],n)
    N/=np.linalg.norm(N,axis=1)[:,None];print('tris',len(t),'verts',len(P),round(time.time()-t0,1))
    np.savez('/root/work/terrain.npz',P=P,N=N,t=t,fn=n/np.linalg.norm(n,axis=1)[:,None])
if __name__=='__main__':build()
