"""Rest areas and service centres of the region: the paving (shape, heights, mesh). Layout from OpenStreetMap through Overture Maps (poi/sites.json)."""
from common import *
import shapely,shapely.ops
from shapely.geometry import Polygon,LineString,box
from shapely.ops import unary_union
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
G=2.                                       # height grid, metres
ALL=json.load(open(HERE+'/poi/sites.json')) if RG and os.path.exists(HERE+'/poi/sites.json') else []
SITES=[s for s in ALL if S0+300<s['s']<S1-300]
OFF=np.array([CX,CY]);HALF=dict(parking_aisle=3.,driveway=2.6,drive_through=1.9,alley=2.4)
def strip(c,a,b,shrink=0.):                # outline of a road between two stations
    s=np.unique(np.r_[a,np.arange(np.ceil(a/4),np.floor(b/4)+1)*4,b]);A=at(c,s,-lp(c,'L',s)-lp(c,'sl',s)+shrink)[:,:2];B=at(c,s,lp(c,'R',s)+lp(c,'sr',s)-shrink)[:,:2];return [Polygon([A[i],A[i+1],B[i+1],B[i]]).buffer(0) for i in range(len(s)-1)]
class Tilt:                                # surface heights of the existing roads near a site
    def __init__(s,cs):
        P,N=[],[]
        for c,a,b in cs:
            q=np.arange(a,b,1.)
            if len(q)<3:continue
            nx,ny,cf=lp(c,'nx',q),lp(c,'ny',q),lp(c,'cf',q);g=(at(c,q+1,0*q)[:,2]-at(c,q-1,0*q)[:,2])/2
            for f in np.linspace(0,1,15):P.append(at(c,q,(-lp(c,'L',q)-lp(c,'sl',q))*(1-f)+(lp(c,'R',q)+lp(c,'sr',q))*f));N.append(np.c_[nx*cf-ny*g,ny*cf+nx*g])
        s.P,s.N=np.concatenate(P),np.concatenate(N);s.T=cKDTree(s.P[:,:2])
    def __call__(s,p):d,j=s.T.query(p);return d,s.P[j,2]+((p-s.P[j,:2])*s.N[j]).sum(1)
def build(s):
    c0=np.array(s['c'])-OFF;s['at']=c0;R_=700.;near=[]
    for c in chains:
        d=np.hypot(c['x']-c0[0],c['y']-c0[1]);w=np.where(d<R_)[0]
        if len(w)>1:near.append((c,w[0]*c['st'],w[-1]*c['st']))
    roads=unary_union([p for c,a,b in near for p in strip(c,a,b,.2)]);s['rd']=roads;main=unary_union([p for c,a,b in near if c['id']<2 for p in strip(c,a,b,-2.)])
    Q=[Polygon(np.array(p)-OFF).buffer(0) for p in s['parking'] if len(p)>2];s['bays']=Q
    lines=[(LineString(np.array(r['p'])-OFF),HALF.get(r['k'],3.3)) for r in s['roads'] if len(r['p'])>1];core=unary_union(Q+[Polygon(np.array(b)-OFF) if len(b)>2 else shapely.Point(np.array(b[0])-OFF) for b in s['toilets'] if len(b)]) if Q or s['toilets'] else shapely.Point(c0);walls=unary_union([Polygon(np.array(b)-OFF).buffer(.4) for b in s['walls']]) if s['walls'] else None;core=core if s['kind']=='rest' and sum(q.area for q in Q)>300 else unary_union([core,shapely.Point(c0).buffer(90 if s['kind']=='rest' else 190)]);s['core']=core
    if s['name']=='Tom Cat Creek':           # the model's exit lane ends beside the road
        q,b=np.array([[c['x'][-1],c['y'][-1]] for c in chains if c['id']==1966][0]),np.array([[c['x'][-6],c['y'][-6]] for c in chains if c['id']==1966][0]);v=(q-b)/np.hypot(*(q-b));mr=unary_union([p for c,a_,b_ in near if c['id']==0 for p in strip(c,a_,b_,.2)])
        o=np.array(shapely.ops.nearest_points(mr,shapely.Point(q+v*105))[0].coords[0]);u_=np.linspace(0,1,14)[:,None];w=u_*u_*(3-2*u_);lines.append((LineString((q-v*1.5+v*105*u_)*(1-w)+(q+(o-q)*u_)*w),2.6))
    if s['name'] in('Nerong Waterholes','Station Creek'):        # its way in is missing between the map data and the model
        e=np.concatenate([np.array(l.coords) for l,_ in lines]);q=e[e[:,1 if s['name'][0]=='N' else 0].argmin()];o=np.array(shapely.ops.nearest_points(roads,shapely.Point(q+([-12.,-22.] if s['name'][0]=='N' else [-60.,-25.])))[0].coords[0]);t=(o-q)/np.hypot(*(o-q));lines.append((LineString([q-t*2,q,o+t*2.5]),2.8))
    for i,(l,hw) in enumerate(list(lines)):    # an exit lane that stops just short of the road in the map data: lead it in
        e=np.array(l.coords)
        for q,b in((e[0],e[1]),(e[-1],e[-2])):
            pq=shapely.Point(q);d=roads.distance(pq)
            if not 1.5<d<32 or pq.distance(core)>(700 if s['kind']=='rest' else 150) or any(pq.distance(o)<4 for j,(o,_) in enumerate(lines[:len(s['roads'])+9]) if j!=i) or any(pq.distance(k)<3 for k in Q):continue
            v=(q-b)/max(1e-6,np.hypot(*(q-b)));o=np.array(shapely.ops.nearest_points(roads,shapely.Point(q+v*max(25.,2.2*d)))[0].coords[0]);t=(o-q)/max(1e-6,np.hypot(*(o-q)))
            if t@v<.75 or np.hypot(*(o-q))>75:continue
            lines.append((LineString([q-v*3,q,o+t*2.5]),max(hw,2.6)));s.setdefault('led',[]).append(q.round().tolist())
    def shape(reach):                      # paving with the roads up to 'reach' metres from the parking, and where it joins existing roads
        zone=core.buffer(reach);L=[g.buffer(h,join_style=1,cap_style=1) for l,h in lines for g in getattr(l.intersection(zone),'geoms',[l.intersection(zone)]) if g.length>.2]
        out=unary_union([l.difference(zone) for l,h in lines]);near_=[g for g in getattr(shapely.ops.linemerge(out) if out.geom_type=='MultiLineString' else out,'geoms',[out]) if g.length>.2]
        for grp in getattr(unary_union([g.buffer(.5) for g in near_]),'geoms',[unary_union([g.buffer(.5) for g in near_])]) if near_ else []:   # a short way on from there to the road stays whole
            m_=[g for g in near_ if g.intersects(grp)]
            if sum(g.length for g in m_)<700 and grp.distance(zone)<1 and grp.distance(roads)<3.5:L+=[g.buffer(2.8,join_style=1,cap_style=1) for g in m_]
        P=unary_union(Q+L).buffer(1.5,join_style=1).buffer(-1.5,join_style=1)
        if walls is not None:P=P.difference(walls)
        P=P.difference(roads);P=shapely.simplify(P.buffer(-.25).buffer(.25),.06)     # no slivers beside the existing roads
        P=unary_union([g for g in getattr(P,'geoms',[P]) if g.area>40 and g.distance(core)<60]);j=P.buffer(.6).intersection(roads.boundary).buffer(12) if not P.is_empty else P;return P,len([g for g in getattr(j,'geoms',[j]) if not g.is_empty])
    full=shape(900)[1]
    for reach in(110,170,250,900):
        P,n=shape(reach)
        if n>=min(2,full):break
    if not n and not P.is_empty:           # the map shows no way in: lead both ends of the strip to the road
        e=np.concatenate([np.array(g.exterior.coords) for g in getattr(P,'geoms',[P])]);u=np.linalg.svd(e-e.mean(0),full_matrices=False)[2][0];t_=(e-e.mean(0))@u
        for i,sg in((t_.argmin(),-1),(t_.argmax(),1)):
            q=e[i]-u*sg*4;o=np.array(shapely.ops.nearest_points(roads,shapely.Point(q+u*sg*75))[0].coords[0]);v=(o-q)/np.hypot(*(o-q));lines.append((LineString([q-u*sg*10,q,o+v*2]),2.6))
        P,n=shape(250)
    s['reach'],s['joins']=reach,(n,full);s['poly']=P
    if P.is_empty:s['pts']=np.zeros((0,3));return s
    x0,y0=np.floor(np.array(P.bounds[:2])/G)-2;x1,y1=np.ceil(np.array(P.bounds[2:])/G)+2;nx,ny=int(x1-x0+1),int(y1-y0+1);X,Y=np.meshgrid((x0+np.arange(nx))*G,(y0+np.arange(ny))*G);pt=np.c_[X.ravel(),Y.ravel()]
    from scipy.ndimage import gaussian_filter,distance_transform_edt,label
    ins=shapely.contains_xy(P.buffer(G*1.6),pt[:,0],pt[:,1]);g=gaussian_filter(ground0(X,Y),2.).ravel();T_=Tilt(near);d,zr=T_(pt);ix=-np.ones(len(pt),int);ix[ins]=np.arange(ins.sum());n=int(ins.sum());rw,cl,vl,rh=[],[],[],[];k=0
    fix=np.where(ins&(d<1.6))[0];free=np.where(ins)[0]
    def rows_(I_,v,h):
        nonlocal k
        m=len(I_[0]);[(rw.append(k+np.arange(m)),cl.append(q),vl.append(np.full(m,w))) for q,w in zip(I_,v)];rh.append(h);k+=m
    rows_([ix[free]],[.12],.12*g[free]);rows_([ix[fix]],[40.],40.*(zr[fix]-.012))
    for st in(1,nx):
        a=free[(free>=st)&(free<len(pt)-st)];a=a[(ix[a-st]>=0)&(ix[a+st]>=0)];rows_([ix[a-st],ix[a],ix[a+st]],[6.,-12.,6.],np.zeros(len(a)));b=free[free<len(pt)-st];b=b[ix[b+st]>=0];rows_([ix[b],ix[b+st]],[.5,-.5],np.zeros(len(b)))
    A=sp.csr_matrix((np.concatenate(vl),(np.concatenate(rw),np.concatenate(cl))),shape=(k,n));z=spsolve((A.T@A).tocsc(),A.T@np.concatenate(rh));Z=np.full(len(pt),np.nan);Z[ins]=z;Z=Z.reshape(ny,nx)
    bad=np.isnan(Z);j=distance_transform_edt(bad,return_distances=False,return_indices=True);Z=Z[tuple(j)]
    def h(p):
        p=np.asarray(p,float);u=(p[...,0]/G-x0).clip(0,nx-1.001);v=(p[...,1]/G-y0).clip(0,ny-1.001);i,j=u.astype(int),v.astype(int);a,b=u-i,v-j;return (Z[j,i]*(1-a)+Z[j,i+1]*a)*(1-b)+(Z[j+1,i]*(1-a)+Z[j+1,i+1]*a)*b
    s['h']=h;s['tilt']=T_;st=np.hypot(np.diff(Z,axis=0)[:,:-1],np.diff(Z,axis=1)[:-1])/G;w=ins.reshape(ny,nx)[:-1,:-1];s['slope']=float(np.percentile(st[w],99)) if w.any() else 0.
    E=[];
    for q in getattr(P,'geoms',[P]):
        for r in [q.exterior,*q.interiors]:e=np.array(r.segmentize(1.).coords);E.append(e)
    E=np.concatenate(E);I_=pt[shapely.contains_xy(P,pt[:,0],pt[:,1])];q=np.concatenate([E,I_]);s['pts']=np.c_[q,h(q)];s['edge']=E;return s
B_=[]
if SITES:
    B_=json.load(open(HERE+'/poi/buildings.json'));_c=np.array([np.mean(b['p'],0) for b in B_])-OFF;_t=cKDTree(_c)
    for s in SITES:
        r=170 if s['kind']=='rest' else 230;c=np.array(s['c'])-OFF;j=int(s['s']/chains[0]['st']);nb=chains[0];n=np.array([nb['nx'][j],nb['ny'][j]]);o=np.array([nb['x'][j],nb['y'][j]]);sg=-1 if s['side']=='L' else 1
        s['b']=[i for i in _t.query_ball_point(c,r) if ((_c[i]-o)@n)*sg>8];s['walls']=[B_[i]['p'] for i in s['b'] if B_[i]['c'] not in('roof','carport')];build(s)
    SITES=[s for s in SITES if len(s['pts'])]
POINTS=np.concatenate([s['pts'] for s in SITES]) if SITES else np.zeros((0,3))
PAVE=unary_union([s['poly'] for s in SITES]) if SITES else None
if PAVE is not None:shapely.prepare(PAVE)
def inside(x,y,buf=0.):
    if PAVE is None:return np.zeros(np.shape(x),bool)
    return shapely.contains_xy(PAVE if not buf else PAVE.buffer(buf),x,y)
def meshes(quad_tri):                      # quad_tri(three points with heights, material, detail) for the paving, its kerb and the bay lines
    for s in SITES:
        P=s['poly'];x0,y0,x1,y1=P.bounds;C=8.;h=s['h'];cells=[box(i*C,j*C,i*C+C,j*C+C) for i in range(int(x0//C),int(x1//C)+1) for j in range(int(y0//C),int(y1//C)+1)];cells=np.array(cells)[shapely.intersects(P,cells)];shapely.prepare(P)
        for q in shapely.intersection(P,cells):
            for g in getattr(q,'geoms',[q]):
                if g.geom_type!='Polygon' or g.area<1e-3:continue
                for t in shapely.constrained_delaunay_triangles(g).geoms:
                    v=np.array(t.exterior.coords[:3]);a=(v[1]-v[0])[0]*(v[2]-v[0])[1]-(v[1]-v[0])[1]*(v[2]-v[0])[0]
                    if abs(a)<2e-3:continue
                    v=v if a>0 else v[::-1];quad_tri(np.c_[v,h(v)],'m1_asphalt',0)
        for q in getattr(P,'geoms',[P]):
            for r in [q.exterior,*q.interiors]:
                e=np.array(shapely.simplify(r,.05).segmentize(5.).coords);sgn=1 if shapely.is_ccw(r)==(r is q.exterior) else 1
                zz=h(e);m=(e[1:]+e[:-1])/2;d=s['tilt'](m)[0]
                for i in range(len(e)-1):
                    if d[i]<.9:continue        # against an existing road: no kerb
                    v=e[i+1]-e[i];L=np.hypot(*v)
                    if L<.02:continue
                    nrm=np.array([v[1],-v[0]])/L;nrm=nrm if not shapely.contains_xy(P,*(m[i]+nrm*.05)) else -nrm;A=[np.r_[e[i],zz[i]],np.r_[e[i+1],zz[i+1]]];o=nrm*.2;T=[np.r_[a[:2]+o,a[2]] for a in A];D_=[np.r_[t[:2]+nrm*.05,t[2]-.7] for t in T]
                    for q4 in((A[0],A[1],T[1],T[0]),(T[0],T[1],D_[1],D_[0])):
                        n=np.cross(q4[1]-q4[0],q4[3]-q4[0]);want=np.r_[nrm*.3,1.];q4=q4 if n@want>0 else q4[::-1]
                        quad_tri(np.array([q4[0],q4[1],q4[2]]),'m1_concrete',0);quad_tri(np.array([q4[0],q4[2],q4[3]]),'m1_concrete',0)
        for q in s['bays']:                # bay lines across each parking lot
            if q.is_empty or q.area<60:continue
            rc=np.array(q.minimum_rotated_rectangle.exterior.coords[:4]);e0,e1=rc[1]-rc[0],rc[2]-rc[1]
            if np.hypot(*e0)<np.hypot(*e1):rc=np.roll(rc,-1,0);e0,e1=rc[1]-rc[0],rc[2]-rc[1]
            L,Wd=np.hypot(*e0),np.hypot(*e1);u,w=e0/L,e1/Wd;truck=q.area>2500;pit=5. if truck else 2.7;dep=min(Wd,18. if truck else 5.4);sides=[(0,1)]+([(Wd,-1)] if Wd>dep*2+5.5 else []);inn=q.buffer(-.15)
            if L/pit>140:continue
            for o,dr in sides:
                for x in np.arange(pit/2,L,pit):
                    a=rc[0]+u*x+w*(o+dr*.2);b=rc[0]+u*x+w*(o+dr*dep);l=LineString([a,b]).intersection(inn).intersection(P)
                    for g in getattr(l,'geoms',[l]):
                        if g.geom_type!='LineString' or g.length<1.5:continue
                        e=np.array(g.segmentize(4.).coords)
                        for i in range(len(e)-1):
                            v=np.array([e[i]-u*.05,e[i]+u*.05,e[i+1]+u*.05,e[i+1]-u*.05]);z=h(v)+.014;v=np.c_[v,z];n=np.cross(v[1]-v[0],v[3]-v[0]);v=v if n[2]>0 else v[::-1];quad_tri(v[[0,1,2]],'m1_line',1);quad_tri(v[[0,2,3]],'m1_line',1)
if __name__=='__main__':
    for s in SITES:print(s['name'],'paved',round(s['poly'].area),'m2, steepest',round(s['slope']*100,1),'%, joins existing roads for',round(float((s['tilt'](s['edge'])[0]<.9).sum())),'m, buildings',len(s['b']))
