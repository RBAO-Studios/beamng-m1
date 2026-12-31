"""Reads the finished files of a region back, independently of the builder, and checks them. Usage: verify.py ROOT"""
import sys;sys.argv=[sys.argv[0]]+sys.argv[1:]
import json,re,os,numpy as np,trimesh
from concurrent.futures import ProcessPoolExecutor
from common import *
ROOT=sys.argv[1];B=f'{ROOT}/levels/{LV}'
def dae(p):                              # fast reader: only what this builder writes
    t=open(p).read();out={}
    for g in re.findall(r'<geometry id="g\d+" name="([^"]+)"><mesh>(.*?)</mesh>',t,re.S):
        P,N=(np.array(re.search(r'<float_array id="g\d+-%s-a" count="\d+">([^<]*)<'%k,g[1]).group(1).split(),float).reshape(-1,3) for k in 'pn');F=[];M=[]
        for m,n,q in re.findall(r'<triangles material="([^"]+)" count="(\d+)">.*?<p>([^<]*)</p>',g[1]):
            f=np.fromstring(q,int,sep=' ').reshape(-1,3,3)[:,:,0];assert len(f)==int(n) and f.max()<len(P);F.append(f);M+=[m]*len(f)
        F=np.concatenate(F);assert np.isfinite(P).all();fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);out[g[0]]=(P,F,np.array(M),float(((fn*N[F[:,0]]).sum(1)<0).mean()))
    return out
if __name__=='__main__':
    err=[];rows=[]
    for d,_,fs in os.walk(B+'/main'):
        for f in fs:rows+=[json.loads(l) for l in open(d+'/'+f)]
    ids=[r['persistentId'] for r in rows];nm=[r['name'] for r in rows];assert len(set(ids))==len(ids) and len(set(nm))==len(nm)
    S=[r for r in rows if r['class']=='TSStatic'];mats=json.load(open(B+'/art/m1.materials.json'));ex=lambda p:any(os.path.exists(q) for q in(p,p[:-4]+'.dds'))
    for m in mats.values():
        for k,v in m['Stages'][0].items():
            if k.endswith('Map'):
                p=ROOT+v if v.startswith('/levels') else v.replace('/art/m1/textures','shared').replace('/art/m1/signs','signs/tex')
                if not ex(p):err.append(v)
    with ProcessPoolExecutor(4) as pool:D=list(pool.map(dae,[ROOT+r['shapeName'] for r in S],chunksize=16))
    solid=[];fl=[]
    for r,d in zip(S,D):
        for k,(P,F,MT,bad) in d.items():
            err+=[f"{r['name']}: material {m}" for m in set(MT) if m not in mats]
            if bad>.01:fl.append((r['name'],k,round(bad,3)))
        use=list(d)[0] if r['collisionType']=='Visible Mesh Final' else 'Colmesh-1' if r['collisionType']=='Collision Mesh' else None
        if use:P,F,MT,_=d[use];solid.append((P+r['position'],F,MT))
    print('problems:',err[:20] or 'none','| objects',len(S),'| against winding',fl[:8] or 'none')
    off=np.cumsum([0]+[len(p) for p,_,_ in solid]);V=np.concatenate([p for p,_,_ in solid]);m=trimesh.Trimesh(V,np.concatenate([f+o for (_,f,_),o in zip(solid,off)]),process=False);mt=np.concatenate([x for _,_,x in solid]);print('solid triangles',len(m.faces))
    from trimesh.ray.ray_pyembree import RayMeshIntersector;I_=RayMeshIntersector(m)
    for nme,ci,a,b in(('northbound',0,S0+8,S1-8),('southbound',1,SB0+8,SB1-8)):
        c=chains[ci];s=np.arange(a,b,1.)
        for lane in(-3.5,0,3.5):
            la=np.clip(lane,-lp(c,'L',s)+.4,lp(c,'R',s)-.4);q=at(c,s,la);t=I_.intersects_first(q+[0,0,2],np.tile([0,0,-1.],(len(q),1)));pl=m.triangles[np.maximum(t,0)][:,0];n=m.face_normals[np.maximum(t,0)];h=pl[:,2]-((q[:,:2]-pl[:,:2])*n[:,:2]).sum(1)/n[:,2];e=h-q[:,2];st=np.abs(np.diff(h)-np.diff(q[:,2]))
            w=np.where((np.abs(e)>.04)&(t>=0))[0]
            if len(w):
                g=np.split(w,np.where(np.diff(w)>8)[0]+1);print('   off by >40 mm:',[(round(float(s[x[0]])),round(float(s[x[-1]])),round(float(e[x[np.abs(e[x]).argmax()]]),2),mt[t[x[0]]]) for x in g][:12])
            print(f'{nme} lane {lane:+}: {len(s)} points, holes {(t<0).sum()}, worst height error {np.abs(e).max()*1000:.1f} mm, worst step {st.max()*1000:.1f} mm')
        # nothing in the way: rays along each lane at bumper height
        for lane in(-1.75,1.75):
            s=np.arange(a,b-30,15.);p=at(c,s,np.clip(lane,-lp(c,'L',s)+1,lp(c,'R',s)-1),.8);q=at(c,s+15,np.clip(lane,-lp(c,'L',s+15)+1,lp(c,'R',s+15)-1),.8);d=q-p;L=np.linalg.norm(d,axis=1);loc,ir,it=I_.intersects_location(p,d/L[:,None],multiple_hits=False);k=np.linalg.norm(loc-p[ir],axis=1)<L[ir]
            print(f'   lane {lane}: things in the way',int(k.sum()),[(round(float(s[i])),mt[t]) for i,t in zip(ir[k],it[k])][:10])
