"""Sign posts that show through the front of the sign: the square posts all stood north-south, so on a sign at an angle a corner reached up to 15 mm through the face.
Here every post is turned about its own middle until it stands square to its sign, drawn and solid. Nothing else in the shape changes.
Writes changed shapes as levels/m1_unbroken/art/shapes/rN/sign_p_*.dae and OUT_U/signfix_N.json {old file: new file}.
Usage: signfix.py OUT_U SECTION [folder with the built levels, default out]   (check: signfix_check.py)"""
import sys,os,json,numpy as np
from geo import load
from dae import write
from pierfix import part
FRONT=lambda m:m.startswith('m1_sign_') and m!='m1_sign_back'
def faces(v,t,m):                          # sign faces: material, direction, middle line, half width, heights
    k=np.array([FRONT(x) for x in m]);out=[]
    if not k.any():return out
    T,N=t[k],m[k];key=[(a,*np.round(v[q[0],3:5],2)) for a,q in zip(N,T)]
    G={}
    for a,q in zip(key,T):G.setdefault(a,[]).append(q)
    for a,L in G.items():
        L=np.array(L);d=v[L[0][0],3:5];d=d/np.hypot(*d);R=np.array([-d[1],d[0]]);left=np.ones(len(L),bool);o=(v[L][:,:,:2]@d).mean(1);u=(v[L][:,:,:2]@R)
        order=np.argsort(u.min(1));groups=[]
        for i in order:                    # the same picture can stand on several signs: split by gaps
            for g in groups:
                if abs(g[0]-o[i])<.02 and u[i].min()<=g[2]+.01:g[2]=max(g[2],u[i].max());g[3].append(i);break
            else:groups.append([o[i],u[i].min(),u[i].max(),[i]])
        for o_,a0,a1,I in groups:z=v[L[I]][:,:,2];out.append((a[0],d,R,o_,a0,a1,z.min(),z.max()))
    return out
def boxes(v,t,m):                          # upright boxes: ten triangles in a row, four walls and a top
    out=[]
    i=0
    while i+10<=len(t):
        q=v[t[i:i+10]][:,:,:3]
        if m[i] in('m1_steel','m1_post') and m[i+9]==m[i] and np.ptp(q[8:,:,2])<.002 and abs(q[:8,:,2].max()-q[8,0,2])<.002:
            a,b,c=q[8][:,:2];e,f=b-a,c-b;l,s=np.hypot(*e),np.hypot(*f);M=(a+c)/2
            if min(l,s)>.02 and abs(e@f)<.02*l*s and np.hypot(*(q[:8,:,:2].reshape(-1,2)-M).T).max()<np.hypot(l,s)/2+.004:out.append((i,M,e/l,l/2,s/2,q[:,:,2].min(),q[8,0,2]));i+=10;continue
        i+=1
    return out
def front(M,e,a,b,F,z0,z1):                # how far a post's corners stand in front of a face (positive: through it)
    _,d,R,o,u0,u1,f0,f1=F;w=np.array([-e[1],e[0]]);C=np.array([M+e*a*i+w*b*j for i in(-1,1) for j in(-1,1)]);u=C@R
    if u.max()<u0 or u.min()>u1 or z1<f0+.05 or z0>f1-.05:return None
    return (C@d).max()-o
def fix(f,to):
    P=[part(g) for g in load(f)[1]];Fs=[x for q in P if not q[0].startswith('Colmesh') for x in faces(*q[1:])];n=0;old=[];new=[];out=[]
    for name,v,t,m in P:
        v=v.copy()
        for i,M,e,a,b,z0,z1 in boxes(v,t,m):
            best=None
            for F in Fs:
                x=front(M,e,a,b,F,z0,z1)
                if x is not None and abs(x)<.06 and abs(a-b)<.003 and a<.1 and (best is None or abs(x)<abs(best[0])):best=(x,F)
            if not best:continue
            d=best[1][1];c=[s*(q@d) for q in(e,np.array([-e[1],e[0]])) for s in(1,-1)];j=int(np.argmax(c));q=[e,-e,np.array([-e[1],e[0]]),np.array([e[1],-e[0]])][j];an=np.arctan2(d[1],d[0])-np.arctan2(q[1],q[0]);an=(an+np.pi)%(2*np.pi)-np.pi
            if abs(an)<.002:continue
            k=np.unique(t[i:i+10]);A=np.array([[np.cos(an),-np.sin(an)],[np.sin(an),np.cos(an)]]);v[k,:2]=(v[k,:2]-M)@A.T+M;v[k,3:5]=v[k,3:5]@A.T;n+=1
            if not name.startswith('Colmesh'):old.append(best[0]);new.append(front(M,A@e,a,b,best[1],z0,z1))
        out.append((name,(v,t,m)))
    if n:write(to,out)
    return old,new
if __name__=='__main__':
    B,N=sys.argv[1],int(sys.argv[2]);H=sys.argv[3] if len(sys.argv)>3 else os.path.dirname(os.path.abspath(__file__))+'/out';I=json.load(open(B+'/levels/m1_unbroken/index.json'));D=f'/levels/m1_unbroken/art/shapes/r{N}/';os.makedirs(B+D,exist_ok=True)
    was={}
    if os.path.exists(f'{B}/signfix_{N}.json'):was={v:k for k,v in json.load(open(f'{B}/signfix_{N}.json')).items()}
    res={};o=[];w=[]
    for p in I['pieces']:
        if p['s']!=N or p['k']!='sign':continue
        f=was.get(p['f'],p['f'])
        if f in res:continue
        a,b=fix(next(r+f for r in(B,H) if os.path.exists(r+f)),B+D+'sign_p_'+os.path.basename(f)[5:])
        if a:res[f]=D+'sign_p_'+os.path.basename(f)[5:];o+=a;w+=b
    json.dump(res,open(f'{B}/signfix_{N}.json','w'));o,w=np.array(o),np.array(w);print(N,'shapes changed',len(res),'posts turned',len(o),'| through the face before',int((o>0).sum()),'worst mm',round(o.max()*1000,1),'| now',int((w>0).sum()),'nearest mm',round(w.max()*1000,1))
