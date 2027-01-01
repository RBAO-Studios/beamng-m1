"""Rest areas: extra paving beside the ramps, footpaths, toilet blocks, shelters and tables, and their road signs.
Outlines measured from OpenStreetMap parking and building outlines (through Overture Maps); heights and looks of the buildings are made up."""
import numpy as np
from common import length,REGIONS,chains,at,lp,ground0,CX,CY,RID,I as C_I,S0,SB0
DX,DY=2900.-CX,7100.-CY              # these positions were first measured in the frame of the 10 km test level
# chain, side (-1 left, 1 right), from, to, outer edge from the centre line, gap between the bay lines, what
BAYS=[(3972,-1,84.,192.,6.1,6.5,'cars'),(3973,-1,44.,186.,7.2,22.,'trucks'),(3973,1,78.,168.,6.4,22.,'trucks'),(20,-1,424.,580.,8.4,2.6,'cars')]
if RID!=1:BAYS=[]
TAPER=9.
# toilet blocks: centre, direction of the long side, length, width; tables: positions
WC=[dict(name='rest_nb',c=(1273.1,2640.2),a=(0.999,-0.047),L=10.2,W=5.6),dict(name='rest_sb',c=(1348.5,2870.8),a=(-0.24,0.971),L=19.2,W=4.9)]
TABLES=[('rest_nb',1284.,2623.),('rest_nb',1282.5,2613.),('rest_nb',1281.,2603.),('rest_sb',1350.2,2846.),('rest_sb',1352.3,2836.),('rest_sb',1354.4,2826.)]
for w_ in WC:w_['c']=(w_['c'][0]+DX,w_['c'][1]+DY)
TABLES=[(n,x+DX,y+DY) for n,x,y in TABLES]
if RID!=1:WC,TABLES=[],[]
edge0=lambda c,side,s:float((lp(c,'L',s)+lp(c,'sl',s)) if side<0 else (lp(c,'R',s)+lp(c,'sr',s)))
def outer(b,s):
    c=chains[b[0]];e=edge0(c,b[1],s);t=min(1.,max(0.,min(s-b[2],b[3]-s)/TAPER));return e+(b[4]-e)*t
def covers(ci,side,s):return any(b[0]==ci and b[1]==side and b[2]<s<b[3] for b in BAYS)
def bay_points(st=1.):
    P=[]
    for b in BAYS:
        c=chains[b[0]]
        for s in np.arange(b[2],b[3]+.01,st):
            for f in np.linspace(0,1,8):P.append(at(c,s,b[1]*(edge0(c,b[1],s)+(outer(b,s)-edge0(c,b[1],s))*f)))
    return np.array(P)
def _wc():
    for w in WC:
        a=np.array(w['a']);a=a/np.hypot(*a);b=np.array([-a[1],a[0]]);g=np.array([w['c']+a*x+b*y for x in np.linspace(-.5,.5,7)*w['L'] for y in np.linspace(-.5,.5,5)*w['W']]);w['ax'],w['bx']=a,b;w['z']=float(np.median(ground0(g[:,0],g[:,1])))+.12
_wc()
def slab(w,m=1.4,st=1.):          # the concrete floor around a toilet block
    x=np.linspace(-w['L']/2-m,w['L']/2+m,int((w['L']+2*m)/st)+1);y=np.linspace(-w['W']/2-m,w['W']/2+m,int((w['W']+2*m)/st)+1);return np.array([[*(np.array(w['c'])+w['ax']*i+w['bx']*j),w['z']] for i in x for j in y])
def paths():                       # footpath centre lines with heights, from each floor to the bays
    if not WC:return []
    out=[];w=WC[0];e=at(chains[3972],176.,-6.0);s=np.array([*(np.array(w['c'])+w['ax']*(w['L']/2+1.3)),w['z']]);out.append(np.array([s,e]))
    w=WC[1];c=np.array(w['c'])
    for ci,s_,la in((3973,84.,6.3),(20,473.,-8.3)):
        e=at(chains[ci],s_,la);v=e[:2]-c;y=np.sign(v@w['bx']);s=np.array([*(c+w['ax']*(v@w['ax'])*(abs(v@w['ax'])<w['L']/2)+w['bx']*y*(w['W']/2+1.3)),w['z']]);out.append(np.array([s,e]))
    return out
def path_points():
    P=[]
    for a,b in paths():
        n=max(2,int(np.linalg.norm(b-a)/1.)+1);d=(b-a)[:2]/np.hypot(*(b-a)[:2]);k=np.array([-d[1],d[0]])
        for t in np.linspace(0,1,n):
            for o in(-.8,0,.8):p=a+(b-a)*t;P.append([*(p[:2]+k*o),p[2]])
    return np.array(P)
def _tables():                     # level spots for the tables: name, x, y, height, floor directions
    out=[]
    for n,x,y in TABLES:
        w=[w for w in WC if w['name']==n][0];a,b=w['ax'],w['bx'];a,b=(b,-a) if n=='rest_nb' else (a,b)
        g=np.array([(x+a[0]*i+b[0]*j,y+a[1]*i+b[1]*j) for i in(-1.7,-.8,0,.8,1.7) for j in(-1.6,-.8,0,.8,1.6)]);out.append((n,x,y,float(np.median(ground0(*g.T)))+.1,a,b,g))
    return out
TB=_tables()
PAVED=np.zeros((0,3)) if not WC else np.concatenate([bay_points()]+[slab(w) for w in WC]+[path_points()]+[np.c_[t[6],np.full(len(t[6]),t[3])] for t in TB])
from scipy.spatial import cKDTree
BLEND=9.
if WC:_T=cKDTree(PAVED[:,:2]);_lo,_hi=PAVED[:,:2].min(0)-12,PAVED[:,:2].max(0)+12
def shape(x,y,h):
    return shape1(x,y,shape2(x,y,h))
import areas
_A=cKDTree(areas.POINTS[:,:2]) if len(areas.POINTS) else None
def shape2(x,y,h):                 # the same for the rest areas and service centres in areas.py
    if _A is None:return h
    lo,hi=areas.POINTS[:,:2].min(0)-12,areas.POINTS[:,:2].max(0)+12;w=np.where((x>lo[0])&(x<hi[0])&(y>lo[1])&(y<hi[1])&np.isfinite(h))[0]
    if not len(w):return h
    w=w[np.isfinite(_A.query(np.c_[x[w],y[w]],distance_upper_bound=11.)[0])]
    if not len(w):return h
    d,j=_A.query(np.c_[x[w],y[w]],k=5);dd=d[:,0];q=1/(d+.2)**2;z=(areas.POINTS[j,2]*q).sum(1)/q.sum(1)-.14;t=np.clip((dd-1.7)/BLEND,0,1);t=t*t*(3-2*t);h=h.copy();h[w]=z*(1-t)+h[w]*t;return h
def shape1(x,y,h):                  # bring the ground up or down to the paving, easing back to the real slope over BLEND metres
    if not WC:return h
    w=(x>_lo[0])&(x<_hi[0])&(y>_lo[1])&(y<_hi[1])&np.isfinite(h)
    if not w.any():return h
    d,j=_T.query(np.c_[x[w],y[w]],k=6);dd=d[:,0];q=1/(d+.2)**2;z=(PAVED[j,2]*q).sum(1)/q.sum(1)-.14;t=np.clip((dd-1.7)/BLEND,0,1);t=t*t*(3-2*t);h=h.copy();h[w]=z*(1-t)+h[w]*t;return h

# ------------------------------------------------------------- meshes
def bays(emit):                    # emit(where, points of a four-sided strip, material, detail) ; detail 0 all, 1 close only, 2 not close
    for b in BAYS:
        c=chains[b[0]];sd=b[1];st=c['st'];cuts={b[2],b[3]}|set(np.arange(np.ceil(b[2]/st),b[3]/st)*st)
        lo=b[2]+TAPER+(.5 if b[6]=='cars' else 2);lines=np.arange(lo,b[3]-TAPER,b[5]);fine=sorted(cuts|{v for l in lines for v in(l-.05,l+.05)})
        for det,g in((1,fine),(2,sorted(cuts))):
            g=np.array(g);g=g[np.r_[True,np.diff(g)>.02]]
            for s,e in zip(g[:-1],g[1:]):
                m=(s+e)/2;ln=det==1 and np.abs(lines-m).min()<.05
                a,z=[edge0(c,sd,q) for q in(s,e)],[outer(b,q) for q in(s,e)]
                for f0,f1,mat in(((0,.08,'m1_asphalt'),(.08,.97,'m1_line'),(.97,1,'m1_asphalt')) if ln else((0,1,'m1_asphalt'),)):
                    q=[at(c,s,sd*(a[0]+(z[0]-a[0])*f0)),at(c,s,sd*(a[0]+(z[0]-a[0])*f1)),at(c,e,sd*(a[1]+(z[1]-a[1])*f1)),at(c,e,sd*(a[1]+(z[1]-a[1])*f0))]
                    emit(q if sd>0 else q[::-1],mat,det)
                for (o0,d0),(o1,d1),mat in(((0,0),(.18,.0),'m1_concrete'),((.18,0),(.3,-.7),'m1_concrete')):
                    q=[at(c,s,sd*(z[0]+o0),d0),at(c,s,sd*(z[0]+o1),d1),at(c,e,sd*(z[1]+o1),d1),at(c,e,sd*(z[1]+o0),d0)];emit(q if sd>0 else q[::-1],mat,det)
def boxm(M,o,a,b,x0,x1,y0,y1,z0,z1,mat,top=None,bottom=True):   # a box in a building's own directions; mat may differ on top
    p=lambda x,y,z:[*(np.array(o[:2])+a*x+b*y),o[2]+z]
    for (u,v) in(((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))):
        L=np.hypot(u[0]-v[0],u[1]-v[1]);M.quad([p(*u,z0),p(*v,z0),p(*v,z1),p(*u,z1)],mat,[(0,z0/2),(L/2,z0/2),(L/2,z1/2),(0,z1/2)])
    M.quad([p(x0,y0,z1),p(x1,y0,z1),p(x1,y1,z1),p(x0,y1,z1)],top or mat)
    if bottom:M.quad([p(x0,y1,z0),p(x1,y1,z0),p(x1,y0,z0),p(x0,y0,z0)],mat)
def roof(M,o,a,b,L,W,ov,h0,h1,mat,th=.14):                       # one slope, higher along the front
    p=lambda x,y,z:[*(np.array(o[:2])+a*x+b*y),o[2]+z];X=L/2+ov;Y=W/2+ov;c=[(-X,-Y,h1),(X,-Y,h1),(X,Y,h0),(-X,Y,h0)]
    M.quad([p(*q) for q in c],mat,[(0,0),(X,0),(X,Y),(0,Y)]);M.quad([p(x,y,z-th) for x,y,z in c[::-1]],'m1_trim')
    for i in range(4):
        u,v=c[i],c[(i+1)%4];M.quad([p(u[0],u[1],u[2]-th),p(v[0],v[1],v[2]-th),p(*v),p(*u)],'m1_trim')
def toilet(w,detail):
    from dae import Mesh
    M=Mesh();a,b=w['ax'],w['bx'];sg=-1 if w['name']=='rest_nb' else 1;b=b*sg;a=a*sg;o=[*w['c'],w['z']];L,W=w['L'],w['W'];X,Y=L/2,W/2
    boxm(M,o,a,b,-X-1.4,X+1.4,-Y-1.4,Y+1.4,-.6,0,'m1_concrete',bottom=False)
    boxm(M,o,a,b,-X,X,-Y,Y,0,2.6,'m1_wall',bottom=False)
    for s in(-1,1):                 # gable of wall up to the sloping roof
        p=lambda x,y,z:[*(np.array(o[:2])+a*x+b*y),o[2]+z];q=[p(s*X,-Y,2.6),p(s*X,Y,2.6),p(s*X,Y,2.75),p(s*X,-Y,3.35)];M.quad(q if s>0 else q[::-1],'m1_wall')
    M.quad([p(-X,-Y,2.6),p(X,-Y,2.6),p(X,-Y,3.35),p(-X,-Y,3.35)],'m1_glass')
    roof(M,o,a,b,L,W,.9,2.62,3.6,'m1_roof')
    n=max(3,int(L//3));xs=(np.arange(n)+.5)/n*L-X
    for i,x in enumerate(xs):       # doors along the front, louvres high on the back
        boxm(M,o,a,b,x-.48,x+.48,-Y-.04,-Y,.02,2.1,'m1_door',bottom=False)
        if detail:
            for d in(-.56,.48):boxm(M,o,a,b,x+d,x+d+.08,-Y-.07,-Y,0,2.18,'m1_trim',bottom=False)
            boxm(M,o,a,b,x-.56,x+.56,-Y-.07,-Y,2.1,2.18,'m1_trim');boxm(M,o,a,b,x+.32,x+.42,-Y-.1,-Y-.04,1.,1.05,'m1_steel')
            boxm(M,o,a,b,x-.17,x+.17,-Y-.055,-Y-.04,1.45,1.79,'m1_signblue');boxm(M,o,a,b,x-.03,x+.03,-Y-.065,-Y-.055,1.51,1.68,'m1_line')
            for k in range(4):boxm(M,o,a,b,x-.55,x+.55,Y,Y+.05,2.05+k*.11,2.12+k*.11,'m1_trim')
    if detail:
        for x in(-X-.6,X+.6):
            boxm(M,o,a,b,x-.05,x+.05,-Y-.7,-Y-.6,0,3.3,'m1_steel')
        boxm(M,o,a,b,-X-.9,X+.9,Y+.88,Y+1.,2.5,2.62,'m1_trim')                            # gutter and downpipes
        for x in(-X+.1,X-.1):boxm(M,o,a,b,x-.04,x+.04,Y+.01,Y+.09,0,2.55,'m1_trim')
        for x in(-X-.9,X+.9):boxm(M,o,a,b,x-.3,x+.3,-Y-1.2,-Y-.75,0,1.05,'m1_door')      # bins
    if detail or 1:                  # rainwater tank at one end
        k=14 if detail else 6;t=np.arange(k+1)*2*np.pi/k;cx=X+1.;R_=.62
        for i in range(k):
            u,v=(cx+R_*np.cos(t[i]),Y-.8+R_*np.sin(t[i])),(cx+R_*np.cos(t[i+1]),Y-.8+R_*np.sin(t[i+1]));M.quad([p(*u,0),p(*v,0),p(*v,2.1),p(*u,2.1)],'m1_roof');M.quad([p(*u,2.1),p(*v,2.1),p(cx,Y-.8,2.25),p(cx,Y-.8,2.25)],'m1_roof')
    return M
def table(M,x,y,detail,solid=False):   # a roofed table with two benches on a concrete floor
    from dae import Mesh
    _,_,_,z,a,b,_=[t for t in TB if t[1]==x and t[2]==y][0];o=[x,y,z]
    boxm(M,o,a,b,-1.8,1.8,-1.7,1.7,-1.3,0,'m1_concrete',bottom=False)
    boxm(M,o,a,b,-1.,1.,-.4,.4,.68,.75,'m1_wood')
    for s in(-1,1):boxm(M,o,a,b,-1.,1.,s*.75-.15,s*.75+.15,.4,.46,'m1_wood')
    if detail:
        for x_ in(-.7,.7):
            boxm(M,o,a,b,x_-.04,x_+.04,-.3,.3,0,.68,'m1_steel')
            for s in(-1,1):boxm(M,o,a,b,x_-.04,x_+.04,s*.75-.1,s*.75+.1,0,.4,'m1_steel')
    for x_ in(-1.55,1.55):
        for y_ in(-1.45,1.45):boxm(M,o,a,b,x_-.05,x_+.05,y_-.05,y_+.05,0,2.3+(.18 if y_<0 else 0),'m1_steel',bottom=False)
    if not solid:roof(M,o,a,b,3.1,2.9,.35,2.28,2.55,'m1_roof',.08)
def path_mesh(M):
    for p0,p1 in paths():
        d=(p1-p0)[:2]/np.hypot(*(p1-p0)[:2]);k=np.array([d[1],-d[0]])*.8;L=np.hypot(*(p1-p0)[:2]);p0=p0+[*(-d*.4),0]
        q=[[*(p0[:2]-k),p0[2]-.01],[*(p0[:2]+k),p0[2]-.01],[*(p1[:2]+k),p1[2]-.01],[*(p1[:2]-k),p1[2]-.01]];M.quad(q,'m1_concrete',[(0,0),(.4,0),(.4,L/4),(0,L/4)])
        for u,v in((q[1],q[2]),(q[3],q[0])):M.quad([[*u[:2],u[2]-.6],[*v[:2],v[2]-.6],v,u],'m1_concrete')
SIGNS=[('restahead',0,23704.,-1),('restturn',12,232.,-1),('restp',3972,70.,-1),('restahead',1,488780.,-1),('restturnL',20,372.,-1),('restp',3973,36.,-1)]

if RID!=1:SIGNS=[]
_B=cKDTree(bay_points(.5)[:,:2]) if WC else None
def in_bays(x,y):return _B is not None and _B.query([x,y])[0]<.45

def ahead():                       # signs before the rest areas and service centres that have none in the model
    out=[];sb=chains[1];KS=cKDTree(np.c_[sb['x'],sb['y']])
    for s in areas.SITES:
        ci=0 if s['side']=='L' else 1;q=s['s'] if ci==0 else float(KS.query(at(chains[0],s['s'],0.)[:2])[1]*4.)
        if any(g['c']==ci and g['k'].startswith(('rest','svc')) and 0<q-g['s']<4200 for g in C_I['signs']):continue
        for d in np.arange(900,1500,40.):
            a=q-d
            if a<(S0 if ci==0 else SB0)+50:break
            if all(abs(g['s']-a)>70 for g in C_I['signs'] if g['c']==ci) and not any(b[0]==ci and b[1]-30<a<b[2]+30 for b in C_I['bridges']):out.append(('restahead' if s['kind']=='rest' else 'svcahead',ci,a,-1));break
    return out
def sign_list():
    out=[]
    for k,ci,s_,sd in SIGNS+ahead()+([('endsoon',0,length(chains[0])-500,-1)] if RID>1 and RID==len(REGIONS) else []):
        c=chains[ci];p=at(c,s_,sd*edge0(c,sd,s_));n=np.array([lp(c,'nx',s_),lp(c,'ny',s_)]);n=n/np.hypot(*n);t_=np.array([-n[1],n[0]]);n=n*sd
        out.append(dict(k=k,m='post',x=float(p[0]+CX),y=float(p[1]+CY),h=float(p[2]),nx=float(n[0]),ny=float(n[1]),tx=float(t_[0]),ty=float(t_[1]),r=0,w=3,c=ci,s=s_))
    return out
