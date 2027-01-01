"""Trees and bushes where the canopy height map shows forest."""
from common import *
import terrain as TR
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree
WC='levels/west_coast_usa/art/shapes/trees/';IT='levels/italy/art/shapes/trees/trees_italy/'
KIND=dict(tall=(WC+'trees_eucalyptus/eucalyptus_tall.dae',22.5),double=(WC+'trees_eucalyptus/eucalyptus_double.dae',14.7),group=(WC+'trees_eucalyptus/eucalyptus_group.dae',20.3),
 scraggly=(IT+'scraggly_bush.dae',3.8),fluffy=(IT+'fluffy_bush.dae',2.5),shrub=(WC+'trees_shrub/shrub_e.dae',3.1),
 bangalow=('levels/jungle_rock_island/art/shapes/trees/trees_palm/palm_medium.dae',17.4),bangalow_yg=('levels/jungle_rock_island/art/shapes/trees/trees_palm/palm_small.dae',8.3),cabbage=(WC+'trees_palm/fanpalm_tall.dae',17.1))
PALMS={5:.015,6:.04,7:.055,8:.08,10:.05,11:.10,12:.12,13:.13,14:.11}                  # share of the trees near the road that are palms, by section: more towards the north
# spacing in metres by distance from the edge of the motorway: trees, bushes
BANDS=[(0,60,9.5,8.),(60,180,12.,14.),(180,420,17.,0),(420,880,23.,0)]
CLEAR,CLEAR_BUSH=9.,4.5                          # metres kept free beside the seal
SOLID=15.                                       # trees nearer than this can be hit; more would slow the game's collision rebuild
CB=1024
def place():
    z=np.load(W+'chm.npz');A=np.stack([maximum_filter(a,3) for a in z['A']]);IX={tuple(k):n for n,k in enumerate(z['cells'].tolist())};shift=z['shift'];rng=np.random.default_rng(1);RS=np.concatenate([TR.road_samples(3.,True)]);FT=np.load(W+'foot.npy') if os.path.exists(W+'foot.npy') else np.zeros((0,2));FK=cKDTree(FT) if len(FT) else None;K=cKDTree(RS[:,:2]);main=TR.RT
    lo,hi=z['cells'].min(0),z['cells'].max(0)+1;LUT=np.full(hi-lo,-1)
    for k,n in IX.items():LUT[k[0]-lo[0],k[1]-lo[1]]=n
    def height(p):
        q=p+shift;k=np.floor(q/CB).astype(int);ok=((k>=lo)&(k<hi)).all(1);n=np.where(ok,LUT[tuple((np.clip(k,lo,hi-1)-lo).T)],-1);ij=np.clip(((q-k*CB)/2).astype(int),0,511);return np.where(n>=0,A[n,ij[:,1],ij[:,0]],0).astype(float)
    T=np.load(W+'terrain.npz');D=TR.Surf(T['P'][:,:2]);Z=T['P'][:,2]
    def surf(p):r,f=D(Z,p);return r,T['N'][D.D.simplices[f],2].mean(1)
    S=json.load(open(W+'placed.json')) if os.path.exists(W+'placed.json') else [];parts=[]
    import bores
    for d0,d1,st,sb in BANDS:
        for bush,sp in((0,st),(1,sb)):
            if not sp:continue
            p=TR.lat(sp,d1+25);p=p+rng.uniform(-.42,.42,p.shape)*sp;dm=main.query(p,distance_upper_bound=950)[0]-12;k=(dm>=d0)&(dm<d1);p,dm=p[k],dm[k];h=height(p);k=(h>=(1 if bush else 5));p,dm,h=p[k],dm[k],h[k]
            if bush:k=(h<4)|(rng.random(len(p))<.55);p,dm,h=p[k],dm[k],h[k]
            d=K.query(p,distance_upper_bound=60)[0];k=d>=(CLEAR_BUSH if bush else CLEAR)
            if FK is not None:k&=FK.query(p,distance_upper_bound=9.)[0]>(3. if bush else 6.5)
            p,dm,h,d=p[k],dm[k],h[k],d[k];zz,nz=surf(p);k=(zz>1.2)&(nz>(.62 if bush else .7));p,dm,h,d,zz=p[k],dm[k],h[k],d[k],zz[k];m=len(p);u=rng.random(m)
            if bush:names=np.array(['scraggly','fluffy','shrub']);n=names[(u*3).astype(int)];w=np.where(h>=4,1.2+2.2*rng.random(m),np.maximum(1.,h));H0=np.array([KIND[q][1] for q in names])[(u*3).astype(int)];s=np.clip(w/H0,.55,1.25)
            else:H=h*(.88+.24*rng.random(m));n=np.where(dm>180,'group',np.where((H<14)|(u<.35),'double',np.where(u<.5,'tall','group')));H0=np.array([KIND[q][1] for q in n.tolist()]) if m else np.zeros(0);s=np.clip(H/H0,.45,1.3)
            if not bush and RID in PALMS and m:   # palms stand in groups on low, wet ground, most of them at the forest edge
                X_,Y_=(p+[CX,CY]).T;gr=np.sin(X_/83.+1.7*np.sin(Y_/131.))*np.sin(Y_/97.+1.3*np.sin(X_/149.));w=np.where((dm<300)&(zz<70)&(rng.random(m)<PALMS[RID]*np.where(gr>.25,3.4,.35)*np.where(dm<45,1.7,1.)))[0]
                v=rng.random(len(w));nw=np.where(v<.5,'bangalow',np.where(v<.72,'bangalow_yg','cabbage'));n=n.astype('U12');n[w]=nw;s[w]=np.clip(h[w]/17.,.62,1.05)*np.where(v<.72,1.,.95)
            parts.append((n.astype('U12'),np.c_[p,zz-.12-.15*(not bush)],rng.uniform(0,2*np.pi,m),s,np.minimum(d,999),np.full(m,bush),dm))
    n,P,yaw,s,d,bush,dm=(np.concatenate([q[i] for q in parts]) for i in range(7));q=P[:,:2];rad=np.where(bush==1,2.6,8.5)*s;hide=np.zeros(len(q),bool);KQ=cKDTree(q)
    for g in S:                                 # nothing between a driver and a sign
        c=np.array(g['c'][:2]);ch=min(chains[:2],key=lambda c_:np.hypot(c_['x']-c[0],c_['y']-c[1]).min());j=np.hypot(ch['x']-c[0],ch['y']-c[1]).argmin()*ch['st']
        if np.hypot(*(at(ch,j,0.)[:2]-c))>30:continue
        ix=np.array(KQ.query_ball_point(c,185.),int)
        for b in(30,60,90,120,150):
            if j-b<0 or not len(ix):continue
            e=at(ch,j-b,0.)[:2];v=c-e;L=np.hypot(*v);t_=np.clip(((q[ix]-e)@v)/L**2,0,1);hide[ix]|=np.hypot(*(q[ix]-e-t_[:,None]*v).T)<rad[ix]*.8+g['w']/2*t_
    over=(d<rad-1.)&(bush==0)                   # crowns may lean over the shoulder but not over the lanes
    for b in bores.HERE:
        w=np.where((q>b['lo']).all(1)&(q<b['hi']).all(1))[0]
        if len(w):s_,la,_,w_=bores.local(b,q[w,0],q[w,1]);over[w]|=(s_>b['u']-4)&(s_<b['v']+4)&(np.abs(la)<w_+6)
    if RID>=12:                                 # in the built-up parts about half of the trees beside the road go, so that the city can be seen
        import pickle;C_=np.array([b['p'].mean(0) for b in pickle.load(open(W+'city.pkl','rb'))['near'] if b['d']<420]);n_=np.array([len(v) for v in cKDTree(C_).query_ball_point(q,130.)]);u_=(n_>=7)&(dm<220)&(q[:,1]+CY>590000);cut_=u_&(np.random.default_rng(9).random(len(q))<np.where(bush==1,.35,.6));print('thinned in the city',int(cut_.sum()));hide|=cut_
    k=~hide&~over;print('hiding a sign',int(hide.sum()),'over the road',int(over.sum()),'left',int(k.sum()),'solid',int((k&(d<SOLID)&(bush==0)).sum()),dict(zip(*np.unique(n[k],return_counts=True))),'by distance',np.histogram(dm[k],[-20,60,180,420,900])[0])
    np.savez_compressed(W+'trees.npz',n=n[k],P=P[k],yaw=yaw[k],s=s[k],d=d[k],bush=bush[k])
if __name__=='__main__':place()
