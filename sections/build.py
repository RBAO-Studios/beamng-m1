import sys,os
from common import *
from dae import Mesh,write
from collections import defaultdict
from scipy.spatial import cKDTree
import terrain as TR,sites as SITES
import bores as BO
ROOT,PART=sys.argv[1:3];BASE=f'{ROOT}/levels/{LV}';SH=f'{BASE}/art/shapes' if not UNB else f'{ROOT}/levels/m1_unbroken/art/shapes/r{RID}';os.makedirs(SH,exist_ok=True)
import glob
for f in glob.glob(f"{SH}/{dict(ground='ground_',road='road_',barrier='barrier_',sign='sign_',site='rest_',town='town_')[PART]}*.dae")+(glob.glob(f'{SH}/skyline_*.dae')+glob.glob(f'{SH}/suburb_*.dae') if PART=='town' else [])+(glob.glob(f'{SH}/far_*.dae')+glob.glob(f'{SH}/water*.dae') if PART=='ground' else []):os.remove(f)
CS=512.;cell=lambda x,y:(int(np.floor(x/CS)),int(np.floor(y/CS)));cen=lambda k:np.array([(k[0]+.5)*CS,(k[1]+.5)*CS,0.])
NT,NP=6144.,64.;FT_=16384.                               # ground textures: size of a near one and its spare edge, size of a far one
rnd=lambda r,d:max(3,int(r*900/d))                     # detail size in pixels for a switch at d metres
radius=lambda v:float(np.linalg.norm(v[:,:3].max(0)-v[:,:3].min(0))/2)
nm=lambda p,*k:(p+''.join(f'_{q}' for q in k)).replace('-','m')
objs=[];stats=defaultdict(int);TEX=dict(near=set(),far=set())
def emit(name,group,k,meshes,coll,shadow=True,far=False):
    write(f'{SH}/{name}.dae',meshes);o=cen(k) if not far else k
    hi=meshes[0][1];stats[group+' visible triangles']+=len(hi[1])
    stats['solid triangles']+=(len(hi[1]) if coll=='Visible Mesh Final' else sum(len(d[1]) for n,d in meshes if n=='Colmesh-1') if coll!='None' else 0)
    objs.append(dict(name=name,group=group,pos=[float(q) for q in o],coll=coll,shadow=shadow))
def rows(c,s0,s1,tol,mx,breaks=()):      # lengths of road that may be drawn as one flat strip: at most tol off the real line
    st=c['st'];i0,i1=int(np.ceil(s0/st+1e-6)),int(np.floor(s1/st-1e-6));idx=np.arange(i0,i1+1);S=np.r_[s0,idx*st,s1];S=S[np.r_[True,np.diff(S)>.02]]
    Q=np.concatenate([at(c,S,-lp(c,'L',S)-lp(c,'sl',S)),at(c,S,0*S),at(c,S,lp(c,'R',S)+lp(c,'sr',S))],-1).reshape(len(S),3,3)
    f=c['fl'];d=c['drop']>.25;j=np.clip(np.round(S/st).astype(int),0,c['n']-1);ch=np.r_[False,(f[j][1:]!=f[j][:-1])|(d[j][1:]!=d[j][:-1])];hard=ch|np.r_[ch[1:],False];out=[S[0]];i=0;n=len(S);k=max(1,int(mx/st))
    while i<n-1:
        e=min(n-1,i+k);h=np.where(hard[i+1:e+1])[0]
        if len(h):e=i+1+h[0]
        while e>i+1:
            t=((S[i+1:e]-S[i])/(S[e]-S[i]))[:,None,None]
            if np.abs(Q[i]+(Q[e]-Q[i])*t-Q[i+1:e]).max()<=tol:break
            e=i+max(1,(e-i)*2//3)
        out.append(S[e]);i=e
    if len(breaks):
        out=np.array(sorted(set(out)|{b for b in breaks if s0<b<s1}));keep=[out[0]]
        for q in out[1:]:
            if q-keep[-1]>.02:keep.append(q)
        out=keep
    return np.array(out)
def ground_part():
    global P,N,t
    # ---------------------------------------------------------------- ground
    z=np.load(W+('terrain_u.npz' if UNB else 'terrain.npz'));P,N,t=z['P'].copy(),z['N'],z['t'].astype(np.int64)
    if UNB:                                # only this section's side of the lines where sections meet
        for p,d,side in seams():
            al=((P[:,:2]-p)@d)*side;ct_=al[t].mean(1);cross=(al[t].min(1)<-.02)&(al[t].max(1)>.02);l_=np.abs((P[t].mean(1)[:,:2]-p)@np.array([-d[1],d[0]]));print('triangles across the seam',int((cross&(l_<11000)).sum()),'nearest to the road',l_[cross].min() if cross.any() else None);t=t[ct_>0]
    A,B,C=(P[t[:,i]] for i in range(3));fn=np.cross(B-A,C-A);fn/=np.linalg.norm(fn,axis=1)[:,None];ct=(A+B+C)/3;dr,_=TR.RT.query(ct[:,:2])
    # rock faces: a smooth 'steepness' value per point, with triangles cut along its zero line so the edge is a clean curve
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    nv=len(P);E=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);G=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr();G.data[:]=1;deg=np.asarray(G.sum(1)).ravel()
    f=N[:,2].copy()
    for _ in range(3):f=.5*f+.5*(G@f)/deg
    dv,_=TR.RT.query(P[:,:2]);f=.80-f-np.clip((dv-90)/40,0,1)*.6;pos=f>0
    H=G.multiply(pos[:,None]).multiply(pos[None]).tocsr();nc,lab=connected_components(H,directed=False);area=np.linalg.norm(np.cross(B-A,C-A),axis=1)/2;va=np.zeros(nv)
    for q in range(3):np.add.at(va,t[:,q],area/3)
    f[pos&(np.bincount(lab,va,nc)[lab]<=1100)]*=-1;f[np.abs(f)<.004]=-.004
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
    keep=~BO.blocks(A,B,C)
    if not keep.all():print('taken out at tunnel mouths',int((~keep).sum()));t,rock,fn,ct,dr=t[keep],rock[keep],fn[keep],ct[keep],dr[keep]
    kk=np.floor(ct[:,:2]/CS).astype(int);near=TR.RT.query((kk+.5)*CS)[0]<TR.NEAR_D+180
    def ground_piece(idx,o,far):
        m=Mesh();r=rock[idx];w=idx[~r]
        if len(w):
            sz=FT_ if far else NT;q=tuple(int(np.floor(v/sz)) for v in o[:2]);TEX['far' if far else 'near'].add(q);pad=0 if far else NP;u,inv=np.unique(t[w],return_inverse=True);uv=(P[u,:2]-np.array(q)*sz+pad)/(sz+2*pad)
            m.add(np.c_[P[u],N[u],uv],inv.reshape(-1,3),nm(f'm1_f{RID}' if far else f'm1_g{RID}',*q))
        w=idx[r];ax=np.abs(fn[w,0])>np.abs(fn[w,1])
        for a in(0,1):
            q=w[ax==bool(a)]
            if len(q):u,inv=np.unique(t[q],return_inverse=True);h=P[u,1 if a else 0];m.add(np.c_[P[u],N[u],(h-o[1 if a else 0])/24,P[u,2]/12],inv.reshape(-1,3),'m1_rock')
        return m.done(o)
    def split(mask,size):
        w=np.where(mask)[0];k=np.floor(ct[w,:2]/size).astype(int);o=np.lexsort(k.T);w,k=w[o],k[o];cutp=np.where(np.any(np.diff(k,axis=0),axis=1))[0]+1
        return [(tuple(k[a].tolist()),w[a:b]) for a,b in zip(np.r_[0,cutp],np.r_[cutp,len(w)]) if b>a]
    def pieces(k,ix,size,pre,group,coll,far):       # more than a shape can hold: cut into quarters
        if len(ix)<=30000:o=np.array([(k[0]+.5)*size,(k[1]+.5)*size,0]);emit(nm(pre,int(size),*k),group,o,[(pre+'_a2',ground_piece(ix,o,far))],coll,not far,True);return
        q=np.floor(ct[ix,:2]/(size/2)).astype(int)
        for u in np.unique(q,axis=0):pieces(tuple(u.tolist()),ix[(q==u).all(1)],size/2,pre,group,coll,far)
    big=0
    for k,ix in split(near,CS):pieces(k,ix,CS,'ground','M1_ground','Visible Mesh Final',False);big=max(big,len(ix))
    print('largest ground piece',big)
    for k,ix in split(~near,4096.):pieces(k,ix,4096.,'far','M1_far','None',True)
    LOW=[at(c,q_,0*q_)[:,:2] for c,a,b in TR.NEAR for q_ in [np.arange(a,b,4.)] if len(q_)];LZ=[lp(c,'h',np.arange(a,b,4.)) for c,a,b in TR.NEAR if len(np.arange(a,b,4.))];LOW=np.concatenate(LOW)[np.concatenate(LZ)<.9]   # roads below the sea: no water there
    def sea(x,y,z):
        if len(LOW) and np.hypot(*np.maximum(np.abs(LOW-[x+z/2,y+z/2])-z/2,0).T).min()<34:
            if z>20:[sea(x+i*z/2,y+j*z/2,z/2) for i in(0,1) for j in(0,1)]
            return
        w.quad([[x,y,-.3],[x+z,y,-.3],[x+z,y+z,-.3],[x,y+z,-.3]],'m1_water')
    w=Mesh();lo=np.floor(P[:,:2].min(0)/2048);hi=np.ceil(P[:,:2].max(0)/2048)
    for a in range(int(lo[0]),int(hi[0])):
        for b in range(int(lo[1]),int(hi[1])):
            if TR.RT.query([(a+.5)*2048,(b+.5)*2048])[0]<TR.WIDE+1500:sea(a*2048.,b*2048.,2048.)
    emit('water','M1_far',np.zeros(3),[('water_a2',w.done())],'None',False,True)
    json.dump({k:sorted(v) for k,v in TEX.items()},open(W+('ground_tex_u.json' if UNB else 'ground_tex.json'),'w'))
def road_part():
    # ---------------------------------------------------------------- roads: paint is cut into the surface, so nothing overlaps
    HI,LO,COL=(defaultdict(Mesh) for _ in range(3));lw=[.075,.065,.1,.5]
    lines=defaultdict(list)
    for l in I['lines']:lines[l[0]].append(l)
    V=lambda c,s:min(c['n']-1,int(round(s/c['st'])))
    def strip(M,c,s,e,lats,mats,dhs):          # one length of road; lats give (start,end) offsets of each long edge
        ps=[[at(c,x,l,d) for l,d in zip(L,dh)] for x,L,dh in((s,lats[0],dhs[0]),(e,lats[1],dhs[1]))]
        if c['id']>1 and (w_:=close(c))[max(0,int(s/c['st'])-1):int(e/c['st'])+2].any():ps=under_main(ps)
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
    MS=[];MG=[]
    for c,a,b in TR.NEAR[:2]:
        for f in np.linspace(0,1,17):
            q=np.arange(a,b,1.);p=at(c,q,(-lp(c,'L',q)-lp(c,'sl',q)+.05)*(1-f)+(lp(c,'R',q)+lp(c,'sr',q)-.05)*f);g=(at(c,q+1,0*q)[:,2]-at(c,q-1,0*q)[:,2])/2;nx,ny=lp(c,'nx',q),lp(c,'ny',q);cf=lp(c,'cf',q);MS.append(p);MG.append(np.c_[nx*cf-ny*g,ny*cf+nx*g])
    MS,MG=np.concatenate(MS),np.concatenate(MG);MT=cKDTree(MS[:,:2])
    def onmain(p):                          # a ramp's gravel edge must not lie on the motorway lanes
        d,j=MT.query(p[:2],distance_upper_bound=.8);return np.isfinite(d) and abs(MS[j,2]-p[2])<.7
    def under_main(P):                      # side roads that lie on the motorway's own surface go just below it
        P=np.array(P,float);S_=P.shape;P=P.reshape(-1,3);d,j=MT.query(P[:,:2],distance_upper_bound=.72);k=np.where(np.isfinite(d))[0];j=j[k];z=MS[j,2]+((P[k,:2]-MS[j,:2])*MG[j]).sum(1);w=np.abs(z-P[k,2])<.8;P[k[w],2]=np.minimum(P[k[w],2],z[w]-.02);return P.reshape(S_)
    CL={}
    def close(c):                           # stations of a side road near the motorway
        if c['id'] not in CL:d=MT.query(np.c_[c['x'],c['y']],distance_upper_bound=22)[0];w=np.isfinite(d);w[1:]|=w[:-1].copy();w[:-1]|=w[1:].copy();CL[c['id']]=w
        return CL[c['id']]
    TOL=lambda c:.014 if c['cls'] else .035
    SINK=lambda c,i0:(-.055 if c['id'] in(3972,3973) else -.03) if c['cls']==1 and c['fl'][i0]&12 else 0
    for c,s0,s1 in TR.NEAR:
        st=c['st'];ls=[l for l in lines[c['id']] if l[5]>s0 and l[4]<s1];br=set()
        for l in ls:
            for q in(l[4],l[5]):
                if s0<q<s1:br.add(q)
            if l[1] in(1,2) and c['cls']:
                PP,DD=(12,3) if l[1]==1 else (4,1);k=np.arange(np.floor(s0/PP),np.ceil(s1/PP)+1)*PP
                for q in np.r_[k,k+DD]:
                    if max(s0,l[4])<q<min(s1,l[5]):br.add(float(q))
        if len(chunk:=[x for x in SITES.BAYS if x[0]==c['id']]):br|={v for x in chunk for v in(x[2],x[3])}
        br=rows(c,s0,s1,TOL(c),24.,br)
        for s,e in zip(br[:-1],br[1:]):
            mid=(s+e)/2;i0=V(c,mid);sink=SINK(c,i0);pave='m1_concrete' if c['fl'][i0]&16 else 'm1_asphalt'
            if not c['cls'] and onmain(at(c,mid,0.)):continue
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
            if e<br[-1]-.2:strip(HI[key],c,e-.12,e+.12,[ends[1]]*2,[pave],[[sink-.012]*2]*2)
        def edges(Ms,s,e,mid,i0,E,key):
            for side in(-1,1):
                if SITES.covers(c['id'],side,mid) or c['id']>1 and onmain(at(c,mid,side*(abs((E[0][0 if side<0 else 1]+E[1][0 if side<0 else 1])/2)+.6))):continue
                j=0 if side<0 else 1;m,ea=edge(c,s,side,i0);w=[[E[k][j]+side*a for a,_ in ea] for k in(0,1)];dh=[[d for _,d in ea]]*2
                if side<0:w=[x[::-1] for x in w];dh=[x[::-1] for x in dh]
                for M in Ms:strip(M[key],c,s,e,w,[m,m],dh)
        for g,Ms,ns in((rows(c,s0,s1,TOL(c),24.,[v for x in chunk for v in(x[2],x[3])]),(HI,COL),3),(rows(c,s0,s1,.08,48.,[v for x in chunk for v in(x[2],x[3])]),(LO,),2)):
            for s,e in zip(g[:-1],g[1:]):
                if not c['cls'] and onmain(at(c,(s+e)/2,0.)):continue
                mid=(s+e)/2;i0=V(c,mid);sink=SINK(c,i0);pave='m1_concrete' if c['fl'][i0]&16 else 'm1_asphalt';p=at(c,mid,0.);key=cell(p[0],p[1]);E=[(-lp(c,'L',x)-lp(c,'sl',x),lp(c,'R',x)+lp(c,'sr',x)) for x in(s,e)]
                strip(Ms[-1][key],c,s,e,[np.linspace(*x,ns) for x in E],[pave]*(ns-1),[[sink]*ns]*2);edges(Ms,s,e,mid,i0,E,key)
    def pave(q,m,det):
        p=np.mean(q,0);k=cell(*p[:2]);uv=[(x[0]/7,x[1]/14) for x in np.array(q)[:,:2]-np.floor(p[:2]/14)*14] if m=='m1_asphalt' else [(x[0]/4,x[1]/4) for x in np.array(q)[:,:2]-np.floor(p[:2]/4)*4]
        for M,ok in((HI,det==1),(LO,det==2),(COL,det==2)):
            if ok:M[k].quad(q,m,uv)
    SITES.bays(pave)
    import areas as AR
    def tri(p,m,det):
        k=cell(*p.mean(0)[:2]);n=np.cross(p[1]-p[0],p[2]-p[0]);n=n/(np.linalg.norm(n)+1e-9);t=(14,14) if m=='m1_asphalt' else (4,4);uv=(p[:,:2]-np.floor(p[0,:2]/t)*t)/t
        for M in((HI,) if det else (HI,LO,COL)):M[k].add(np.c_[p,np.tile(n,(3,1)),uv],[[0,1,2]],m)
    AR.meshes(tri);stats['rest areas and service centres']=len(AR.SITES)
    near_ids={c['id'] for c,_,_ in TR.NEAR}
    for ci,oi,sd,s,so,end in I['gore']:         # small paved wedge where a ramp leaves
        if ci not in near_ids or oi not in near_ids:continue
        c,o=chains[ci],chains[oi]
        ram=lambda ds,k:at(c,max(0,s+ds),lp(c,'R',max(0,s+ds))+k if sd>0 else -lp(c,'L',max(0,s+ds))-k,-.022);mn=lambda ds,k:at(o,so+ds,-lp(o,'L',so+ds)-k if sd>0 else lp(o,'R',so+ds)+k,-.022)
        q=[ram(-.2,-.3),ram(6.3,-.3),mn(6.3,-.3),mn(-.2,-.3)];
        if max(abs(q[0][2]-q[3][2]),abs(q[1][2]-q[2][2]))>.6:continue      # one road passes over the other here
        n=np.cross(q[2]-q[0],q[3]-q[1])[2];q=q if n>0 else q[::-1];key=cell(*q[0][:2])
        if key in HI:
            for M in(HI[key],LO[key],COL[key]):M.quad(q,'m1_asphalt',[(p[0]%7/7,p[1]%14/14) for p in q])
    def paint(c,s,poly):                    # arrows and stop lines lie just above the road, close up only
        P_=[at(c,min(length(c),max(0,s+ds)),la,.012) for ds,la in poly];k=cell(*P_[0][:2]);p=np.array(P_)
        if k not in HI:return
        for i in range(1,len(p)-1):
            t=p[[0,i,i+1]];n=np.cross(t[1]-t[0],t[2]-t[0]);t=t if n[2]>0 else t[::-1];n=n if n[2]>0 else -n;n=n/(np.linalg.norm(n)+1e-9);HI[k].add(np.c_[t,np.tile(n,(3,1)),np.zeros((3,2))],[[0,1,2]],'m1_line')
    rng={c['id']:(a,b) for c,a,b in TR.NEAR};inr=lambda ci,s:ci in rng and rng[ci][0]<s<rng[ci][1]
    for ci,t,s,la in I['arrows']:
        if inr(ci,s):
            d=1 if t=='M' else -1;c=chains[ci];stats['arrows']+=1
            paint(c,s,[(0,la-d*.5-.09),(0,la-d*.5+.09),(4.3,la+d*.25+.09),(4.3,la+d*.25-.09)]);paint(c,s,[(3.9,la+d*.25-.5),(3.9,la+d*.25+.5),(6.4,la+d*.75)])
    for ci,s,*ab in I['stops']:
        if inr(ci,s):
            c=chains[ci];stats['stop lines']+=1
            if not ab:l,q=-lp(c,'L',s),lp(c,'R',s);paint(c,s,[(0,l),(0,q),(.4,q),(.4,l)])
            else:
                for o in(0,.45):
                    for x in np.arange(ab[0],ab[1]-.2,1.2):paint(c,s-.4,[(o,x),(o,min(ab[1],x+.6)),(o+.3,min(ab[1],x+.6)),(o+.3,x)])
    BO.lining(HI,LO,COL,cell,lambda x,y:ground0(np.array(x),np.array(y)),stats)
    for k in set(HI)|set(LO):
        h,l,cc=(M[k].done(cen(k)) for M in(HI,LO,COL));h=h or l;r=radius(h[0]);a=rnd(r,1000+r)
        emit(f'road_{k[0]}_{k[1]}'.replace('-','m'),'M1_road',k,[(f'road_a{a}',h),('road_a2',l or h)]+([('Colmesh-1',cc)] if cc else []),'Collision Mesh' if cc else 'None')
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
    import areas as AR
    rng={c['id']:(a,b) for c,a,b in TR.NEAR};bars=[]
    for ci,ty,side,o,a,b in I['bars']:
        if ci in rng:
            a,b=max(a,rng[ci][0]),min(b,rng[ci][1])
            if b-a<=1:continue
            q=np.arange(a,b+.5,1.);c=chains[ci];p=at(c,q,side*(lp(c,'L' if side<0 else 'R',q)+lp(c,'sl' if side<0 else 'sr',q)+.4));out=~AR.inside(p[:,0],p[:,1],.6) if ty!=1 else np.ones(len(q),bool)   # openings where a rest area joins
            for g in np.split(np.arange(len(q)),np.where(np.diff(out.astype(int)))[0]+1):
                if out[g[0]] and len(g)>2:bars.append((ci,ty,side,o,float(q[g[0]]),float(min(b,q[g[-1]]))))
    KIND={0:'W-beam guardrail',1:'concrete median',2:'bridge parapet',3:'wire rope'}
    for ci,ty,side,o,a,b in bars:
        c=chains[ci];stats[KIND[ty]+' m']+=int(b-a);mat='m1_steel' if ty in(0,3) else 'm1_concrete';S=rows(c,a,b,.03,16.);n=len(S)-1;LA,DH=[],[]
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
                for s in np.arange(np.ceil((S[i]-a)/4-1e-6)*4+a,S[i+1]-1e-6,4.):
                    tt=(s-S[i])/(S[i+1]-S[i]);q=at(c,s,LA[i]+(LA[i+1]-LA[i])*tt+(side*.12 if ty==0 else 0));k=cell(*q[:2]);ux,uy=lp(c,'nx',s),lp(c,'ny',s);box(HI[k],q[0],q[1],q[2]-.5,q[2]+(.72 if ty==0 else .92),ux,uy,.06,.05,'m1_steel' if ty==0 else 'm1_post')
    again=set()
    for c,s in [(c,x) for c,a,b in TR.NEAR[:2] for x in(a+1.5,b-1.5)]+BO.ends():                    # wall across each carriageway where the section stops
        A,B=(at(c,s,x) for x in(-float(lp(c,'L',s)+lp(c,'sl',s)),float(lp(c,'R',s)+lp(c,'sr',s))));m=(A+B)/2;u=(B-A)[:2]/np.hypot(*(B-A)[:2]);k=cell(*m[:2])
        if UNB and any(np.hypot(*(m[:2]-p_))<1500 for p_,_d,_s in seams()):again.add(k);continue   # the unbroken road goes on here: no wall, and only these pieces are written again
        for M in(HI[k],LO[k],COL[k]):box(M,m[0],m[1],m[2]-.5,m[2]+1.1,u[0],u[1],np.hypot(*(B-A)[:2])/2,.3,'m1_concrete')
        if RID>1 and RID==len(REGIONS) and (s>S1-60 if c is chains[0] else c is chains[1] and s<60):   # red and white boards along the top at the northern end
            w_=np.hypot(*(B-A)[:2]);n_=int(round(w_/1.2));v_=np.array([-u[1],u[0]])
            for i in range(n_):
                q=m[:2]+u*((i+.5)/n_-.5)*w_;zz=A[2]+(B[2]-A[2])*(i+.5)/n_
                for M in(HI[k],LO[k]):box(M,q[0],q[1],zz+1.1,zz+1.75,u[0],u[1],w_/n_/2,.06,('m1_red','m1_post')[i%2]);box(M,q[0],q[1],zz+.35,zz+.9,u[0],u[1],w_/n_/2,.33,('m1_post','m1_red')[i%2])
    for ci,s0,s1,*tall in I['bridges']:
        if ci not in rng or s1<rng[ci][0] or s0>rng[ci][1]:continue
        c=chains[ci];gw=tall[0] if tall and isinstance(tall[0][0],(list,tuple)) else None;n=max(1,int(np.ceil((s1-s0)/(5 if gw else 8))));S=np.linspace(max(0,s0),min(s1,(c['n']-1)*c['st']),n+1);stats['bridge decks']+=1
        def sec(s):
            dp=4.6+max(t_[1]*max(0,1-abs(s-t_[0])/126)**2 for t_ in gw) if gw else 1.75;ins=3.1 if gw else 1.6     # Gateway Bridge: the box gets deeper over the two river piers
            a=-float(lp(c,'L',s)+lp(c,'sl',s))-.72;b=float(lp(c,'R',s)+lp(c,'sr',s))+.72;return np.array([at(c,s,l,d) for l,d in((a,-.03),(a,-.55),(a+ins-.5,-.75),(a+ins,-dp),(b-ins,-dp),(b-ins+.5,-.75),(b,-.55),(b,-.03))])
        for i in range(n):
            k=cell(*at(c,(S[i]+S[i+1])/2,0.)[:2]);A,B=sec(S[i]),sec(S[i+1])
            for M in(HI[k],LO[k]):extrude(M,A,B,'m1_concrete',True,(0,S[i+1]-S[i]))
        if gw:                             # tall picket screen on the outer edge
            l_=lambda s:-float(lp(c,'L',s)+lp(c,'sl',s))-.5;stats['bridge screen m']+=int(s1-s0)
            for s in np.arange(s0+5,s1-1,1.):
                P0,P1,P2,P3=at(c,s,l_(s),1),at(c,s+.09,l_(s),1),at(c,s+.09,l_(s)-.25,3.1),at(c,s,l_(s)-.25,3.1);k=cell(*P0[:2]);q=[P0,P1,P2,P3];HI[k].quad(q,'m1_steel');HI[k].quad(q[::-1],'m1_steel')
            for s in np.arange(s0+5,s1-5,5.):
                for z in(1.25,2.9):
                    f_=lambda x,y:at(c,x,l_(x)-(z-1)*.12,y);q=[f_(s,z),f_(s+5,z),f_(s+5,z+.07),f_(s,z+.07)];k=cell(*q[0][:2])
                    for M in(HI[k],LO[k]):M.quad(q,'m1_steel');M.quad(q[::-1],'m1_steel')
    for x,y,h,b,nx,ny,L,R,big in I['piers']:
        x-=CX;y-=CY
        if TR.RT.query([x,y])[0]>500:continue
        w=(L+R)/2;m=(R-L)/2;cx,cy=x+nx*m,y+ny*m;k=cell(x,y);stats['bridge piers']+=1
        if big>1:                          # Gateway Bridge: twin blades on a big footing in the river, single ones on land
            riv=big>5
            for M in(HI[k],LO[k],COL[k]):
                for q in((-3.6,3.6) if riv else (0,)):box(M,cx-ny*q,cy+nx*q,b-3,h-big,nx,ny,w*(.56 if riv else .5),1.25 if riv else 1.5,'m1_concrete')
                box(M,cx,cy,b-4,max(b+2,2.6) if riv else b+.8,nx,ny,w*(.95 if riv else .7),8 if riv else 3.6,'m1_concrete')
            continue
        for M in(HI[k],LO[k]):
            box(M,cx,cy,h-2.9,h-1.7,nx,ny,w*.92,.8,'m1_concrete',True)
            for q in((-.55,.55) if w>6 else (0,)):box(M,cx+nx*w*q,cy+ny*w*q,b-2,h-2.8,nx,ny,.9 if w>6 else 1.1,.6,'m1_concrete')
        for q in((-.55,.55) if w>6 else (0,)):box(COL[k],cx+nx*w*q,cy+ny*w*q,b-2,h-2.8,nx,ny,.9 if w>6 else 1.1,.6,'m1_concrete')   # solid as drawn: a wider block hit cars in the next lane (see pierfix.py)
        box(COL[k],cx,cy,h-2.9,h-1.7,nx,ny,w*.92,.8,'m1_concrete',True)
    for x,y,h,a in I['posts']:
        x-=CX;y-=CY
        if TR.RT.query([x,y])[0]>60 or SITES.in_bays(x,y) or AR.inside(x,y):continue
        k=cell(x,y);stats['guide posts']+=1;u=(np.cos(a),np.sin(a));box(HI[k],x,y,h-.3,h+1,*u,.05,.025,'m1_post');box(HI[k],x,y,h+.75,h+.89,*u,.0375,.035,'m1_red')
    for x,y,h,a,gz in I['lights']:
        x-=CX;y-=CY
        if TR.RT.query([x,y])[0]>500:continue
        k=cell(x,y);stats['street lights']+=1;u=(np.cos(a),np.sin(a));gh=min(h,gz);base=h-1 if h-gh>4 else gh-.3
        for M in(HI[k],LO[k]):box(M,x,y,base,h+11.2,*u,.09,.09,'m1_steel')
        box(HI[k],x-u[0]*1.3,y-u[1]*1.3,h+11.1,h+11.22,*u,1.35,.05,'m1_steel',True);box(HI[k],x-u[0]*2.9,y-u[1]*2.9,h+11.,h+11.18,*u,.42,.15,'m1_steel',True);box(COL[k],x,y,base,h+4,*u,.12,.12,'m1_steel')
    for k in set(HI)|set(LO):
        if k not in HI:HI[k]=LO[k]
        h,l,cc=(M[k].done(cen(k)) if k in M else None for M in(HI,LO,COL))
        ms=[(f'barrier_a{rnd(radius(h[0]),260+radius(h[0]))}',h)]+([('barrier_a2',l)] if l else [])+([('Colmesh-1',cc)] if cc else [])
        if UNB and k not in again:continue
        emit(f'barrier_{k[0]}_{k[1]}'.replace('-','m'),'M1_barriers',k,ms,'Collision Mesh' if cc else 'None')
def sign_part():
    # ---------------------------------------------------------------- signs: faces from sign_tex.py, posts and heights as in the three.js model
    S=[s for s in I['signs'] if TR.RT.query([s['x']-CX,s['y']-CY])[0]<450]+SITES.sign_list();F={(f['k'],json.dumps(f.get('t'))):f for f in json.load(open('signs/shapes.json'))};seen=set();V=defaultdict(Mesh);COL=defaultdict(Mesh);rep=[]
    g1=lambda x,y:float(ground(np.array([x]),np.array([y]))[0])
    def box(M,x,y,z0,z1,ux,uy,hu,hv,mat):
        c=[(x+ux*hu*a-uy*hv*b,y+uy*hu*a+ux*hv*b) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
        for k in range(4):
            p,q=c[k],c[(k+1)%4];M.quad([[*p,z0],[*q,z0],[*q,z1],[*p,z1]],mat)
        M.quad([[*q,z1] for q in c],mat)
    def beam(M,p,q,r,mat='m1_steel'):
        p,q=np.array(p,float),np.array(q,float);d=q-p;l=np.linalg.norm(d)
        if l<1e-3:return
        d/=l;a=np.cross(d,[0,0,1.] if abs(d[2])<.95 else [1.,0,0]);a/=np.linalg.norm(a);b_=np.cross(d,a);k=[a*r+b_*r,-a*r+b_*r,-a*r-b_*r,a*r-b_*r]
        for i in range(4):M.quad([p+k[i],p+k[(i+1)%4],q+k[(i+1)%4],q+k[i]][::-1],mat)
    def face(key,k,t,c,d,lift=0.):              # a sign face centred at c, seen from direction d
        f=F[(k,json.dumps(t))];w,h=f['fw'],f['fh'];d=np.array(d)/np.hypot(*d);R=np.array([-d[1],d[0]])
        for poly in f['polys']:
            P=np.array([[*(np.array(c[:2])+R*(u-.5)*w),c[2]+(.5-v)*h] for u,v in poly]);uv=np.array(poly);uv[:,1]=1-uv[:,1];n_=len(poly);V[key].add(np.c_[P,np.tile([d[0],d[1],0],(n_,1)),uv],[[0,i,i+1] for i in range(1,n_-1)],f['mat'])
    import sign_check as SC
    def on_road(c,n,w,H):                       # how far a sign's posts or its low board reach into any road
        m=1 if w<1.3 else 2 if w<3.6 else 3;h=[SC.on(c+n*(0 if m==1 else (i/(m-1)-.5)*w*.66),H-2.5,H+5.,-.12) for i in range(m)]+[SC.on(c+n*v*w,H-1.,H+5.,.25) for v in(-.5,.5)];return max([x[0]+.13 for x in h if x],default=0)
    def hides(c,d,w,z0,z1):                     # does a sign here stand close before or behind another one that looks the same way
        d=np.array(d)/np.hypot(*d);r=np.array([-d[1],d[0]])
        for g in rep:
            v=np.array(g['c'][:2])-c
            if abs(v[0])<32 and abs(v[1])<32 and d@g['d'][:2]>.8 and abs(v@d)<26 and (g['w']+w)/2-abs(v@r)>.1 and min(z1,g['c'][2]+g['h']/2)-max(z0,g['c'][2]-g['h']/2)>.1:return True
        return False
    def cant_post(s,p,n,H):                     # the post of an overhead sign stands on no road: further out, or a little before or after
        if not on_road(p+n*1.7,n,.5,H):return p,n,H,1.7
        ch=chains[s['c']];sg=1 if n@[lp(ch,'nx',s['s']),lp(ch,'ny',s['s'])]>0 else -1;best=None
        for ds in np.arange(-150,61,5.):
            sb=s['s']+ds
            if not 1<sb<length(ch)-1:continue
            u_=np.array([lp(ch,'nx',sb),lp(ch,'ny',sb)]);u_=sg*u_/np.hypot(*u_);q0=at(ch,sb,sg*float(lp(ch,'R' if sg>0 else 'L',sb)+lp(ch,'sr' if sg>0 else 'sl',sb)))
            for o in np.arange(1.,9.,.5):
                cost=abs(o-1.7)*3+.15*abs(ds)
                if (best is None or cost<best[0]) and not on_road(q0[:2]+u_*o,u_,.5,float(q0[2])):best=(cost,q0[:2],u_,float(q0[2]),o)
        if best is None:print('overhead post on a road',s['k'],s['c'],round(s['s']));return p,n,H,1.7
        stats['overhead posts moved']+=1;return best[1:]
    def kit(s):                                 # overhead equipment made of several faces
        x,y,H=s['x']-CX,s['y']-CY,s['h'];n=np.array([s['nx'],s['ny']]);t=np.array([s['tx'],s['ty']]);T=s['t'];qL,qR=-T['e'],T['e2'];key=cell(x,y)
        A=lambda q,d,z:np.array([x-n[0]*(q+T['e'])+t[0]*d,y-n[1]*(q+T['e'])+t[1]*d,H+z]);low=lambda q,d:min(g1(*A(q,d,0)[:2])-H,0)-.5
        def crate(q,d,z0,z1,hq,hd,mat='m1_dark'):p=A(q,d,0);box(V[key],p[0],p[1],H+z0,H+z1,n[0],n[1],hq,hd,mat)
        def limit(q,d,z):crate(q,d+.16,z-.575,z+.575,.575,.14);face(key,'vsl',T['lim'],A(q,d,z),-t)
        if s['m']=='tgan':
            a,b=qL-1.1,qR+1.
            for q in(a,b):
                for d in(-.6,.6):beam(V[key],A(q,d,low(q,d)),A(q,d,9.65),.15);beam(COL[key],A(q,d,low(q,d)),A(q,d,3),.15)
            m=8
            for d in(-.6,.6):
                for z in(7.5,9.5):beam(V[key],A(a-.3,d,z),A(b+.3,d,z),.085)
                for i in range(m):u,w=a+(b-a)*i/m,a+(b-a)*(i+1)/m;beam(V[key],A(u,d,7.5),A(u,d,9.5),.05);beam(V[key],A(u,d,9.5 if i&1 else 7.5),A(w,d,7.5 if i&1 else 9.5),.045)
            crate(0,-.78,7.42,9.42,3.2,.16);face(key,'ledm',T['msg'],A(0,-.97,8.42),-t)
            for q in(-1.75,1.75):limit(q,-.8,6.62)
        elif s['m']=='qgan':                       # Queensland truss gantry: boards over the lanes
            a,b=qL-1.3,qR+.9;z0,z1=6.4,7.9;m=max(6,round((b-a)/1.7))
            for q in(a,b):
                for d in(-.55,.55):beam(V[key],A(q,d,low(q,d)),A(q,d,z1+.1),.15);beam(COL[key],A(q,d,low(q,d)),A(q,d,3),.15)
            for d in(-.55,.55):
                for z in(z0,z1):beam(V[key],A(a-.2,d,z),A(b+.2,d,z),.085)
                for i in range(m):beam(V[key],A(a+(b-a)*i/m,d,z1 if i&1 else z0),A(a+(b-a)*(i+1)/m,d,z0 if i&1 else z1),.05)
            if T['lim']:
                for q in T['lc']:limit(q,-.75,z0+.75)
            if T['g']:
                f=F[('qgf',json.dumps(T['g']))];c=(T['lc'][0]+T['lc'][-1])/2;z=(z1+.25 if T['lim'] else z0-.1)+f['fh']/2;face(key,'qgf',T['g'],A(c,-.8,z),-t);crate(c,-.68,z-f['fh']*.36,z+f['fh']*.36,f['fw']*.46,.05)
                for q in(-f['fw']*.3,f['fw']*.3):beam(V[key],A(c+q,-.5,z0),A(c+q,-.5,z+f['fh']*.3),.06)
        elif s['m']=='vgan':
            p0=A(qL-1.2,0,0)[:2];p1=np.array([T['x2']-CX,T['y2']-CY]);m=12;base=max(0,T['h2']-H);P=lambda u,dz:np.array([*(p0+(p1-p0)*u),H+base+6.75+1.05*np.sin(np.pi*u)+dz])
            for p in(p0,p1):beam(V[key],[*p,min(g1(*p),H)-.6],[*p,H+base+8.35],.23);beam(COL[key],[*p,min(g1(*p),H)-.6],[*p,H+3],.23)
            for dz in(0,1.45):
                for i in range(m):beam(V[key],P(i/m,dz),P((i+1)/m,dz),.13)
            for x_,y_,dr in T['at']:
                e=np.array([x_-CX,y_-CY]);u=((e-p0)@(p1-p0))/((p1-p0)@(p1-p0));c=P(u,.725);box(V[key],c[0],c[1],c[2]-.575,c[2]+.575,n[0],n[1],.575,.14,'m1_dark');face(key,'vsl',T['lim'],[*(c[:2]-t*.17*dr),c[2]],-t*dr)
        elif s['m']=='tsig':
            q=qL-1.3;pts=[(q,low(q,0)),(q,5.6),(q+.25,6.35),(q+.85,6.85),(q+1.7,7.05),(2.15,7.3)]
            for i in range(5):beam(V[key],A(pts[i][0],0,pts[i][1]),A(pts[i+1][0],0,pts[i+1][1]),.1 if i else .14)
            beam(COL[key],A(q,0,low(q,0)),A(q,0,3),.14)
            for l in(-1.75,1.75):crate(l,-.12,6.,7.3,.28,.1);face(key,'lamps3',0,A(l,-.24,6.65),-t)
        elif s['m']=='tins':
            if T.get('msg'):crate(0,.14,6.1,6.74,1.75,.1);face(key,'leds',T['msg'],A(0,0,6.42),-t)
            else:
                z_=5.38 if T.get('flat') else 7.26
                for l in(-1.75,1.75):
                    if not T.get('flat'):limit(l,0,6.12)
                    crate(l,.1,z_-.26,z_+.26,.26,.08);face(key,'larr',0,A(l,0,z_),-t)
        elif s['m']=='portb':crate(0,-4.9,6.35,8.,3.2,.16);face(key,'ledm',T['msg'],A(0,-5.08,7.2),-t)
        elif s['m']=='crown':face(key,'crownp',0,A((qR+qL)/2,-5.17,8.72),-t)
        stats['overhead units']+=1
    S.sort(key=lambda s:(s['m'] not in('cant','gantry','plate'),-F[(s['k'],json.dumps(s.get('t')))]['fw'] if (s['k'],json.dumps(s.get('t'))) in F else 0))   # big ones first, small ones give way
    for s in S:
        posts=None
        if (s['x'],s['y'],s['m'],s.get('up'))in seen:print('two signs in one place, kept the first',s['k'],s['s']);continue
        seen.add((s['x'],s['y'],s['m'],s.get('up')))
        if s['m'] in('tgan','vgan','tsig','tins','crown','portb','qgan'):kit(s);continue
        f=F[(s['k'],json.dumps(s.get('t')))];w,h=f['fw'],f['fh'];x,y=s['x']-CX,s['y']-CY;n=np.array([s['nx'],s['ny']]);t=np.array([s['tx'],s['ty']]);H=s['h'];p=np.array([x,y]);key=cell(x,y)
        if s['m']=='plate':
            if RID>=13 and max(on_road(p+n*o_,n,.3,H) for o_ in(0,.15))>.5:stats['signs left out']+=1;continue
            c=p;bot=H-.75;d=n
        elif s['m'] in('cant','gantry'):
            hb=F[('sb_cx','null')]['fh']+.12;d=-t;big=True
            if s['m']=='cant':
                p,n,H,po=cant_post(s,p,n,H);d=-np.array([-n[1],n[0]])*np.sign(np.array([-n[1],n[0]])@t);key=cell(*p);posts=[] if s.get('up') else [list(map(float,p+n*po))];c=p-n*(w/2-1.);bot=H+5.7+(hb if s.get('up') else 0)
                if not s.get('up'):
                    q=p+n*po
                    for M in(V[key],COL[key]):box(M,*q,min(g1(*q),H)-.6,bot+h-.25,1,0,.17,.17,'m1_steel')
                    for z_ in(.3,.72):L=w*.5+po-.5;box(V[key],*(q-n*L/2+t*.2),bot+h*z_,bot+h*z_+.16,n[0],n[1],L/2,.08,'m1_steel')
            else:
                span=s['w']+4.4;c=p-n*(3+s['w']/2);bot=H+5.9;qs=[p+n*1.4,p-n*(span+.8)]
                posts=[list(map(float,q)) for q in qs]
                for q in qs:
                    for M in(V[key],COL[key]):box(M,*q,min(g1(*q),H)-.6,bot+h*.75,1,0,.2,.2,'m1_steel')
                for z_ in(.35,.7):box(V[key],*((qs[0]+qs[1])/2+t*.3),bot+h*z_,bot+h*z_+.22,n[0],n[1],span/2+1.1,.11,'m1_steel')
        elif s['k']=='gore':                       # the model puts these over the left lane: move on to where the ramp has split off
            m_=min(chains[:2],key=lambda c:np.hypot(c['x']-x,c['y']-y).min());best=None
            for c_,s0,s1 in TR.NEAR[2:]:
                e=np.hypot(c_['x']-x,c_['y']-y)
                if e.min()<12 and (best is None or e.min()<best[0]):best=(e.min(),c_,e.argmin()*c_['st'])
            if best is None:print('exit sign without a ramp left out',s['s']);continue
            _,rc,rs=best;ok=False
            for dirn in(1,-1):
                for q_ in np.arange(0,160,2.):
                    rr=rs+dirn*q_
                    if not 0<rr<(rc['n']-1)*rc['st']:break
                    cp=at(rc,rr,0.);j=np.hypot(m_['x']-cp[0],m_['y']-cp[1]).argmin();ms=j*m_['st'];o=at(m_,ms,0.);u=np.array([lp(m_,'nx',ms),lp(m_,'ny',ms)]);far=-(cp[:2]-o[:2])@u;ea=lp(m_,'L',ms)+lp(m_,'sl',ms);eb=far-lp(rc,'R',rr)-lp(rc,'sr',rr)
                    if eb-ea>w+1.2 and not any(on_road(at(m_,ms,-(ea+eb)/2)[:2],u,w,v) for v in(float(at(m_,ms,-ea)[2]),float(cp[2]))) and not hides(at(m_,ms,-(ea+eb)/2)[:2],-np.array([-u[1],u[0]]),w,float(cp[2])-.5,float(cp[2])+4.5):ok=True;break
                if ok:break
            if ok and any(g['k']=='gore' and np.hypot(g['c'][0]-cp[0],g['c'][1]-cp[1])<45 for g in rep):stats['second exit signs left out']+=1;continue
            if not ok:print('exit sign without room left out',s['s']);continue
            la=(ea+eb)/2;qe=at(m_,ms,-la);c=qe[:2];H=max(float(at(m_,ms,-ea)[2]),float(at(rc,rr,lp(rc,'R',rr))[2]));bot=H+1.6;t=np.array([-u[1],u[0]]);d=-t;stats['exit signs moved']+=1;n=u
            for M in(V[key],COL[key]):box(M,*(c-d*.055),min(g1(*c),H)-.6,bot+h*.92,1,0,.035,.035,'m1_post')
        else:
            for back in np.arange(0,205,5.):          # no room in front of a rock face: slide the sign back towards the traffic
                if not back:pb,nb_,Hb=p,n,H
                else:
                    ch=chains[s['c']];sg=1 if n@[lp(ch,'nx',s['s']),lp(ch,'ny',s['s'])]>0 else -1;sb=max(1.,s['s']-back);qb=at(ch,sb,sg*float(lp(ch,'R' if sg>0 else 'L',sb)+lp(ch,'sr' if sg>0 else 'sl',sb)));pb=qb[:2];Hb=float(qb[2]);nb_=sg*np.array([lp(ch,'nx',sb),lp(ch,'ny',sb)]);nb_/=np.hypot(*nb_)
                if w<3 or s['c']>1 or min(max(g1(*(pb+nb_*(l+w*q))) for q in(-.5,-.25,0,.25,.5)) for l in np.arange(w/2+(.1 if back else -.5),1.36+w/2,.25))+.4<=Hb+(1.9 if back else 4.2):break
            else:back=0;pb,nb_,Hb=p,n,H;print('tight spot for',s['k'],s['c'],s['s'])
            if back:t=np.array([-nb_[1],nb_[0]])*np.sign(np.array([-nb_[1],nb_[0]])@t);p,n,H=pb,nb_,Hb;x,y=p;key=cell(x,y);stats['signs moved back']+=1;s['s']-=back
            big=w>2.2;tall=1.7 if big else 1.6;lat=1.35+w/2
            while lat>w/2-.5 and max(g1(*(p+n*lat)),g1(*(p+n*(lat+w*.45))))>H+tall-.2:lat-=.25
            deep=H-g1(*(p+n*lat))>3
            if deep:lat=w/2+.1                       # over a drop: the post is fixed to the edge of the bridge
            bad=on_road(p+n*lat,n,w,H)
            hid=lambda e,u__,H_:hides(e,t if s['r'] else -t,w,H_+1.6,H_+1.6+h)
            if not bad and hid(p+n*lat,n,H):bad=.2;stats['signs that hid another']+=1
            if bad:                            # a ramp or another road lies here: nearest free place beside it, before or after it
                ch=chains[s['c']];sg=1 if n@[lp(ch,'nx',s['s']),lp(ch,'ny',s['s'])]>0 else -1;best=None
                for ds in np.arange(-90,61,6.):
                    sb=s['s']+ds
                    if not 1<sb<length(ch)-1 or s['k'].startswith(('chev','wrongway','giveway')) and abs(ds)>20:continue
                    u_=np.array([lp(ch,'nx',sb),lp(ch,'ny',sb)]);u_=sg*u_/np.hypot(*u_);q0=at(ch,sb,sg*float(lp(ch,'R' if sg>0 else 'L',sb)+lp(ch,'sr' if sg>0 else 'sl',sb)))
                    for l_ in np.arange(w/2+.45,w/2+22,.75):
                        cost=abs(l_-lat)+.14*abs(ds)
                        if best and cost>=best[0]:continue
                        e_=q0[:2]+u_*l_
                        if on_road(e_,u_,w,float(q0[2])) or hid(e_,u_,float(q0[2])):continue
                        gr=[g1(*(e_+u_*w*v)) for v in(-.5,0,.5)]
                        if max(gr)>q0[2]+2.6 or min(gr)<q0[2]-2.8:continue
                        best=(cost,q0[:2],u_,float(q0[2]),l_,ds)
                if best is None:
                    if bad>.35:print('no free place, left out',s['k'],s['c'],round(s['s']));stats['signs left out']+=1;continue
                else:
                    _,p,nn_,H,lat,ds=best;t=np.array([-nn_[1],nn_[0]])*np.sign(np.array([-nn_[1],nn_[0]])@t);n=nn_;s['s']+=ds;key=cell(*p);deep=False;stats['signs moved off a road']+=1
            c=p+n*lat;gm=max(g1(*(c+n*w*q)) for q in((-.7,-.5,0,.5,.7) if s['k']=='wrongway' else(-.5,-.25,0,.25,.5)));bot=min(max(H+(1.7 if big else .75 if s['k'].startswith('chev') else 1.6),gm+.4),H+4.2)
            if lat<w/2:bot=max(bot,H+2.4)
            d=t if s['r'] else -t;m=1 if w<1.3 else 2 if w<3.6 else 3;r=.085 if big else .035
            for i in range(m):
                q=c+n*(0 if m==1 else (i/(m-1)-.5)*w*.66)-d*(.02+r);z0=H-.75 if deep else min(g1(*q),H)-.6
                for M in(V[key],COL[key]):box(M,*q,z0,bot+h*.92,*(np.array([-d[1],d[0]])/np.hypot(*d)),r,r,'m1_post' if not big else 'm1_steel')
        d=d/np.hypot(*d);R=np.array([-d[1],d[0]]);at3=lambda u,v,o:[*(c+R*(u-.5)*w+d*o),bot+(1-v)*h]     # u,v: picture position from the top left
        for poly in f['polys']:
            k=len(poly);P=np.array([at3(u,v,0) for u,v in poly]);uv=np.array(poly);uv[:,1]=1-uv[:,1];fan=np.array([[0,i,i+1] for i in range(1,k-1)])
            V[key].add(np.c_[P,np.tile([d[0],d[1],0],(k,1)),uv],fan,f['mat']);B_=np.array([at3(u,v,-.012) for u,v in poly]);V[key].add(np.c_[B_,np.tile([-d[0],-d[1],0],(k,1)),0*uv],fan[:,::-1],'m1_sign_back')
        cc=c-d*.006;box(COL[key],*cc,bot,bot+h,R[0],R[1],w/2,.02,'m1_steel');stats['signs']+=1
        rep.append(dict(**({} if posts is None else dict(posts=posts)),k=s['k'],mat=f['mat'],c=[*map(float,c),bot+h/2],d=list(map(float,d)),w=w,h=h,s=s['s'],chain=s['c'],bot=float(bot-H)))
    if RID>1 and RID==len(REGIONS):             # the big sign behind the wall at the northern end
        c=chains[0];e=length(c);p=at(c,e-1,0.);t=p[:2]-at(c,e-11,0.)[:2];t/=np.hypot(*t);n=np.array([t[1],-t[0]]);q=p[:2]+t*3.2;z=p[2];key=cell(*q);face(key,'endmap',None,[*q,z+4.],-t)
        box(V[key],*(q+t*.06),z+2.2,z+5.8,*n,4.5,.05,'m1_sign_back')
        for o_ in(-3.2,0,3.2):
            for M in(V[key],COL[key]):box(M,*(q+t*.2+n*o_),z-1.5,z+5.6,*n,.1,.1,'m1_steel')
        box(COL[key],*(q+t*.06),z+2.2,z+5.8,*n,4.5,.05,'m1_steel');stats['signs']+=1
    json.dump(rep,open(W+'placed.json','w'))
    for k in list(V):v,cc=V[k].done(cen(k)),COL[k].done(cen(k));emit(nm('sign',*k),'M1_signs',k,[('sign_a3',v)]+([('Colmesh-1',cc)] if cc else []),'Collision Mesh' if cc else 'None')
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
def town_part():
    # ---------------------------------------------------------------- buildings beside the motorway, and those of the rest areas and service centres
    import town as TW,areas as AR,shapely
    HI,LO,COL=(defaultdict(Mesh) for _ in range(3));B=TW.pick();foot=[]
    for s in AR.SITES:
        c=[b for b in B if b['i'] in set(s['b']) and b['k']=='roof' and b['a']>90];pc_=np.array(max(s['bays'],key=lambda q:q.area).centroid.coords[0]) if s['bays'] else s['at']
        for b in B:
            if b['i'] in set(s['b']):b['face']=np.mean(c[0]['p'],0) if c else pc_
    CITY=RID>=12
    if CITY:import city as CY_;CY_.near_list(B)
    for b in B:
        k=cell(*b['p'].mean(0));q=COL[k];c,a,n,X,Y=TW.rect(b['p'])
        if CITY and not b['site'] and b['k'] not in('roof','carport','shelter'):CY_.body(HI[k],b,True);CY_.body(LO[k],b,False)
        else:TW.one(HI[k],b);TW.one(LO[k],b,False)
        foot.append(np.array(shapely.Polygon(b['p']).exterior.segmentize(3.).coords));stats['buildings']+=1
        if b['k'] in('roof','carport','shelter'):
            if b['a']>90:
                for x in np.linspace(-X+1.2,X-1.2,max(2,int(X*2//7)+1)):
                    for y in((-Y*.45,Y*.45) if Y>4 else (0,)):TW.block(q,c+a*x+n*y,a,n,2.2,.55,b['z']-.4,b['z']+.16,'m1_concrete');TW.block(q,c+a*x+n*y,a,n,1.6,.3,b['z'],b['z']+1.8,'m1_concrete')
        else:TW.walls(q,b['p'],b['lo']-.4,b['z']+3.,'m1_w_white')
    for s in AR.SITES:                          # toilets, tables and lights the maps do not show as buildings
        P=s['poly'];shapely.prepare(P);k0=cell(*s['at']);done=[b['p'].mean(0) for b in B if b['i'] in set(s['b'])];spots=[]
        for t in s['toilets']:
            p=np.array(t)-[CX,CY];c=p.mean(0)
            if any(np.hypot(*(c-q))<9 for q in done):continue
            if len(p)>2:c,a,b_,X,Y=TW.rect(p);X,Y=max(X,2.5),max(Y,1.7)
            else:a,X,Y=np.array([1.,0]),3.6,2.2
            if len(p)<3:
                g=shapely.Point(c)
                if P.distance(g)<4.5:                 # a bare point on the paving: move the block beside it
                    for r_ in np.arange(1,40,1.):
                        h_=[c+r_*np.array([np.cos(w),np.sin(w)]) for w in np.arange(0,6.28,.4)];h_=[q for q in h_ if P.distance(shapely.Point(*q))>4.5 and TR.RT.query(q)[0]>25]
                        if h_:c=h_[0];break
                    else:continue
            a=a/np.hypot(*a);g=ground(np.array([c[0]]),np.array([c[1]]))[0];w=dict(name='rest_x',c=tuple(c),ax=a,bx=np.array([-a[1],a[0]]),z=float(g)+.12,L=2*X,W=2*Y);k=cell(*c);foot.append(np.array([c+a*x+np.array([-a[1],a[0]])*y for x in(-X-1.5,0,X+1.5) for y in(-Y-1.5,0,Y+1.5)]))
            for M,d in((HI,True),(LO,False),(COL,False)):m=SITES.toilet(w,d).done();M[k].add(np.c_[m[0]],m[1],'m1_wall');M[k].m[-len(m[1]):]=m[2].tolist()
            stats['toilet blocks']+=1;spots.append((c,a))
        if s['kind']=='rest' and spots:         # three roofed tables beside the toilets
            c,a=spots[0];n=0
            for r_ in np.arange(12,34,5.):
                for w in np.arange(0,6.28,.35):
                    q=c+r_*np.array([np.cos(w),np.sin(w)])
                    if n<3 and P.distance(shapely.Point(*q))>3.2 and P.distance(shapely.Point(*q))<14 and TR.RT.query(q)[0]>25 and all(np.hypot(*(q-e.mean(0)))>7 for e in foot[-6:]):
                        gx=ground(np.array([q[0]-1.5,q[0]+1.5,q[0],q[0]]),np.array([q[1],q[1],q[1]-1.5,q[1]+1.5]))
                        if np.ptp(gx)>.7:continue
                        SITES.TB.append(('x',q[0],q[1],float(gx.max())+.04,a,np.array([-a[1],a[0]]),None));k=cell(*q)
                        for M,d in((HI,True),(LO,False),(COL,False)):SITES.table(M[k],q[0],q[1],d,M is COL)
                        foot.append(np.array([q]));n+=1;stats['tables']+=1
        if s['poly'].area>5000 or s['kind']=='service':
            e=np.array(shapely.simplify(max(getattr(P,'geoms',[P]),key=lambda g:g.area).exterior,1.).segmentize(45.).coords)[::1]
            for i in range(0,len(e)-1):
                v=e[i+1]-e[i];L=np.hypot(*v)
                if L<12:continue
                q=(e[i]+e[i+1])/2;nn=np.array([v[1],-v[0]])/L;nn=-nn if shapely.contains_xy(P,*(q+nn*.4)) else nn;q=q+nn*1.2
                if s['core'].distance(shapely.Point(q))>30 or s['tilt'](q[None])[0][0]<2.5 or shapely.contains_xy(P,*q):continue
                z=float(ground(np.array([q[0]]),np.array([q[1]]))[0]);k=cell(*q);a=nn
                for M in(HI,LO):TW.block(M[k],q,a,np.array([-a[1],a[0]]),.08,.08,z-.5,z+8.5,'m1_steel')
                TW.block(HI[k],q-a*1.1,a,np.array([-a[1],a[0]]),1.2,.12,z+8.4,z+8.52,'m1_steel');TW.block(COL[k],q,a,np.array([-a[1],a[0]]),.1,.1,z-.5,z+3,'m1_steel');stats['site lights']+=1
    np.save(W+'foot.npy',np.concatenate(foot) if foot else np.zeros((0,2)))
    if CITY:city_part(HI,LO,B,AR,foot)
    for k in HI:
        h,l,cc=(M[k].done(cen(k)) if k in M else None for M in(HI,LO,COL))
        if h is None:continue
        if max(len(h[0]),len(l[0]) if l else 0)>58000:   # a very full square: several shapes, each with a share of the triangles
            def part(d,i,n):
                t=np.array_split(np.arange(len(d[1])),n)[i];u,x=np.unique(d[1][t],return_inverse=True);return d[0][u],x.reshape(-1,3),d[2][t]
            n_=int(max(len(h[0]),len(l[0]))//45000)+1
            for i in range(n_):
                a_,b_=part(h,i,n_),part(l,i,n_);emit(nm('town',*k)+'_'+'abcdefgh'[i],'M1_buildings',k,[(f'town_a{rnd(radius(h[0]),300+radius(h[0]))}',a_),('town_a2',b_)]+([('Colmesh-1',cc)] if cc and i==0 else []),'Collision Mesh' if cc and i==0 else 'None')
            continue
        ms=[(f'town_a{rnd(radius(h[0]),300+radius(h[0]))}',h),('town_a2',l or h)]+([('Colmesh-1',cc)] if cc else []);emit(nm('town',*k),'M1_buildings',k,ms,'Collision Mesh' if cc else 'None')
    if not CITY:skyline()
def city_part(HI,LO,B,AR,foot):
    # ---------------------------------------------------------------- side streets, car parks, cars, and the city further out
    import city as Q
    PR=defaultdict(Mesh);ln=Q.street_lines(430.);stats['side streets km']=round(Q.ribbons(HI,LO,cell,ln));cars,stats['car parks']=Q.paved(HI,LO,cell,B,[s['poly'] for s in AR.SITES]);stats['parked cars'],stats['street lamps']=Q.cars_and_poles(PR,cell,ln,cars)
    stats['fences m']=Q.fences(PR,cell,B,ln,[s['poly'] for s in AR.SITES])
    for k in PR:h=PR[k].done(cen(k));emit(nm('town_cars',*k),'M1_buildings',k,[(f'car_a{rnd(radius(h[0]),330+radius(h[0]))}',h)],'None')
    for p,w,o in ln:foot.append(np.concatenate([p+(np.roll(p,-1,0)-p)*t for t in(0,.5)])[:-1])
    O,F=Q.outer(np.array([b['p'].mean(0) for b in B]));G=defaultdict(Mesh)
    for q in O:
        k=tuple(np.floor(q['p'].mean(0)/1024).astype(int).tolist());t=0
        while G[(*k,t)].n>50000:t+=1
        Q.body(G[(*k,t)],q,False)
    for k,M in sorted(G.items()):
        o=np.array([(k[0]+.5)*1024,(k[1]+.5)*1024,0.]);emit(nm('suburb',*k),'M1_buildings',o,[('sub_a3',M.done(o))],'None',True,True)
    stats['suburb buildings']=len(O);G=defaultdict(Mesh)
    for q in F:
        k=tuple(np.floor(q['p'].mean(0)/4096).astype(int).tolist());t=0
        while G[(*k,t)].n>50000:t+=1
        Q.body(G[(*k,t)],q,False)
    for k,M in sorted(G.items()):
        o=np.array([(k[0]+.5)*4096,(k[1]+.5)*4096,0.]);emit(nm('skyline',*k),'M1_far',o,[('sky_a2',M.done(o))],'None',False,True)
    stats['towers']=len(F)
def skyline():
    # ---------------------------------------------------------------- towers of Brisbane and the Gold Coast, seen from the motorway: plain blocks with rows of windows
    import town as TW,shapely
    from scipy.spatial import cKDTree
    f=HERE+'/poi/skyline.json'
    if not os.path.exists(f):return
    nb=chains[0];K=cKDTree(np.c_[nb['x'],nb['y']]);G=defaultdict(Mesh)
    for n_,o in enumerate(json.load(open(f))):
        p=TW.ccw(np.array(o['p'])-[CX,CY]);c=p.mean(0);d,j=K.query(c);s=j*nb['st']
        if not S0<=s<S1 or d>15500 or d<430:continue
        q=ground(p[:,0],p[:,1]);z=float(np.median(q));z=z if z>-3 else 4.;k=tuple(np.floor(c/4096).astype(int).tolist());M=G[k];M.o=None
        mat='m1_p_'+('grey','white','tan','cream')[n_%4];H=o['h']
        for i in range(len(p)):
            u,v=p[i],p[(i+1)%len(p)];L=np.hypot(*(v-u))
            if L>.5:k_=max(1,round(L/4.5));M.quad([[*u,z-6],[*v,z-6],[*v,z+H],[*u,z+H]],mat,[(0,0),(k_,0),(k_,round(H/3.2)),(0,round(H/3.2))])
        TW.fan(M,p,z+H,'m1_r_light');stats['towers']+=1
        if H>60:cc,a,n,X,Y=TW.rect(p);TW.block(M,cc,a,n,X*.45,Y*.45,z+H,z+H*1.05,'m1_w_grey','m1_r_grey')
    for k,M in G.items():
        o=np.array([(k[0]+.5)*4096,(k[1]+.5)*4096,0.]);emit(nm('skyline',*k),'M1_far',o,[('sky_a2',M.done(o))],'None',False,True)
dict(town=town_part,site=site_part,ground=ground_part,road=road_part,barrier=barrier_part,sign=sign_part)[PART]()
json.dump(dict(objs=objs,stats=stats),open(W+f'build_{PART}{"_u" if UNB else ""}.json','w'));print(PART,json.dumps(stats));print(len(objs),'objects')
