"""City scenery of sections 12 to 14: dressed buildings, suburbs further out, side streets, car parks, parked cars. Real outlines, heights (where the map has them) and streets; fronts, colours and cars are made up."""
import pickle,zlib,shapely
from scipy.spatial import cKDTree
from common import *
import terrain as TR,town as TW
CT=json.load(open(HERE+'/citytex.json'));MAT='m1_city';D=pickle.load(open(W+'city.pkl','rb'))
RS=TR.road_samples(2.);RK=cKDTree(RS[:,:2])
h32=lambda *a:zlib.crc32(repr(a).encode())
num=lambda v:v if v==v and v is not None else 0.
def cellq(M,q,n,fu=1.,fv=1.,u0=0.,v0=0.):    # a quad wearing part of one picture of the atlas
    a,b,c,d=CT[n];U=lambda t:a+(c-a)*t;V=lambda t:b+(d-b)*t;u1,v1=min(1,u0+fu),min(1,v0+fv);M.quad(q,MAT,[(U(u0),V(v0)),(U(u1),V(v0)),(U(u1),V(v1)),(U(u0),V(v1))])
def wall(M,a,b,z0,z1,n,cw,ch,nb,nf,r=0,stretch=False):  # cw,ch: metres one picture covers; nb,nf: bays and floors in it
    L=float(np.hypot(*(b-a)))
    if L<.05:return
    bays=max(1,round(L/(cw/nb)));fl=nf if stretch else max(1,round((z1-z0)/(ch/nf)));x=0
    if L<cw/nb*.45:cellq(M,[[*a,z0],[*b,z0],[*b,z1],[*a,z1]],'p_'+('white' if r%2 else 'grey'),L/6,.9);return
    while x<bays:
        o=(r>>3)%nb if x==0 and bays<nb else 0;k=min(bays-x,nb-o);y=0;p,q=a+(b-a)*x/bays,a+(b-a)*(x+k)/bays
        while y<fl:
            j=min(fl-y,nf);t0,t1=z0+(z1-z0)*y/fl,z0+(z1-z0)*(y+j)/fl;cellq(M,[[*p,t0],[*q,t0],[*q,t1],[*p,t1]],n,k/nb,j/nf,o/nb);y+=j
        x+=k
def flat(M,p,z,n):
    a,b,c,d=CT[n];lo=p.min(0);e=max(np.ptp(p,0).max(),40.)
    for t in shapely.constrained_delaunay_triangles(shapely.Polygon(p)).geoms:v=TW.ccw(np.array(t.exterior.coords[:3]));u=(v-lo)/e;M.add(np.c_[v,np.full(3,z),np.tile([0,0,1.],(3,1)),a+(c-a)*u[:,0],b+(d-b)*u[:,1]],[[0,1,2]],MAT)
def hip(M,c,a,b,X,Y,z,rise,ov,n,gable,w):
    X+=ov;Y+=ov;r=max(X-(0 if gable else Y*.95),.1);P=lambda x,y,h:[*(c+a*x+b*y),z+h];A,B,C_,E_=P(-X,-Y,0),P(X,-Y,0),P(X,Y,0),P(-X,Y,0);E,F=P(-r,0,rise),P(r,0,rise);cellq(M,[A,B,F,E],n,min(1,X/10));cellq(M,[C_,E_,E,F],n,min(1,X/10));u=CT['p_'+w if gable else n];m=((u[0]+u[2])/2,(u[1]+u[3])/2)
    for q in([B,C_,F],[E_,A,E]):v=np.array(q);k=np.cross(v[1]-v[0],v[2]-v[0]);k/=np.linalg.norm(k);M.add(np.c_[v,np.tile(k,(3,1)),[[u[0],u[1]],[u[2],u[1]],[m[0],u[3]]]],[[0,1,2]],MAT)
WN=['cream','brick','white','grey','tan'];RN=['terra','grey','dark','red','light'];AP=['ap_white','ap_sand','ap_grey','ap_brick','ap_white'];OF=['of_blue','of_dark','of_band','of_green','of_band'];WA=['cream','grey','blue','white']
RES=('house','detached','residential','semidetached_house','terrace','bungalow','static_caravan','dormitory')
def style(k,A,h,f,r):                       # kind of building, height of the walls, floors
    h,f=num(h),num(f)
    if k in('garage','garages','shed','outbuilding','carport') or A<45:return 'shed',2.5,1
    tall=max(h,f*3.1)
    if h>=11 and not f and not k and A<260:return 'wa',6.5,1   # a machine guess without floors: cranes and stacks in yards, not towers
    if f>=4 or h>=11:return ('of' if k in('office','commercial','hospital','university','medical','education','civic') or k not in('apartments','hotel','residential') and A>1400 and r%3 else 'ap'),max(tall,9.3),0
    if k in('apartments','hotel','dormitory'):return 'ap',max(tall,6.2+3.1*(r%2)),0
    if k in('industrial','warehouse','hangar','storage_tank','agricultural','farm_auxiliary'):return 'wa',float(np.clip(tall,6.5,11)),1
    if k in('retail','commercial','supermarket','entertainment','service','') and 450<A<2600 and r%5==0 and tall<9:return ('of' if r%3 else 'ap'),9.6+3.3*(r%7%4),0   # made up: some middling blocks, so that the centres stand out
    if k in('retail','commercial','supermarket','entertainment','service'):return ('wa' if A>1400 and r%4 else 'sh'),float(np.clip(tall,5.2,9)),1
    if k in('school','hospital','university','college','office','education','medical','civic','kindergarten','church','religious','library'):return 'of' if k!='church' else 'ho',float(np.clip(tall,3.6 if A<500 else 7,10.5)),0
    if A>900:return 'wa',float(np.clip(tall,6.5,10)),1
    if A>420:return [('ap',9.3,0),('sh',5.4,1),('ap',6.2,0),('ho',5.5,2)][r%4]
    return ('ho',5.5,2) if h>6.3 or f==2 or h>4.6 and r%3==0 or A<110 and r%2 else ('ho',2.75,1)
def body(M,b,near):
    p,A,r=b['p'],b['A'],b['r'];ty,H,fl=b['st'];z0=b['lo']-.4;z=b['z'];c,a,n,X,Y=TW.rect(p);m=len(p);w=WN[r%5]
    if ty in('ho','shed'):
        if near:b=dict(b,h=H);TW.one(M,b,True);return
        full=A/(4*X*Y+1e-6)
        q=p if full<.7 and m<9 and A>90 else TW.ccw(np.array([c-a*X*.97-n*Y*.95,c+a*X*.97-n*Y*.95,c+a*X*.97+n*Y*.95,c-a*X*.97+n*Y*.95]))
        for i in range(len(q)):
            u,v=q[i],q[(i+1)%len(q)]
            if ty=='shed':cellq(M,[[*u,z0],[*v,z0],[*v,z+H],[*u,z+H]],'p_'+w)
            else:wall(M,u,v,z0 if fl==1 else z0+.3,z+H,f'h_{w}_{(r>>i)%2}',10.8,2.9,3,1,r+i)
        hip(M,c,a,n,X,Y,z+H,float(np.clip(Y*.42,.35,3.2)),.4,'r_'+RN[(r>>4)%5],(r>>8)%3==0,w);return
    L=[float(np.hypot(*(p[(i+1)%m]-p[i]))) for i in range(m)];fr=int(np.argmax(L))
    for i in range(m):
        u,v=p[i],p[(i+1)%m]
        if ty=='tk':
            for y in np.arange(0,H-.1,5.5):cellq(M,[[*u,z0 if y==0 else z+y],[*v,z0 if y==0 else z+y],[*v,z+min(H,y+5.5)],[*u,z+min(H,y+5.5)]],'p_'+('white','grey','cream')[r%3],min(1,L[i]/14),.95)
        elif ty=='wa':s=WA[(r>>2)%4];wall(M,u,v,z0,z+H,('wf_' if i==fr or L[i]>.8*L[fr] and (r+i)%2 else 'ws_')+s,24.,8.,4,1,r,True)
        elif ty=='sh':
            if L[i]>7 and (i==fr or (r+i)%3):wall(M,u,v,z-.05,z+4.4,f'shop_{(r>>3)%4}',24.,4.6,4,1,r+i*8,True);wall(M,u,v,z+4.4,z+H+.5,'p_'+w,24.,8.,4,1,r,True);wall(M,u,v,z0,z-.05,'p_grey',24,8,4,1,r,True)
            else:wall(M,u,v,z0,z+H+.5,'ws_'+WA[(r>>2)%4],24.,8.,4,1,r,True)
        else:
            g=4. if H>9 else 0.;e=AP[(r>>2)%5] if ty=='ap' else OF[(r>>2)%5]
            if g:wall(M,u,v,z0,z+g,f'shop_{(r>>3)%4}' if i==fr and (r>>6)%2 else 'p_'+w,24.,4.6,4,1,r+i,True)
            wall(M,u,v,z+g if g else z0,z+H,e,32. if ty=='ap' else 25.6,37.2 if ty=='ap' else 42.,8,12,r+i);wall(M,u,v,z+H,z+H+.9,'p_'+('white' if ty=='ap' else 'grey'),24,8,4,1,r,True)
    flat(M,p,z+H+(.1 if ty not in('wa','tk') else 0),'flat_'+('light' if r%3 else 'grey'))
    if H>18 and ty!='tk' or A>400 and ty not in('wa','tk') and near:       # plant room or lift tower on the roof
        k=.32 if H>18 else .12;B4=np.array([c-a*X*k-n*Y*k,c+a*X*k-n*Y*k,c+a*X*k+n*Y*k,c-a*X*k+n*Y*k]);t=3.6 if H>18 else 1.7
        if shapely.Polygon(p).contains(shapely.Point(c)):
            for i in range(4):cellq(M,[[*B4[i],z+H],[*B4[(i+1)%4],z+H],[*B4[(i+1)%4],z+H+t],[*B4[i],z+H+t]],'p_grey')
            flat(M,B4,z+H+t,'flat_grey')
    if near and ty=='ap' and H>9:                 # balconies that stand out from the two long sides
        for i in range(m):
            if L[i]<9 or L[i]<.6*L[fr]:continue
            u,v=p[i],p[(i+1)%m];d=(v-u)/L[i];o=np.array([d[1],-d[0]]);nb=max(1,round(L[i]/4.));nf=max(1,round((H-4)/3.1));fh=(H-4)/nf
            for s,e in [(s,min(s+2,nb)) for s in range((r>>3)%8%2,nb,4)]:
                q0,q1=u+d*(s*L[i]/nb+.15),u+d*(e*L[i]/nb-.15)
                for f_ in range(1,nf):
                    zz=z+4+f_*fh;g0,g1=q0+o*1.3,q1+o*1.3
                    cellq(M,[[*g0,zz-.2],[*g1,zz-.2],[*g1,zz+.95],[*g0,zz+.95]],'c6' if (r>>7)%2 else 'p_white');cellq(M,[[*q0,zz],[*g0,zz],[*g1,zz],[*q1,zz]][::-1],'conc');cellq(M,[[*q0,zz-.2],[*q1,zz-.2],[*g1,zz-.2],[*g0,zz-.2]][::-1],'conc')
                    for s0,s1 in((q0,g0),(g1,q1)):cellq(M,[[*s0,zz-.2],[*s1,zz-.2],[*s1,zz+.95],[*s0,zz+.95]],'p_white')
def zs(P):return ground(P[:,0],P[:,1])
def near_list(B):                          # buildings close to the road: outlines from town.pick, more facts from the city table
    N=D['near'];K=cKDTree([q['p'].mean(0) for q in N])
    for b in B:
        d,j=K.query(b['p'].mean(0));q=N[j] if d<12 else dict(h=b['h'],f=None,c='');k=b['k'] or q['c'];b['r']=zlib.crc32(str(b['i']).encode());b['A']=b['a'];b['st']=style(k,b['a'],b['h'] or q['h'],q['f'],b['r'])
    return B
def outer(taken):                          # everything else within 1.5 km, and taller buildings up to 16 km away
    T=cKDTree(taken);O=[];F=[]
    for q in D['near']:
        r=h32(np.round(q['p'][0]).tolist());t=max(num(q['h']),num(q['f'])*3.1)
        if q['d']<430 and T.query(q['p'].mean(0))[0]<9 or q['d']<60:continue
        if t<9 and (q['a']<85 or q['d']>900 and r%3==0 or q['c'] in('roof','shelter','carport','garage','greenhouse')):continue
        O.append(dict(p=TW.ccw(q['p']),A=q['a'],r=r,st=style(q['c'],q['a'],q['h'],q['f'],r),h=q['h'],d=q['d']))
    S=json.load(open(HERE+'/poi/skyline.json'));SK=cKDTree([np.mean(o['p'],0) for o in S])
    for q in D['far']:
        r=h32(np.round(q['p'][0]).tolist());dd,j=SK.query(q['p'].mean(0)+[CX,CY]);t=S[j]['h'] if dd<20 else min(max(num(q['h']),num(q['f'])*3.1),60)
        F.append(dict(p=TW.ccw(q['p']),A=q['a'],r=r,st=style(q['c'],q['a'],t,.01,r),h=t,d=9999.))
    for L in(O,F):
        Z=zs(np.concatenate([q['p'] for q in L]));i=0
        for q in L:k=len(q['p']);z=np.nan_to_num(Z[i:i+k],nan=3.);i+=k;q['lo']=float(z.min());q['z']=float(np.median(z))+.15
    return [q for q in O if q['lo']>.3],[dict(q,lo=max(q['lo'],1)-3,z=max(q['z'],2)) for q in F]
WID=dict(residential=7.2,service=4.6,tertiary=9.,secondary=12.,primary=13.,trunk=13.,unclassified=7.,living_street=6.,unknown=4.2)
def aisle_lots():                          # car parks the map shows only by their lanes
    P=shapely.STRtree([o['p'] for o in D['park']]);L=[shapely.LineString(o['p']) for o in D['road'] if o['s']=='parking_aisle' and o['d']<620 and len(o['p'])>1];U=shapely.union_all([l.buffer(8.2,cap_style='flat',join_style='mitre') for l in L]) if L else shapely.Polygon();out=[]
    for g in getattr(U,'geoms',[U]):
        g=g.buffer(1.5,join_style='mitre').buffer(-1.5,join_style='mitre')
        for g in getattr(g,'geoms',[g]):
            if g.geom_type=='Polygon' and g.area>450 and not len(P.query(g,predicate='intersects')):out.append(dict(p=g,d=float(TR.RT.query(np.array(g.centroid.coords[0]))[0])))
    return out
D['park']+=aisle_lots();_BK=cKDTree([q['p'].mean(0) for q in D['near']])
def street_lines(lim):                     # centre lines outside the model's own roads, as runs of points 6 m apart
    out=[]
    for o in D['road']:
        if o['d']>lim+400 or o['s'] in('parking_aisle','driveway') and o['d']>160 or o['c']=='unknown':continue
        if o['c']=='service' and (o['s']=='parking_aisle' or _BK.query(o['p'])[0].min()>45):continue   # lanes of car parks are drawn with the car park; tracks to nowhere are left out
        g=shapely.LineString(o['p'])
        if g.length<14:continue
        n=max(2,int(round(g.length/6))+1);p=shapely.get_coordinates(shapely.line_interpolate_point(g,np.linspace(0,g.length,n)));w=WID.get(o['c'],6.);ok=(TR.RT.query(p)[0]<lim)&(RK.query(p)[0]>1.6)
        i=0
        while i<n:
            if not ok[i]:i+=1;continue
            j=i
            while j+1<n and ok[j+1]:j+=1
            if j-i>=2:
                q=p[i:j+1]
                if i>0:q=np.r_[[p[i]+(p[i-1]-p[i])*.6],q]
                if j<n-1:q=np.r_[q,[p[j]+(p[j+1]-p[j])*.6]]
                out.append((q,w,o))
            i=j+1
    return out
def ribbons(HI,LO,cell,lines):
    km=0
    for p,w,o in lines:
        d=np.gradient(p,axis=0);d/=np.hypot(*d.T)[:,None]+1e-9;n=np.c_[d[:,1],-d[:,0]];q=np.stack([p-n*w/2,p,p+n*w/2],1);z=zs(q.reshape(-1,2)).reshape(-1,3);dz=.07+(h32(p[0].round().tolist())%5)*.012;mm=(z[:-1]+z[1:])/2;bu=np.clip(np.nan_to_num(zs(((q[:-1]+q[1:])/2).reshape(-1,2)).reshape(-1,3)-mm),0,.5);z[:-1]+=bu;z[1:]+=bu;z=z+dz;z[:,1]=np.maximum(z[:,1],(z[:,0]+z[:,2])/2-.05);km+=len(p)*.006
        bad=~np.isfinite(z).all(1)|(z.min(1)<.7)|(np.ptp(z,axis=1)>w*.28)
        for i in range(len(p)-1):
            if bad[i] or bad[i+1]:continue
            k=cell(*p[i]);s0,s1=i*.75,i*.75+.75
            for M in(HI[k],LO[k]):
                for a,b,u0,u1 in((0,1,0,.5),(1,2,.5,1)):M.quad([[*q[i,a],z[i,a]],[*q[i,b],z[i,b]],[*q[i+1,b],z[i+1,b]],[*q[i+1,a],z[i+1,a]]],'m1_street',[(u0,s0),(u1,s0),(u1,s1),(u0,s1)])
    return km
def drape(HI,LO,cell,g,a,c,step,mat,uv,dz,rs=5.): # a flat area laid on the ground: squares inside, cut pieces along the edge, lifted where the ground bulges between corners
    b=np.array([-a[1],a[0]]);e=np.c_[a,b];xy=(shapely.get_coordinates(g)-c)@e;lo,hi=np.floor(xy.min(0)/step).astype(int),np.ceil(xy.max(0)/step).astype(int)
    if (hi-lo).prod()>9000:return []
    nx,ny=hi-lo+1;I,J=np.meshgrid(np.arange(2*nx-1),np.arange(2*ny-1),indexing='ij');P2=c+((np.stack([I,J],-1).reshape(-1,2)*.5+lo)*step)@e.T;Z2=zs(P2).reshape(I.shape);R2=RK.query(P2)[0].reshape(I.shape);P=P2.reshape(*I.shape,2)[::2,::2];Z=Z2[::2,::2].copy();R_=R2[::2,::2]
    if nx<2 or ny<2:return []
    up=np.zeros(Z.shape);mid=np.nan_to_num(Z2[1::2,1::2]-(Z[:-1,:-1]+Z[1:,:-1]+Z[:-1,1:]+Z[1:,1:])/4);ex=np.nan_to_num(Z2[1::2,::2]-(Z[:-1]+Z[1:])/2);ey=np.nan_to_num(Z2[::2,1::2]-(Z[:,:-1]+Z[:,1:])/2)
    for i_,j_ in((0,0),(1,0),(0,1),(1,1)):np.maximum(up[i_:up.shape[0]-1+i_,j_:up.shape[1]-1+j_],mid,out=up[i_:up.shape[0]-1+i_,j_:up.shape[1]-1+j_])
    for i_ in(0,1):np.maximum(up[i_:up.shape[0]-1+i_],ex,out=up[i_:up.shape[0]-1+i_]);np.maximum(up[:,i_:up.shape[1]-1+i_],ey,out=up[:,i_:up.shape[1]-1+i_])
    shapely.prepare(g);cand={}
    for i in range(nx-1):
        for j in range(ny-1):
            z=Z[[i,i+1,i+1,i],[j,j,j+1,j+1]];q=P[[i,i+1,i+1,i],[j,j,j+1,j+1]]
            if not np.isfinite(z).all() or z.min()<.7 or np.ptp(z)>step*.3 or R_[i:i+2,j:j+2].min()<rs or up[i:i+2,j:j+2].max()>.6:continue
            s=shapely.Polygon(q)
            if g.contains(s):cand[i,j]=None
            elif g.intersects(s):
                h=[t for t in getattr(g.intersection(s),'geoms',[g.intersection(s)]) if t.geom_type=='Polygon' and t.area>1.]
                if h:cand[i,j]=h
    left=set(cand);done=[]
    while left:                            # loose scraps are left out
        st=[left.pop()];comp=[]
        while st:
            i,j=st.pop();comp.append((i,j))
            for k in((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if k in left:left.remove(k);st.append(k)
        if sum(step*step if cand[k] is None else sum(t.area for t in cand[k]) for k in comp)<260:continue
        for i,j in comp:
            z=(Z+up)[[i,i+1,i+1,i],[j,j,j+1,j+1]]+dz;q=P[[i,i+1,i+1,i],[j,j,j+1,j+1]];k=cell(*q[0])
            if cand[i,j] is None:
                t=(q-c)@e
                for M in(HI[k],LO[k]):M.quad([[*q[m],z[m]] for m in range(4)],mat,[uv(*v) for v in t])
                done.append((i+lo[0],j+lo[1]));continue
            for h in cand[i,j]:
                for tr in shapely.constrained_delaunay_triangles(h).geoms:
                    v=TW.ccw(np.array(tr.exterior.coords[:3]));t=(v-c)@e;f=(t/step-lo-[i,j]);zz=z[0]+(z[1]-z[0])*f[:,0]+(z[3]-z[0])*f[:,1]+(z[0]-z[1]+z[2]-z[3])*f[:,0]*f[:,1]
                    for M in(HI[k],LO[k]):M.add(np.c_[v,zz,np.tile([0,0,1.],(3,1)),[uv(*x) for x in t]],[[0,1,2]],mat)
    return done
COLS=['c0','c1','c0','c2','c3','c6','c4','c5','c1','c3']
def car(M,x,z,d,r):
    n=np.array([d[1],-d[0]]);v=r%7;L,Wd,H=(2.15,.9,1.45) if v<4 else (2.35,.95,1.75) if v<6 else (2.6,.95,1.8);c=COLS[(r>>3)%10];B=lambda s,t,h:[*(x+d*s+n*t),z+h]
    def box(s0,s1,w0,w1,h0,h1,side,top,ins=0.):
        a=[(s0,-w0),(s1,-w0),(s1,w0),(s0,w0)][::-1];t=[(s0+ins*1.1,-w1),(s1-ins,-w1),(s1-ins,w1),(s0+ins*1.1,w1)][::-1]
        for i in range(4):cellq(M,[B(*a[i],h0),B(*a[(i+1)%4],h0),B(*t[(i+1)%4],h1),B(*t[i],h1)][::1],side)
        if top:cellq(M,[B(*q,h1) for q in t],top)
    box(-L*.82,L*.82,Wd*.93,Wd*.93,.02,.42,'tyre',None);box(-L,L,Wd,Wd*.97,.34,.88,c,c)
    if v<6:box(-L*.9 if v>=4 else -L*.72,L*.42,Wd*.92,Wd*.74,.88,H,'glass',c,.45)
    else:box(-L*.12,L*.5,Wd*.92,Wd*.76,.88,H,'glass',c,.3)
def cars_and_poles(HI,cell,lines,lots):
    X=[];P=[]
    for p,w,o in lines:
        if o['c'] not in('residential','living_street','unclassified','tertiary'):continue
        r=h32('k',p[0].round().tolist());rng=np.random.default_rng(r);s=rng.uniform(4,26);L=(len(p)-1)*6.
        while s<L-4:
            i=int(s/6);d=p[i+1]-p[i];d/=np.hypot(*d);sd=1 if rng.random()<.5 else -1;n=np.array([d[1],-d[0]]);q=p[i]+(p[i+1]-p[i])*(s/6-i)+n*sd*(w/2-.95);X.append((q,d*(-sd),int(rng.integers(1<<30))));s+=rng.choice([6.2,6.6,14,24,38,55])
        for s in np.arange(20,L-5,48.):i=int(s/6);d=p[i+1]-p[i];d/=np.hypot(*d);P.append((p[i]-np.array([d[1],-d[0]])*(w/2+1.3),np.array([d[1],-d[0]])))
    X+=lots
    if X:
        q=np.array([x[0] for x in X]);e=np.array([x[1] for x in X]);ok=(TR.RT.query(q)[0]<330)&(RK.query(q)[0]>4);z=zs(q);zf=zs(q+e*1.4);n=0;cnt={};ix=np.where(ok&np.isfinite(z)&(z>.7)&(np.abs(zf-z)<.3))[0]
        for i in ix[np.argsort(TR.RT.query(q[ix])[0]+np.random.default_rng(4).uniform(0,90,len(ix)))]:   # at most 200 in a square, those near the road first
            k=cell(*q[i]);cnt[k]=cnt.get(k,0)+1
            if cnt[k]>200:continue
            car(HI[cell(*q[i])],q[i],float(z[i])+.13,e[i],X[i][2]);n+=1
    else:n=0
    if P:
        q=np.array([x[0] for x in P]);ok=(TR.RT.query(q)[0]<260)&(RK.query(q)[0]>4);z=zs(q)
        for i in np.where(ok&np.isfinite(z)&(z>.7))[0]:
            M=HI[cell(*q[i])];d=P[i][1];e=np.array([-d[1],d[0]]);zz=float(z[i])
            for a,b,h0,h1,o_ in((.07,.07,-.3,7.6,0),(.95,.05,7.5,7.6,.9),(.3,.12,7.38,7.5,1.75)):
                c=q[i]+d*o_;v=[c-d*a-e*b,c+d*a-e*b,c+d*a+e*b,c-d*a+e*b];v=TW.ccw(np.array(v))
                for t in range(4):cellq(M,[[*v[t],zz+h0],[*v[(t+1)%4],zz+h0],[*v[(t+1)%4],zz+h1],[*v[t],zz+h1]],'pole')
    return n,len(P)
def fences(HI,cell,B,lines,sites):           # back and side fences of the house blocks: half way between neighbours, open towards the street
    H=[b for b in B if b['st'][0]=='ho' and b['A']>70];n=0
    if len(H)<4:return 0
    C=np.array([b['p'].mean(0) for b in H]);ok=TR.RT.query(C)[0]<300;ST=shapely.STRtree([shapely.LineString(p).buffer(w/2+5.5) for p,w,o in lines]);BL=[shapely.Polygon(b['p']) for b in B];BT=shapely.STRtree(BL);key=np.floor(C/400).astype(int)
    for u in np.unique(key[ok],axis=0):
        bx=shapely.box(*(u*400),*(u*400+400));w=np.where((C>u*400-60).all(1)&(C<u*400+460).all(1))[0]
        if len(w)<4:continue
        V=shapely.voronoi_polygons(shapely.MultiPoint(C[w]),only_edges=True);A_=shapely.union_all([shapely.Point(C[i]).buffer(21,quad_segs=2) for i in w]);g=shapely.union_all([V.intersection(A_),A_.boundary]).intersection(bx)
        cut=[ST.geometries[i] for i in ST.query(bx)]+[BL[i].buffer(1.) for i in BT.query(bx)]+[s.buffer(4) for s in sites]
        g=shapely.line_merge(g.difference(shapely.union_all(cut))) if cut else g
        for l in getattr(g,'geoms',[g]):
            if l.geom_type!='LineString' or l.length<4:continue
            q=shapely.get_coordinates(shapely.simplify(l,.7).segmentize(7.));z=zs(q);d=RK.query(q)[0];r=h32(np.round(C[w[0]]/40).tolist(),int(q[0,0]/60));m=('p_grey','p_tan','c6','p_cream')[r%4]
            for i in range(len(q)-1):
                if not(np.isfinite(z[i])and np.isfinite(z[i+1])) or min(z[i],z[i+1])<.8 or min(d[i],d[i+1])<7 or abs(z[i]-z[i+1])>2.5:continue
                M=HI[cell(*q[i])];a=[[*q[i],z[i]-.3],[*q[i+1],z[i+1]-.3],[*q[i+1],z[i+1]+1.75],[*q[i],z[i]+1.75]];cellq(M,a,m);cellq(M,[a[1],a[0],a[3],a[2]],m);n+=7
    return n
def paved(HI,LO,cell,B,sites):              # car parks with marked bays, and asphalt around shops and sheds
    U=shapely.union_all([shapely.Polygon(b['p']).buffer(.8) for b in B]) if B else shapely.Polygon();ban=shapely.union_all([U]+[s.buffer(3) for s in sites]);shapely.prepare(ban);cars=[];n=0;T=[]
    for o in D['park']:
        if o['d']>900:continue
        g=o['p'];c=np.array(g.centroid.coords[0])
        if TR.RT.query(c)[0]>620 or not g.is_valid:continue
        _,a,_,_,_=TW.rect(np.array(g.exterior.coords[:-1]));h=g.difference(ban)
        if h.is_empty:continue
        b=np.array([-a[1],a[0]]);dn=drape(HI,LO,cell,h,a,c,6.,'m1_lot',lambda x,y:(x/15,y/18),.055);n+=1;T.append(g);S=set(dn);rng=np.random.default_rng(h32(c.round().tolist()));xy=(shapely.get_coordinates(g)-c)@np.c_[a,b];f=rng.uniform(.35,.8)
        for i in range(int(xy[:,0].min()//2.5),int(xy[:,0].max()//2.5)+1):
            for j in range(int(xy[:,1].min()//18),int(xy[:,1].max()//18)+1):
                for yy in(2.6,15.4):
                    x,y=i*2.5+1.25,j*18+yy
                    if (int(x//6),int(y//6)) in S and rng.random()<f:cars.append((c+a*x+b*y,b*(1 if rng.random()<.6 else -1),int(rng.integers(1<<30))))
    G=[shapely.Polygon(b['p']).buffer(9,join_style='mitre') for b in B if b['st'][0] in('wa','sh') and b['A']>260 or b['st'][0]=='of' and b['A']>500]
    if G:
        g=shapely.union_all(G).difference(shapely.union_all([U,*[t.buffer(.5) for t in T],*[s.buffer(3) for s in sites]]))
        for q in getattr(g,'geoms',[g]):
            if q.geom_type!='Polygon' or q.area<80:continue
            c,a,_,_,_=TW.rect(np.array(q.exterior.coords[:-1]));drape(HI,LO,cell,q,a,c,5.,'m1_street',lambda x,y:(.12+.3*((x/24)%1),y/8),.04)
    return cars,n
def mask_shapes():                         # for the ground picture: streets, car parks and yards
    out=[(shapely.LineString(o['p']).buffer(max(WID.get(o['c'],5)/2,2.2)),1) for o in D['road'] if o['s']!='driveway']+[(o['p'],1) for o in D['park']]
    for q in D['near']+D['far']:
        r=h32(np.round(q['p'][0]).tolist());t=style(q['c'],q['a'],q['h'],q['f'],r)[0]
        if t in('wa','sh') and q['a']>260 or t=='of' and q['a']>500:g=shapely.Polygon(q['p']);out.append((g.buffer(10) if g.is_valid else g.buffer(0).buffer(10),2))
    return out
