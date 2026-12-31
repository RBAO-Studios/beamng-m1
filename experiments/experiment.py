"""Different versions of the same solid strip, to time collision rebuilds in the game. Usage: experiment.py MODDIR OUTDIR"""
import sys,os,json,numpy as np
from verify import dae
from dae import write
B,OUT=sys.argv[1:3];SH=B+'/levels/m1_hawkesbury_test/art/shapes/m1v2/';os.makedirs(OUT,exist_ok=True)
T=sorted(((len(dae(open(SH+f,'rb').read())['Colmesh-1'][1]),f[:-4]) for f in os.listdir(SH) if f.startswith('side_')),reverse=True);print(T[:8],'small',T[-6:])
D={p['name']:p for p in json.load(open(B+'/levels/m1_hawkesbury_test/m1_test.json'))['pieces']};name=T[0][1];pos=D[name]['pos'];P,F,M,_=dae(open(SH+name+'.dae','rb').read())['Colmesh-1']
def pack(P,F,M,flat=False):
    fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);fn/=np.linalg.norm(fn,axis=1)[:,None]
    if flat:V=np.c_[P[F].reshape(-1,3),np.repeat(fn,3,0),np.zeros((3*len(F),2))];return V,np.arange(3*len(F)).reshape(-1,3),M
    u,i=np.unique(F,return_inverse=True);n=np.zeros((len(P),3))
    for q in range(3):np.add.at(n,F[:,q],fn)
    n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None];return np.c_[P[u],n[u],np.zeros((len(u),2))],i.reshape(-1,3),M
sets={}
def out(s,k,d):
    p=d[0][:3].copy();p[:,:2]=p[0,:2]+np.array([[0,0],[.1,0],[0,.1]]);p[:,2]=p[0,2]-3
    n=f'x_{s}_{k}';write(f'{OUT}/{n}.dae',[('side_a2',(p,np.array([[0,1,2]]),np.array(['m1_rock']))),('Colmesh-1',d)]);sets.setdefault(s,[]).append(dict(name=n,pos=pos,triangles=len(d[1])))
def split(s,size,P,F,M,flat=False):
    c=np.floor(P[F].mean(1)[:,:2]/size).astype(int)
    for k,q in enumerate(np.unique(c,axis=0)):w=(c==q).all(1);out(s,k,pack(P,F[w],M[w],flat))
out('same',0,pack(P,F,M));out('unjoined',0,pack(P,F,M,True));one=np.full(len(M),'m1_ground_1');out('one_material',0,pack(P,F,one))
split('tiles128',128,P,F,M);split('tiles64',64,P,F,M);split('tiles64_unjoined',64,P,F,M,True)
import trimesh
m=trimesh.Trimesh(P,F,process=True);import fast_simplification as fs
v,f=fs.simplify(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.int32),.75);v=v.astype(float);f=np.asarray(f,int);a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);f=f[a>1e-4];g=np.full(len(f),'m1_ground_1')
d=trimesh.proximity.closest_point(trimesh.Trimesh(v,f,process=False),m.vertices)[1];print('simplified',len(f),'height error pct 50/95/max',np.percentile(d,[50,95,100]).round(2))
out('simple',0,pack(v,f,g));split('simple128',128,v,f,g)
json.dump(dict(replaces=name,sets=sets),open(f'{OUT}/sets.json','w'),indent=1)
for s,q in sets.items():print(s,len(q),'pieces, largest',max(x['triangles'] for x in q),'total',sum(x['triangles'] for x in q))
