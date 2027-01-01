"""Makes the bush of the Coffs Coast green: rainforest trees, more palms, big-leaved undergrowth and ferns, bananas in their plots, farms kept clear.
Starts from trees_base.npz (what trees.py placed). Usage: REGION=8 lush.py"""
import shapely
from scipy.spatial import cKDTree
from common import *
import terrain as TR
JR='levels/jungle_rock_island/art/shapes/trees/'
LKIND=dict(rain_a=(JR+'trees_tropical_2/tro_tree_2_filler.dae',17.6),rain_b=(JR+'trees_tropical_2/tro_tree_2_filler_02.dae',28.),leafy_a=(JR+'tropical_wide_leaves/tropical_plant_02_a.dae',2.5),leafy_b=(JR+'tropical_wide_leaves/tropical_plant_03_c.dae',5.5),
 tbush=(JR+'bush_tropical_1/tro_bush_small.dae',1.9),fern=('levels/driver_training/art/shapes/groundcover/lush_ferns_01_b.dae',1.1),banana=('levels/m1_unbroken/art/shapes/plants/m1_banana.dae',4.),banana_s=('levels/m1_unbroken/art/shapes/plants/m1_banana_young.dae',2.4))
_ss=lambda a,b,N:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(N,float)-a)/(b-a),0,1))
def lush(N):                               # 0 at Nambucca, 1 from about Sawtell to Woolgoolga, 0 to Tyndale (the northern way into Grafton), 1 from there north; N in the model's frame
    return _ss(332000,360000,N)-_ss(383500,388500,N)+_ss(446800,450300,N)
REAL=70.                                  # bananas nearer than this to the seal are plants of the game, the others are pictures
def rowspace(g):                          # direction of the rows of a plot: along its longest side
    r=np.array(shapely.minimum_rotated_rectangle(g).exterior.coords);e=np.diff(r,axis=0)[:2];d=e[np.hypot(*e.T).argmax()];return d/np.hypot(*d)
def plots():
    return [] if not os.path.exists(W+'plots.json') else [(o['kind'],shapely.Polygon(o['p'][0],o['p'][1:]).buffer(0),o['d']) for o in json.load(open(W+'plots.json'))]
def surface():
    T=np.load(W+'terrain_u.npz')['P'];D=TR.Surf(T[:,:2]);Z=T[:,2];return lambda p:D(Z,p)[0]
def main():
    json.dump({k:v[0] for k,v in LKIND.items()},open(W+'lush_shapes.json','w'))
    z=dict(np.load(W+'trees_base.npz'));n=z['n'].astype('U12');P,yaw,s,d,bush=z['P'].copy(),z['yaw'].copy(),z['s'].copy(),z['d'],z['bush'].astype(int);rng=np.random.default_rng(5);PL=plots();surf=surface()
    U=shapely.union_all([g.buffer(4) for _,g,_ in PL]) if PL else shapely.Polygon();shapely.prepare(U);inp=shapely.contains_xy(U,P[:,0],P[:,1]);
    # an open view of the blueberries and nets that stand close to the road
    see=[];pth=TR.RT.data
    for kind,g,dmin in PL:
        if kind!='banana' and dmin<(150 if kind=='cane' else 235):q=np.array(g.exterior.segmentize(20).coords);see.append(shapely.MultiPoint(np.r_[q,pth[TR.RT.query(q)[1]]]).convex_hull)
    V=shapely.union_all(see) if see else shapely.Polygon();shapely.prepare(V);inp|=shapely.contains_xy(V,P[:,0],P[:,1])&(z['bush']==0)&(rng.random(len(P))<.93)
    k=~inp;n,P,yaw,s,d,bush=n[k],P[k],yaw[k],s[k],d[k],bush[k]
    L=lush(P[:,1]+CY);x,y=P[:,0]+CX,P[:,1]+CY;gr=np.sin(x/71.+1.5*np.sin(y/113.))*np.sin(y/89.+1.2*np.sin(x/131.));u=rng.random(len(n));tree=bush==0
    H0=dict(tall=22.5,double=14.7,group=20.3,bangalow=17.4,bangalow_yg=8.3,cabbage=17.1);h=np.array([H0.get(q,0) for q in n.tolist()])*s;palm=np.isin(n,['bangalow','bangalow_yg','cabbage']);dm=TR.RT.query(P[:,:2])[0]-12
    share=L*np.where(gr>.1,.80,.52)*np.where(P[:,2]<90,1.,.7);big=h>21;s2=np.where(big,h/28.,h/17.6).clip(.5,1.15);w=tree&~palm&(u<share)&(d>11.5*s2+1);n[w]=np.where(big,'rain_b','rain_a')[w];s[w]=s2[w]
    v=rng.random(len(n));w2=tree&~w&~palm&(v<L*.13*np.where(gr>0,1.8,.5))&(dm<330)&(d>5);n[w2]=np.where(v[w2]*1e4%1<.62,'bangalow','bangalow_yg');s[w2]=np.clip(h[w2]/17.,.65,1.05)
    b=(bush==1)&(rng.random(len(n))<.8*L);q=rng.random(len(n));kinds=np.array(['leafy_a','leafy_b','tbush','fern']);kk=kinds[np.searchsorted([.28,.42,.75],q)];kk=np.where((d<9)&(kk=='leafy_b'),'fern',kk);n[b]=kk[b];s[b]=rng.uniform(.8,1.35,b.sum())
    add=[]                                 # more growth at the foot of the trees beside the road
    RS=cKDTree(TR.road_samples(3.,True)[:,:2]);FT=np.load(W+'foot.npy');FK=cKDTree(FT);i=np.where(tree&(dm<75))[0]
    for rep in range(1 if RID>9 else 2):
        j=i[rng.random(len(i))<L[i]*.55];p=P[j,:2]+rng.normal(0,3.6,(len(j),2));dd=RS.query(p)[0];ok=(dd>5.5)&(FK.query(p)[0]>3)&~shapely.contains_xy(U,p[:,0],p[:,1]);p,dd=p[ok],dd[ok];kn=kinds[np.searchsorted([.30,.45,.60],rng.random(len(p)))];kn=np.where((dd<10)&(kn=='leafy_b'),'fern',kn);add.append((kn,np.c_[p,surf(p)-.12],rng.uniform(.8,1.4,len(p)),dd,np.ones(len(p),int)))
    for kind,g,dmin in PL:                 # bananas near the road, in rows
        if kind!='banana' or dmin>REAL+20:continue
        e=rowspace(g);f=np.array([-e[1],e[0]]);c=np.array(g.centroid.coords[0]);v=(np.array(g.exterior.coords)-c)@np.c_[e,f];a,b_=np.meshgrid(np.arange(v[:,0].min(),v[:,0].max(),2.7),np.arange(v[:,1].min(),v[:,1].max(),3.4));p=np.c_[a.ravel(),b_.ravel()]+rng.uniform(-.45,.45,(a.size,2));p=c+p[:,:1]*e+p[:,1:]*f;p=p[shapely.contains_xy(g,p[:,0],p[:,1])]
        if not len(p):continue
        r=TR.RT.query(p)[0]-12;p=p[r<REAL];dd=RS.query(p)[0] if len(p) else np.zeros(0);p,dd=p[dd>12],dd[dd>12];young=rng.random(len(p))<.25;add.append((np.where(young,'banana_s','banana'),np.c_[p,surf(p)-.1],np.where(young,rng.uniform(.75,1.15,len(p)),rng.uniform(.85,1.12,len(p))),dd,np.full(len(p),2)))
    if not add:add=[(n[:0],P[:0],s[:0],d[:0],bush[:0])]
    n=np.r_[n,np.concatenate([a[0] for a in add])];P=np.r_[P,np.concatenate([a[1] for a in add])];s=np.r_[s,np.concatenate([a[2] for a in add])];d=np.r_[d,np.concatenate([a[3] for a in add])];bush=np.r_[bush,np.concatenate([a[4] for a in add])];yaw=np.r_[yaw,rng.uniform(0,2*np.pi,len(n)-len(yaw))]
    ok=np.isfinite(P[:,2])&~((RID>9)&(bush==1)&(TR.RT.query(P[:,:2])[0]>95));np.savez_compressed(W+'trees.npz',n=n[ok],P=P[ok],yaw=yaw[ok],s=s[ok],d=d[ok],bush=bush[ok]);near=TR.RT.query(P[:,:2])[0]<142;print('out of the farms',int(inp.sum()),'left',len(n),'near the road',dict(zip(*[q.tolist() for q in np.unique(n[near],return_counts=True)])))
if __name__=='__main__':main()
