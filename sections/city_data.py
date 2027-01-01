"""City surroundings of sections 12 to 14 from the saved Overture tables: outlines of houses near the road, taller buildings further out, streets, car parks.
Writes work/r{n}/city.pkl. Usage: REGION=n city_data.py"""
import pyarrow.parquet as pq,shapely,pickle,numpy as np
from common import *
import terrain as TR
from pyproj import Transformer
T=Transformer.from_crs('EPSG:4326','+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +datum=WGS84',always_xy=True)
def prj(g):return shapely.transform(g,lambda p:np.stack(T.transform(p[:,0],p[:,1]),-1)-[CX,CY])
nb=chains[0];i0,i1=int(S0/nb['st']),int(S1/nb['st']);PX,PY=nb['x'][i0:i1],nb['y'][i0:i1];ax=np.linspace(0,len(PX)-1,60).astype(int)
SRC=('poi_n','poi_q') if RID==12 else ('poi_q',)
inv=Transformer.from_crs('+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +datum=WGS84','EPSG:4326',always_xy=True)
def table(ty,pad):                         # rows in the box of the section, with centre points
    lo=inv.transform(PX.min()+CX-pad,PY.min()+CY-pad);hi=inv.transform(PX.max()+CX+pad,PY.max()+CY+pad);import pyarrow.compute as pc
    for d in SRC:
        t=pq.read_table(f'{d}/{ty}.parquet');b=t['bbox'].combine_chunks();x0,x1,y0,y1=(np.array(b.field(k)) for k in('xmin','xmax','ymin','ymax'));x,y=(x0+x1)/2,(y0+y1)/2
        k=(x>lo[0])&(x<hi[0])&(y>lo[1])&(y<hi[1])
        if d=='poi_q' and RID==12:k&=y>-28.3
        w=np.where(k)[0];E,N=T.transform(x[w],y[w]);yield t.take(w),np.c_[E-CX,N-CY]
out=dict(near=[],far=[],road=[],park=[])
seen=set()
for t,c in table('building',16000):
    d=TR.RT.query(c,distance_upper_bound=1500.)[0]
    i=np.argmin(np.abs(c[:,None,0]-PX[ax])+np.abs(c[:,None,1]-PY[ax]),1);h=np.array(t['height'].to_pylist(),float);f=np.array(t['num_floors'].to_pylist(),float);cl=np.array([q or '' for q in t['class'].to_pylist()]);st=np.array([q or '' for q in t['subtype'].to_pylist()])
    H=np.fmax(np.nan_to_num(h,nan=0),np.nan_to_num(f,nan=0)*3.15);big=np.isfinite(h)&(h>=11)|(np.nan_to_num(f)>=4)
    inside=((c-np.c_[PX[0],PY[0]])@np.array([0,1.])>-3000)&(c[:,1]<PY[-1]+6000)
    near=np.isfinite(d);far=~near&big&inside;w=np.where(near|far)[0];g=prj(shapely.from_wkb(t['geometry'].take(w).to_pylist()));a=shapely.area(g)
    for q,j,A in zip(g,w,a):
        if A<28 and cl[j]!='roof':continue
        if q.geom_type=='MultiPolygon':q=max(q.geoms,key=lambda s:s.area)
        if q.geom_type!='Polygon':continue
        k=(round(c[j,0]),round(c[j,1]))
        if k in seen:continue
        seen.add(k);q=shapely.simplify(q,.6 if near[j] else 1.5);p=np.array(q.exterior.coords)[:-1]
        if len(p)>=3:out['near' if near[j] else 'far'].append(dict(p=p,h=float(h[j]),f=float(f[j]),c=cl[j] or st[j],a=float(A),d=float(d[j]) if near[j] else 9999.))
for t,c in table('road',9000):
    d=TR.RT.query(c,distance_upper_bound=9000.)[0];w=np.where(np.isfinite(d))[0];g=prj(shapely.from_wkb(t['geometry'].take(w).to_pylist()));cl=t['class'].take(w).to_pylist();sc=t['subclass'].take(w).to_pylist();nm_=t['names'].take(w).to_pylist()
    for q,k,s,n,j in zip(g,cl,sc,nm_,w):
        if q.geom_type=='LineString':out['road'].append(dict(p=shapely.get_coordinates(shapely.simplify(q,.5)),c=k,s=s or '',n=bool(n and n.get('primary')),d=float(d[j])))
for t,c in table('infrastructure',3000):
    cl=np.array([q or '' for q in t['class'].to_pylist()]);d=TR.RT.query(c,distance_upper_bound=3000.)[0];w=np.where(np.isfinite(d)&(cl=='parking'))[0]
    for q,j in zip(prj(shapely.from_wkb(t['geometry'].take(w).to_pylist())),w):
        for q in getattr(q,'geoms',[q]):
            if q.geom_type=='Polygon' and q.area>150:out['park'].append(dict(p=shapely.simplify(q,.6),d=float(d[j])))
pickle.dump(out,open(W+'city.pkl','wb'))
N=out['near'];d=np.array([q['d'] for q in N]);import collections
print(RID,{k:len(v) for k,v in out.items()},'near by 420/800/1500',[(d<v).sum() for v in(420,800,1500)],'height>=9 near',sum(max(q['h'] if q['h']==q['h'] else 0,(q['f'] if q['f']==q['f'] else 0)*3)>=9 for q in N),'street km within 420',round(sum(np.hypot(*np.diff(r['p'],axis=0).T).sum() for r in out['road'] if r['d']<420)/1000))
