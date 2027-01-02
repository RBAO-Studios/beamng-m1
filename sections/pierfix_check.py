"""Checks pierfix.py: every drawn crosshead has its solid one, and how far blocks (before) and columns (now) stand from the driving lanes.
Usage: pierfix_check.py OUT_U SECTION [folder with the built levels]"""
import sys,json,os,numpy as np,shapely
from geo import load
from pierfix import part,blocks,lanes,room,foot,cols
B,N=sys.argv[1],int(sys.argv[2]);H=sys.argv[3];I=json.load(open(B+'/levels/m1_unbroken/index.json'));R=json.load(open(f'{B}/pierfix_{N}.json'));LN=lanes(B,N)
def heads(v,t,m):
    P=v[t][:,:,:3];q=P[(m=='m1_concrete')&(np.ptp(P[:,:,2],axis=1)<.002)];out=set()
    for a,b,c in q:
        for e in(a-b,b-c,c-a):
            if abs(np.hypot(*e[:2])-1.6)<.004:out.add(tuple(np.round([*((np.minimum(np.minimum(a,b),c)+np.maximum(np.maximum(a,b),c))/2)[:2],a[2]],1)));break
    return out
bad=moved=0
for o,n in R.items():
    P={q[0]:q for q in map(part,load(B+n)[1])};O={q[0]:q for q in map(part,load((H if os.path.exists(H+o) else B)+o)[1])}
    d=[heads(*q[1:]) for k,q in P.items() if not k.startswith('Colmesh')];s=heads(*P['Colmesh-1'][1:])
    dd=set().union(*d);bad+=len({x for x in dd if not any(np.hypot(x[0]-y[0],x[1]-y[1])<.2 and abs(x[2]-y[2])<.2 for y in s)})
    for k in O:
        if not k.startswith('Colmesh'):assert len(O[k][1])==len(P[k][1]) and np.abs(O[k][1]-P[k][1]).max()<.51 and (O[k][2]==P[k][2]).all() and (O[k][3]==P[k][3]).all(),(n,k);moved+=int((np.abs(O[k][1]-P[k][1]).max(1)>.01).sum())
    assert not blocks(*P['Colmesh-1'][1:])
    a,b=O['Colmesh-1'],P['Colmesh-1'];S=lambda g:set(map(tuple,np.round(g[1][g[2]][:,:,:3].reshape(len(g[2]),9),2).tolist()));assert len(S(a)-S(b))<=10*len(blocks(*a[1:])),'something else was taken out'
out=[]
for x,y,ux,uy,w,z0,z1,hu in json.load(open(f'{B}/piers_{N}.json')):
    c,u=np.array([x,y]),np.array([ux,uy]);a=room(LN,foot(c,u,w*.8,.7),c,z0,z1);b=min(room(LN,foot(c+u*w*q,u,h,.6),c,z0,z1) for q,h in zip(cols(w)[0],hu))
    if a[0]<12:out.append((round(a[0],2),round(b[0],2),a[1],round(x),round(y),round(w,1)))
best={}
for o in out:
    if o[3:5] not in best or o[0]<best[o[3:5]][0]:best[o[3:5]]=o
v=list(best.values());print(N,'crossheads without solid',bad,'| drawn corners moved',moved,'| piers beside the lanes',len(v),'| block in a lane before',sum(o[0]<0 for o in v),'now',sum(o[1]<0 for o in v),'| within 0.5 m before',sum(o[0]<.5 for o in v),'now',sum(o[1]<.5 for o in v))
json.dump(sorted(v,key=lambda o:o[1]),open(f'{B}/pierclear_{N}.json','w'))
