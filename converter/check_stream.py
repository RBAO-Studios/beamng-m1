"""Piece loading: with only roads, barriers and the side strips solid, is there ground beside the road, and is it the same ground?"""
import sys,json,numpy as np,trimesh
from verify import dae
from common import *
from terrain import SB0,SB1
B=sys.argv[1];D=json.load(open(f'{B}/levels/m1_hawkesbury_test/m1_test.json'))
def solid(groups):
    V=[];F=[];n=0;big=0
    for p in D['pieces']:
        if p['group'] not in groups or p['coll']=='None':continue
        d=dae(open(B+p['shape'],'rb').read());k='Colmesh-1' if p['coll']=='Collision Mesh' else list(d)[0];P,f,_,bad=d[k];assert bad<.01,(p['name'],bad);V.append(P+p['pos']);F.append(f+n);n+=len(P)
    return trimesh.Trimesh(np.concatenate(V),np.concatenate(F),process=False)
from trimesh.ray.ray_pyembree import RayMeshIntersector as R
A=solid({'M1_road','M1_barriers','M1_side'});G=solid({'M1_road','M1_barriers','M1_ground'});print('solid triangles while loading in pieces',len(A.faces),'of',len(G.faces))
I,J=R(A),R(G)
for nme,ci,a,b in(('NB',0,S0+8,S1-8),('SB',1,SB0+8,SB1-8)):
    c=chains[ci];s=np.arange(a,b,5.)
    for l in(-400,-150,-35,-15,0,15,35,150,400):
        q=at(c,s,l);q[:,2]+=150;dn=np.tile([0,0,-1.],(len(q),1));h=[]
        for M,X in((A,I),(G,J)):
            t=X.intersects_first(q,dn);T=M.triangles[np.maximum(t,0)];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);z=T[:,0,2]-((q[:,:2]-T[:,0,:2])*n[:,:2]).sum(1)/n[:,2];h.append(np.where(t<0,np.nan,z))
        e=np.abs(h[0]-h[1]);print(nme,l,'m aside: holes',int(np.isnan(h[0]).sum()),'full ground holes',int(np.isnan(h[1]).sum()),'worst difference',round(float(np.nanmax(e)),3))
