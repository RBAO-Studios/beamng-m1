import pyarrow.parquet as pq,shapely,json,numpy as np
from common import *
from scipy.spatial import cKDTree
from pyproj import Transformer
t=Transformer.from_crs('EPSG:4326','+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +datum=WGS84',always_xy=True);nb=chains[0];K=cKDTree(np.c_[nb['x'],nb['y']])
def near(ty,lim,flt=lambda r:1):
    out=[]
    for r in pq.read_table(f'poi_q/{ty}.parquet').to_pylist():
        if not flt(r):continue
        b=r['bbox'];x,y=t.transform((b['xmin']+b['xmax'])/2,(b['ymin']+b['ymax'])/2);x-=CX;y-=CY;d,j=K.query([x,y])
        if d<lim:r['_']=(j*4/1000,d,x,y,j);r['side']='L' if (x-nb['x'][j])*nb['nx'][j]+(y-nb['y'][j])*nb['ny'][j]<0 else 'R';out.append(r)
    return sorted(out,key=lambda r:r['_'][0])
if __name__=='__main__':
    for ty,lim,f in(('infrastructure',220,lambda r:r['class'] in('parking','toilets')),('place',350,lambda r:any(k in str(r['basic_category'])+str((r['names'] or {}).get('primary')).lower() for k in('gas_station','fueling','rest area','rest stop','service centre','truck stop','ev_charging')))):
        for r in near(ty,lim,f):
            q=r['_'];a=''
            if r.get('geometry'):
                g=shapely.from_wkb(r['geometry'])
                if g.geom_type!='Point':g=shapely.transform(g,lambda p:np.stack(t.transform(p[:,0],p[:,1]),-1));a=round(g.area)
            if ty=='infrastructure' and r['class']=='parking' and (a=='' or a<250):continue
            print(ty[:5],round(q[0],2),r['side'],round(q[1]),r.get('class') or r['basic_category'],(r['names'] or {}).get('primary'),a,r.get('confidence') and round(r['confidence'],2))
