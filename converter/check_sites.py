"""Rest areas: the paving must be on top of the ground everywhere, face up and be solid; no tree or post on it."""
import sys;sys.argv=['x','/root/work/mod']
sys.path.insert(0,'/root/work')
import json,trimesh,numpy as np
from verify import dae
import sites
R='/root/work/mod';P=json.load(open(R+'/levels/m1_hawkesbury_test/m1_test.json'))['pieces']
def mesh(groups,col):
    V=[];F=[];M=[];n=0
    for p in P:
        if p['group'] not in groups or np.hypot(p['pos'][0]-1320,p['pos'][1]-2720)>700:continue
        g=dae(open(R+p['shape'],'rb').read());k=[q for q in g if q.startswith('Colmesh')] if col else [q for q in g if not q.startswith('Colmesh')]
        if not k:continue
        v,f,m,_=g[k[0]];V.append(v+p['pos']);F.append(f+n);M+=list(m);n+=len(v)
    return trimesh.Trimesh(np.concatenate(V),np.concatenate(F),process=False),np.array(M)
A=sites.bay_points();Q=np.concatenate([A]+[sites.slab(w,1.2) for w in sites.WC]+[sites.path_points()]+[np.c_[t[6],np.full(len(t[6]),t[3])] for t in sites.TB]);nA=len(A)
A=A[(np.arange(len(A))%8>0)&(np.arange(len(A))%8<7)]
g,_=mesh(('M1_ground',),False)
def top(m,q):
    o=q+[0,0,1.2];l,r,t=m.ray.intersects_location(o,np.tile([0,0,-1.],(len(o),1)),multiple_hits=False);h=np.full(len(q),np.nan);k=np.full(len(q),-1);h[r]=l[:,2];k[r]=t;return h,k
h,_=top(g,Q);d=Q[:,2]-h;print('ground pokes through the paving at',int((d<.02).sum()),'of',len(Q),'points; paving above the ground by',np.nanpercentile(d,[1,50,99]).round(2))
for nm,q in(('bays',Q[:nA]),('floors and paths',Q[nA:])):
    e=d[:nA] if nm=='bays' else d[nA:];print('  ',nm,int((e<.02).sum()),q[e<.02][:5].round(1).tolist())
for col in(False,True):
    m,mt=mesh(('M1_road',),col);h,k=top(m,A);print('solid' if col else 'seen','bay surface: holes',int(np.isnan(h).sum()),'worst height error',np.nanmax(np.abs(h-A[:,2])).round(3),'facing down',int((m.face_normals[k[k>=0],2]<=0).sum()))
T=json.load(open('/root/work/trees.json'));from scipy.spatial import cKDTree
d,_=cKDTree(sites.PAVED[:,:2]).query([[t[1],t[2]] for t in T]);b=np.array([t[7] for t in T],bool);print('nearest tree',d[~b].min().round(1),'nearest bush',d[b].min().round(1))
