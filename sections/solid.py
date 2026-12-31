"""Solid ground for the unbroken road: the triangles of the ground pieces again, cut into small tiles that are never drawn.
Usage: solid.py OUT REGION joined|single [x y radius]   joined: one shape for each ground piece with many small Colmesh; single: one shape for each tile"""
import sys,re,json,os,glob,numpy as np
from dae import Mesh,write
OUT,j,how=sys.argv[1],int(sys.argv[2]),sys.argv[3];lim=[float(q) for q in sys.argv[4:7]]
SH=f'{OUT}/levels/m1_unbroken/art/shapes/r{j}';HERE=os.path.dirname(os.path.abspath(__file__));O=json.load(open(f'{HERE}/work/r{j}/build_ground_u.json'))['objs'];MAX=1500
def read(f):
    t=open(f).read();p=np.array(re.search(r'-p-a" count="\d+">([^<]*)',t).group(1).split(),float).reshape(-1,3);T=[np.array(q.split(),int).reshape(-1,3)[:,0].reshape(-1,3) for q in re.findall(r'<p>([^<]*)</p>',t)];return p,np.concatenate(T)
def tiles(p,t,size):
    c=p[t].mean(1)[:,:2];k=np.floor(c/size).astype(int);out=[]
    for u in np.unique(k,axis=0):
        q=t[(k==u).all(1)];out+=[q] if len(q)<=MAX or size<9 else tiles(p,q,size/2)
    return out
stub=Mesh();stub.quad([[-.1,-.1,-500],[.1,-.1,-500],[.1,.1,-500],[-.1,.1,-500]],'m1_concrete');stub=stub.done()  # the game wants something to draw: a coin far below the ground
def mesh(p,t):
    u,i=np.unique(t,return_inverse=True);return np.c_[p[u],np.zeros((len(u),2)),np.ones(len(u)),np.zeros((len(u),2))],i.reshape(-1,3),np.array(['m1_concrete']*len(t))
rows=[];n=big=0
for o in O:
    if o['group']!='M1_ground' or lim and np.hypot(o['pos'][0]-lim[0],o['pos'][1]-lim[1])>lim[2]:continue
    p,t=read(f"{SH}/{o['name']}.dae");T=tiles(p,t,128.);big=max(big,max(map(len,T)));n+=len(T);name=o['name'].replace('ground','solid' if how=='joined' else 'single')
    if how=='joined':write(f'{SH}/{name}.dae',[('stub_a2',stub)]+[(f'Colmesh-{i}',mesh(p,q)) for i,q in enumerate(T,1)]);rows.append(dict(name=name,pos=o['pos'],ground=o['name']))
    else:
        for i,q in enumerate(T,1):write(f'{SH}/{name}_{i}.dae',[('stub_a2',stub),('Colmesh-1',mesh(p,q))]);rows.append(dict(name=f'{name}_{i}',pos=o['pos'],ground=o['name']))
json.dump(rows,open(f'{SH}/../../../{how}_{j}.json','w'));print(j,how,len(rows),'shapes',n,'tiles, largest',big,'triangles')
