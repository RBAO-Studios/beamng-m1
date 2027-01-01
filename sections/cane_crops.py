"""Sugar cane on the fields found by cane.py: tall fields are blocks with leafy sides and a green top, young fields are rows. Usage: REGION=10 cane_crops.py OUT (after cards.py, writes crops_10.json)"""
import sys,glob,shapely
from common import *
import terrain as TR
from dae import Mesh,write
from lush import rowspace,surface,lush
OUT=sys.argv[1];B=f'{OUT}/levels/m1_unbroken';SH=f'{B}/art/shapes/r{RID}';rng=np.random.default_rng(3);surf=surface();TILE=256.
for f in glob.glob(SH+'/crop*.dae'):os.remove(f)
M={};SIDE=(.502,.998);YOUNG=(1-703/1024,1-514/1024)
def put(p,uv,mat,both,n=(0,0,1.),back=True):
    k=tuple(np.floor(np.mean([q[:2] for q in p],0)/TILE).astype(int).tolist());m=M.setdefault(k,[Mesh(),Mesh()])
    for q in m[:2 if both else 1]:
        q.quad(p,mat,uv,n)
        if back:q.quad([p[1],p[0],p[3],p[2]],mat,[uv[1],uv[0],uv[3],uv[2]],n)
def cut(a,b,L):n=max(1,round(np.hypot(*(b-a))/L));return np.array([a+(b-a)*t for t in np.linspace(0,1,n+1)])
def lines(g,e,f,c,step):
    v=(np.array(g.exterior.coords)-c)@np.c_[e,f];lo,hi=v.min(0),v.max(0)
    for i,y in enumerate(np.arange(lo[1]+step/2,hi[1],step)):
        l=shapely.intersection(g,shapely.LineString([c+e*(lo[0]-5)+f*y,c+e*(hi[0]+5)+f*y]))
        for s in getattr(l,'geoms',[l]):
            if s.geom_type=='LineString' and s.length>4:yield i,np.array(s.coords[0]),np.array(s.coords[-1])
cnt={}
for o in json.load(open(W+'plots.json')):
    if o['kind']!='cane' or o['state']=='cut':continue
    g=shapely.Polygon(o['p'][0]).buffer(0);g=max(getattr(g,'geoms',[g]),key=lambda q:q.area);st,dmin=o['state'],o['d'];e=rowspace(g);f=np.array([-e[1],e[0]]);c=np.array(g.centroid.coords[0]);cnt[st]=cnt.get(st,0)+1
    if st=='tall':
        h=rng.uniform(2.9,3.7);roof=h*.72;g=shapely.geometry.polygon.orient(g);xy=np.array(g.exterior.coords);u=0.
        for a,b in zip(xy[:-1],xy[1:]):
            q=cut(a,b,14. if dmin<700 else 30.);z=surf(q);l=np.hypot(*(b-a))/(len(q)-1)
            if l<.05:continue
            for j in range(len(q)-1):put([[*q[j],z[j]-.3],[*q[j+1],z[j+1]-.3],[*q[j+1],z[j+1]+h],[*q[j],z[j]+h]],[(u,SIDE[0]),(u+l/7.2,SIDE[0]),(u+l/7.2,SIDE[1]),(u,SIDE[1])],'m1_cane',True);u+=l/7.2
        S=40.;v=(xy-c)@np.c_[e,f];lo,hi=np.floor(v.min(0)/S),np.ceil(v.max(0)/S);shapely.prepare(g)
        for i in range(int(lo[0]),int(hi[0])):
            for j in range(int(lo[1]),int(hi[1])):
                k=np.array([c+e*(i+s)*S+f*(j+t)*S for s,t in((0,0),(1,0),(1,1),(0,1))]);w=shapely.Polygon(k)
                if g.contains(w):P=[k]
                else:w=g.intersection(w);P=[np.array(x.exterior.coords)[:-1] for x in getattr(w,'geoms',[w]) if x.geom_type=='Polygon' and x.area>1]
                for p in P:
                    if not shapely.Polygon(p).exterior.is_ccw:p=p[::-1]
                    z=surf(p)+roof;t=(p-c)@np.c_[e,f]/6.4
                    for s in range(1,len(p)-1,2):
                        r=min(s+2,len(p)-1);ix=[0,s,s+1,r];put([[*p[x],z[x]] for x in ix],[(t[x,1],t[x,0]) for x in ix],'m1_canetop',True,back=False)
        if dmin<260:                       # leaves standing up out of the top
            V0=SIDE[0]+(SIDE[1]-SIDE[0])*.50
            for i,a,b in lines(g.buffer(-2.),e,f,c,6.4) if g.buffer(-2.).geom_type=='Polygon' and not g.buffer(-2.).is_empty else []:
                q=cut(a,b,14.);d=TR.RT.query(q)[0];z=surf(q)+roof;u=rng.random()
                for j in range(len(q)-1):
                    if d[j]<240:put([[*q[j],z[j]-.75],[*q[j+1],z[j+1]-.75],[*q[j+1],z[j+1]+1.0],[*q[j],z[j]+1.0]],[(u,V0),(u+2,V0),(u+2,SIDE[1]),(u,SIDE[1])],'m1_cane',i%3==0);u+=2
    elif dmin<330:
        h=rng.uniform(.8,1.35)
        for i,a,b in lines(g,e,f,c,2.2):
            q=cut(a,b,14.);d=TR.RT.query(q)[0];z=surf(q);u=rng.random();l=np.hypot(*(b-a))/(len(q)-1)/7.2
            for j in range(len(q)-1):
                if d[j]<(170 if i%2 else 320):put([[*q[j],z[j]-.06],[*q[j+1],z[j+1]-.06],[*q[j+1],z[j+1]+h],[*q[j],z[j]+h]],[(u,YOUNG[0]),(u+l,YOUNG[0]),(u+l,YOUNG[1]),(u,YOUNG[1])],'m1_cane',i%4==0)
                u+=l
rows=[];tris=[0,0]
for (i,j),(A,B2) in M.items():
    o=np.array([(i+.5)*TILE,(j+.5)*TILE,0]);n=f'crop_{i}_{j}'.replace('-','m');a,b=A.done(o),B2.done(o);tris[0]+=len(a[1]);tris[1]+=len(b[1]) if b else 0;write(f'{SH}/{n}.dae',[('crop_a130',a)]+([('crop_a3',b)] if b else []));rows.append(dict(name=n,kind='trees',pos=o.tolist(),r=TILE/2))
json.dump(rows,open(f'{B}/crops_{RID}.json','w'));print(RID,cnt,len(rows),'shapes',tris,'triangles')
O=[(o['name'],o['pos']) for o in json.load(open(W+'build_road.json'))['objs']];k=0
for f in glob.glob(SH+'/road_*.dae'):os.remove(f)
for n,pos in O:
    l=lush(pos[1]+CY);t=open(f'{HERE}/out/levels/{LV}/art/shapes/{n}.dae').read()
    if l>.25 and 'm1_verge' in t:open(f'{SH}/{n}.dae','w',newline='\n').write(t.replace('m1_verge','m1_verge_g' if l>.66 else 'm1_verge_m'));k+=1
print(k,'road pieces with green edges')
