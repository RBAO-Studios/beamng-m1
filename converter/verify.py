"""Reads the finished files back, independently of the builder, and drives over them."""
import sys,json,re,xml.etree.ElementTree as ET,numpy as np,os,zipfile,trimesh
from concurrent.futures import ProcessPoolExecutor
Z=zipfile.ZipFile(sys.argv[1]) if sys.argv[1].endswith('.zip') else None
names=Z.namelist() if Z else [os.path.relpath(os.path.join(d,f),sys.argv[1]) for d,_,fs in os.walk(sys.argv[1]) for f in fs]
rd=lambda n:Z.read(n) if Z else open(os.path.join(sys.argv[1],n),'rb').read()
NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
def dae(raw):
    r=ET.fromstring(raw);out={}
    for g in r.iterfind('.//c:geometry',NS):
        a={s.get('id'):np.array(s.find('c:float_array',NS).text.split(),float).reshape(-1,int(s.find('.//c:accessor',NS).get('stride'))) for s in g.iterfind('.//c:source',NS)}
        P=a[g.get('id')+'-p'];N=a[g.get('id')+'-n'];F=[];MT=[]
        for t in g.iterfind('.//c:triangles',NS):
            q=np.array(t.find('c:p',NS).text.split(),int).reshape(-1,3,3)[:,:,0];assert len(q)==int(t.get('count')) and q.max()<len(P);F.append(q);MT+=[t.get('material')]*len(q)
        F=np.concatenate(F);fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);assert np.isfinite(P).all()
        out[g.get('name')]=(P,F,np.array(MT),float(((fn*N[F[:,0]]).sum(1)<0).mean()))
    par=[n.get('id') for n in r.iterfind('.//c:node',NS)];assert par[:2]==['base00','start01'];return out
if __name__=='__main__':
    err=[];rows=[]
    for n in names:
        if n.endswith('items.level.json'):
            for l in rd(n).decode().splitlines():rows.append(json.loads(l))
    ids=[r['persistentId'] for r in rows];nm=[r['name'] for r in rows];assert len(set(ids))==len(ids) and len(set(nm))==len(nm);grp={r['name'] for r in rows if r['class']=='SimGroup'}
    err+=[r['name'] for r in rows if r['name']!='MissionGroup' and r['__parent'] not in grp];S=[r for r in rows if r['class']=='TSStatic']
    mats=json.loads(rd([n for n in names if n.endswith('.materials.json')][0]))
    for m in mats.values():
        for k,v in m['Stages'][0].items():
            if k.endswith('Map') and v[1:] not in names and v[1:-4]+'.dds' not in names:err.append(v)
    info=json.loads(rd([n for n in names if n.endswith('info.json')][0]));err+=[s['objectname'] for s in info['spawnPoints'] if s['objectname'] not in nm]
    err+=[r['shapeName'] for r in S if r['shapeName'][1:] not in names]
    with ProcessPoolExecutor(4) as ex:D=list(ex.map(dae,[rd(r['shapeName'][1:]) for r in S],chunksize=8))
    solid=[];vis=0;flipped=[]
    for r,d in zip(S,D):
        for k,(P,F,MT,bad) in d.items():
            err+=[f"{r['name']}: material {m}" for m in set(MT) if m not in mats]
            if bad>.01:flipped.append((r['name'],k,round(bad,3)))
        use=list(d)[0] if r['collisionType']=='Visible Mesh Final' else 'Colmesh-1' if r['collisionType']=='Collision Mesh' else None
        if use:P,F,MT,_=d[use];solid.append((P+r['position'],F,MT,r['name']))
    print('problems:',err or 'none');print('objects',len(S),'normals against winding:',flipped or 'none')
    off=np.cumsum([0]+[len(p) for p,_,_,_ in solid]);m=trimesh.Trimesh(np.concatenate([p for p,_,_,_ in solid]),np.concatenate([f+o for (_,f,_,_),o in zip(solid,off)]),process=False);mt=np.concatenate([x for _,_,x,_ in solid]);print('solid triangles',len(m.faces))
    from trimesh.ray.ray_pyembree import RayMeshIntersector;I=RayMeshIntersector(m)
    sys.path.insert(0,'/root/work');from common import chains,at,lp,S0,S1;from terrain import SB0,SB1
    for nme,ci,a,b in(('northbound',0,S0+8,S1-8),('southbound',1,SB0+8,SB1-8)):
        c=chains[ci];s=np.arange(a,b,.5)
        for lane in(-3.5,0,3.5) if ci==0 else(-3.5,0,3.5):
            la=np.clip(lane,-lp(c,'L',s)+.4,lp(c,'R',s)-.4);q=at(c,s,la);t=I.intersects_first(q+[0,0,2],np.tile([0,0,-1.],(len(q),1)));pl=m.triangles[np.maximum(t,0)][:,0];n=m.face_normals[np.maximum(t,0)];h=pl[:,2]-((q[:,:2]-pl[:,:2])*n[:,:2]).sum(1)/n[:,2]
            e=h-q[:,2];step=np.abs(np.diff(h)-np.diff(q[:,2]));v=110/3.6;k=int(3/.5);ac=(h[2*k:]-2*h[k:-k]+h[:-2*k])/(9)*v*v
            w=np.abs(e)>.03
            if w.any():print('   off by >30 mm at s',s[w].min(),s[w].max(),int(w.sum()),set(mt[t[w]].tolist()),np.round(e[w][:4],2),{solid[np.searchsorted(np.cumsum([len(f) for _,f,_,_ in solid]),x,side='right')][3] for x in t[w]})
            zd=q[:,2];ad=(zd[2*k:]-2*zd[k:-k]+zd[:-2*k])/9*v*v;w=np.argsort(-np.abs(ac))[:1]
            print(f'   source data alone gives {np.abs(ad).max()/9.81:.2f} g; peak at s {s[w[0]+k]:.0f}')
            print(f'{nme} lane {lane:+}: {len(s)} points, holes {(t<0).sum()}, facing down {(n[t>=0,2]<=0).sum()}, worst height error {np.abs(e).max()*1000:.1f} mm, worst step {step.max()*1000:.1f} mm, vertical push at 110 km/h {np.abs(ac).max()/9.81:.2f} g, surfaces {sorted(set(mt[t].tolist()))}')
    # barriers must be solid from the road side
    bi=json.load(open('/root/work/data/index.json'))['bars'];hit=tot=0
    for ci,ty,side,o,a,b in bi:
        A,B=((S0,S1) if ci==0 else (SB0,SB1) if ci==1 else (0,-1));a,b=max(a,A)+3,min(b,B)-3
        if b<=a:continue
        c=chains[ci];s=np.arange(a,b,7.);q=at(c,s,0*s);n=np.c_[lp(c,'nx',s),lp(c,'ny',s),lp(c,'cf',s)]*side;n/=np.linalg.norm(n,axis=1)[:,None];edge=(lp(c,'L',s)+lp(c,'sl',s)) if side<0 else lp(c,'R',s)+lp(c,'sr',s)
        org=q+n*(edge-1.5)[:,None]+[0,0,.5];t=I.intersects_first(org,n);fc=(m.face_normals[np.maximum(t,0)]*n).sum(1)<0;lo=m.triangles[np.maximum(t,0)][:,0];near=np.abs(((lo-org)*m.face_normals[np.maximum(t,0)]).sum(1))<4.5;ok=(t>=0)&fc&near;[print('   miss',ci,ty,side,round(x),mt[tt] if tt>=0 else None,round(float(ff),2)) for x,tt,ff in zip(s[~ok],t[~ok],(m.face_normals[np.maximum(t,0)]*n).sum(1)[~ok])];hit+=ok.sum();tot+=len(s)
    print(f'barrier rays stopped: {hit} of {tot}')
