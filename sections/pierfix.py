"""Bridge piers on the unbroken map: the solid block under a bridge reached out to 4/5 of the deck's width, wider than the columns that are drawn,
so vehicles hit something they could not see. Here it gets the shape that is drawn: one or two columns and the crosshead.
Columns whose corner stands less than 0.3 m from a driving lane (traffic/N.json, see lanes.py) are made slimmer, drawn and solid.
Writes changed shapes as levels/m1_unbroken/art/shapes/rN/pier_*.dae and OUT_U/pierfix_N.json {old file: new file}.
Usage: pierfix.py OUT_U SECTION [folder with the built levels, default out]"""
import sys,os,json,numpy as np,shapely
from geo import load
from dae import write,Mesh
def part(g):
    n,A,T,_=g;v=np.c_[A[0].reshape(-1,3),A[1].reshape(-1,3),A[2].reshape(-1,2)];t=[q.reshape(-1,3)[:,0].reshape(-1,3) for _,q in T];return n,v,np.concatenate(t),np.concatenate([[m]*len(q) for (m,_),q in zip(T,t)])
def box(M,c,z0,z1,u,hu,hv,bottom=False):
    w=np.array([-u[1],u[0]]);p=[c+u*hu*a+w*hv*b for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    for k in range(4):a,b=p[k],p[(k+1)%4];M.quad([[*a,z0],[*b,z0],[*b,z1],[*a,z1]],'m1_concrete')
    M.quad([[*q,z1] for q in p],'m1_concrete')
    if bottom:M.quad([[*q,z0] for q in p[::-1]],'m1_concrete')
def blocks(v,t,m):                         # the old blocks: ten triangles in a row, four walls and a top, 1.4 m thick
    P=v[t][:,:,:3];out=[]
    for i in range(0,len(t)-9):
        if m[i]!='m1_concrete' or m[i+9]!='m1_concrete':continue
        top=P[i+8:i+10].reshape(-1,3);side=P[i:i+8].reshape(-1,3)
        if np.ptp(top[:,2])>.002 or np.ptp(side[:,2])<2:continue
        q=P[i+8];a,b,c=q;e,f=b[:2]-a[:2],c[:2]-b[:2]    # first triangle of the top: corners 0 1 2
        L,S=np.hypot(*e),np.hypot(*f)
        if abs(S-1.4)>.004 or abs(e@f)>.02*L*S or abs(side[:,2].max()-top[0,2])>.002:continue
        d=np.hypot(*(side[:,None,:2]-top[None,:,:2]).transpose(2,0,1)).min(1)
        if d.max()>.004:continue
        out.append((i,(a[:2]+c[:2])/2,e/L,L/2/.8,side[:,2].min(),top[0,2]))
    return out
def lanes(B,N):
    T=json.load(open(f'{B}/levels/m1_unbroken/traffic/{N}.json'));L=[(shapely.LineString([p[:2],q[:2]]),p[3]*1.75,p[2]-20,q[2]-20,k) for k,a in T.items() for p,q in zip(a,a[1:])];return L,shapely.STRtree([g for g,*_ in L])
def foot(c,u,hu,hv):w=np.array([-u[1],u[0]]);return shapely.Polygon([c+u*hu*a+w*hv*b for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
cols=lambda w:((-.55,.55),.9) if w>6 else ((0,),1.1)        # where the columns stand (times w) and half their width, as build.py draws them
def room(LN,p,c,z0,z1):                    # metres from a footprint to the nearest driving lane at its height, and which carriageway
    L,tree=LN;out=(99.,'')
    for i in tree.query(p.buffer(12)):
        g,h,a,b,k=L[i];z=a+(b-a)*g.project(shapely.Point(*c),normalized=True)
        if z0+1<z+4 and z1>z+.3:out=min(out,(p.distance(g)-h,k))
    return out
def fix(f,to,at,LN):
    P=[part(g) for g in load(f)[1]];out=[];info=[];B=next((blocks(*q[1:]) for q in P if q[0].startswith('Colmesh')),[])
    if not B:return []
    half=[]
    for i,c,u,w,z0,z1 in B:
        q_,h=cols(w);half.append([.6 if room(LN,foot(c+at+u*w*q,u,h,.6),c+at,z0,z1)[0]<.3 else h for q in q_])
    for name,v,t,m in P:
        if not name.startswith('Colmesh'):
            for (i,c,u,w,z0,z1),H_ in zip(B,half):
                q_,h=cols(w)
                for q,hu in zip(q_,H_):
                    if hu==h:continue
                    d=v[:,:2]-(c+u*w*q);a,b=d@u,d@np.array([-u[1],u[0]]);k=(np.abs(np.abs(a)-h)<.004)&(np.abs(np.abs(b)-.6)<.004)&(v[:,2]<z1-1.05);assert k.sum()>=8,(f,name,k.sum());v[k,:2]-=np.outer(np.sign(a[k])*(h-hu),u)
        if name.startswith('Colmesh'):
            keep=np.ones(len(t),bool);M=Mesh()
            for (i,c,u,w,z0,z1),H_ in zip(B,half):
                keep[i:i+10]=False
                for q,hu in zip(cols(w)[0],H_):box(M,c+u*w*q,z0,z1-1.1,u,hu,.6)
                box(M,c,z1-1.2,z1,u,w*.92,.8,True);info.append((c,u,w,z0,z1,H_))
            V,T,K=M.done();t,m=np.r_[t[keep],T+len(v)],np.r_[m[keep],K];v=np.r_[v,V];s,inv=np.unique(t,return_inverse=True);v,t=v[s],inv.reshape(-1,3)
        out.append((name,(v,t,m)))
    write(to,out);return info
if __name__=='__main__':
    B,N=sys.argv[1],int(sys.argv[2]);H=sys.argv[3] if len(sys.argv)>3 else os.path.dirname(os.path.abspath(__file__))+'/out';I=json.load(open(B+'/levels/m1_unbroken/index.json'));D=f'{B}/levels/m1_unbroken/art/shapes/r{N}';os.makedirs(D,exist_ok=True)
    old={}
    if os.path.exists(f'{B}/pierfix_{N}.json'):old={v:k for k,v in json.load(open(f'{B}/pierfix_{N}.json')).items()}
    res={};piers=[];LN=lanes(B,N)
    for p in I['pieces']:
        if p['s']!=N or p['k']!='barrier':continue
        f=old.get(p['f'],p['f']);src=next(r+f for r in(B,H) if os.path.exists(r+f));nf=f'/levels/m1_unbroken/art/shapes/r{N}/pier_'+os.path.basename(f)[8:];q=fix(src,B+nf,np.array([p['x'],p['y']]),LN)
        if q:res[f]=nf;piers+=[[round(float(c[0]+p['x']),2),round(float(c[1]+p['y']),2),*np.round(u,4).tolist(),round(float(w),2),round(float(z0),2),round(float(z1),2),h] for c,u,w,z0,z1,h in q]
    json.dump(res,open(f'{B}/pierfix_{N}.json','w'));json.dump(piers,open(f'{B}/piers_{N}.json','w'));print(N,'shapes changed',len(res),'piers',len(piers),'slimmer columns',sum(x==.6 for q in piers for x in q[7]))
