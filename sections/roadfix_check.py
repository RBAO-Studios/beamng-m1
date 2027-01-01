"""Rays straight down on the solid roads before and after roadfix.py: second surfaces under the top one, holes, and steps of the top along the lanes. roadfix_check.py OUT_U SECTION"""
import sys,os,json,numpy as np,shapely
from geo import load
B,N=sys.argv[1],int(sys.argv[2]);H=os.path.dirname(os.path.abspath(__file__));I=json.load(open(B+'/levels/m1_unbroken/index.json'));R=json.load(open(f'{B}/roadfix_{N}.json'));INV={v:k for k,v in R.items()}
src=lambda f:(B if f.startswith('/levels/m1_unbroken/') else H+'/out')+f
P=sorted({(INV.get(p['f'],p['f']),p['x'],p['y']) for p in I['pieces'] if p['s']==N and p['k']=='road'})
def tris(fix):
    T=[]
    for f,x,y in P:
        g=[g for g in load(src(R.get(f,f) if fix else f))[1] if g[0].startswith('Colmesh')]
        for n,A,t,_ in g:
            v=A[0].reshape(-1,3)+[x,y,0]
            for m,q in t:T.append(v[q.reshape(-1,3)[:,0].reshape(-1,3)])
    T=np.concatenate(T);n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);return T[np.abs(n[:,2])>.5*np.linalg.norm(n,axis=1)]
from common import chains,at,lp,length
rng=np.random.default_rng(1);ids=np.load(f'{H}/work/r{N}/near.npy') if os.path.exists(f'{H}/work/r{N}/near.npy') else None
L=[];c0=json.load(open(H+'/regions.json'))[N-1]
for ci,(a,b) in((0,c0['nb']),(1,c0['sb'])):
    c=chains[ci];s=np.arange(a+5,b-5,1.)
    for lane in(-1,1):L.append((ci,lane,s,at(c,s,(lp(c,'R',s)-lp(c,'L',s))/2+lane*1.75+.9*rng.choice([-1,1],len(s))*.9)))
ln=[]
for c in chains[2:]:
    if c['k']=='L' and c['cls'] and c['x'].min()<30000 and abs(c['x']).min()<30000:s=np.arange(0,length(c),2.);ln.append(at(c,s,rng.uniform(-1.7,1.7,len(s))))
RP=np.concatenate(ln) if ln else np.zeros((0,3))
for fix in(0,1):
    T=tris(fix);t=shapely.STRtree(shapely.polygons(T[:,:,:2]));n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
    def top(X):
        i,j=t.query(shapely.points(X[:,:2]),predicate='within');z=T[j,0,2]-(n[j,0]*(X[i,0]-T[j,0,0])+n[j,1]*(X[i,1]-T[j,0,1]))/n[j,2];w=np.abs(z-X[i,2])<1.5;i,z=i[w],z[w]
        o=np.lexsort((-z,i));i,z=i[o],z[o];f=np.r_[True,i[1:]!=i[:-1]];Z=np.full(len(X),np.nan);Z[i[f]]=z[f];g=np.where(~f)[0];dd=z[g-1]-z[g];return Z,len(np.unique(i[g][(dd>.003)&(dd<.35)]))
    under=0;hole=0;st=[]
    for ci,lane,s,X in L:
        Z,u=top(X);under+=u;hole+=int(np.isnan(Z).sum());e=Z-X[:,2];d=np.abs(np.diff(e));st+=list(d[d>.02])
    Z,u=top(RP);w=np.abs(Z-RP[:,2])<1.5
    print(N,'after' if fix else 'before','| lanes: second surface below',under,'holes',hole,'steps over 2 cm',len(st),'largest',round(max(st,default=0),3),'| ramps: points',len(RP),'on solid',int(w.sum()),'second surface',u)
