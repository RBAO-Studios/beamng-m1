"""Rest areas and service centres: collects their parking, roads and buildings from Overture Maps (OpenStreetMap based) into poi/sites.json, and all buildings near the motorway into poi/buildings.npz."""
import json,numpy as np,pyarrow.parquet as pq,pyarrow.compute as pc,shapely
from common import *
from scipy.spatial import cKDTree
from pyproj import Transformer
t=Transformer.from_crs('EPSG:4326','+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +datum=WGS84',always_xy=True);tr=lambda g:shapely.transform(shapely.from_wkb(g),lambda p:np.stack(t.transform(p[:,0],p[:,1]),-1))
nb=chains[0];K=cKDTree(np.c_[nb['x'],nb['y']])
L=[('Wyong northbound',68.75,'L','service'),('Wyong southbound',68.92,'R','service'),('Medowie Road',154.72,'R','rest'),('Twelve Mile northbound',155.84,'L','rest'),('Twelve Mile Creek',157.65,'R','rest'),('The Rock',180.88,'R','service'),('Station Creek',182.55,'L','rest'),('Browns Flat',190.73,'R','rest'),('Nerong Waterholes',191.62,'L','rest'),
('Bulahdelah',215.0,'L','service'),('Chapmans southbound',224.55,'R','rest'),('Chapmans northbound',224.68,'L','rest'),('Kennedys Gap',237.28,'R','rest'),('Coolongolook northbound',241.0,'L','service'),('Coolongolook southbound',241.22,'R','service'),('Wang Wauk',248.18,'L','rest'),('Nabiac',256.55,'L','service'),('Nabiac south',256.55,'R','rest'),('Rainbow Flat',259.61,'L','service'),
('Talawahl Creek',266.06,'R','rest'),('Four Mile Hill',277.04,'L','rest'),('Taree',279.33,'L','service'),('Tom Cat Creek',308.64,'L','rest'),('Johns River',313.28,'R','rest'),('Kew',326.5,'L','service'),('Burrawan',336.64,'L','rest'),('Cooperabung truck stop',340.6,'L','rest'),('Port Macquarie',349.0,'R','service'),('Barrys Creek southbound',373.9,'R','rest'),('Barrys Creek northbound',373.98,'L','rest'),('Bloodwood',383.25,'L','rest'),('South Kempsey',387.45,'R','service'),('South Kempsey north',388.45,'L','service'),
('Clybucca southbound',418.18,'R','rest'),('Clybucca northbound',418.22,'L','rest'),('Paddys Rest',431.57,'L','rest'),('Nambucca Heads',455.58,'L','service'),('Bonville',483.4,'L','rest'),('Boambee',491.56,'L','service'),('Englands Road',493.06,'R','service'),('Sapphire',508.3,'R','service')]
def load(ty,cols,cond=None):
    T=pq.read_table(f'poi/{ty}.parquet',columns=cols+['bbox','geometry']);b=pc.struct_field(T['bbox'],'xmin').to_numpy(),pc.struct_field(T['bbox'],'xmax').to_numpy(),pc.struct_field(T['bbox'],'ymin').to_numpy(),pc.struct_field(T['bbox'],'ymax').to_numpy()
    x,y=t.transform((b[0]+b[1])/2,(b[2]+b[3])/2);r=np.hypot(b[1]-b[0],b[3]-b[2])*56000;return T,np.c_[x,y],r
def main():
    AC=np.concatenate([np.c_[c['x'],c['y']] for c in chains]);AK=cKDTree(AC)
    TB,cb,_=load('building',['class','subtype','height','num_floors']);d,j=K.query(cb,distance_upper_bound=620);w=np.where(np.isfinite(d))[0];B=TB.take(w).to_pylist();print('buildings within 620 m',len(B))
    G=[tr(r['geometry']) for r in B];rec=[];
    for r,g in zip(B,G):
        for q in(g.geoms if g.geom_type=='MultiPolygon' else [g]):
            if q.area<9:continue
            q=q.simplify(.35);rec.append(dict(c=r['class'] or '',h=r['height'],p=[[round(a,2),round(b,2)] for a,b in q.exterior.coords[:-1]]))
    json.dump(rec,open('poi/buildings.json','w'),separators=(',',':'))
    TI_,ci,ri=load('infrastructure',['class','names']);TR_,cr,rr=load('road',['class','subclass','names']);TP=pq.read_table('poi/place.parquet').to_pylist();px=np.array([[ (r['bbox']['xmin']+r['bbox']['xmax'])/2,(r['bbox']['ymin']+r['bbox']['ymax'])/2] for r in TP]);px=np.stack(t.transform(px[:,0],px[:,1]),-1);out=[]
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
    json.dump(out,open('poi/sites.json','w'))
main()
