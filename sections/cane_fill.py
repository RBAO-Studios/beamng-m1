"""Cane for the open flat ground right beside the motorway where the tracing found no clear field, only among traced fields. Usage: REGION=10 cane_fill.py (after cane_state.py; marks them guess)"""
import shapely,shapely.affinity as af
from rasterio.features import shapes
from affine import Affine
from PIL import Image
from scipy.ndimage import map_coordinates,binary_opening
from scipy.spatial import cKDTree
from common import *
import terrain as TR
PX=8.;FAR=650.
def main():
    PL=[o for o in json.load(open(W+'plots.json')) if not o.get('guess')];F=[shapely.Polygon(o['p'][0]).buffer(0) for o in PL];FK=cKDTree([f.centroid.coords[0] for f in F]);rng=np.random.default_rng(RID)
    RS=TR.road_samples(4.,True)[:,:2];RK=cKDTree(RS);FT=np.load(W+'foot.npy');KF=cKDTree(FT);z=dict(np.load(W+'chm.npz'));IX={tuple(k):i for i,k in enumerate(z['cells'].tolist())};out=[]
    P=TR.RT.data;cells=np.unique(np.floor(P/512).astype(int),axis=0);cells=np.unique(np.concatenate([cells+[i,j] for i in(-1,0,1) for j in(-1,0,1)]),axis=0);n=int(512/PX);o=(np.arange(n)+.5)*PX;src=[(np.asarray(Image.open(R+f'b{i}.jpg').convert('RGB')).astype(np.float32)/255,r) for i,r in enumerate(INFO['bands']) if r and r[1]<P[:,1].max()+CY+2000 and r[1]+r[3]>P[:,1].min()+CY-2000]
    G={}
    for a,b in cells.tolist():
        E,N=np.meshgrid(a*512+o,b*512+o);p=np.c_[E.ravel(),N.ravel()]
        if p[:,1].max()+CY<448300 or FK.query([(a+.5)*512,(b+.5)*512],4)[0][3]>1100:continue
        dm=TR.RT.query(p)[0];ok=(dm<FAR);h=ground0(p[:,0],p[:,1]);hx=ground0(p[:,0]+20,p[:,1]);hy=ground0(p[:,0],p[:,1]+20);ok&=(h>.35)&(h<14)&(np.hypot(hx-h,hy-h)<1.1)&(RK.query(p)[0]>15)&(KF.query(p)[0]>24)
        q=p+z['shift'];k=np.floor(q/1024).astype(int);ij=((q-k*1024)/2).astype(int);t=np.array([IX.get(tuple(v),-1) for v in k.tolist()]);ok&=np.where(t>=0,z['A'][t,ij[:,1].clip(0,511),ij[:,0].clip(0,511)],9)<=4
        c=np.zeros((len(p),3))
        for im,(x0,y0,w,hh) in src:
            u=(p[:,0]+CX-x0)/w*im.shape[1]-.5;v=(1-(p[:,1]+CY-y0)/hh)*im.shape[0]-.5;m=(u>0)&(v>0)&(u<im.shape[1]-1)&(v<im.shape[0]-1)
            for s in range(3):c[m,s]=map_coordinates(im[...,s],[v[m],u[m]],order=1)
        y=c.mean(1);ok&=(y>.20)&(y<.66)&(c[:,2]<c[:,1]*.95);G[a,b]=ok.reshape(n,n)
    if G:
        k=np.array(list(G));lo=k.min(0);sz=(k.max(0)-lo+1)*n;A=np.zeros((sz[1],sz[0]),np.uint8)
        for (a,b),g in G.items():i,j=(np.array([a,b])-lo)*n;A[j:j+n,i:i+n]=g
        A=binary_opening(A,iterations=2).astype(np.uint8);free=[shapely.Polygon(g['coordinates'][0],g['coordinates'][1:]) for g,_ in shapes(A,mask=A>0,transform=Affine(PX,0,lo[0]*512,0,PX,lo[1]*512))];T=shapely.STRtree(F)
        for g in free:
            if g.area<5000:continue
            near=[F[i] for i in T.query(g.buffer(8))];g=g.difference(shapely.union_all(near).buffer(7)) if near else g;g=g.buffer(-3).simplify(5)
            for g in getattr(g,'geoms',[g]):
                if g.area<4500:continue
                c=np.array(g.representative_point().coords[0]);j=TR.RT.query(c)[1];m=len(P);d=P[min(m-1,j+12)]-P[max(0,j-12)];d=d/max(1e-6,np.hypot(*d));an=np.degrees(np.arctan2(d[1],d[0]));r=af.rotate(g,-an,origin=tuple(c));x0,y0,x1,y1=r.bounds
                xs=[x0]
                while xs[-1]<x1:xs.append(xs[-1]+rng.uniform(170,300))
                ys=[y0]
                while ys[-1]<y1:ys.append(ys[-1]+rng.uniform(90,150))
                for i in range(len(xs)-1):
                    for j in range(len(ys)-1):
                        b=r.intersection(shapely.box(xs[i]+3.5,ys[j]+3.5,xs[i+1]-3.5,ys[j+1]-3.5)).buffer(-8).buffer(8,join_style=2)
                        for b in getattr(b,'geoms',[b]):
                            b=shapely.Polygon(b.exterior) if b.geom_type=='Polygon' and not b.is_empty else b
                            if b.area<4200:continue
                            b=af.rotate(b,an,origin=tuple(c)).simplify(2.5);v=rng.random();out.append(dict(kind='cane',guess=1,was='tall',state='tall' if v<.62 else 'short' if v<.9 else 'cut',col=[.3,.4,.2],p=[np.round(np.array(b.exterior.coords),2).tolist()],d=float(TR.RT.query(np.array(b.exterior.segmentize(20).coords))[0].min())))
    json.dump(PL+out,open(W+'plots.json','w'));print(RID,'traced',len(PL),'filled in',len(out),round(sum(shapely.Polygon(o['p'][0]).area for o in out)/1e4),'ha; all within 150 m of the road',sum(o['d']<150 for o in PL+out))
main()
