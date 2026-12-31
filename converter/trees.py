"""Trees and bushes where the canopy height map shows forest. Usage: trees.py chm (fetches the map and lines it up) | place"""
import sys,json,os,numpy as np
from common import *
import terrain as TR
from scipy.ndimage import gaussian_filter,map_coordinates,maximum_filter
from scipy.spatial import cKDTree,Delaunay
URL='/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v2/global/dinov3_global_chm_v2_ml3/chm/%s.tif'      # Meta and WRI, CC BY 4.0
FILES=('3112301303','3112301312');LAT0,LON0=-33.62,151.153   # near the three.js origin; the small shift left over is measured against the road
R=2.;XR,YR=2600,6500
def chm():
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
    import rasterio;from rasterio.vrt import WarpedVRT;from scipy.optimize import minimize
    W,H=int(2*XR/R),int(2*YR/R);t=rasterio.transform.from_origin(CX+170-XR,CY-10+YR,R,R);a=None
    for q in FILES:
        with rasterio.open(URL%q) as d,WarpedVRT(d,crs=f'+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +datum=WGS84',transform=t,width=W,height=H,nodata=255) as v:b=v.read(1)
        a=b if a is None else np.where(a==255,b,a)
    assert (a==255).mean()<.001;a[a==255]=0;P=np.concatenate([at(c,s,0*s)[:,:2] for c,s0,s1 in TR.NEAR if c['id']<2 or s1-s0>=400 for s in [np.arange(s0,s1,6.)]]);lo=np.minimum(a,10).astype(np.float32);best=None
    def tr(q):return P[:,0]*(1+q[3]*1e-3)-P[:,1]*q[2]*1e-3+q[0],P[:,1]*(1+q[4]*1e-3)+P[:,0]*q[2]*1e-3+q[1]
    for sig in(12,5,2):                         # the road must fall on ground without trees
        G=gaussian_filter(lo,sig/R)
        def f(q):x,y=tr(q);return map_coordinates(G,[(YR-y)/R-.5,(x+XR)/R-.5],order=1,mode='nearest').mean()
        st=[best] if best is not None else sorted([np.array([u,v,0,0,0.]) for u in range(-30,31,10) for v in range(-60,61,15)],key=f)[:4]
        r=min((minimize(f,q,method='Nelder-Mead',options=dict(xatol=.02,fatol=1e-4,maxiter=900,initial_simplex=np.vstack([q]+[q+np.eye(5)[i]*[8,8,2,2,3][i] for i in range(5)]))) for q in st),key=lambda r:r.fun);best=r.x
    print('lined up with',best.round(2),'average canopy height on the roads',round(r.fun,2),'m, everywhere',round(float(lo.mean()),2));assert r.fun<1.5;np.savez_compressed('chm.npz',a=a,q=best)
def height(p,A):
    q=A[1];x=p[:,0]*(1+q[3]*1e-3)-p[:,1]*q[2]*1e-3+q[0];y=p[:,1]*(1+q[4]*1e-3)+p[:,0]*q[2]*1e-3+q[1];i=((YR-y)/R).astype(int);j=((x+XR)/R).astype(int);ok=(i>=0)&(j>=0)&(i<A[0].shape[0])&(j<A[0].shape[1]);h=np.zeros(len(p));h[ok]=A[0][i[ok],j[ok]];return h
WC='levels/west_coast_usa/art/shapes/trees/';IT='levels/italy/art/shapes/trees/trees_italy/'
KIND=dict(tall=(WC+'trees_eucalyptus/eucalyptus_tall.dae',22.5),double=(WC+'trees_eucalyptus/eucalyptus_double.dae',14.7),group=(WC+'trees_eucalyptus/eucalyptus_group.dae',20.3),
 scraggly=(IT+'scraggly_bush.dae',3.8),fluffy=(IT+'fluffy_bush.dae',2.5),shrub=(WC+'trees_shrub/shrub_e.dae',3.1))
# spacing in metres by distance from the edge of the motorway: trees, bushes
BANDS=[(0,60,9.5,8.),(60,180,12.,14.),(180,420,17.,0),(420,880,23.,0)]
CLEAR,CLEAR_BUSH=9.,4.5                          # metres kept free beside the seal
SOLID=15.                                       # trees nearer than this can be hit; more would slow the game's collision rebuild
def place():
    z=np.load('chm.npz');a=z['a'];up=(maximum_filter(a,3),z['q']);rng=np.random.default_rng(1);RS=TR.road_samples();K=cKDTree(RS[:,:2]);main=TR.RT
    T=np.load('terrain.npz');D=Delaunay(T['P'][:,:2]);Z=T['P'][:,2]
    def surf(p):s=D.find_simplex(p);b=np.einsum('nij,nj->ni',D.transform[s,:2],p-D.transform[s,2]);b=np.c_[b,1-b.sum(1)];return (b*Z[D.simplices[s]]).sum(1),(b*T['N'][D.simplices[s],2]).sum(1)
    S=json.load(open('signs/placed.json')) if os.path.exists('signs/placed.json') else []
    items=[]
    def grid(sp):x=np.arange(-2040,2040,sp);y=np.arange(-6130,6130,sp);g=np.stack(np.meshgrid(x,y),-1).reshape(-1,2);return g+rng.uniform(-.42,.42,g.shape)*sp
    for d0,d1,st,sb in BANDS:
        for bush,sp in((0,st),(1,sb)):
            if not sp:continue
            p=grid(sp);dm=main.query(p,distance_upper_bound=900)[0]-12;k=(dm>=d0)&(dm<d1);p=p[k];dm=dm[k];d=K.query(p,distance_upper_bound=60)[0];k=d>=(CLEAR_BUSH if bush else CLEAR);p=p[k];d=d[k];dm=dm[k];h=height(p,up);z,nz=surf(p)
            k=(z>1.2)&(nz>(.62 if bush else .7))&((h>=1)&((h<4)|(rng.random(len(p))<.55)) if bush else h>=5);p,d,h,z,dm=p[k],d[k],h[k],z[k],dm[k];u=rng.random(len(p))
            for i in range(len(p)):
                if bush:n=('scraggly','fluffy','shrub')[int(u[i]*3)];w=(1.2+2.2*rng.random()) if h[i]>=4 else max(1.,h[i]);s=np.clip(w/KIND[n][1],.55,1.25)
                else:
                    H=h[i]*(.88+.24*rng.random());n='group' if dm[i]>180 else ('double' if H<14 or u[i]<.35 else 'tall' if u[i]<.5 else 'group');s=np.clip(H/KIND[n][1],.45,1.3)
                items.append((n,p[i,0],p[i,1],z[i]-.12-.15*(not bush),rng.uniform(0,2*np.pi),s,min(d[i],999.),bush,dm[i]))
    # nothing between a driver and a sign
    q=np.array([[i[1],i[2]] for i in items]);rad=np.array([(2.6 if i[7] else 8.5)*i[5] for i in items]);hide=np.zeros(len(q),bool)
    for g in S:
        c=np.array(g['c'][:2]);ch=min(chains[:2],key=lambda c_:np.hypot(c_['x']-c[0],c_['y']-c[1]).min());j=np.hypot(ch['x']-c[0],ch['y']-c[1]).argmin()*ch['st']
        if np.hypot(*(at(ch,j,0.)[:2]-c))>30:continue
        for b in(30,60,90,120,150):
            if j-b<0:continue
            e=at(ch,j-b,0.)[:2];v=c-e;L=np.hypot(*v);t_=np.clip(((q-e)@v)/L**2,0,1);hide|=np.hypot(*(q-e-t_[:,None]*v).T)<rad*.8+g['w']/2*t_
    # crowns may lean over the shoulder but not over the lanes
    over=np.array([i[6]<rad[k]-1. and not i[7] for k,i in enumerate(items)]);print('hiding a sign',int(hide.sum()),'over the road',int(over.sum()));items=[i for k,i in enumerate(items) if not hide[k] and not over[k]]
    json.dump([[i[0],*[round(float(v),3) for v in i[1:7]],int(i[7])] for i in items],open('trees.json','w'),separators=(',',':'))
    from collections import Counter;print(len(items),'plants',Counter(i[0] for i in items),'solid',sum(i[6]<SOLID and not i[7] for i in items),'by distance',np.histogram([i[8] for i in items],[-20,60,180,420,900])[0])
if __name__=='__main__':dict(chm=chm,place=place)[sys.argv[1]]()
