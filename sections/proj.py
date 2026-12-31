import numpy as np,pyarrow.parquet as pq,shapely,math
from common import *
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from pyproj import Transformer,Geod
P=[]
for r in pq.read_table('/root/m1/poi/segment.parquet').to_pylist():
    g=shapely.from_wkb(r['geometry'])
    if (r.get('subclass') or '')=='link':continue
    P.append(np.array(g.coords))
P=np.concatenate(P);X=np.concatenate([np.c_[chains[k]['x'],chains[k]['y']] for k in(0,1)]);K=cKDTree(X);print(len(P))
def test(nm,f):
    q=f(P);d,j=K.query(q,distance_upper_bound=4000);w=np.isfinite(d);print(nm,int(w.sum()),'median',np.median(d[w]).round(1),'p90',np.percentile(d[w],90).round(1));return w,j
def tm(la0,lo0):
    t=Transformer.from_crs('EPSG:4326',f'+proj=tmerc +lat_0={la0} +lon_0={lo0} +k=1 +datum=WGS84',always_xy=True);return lambda P:np.stack(t.transform(P[:,0],P[:,1]),-1)
Rm=6371008.8
def eq(la0,lo0,kx,ky):return lambda P:np.c_[(P[:,0]-lo0)*kx,(P[:,1]-la0)*ky]
w,j=test('tm',tm(-33.62,151.153));q=tm(-33.62,151.153)(P)[w]
for lo in(0,100,200,300):
    m=(X[j[w],1]//1000>=lo)&(X[j[w],1]//1000<lo+20);d=X[j[w]][m]-q[m];print(lo,np.median(d,0).round(1))
# robust fit of equirectangular / tmerc
def fit(f,x0,it=14):
    p=np.array(x0,float);g=f(p)(P);
    for k in range(it):
        d,j=K.query(f(p)(P));w=d<max(25,np.percentile(d,70)*1.5) if k>3 else d<4000
        r=least_squares(lambda u:((f(u)(P[w])-X[j[w]])/10).ravel(),p,loss='soft_l1',x_scale=np.maximum(1e-6,np.abs(p)*1e-4));p=r.x
    d,_=K.query(f(p)(P));print(p.tolist(),'median',np.median(d).round(2),'p80',np.percentile(d,80).round(1));return p

def tk(p):
    t=Transformer.from_crs('EPSG:4326',f'+proj=tmerc +lat_0=-33.62 +lon_0={p[0]} +k={p[1]} +datum=WGS84',always_xy=True);o=p[2:4];return lambda P:np.stack(t.transform(P[:,0],P[:,1]),-1)+o
nn=np.concatenate([np.c_[chains[k]['nx'],chains[k]['ny']] for k in(0,1)])
p=np.array([151.155,1.,0,0])
for it in range(12):
    q=tk(p)(P);d,j=K.query(q);w=d<(60 if it<4 else 12)
    r=least_squares(lambda u:np.einsum('ij,ij->i',tk([151.155+u[0]/1e5,1+u[1]/1e6,u[2],u[3]])(P[w])-X[j[w]],nn[j[w]]),[(p[0]-151.155)*1e5,(p[1]-1)*1e6,p[2],p[3]],loss='soft_l1');u=r.x;p=np.array([151.155+u[0]/1e5,1+u[1]/1e6,u[2],u[3]])
print(p.tolist(),w.sum())
q=tk(p)(P);d,j=K.query(q);w=d<30;e=np.einsum('ij,ij->i',q-X[j],nn[j])
for lo in range(-20,400,20):
    m=w&(X[j,1]//1000>=lo)&(X[j,1]//1000<lo+20)
    if m.sum()>20:print(lo,m.sum(),'across',np.median(e[m]).round(2),'abs',np.median(abs(e[m])).round(2))
