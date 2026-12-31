"""Where the farms of the Coffs Coast stand: bananas on the slopes, blueberries on gentler ground, some under nets. Usage: REGION=8 plots.py  -> work/r8/plots.json
Blueberry blocks and nets are traced from the model's Sentinel-2 pictures; bananas come from OpenStreetMap and from slopes where the canopy map shows an even 2 to 6 m of growth."""
import shapely,shapely.ops as so
from scipy.ndimage import label,binary_opening,binary_closing
from scipy.spatial import cKDTree
from common import *
import terrain as TR
A=lambda x0,y0,k,ox=0,oy=0,X=0,Y=0:(lambda p:(x0+5*(ox+(p[0]-X)/k)-CX,y0-5*(oy+(p[1]-Y)/k)-CY))
KOR=A(186291.4,374500,2,300,450);MOO=A(189356.2,379500,2.5,150,300,0,800);MO2=A(189356.2,379500,1);BOA=A(182957.7,369500,2,0,550,0,500)   # picture coordinates used while tracing
NETS=[(KOR,[(745,212),(795,170),(843,178),(838,225),(800,232)]),(KOR,[(720,265),(768,238),(778,255),(738,280)]),(KOR,[(735,345),(765,335),(775,385),(745,440),(705,460),(690,440)]),(KOR,[(730,480),(790,425),(830,430),(800,500),(765,548),(705,520)]),(KOR,[(785,345),(828,340),(830,372),(795,370)]),
 (MOO,[(325,1200),(365,1190),(385,1250),(335,1275)]),(MOO,[(400,1210),(465,1250),(460,1310),(395,1290)]),(MOO,[(490,1245),(610,1265),(540,1370),(475,1310)]),(MO2,[(430,655),(462,655),(462,712),(427,708)]),(MO2,[(355,600),(415,600),(418,624),(360,625)]),
 (BOA,[(75,780),(115,775),(130,815),(95,825)]),(BOA,[(165,795),(215,800),(250,870),(270,920),(240,950),(165,890)]),(BOA,[(600,745),(660,760),(655,800),(600,790)])]
OPEN=[(KOR,[(640,450),(690,385),(722,352),(690,440),(655,478)]),(MOO,[(480,895),(555,890),(510,1060),(465,1080)]),(MOO,[(270,1060),(400,1000),(440,990),(370,1100),(330,1180),(240,1200)]),(MOO,[(615,1277),(845,1300),(820,1385),(560,1370)]),(MO2,[(415,626),(466,622),(464,640),(420,642)]),(BOA,[(620,690),(665,680),(670,742),(610,740)])]
BAN=[(KOR,[(60,215),(130,250),(100,330),(60,290)]),(KOR,[(260,620),(240,520),(300,470),(400,490),(380,640)]),(KOR,[(430,360),(540,310),(590,350),(500,400),(430,400)])]
poly=lambda f,q:shapely.Polygon([f(p) for p in q]).buffer(0)
road=shapely.union_all([shapely.LineString(s[:,:2]).buffer(1) for s in [TR.route()]]) if 0 else None
RS=TR.road_samples(4.,True);KR=cKDTree(RS[:,:2]);FT=np.load(W+'foot.npy');KF=cKDTree(FT)
z=np.load(W+'chm.npz');cells,H,sh=z['cells'],z['A'],z['shift'];lo=cells.min(0);n=(cells.max(0)-lo+1)*512;G=np.zeros((n[1],n[0]),np.uint8)
for c,a in zip(cells,H):i,j=(c-lo)*512;G[j:j+512,i:i+512]=a
pt=lambda ij:np.c_[(ij[:,1]+.5)*2+lo[0]*1024-sh[0],(ij[:,0]+.5)*2+lo[1]*1024-sh[1]]
# even growth of 2 to 6 m: bananas (houses, dunes and forest edges are thrown out)
m=(G>=2)&(G<=6);m=binary_opening(binary_closing(m,iterations=2),iterations=5);L,k=label(m);plots=[]
def blob(mask):                            # outline of a blob of 2 m squares
    ij=np.argwhere(mask);return shapely.union_all(shapely.box(*(pt(ij)-1).T,*(pt(ij)+1).T)).buffer(3).buffer(-3).simplify(2.5)
from scipy.ndimage import find_objects
for q,sl in enumerate(find_objects(L),1):
    s=L[sl]==q
    if s.sum()*4<2500:continue
    ij=np.argwhere(s)+[sl[0].start,sl[1].start];p=pt(ij);c=p.mean(0);y=c[1]+CY;x=c[0]+CX
    if not 364200<y<378600:continue
    if y>374800 and x>191500 or KF.query_ball_point(c,60,return_length=True)>60:continue   # dunes, suburbs
    h=ground(p[::5,0],p[::5,1]);A_=np.c_[p[::5]-c,np.ones(len(h))];g=np.linalg.lstsq(A_,h,rcond=None)[0];sl_=np.hypot(*g[:2])
    if h.mean()<6 or sl_<.035:continue
    pp=np.zeros((s.shape[0]+2,s.shape[1]+2),bool);pp[1:-1,1:-1]=s;ij0=np.array([sl[0].start-1,sl[1].start-1]);w=np.argwhere(pp);o=pt(w+ij0);plots.append(['banana',shapely.union_all(shapely.box(o[:,0]-1,o[:,1]-1,o[:,0]+1,o[:,1]+1)).buffer(3).buffer(-5).simplify(2.)])
nc=len(plots)
for f,q in BAN:plots.append(['banana',poly(f,q)])
import pyarrow.parquet as pq;from pyproj import Transformer
t=Transformer.from_crs('EPSG:4326','+proj=tmerc +lat_0=-33.62 +lon_0=151.155 +k=1 +datum=WGS84',always_xy=True)
for r in pq.read_table(f'{HERE}/poi/coffs_land_use.parquet').to_pylist():
    tg=dict(r['source_tags'] or [])
    if r['class']=='orchard' and 'banana' in tg.get('trees',''):
        g=shapely.transform(shapely.from_wkb(r['geometry']),lambda a:np.c_[t.transform(a[:,0],a[:,1])]-[CX,CY])
        if TR.RT.query(np.array(g.centroid.coords))[0][0]<2600:plots.append(['banana',g])
for f,q in NETS:plots.append(['net',poly(f,q)])
for f,q in OPEN:plots.append(['berry',poly(f,q)])
# nothing on roads, houses or another plot
used=shapely.Polygon();out=[]
for kind,g in sorted(plots,key=lambda q:['net','berry','banana'].index(q[0])):
    b=g.buffer(20);x0,y0,x1,y1=b.bounds;r=RS[(RS[:,0]>x0)&(RS[:,0]<x1)&(RS[:,1]>y0)&(RS[:,1]<y1),:2];f=FT[(FT[:,0]>x0)&(FT[:,0]<x1)&(FT[:,1]>y0)&(FT[:,1]<y1)]
    if len(r):g=g.difference(shapely.union_all(shapely.points(r[::2]).tolist() and [shapely.Point(p).buffer(14) for p in r[::2]]))
    if len(f):g=g.difference(shapely.union_all([shapely.Point(p).buffer(7) for p in f[::2]]))
    g=g.difference(used.buffer(6)).buffer(-2).buffer(2)
    for a in (g.geoms if hasattr(g,'geoms') else [g]):
        if a.area>1200:out.append(dict(kind=kind,p=[np.round(np.array(q.coords),2).tolist() for q in [a.exterior,*a.interiors]],d=float(TR.RT.query(np.array(a.exterior.coords))[0].min())));used=used.union(a)
json.dump(out,open(W+'plots.json','w'))
for k in('banana','net','berry'):
    s=[(shapely.Polygon(o['p'][0],o['p'][1:]).area/1e4,o['d']) for o in out if o['kind']==k];print(k,len(s),'plots',round(sum(a for a,_ in s),1),'ha; within 150 m of the road',round(sum(a for a,d in s if d<150),1),'ha; closest',sorted(round(d) for _,d in s)[:8])
