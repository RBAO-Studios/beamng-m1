import sys,os,uuid,shutil
from common import *
from dae import Mesh,write
from collections import defaultdict
from scipy.spatial import cKDTree
CUT=128                                                 # metres: size of the solid ground pieces used while loading in pieces
import terrain as TR,sites as SITES
LV='m1_hawkesbury_test';ROOT,PART=sys.argv[1:3];BASE=f'{ROOT}/levels/{LV}';SH=f'{BASE}/art/shapes/m1v2';os.makedirs(SH,exist_ok=True)
CS=512.;cell=lambda x,y:(int(np.floor(x/CS)),int(np.floor(y/CS)));cen=lambda k:np.array([(k[0]+.5)*CS,(k[1]+.5)*CS,0.])
rnd=lambda r,d:max(3,int(r*900/d))                     # detail size in pixels for a switch at d metres
radius=lambda v:float(np.linalg.norm(v[:,:3].max(0)-v[:,:3].min(0))/2)
objs=[];stats=defaultdict(int)
def emit(name,group,k,meshes,coll,shadow=True,far=False):
    write(f'{SH}/{name}.dae',meshes);o=cen(k) if not far else k
    hi=meshes[0][1];stats[group+' visible triangles']+=len(hi[1]);
    if group!='M1_side':stats['solid triangles']+=(len(hi[1]) if coll=='Visible Mesh Final' else sum(len(d[1]) for n,d in meshes if n=='Colmesh-1') if coll!='None' else 0)
    objs.append(dict(name=name,group=group,pos=[float(q) for q in o],coll=coll,shadow=shadow))
def ground_part():
    global P,N,t
    # ---------------------------------------------------------------- ground
    z=np.load('terrain.npz');P,N,t=z['P'].copy(),z['N'],z['t']
    from scipy.spatial import Delaunay
    D=Delaunay(P[:,:2]);tri=D.simplices
    for it in range(4):
        RS=TR.road_samples();s=D.find_simplex(RS[:,:2]);b=D.transform[s,:2]@np.zeros(2) if False else np.einsum('nij,nj->ni',D.transform[s,:2],RS[:,:2]-D.transform[s,2]);b=np.c_[b,1-b.sum(1)]
        o=(b*P[tri[s],2]).sum(1)-(RS[:,2]-.055);w=o>0;print('ground above road:',int(w.sum()),round(float(o.max()),3))
        if not w.any():break
        low=np.zeros(len(P))
        for q in range(3):np.maximum.at(low,tri[s[w],q],o[w]+.01)
        P[:,2]-=low
    A,B,C=(P[t[:,i]] for i in range(3));fn=np.cross(B-A,C-A);fn/=np.linalg.norm(fn,axis=1)[:,None];ct=(A+B+C)/3;dr,_=TR.RT.query(ct[:,:2])
    # rock faces: a smooth 'steepness' value per point, with triangles cut along its zero line so the edge is a clean curve
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    nv=len(P);E=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);G=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr();G.data[:]=1;deg=np.asarray(G.sum(1)).ravel()
    f=N[:,2].copy()
    for _ in range(3):f=.5*f+.5*(G@f)/deg
    dv,_=TR.RT.query(P[:,:2]);f=.80-f-np.clip((dv-90)/40,0,1)*.6;pos=f>0
    H=G.multiply(pos[:,None]).multiply(pos[None]).tocsr();nc,lab=connected_components(H,directed=False);area=np.linalg.norm(np.cross(B-A,C-A),axis=1)/2;va=np.zeros(nv)
    for q in range(3):np.add.at(va,t[:,q],area/3)
    f[pos&(np.bincount(lab,va,nc)[lab]<=500)]*=-1;f[np.abs(f)<.004]=-.004
    s=f[t]>0;k=s.sum(1);keep=t[(k==0)|(k==3)];mix=t[(k==1)|(k==2)];ne={};xp=[];xn=[]
    def cut(i,j):
        key=(i,j) if i<j else (j,i)
        if key not in ne:
            i,j=key;w=np.clip(f[i]/(f[i]-f[j]),.06,.94);ne[key]=nv+len(xp);xp.append(P[i]*(1-w)+P[j]*w);n=N[i]*(1-w)+N[j]*w;xn.append(n/np.linalg.norm(n))
        return ne[key]
    new=[];rk=[]
    for tr in mix.tolist():
        g=[f[v]>0 for v in tr];o=[i for i in range(3) if g[i]!=(sum(g)>=2)][0];p,q,r=tr[o],tr[(o+1)%3],tr[(o+2)%3];u,v=cut(p,q),cut(p,r)
        new+=[[p,u,v],[u,q,r],[u,r,v]];rk+=[f[p]>0,f[q]>0,f[q]>0]
    rock=np.r_[f[keep[:,0]]>0,np.array(rk)];t=np.concatenate([keep,np.array(new)]);P=np.r_[P,xp];N=np.r_[N,xn];print('rock triangles',int(rock.sum()),'split',len(mix))
    A,B,C=(P[t[:,i]] for i in range(3));fn=np.cross(B-A,C-A);l=np.linalg.norm(fn,axis=1);ok=l>1e-4;t,rock,fn,A,B,C=t[ok],rock[ok],fn[ok]/l[ok][:,None],A[ok],B[ok],C[ok];ct=(A+B+C)/3;dr,_=TR.RT.query(ct[:,:2])
    near=(np.abs(ct[:,0])<2048)&(np.abs(ct[:,1])<6144)&(dr<900)
    GT=json.load(open('ground_tex.json'))
    def ground_piece(idx,o,far):
        m=Mesh();r=rock[idx]
        for j in ([None] if far else range(3)):
            w=idx[~r if far else (~r)&(np.floor((ct[idx,1]+6144)/4096).astype(int)==j)]
            if not len(w):continue
            x0,y0,sz=GT['far'] if far else GT['near'][j];u,inv=np.unique(t[w],return_inverse=True);uv=(P[u,:2]-[x0,y0])/sz
            m.add(np.c_[P[u],N[u],uv],inv.reshape(-1,3),'m1_ground_far' if far else f'm1_ground_{j}')
        w=idx[r];ax=np.abs(fn[w,0])>np.abs(fn[w,1])
        for a in(0,1):
            q=w[ax==bool(a)]
            if len(q):u,inv=np.unique(t[q],return_inverse=True);h=P[u,1 if a else 0];m.add(np.c_[P[u],N[u],(h-o[1 if a else 0])/24,P[u,2]/12],inv.reshape(-1,3),'m1_rock')
        return m.done(o)
    g=defaultdict(list)
    for i in np.where(near)[0]:g[cell(*ct[i,:2])].append(i)
    for k,ix in g.items():
        ix=np.array(ix);emit(f'ground_{k[0]}_{k[1]}'.replace('-','m'),'M1_ground',k,[('ground_a2',ground_piece(ix,cen(k),False))],'Visible Mesh Final')
    # solid ground for loading in pieces: the game's collision rebuild is slow for big meshes, so these are small
    g=defaultdict(list)
    for i in np.where(near)[0]:g[(CUT,*np.floor(ct[i,:2]/CUT).astype(int))].append(i)
    for k in [k for k in g if len(g[k])>1500]:
        for i in g.pop(k):g[(CUT//2,*np.floor(ct[i,:2]/(CUT//2)).astype(int))].append(i)
    for (sz,a,b),ix in g.items():
        ix=np.array(ix);o=np.array([(a+.5)*sz,(b+.5)*sz,0]);v,tt,_m=ground_piece(ix,o,False);p=v[tt[0]].copy();p[:,2]-=3;p[1:,:2]=p[:1,:2]+[[.1,0],[0,.1]];p[:,2]=p[0,2]   # a hidden scrap of visible mesh, because a shape needs one
        v[:,6:]=0;emit(f'side_{sz}_{a}_{b}'.replace('-','m'),'M1_side',o,[('side_a2',(p,np.array([[0,1,2]]),np.array(['m1_rock']))),('Colmesh-1',(v,tt,_m))],'Collision Mesh',False,True)
    print('largest solid piece',max(map(len,g.values())))
    # simple stand-in for each ground piece that is not loaded
    q=32.;cc=np.stack(np.meshgrid(np.arange(-2048+q/2,2048,q),np.arange(-6144+q/2,6144,q)),-1).reshape(-1,2);d,_=TR.RT.query(cc);cc=cc[d<900];g=defaultdict(list);have={cell(*ct[i,:2]) for i in np.where(near)[0]}
    for c in cc:g[cell(*c)].append(c)
    for k,cs in g.items():
        if k not in have:continue
        cs=np.array(cs);c4=np.stack([cs+np.array(s)*q/2 for s in((-1,-1),(1,-1),(1,1),(-1,1))],1);xy=c4.reshape(-1,2);z=ground(xy[:,0],xy[:,1])-2;h=lambda dx,dy:ground(xy[:,0]+dx,xy[:,1]+dy)
        n=np.c_[(h(-16,0)-h(16,0))/32,(h(0,-16)-h(0,16))/32,np.ones(len(xy))];n/=np.linalg.norm(n,axis=1)[:,None];j=min(2,max(0,int((cen(k)[1]+6144)//4096)));x0,y0,sz=GT['near'][j];i=np.arange(len(cs))[:,None]*4
        m=Mesh();m.add(np.c_[xy,z,n,(xy-[x0,y0])/sz],np.concatenate([i+[0,1,2],i+[0,2,3]]),f'm1_ground_{j}');emit(f'low_{k[0]}_{k[1]}'.replace('-','m'),'M1_low',k,[('low_a2',m.done(cen(k)))],'None',False)
    g=defaultdict(list)
    for i in np.where(~near)[0]:g[tuple(np.floor(ct[i,:2]/4096).astype(int))].append(i)
    for k,ix in g.items():
        o=np.array([(k[0]+.5)*4096,(k[1]+.5)*4096,0]);emit(f'far_{k[0]}_{k[1]}'.replace('-','m'),'M1_far',o,[('far_a2',ground_piece(np.array(ix),o,True))],'None',False,True)
    w=Mesh();q=np.arange(-8192,8193,2048.)
    for a in q[:-1]:
        for b in q[:-1]:w.quad([[a,b,-.3],[a+2048,b,-.3],[a+2048,b+2048,-.3],[a,b+2048,-.3]],'m1_water')
    emit('water','M1_far',np.zeros(3),[('water_a2',w.done())],'None',False,True)
def road_part():
    # ---------------------------------------------------------------- roads: paint is cut into the surface, so nothing overlaps
    HI,LO,COL=(defaultdict(Mesh) for _ in range(3));lw=[.075,.065,.1,.5]
    lines=defaultdict(list)
    for l in I['lines']:lines[l[0]].append(l)
    V=lambda c,s:min(c['n']-1,int(round(s/c['st'])))
    def strip(M,c,s,e,lats,mats,dhs):          # one length of road; lats give (start,end) offsets of each long edge
        ps=[[at(c,x,l,d) for l,d in zip(L,dh)] for x,L,dh in((s,lats[0],dhs[0]),(e,lats[1],dhs[1]))]
        v0=np.floor(s/14);R0,R1=(float(lp(c,'R',x)) for x in(s,e))
        for i,m in enumerate(mats):
            if m is None:continue
            a,b,cc,d=ps[0][i],ps[0][i+1],ps[1][i+1],ps[1][i]
            if m in('m1_asphalt','m1_line'):uv=[((R-L)/7,x/14-v0) for R,L,x in((R0,lats[0][i],s),(R0,lats[0][i+1],s),(R1,lats[1][i+1],e),(R1,lats[1][i],e))]
            else:uv=[(L/4,x/4-np.floor(s/4)) for L,x in((lats[0][i],s),(lats[0][i+1],s),(lats[1][i+1],e),(lats[1][i],e))]
            M.quad([a,b,cc,d],m,uv)
    def edge(c,s,side,i):                      # verge or bridge kerb outside the seal, as in the three.js model
        f=c['fl'][i];br=f&1;tr=c['drop'][i]>.25 or f&2;vw=.7 if br else .5 if tr else 1.3 if c['cls'] else .9;vd=0 if br or tr else -.16;sk=1.7 if br else 1.1;hl=-.4 if f&(4 if side<0 else 8) else 0
        return ('m1_concrete' if br or tr else 'm1_verge'),[(0,(0 if br else -.03)+hl),(vw,vd+hl),(vw,vd-sk+hl)]
    for c,s0,s1 in TR.NEAR:
        st=c['st'];ls=[l for l in lines[c['id']] if l[5]>s0 and l[4]<s1];br=set(np.arange(np.ceil(s0/st-1e-6),np.floor(s1/st+1e-6)+1)*st)|{s0,s1};dash=[]
        for l in ls:
            for q in(l[4],l[5]):
                if s0<q<s1:br.add(q)
            if l[1] in(1,2) and c['cls']:
                PP,DD=(12,3) if l[1]==1 else (4,1);k=np.arange(np.floor(s0/PP),np.ceil(s1/PP)+1)*PP
                for q in np.r_[k,k+DD]:
                    if max(s0,l[4])<q<min(s1,l[5]):br.add(float(q))
        br=np.array(sorted(br));br=br[np.r_[True,np.diff(br)>.02]]
        cn=lambda i,l:0
        for s,e in zip(br[:-1],br[1:]):
            mid=(s+e)/2;i0=V(c,mid);sink=(-.055 if c['id'] in(3972,3973) else -.03) if c['cls']==1 and c['fl'][i0]&12 else 0;pave='m1_concrete' if c['fl'][i0]&16 else 'm1_asphalt'
            ends=[(-lp(c,'L',x)-lp(c,'sl',x),lp(c,'R',x)+lp(c,'sr',x)) for x in(s,e)];act=[]
            for l in ls:
                if not l[4]<=mid<=l[5]:continue
                if l[1] in(1,2) and c['cls'] and (mid%(12 if l[1]==1 else 4))>(3 if l[1]==1 else 1):continue
                w=.06 if l[1]==0 and not c['cls'] else lw[l[1]];act.append([(-lp(c,'L',x)+l[3] if l[2]==0 else lp(c,'R',x)-l[3] if l[2]==1 else l[3],w) for x in(s,e)])
            act.sort(key=lambda a:a[0][0]);cut=[[ends[0][0]],[ends[1][0]]];mats=[]
            for a in act:
                if any(a[k][0]-a[k][1]<=cut[k][-1]+.005 or a[k][0]+a[k][1]>=ends[k][1]-.005 for k in(0,1)):continue
                for k in(0,1):cut[k]+=[a[k][0]-a[k][1],a[k][0]+a[k][1]]
                mats+=[pave,'m1_line']
            for k in(0,1):cut[k].append(ends[k][1])
            mats.append(pave);p=at(c,mid,0.);key=cell(p[0],p[1]);strip(HI[key],c,s,e,cut,mats,[[sink]*len(cut[0])]*2)
        g=np.unique(np.r_[s0,np.arange(np.ceil(s0/st),np.floor(s1/st)+1)*st,s1]);g=g[np.r_[True,np.diff(g)>.02]]
        for s,e in zip(g[:-1],g[1:]):
            mid=(s+e)/2;i0=V(c,mid);sink=(-.055 if c['id'] in(3972,3973) else -.03) if c['cls']==1 and c['fl'][i0]&12 else 0;pave='m1_concrete' if c['fl'][i0]&16 else 'm1_asphalt';p=at(c,mid,0.);key=cell(p[0],p[1])
            E=[(-lp(c,'L',x)-lp(c,'sl',x),lp(c,'R',x)+lp(c,'sr',x)) for x in(s,e)];ia,ib=V(c,s),V(c,e)
            strip(LO[key],c,s,e,[list(E[0]),list(E[1])],[pave],[[sink]*2]*2);strip(COL[key],c,s,e,[np.linspace(*x,5) for x in E],[pave]*4,[[sink]*5]*2)
            for side in(-1,1):
                if SITES.covers(c['id'],side,mid):continue
                j=0 if side<0 else 1;m,ea=edge(c,s,side,i0);w=[[E[k][j]+side*a for a,_ in ea] for k in(0,1)];dh=[[d for _,d in ea]]*2
                if side<0:w=[x[::-1] for x in w];dh=[x[::-1] for x in dh]
                for M in(HI[key],LO[key],COL[key]):strip(M,c,s,e,w,[m,m],dh)
    def pave(q,m,det):
        p=np.mean(q,0);k=cell(*p[:2]);uv=[(x[0]/7,x[1]/14) for x in np.array(q)[:,:2]-np.floor(p[:2]/14)*14] if m=='m1_asphalt' else [(x[0]/4,x[1]/4) for x in np.array(q)[:,:2]-np.floor(p[:2]/4)*4]
        for M,ok in((HI,det==1),(LO,det==2),(COL,det==2)):
            if ok:M[k].quad(q,m,uv)
    SITES.bays(pave)
    near_ids={c['id'] for c,_,_ in TR.NEAR}
    for ci,oi,sd,s,so,end in I['gore']:         # small paved wedge where a ramp leaves
        if ci not in near_ids or oi not in near_ids:continue
        c,o=chains[ci],chains[oi]
        ram=lambda ds,k:at(c,max(0,s+ds),lp(c,'R',max(0,s+ds))+k if sd>0 else -lp(c,'L',max(0,s+ds))-k,-.022);mn=lambda ds,k:at(o,so+ds,-lp(o,'L',so+ds)-k if sd>0 else lp(o,'R',so+ds)+k,-.022)
        q=[ram(-.2,-.3),ram(6.3,-.3),mn(6.3,-.3),mn(-.2,-.3)];n=np.cross(q[2]-q[0],q[3]-q[1])[2];q=q if n>0 else q[::-1];key=cell(*q[0][:2])
        if key in HI:
            for M in(HI[key],LO[key],COL[key]):M.quad(q,'m1_asphalt',[(p[0]%7/7,p[1]%14/14) for p in q])
    for k in HI:
        h,l,cc=(M[k].done(cen(k)) for M in(HI,LO,COL));r=radius(h[0]);a=rnd(r,1800)
        emit(f'road_{k[0]}_{k[1]}'.replace('-','m'),'M1_road',k,[(f'road_a{a}',h),('road_a2',l),('Colmesh-1',cc)],'Collision Mesh')
def barrier_part():
    # ---------------------------------------------------------------- barriers, bridge, posts
    HI,LO,COL=(defaultdict(Mesh) for _ in range(3))
    def box(M,cx,cy,z0,z1,ux,uy,hu,hv,mat,bottom=False):
        c=[np.array([cx+ux*hu*a-uy*hv*b,cy+uy*hu*a+ux*hv*b]) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
        for k in range(4):
            a,b=c[k],c[(k+1)%4];L=np.hypot(*(b-a))/4;M.quad([[*a,z0],[*b,z0],[*b,z1],[*a,z1]],mat,[(0,z0/4),(L,z0/4),(L,z1/4),(0,z1/4)])
        M.quad([[*q,z1] for q in c],mat)
        if bottom:M.quad([[*q,z0] for q in c[::-1]],mat)
    W_=[(0,.44),(.05,.50),(0,.57),(0,.63),(.05,.70),(0,.77)];C_=[(-.30,-.1),(-.30,.08),(-.14,.33),(-.08,.85),(.08,.85),(.14,.33),(.30,.08),(.30,-.1)];P_=[(-.18,-.05),(-.18,.22),(-.10,.42),(-.10,1.05),(.16,1.05),(.16,-.05)]
    def extrude(M,A,B,mat,flip,vs):             # A,B: matching cross-sections (n,3) at both ends
        d=0
        for i in range(len(A)-1):
            L=np.linalg.norm(A[i+1]-A[i]);q=[A[i],A[i+1],B[i+1],B[i]];uv=[(vs[0]/4,d/4),(vs[0]/4,(d+L)/4),(vs[1]/4,(d+L)/4),(vs[1]/4,d/4)]
            M.quad(q[::-1] if flip else q,mat,uv[::-1] if flip else uv);d+=L
    sbx=np.arange(TR.SB0-200,TR.SB1+200,1.);sbp=at(chains[1],sbx,0*sbx);from scipy.spatial import cKDTree;SBT=cKDTree(sbp[:,:2])
    rng={c['id']:(a,b) for c,a,b in TR.NEAR};bars=[]
    for ci,ty,side,o,a,b in I['bars']:
        if ci in rng:
            a,b=max(a,rng[ci][0]),min(b,rng[ci][1])
            if b-a>1:bars.append((ci,ty,side,o,a,b))
    KIND={0:'W-beam guardrail',1:'concrete median',2:'bridge parapet',3:'wire rope'}
    for ci,ty,side,o,a,b in bars:
        c=chains[ci];stats[KIND[ty]+' m']+=int(b-a);mat='m1_steel' if ty in(0,3) else 'm1_concrete';n=max(1,int(np.ceil((b-a)/4)));S=np.linspace(a,b,n+1);LA,DH=[],[]
        for s in S:
            R=float(lp(c,'R',s))
            if ty==1:
                q=at(c,s,R);_,j=SBT.query(q[:2]);sc=chains[1];ss=sbx[j];dx,dy=q[0]-sbp[j,0],q[1]-sbp[j,1];la2=dx*lp(sc,'nx',ss)+dy*lp(sc,'ny',ss);gap=la2-lp(sc,'R',ss);la=R+max(.8,gap/2);dh=(sbp[j,2]+lp(sc,'cf',ss)*la2-q[2])/2-lp(c,'cf',s)*(la-R)
            else:la=side*((float(lp(c,'L',s)+lp(c,'sl',s)) if side<0 else R+float(lp(c,'sr',s)))+o);dh=0
            LA.append(la);DH.append(dh)
        fl=-side if ty==0 else side
        prof=np.array(W_ if ty==0 else C_ if ty==1 else P_ if ty==2 else [(0,0)])
        # which way round the outline runs decides which side faces out
        sec=lambda i,pr:np.array([at(c,S[i],LA[i]+fl*x,DH[i]+y) for x,y in pr])
        hh,hw={0:(.80,.10),1:(.85,.22),2:(1.05,.17),3:(.85,.06)}[ty];cp=[(-hw,-.4),(-hw,hh),(hw,hh),(hw,-.4)]
        for i in range(n):
            p=at(c,(S[i]+S[i+1])/2,LA[i]);k=cell(*p[:2]);vs=(S[i]-np.floor(S[i]/4)*4,S[i+1]-np.floor(S[i]/4)*4)
            if ty==3:
                for y in(.42,.55,.68,.79):
                    for M in(HI[k],)+((LO[k],) if y==.68 else ()):extrude(M,sec(i,[(0,y-.013),(0,y+.013)]),sec(i+1,[(0,y-.013),(0,y+.013)]),mat,False,vs)
            else:
                flip=(fl>0) if ty==0 else (fl<0);
                for M in(HI[k],LO[k]):extrude(M,sec(i,prof),sec(i+1,prof),mat,flip,vs)
            sc=lambda i:np.array([at(c,S[i],LA[i]+x,DH[i]+y) for x,y in cp]);extrude(COL[k],sc(i),sc(i+1),mat,False,vs)
            for e,(ia,rev) in enumerate(((i,False),(i+1,True))):   # close the ends of the run
                if (i==0 and e==0) or (i==n-1 and e==1):
                    q=sc(ia);COL[k].quad(q[::-1] if not rev else q,mat)
            if ty in(0,3):
                for d in(0,.5):
                    s=S[i]+(S[i+1]-S[i])*d;q=at(c,s,LA[i]+(side*.12 if ty==0 else 0));ux,uy=lp(c,'nx',s),lp(c,'ny',s);box(HI[k],q[0],q[1],q[2]-.5,q[2]+(.72 if ty==0 else .92),ux,uy,.06,.05,'m1_steel' if ty==0 else 'm1_post')
    for c,a,b in TR.NEAR[:2]:                    # wall across each carriageway where the section stops
        for s,d in((a+1.5,1),(b-1.5,-1)):
            A,B=(at(c,s,x) for x in(-float(lp(c,'L',s)+lp(c,'sl',s)),float(lp(c,'R',s)+lp(c,'sr',s))));m=(A+B)/2;u=(B-A)[:2]/np.hypot(*(B-A)[:2]);k=cell(*m[:2])
            for M in(HI[k],LO[k],COL[k]):box(M,m[0],m[1],m[2]-.5,m[2]+1.1,u[0],u[1],np.hypot(*(B-A)[:2])/2,.3,'m1_concrete')
    for ci,s0,s1,*tall in I['bridges']:
        if ci not in rng or s1<rng[ci][0] or s0>rng[ci][1]:continue
        c=chains[ci];n=max(1,int(np.ceil((s1-s0)/8)));S=np.linspace(max(0,s0),min(s1,(c['n']-1)*c['st']),n+1);stats['bridge decks']+=1
        def sec(s):
            a=-float(lp(c,'L',s)+lp(c,'sl',s))-.72;b=float(lp(c,'R',s)+lp(c,'sr',s))+.72;return np.array([at(c,s,l,d) for l,d in((a,-.03),(a,-.55),(a+1.1,-.75),(a+1.6,-1.75),(b-1.6,-1.75),(b-1.1,-.75),(b,-.55),(b,-.03))])
        for i in range(n):
            k=cell(*at(c,(S[i]+S[i+1])/2,0.)[:2]);A,B=sec(S[i]),sec(S[i+1])
            for M in(HI[k],LO[k]):extrude(M,A,B,'m1_concrete',True,(0,S[i+1]-S[i]))
    for x,y,h,b,nx,ny,L,R,big in I['piers']:
        x-=CX;y-=CY
        if TR.RT.query([x,y])[0]>300:continue
        w=(L+R)/2;m=(R-L)/2;cx,cy=x+nx*m,y+ny*m;k=cell(x,y);stats['bridge piers']+=1
        for M in(HI[k],LO[k]):
            box(M,cx,cy,h-2.9,h-1.7,nx,ny,w*.92,.8,'m1_concrete',True)
            for q in((-.55,.55) if w>6 else (0,)):box(M,cx+nx*w*q,cy+ny*w*q,b-2,h-2.8,nx,ny,.9 if w>6 else 1.1,.6,'m1_concrete')
        box(COL[k],cx,cy,b-2,h-1.7,nx,ny,w*.8,.7,'m1_concrete')
    for x,y,h,a in I['posts']:
        x-=CX;y-=CY
        if TR.RT.query([x,y])[0]>60 or SITES.in_bays(x,y):continue
        k=cell(x,y);stats['guide posts']+=1;u=(np.cos(a),np.sin(a));box(HI[k],x,y,h-.3,h+1,*u,.05,.025,'m1_post');box(HI[k],x,y,h+.75,h+.89,*u,.0375,.035,'m1_red')
    for k in HI:
        h,l,cc=(M[k].done(cen(k)) if k in M else None for M in(HI,LO,COL))
        ms=[(f'barrier_a{rnd(radius(h[0]),700)}',h)]+([('barrier_a2',l)] if l else [])+([('Colmesh-1',cc)] if cc else [])
        emit(f'barrier_{k[0]}_{k[1]}'.replace('-','m'),'M1_barriers',k,ms,'Collision Mesh' if cc else 'None')
def sign_part():
    # ---------------------------------------------------------------- signs: faces from sign_tex.py, posts and heights as in the three.js model
    S=json.load(open('signs/list.json'));F={(f['k'],json.dumps(f.get('t'))):f for f in json.load(open('signs/shapes.json'))};V=defaultdict(Mesh);COL=defaultdict(Mesh);rep=[]
    g1=lambda x,y:float(ground(np.array([x]),np.array([y]))[0])
    def box(M,x,y,z0,z1,ux,uy,hu,hv,mat):
        c=[(x+ux*hu*a-uy*hv*b,y+uy*hu*a+ux*hv*b) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
        for k in range(4):
            p,q=c[k],c[(k+1)%4];M.quad([[*p,z0],[*q,z0],[*q,z1],[*p,z1]],mat)
        M.quad([[*q,z1] for q in c],mat)
    for s in S:
        f=F[(s['k'],json.dumps(s.get('t')))];w,h=f['fw'],f['fh'];x,y=s['x']-CX,s['y']-CY;n=np.array([s['nx'],s['ny']]);t=np.array([s['tx'],s['ty']]);H=s['h'];p=np.array([x,y]);key=cell(x,y)
        assert s['m'] in('post','plate'),s['m']
        if s['m']=='plate':c=p;bot=H-.75;d=n
        elif s['k']=='gore':                       # the model puts these over the left lane: move on to where the ramp has split off
            m_=min(chains[:2],key=lambda c:np.hypot(c['x']-x,c['y']-y).min());best=None
            for c_,s0,s1 in TR.NEAR[2:]:
                e=np.hypot(c_['x']-x,c_['y']-y)
                if e.min()<12 and (best is None or e.min()<best[0]):best=(e.min(),c_,e.argmin()*c_['st'])
            _,rc,rs=best;ok=False
            for dirn in(1,-1):
                for q_ in np.arange(0,160,2.):
                    rr=rs+dirn*q_
                    if not 0<rr<(rc['n']-1)*rc['st']:break
                    cp=at(rc,rr,0.);j=np.hypot(m_['x']-cp[0],m_['y']-cp[1]).argmin();ms=j*m_['st'];o=at(m_,ms,0.);u=np.array([lp(m_,'nx',ms),lp(m_,'ny',ms)]);far=-(cp[:2]-o[:2])@u;ea=lp(m_,'L',ms)+lp(m_,'sl',ms);eb=far-lp(rc,'R',rr)-lp(rc,'sr',rr)
                    if eb-ea>w+1.2:ok=True;break
                if ok:break
            assert ok,s;la=(ea+eb)/2;qe=at(m_,ms,-la);c=qe[:2];H=max(float(at(m_,ms,-ea)[2]),float(at(rc,rr,lp(rc,'R',rr))[2]));bot=H+1.6;t=np.array([-u[1],u[0]]);d=-t;print('exit sign moved',round(float(np.hypot(*(c-p))),1),'m, gap between the roads',round(float(eb-ea),1));n=u
            for M in(V[key],COL[key]):box(M,*(c-d*.055),min(g1(*c),H)-.6,bot+h*.92,1,0,.035,.035,'m1_post')
        else:
            for back in np.arange(0,205,5.):          # no room in front of a rock face: slide the sign back towards the traffic
                if not back:pb,nb_,Hb=p,n,H
                else:
                    ch=chains[s['c']];sg=1 if n@[lp(ch,'nx',s['s']),lp(ch,'ny',s['s'])]>0 else -1;sb=s['s']-back;qb=at(ch,sb,sg*float(lp(ch,'R' if sg>0 else 'L',sb)+lp(ch,'sr' if sg>0 else 'sl',sb)));pb=qb[:2];Hb=float(qb[2]);nb_=sg*np.array([lp(ch,'nx',sb),lp(ch,'ny',sb)]);nb_/=np.hypot(*nb_)
                if w<3 or s['c']>1 or min(max(g1(*(pb+nb_*(l+w*q))) for q in(-.5,-.25,0,.25,.5)) for l in np.arange(w/2+(.1 if back else -.5),1.36+w/2,.25))+.4<=Hb+(1.9 if back else 4.2):break
            else:raise SystemExit(('no room for',s))
            if back:t=np.array([-nb_[1],nb_[0]])*np.sign(np.array([-nb_[1],nb_[0]])@t);p,n,H=pb,nb_,Hb;x,y=p;key=cell(x,y);print(s['k'],'moved back',back,'m');s['s']-=back
            big=w>2.2;tall=1.7 if big else 1.6;lat=1.35+w/2
            while lat>w/2-.5 and max(g1(*(p+n*lat)),g1(*(p+n*(lat+w*.45))))>H+tall-.2:lat-=.25
            deep=H-g1(*(p+n*lat))>3
            if deep:lat=w/2+.1                       # over a drop: the post is fixed to the edge of the bridge
            c=p+n*lat;gm=max(g1(*(c+n*w*q)) for q in((-.7,-.5,0,.5,.7) if s['k']=='wrongway' else(-.5,-.25,0,.25,.5)));bot=min(max(H+(1.7 if big else .75 if s['k'].startswith('chev') else 1.6),gm+.4),H+4.2)
            if lat<w/2:bot=max(bot,H+2.4)
            d=t if s['r'] else -t;m=1 if w<1.3 else 2 if w<3.6 else 3;r=.085 if big else .035
            for i in range(m):
                q=c+n*(0 if m==1 else (i/(m-1)-.5)*w*.66)-d*(.02+r);z0=H-.75 if deep else min(g1(*q),H)-.6
                for M in(V[key],COL[key]):box(M,*q,z0,bot+h*.92,1,0,r,r,'m1_post' if not big else 'm1_steel')
        d=d/np.hypot(*d);R=np.array([-d[1],d[0]]);at3=lambda u,v,o:[*(c+R*(u-.5)*w+d*o),bot+(1-v)*h]     # u,v: picture position from the top left
        for poly in f['polys']:
            k=len(poly);P=np.array([at3(u,v,0) for u,v in poly]);uv=np.array(poly);uv[:,1]=1-uv[:,1];fan=np.array([[0,i,i+1] for i in range(1,k-1)])
            V[key].add(np.c_[P,np.tile([d[0],d[1],0],(k,1)),uv],fan,f['mat']);B_=np.array([at3(u,v,-.012) for u,v in poly]);V[key].add(np.c_[B_,np.tile([-d[0],-d[1],0],(k,1)),0*uv],fan[:,::-1],'m1_sign_back')
        cc=c-d*.006;box(COL[key],*cc,bot,bot+h,R[0],R[1],w/2,.02,'m1_steel');stats['signs']+=1
        rep.append(dict(k=s['k'],mat=f['mat'],c=[*map(float,c),bot+h/2],d=list(map(float,d)),w=w,h=h,s=s['s'],chain=s['c'],bot=float(bot-H)))
    json.dump(rep,open('signs/placed.json','w'))
    for k in V:v,cc=V[k].done(cen(k)),COL[k].done(cen(k));emit(f'sign_{k[0]}_{k[1]}'.replace('-','m'),'M1_signs',k,[('sign_a2',v),('Colmesh-1',cc)],'Collision Mesh')
def site_part():
    # ---------------------------------------------------------------- rest area buildings: three steps of detail, the last a few faces with a picture on them
    from PIL import Image,ImageDraw
    COLR=dict(m1_wall=(176,160,134),m1_roof=(92,108,98),m1_trim=(70,78,74),m1_door=(44,82,70),m1_glass=(120,140,145),m1_concrete=(150,148,142),m1_steel=(140,143,142),m1_wood=(128,92,60),m1_signblue=(20,70,150),m1_line=(235,235,230))
    for w in SITES.WC:
        o=np.array([*w['c'],w['z']]);hi,mid,far,col=Mesh(),SITES.toilet(w,False),Mesh(),SITES.toilet(w,False);hi=SITES.toilet(w,True)
        for M,d in((hi,True),(mid,False),(col,False)):
            for n,x,y in SITES.TABLES:
                if n==w['name']:SITES.table(M,x,y,d,M is col)
            SITES.path_mesh(M) if w is SITES.WC[0] else None
        vh,th,mh=hi.done(o);a,b=w['ax'],w['bx'];atlas=Image.new('RGB',(1024,512));X,Y=w['L']/2+.95,w['W']/2+.95
        # draw the detailed building straight on from each side, and use those pictures on a plain box
        sides=[(a,-b,X,Y),(b,a,Y,X),(-a,b,X,Y),(-b,-a,Y,X)]
        for i,(u,n,hw,off) in enumerate(sides):
            im=Image.new('RGB',(1024,512),(86,92,66));dr=ImageDraw.Draw(im);T=[]
            for f,m in zip(th,mh):
                p=vh[f,:3];uu,dd,zz=p[:,:2]@u,p[:,:2]@n,p[:,2]
                nn=np.cross(p[1]-p[0],p[2]-p[0]);nn/=np.linalg.norm(nn)+1e-9
                if nn[:2]@n<=1e-3 or np.abs(uu).max()>hw+.5 or dd.max()>off+.6 or dd.min()<-off-.6:continue
                sh=.72+.28*max(0,nn@np.array([*(n*.7),.7]));T.append((dd.mean(),[((q/hw+1)*512,(1-z/3.7)*512) for q,z in zip(uu,zz)],tuple(int(v*sh) for v in COLR.get(m,(150,150,150)))))
            for _,q,c_ in sorted(T,key=lambda t:t[0]):dr.polygon(q,fill=c_)
            atlas.paste(im.resize((512,256),Image.LANCZOS),((i%2)*512,(i//2)*256))
            q=[[*(n*off*.93-u*hw),0],[*(n*off*.93+u*hw),0],[*(n*off*.93+u*hw),3.7 if i==0 else 2.62 if i==2 else 3.2],[*(n*off*.93-u*hw),3.7 if i==0 else 2.62 if i==2 else 3.2]];q=np.array(q)+o
            u0,v0=(i%2)*.5,1-(i//2)*.5;far.quad(q,'m1_site_'+w['name'],[(u0,v0-.5),(u0+.5,v0-.5),(u0+.5,v0-.5+.5*(q[2][2]-o[2])/3.7),(u0,v0-.5+.5*(q[2][2]-o[2])/3.7)])
        SITES.roof(far,o,a if 0 else sides[0][0],-sides[0][1],w['L'],w['W'],.9,2.62,3.6,'m1_roof')
        from dds import dds;os.makedirs('signs/tex',exist_ok=True);dds(f"signs/tex/m1_site_{w['name']}_b.color.dds",atlas)
        far=far.done(o);md=mid.done(o);r=radius(vh);emit(w['name'],'M1_signs',o,[(f'site_a{rnd(r,70)}',(vh,th,mh)),(f'site_a{rnd(r,260)}',md),('site_a2',far),('Colmesh-1',col.done(o))],'Collision Mesh',True,True);print(w['name'],'triangles',len(th),len(md[1]),len(far[1]))
dict(site=site_part,ground=ground_part,road=road_part,barrier=barrier_part,sign=sign_part)[PART]()
json.dump(dict(objs=objs,stats=stats),open(f'build_{PART}.json','w'));print(PART,json.dumps(stats));print(len(objs),'objects')
