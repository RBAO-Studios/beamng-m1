"""Buildings beside the motorway, from open map outlines (Overture Maps: OpenStreetMap and Microsoft). Heights, roofs, colours and windows are made up."""
from common import *
import areas,zlib
from scipy.spatial import cKDTree
WIDE_=420.                                 # how far from the motorway buildings are made
WALLS=['m1_w_cream','m1_w_brick','m1_w_white','m1_w_grey','m1_w_tan'];ROOFS=['m1_r_terra','m1_r_grey','m1_r_dark','m1_r_red','m1_r_light']
def rect(p):                               # smallest rectangle: middle, long direction, short direction, half sizes
    import shapely
    r=np.array(shapely.Polygon(p).minimum_rotated_rectangle.exterior.coords[:4]);a,b=r[1]-r[0],r[2]-r[1];L,W_=np.hypot(*a),np.hypot(*b)
    if L<W_:a,b,L,W_=b,-a,W_,L
    a=a/max(L,1e-6);return r.mean(0),a,np.array([-a[1],a[0]]),L/2,W_/2
def ccw(p):return p if np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])>0 else p[::-1]
def walls(M,p,z0,z1,mat):
    for i in range(len(p)):
        a,b=p[i],p[(i+1)%len(p)];L=np.hypot(*(b-a))
        if L>.05:M.quad([[*a,z0],[*b,z0],[*b,z1],[*a,z1]],mat,[(0,z0/4),(L/4,z0/4),(L/4,z1/4),(0,z1/4)])
def panel(M,a,b,t0,t1,z0,z1,mat,off=.03):  # something flat on a wall from a to b
    d=(b-a)/np.hypot(*(b-a));n=np.array([d[1],-d[0]])*off;q=[a+d*t0+n,a+d*t1+n];M.quad([[*q[0],z0],[*q[1],z0],[*q[1],z1],[*q[0],z1]],mat,[(0,0),(1,0),(1,1),(0,1)])
def block(M,c,a,b,x,y,z0,z1,mat,top=None):
    p=np.array([c-a*x-b*y,c+a*x-b*y,c+a*x+b*y,c-a*x+b*y]);walls(M,p,z0,z1,mat);M.quad([[*q,z1] for q in p],top or mat)
def fan(M,p,z,mat,up=True):
    import shapely
    for t in shapely.constrained_delaunay_triangles(shapely.Polygon(p)).geoms:
        v=ccw(np.array(t.exterior.coords[:3]));v=v if up else v[::-1];M.add(np.c_[v,np.full(3,z),np.tile([0,0,1. if up else -1.],(3,1)),v/8],[[0,1,2]],mat)
def hip(M,c,a,b,X,Y,z,rise,ov,mat,gable):  # roof with a ridge along the long side
    X+=ov;Y+=ov;r=X-(0 if gable else Y*.95);r=max(r,.1);P=lambda x,y,h:[*(c+a*x+b*y),z+h];A,B,C_,D=P(-X,-Y,0),P(X,-Y,0),P(X,Y,0),P(-X,Y,0);E,F=P(-r,0,rise),P(r,0,rise);uv=[(0,0),(X/2,0),(X/2,np.hypot(Y,rise)/4),(0,np.hypot(Y,rise)/4)]
    M.quad([A,B,F,E],mat,uv);M.quad([C_,D,E,F],mat,uv)
    for q in([B,C_,F],[D,A,E]):
        v=np.array(q);n=np.cross(v[1]-v[0],v[2]-v[0]);n/=np.linalg.norm(n);M.add(np.c_[v,np.tile(n,(3,1)),np.zeros((3,2))],[[0,1,2]],'m1_w_cream' if gable else mat)
    M.quad([D,C_,B,A],'m1_w_white')
def shoelace(p):p=np.array(p);return abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]))/2
def pick():                                # which outlines are built, with floor heights
    import terrain as TR
    raw=json.load(open(HERE+'/poi/buildings.json'));insite={i for s in areas.SITES for i in s['b']};RS=TR.road_samples(2.);RS=np.concatenate([RS[:,:2]]+[at(c,q,-lp(c,'L',q)-lp(c,'sl',q)+(lp(c,'L',q)+lp(c,'sl',q)+lp(c,'R',q)+lp(c,'sr',q))*f)[:,:2] for c,u,v in((chains[0],S0,S1),(chains[1],SB0,SB1)) for q in(np.arange(max(0,u-1500),u,2.),np.arange(v,min(length(c),v+1500),2.)) if len(q) for f in np.linspace(0,1,9)]);K=cKDTree(RS);out=[]   # also the motorway past both ends: the unbroken map shows these buildings beside the next section's road
    c=np.array([np.mean(b['p'],0) for b in raw])-[CX,CY];d=TR.RT.query(c,distance_upper_bound=WIDE_)[0];idx=[i for i in np.where(np.isfinite(d))[0] ]+[i for i in insite if not np.isfinite(d[i])]
    import shapely
    for i in idx:
        p=ccw(np.array(raw[i]['p'])-[CX,CY]);g=shapely.Polygon(p)
        if not g.is_valid or g.area<12:continue
        q=np.array(g.exterior.segmentize(2.).coords);dd,jj=K.query(np.r_[q,[c[i]]])
        if raw[i]['c']!='roof' and dd.min()<1.2 and i not in insite:continue
        if raw[i]['c']!='roof' and dd.min()<.3:continue
        h=ground(p[:,0],p[:,1]);out.append(dict(i=i,p=p,k=raw[i]['c'],h=raw[i]['h'],a=g.area,lo=float(h.min()),z=float(np.median(h))+.15,site=i in insite))
    return out
def one(M,b,detail=True):
    p,A,k=b['p'],b['a'],b['k'];r=zlib.crc32(str(b['i']).encode());c,a,n,X,Y=rect(p);z=max(b['z'],b['lo']+.1);full=A/(4*X*Y+1e-6);big=A>330 or k in('industrial','warehouse','retail','commercial','school','hospital','hotel','office','university')
    if k in('roof','carport','shelter'):   # open roof on posts: the forecourt of a service station if large
        H=5.2 if A>90 else 2.6;t=.7 if A>90 else .15;q=ccw(np.array([c-a*X-n*Y,c+a*X-n*Y,c+a*X+n*Y,c-a*X+n*Y])) if full>.8 else p;walls(M,q,z+H,z+H+t,'m1_brand' if A>90 else 'm1_trim');fan(M,q,z+H+t,'m1_r_light');fan(M,q,z+H,'m1_w_white',False);m=max(2,int(X*2//7)+1)
        for x in np.linspace(-X+1.2,X-1.2,m) if X>2.5 else (-X+.2,X-.2):
            for y in((-Y*.45,Y*.45) if Y>4 else (0,) if A>90 else (-Y+.2,Y-.2)):
                s=.18 if A>90 else .06;block(M,c+a*x+n*y,a,n,s,s,b['lo']-.3,z+H,'m1_steel')
                if A>90:                   # pumps on a raised island
                    q=c+a*x+n*y;block(M,q,a,n,2.2,.55,z-.4,z+.16,'m1_concrete')
                    for e in(-1.2,1.2):
                        block(M,q+a*e,a,n,.42,.28,z+.16,z+1.75,'m1_w_white');block(M,q+a*e,a,n,.46,.3,z+1.75,z+2.1,'m1_brand')
                        if detail:
                            for sg in(-1,1):o=q+a*e+n*sg*.3;panel(M,o-a*.3*sg,o+a*.3*sg,.08,.52,z+1.05,z+1.5,'m1_dark')
        return
    shed=A<28 and k not in('toilets',);H=b['h'] or (2.3 if shed else 5.6 if big else 2.75);H=float(np.clip(H,2.2,24.));wm=WALLS[r%5] if not big else ('m1_w_grey','m1_w_white','m1_w_tan')[r%3];rm=ROOFS[(r>>4)%5]
    if big and b['site']:wm='m1_w_white'
    if detail:walls(M,p,b['lo']-.4,z+H,wm)
    else:                                  # from further away: plain walls wearing a picture of the windows
        walls(M,p,b['lo']-.4,z,wm);pm='m1_p_'+wm[5:]
        for i in range(len(p)):
            u,v=p[i],p[(i+1)%len(p)];L=np.hypot(*(v-u))
            if L<.05:continue
            k_=max(1,round(L/3.4)) if L>2.6 and not shed else .1;f=max(1,round(H/2.75));M.quad([[*u,z],[*v,z],[*v,z+H],[*u,z+H]],pm,[(0,0),(k_,0),(k_,f if k_>=1 else .1),(0,f if k_>=1 else .1)])
    if big or full<.62 and A>200:fan(M,p,z+H-.02,'m1_r_light')
    else:hip(M,c,a,n,X,Y,z+H,np.clip(Y*(.42 if not shed else .22),.35,3.2),.05 if shed else .5,rm,(r>>8)%3==0 or shed)
    if not detail:return
    m=len(p);Ls=[np.hypot(*(p[(i+1)%m]-p[i])) for i in range(m)];front=int(np.argmax(Ls))
    if b.get('face') is not None:front=int(np.argmax([L*(1. if ((p[(i+1)%m]-p[i])[::-1]*[1,-1]/max(L,.1))@(b['face']-c)>0 else .2) for i,L in enumerate(Ls)]))
    for i in range(m):
        u,v,L=p[i],p[(i+1)%m],Ls[i]
        if L<2.6 or shed and i!=front:continue
        if shed:panel(M,u,v,L/2-.8,L/2+.8,z,z+2.,'m1_door');continue
        if big and b['site'] and i==front:   # shop front
            panel(M,u,v,.6,L-.6,z+.25,z+3.,'m1_glass');panel(M,u,v,0.,L,z+3.4,z+min(H,4.6),'m1_brand',.08)
            for t in np.arange(.6,L-.5,2.4):panel(M,u,v,t,t+.09,z,z+3.,'m1_trim',.05)
            continue
        if big:
            if k in('industrial','warehouse') and i==front:
                for t in np.arange(2.,L-4.5,7.):panel(M,u,v,t,t+4.,z,z+4.,'m1_steel')
            elif H>5:
                for fl in range(int(H//3)):
                    for t in np.arange(1.2,L-2,4.):panel(M,u,v,t,t+1.9,z+fl*3+.9,z+fl*3+2.2,'m1_glass')
            continue
        w=np.arange(1.1,L-1.9,3.4)
        for j,t in enumerate(w):
            if i==front and j==len(w)//2:panel(M,u,v,t+.2,t+1.15,z-.1,z+2.05,'m1_door')
            else:
                for fl in range(max(1,int(H//2.7))):panel(M,u,v,t,t+1.5,z+fl*2.7+.95,z+fl*2.7+2.05,'m1_glass')
