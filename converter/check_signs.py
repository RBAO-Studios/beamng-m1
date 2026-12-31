"""Can a driver see every motorway sign, is it facing them, and is it clear of the lanes?"""
import sys,json,numpy as np,trimesh
from verify import dae
from common import *
from terrain import SB0,SB1
from trimesh.ray.ray_pyembree import RayMeshIntersector as RI_
B=sys.argv[1];D=json.load(open(f'{B}/levels/m1_hawkesbury_test/m1_test.json'));V=[];F=[];own=[];n=0;names=[]
for p in D['pieces']:
    if p['group'] in('M1_side','M1_low'):continue
    d=dae(open(B+p['shape'],'rb').read());P,f,_,_=d[list(d)[0]];V.append(P+p['pos']);F.append(f+n);n+=len(P);own+=[p['name']]*len(f)
M=trimesh.Trimesh(np.concatenate(V),np.concatenate(F),process=False);I_=RI_(M);S=json.load(open('signs/placed.json'))
G=[]
for ci,a,b in((0,S0,S1),(1,SB0,SB1)):
    s=np.arange(a,b,2.);q=at(chains[ci],s,0*s);G.append((ci,s,q))
bad=0
for z in S:
    c=np.array(z['c']);d=np.array([*z['d'],0]);best=min(((np.hypot(*(q[:,:2]-c[:2]).T).min(),ci,s[np.hypot(*(q[:,:2]-c[:2]).T).argmin()]) for ci,s,q in G),key=lambda a:a[0])
    if best[0]>25:continue
    ci,s=best[1:];ch=chains[ci];q=at(ch,s,0.);la=(c[0]-q[0])*lp(ch,'nx',s)+(c[1]-q[1])*lp(ch,'ny',s);edge=la-z['w']/2-(lp(ch,'R',s)+lp(ch,'sr',s)) if la>0 else -la-z['w']/2-(lp(ch,'L',s)+lp(ch,'sl',s))
    r=[];rng=(30,60,100,150)
    for x in rng:
        if s-x<ch['st']:r.append('-');continue
        e=at(ch,s-x,0.)+[0,0,1.3];v=c+d*.05-e;l=np.linalg.norm(v);t=I_.intersects_first([e],[v/l])[0]
        if v@d>0:r.append('BACK');continue
        if t<0:r.append('clear');continue
        T=M.triangles[t];nn=np.cross(T[1]-T[0],T[2]-T[0]);hit=((T[0]-e)@nn)/((v/l)@nn);r.append('clear' if hit>l-.4 else own[t].split('_')[0]+f'@{hit:.0f}')
    flag=(r[0]!='clear' or r[1]!='clear' or (edge<.0));bad+=flag;print('!!' if flag else '  ',z['k'],'NB' if ci==0 else 'SB',round(float(s)),'side',round(float(la),1),'gap to seal',round(float(edge),2),'bottom',round(z['bot'],1),dict(zip(rng,r)))
print('to look at:',bad)
