"""Picture trees of the unbroken road: clumps of gum trees on crossed upright pictures. Usage: cards.py OUT REGION
far_N: forest more than NEARW from the motorway, always drawn. strip_N: the same for the trees beside the road, drawn only where the real ones are not."""
import sys,json,os,glob,numpy as np;os.environ['REGION']=sys.argv[2]
from scipy.spatial import cKDTree
from dae import Mesh,write
OUT,j=sys.argv[1],int(sys.argv[2]);H=os.path.dirname(os.path.abspath(__file__));R=json.load(open(H+'/regions.json'));c=np.array(R[j-1]['c'],float);NEARW=130.;SH=f'{OUT}/levels/m1_unbroken/art/shapes/r{j}'
P0=json.load(open(OUT+'/levels/m1_unbroken/index.json'));road=[];tan=[]
for k in('nb','sb'):
    a=np.array(P0['paths'][k])[:,:2]-c;n=np.hypot(*np.diff(a,axis=0).T);ok=n<200
    for f in(0,.25,.5,.75):road.append((a[:-1]+np.diff(a,axis=0)*f)[ok]);tan.append((np.diff(a,axis=0)/np.maximum(n,1e-6)[:,None])[ok])
road=np.concatenate(road);tan=np.concatenate(tan);RT=cKDTree(road)
z=np.load(f'{H}/work/r{j}/trees.npz');rng=np.random.default_rng(j);T=z['bush']==0;P=z['P'];dm,near=RT.query(P[:,:2]);dm=dm-12
keep=np.ones(len(P),bool)
for sm,sd,jj in[(P0['seams'][q-1],s,q) for q,s in((j,-1),(j-1,1)) if 1<=q<=len(P0['seams'])]:keep&=((P[:,:2]+c-sm['p'])@np.array(sm['d']))*sd>0
H0=dict(tall=22.5,double=14.7,group=20.3,bangalow=17.4,bangalow_yg=8.3,cabbage=17.1,rain_a=17.6,rain_b=28.);hh=np.array([H0.get(n,0) for n in z['n'].tolist()])*z['s']
for f in glob.glob(SH+'/far*trees_*.dae')+glob.glob(SH+'/strip_*.dae'):os.remove(f)
np.save(f'{H}/work/r{j}/dm.npy',dm)
rows=[];quads=0;LU=None
if j>=8:from lush import lush;LU=lush(P[:,1]+c[1]);from lush import surface;SF=surface()   # greener towards Coffs Harbour
wet=np.isin(z['n'],['rain_a','rain_b','bangalow','bangalow_yg'])
def build(sel,step,size,pre,wide):
    """one clump for every step x step metres that has trees in it"""
    global quads
    step=step*.8 if LU is not None and pre=='farthertrees' else step;w=np.where(sel)[0];g=np.floor(P[w,:2]/step).astype(int);o=np.lexsort(g.T);w,g=w[o],g[o];cut=np.r_[0,np.where(np.any(np.diff(g,axis=0),axis=1))[0]+1,len(w)];out={}
    for a,b in zip(cut[:-1],cut[1:]):
        i=w[a+rng.integers(b-a)];h=float(np.clip(hh[w[a:b]].mean()*1.12,7,27));p=P[i];t=tan[near[i]];ang=np.arctan2(t[1],t[0])+rng.uniform(-.25,.25);k=tuple(np.floor(p[:2]/size).astype(int).tolist());m=out.setdefault(k,Mesh());v=rng.integers(8);L=wide*rng.uniform(.88,1.12)/2
        G=LU is not None and rng.random()<LU[i];mt,fv=('m1_treecards_g',.5) if G else ('m1_treecards',1.)
        if G:v=int(rng.integers(4))+(4 if wet[i] or rng.random()<.25 else 0)
        for q in(np.pi/4,-np.pi/4):
            d=np.array([np.cos(ang+q),np.sin(ang+q)])*L;dz=0. if LU is None else float(np.clip(np.nan_to_num(np.diff(SF(p[None,:2]+np.array([-d*.8,d*.8])))[0]/1.6),-.6*L,.6*L));u0,v0=(v%4)/4,1-(v//4+1)*.5*fv;u=(u0+.003,u0+.247) if rng.random()<.5 else (u0+.247,u0+.003);e=1.5;f=.004+0*e
            for s_ in(1,-1):               # one for each side, both lit from above like the ground
              u=u[::s_];d=d*s_;dz=dz*s_
              m.quad([[p[0]-d[0],p[1]-d[1],p[2]-e-dz],[p[0]+d[0],p[1]+d[1],p[2]-e+dz],[p[0]+d[0],p[1]+d[1],p[2]+h+dz],[p[0]-d[0],p[1]-d[1],p[2]+h-dz]],mt,[(u[0],v0+f*fv),(u[1],v0+f*fv),(u[1],v0+.498*fv),(u[0],v0+.498*fv)],(0,0,1.));quads+=1;v=(v//4*4+(v+3)%4) if G else (v+3)%8
    for k,m in out.items():
        o=np.array([(k[0]+.5)*size,(k[1]+.5)*size,0]);n=f'{pre}_{k[0]}_{k[1]}'.replace('-','m');write(f'{SH}/{n}.dae',[('trees_a2',m.done(o))]);rows.append(dict(name=n,kind='strip' if pre=='strip' else 'trees',pos=o.tolist(),r=size/2))
build(keep&T&(dm>=NEARW-15)&(dm<430),24.,512.,'fartrees',29.);build(keep&T&(dm>=430),38.,1024.,'farthertrees',46.);build(keep&T&(dm<NEARW-15),15.,256.,'strip',18.)
json.dump(rows,open(f'{OUT}/levels/m1_unbroken/cards_{j}.json','w'));print(j,len(rows),'shapes',quads,'pictures')
