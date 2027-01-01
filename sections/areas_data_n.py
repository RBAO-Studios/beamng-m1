"""Rest areas and service centres: collects their parking, roads and buildings from Overture Maps (OpenStreetMap based) into poi_n/sites.json, and all buildings near the motorway into poi_n/buildings.npz."""
import json,numpy as np,pyarrow.parquet as pq,pyarrow.compute as pc,shapely
from common import *
from scipy.spatial import cKDTree
from pyproj import Transformer
t=Transformer.from_crs('EPSG:4326','+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +datum=WGS84',always_xy=True);tr=lambda g:shapely.transform(shapely.from_wkb(g),lambda p:np.stack(t.transform(p[:,0],p[:,1]),-1))
nb=chains[0];K=cKDTree(np.c_[nb['x'],nb['y']])
L=[('Sandy Beach',518.23,'R','service'),('Arrawarra',531.77,'R','rest'),('Halfway Creek southbound',549.6,'R','service'),('Halfway Creek northbound',552.8,'L','service'),('Pillar Valley southbound',588.42,'R','rest'),('Pillar Valley northbound',588.72,'L','rest'),('Mororo',632.9,'R','rest'),('Bundjalung',639.83,'L','rest'),('New Italy',653.7,'L','rest'),('Ballina',699.15,'L','service'),('Tyagarah',729.9,'L','rest'),('Yelgun',742.76,'R','rest'),('Sleepy Hollow northbound',751.9,'L','rest'),('Sleepy Hollow southbound',752.98,'R','rest'),('Chinderah northbound',771.17,'L','service'),('Chinderah southbound',774.76,'R','service')]
def load(ty,cols,cond=None):
    T=pq.read_table(f'poi_n/{ty}.parquet',columns=cols+['bbox','geometry']);b=pc.struct_field(T['bbox'],'xmin').to_numpy(),pc.struct_field(T['bbox'],'xmax').to_numpy(),pc.struct_field(T['bbox'],'ymin').to_numpy(),pc.struct_field(T['bbox'],'ymax').to_numpy()
    x,y=t.transform((b[0]+b[1])/2,(b[2]+b[3])/2);r=np.hypot(b[1]-b[0],b[3]-b[2])*56000;return T,np.c_[x,y],r
def main():
    AC=np.concatenate([np.c_[c['x'],c['y']] for c in chains]);AK=cKDTree(AC)
    TB,cb,_=load('building',['class','subtype','height','num_floors']);d,j=K.query(cb,distance_upper_bound=620);w=np.where(np.isfinite(d))[0];B=TB.take(w).to_pylist();print('buildings within 620 m',len(B))
    G=[tr(r['geometry']) for r in B];rec=[];
    for r,g in zip(B,G):
        for q in(g.geoms if g.geom_type=='MultiPolygon' else [g]):
            if q.area<9:continue
            q=q.simplify(.35);rec.append(dict(c=r['class'] or '',h=r['height'],p=[[round(a,2),round(b,2)] for a,b in q.exterior.coords[:-1]]))
    json.dump(rec,open('poi_n/buildings.json','w'),separators=(',',':'))
    TI_,ci,ri=load('infrastructure',['class','names']);TR_,cr,rr=load('road',['class','subclass','names']);TP=pq.read_table('poi_n/place.parquet').to_pylist();px=np.array([[ (r['bbox']['xmin']+r['bbox']['xmax'])/2,(r['bbox']['ymin']+r['bbox']['ymax'])/2] for r in TP]);px=np.stack(t.transform(px[:,0],px[:,1]),-1);out=[]
    for name,km,side,kind in L:
        c=at(nb,km*1000.,(-1 if side=='L' else 1)*(70 if kind=='rest' else 120))[:2];s=dict(name=name,s=km*1000.,side=side,kind=kind)
        R_=170 if kind=='rest' else 230;lat=lambda p:((np.asarray(p)-[nb['x'][k],nb['y'][k]])@[nb['nx'][k],nb['ny'][k]] if (k:=K.query(p)[1])>=0 else 0);sg=-1 if side=='L' else 1;ok=lambda p:lat(p)*sg>4 and np.hypot(*(np.asarray(p)-c))<R_
        s['c']=c.tolist();s['parking']=[];s['toilets']=[];s['roads']=[];s['places']=[]
        for i in np.where(np.hypot(*(ci-c).T)<R_+ri)[0]:
            r=TI_.slice(i,1).to_pylist()[0];g=tr(r['geometry']);p=np.array(g.centroid.coords[0])
            if not ok(p):continue
            if r['class']=='parking' and g.geom_type=='Polygon':s['parking'].append([[round(a,2),round(b,2)] for a,b in g.exterior.coords[:-1]])
            if r['class']=='toilets':s['toilets'].append([[round(a,2),round(b,2)] for a,b in (g.exterior.coords[:-1] if g.geom_type=='Polygon' else [g.centroid.coords[0]])])
        for i in np.where(np.hypot(*(cr-c).T)<R_+rr)[0]:
            r=TR_.slice(i,1).to_pylist()[0]
            link=r['class'] not in('service','unclassified','unknown')
            g=np.array(tr(r['geometry']).coords);k=[ok(p) for p in g]
            if link:                       # other roads only where the model has none
                e=np.array(shapely.LineString(g).segmentize(5.).coords);far=AK.query(e)[0]>5
                if far.mean()<.35 or not any(k):continue
                s['roads'].append(dict(p=np.round(e,2).tolist(),k='link'));print('   added',name,r['class'],r['subclass'],(r['names'] or {}).get('primary'),len(e)*5);continue
            if any(k):s['roads'].append(dict(p=np.round(g,2).tolist(),k=r['subclass'] or r['class']))
        for i in np.where(np.hypot(*(px-c).T)<R_)[0]:
            if ok(px[i]):s['places'].append([str(TP[i]['basic_category']),(TP[i]['names'] or {}).get('primary'),*np.round(px[i],1).tolist()])
        out.append(s);bn=sum(1 for q in rec if ok(np.mean(q['p'],0)));print(name,side,'parking',[round(shapely.Polygon(p).area) for p in s['parking']],'toilets',len(s['toilets']),'roads',len(s['roads']),round(sum(np.hypot(*np.diff(np.array(r['p']),axis=0).T).sum() for r in s['roads'])),'m, buildings',bn,'places',len(s['places']))
    json.dump(out,open('poi_n/sites.json','w'))
main()
