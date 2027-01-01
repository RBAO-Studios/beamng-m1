"""Cane fields north of Grafton, traced from the model's Sentinel-2 pictures: flat low land, straight edged and one colour. Usage: REGION=10 cane.py -> work/r10/plots.json
Each field gets a state from its colour: tall, short, or cut (bare or trash covered ground)."""
import shapely,time
T0=time.time()
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates,find_objects,gaussian_filter
from rasterio.features import shapes
from affine import Affine
from skimage.segmentation import felzenszwalb
from common import *
import terrain as TR
NMIN=447500.;FAR=1500.;PX=7.
G_={}
def band(bi):
    r=INFO['bands'][bi];rng,z,IX,T,D=(G_[k] for k in('rng','z','IX','T','D'));out=[]
    x0,y0,w,h=r;lo,hi=TR.RT.data.min(0)+[CX,CY]-FAR,TR.RT.data.max(0)+[CX,CY]+FAR
    if y0>hi[1] or y0+h<max(lo[1],NMIN):return out
    im=np.asarray(Image.open(R+f'b{bi}.jpg').convert('RGB')).astype(float)/255;k=im.shape[1]/w
    a,b=max(0,int((lo[0]-x0)*k)),min(im.shape[1],int((hi[0]-x0)*k)+1);im=im[:,a:b];H_,W_=im.shape[:2];ny,nx=int(H_/k/PX),int(W_/k/PX)
    v,u=np.meshgrid((np.arange(ny)+.5)*PX*k-.5,(np.arange(nx)+.5)*PX*k-.5,indexing='ij');g=np.stack([map_coordinates(im[...,c],[v,u],order=1,mode='nearest') for c in range(3)],-1)
    E=x0+a/k+(np.arange(nx)+.5)*PX-CX;N=y0+h-(np.arange(ny)+.5)*PX-CY;P=np.stack(np.meshgrid(E,N),-1);dm=TR.RT.query(P[::4,::4].reshape(-1,2))[0].reshape(P[::4,::4].shape[:2]);near=np.kron(dm,np.ones((4,4)))[:ny,:nx]<FAR
    print('band',bi,g.shape,round(time.time()-T0),flush=True);g[~near]=0;L=felzenszwalb(g,scale=55,sigma=.9,min_size=50,channel_axis=-1)+1
    n=np.bincount(L.ravel());f_=L.ravel();mu_=np.stack([np.bincount(f_,g[...,c].ravel()) for c in range(3)],-1)/np.maximum(n,1)[:,None];sd_=np.sqrt(np.maximum(0,np.stack([np.bincount(f_,g[...,c].ravel()**2) for c in range(3)],-1)/np.maximum(n,1)[:,None]-mu_**2)).mean(1);nr=np.bincount(f_,near.ravel())/np.maximum(n,1);yy=mu_.mean(1)
    good=(n*PX*PX>3500)&(n*PX*PX<160000)&(nr>.5)&(mu_[:,2]<mu_[:,1]*.97)&(yy>.14)&(yy<.72)&(sd_<.075);good[0]=False
    for geo,val in shapes(L.astype(np.int32),mask=good[L],transform=Affine(PX,0,x0+a/k-CX,0,-PX,y0+h-CY)):
        q=int(val);poly=shapely.Polygon(geo['coordinates'][0])
        if poly.area<3000:continue
        mu=mu_[q];y=yy[q];poly=poly.buffer(9).buffer(-18).buffer(9)
        if poly.is_empty:continue
        poly=max(getattr(poly,'geoms',[poly]),key=lambda f:f.area);ce=np.array(poly.representative_point().coords[0])
        if ce[1]+CY<NMIN:continue
        rr=shapely.minimum_rotated_rectangle(poly)
        f=poly.area/rr.area;hull=poly.area/poly.convex_hull.area
        if poly.area<3000 or hull<.80 or f<.58:continue
        e=np.array(rr.exterior.coords);s1,s2=sorted([np.hypot(*(e[1]-e[0])),np.hypot(*(e[2]-e[1]))])
        if s1<34:continue
        p=rng.uniform(poly.bounds[:2],poly.bounds[2:],(90,2));p=p[shapely.contains_xy(poly,p[:,0],p[:,1])]
        hp=D(T[:,2],p)[0];hp=hp[np.isfinite(hp)]
        if len(hp)<3 or hp.mean()>16 or hp.std()>1.6 or hp.mean()<.25:continue
        poly=rr.buffer(-3.5,join_style=2) if f>.86 else shapely.Polygon(poly.exterior).simplify(9).buffer(-3.5,join_style=2)
        sat=(mu[1]-mu[0]);st='cut' if sat<.015 else ('tall' if sat>.06 or y<.30 else 'short')
        o=(p+z['shift'])/1024;hh=[z['A'][IX[t]][int((v%1)*512),int((u%1)*512)] for (u,v) in o if (t:=(int(np.floor(u)),int(np.floor(v)))) in IX]   # tall trees are not a field
        if hh and (np.array(hh)>6).mean()>.25:continue
        out.append([st,poly,mu])
    return out
def main():
    RS=TR.road_samples(4.,True);FT=np.load(W+'foot.npy') if os.path.exists(W+'foot.npy') else np.zeros((0,2));KF=cKDTree(FT) if len(FT) else None;rng=np.random.default_rng(RID)
    z=dict(np.load(W+'chm.npz'));IX={tuple(k):i for i,k in enumerate(z['cells'].tolist())}
    T=np.load(W+'terrain.npz')['P'];D=TR.Surf(T[:,:2]);out=[];RK=cKDTree(RS[:,:2])
    from multiprocessing import Pool
    G_.update(rng=rng,z=z,IX=IX,T=T,D=D)
    with Pool(4) as po:out=sum(po.map(band,[i for i,r in enumerate(INFO['bands']) if r],chunksize=1),[])
    used=[];res=[]
    for st,g,mu in sorted(out,key=lambda q:-q[1].area):
        x0,y0,x1,y1=g.buffer(30).bounds;r=RS[RK.query_ball_point([(x0+x1)/2,(y0+y1)/2],np.hypot(x1-x0,y1-y0)/2),:2]
        if len(r):g=g.difference(shapely.union_all([shapely.Point(p).buffer(13) for p in r[::2]]))
        if len(FT):
            f=FT[KF.query_ball_point([(x0+x1)/2,(y0+y1)/2],np.hypot(x1-x0,y1-y0)/2)]
            if len(f):g=g.difference(shapely.union_all([shapely.Point(p).buffer(8) for p in f]))
        near_=[o for o in used if o.bounds[0]<x1 and o.bounds[2]>x0 and o.bounds[1]<y1 and o.bounds[3]>y0]
        if near_:g=g.difference(shapely.union_all(near_).buffer(5))
        g=g.buffer(-4).buffer(4,join_style=2)
        for a in getattr(g,'geoms',[g]):
            if a.area>2500:used.append(a);res.append(dict(kind='cane',state=st,col=np.round(mu,3).tolist(),p=[np.round(np.array(q.coords),2).tolist() for q in [a.exterior]],d=float(TR.RT.query(np.array(a.exterior.segmentize(20).coords))[0].min())))
    print(round(time.time()-T0),'s');json.dump(res,open(W+'plots.json','w'));c={s:(sum(q['state']==s for q in res),round(sum(shapely.Polygon(q['p'][0]).area for q in res if q['state']==s)/1e4)) for s in('tall','short','cut')};print(RID,len(out),'candidates, fields and hectares',c,'within 150 m',sum(q['d']<150 for q in res))
if __name__=='__main__':main()
