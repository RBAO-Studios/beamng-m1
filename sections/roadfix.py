"""Roads that lie on top of each other, for the unbroken map: the solid road keeps only the top surface, so no hidden edge can catch a tyre;
the small paved wedges at ramps (streaky texture, sometimes above the lanes) are cut to the gap between the roads.
Writes changed shapes as levels/m1_unbroken/art/shapes/rN/fix_*.dae and out_u/roadfix_N.json {old file: new file}. Usage: roadfix.py OUT_U SECTION"""
import sys,os,re,json,time,numpy as np,shapely
from geo import load
from dae import write
B,N=sys.argv[1],int(sys.argv[2]);t0=time.time();H=os.path.dirname(os.path.abspath(__file__))
I=json.load(open(B+'/levels/m1_unbroken/index.json'));OLD={}
for j in(N,):
    f=f'{B}/roadfix_{N}.json'
    if os.path.exists(f):OLD={v:k for k,v in json.load(open(f)).items()}
src=lambda f:(B if f.startswith('/levels/m1_unbroken/') else H+'/out')+f
files=sorted({(OLD.get(p['f'],p['f']),p['x'],p['y']) for p in I['pieces'] if p['s']==N and p['k']=='road'});shapes=[];TR=[];own=[];mat=[];gore=[]
def part(g):
    n,A,T,_=g;v=np.c_[A[0].reshape(-1,3),A[1].reshape(-1,3),A[2].reshape(-1,2)];t=[q.reshape(-1,3)[:,0].reshape(-1,3) for _,q in T];return n,v,np.concatenate(t),np.concatenate([[m]*len(q) for (m,_),q in zip(T,t)])
def isgore(v,t,m,c):               # its texture place was made from the map position, wrapped at every corner
    w=(v[:,:2]+c);u=np.c_[w[:,0]%7/7,w[:,1]%14/14];d=np.abs(u-v[:,6:]);d=np.minimum(d,np.abs(1-d));return (m=='m1_asphalt')&(d[t]<.0015).all((1,2))
for f,x,y in files:
    P=[part(g) for g in load(src(f))[1]];shapes.append([f,np.array([x,y]),P])
    for n,v,t,m in P:
        if n.startswith('Colmesh'):
            w=v[:,:3].copy();w[:,:2]+=[x,y];k=len(shapes)-1;TR.append(w[t]);own+=[(k,i) for i in range(len(t))];mat.append(m);gore.append(isgore(v,t,m,[x,y]))
TR=np.concatenate(TR);own=np.array(own);mat=np.concatenate(mat);gore=np.concatenate(gore)
n=np.cross(TR[:,1]-TR[:,0],TR[:,2]-TR[:,0]);w=gore&(n[:,2]<0);TR[w]=TR[w][:,::-1];n[w]*=-1;twisted=int(w.sum());l=np.linalg.norm(n,axis=1);l[l==0]=1;nz=n[:,2]/l;up=nz>.85
pl=np.zeros((len(TR),3));q=np.where(up)[0];pl[q,0]=-n[q,0]/n[q,2];pl[q,1]=-n[q,1]/n[q,2];pl[q,2]=TR[q,0,2]-pl[q,0]*TR[q,0,0]-pl[q,1]*TR[q,0,1]
Z=lambda i,xy:pl[i,0]*xy[:,0]+pl[i,1]*xy[:,1]+pl[i,2]
poly=np.empty(len(TR),object);poly[q]=shapely.polygons(TR[q][:,:,:2]);tree=shapely.STRtree(poly[q])
a,b=tree.query(poly[q],predicate='intersects');w=a!=b;a,b=q[a[w]],q[b[w]]
ar=np.concatenate([shapely.area(shapely.intersection(poly[a[i:i+200000]],poly[b[i:i+200000]])) for i in range(0,len(a),200000)]) if len(a) else np.zeros(0)
w=ar>.004;a,b=a[w],b[w];hard=np.isin(mat,['m1_asphalt','m1_concrete','m1_line'])
def half(c,A,keep):                 # part of a polygon where A[0]x+A[1]y+A[2]>=0
    d=c@A[:2]+A[2];o=[]
    for i in range(len(c)):
        j=(i+1)%len(c)
        if d[i]>=0:o.append(c[i])
        if (d[i]>=0)!=(d[j]>=0):o.append(c[i]+(c[j]-c[i])*d[i]/(d[i]-d[j]))
    return o
cov={}
for L,U in zip(a,b):
    if gore[U] and not gore[L]:continue
    p=shapely.intersection(poly[L],poly[U])
    if p.geom_type!='Polygon':continue
    c=shapely.get_coordinates(p)[:-1];d=Z(U,c)-Z(L,c)
    if gore[L] and not gore[U]:
        if hard[U] and np.abs(d).max()<.7:cov.setdefault(L,[]).append((p,U))
        continue
    if d.max()>.4 or d.max()<-.0005:continue
    if np.abs(d).max()<.0015:
        if U<L:cov.setdefault(L,[]).append((p,U))
        continue
    if d.min()<-.0005:
        o=half(c,pl[U]-pl[L],1)
        if len(o)<3:continue
        p=shapely.polygons(np.array(o))
        if not p.is_valid or p.area<.002:continue
    cov.setdefault(L,[]).append((p,U))
new={};gone=area=0.
for L,C in cov.items():
    g=shapely.union_all([shapely.buffer(p,.004,join_style='mitre') for p,_ in C]);r=shapely.difference(poly[L],g);tri=[]
    for p in shapely.get_parts(r):
        if p.geom_type!='Polygon' or p.area<.01 or shapely.buffer(p,-.02).is_empty:continue
        p=shapely.simplify(p,.003);t3=shapely.get_parts(shapely.constrained_delaunay_triangles(p))
        for s in t3:
            c=shapely.get_coordinates(s)[:3];c=c if (c[1,0]-c[0,0])*(c[2,1]-c[0,1])-(c[1,1]-c[0,1])*(c[2,0]-c[0,0])>0 else c[::-1];z=Z(L,c)
            for i in range(3):      # along the cut the remaining piece meets the surface that covers it
                best=None
                for pc,U in C:
                    if shapely.distance(pc,shapely.points(c[i]))<.012:
                        dz=Z(U,c[i:i+1])[0]-z[i]
                        if abs(dz)<(.6 if gore[L] else .032) and (best is None or dz>best):best=dz
                if best is not None:z[i]+=best
            tri.append(np.c_[c,z])
    new[L]=tri;area+=poly[L].area-sum(shapely.area(shapely.polygons(x[:,:2])) for x in tri)
# skirts of verges hidden under a road surface
side=np.where(~up)[0];drop=set()
if len(side):
    cc=TR[side].mean(1);i,j=tree.query(shapely.points(cc[:,:2]),predicate='within');j=q[j]
    for s,u in zip(side[i],j):
        if not hard[u] or gore[u]:continue
        d=Z(u,TR[s][:,:2])-TR[s][:,2]
        if (d>.012).all() and d.min()<.3 and d.max()<2.2 and all(shapely.distance(poly[u],shapely.points(x))<.6 for x in TR[s][:,:2]):drop.add(s)
# write
by={}
for L in set(new)|drop|set(np.where(gore)[0]):by.setdefault(own[L,0],[]).append(L)
res={};D=f'{B}/levels/m1_unbroken/art/shapes/r{N}';[os.remove(D+'/'+f) for f in os.listdir(D) if f.startswith('fix_')]
def uv(x,m):t=np.array([7.,14.] if m=='m1_asphalt' else [4.,4.]);o=np.floor(x[0,:2]/t)*t;return (x[:,:2]-o)/t
def verts(tri,m,c):
    nn=np.cross(tri[1]-tri[0],tri[2]-tri[0]);nn/=np.linalg.norm(nn)+1e-9;return np.c_[tri-[c[0],c[1],0],np.tile(nn,(3,1)),uv(tri,m)]
idx={tuple(o):i for i,o in enumerate(own)}
for k,Ls in by.items():
    f,c,P=shapes[k];out=[];gi=[L for L in Ls if gore[L]];ge=[x for L in gi for x in new.get(L,[TR[L]])]
    for n_,v,t,m in P:
        if n_.startswith('Colmesh'):
            keep=np.ones(len(t),bool)
            add=[]
            for L in Ls:keep[own[L,1]]=False;add+=[] if L in drop else [(x,mat[L]) for x in new.get(L,[TR[L]])]
        else:g=isgore(v,t,m,c);keep=~g;add=[(x,'m1_asphalt') for x in ge]
        t,m=t[keep],list(m[keep])
        for x,mm in add:t=np.r_[t,[[len(v),len(v)+1,len(v)+2]]];v=np.r_[v,verts(x,mm,c)];m.append(mm)
        u,inv=np.unique(t,return_inverse=True);out.append((n_,(v[u],inv.reshape(-1,3),np.array(m))))
    nf=f'/levels/m1_unbroken/art/shapes/r{N}/fix_'+os.path.basename(f)[5:];write(B+nf,out);res[f]=nf
json.dump(res,open(f'{B}/roadfix_{N}.json','w'));np.save(f'/tmp/fix_{N}.npy',np.array([0]))
print(N,'shapes',len(files),'changed',len(res),'triangles',len(TR),'cut',len(new),'wedges',int(gore.sum()),'twisted',twisted,'other roads facing down',int(((nz<-.85)&hard).sum()),'skirts',len(drop),'m2 taken out',round(area),'s',round(time.time()-t0))
